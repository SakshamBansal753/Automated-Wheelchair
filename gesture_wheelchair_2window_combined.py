"""
OpenBCI Cyton + Daisy EEG artifact detector -> Unity UDP.

Gesture logic:
  - Each analysis window is 2 seconds (250 samples/channel at 125 Hz).
  - Each window independently detects BLINK and JAW activity.
  - Pool the latest TWO consecutive windows.
  - If a blink is detected in either window AND jaw activity is detected
    in either window, trigger RIGHT once.
  - Blink alone and jaw alone do not generate movement commands.
  - Double-jaw-clench logic is removed.

Channels (1-based LSL channel numbers):
  FP1 / CH1: blink feature
  F7 / CH2, F8 / CH6, T3 / CH7, T4 / CH11: jaw feature

LSL stream: obci_eeg1
Unity UDP: 127.0.0.1:5055

Install:
    pip install pylsl numpy scipy

Use in Unity simulation first. This is experimental artifact detection, not
a safety-rated wheelchair controller.
"""
import time
import socket
from collections import deque

import numpy as np
from scipy.signal import butter, sosfiltfilt
from pylsl import StreamInlet, resolve_byprop, resolve_streams

# ---------------- Configuration ----------------
STREAM_NAME = "obci_eeg1"
UNITY_IP = "127.0.0.1"
UNITY_PORT = 5055

# 1-based LSL channel numbers converted to 0-based indices.
FP1_INDEX = 1 - 1
JAW_INDICES = [2 - 1, 6 - 1, 7 - 1, 11 - 1]

CALIBRATION_SECONDS = 15.0
WINDOW_SECONDS = 2.0
# Evaluate non-overlapping 2-second windows, so POLL_SECONDS is not used.
COMMAND_HOLD_SECONDS = 0.8
COMBINED_REFRACTORY_SECONDS = 2.0

BLINK_BAND = (1.0, 8.0)
JAW_BAND = (25.0, 45.0)
# ------------------------------------------------


def bandpass(x, fs, low, high):
    high = min(high, fs * 0.45)
    if high <= low or len(x) < 16:
        return x
    sos = butter(3, [low, high], btype="bandpass", fs=fs, output="sos")
    try:
        return sosfiltfilt(sos, x, axis=0)
    except ValueError:
        return x


def get_stream():
    streams = resolve_byprop("name", STREAM_NAME, timeout=8)
    if not streams:
        print("Available LSL streams:")
        for s in resolve_streams(wait_time=2):
            print(
                f"name={s.name()!r}, type={s.type()!r}, "
                f"channels={s.channel_count()}, rate={s.nominal_srate()}"
            )
        raise RuntimeError(f"LSL stream {STREAM_NAME!r} not found.")

    inlet = StreamInlet(streams[0], max_buflen=30)
    info = inlet.info()
    n_channels = info.channel_count()
    fs = float(info.nominal_srate())

    if n_channels < 16:
        raise RuntimeError(
            f"Stream exposes {n_channels} channels, but this configuration expects 16. "
            "Check the Cyton+Daisy LSL setup."
        )
    if fs <= 0:
        raise RuntimeError("LSL nominal sample rate is zero; verify the stream.")

    print(f"Connected to {info.name()}: {n_channels} channels, {fs:g} Hz")
    print("Blink channel: FP1 = LSL CH1")
    print("Jaw channels: F7=CH2, F8=CH6, T3=CH7, T4=CH11")
    print(f"Analysis window: {WINDOW_SECONDS:.1f} s ({int(WINDOW_SECONDS * fs)} samples)")
    print(f"Unity UDP: {UNITY_IP}:{UNITY_PORT}")
    return inlet, fs


def collect_seconds(inlet, seconds, fs):
    target = int(seconds * fs)
    samples = []
    deadline = time.time() + seconds + 5.0
    while len(samples) < target and time.time() < deadline:
        chunk, _ = inlet.pull_chunk(timeout=0.2, max_samples=256)
        if chunk:
            a = np.asarray(chunk, dtype=float)
            if a.ndim == 2 and a.shape[1] >= 16:
                samples.extend(a.tolist())
    if len(samples) < max(32, int(2 * fs)):
        raise RuntimeError(f"Not enough samples received: {len(samples)}")
    return np.asarray(samples[-target:], dtype=float)


def gesture_features(x, fs):
    """x is samples x channels; return (blink peak-to-peak, jaw median RMS)."""
    blink_filt = bandpass(x[:, [FP1_INDEX]], fs, *BLINK_BAND)
    jaw_filt = bandpass(x[:, JAW_INDICES], fs, *JAW_BAND)

    blink_score = float(np.ptp(blink_filt[:, 0]))
    jaw_rms_by_channel = np.sqrt(np.mean(np.square(jaw_filt), axis=0))
    jaw_score = float(np.median(jaw_rms_by_channel))
    return blink_score, jaw_score


