# GrizzlyGate 🐻🚪

An elegant, decoupled, and platform-agnostic Headless-First framework for Python designed to dynamically orchestrate isolated Java Runtime Environments (JDK 21 LTS) and secure network tunnels via playit.gg. 

GrizzlyGate acts as a lightweight environment provisioner that dynamically downloads and sets up runtimes locally, spins up resilient network tunnels, injects environment-level configurations to child processes, and guarantees absolute zombie-process containment (Zero-Zombie architecture).

---

## 🏗️ Architectural Foundations & Attribution

GrizzlyGate inherits its core logical paradigms for automated runtime isolation, dynamic JRE provisioning, and secure `playit.gg` reverse tunneling from **ZeroBlockBridge (ZBB)**. 
- ZeroBlockBridge Project: [https://github.com/DesvoSoft/ZeroBlockBridge](https://github.com/DesvoSoft/ZeroBlockBridge)

GrizzlyGate adapts and evolves these principles into a clean, decoupled Facade framework to provide dynamic port-forwarding-as-a-service for general-purpose applications.

---

## 🛠️ Core Features

1. **Zero Global Dependencies**: Automatically fetches and maintains its own runtime binaries (JDK 21 LTS and Playit agent) in locally isolated directories. No global installation needed.
2. **Multi-Instance Port Isolation**: Dynamic locks and configurations allow you to run multiple instances concurrently bound to different local ports.
3. **Thread-Safe Architecture**: Fully decoupled via a synchronous `EventBus`. The graphical user interface (GUI) drains events strictly through a thread-safe `queue.Queue` pattern to eliminate rendering lockups.
4. **Active/Passive IPC**: Communicates state dynamically using both environment variable injection (`MICRO_PUBLIC_IP`, `MICRO_PUBLIC_PORT`) and atomic JSON session states.
5. **Zero Zombie Guarantee (Teardown LIFO)**: Hardened signal capture and cascading process termination ensure that no orphaned child processes remain alive after stopping GrizzlyGate.

---

## 📦 Directory Structure

```text
GrizzlyGate/
├── docs/                     # Technical documentation & roadmaps
├── grizzlygate/              # Main GrizzlyGate package
│   ├── core/                 # Core logic (Installer, Tunnel, Locks, IPC)
│   │   ├── app_launcher.py
│   │   ├── engine.py
│   │   ├── event_bus.py
│   │   ├── java_installer.py
│   │   ├── platform_detector.py
│   │   └── single_instance.py
│   ├── interfaces/           # Presentation layer (GUI & CLI)
│   │   ├── cli.py            # Headless command line interface
│   │   └── gui.py            # CustomTkinter modern UI
│   ├── config.py             # Path constants and central configuration
│   ├── exceptions.py         # Strongly-typed exceptions
│   └── main.py               # Orchestrator Entrypoint
├── run_test.bat              # Quick-testing batch launcher
└── README.md                 # Project manifesto and setup instructions
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+ (Fully compatible up to bleeding-edge releases like Python 3.14).

### Automated Setup & Launch (Windows)
We provide a setup script that automatically creates an isolated virtual environment (`venv`), installs all dependencies, and launches the interface:

1. Double-click the **`run_test.bat`** file in the root directory.
2. It will boot a modern, dark-themed CustomTkinter UI.

### Manual Setup & Launch

1. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   # On Windows (PowerShell):
   .\venv\Scripts\activate
   # On Unix/macOS:
   source venv/bin/activate
   ```

2. Install Python requirements:
   ```bash
   pip install customtkinter
   ```

3. Launch GrizzlyGate using the CLI Arguments:
   ```bash
   # Launch with a Modern GUI
   python grizzlygate/main.py --port 5000 --protocol tcp --cmd "python -m http.server 5000" --gui

   # Launch in Headless CLI Mode
   python grizzlygate/main.py --port 8080 --protocol tcp --cmd "python -m http.server 8080" --headless
   ```

---

## 🛡️ License and Acknowledgements

Developed and maintained by **DesvoSoft** (desvox23@gmail.com). Special thanks to the architectural foundations established in **ZeroBlockBridge**.
