"""
OpenBCI Cyton + Daisy EEG artifact detector -> Unity UDP.

Unity compatibility:
- Sends exactly: FORWARD, LEFT, RIGHT, STOP
- No Unity code changes required.
- Movement is command-state based; commands remain active for HOLD seconds,
  then STOP is sent. Unity's FixedUpdate applies the active state.
- No ACK is expected because the supplied Unity controller/UDPReceiver does
  not implement acknowledgments.

Mapping:
  jaw only       -> FORWARD
  blink only     -> LEFT
  jaw + blink    -> RIGHT

Detection:
- 2-second non-overlapping analysis windows (jaw)
- Blink uses max peak-to-peak over short 300 ms subwindows within each 2 s window
- Calibration lasts 30 seconds/condition and uses repeated gestures; compares REST / JAW / BLINK score distributions
- Event fusion: simultaneous detections in one window -> RIGHT;
  detections in adjacent windows can fuse within FUSION_SECONDS.
- Double-jaw logic is intentionally absent.

This is experimental artifact control. Use Unity simulation only.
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

# LSL channels are 1-based in comments; indices below are 0-based.
FP1_INDEX = 0
JAW_INDICES = [1, 5, 6, 10]  # F7=CH2, F8=CH6, T3=CH7, T4=CH11

CALIBRATION_SECONDS = 30.0
WINDOW_SECONDS = 2.0
BLINK_SUBWINDOW_SECONDS = 0.30
COMMAND_HOLD_SECONDS = 0.8
FUSION_SECONDS = 1.5
REFRACTORY_SECONDS = 0.25

BLINK_BAND = (1.0, 8.0)
JAW_BAND = (25.0, 45.0)

# Calibration threshold strategy:
# REST percentile is high to reduce false detections; active percentile is low.
REST_PERCENTILE = 95
ACTIVE_PERCENTILE = 50
THRESHOLD_MARGIN = 1.05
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
        for stream in resolve_streams(wait_time=2):
            print(
                f"name={stream.name()!r}, type={stream.type()!r}, "
                f"channels={stream.channel_count()}, rate={stream.nominal_srate()}"
            )
        raise RuntimeError(f"LSL stream {STREAM_NAME!r} not found.")

    inlet = StreamInlet(streams[0], max_buflen=30)
    info = inlet.info()
    fs = float(info.nominal_srate())
    if info.channel_count() < 16 or fs <= 0:
        raise RuntimeError("Expected at least 16 channels and a valid sample rate.")

    print(f"Connected to {info.name()}: {info.channel_count()} channels, {fs:g} Hz")
    print("Blink: FP1 = LSL CH1")
    print("Jaw: F7=CH2, F8=CH6, T3=CH7, T4=CH11")
    print(f"Window: {WINDOW_SECONDS:.1f}s ({int(WINDOW_SECONDS * fs)} samples)")
    print(f"Blink subwindow: {BLINK_SUBWINDOW_SECONDS * 1000:.0f} ms")
    print(f"Unity UDP: {UNITY_IP}:{UNITY_PORT}")
    return inlet, fs


def collect_seconds(inlet, seconds, fs):
    target = int(seconds * fs)
    samples = []
    deadline = time.time() + seconds + 8.0
    while len(samples) < target and time.time() < deadline:
        chunk, _ = inlet.pull_chunk(timeout=0.2, max_samples=256)
        if chunk:
            arr = np.asarray(chunk, dtype=float)
            if arr.ndim == 2 and arr.shape[1] >= 16:
                samples.extend(arr.tolist())

    if len(samples) < target:
        raise RuntimeError(f"Calibration requested {target} samples, received {len(samples)}.")
    return np.asarray(samples[-target:], dtype=float)


def gesture_features(data, fs):
    """Blink=max short-window FP1 peak-to-peak; jaw=median channel RMS."""
    fp1 = bandpass(data[:, [FP1_INDEX]], fs, *BLINK_BAND)[:, 0]
    sub_len = max(8, int(round(BLINK_SUBWINDOW_SECONDS * fs)))
    blink_score = 0.0
    for start in range(0, len(fp1) - sub_len + 1, max(1, sub_len // 2)):
        score = float(np.ptp(fp1[start:start + sub_len]))
        blink_score = max(blink_score, score)

    jaw = bandpass(data[:, JAW_INDICES], fs, *JAW_BAND)
    jaw_rms = np.sqrt(np.mean(np.square(jaw), axis=0))
    jaw_score = float(np.median(jaw_rms))
    return blink_score, jaw_score


def calibration_windows(data, fs, window_len):
    # 50% overlap during calibration gives a better score distribution.
    hop = max(1, int(0.5 * window_len))
    scores = []
    for start in range(0, len(data) - window_len + 1, hop):
        scores.append(gesture_features(data[start:start + window_len], fs))
    if not scores:
        raise RuntimeError("No calibration windows formed.")
    return np.asarray(scores, dtype=float)


def robust_threshold(rest_scores, active_scores, label):
    rest = float(np.percentile(rest_scores, REST_PERCENTILE))
    active = float(np.percentile(active_scores, ACTIVE_PERCENTILE))
    print(f"  {label}: REST P{REST_PERCENTILE}={rest:.4g}, "
          f"active P{ACTIVE_PERCENTILE}={active:.4g}")

    # If calibration is separable, midpoint is reasonable. If not, use a
    # conservative threshold and explicitly warn; don't pretend calibration worked.
    if active > rest:
        threshold = (rest + active) / 2.0
    else:
        threshold = rest * THRESHOLD_MARGIN
        print(f"  WARNING: {label} overlaps REST; fallback threshold={threshold:.4g}.")
        print("  Try cleaner electrode contact / stronger isolated gestures.")
    return threshold


def calibrate(inlet, fs):
    tasks = [
        ("REST", "Relax face, eyes open, look straight ahead"),
        ("JAW", "Perform gentle isolated jaw clenches with pauses"),
        ("BLINK", "Perform deliberate isolated blinks with pauses"),
    ]
    window_len = int(round(WINDOW_SECONDS * fs))
    scores = {}

    print(f"\\nCalibration: {CALIBRATION_SECONDS:g}s per condition.")
    print("Keep head still. Do not blink during REST; do not clench during BLINK.")
    for label, instruction in tasks:
        input(f"\\n{label}: {instruction}. Press ENTER.")
        print("Starting in 1 second...")
        time.sleep(1)
        data = collect_seconds(inlet, CALIBRATION_SECONDS, fs)
        scores[label] = calibration_windows(data, fs, window_len)
        print(f"{label}: {len(data)} samples | "
              f"blink median={np.median(scores[label][:, 0]):.4g} | "
              f"jaw median={np.median(scores[label][:, 1]):.4g}")

    blink_thr = robust_threshold(scores["REST"][:, 0], scores["BLINK"][:, 0], "BLINK")
    jaw_thr = robust_threshold(scores["REST"][:, 1], scores["JAW"][:, 1], "JAW")
    thresholds = {"blink": blink_thr, "jaw": jaw_thr}

    print("\\nFinal thresholds:")
    print(f"  blink={blink_thr:.4g}")
    print(f"  jaw={jaw_thr:.4g}")
    return thresholds


def main():
    inlet, fs = get_stream()
    thresholds = calibrate(inlet, fs)
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def send(command):
        # Unity UDPReceiver must listen on this port and parse these exact strings.
        udp.sendto(command.encode("utf-8"), (UNITY_IP, UNITY_PORT))
        print(f"UDP SENT -> {command}")

    input("\\nCalibration complete. Start Unity simulation, then press ENTER.")
    window_len = int(round(WINDOW_SECONDS * fs))
    sample_buffer = []
    pending_blink_time = None
    pending_jaw_time = None

    active_command = "STOP"
    command_until = 0.0
    last_command_time = -float("inf")

    print("\\nDetection running:")
    print("JAW only -> FORWARD | BLINK only -> LEFT | BOTH -> RIGHT")
    print(f"Fusion interval={FUSION_SECONDS:.1f}s | hold={COMMAND_HOLD_SECONDS:.1f}s")
    print("Ctrl+C stops detector.")

    try:
        while True:
            chunk, _ = inlet.pull_chunk(timeout=0.1, max_samples=256)
            if chunk:
                arr = np.asarray(chunk, dtype=float)
                if arr.ndim == 2 and arr.shape[1] >= 16:
                    sample_buffer.extend(arr.tolist())

            now = time.time()
            if active_command != "STOP" and now >= command_until:
                send("STOP")
                active_command = "STOP"

            if len(sample_buffer) < window_len:
                continue

            window = np.asarray(sample_buffer[:window_len], dtype=float)
            del sample_buffer[:window_len]

            blink_score, jaw_score = gesture_features(window, fs)
            blink_hit = blink_score > thresholds["blink"]
            jaw_hit = jaw_score > thresholds["jaw"]
            event_time = time.time()

            print(f"Window: blink={int(blink_hit)} ({blink_score:.4g}) | "
                  f"jaw={int(jaw_hit)} ({jaw_score:.4g})")

            # If both occur in this same window, RIGHT is immediate.
            command = None
            if blink_hit and jaw_hit:
                command = "RIGHT"
                pending_blink_time = pending_jaw_time = None
            else:
                if blink_hit and pending_blink_time is None:
                    pending_blink_time = event_time
                if jaw_hit and pending_jaw_time is None:
                    pending_jaw_time = event_time

                # Fuse distinct events only if their timestamps are close.
                if (pending_blink_time is not None and pending_jaw_time is not None
                        and abs(pending_blink_time - pending_jaw_time) <= FUSION_SECONDS):
                    command = "RIGHT"
                    pending_blink_time = pending_jaw_time = None
                else:
                    # Expire the older pending event and classify it alone.
                    if pending_blink_time is not None and event_time - pending_blink_time >= FUSION_SECONDS:
                        command = "LEFT"
                        pending_blink_time = None
                    if pending_jaw_time is not None and event_time - pending_jaw_time >= FUSION_SECONDS:
                        # Avoid overwriting a LEFT generated in this same cycle.
                        if command is None:
                            command = "FORWARD"
                        pending_jaw_time = None

            if command:
                # Refractory prevents repeated commands from a sustained artifact.
                if event_time - last_command_time >= REFRACTORY_SECONDS:
                    send(command)
                    active_command = command
                    command_until = event_time + COMMAND_HOLD_SECONDS
                    last_command_time = event_time
                else:
                    print(f"Command {command} suppressed by refractory interval.")

    except KeyboardInterrupt:
        print("\\nStopping detector.")
    finally:
        try:
            send("STOP")
        finally:
            udp.close()
            inlet.close_stream()


if __name__ == "__main__":
    main()