def window_features(data, fs, window_len):
    hop = max(1, int(0.25 * fs))
    rows = []
    for start in range(0, len(data) - window_len + 1, hop):
        rows.append(gesture_features(data[start:start + window_len], fs))
    if not rows:
        raise RuntimeError("Could not form calibration windows.")
    return np.asarray(rows, dtype=float)


def calibrate(inlet, fs):
    tasks = [
        ("REST", "Relax your face, keep eyes open, and look straight ahead"),
        ("JAW", "Repeat gentle single jaw clenches with pauses"),
        ("BLINK", "Repeat deliberate single blinks with pauses"),
    ]
    scores = {}
    window_len = max(32, int(WINDOW_SECONDS * fs))

    print(f"\nCalibration: {CALIBRATION_SECONDS:g} seconds per condition.")
    print("Keep your head still and avoid grinding your teeth.")
    for label, instruction in tasks:
        input(f"\n{label}: {instruction}. Press ENTER to start.")
        print("Starting in 1 second...")
        time.sleep(1)
        data = collect_seconds(inlet, CALIBRATION_SECONDS, fs)
        scores[label] = window_features(data, fs, window_len)
        print(
            f"{label}: {len(data)} samples; "
            f"blink median={np.median(scores[label][:, 0]):.6g}; "
            f"jaw median RMS={np.median(scores[label][:, 1]):.6g}"
        )

    rest_blink = float(np.percentile(scores["REST"][:, 0], 95))
    rest_jaw = float(np.percentile(scores["REST"][:, 1], 95))

    def choose_threshold(rest_threshold, active_scores, label):
        active_floor = float(np.percentile(active_scores, 20))
        if active_floor <= rest_threshold:
            print(
                f"WARNING: {label} overlaps REST in calibration; "
                "detection may be unreliable."
            )
            return rest_threshold * 1.10 + 1e-12
        return (rest_threshold + active_floor) / 2.0

    thresholds = {
        "blink": choose_threshold(rest_blink, scores["BLINK"][:, 0], "BLINK / FP1"),
        "jaw": choose_threshold(rest_jaw, scores["JAW"][:, 1], "JAW"),
    }
    print("\nEstimated thresholds:")
    for name, value in thresholds.items():
        print(f"  {name}: {value:.6g}")
    print("Check the scores and warnings; thresholds are experimental.")
    return thresholds


def main():
    inlet, fs = get_stream()
    thresholds = calibrate(inlet, fs)
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def send(command):
        udp.sendto(command.encode("utf-8"), (UNITY_IP, UNITY_PORT))
        print(f"\nUDP -> {command}")

    input("\nCalibration complete. Start Unity simulation, then press ENTER.")
    window_len = max(32, int(round(WINDOW_SECONDS * fs)))
    sample_window = []
    pooled_windows = deque(maxlen=2)

    current_command = "STOP"
    command_until = 0.0
    last_combined_command = -float("inf")

    print("\nDetection running. Trigger: BLINK + JAW across the latest two windows.")
    print("A command is sent only for the combined gesture; Ctrl+C stops the detector.")

    try:
        while True:
            # Pull samples and build exact, non-overlapping 2-second windows.
            chunk, _ = inlet.pull_chunk(timeout=0.1, max_samples=256)
            if chunk:
                a = np.asarray(chunk, dtype=float)
                if a.ndim == 2 and a.shape[1] >= 16:
                    for row in a:
                        sample_window.append(row)

            now = time.time()
            if current_command != "STOP" and now >= command_until:
                send("STOP")
                current_command = "STOP"

            # Wait until one complete 2-second window is available.
            if len(sample_window) < window_len:
                continue

            current_data = np.asarray(sample_window[:window_len], dtype=float)
            del sample_window[:window_len]

            blink_score, jaw_score = gesture_features(current_data, fs)
            blink_active = blink_score > thresholds["blink"]
            jaw_active = jaw_score > thresholds["jaw"]

            pooled_windows.append({
                "blink": blink_active,
                "jaw": jaw_active,
                "blink_score": blink_score,
                "jaw_score": jaw_score,
            })

            pooled_blink = any(w["blink"] for w in pooled_windows)
            pooled_jaw = any(w["jaw"] for w in pooled_windows)
            combined = len(pooled_windows) == 2 and pooled_blink and pooled_jaw

            print(
                f"\nWindow: blink={int(blink_active)} ({blink_score:.4g}), "
                f"jaw={int(jaw_active)} ({jaw_score:.4g}); "
                f"pool2: blink={int(pooled_blink)}, jaw={int(pooled_jaw)}"
            )

            if combined and now - last_combined_command >= COMBINED_REFRACTORY_SECONDS:
                send("RIGHT")
                current_command = "RIGHT"
                command_until = now + COMMAND_HOLD_SECONDS
                last_combined_command = now
                # Clear pooled evidence so the same two windows cannot retrigger.
                pooled_windows.clear()

    except KeyboardInterrupt:
        print("\nStopping detector.")
    finally:
        try:
            send("STOP")
        finally:
            udp.close()


if __name__ == "__main__":
    main()
