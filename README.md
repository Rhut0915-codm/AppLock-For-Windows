# SimpleAppLock

A Windows desktop application locker built with **Python 3.12+**, **PySide6 (Qt 6)**, and native **Win32 API (`ctypes`)** that runs silently in the Windows System Tray.

## Features

- **Strict "Anytime, Anyhow" Locking**:
  - Real-time `SetWinEventHook` monitoring for foreground focus changes (`EVENT_SYSTEM_FOREGROUND`), window restores (`EVENT_SYSTEM_MINIMIZEEND`), and newly shown top-level windows (`EVENT_OBJECT_SHOW`).
  - High-frequency process launch detection (`CreateToolhelp32Snapshot`) catching launches via Start Menu, shortcuts, terminal, file associations, or background triggers.
  - Immediately minimizes locked windows asynchronously and presents a topmost, center-screen modal Master PIN prompt.
  - Never caches unlocked sessions permanently: requires the Master PIN again whenever you leave/minimize and refocus the app, while avoiding prompt loops while actively working inside an unlocked app (including multi-process browser tabs and child dialogs).
  - Enforces `"minimize"` or `"kill"` when the PIN is wrong or the prompt is cancelled.
- **Persistent Hot-Reloadable Config** (`%APPDATA%\SimpleAppLock\applock_config.json`):
  - Automatically created and loaded on startup.
  - Stores case-insensitive `locked_apps`, salted **PBKDF2-SHA256** (`600,000` iterations, 32-byte random salt) `salt` + `password_hash`, `on_wrong_password` (`"minimize"` or `"kill"`), and `start_with_windows`.
  - Automatically reloads edits made directly on disk without restarting.
- **System Tray Management**:
  - **Manage Locked Apps...** (PIN-protected GUI with manual entry, `.exe` file picker, and live running-process table).
  - **Change Master PIN...** (verifies current PIN first, regenerates random salt + hash).
  - **Start with Windows** (adds/removes `HKCU\Software\Microsoft\Windows\CurrentVersion\Run\SimpleAppLock`).
  - **Exit** (requires Master PIN before quitting).
- **Elevated Process Handling**:
  - Reads executable names of elevated/admin processes safely using `PROCESS_QUERY_LIMITED_INFORMATION` and Toolhelp snapshots without crashing.
  - If a locked target is running elevated while SimpleAppLock runs standard (Windows UIPI prevents unelevated apps from minimizing/terminating elevated windows), SimpleAppLock still shows the topmost PIN prompt, warns clearly, and avoids infinite prompt loops on Cancel. Run SimpleAppLock as Administrator (or via an elevated Task Scheduler logon task) if you also need to auto-minimize/kill elevated tools like `Taskmgr.exe` or elevated `cmd.exe`.

---

## Project Structure

```text
SimpleAppLock/
├── main.py                  # Entry point, single-instance mutex, logging, Qt app boot
├── requirements.txt         # Runtime dependency (PySide6)
├── SimpleAppLock.spec       # Reproducible PyInstaller bundle spec (excludes unused Qt modules)
├── build.ps1                # PowerShell build script (icon generation + PyInstaller)
├── applock/
│   ├── constants.py         # Config paths, PBKDF2 defaults, protected OS process lists
│   ├── security.py          # Salted PBKDF2-SHA256 hashing and constant-time verification
│   ├── config.py            # Atomic JSON persistence and disk hot-reload manager
│   ├── startup.py           # HKCU\...\Run registry integration
│   ├── win32_api.py         # Typed ctypes Win32 bindings (UWP, snapshot, focus, minimize, kill)
│   ├── monitor.py           # LockEngine state machine + WinEventHook + process monitor
│   ├── icons.py             # Programmatic high-DPI shield/padlock QIcon and .ico generator
│   └── ui/
│       ├── styles.py        # Dark Windows 11 Qt stylesheet
│       ├── pin_dialog.py    # Topmost center-screen modal PIN prompt
│       ├── setup_dialog.py  # First-run setup & Change Master PIN dialogs
│       ├── manage_dialog.py # Manage Locked Apps GUI (.exe picker + running processes)
│       └── tray_app.py      # QSystemTrayIcon controller and config watcher
└── tests/                   # Automated unit & integration tests
```

---

## Installation & Running from Source

1. Create and activate a virtual environment (recommended):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install runtime dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

3. Run SimpleAppLock:
   ```powershell
   python main.py
   ```

---

## Building a Standalone `.exe` (PyInstaller)

1. Install build dependency (`pyinstaller`) alongside runtime dependencies:
   ```powershell
   pip install -r requirements.txt pyinstaller
   ```

2. Run the build script (or execute the two commands manually):
   ```powershell
   .\build.ps1 -Clean
   ```
   Or manually:
   ```powershell
   python main.py --generate-icon assets\applock.ico
   python -m PyInstaller --noconfirm --clean SimpleAppLock.spec
   ```

3. Output binary:
   ```text
   dist\SimpleAppLock.exe
   ```

---

## Configuration Schema (`%APPDATA%\SimpleAppLock\applock_config.json`)

```json
{
  "locked_apps": [
    "chrome.exe",
    "notepad.exe"
  ],
  "salt": "<64-char hex random salt>",
  "password_hash": "<64-char hex PBKDF2-SHA256 digest>",
  "on_wrong_password": "minimize",
  "start_with_windows": false
}
```

- Editing `locked_apps`, `on_wrong_password`, or `start_with_windows` directly on disk is automatically picked up within ~0.5 seconds without restarting SimpleAppLock.

---

## Running Tests

```powershell
python -m unittest discover -s tests -v
```
