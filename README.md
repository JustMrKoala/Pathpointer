<p align="center">
  <img src="assets/pathpointer-logo.png" alt="Pathpointer logo" width="128">
</p>

<h1 align="center">Pathpointer</h1>

<p align="center">
  A lightweight Windows utility to add folders or files to your <code>PATH</code> environment variable — permanently, with a simple GUI.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows-blue" alt="Platform: Windows">
  <img src="https://img.shields.io/badge/python-3.8%2B-blue" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT">
</p>

---

## Why Pathpointer?

Editing the Windows `PATH` through System Properties is slow and error-prone. Pathpointer gives you a focused tool to:

- Browse and **add any folder** to your user or system `PATH`
- Select a **file** and automatically add its parent directory
- **View, refresh, and remove** existing `PATH` entries
- Apply changes **persistently** via the Windows registry
- Avoid duplicate entries with built-in validation

No terminal commands. No digging through environment variable dialogs.

## Download

Grab the latest standalone executable from [Releases](https://github.com/YOUR_USERNAME/Pathpointer/releases):

**`Pathpointer.exe`** — no Python installation required. Just download and run.

> **System PATH changes** require running as Administrator. Right-click the executable and choose **Run as administrator** when editing the machine-wide `PATH`.

## Features

| Feature | Description |
|---------|-------------|
| User PATH | Modify `PATH` for your account (no admin needed) |
| System PATH | Modify `PATH` for all users (admin required) |
| Add folder | Pick a directory via file browser |
| Add file | Adds the file's parent folder (with confirmation) |
| Remove entries | Select one or more entries and remove them |
| Duplicate check | Won't add the same path twice |
| Live broadcast | Notifies Windows so new terminals pick up changes |

## Screenshots

The app shows the Pathpointer logo in the title bar, taskbar, and header. The main window lists your current `PATH` entries and provides buttons to add or remove paths.

## Run from source

### Requirements

- Windows 10 or later
- Python 3.8+ with `tkinter` (included in the standard Windows Python installer)

No third-party packages are required to run from source.

### Quick start

```bat
git clone https://github.com/YOUR_USERNAME/Pathpointer.git
cd Pathpointer
python pathpointer.py
```

Or double-click `run.bat`.

## Build the standalone executable

```bat
pip install -r requirements-build.txt
python build.py
```

The executable is written to `dist/Pathpointer.exe`.

### What the build does

1. Bundles the app and assets with PyInstaller (stdlib only — no Pillow)
2. Produces a single windowed `.exe` with the Pathpointer icon

## How it works

Pathpointer reads and writes the Windows registry:

- **User PATH** → `HKCU\Environment\Path`
- **System PATH** → `HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Environment\Path`

After each change, it broadcasts a `WM_SETTINGCHANGE` message so newly opened programs see the updated `PATH`. Already-running terminals may need to be restarted.

## Project structure

```
Pathpointer/
├── assets/                  # Logo and icon files
├── pathpointer.py           # Main application
├── build.py                 # PyInstaller build script
├── Pathpointer.spec         # PyInstaller spec
├── run.bat                  # Quick launcher
└── requirements-build.txt   # Build dependencies
```

## Contributing

Contributions are welcome! Feel free to open an issue or submit a pull request.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/my-change`)
3. Commit your changes
4. Push and open a PR

## License

This project is licensed under the [MIT License](LICENSE).

## Disclaimer

Pathpointer modifies your system environment variables. Always review entries before removing them. The authors are not responsible for misconfiguration of your `PATH`.