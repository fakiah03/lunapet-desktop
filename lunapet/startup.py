"""Windows startup registry helper for LunaPet (optional Launch on Startup)."""

from __future__ import annotations

import sys
from pathlib import Path

RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_REG_NAME = "LunaPet"


def get_startup_command() -> str:
    """Build the command string to launch LunaPet silently on Windows login."""
    if getattr(sys, "frozen", False):
        # Running as a PyInstaller executable
        return f'"{Path(sys.executable).resolve()}"'

    # Running from Python source — prefer pythonw.exe so no console window flashes
    exe = Path(sys.executable).resolve()
    pythonw = exe.with_name("pythonw.exe")
    launcher = pythonw if pythonw.exists() else exe
    main_script = Path(__file__).resolve().parent.parent / "main.py"
    return f'"{launcher}" "{main_script}"'


def is_startup_enabled() -> bool:
    """Return True if LunaPet is currently registered in HKCU Run."""
    if sys.platform != "win32":
        return False
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, APP_REG_NAME)
            return bool(value)
    except OSError:
        return False


def set_startup_enabled(enabled: bool) -> bool:
    """Enable or disable launching LunaPet when Windows starts.

    Returns True on success, False if unavailable or failed.
    """
    if sys.platform != "win32":
        return False
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            RUN_KEY_PATH,
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            if enabled:
                winreg.SetValueEx(key, APP_REG_NAME, 0, winreg.REG_SZ, get_startup_command())
            else:
                try:
                    winreg.DeleteValue(key, APP_REG_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False
