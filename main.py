"""Entry point for LunaPet desktop virtual companion."""

from __future__ import annotations

import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from lunapet.pet_window import LunaPetWindow
from lunapet.tray import LunaPetTray


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Luna for Fakiah")
    app.setQuitOnLastWindowClosed(False)

    window = LunaPetWindow()
    app.setWindowIcon(window.sprites.create_app_icon())

    if QSystemTrayIcon.isSystemTrayAvailable():
        tray = LunaPetTray(window)
        window.attach_tray(tray)
        tray.show()

    window.show()

    if not window.pet.welcome_seen:
        QTimer.singleShot(500, window.open_welcome)
    else:
        QTimer.singleShot(
            700,
            lambda: window.speak(f"Hi Fakiah! {window.pet.name} is here~ ♡"),
        )
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
