# Wheelchair Simulation

A Unity-based wheelchair simulation project.
with bci cognition
## Project Overview

This project contains a 3D wheelchair scene developed in Unity. The Unity Editor screenshot shows a wheelchair model in the `SampleScene`, with a `WheelchairRoot` object in the scene hierarchy.

The project also includes a `UDP_receiver` script, indicating that it contains a UDP-receiving component. The exact message format and sender-side implementation should be documented once finalized.

## Development Environment

- **Engine:** Unity 6
- **Editor version shown:** `6000.0.28f1`
- **Render pipeline/template:** Universal Render Pipeline (URP) Empty Template
- **Main scene shown:** `SampleScene`

## Project Contents

The existing Unity project includes:

- `Assets/Scenes` — scene assets
- `Assets/Settings` — project settings assets
- `Assets/TutorialInfo` — template tutorial assets
- `Assets/wheelchair` — wheelchair-related assets
- `UDP_receiver` — UDP receiver script
- Wheelchair-related C# scripts and Input System assets
- `Packages` — Unity package manifest and package information
- `ProjectSettings` — Unity project configuration

Folder and asset names are kept as they exist in the Unity project.

## Getting Started

1. Clone or download this repository.
2. Open **Unity Hub**.
3. Select **Add** and choose the cloned project folder.
4. Open the project using Unity `6000.0.28f1` (or a compatible Unity 6 version).
5. Open the `SampleScene` from `Assets/Scenes` if it is not opened automatically.
6. Press **Play** to run the scene.

Unity may take some time to import assets the first time the project is opened.

## UDP Communication

The project contains a `UDP_receiver` script.

To use the UDP functionality:

1. Inspect the `UDP_receiver` script to confirm its listening IP address, port, and expected message format.
2. Configure the external sender to use the same settings.
3. Start the sender and run the Unity scene.
4. Check the Unity Console for receiver or communication errors.

**Note:** The receiver's exact IP, port, message format, and required external software are not specified in this README. Confirm these details from the script before running an external sender.

## Repository Notes

Unity-generated folders and temporary files are excluded through `.gitignore`, including:

- `Library/`
- `Temp/`
- `Obj/`
- `Logs/`
- `UserSettings/`
- Build output folders

The important project folders, including `Assets/`, `Packages/`, and `ProjectSettings/`, should be committed to version control.

## Demo


[![Watch Demo](https://github.com/SakshamBansal753/Automated-Wheelchair/blob/main/record.jpeg)](https://github.com/SakshamBansal753/Automated-Wheelchair/blob/main/demo.mp4)
<img src="https://github.com/ansh-shrivastava/Automated-Wheelchair/blob/main/first%20unity.png"/>
<img src="https://github.com/ansh-shrivastava/Automated-Wheelchair/blob/main/Screenshot%202024-10-09%20002138.png">
## License

No license has been specified yet. Unless a license is added, the repository's code is not automatically granted permission for reuse.
