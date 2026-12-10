"""System tray integration for LunaPet."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from lunapet.constants import COLORS

if TYPE_CHECKING:
    from lunapet.pet_window import LunaPetWindow


class LunaPetTray(QSystemTrayIcon):
    """System tray icon with quick companion controls and notifications."""

    def __init__(self, pet_window: LunaPetWindow) -> None:
        super().__init__(pet_window.sprites.create_app_icon(), pet_window)
        self.pet_window = pet_window
        self.setToolTip(f"{pet_window.pet.name} — LunaPet 💜")

        self.menu = QMenu()
        self.menu.setStyleSheet(
            f"""
            QMenu {{
                background-color: {COLORS['cloud']};
                color: {COLORS['text_primary']};
                border: 2px solid {COLORS['lavender']};
                border-radius: 12px;
                padding: 6px;
                font-family: "Segoe UI";
                font-size: 9.5pt;
            }}
            QMenu::item {{
                padding: 6px 18px;
                border-radius: 8px;
            }}
            QMenu::item:selected {{
                background-color: {COLORS['mist']};
                color: {COLORS['violet_dark']};
            }}
            QMenu::separator {{
                height: 1px;
                background: {COLORS['lavender']};
                margin: 4px 10px;
            }}
            """
        )

        self.show_hide_act = QAction("👁️ Hide Pet", self.menu)
        self.show_hide_act.triggered.connect(self.pet_window.toggle_visibility)
        self.menu.addAction(self.show_hide_act)

        self.pause_act = QAction("⏸️ Pause Animations", self.menu)
        self.pause_act.setCheckable(True)
        self.pause_act.triggered.connect(self.pet_window.toggle_pause)
        self.menu.addAction(self.pause_act)

        self.on_top_act = QAction("📌 Always on Top", self.menu)
        self.on_top_act.setCheckable(True)
        self.on_top_act.setChecked(bool(self.pet_window.pet.settings.get("always_on_top", True)))
        self.on_top_act.triggered.connect(self.pet_window.set_always_on_top)
        self.menu.addAction(self.on_top_act)

        self.menu.addSeparator()

        feed_act = QAction("🐟 Feed Treat", self.menu)
        feed_act.triggered.connect(self.pet_window.feed_pet)
        self.menu.addAction(feed_act)

        pet_act = QAction("💜 Pet", self.menu)
        pet_act.triggered.connect(self.pet_window.pet_cat)
        self.menu.addAction(pet_act)

        play_act = QAction("🧶 Play", self.menu)
        play_act.triggered.connect(self.pet_window.play_with_pet)
        self.menu.addAction(play_act)

        self.sleep_act = QAction("🌙 Sleep", self.menu)
        self.sleep_act.triggered.connect(self.pet_window.toggle_sleep)
        self.menu.addAction(self.sleep_act)

        self.menu.addSeparator()

        notes_act = QAction("💌 From Fakiah ♡", self.menu)
        notes_act.triggered.connect(self.pet_window.open_notes)
        self.menu.addAction(notes_act)

        self.menu.addAction("Focus Mode", self.pet_window.open_focus_mode)
        self.menu.addAction("Mood Tracker", self.pet_window.open_mood_journal)
        self.menu.addAction("My Tasks", self.pet_window.open_tasks)
        intern_act = QAction("🎓 Internship Survival Mode", self.menu)
        intern_act.triggered.connect(self.pet_window.open_internship_mode)
        self.menu.addAction(intern_act)

        care_act = QAction("💗 Luna's Status ♡", self.menu)
        care_act.triggered.connect(self.pet_window.open_care_card)
        self.menu.addAction(care_act)

        wardrobe_act = QAction("🎀 Wardrobe", self.menu)
        wardrobe_act.triggered.connect(self.pet_window.open_wardrobe)
        self.menu.addAction(wardrobe_act)

        daily_act = QAction("📅 Jadual Hari Ini", self.menu)
        daily_act.triggered.connect(self.pet_window.open_daily_schedule)
        self.menu.addAction(daily_act)

        sched_act = QAction("⏰ Mesej Ikut Masa", self.menu)
        sched_act.triggered.connect(self.pet_window.open_scheduled_messages)
        self.menu.addAction(sched_act)

        settings_act = QAction("⚙️ Settings & Reminders", self.menu)
        settings_act.triggered.connect(self.pet_window.open_settings)
        self.menu.addAction(settings_act)

        about_act = QAction("ℹ️ About ♡", self.menu)
        about_act.triggered.connect(self.pet_window.open_about)
        self.menu.addAction(about_act)

        self.menu.addSeparator()

        quit_act = QAction("🌙 Quit LunaPet", self.menu)
        quit_act.triggered.connect(self._quit_app)
        self.menu.addAction(quit_act)

        self.setContextMenu(self.menu)
        self.activated.connect(self._on_activated)

    def sync_state(self) -> None:
        """Keep tray menu labels & checkboxes synchronized with pet window."""
        self.setToolTip(f"{self.pet_window.pet.name} — LunaPet 💜")
        self.show_hide_act.setText("👁️ Hide Pet" if self.pet_window.isVisible() else "🐾 Show Pet")
        self.pause_act.setChecked(self.pet_window.is_paused)
        self.on_top_act.setChecked(bool(self.pet_window.pet.settings.get("always_on_top", True)))
        self.sleep_act.setText(
            "☀️ Wake Up" if self.pet_window.pet.state == "sleeping" else "🌙 Sleep"
        )

    def notify(self, title: str, message: str) -> None:
        if self.supportsMessages():
            self.showMessage(title, message, self.icon(), 5000)

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            if not self.pet_window.isVisible():
                self.pet_window.show_pet()
            else:
                self.pet_window.raise_()
                self.pet_window.open_care_card()

    def _quit_app(self) -> None:
        self.pet_window.close()
        self.hide()
        QApplication.quit()
