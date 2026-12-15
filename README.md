
# 🦽 BCI-Based Automated Wheelchair Simulation

A Unity-based 3D wheelchair simulation integrating Brain-Computer Interface (BCI), cognitive intent recognition, and UDP communication to explore intelligent assistive mobility systems.

## 🧠 Project Overview

This project aims to develop a BCI-based automated wheelchair simulation that enables wheelchair movement through cognitive commands.

The system explores the integration of brain-computer interface technology with a virtual wheelchair environment developed using Unity 6.

An external BCI processing system can interpret the user's cognitive intentions, convert them into movement commands, and transmit them to Unity through UDP communication.

The Unity environment receives these commands and uses them to control the virtual wheelchair.

## 🎯 Objectives

- Integrate Brain-Computer Interface technology with wheelchair simulation.
- Explore cognitive intent recognition for wheelchair movement.
- Establish real-time communication using UDP.
- Develop a 3D wheelchair simulation using Unity.
- Explore assistive mobility solutions for people with physical disabilities.
- Create a modular architecture for future hardware integration.

## 🏗️ System Architecture

The proposed architecture consists of five major layers:

1. BCI Input Layer
2. Cognitive Processing Layer
3. Communication Layer
4. Unity Control Layer
5. Simulation and Visualization Layer

### Architecture Diagram

```mermaid
flowchart TD
    A["Brain Activity / EEG Input"]
    B["BCI Signal Processing"]
    C["Cognitive Intent Recognition"]
    D["Movement Command Generation"]
    E["UDP Communication"]
    F["Unity UDP Receiver"]
    G["Command Processing"]
    H["Wheelchair Controller"]
    I["3D Wheelchair Simulation"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
```

*Note: This represents the intended system architecture. Actual BCI hardware and signal-processing implementation should be documented according to the modules used in the project.*

## 🔄 System Workflow

1. The BCI system acquires brain activity.
2. The acquired signals are processed.
3. Cognitive intent is identified.
4. A corresponding wheelchair movement command is generated.
5. The command is transmitted using UDP.
6. Unity receives the command through the UDP receiver.
7. The wheelchair controller processes the command.
8. The virtual wheelchair responds inside the Unity environment.

### Example Commands

| Command | Expected Action |
|---|---|
| Forward | Move forward |
| Backward | Move backward |
| Left | Turn left |
| Right | Turn right |
| Stop | Stop movement |

## ⚙️ Technologies Used

| Technology | Purpose |
|---|---|
| Unity 6 | 3D simulation |
| C# | Unity scripting |
| UDP | Communication protocol |
| Unity Input System | Input management |
| URP | Rendering pipeline |
| BCI / EEG | Cognitive input integration |

## 🎮 Unity Environment

The project contains a 3D wheelchair scene developed in Unity.

Important components include:

- `SampleScene` – Main Unity scene.
- `WheelchairRoot` – Root object of the wheelchair model.
- `UDP_receiver` – UDP communication component.
- `Assets/wheelchair` – Wheelchair-related assets.
- `Assets/Scenes` – Unity scenes.
- `Assets/Settings` – Project settings assets.

## 🌐 UDP Communication

UDP is used to transfer movement commands from an external application to Unity.

### Communication Architecture

```text
External BCI Application
          |
          v
    UDP Sender
          |
          v
    UDP Network
          |
          v
  Unity UDP Receiver
          |
          v
 Command Interpretation
          |
          v
 Wheelchair Controller
          |
          v
 3D Wheelchair Simulation
```

The project contains a `UDP_receiver` script responsible for receiving external UDP messages.

The following details should be verified in the script before configuring an external sender:

- Listening IP address
- UDP port
- Message format
- Command interpretation
- Movement mapping

## 💻 Development Environment

- Game Engine: Unity 6
- Unity Version: 6000.0.28f1
- Programming Language: C#
- Render Pipeline: Universal Render Pipeline (URP)
- Main Scene: SampleScene
- Communication: UDP

## 📁 Project Structure

```text
Automated-Wheelchair/
│
├── Assets/
│   ├── Scenes/
│   ├── Settings/
│   ├── TutorialInfo/
│   └── wheelchair/
│
├── Packages/
│
├── ProjectSettings/
│
├── UDP_receiver
│
├── demo.mp4
│
├── .gitignore
│
└── README.md
```

## 🚀 Getting Started

### Prerequisites

- Unity Hub
- Unity 6
- Git (optional)

### 1. Clone Repository

```bash
git clone https://github.com/SakshamBansal753/Automated-Wheelchair.git
```

### 2. Open Unity Hub

- Launch Unity Hub.
- Click Add Project.
- Select the cloned repository.

### 3. Open the Project

Open the project using Unity version `6000.0.28f1`.

### 4. Open Main Scene

Navigate to:

```text
Assets/Scenes/SampleScene
```

Open the scene.

### 5. Run Simulation

Press the Play button in the Unity Editor.

### 6. Configure UDP Communication

Inspect the `UDP_receiver` script and configure the external sender with the same IP address, port, and message format.

## 🎥 Project Demo

Watch the wheelchair simulation:
<img src="https://github.com/ansh-shrivastava/Automated-Wheelchair/blob/main/first%20unity.png"/>
<img src="https://github.com/ansh-shrivastava/Automated-Wheelchair/blob/main/Screenshot%202024-10-09%20002138.png">
[▶ Watch Project Demo](https://raw.githubusercontent.com/SakshamBansal753/Automated-Wheelchair/main/demo.mp4)

## 🔮 Future Improvements

- Real-time EEG headset integration.
- Machine learning-based cognitive intent recognition.
- Improved wheelchair movement control.
- Real-time BCI-to-Unity communication.
- Obstacle detection and avoidance.
- Intelligent navigation and path planning.
- Emergency stop functionality.
- Testing with physical wheelchair hardware.

## 🌍 Applications

- Assistive mobility systems.
- Brain-Computer Interface research.
- Rehabilitation engineering.
- Cognitive computing.
- Human-computer interaction.
- Intelligent wheelchair development.

## ⚠️ Limitations and Safety

This project is a simulation-oriented development effort.

The simulation is not a certified medical device and should not be used to control a physical wheelchair without extensive safety testing, validation, and appropriate hardware safeguards.

## 📜 License

No license has been specified yet. All rights to the project remain with their respective owners unless a license is added.

---

**Project Domain:** Brain-Computer Interface | Cognitive Computing | Assistive Technology | Unity 3D

*Exploring intelligent mobility through the integration of neuroscience and simulation.*
