"""Cozy pastel-purple popup cards & dialogs for LunaPet.

Includes:
- CareCardDialog: minimalist status card with hunger, happiness, energy & quick care buttons
- InternshipDialog: Internship Survival Mode (countdowns, work timer, Pomodoro, mood tracker, streak & badges)
- WardrobeDialog: unlockable pixel-art accessories
- SettingsDialog: adorable lavender settings popup with pixel-art icons & smooth fade-in
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QDate, QEasingCurve, QPropertyAnimation, Qt, QTime, QTimer
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QCalendarWidget,
    QComboBox,
    QDateEdit,
    QDialog,
    QDoubleSpinBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from lunapet import __version__
from lunapet.constants import (
    ACCESSORIES,
    ACHIEVEMENTS,
    COLORS,
    DEFAULT_OWNER_NAME,
    FROM_FAKI_NOTES,
    MOOD_OPTIONS,
    STATE_HAPPY,
    STATE_LOVE,
    STATE_IDLE,
)
from lunapet.sprites import render_frame, render_pixel_icon

if TYPE_CHECKING:
    from lunapet.pet_window import LunaPetWindow


PASTEL_CARD_QSS = f"""
QDialog {{
    background: transparent;
}}
#CardContainer {{
    background-color: {COLORS['cloud']};
    border: 2px solid {COLORS['titlebar']};
    border-radius: 18px;
}}
#TitleBar {{
    background-color: {COLORS['titlebar']};
    border-top-left-radius: 15px;
    border-top-right-radius: 15px;
}}
QLabel#TitleLabel {{
    color: #FFFFFF;
    font-size: 11pt;
    font-weight: 700;
}}
QPushButton#CloseButton {{
    background-color: transparent;
    border: none;
    color: #FFFFFF;
    font-size: 11pt;
    font-weight: 700;
    padding: 2px 6px;
    border-radius: 8px;
}}
QPushButton#CloseButton:hover {{
    background-color: rgba(255, 255, 255, 45);
    color: #FFFFFF;
}}
QFrame#SoftTile {{
    background-color: {COLORS['mist']};
    border: 1.5px solid {COLORS['lavender']};
    border-radius: 14px;
}}
QFrame#WhiteTile {{
    background-color: #FFFFFF;
    border: 1.5px solid {COLORS['lavender']};
    border-radius: 14px;
}}
QLabel {{
    color: {COLORS['text_primary']};
    font-family: "Segoe UI";
    background: transparent;
}}
QLabel#MutedLabel {{
    color: {COLORS['text_muted']};
    font-size: 8.5pt;
}}
QLabel#BigNumber {{
    color: {COLORS['violet_dark']};
    font-size: 15pt;
    font-weight: 800;
}}
QLabel#TimerDisplay {{
    color: {COLORS['text_primary']};
    font-family: "Consolas", "Segoe UI";
    font-size: 16pt;
    font-weight: 700;
}}
QLabel#BadgeLabel {{
    background-color: {COLORS['mist']};
    color: {COLORS['violet_dark']};
    border: 1px solid {COLORS['lavender']};
    border-radius: 10px;
    padding: 3px 10px;
    font-size: 8.5pt;
    font-weight: 600;
}}
QPushButton {{
    background-color: {COLORS['mist']};
    color: {COLORS['text_primary']};
    border: 1.5px solid {COLORS['lavender']};
    border-radius: 12px;
    padding: 6px 12px;
    font-family: "Segoe UI";
    font-size: 9pt;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: {COLORS['lilac']};
    border-color: {COLORS['violet']};
}}
QPushButton:pressed {{
    background-color: {COLORS['lavender']};
}}
QPushButton:disabled {{
    background-color: {COLORS['mist']};
    color: {COLORS['text_muted']};
    border-color: {COLORS['mist']};
}}
QPushButton#PrimaryButton {{
    background-color: {COLORS['violet']};
    color: {COLORS['cloud']};
    border: none;
}}
QPushButton#PrimaryButton:hover {{
    background-color: {COLORS['violet_dark']};
}}
QProgressBar {{
    background-color: {COLORS['mist']};
    border: 1px solid {COLORS['lavender']};
    border-radius: 7px;
    height: 12px;
    text-align: center;
    font-size: 8pt;
    color: {COLORS['text_primary']};
}}
QProgressBar::chunk {{
    background-color: {COLORS['violet']};
    border-radius: 6px;
}}
QLineEdit, QSpinBox, QDoubleSpinBox, QDateEdit, QTimeEdit {{
    background-color: {COLORS['mist']};
    color: {COLORS['text_primary']};
    border: 1.5px solid {COLORS['lavender']};
    border-radius: 10px;
    padding: 4px 8px;
    font-family: "Segoe UI";
    font-size: 9pt;
}}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QTimeEdit:focus {{
    border-color: {COLORS['violet']};
    background-color: #FFFFFF;
}}
QCheckBox {{
    color: {COLORS['text_primary']};
    font-family: "Segoe UI";
    font-size: 9pt;
    spacing: 8px;
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border-radius: 5px;
    border: 1.5px solid {COLORS['violet']};
    background-color: {COLORS['mist']};
}}
QCheckBox::indicator:checked {{
    background-color: {COLORS['violet']};
    border-color: {COLORS['violet_dark']};
}}
QTabWidget::pane {{
    border: none;
    background: transparent;
}}
QTabBar::tab {{
    background-color: {COLORS['mist']};
    color: {COLORS['text_muted']};
    border: 1.5px solid {COLORS['lavender']};
    border-radius: 10px;
    padding: 5px 14px;
    margin-right: 6px;
    font-family: "Segoe UI";
    font-size: 9pt;
    font-weight: 600;
}}
QTabBar::tab:selected {{
    background-color: {COLORS['violet']};
    color: {COLORS['cloud']};
    border-color: {COLORS['violet']};
}}
"""


def _pixel_section_header(icon_name: str, text: str) -> QHBoxLayout:
    row = QHBoxLayout()
    row.setSpacing(6)
    icon_lbl = QLabel()
    icon_lbl.setPixmap(render_pixel_icon(icon_name, scale=2))
    icon_lbl.setFixedSize(24, 24)
    text_lbl = QLabel(text)
    text_lbl.setStyleSheet("font-weight: 700; font-size: 9.5pt;")
    row.addWidget(icon_lbl)
    row.addWidget(text_lbl)
    row.addStretch()
    return row


class CozyBaseDialog(QDialog):
    """Frameless rounded pastel popup card with soft lavender shadow & smooth fade-in."""

    def __init__(self, title: str, icon_name: str = "sparkle", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Dialog
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet(PASTEL_CARD_QSS)
        self._drag_pos = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)

        self.card = QFrame(self)
        self.card.setObjectName("CardContainer")
        shadow = QGraphicsDropShadowEffect(self.card)
        shadow.setBlurRadius(22)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(149, 117, 205, 85))
        self.card.setGraphicsEffect(shadow)
        outer.addWidget(self.card)

        card_outer = QVBoxLayout(self.card)
        card_outer.setContentsMargins(0, 0, 0, 0)
        card_outer.setSpacing(0)

        # Retro cozy purple title bar matching "Luna for Fakiah"
        title_bar = QFrame(self.card)
        title_bar.setObjectName("TitleBar")
        header = QHBoxLayout(title_bar)
        header.setContentsMargins(12, 8, 10, 8)
        header.setSpacing(8)
        icon_lbl = QLabel()
        icon_lbl.setPixmap(render_pixel_icon(icon_name, scale=2))
        icon_lbl.setFixedSize(22, 22)
        header.addWidget(icon_lbl)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("TitleLabel")
        header.addWidget(self.title_label)
        header.addStretch()

        close_btn = QPushButton("✕")
        close_btn.setObjectName("CloseButton")
        close_btn.setFixedSize(26, 26)
        close_btn.clicked.connect(self.close)
        header.addWidget(close_btn)
        card_outer.addWidget(title_bar)

        body = QWidget(self.card)
        self.card_layout = QVBoxLayout(body)
        self.card_layout.setContentsMargins(16, 14, 16, 16)
        self.card_layout.setSpacing(10)
        card_outer.addWidget(body)

        self._fade_anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade_anim.setDuration(220)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self._fade_anim.stop()
        self.setWindowOpacity(0.0)
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.start()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._drag_pos is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        self._drag_pos = None


class CareCardDialog(CozyBaseDialog):
    """Minimalist companion card ('Luna's Status ♡') showing stats and quick care actions."""

    def __init__(self, pet_window: LunaPetWindow) -> None:
        super().__init__(f"{pet_window.pet.name}'s Status ♡", icon_name="cat_mini", parent=pet_window)
        self.pet_window = pet_window
        self.setFixedWidth(320)

        top_row = QHBoxLayout()
        self.avatar_label = QLabel()
        self.avatar_label.setFixedSize(72, 72)
        self.avatar_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.avatar_label.setStyleSheet(
            f"background-color: {COLORS['mist']}; border-radius: 16px; border: 1.5px solid {COLORS['lavender']};"
        )
        top_row.addWidget(self.avatar_label)

        info_col = QVBoxLayout()
        info_col.setSpacing(4)
        self.name_label = QLabel()
        self.name_label.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.mood_badge = QLabel()
        self.mood_badge.setObjectName("BadgeLabel")
        self.interactions_label = QLabel()
        self.interactions_label.setObjectName("MutedLabel")

        info_col.addWidget(self.name_label)
        info_col.addWidget(self.mood_badge, alignment=Qt.AlignmentFlag.AlignLeft)
        info_col.addWidget(self.interactions_label)
        top_row.addLayout(info_col)
        top_row.addStretch()
        self.card_layout.addLayout(top_row)

        self.hunger_bar, self.hunger_pct = self._add_stat_bar("cat_mini", "Hunger", "#B388EB")
        self.happiness_bar, self.happiness_pct = self._add_stat_bar("heart_purple", "Happiness", "#C084FC")
        self.energy_bar, self.energy_pct = self._add_stat_bar("bolt", "Energy", "#9575CD")

        self.affection_bar, self.affection_pct = self._add_stat_bar("heart_lilac", "Affection", "#D991C1")
        self.level_label = QLabel()
        self.level_label.setObjectName("MutedLabel")
        self.card_layout.addWidget(self.level_label)

        btn_grid = QGridLayout()
        btn_grid.setSpacing(8)

        feed_btn = QPushButton("🐟 Feed")
        feed_btn.clicked.connect(self._do_feed)
        pet_btn = QPushButton("💜 Pet")
        pet_btn.clicked.connect(self._do_pet)
        play_btn = QPushButton("🧶 Play")
        play_btn.clicked.connect(self._do_play)
        self.sleep_btn = QPushButton("🌙 Sleep")
        self.sleep_btn.clicked.connect(self._do_sleep)

        btn_grid.addWidget(feed_btn, 0, 0)
        btn_grid.addWidget(pet_btn, 0, 1)
        btn_grid.addWidget(play_btn, 1, 0)
        btn_grid.addWidget(self.sleep_btn, 1, 1)
        self.card_layout.addLayout(btn_grid)

        survival_btn = QPushButton("🎓 Open Internship Survival Mode")
        survival_btn.setObjectName("PrimaryButton")
        survival_btn.clicked.connect(self.pet_window.open_internship_mode)
        self.card_layout.addWidget(survival_btn)

        self.refresh()

    def _add_stat_bar(self, icon_name: str, label_text: str, chunk_color: str) -> tuple[QProgressBar, QLabel]:
        outer = QHBoxLayout()
        outer.setSpacing(8)
        ic = QLabel()
        ic.setPixmap(render_pixel_icon(icon_name, scale=2))
        ic.setFixedSize(24, 24)
        outer.addWidget(ic)

        col = QVBoxLayout()
        col.setSpacing(2)
        head = QHBoxLayout()
        lbl = QLabel(label_text)
        lbl.setStyleSheet("font-size: 9pt; font-weight: 700;")
        pct = QLabel("0%")
        pct.setStyleSheet(f"font-size: 8.5pt; font-weight: 600; color: {COLORS['text_muted']};")
        head.addWidget(lbl)
        head.addStretch()
        head.addWidget(pct)
        col.addLayout(head)

        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setTextVisible(False)
        bar.setFixedHeight(10)
        bar.setStyleSheet(
            f"QProgressBar::chunk {{ background-color: {chunk_color}; border-radius: 5px; }}"
        )
        col.addWidget(bar)
        outer.addLayout(col)
        self.card_layout.addLayout(outer)
        return bar, pct

    def _do_feed(self) -> None:
        self.pet_window.feed_pet()
        self.refresh()

    def _do_pet(self) -> None:
        self.pet_window.pet_cat()
        self.refresh()

    def _do_play(self) -> None:
        self.pet_window.play_with_pet()
        self.refresh()

    def _do_sleep(self) -> None:
        self.pet_window.toggle_sleep()
        self.refresh()

    def refresh(self) -> None:
        pet = self.pet_window.pet
        self.title_label.setText(f"{pet.name}'s Status ♡")
        self.name_label.setText(pet.name)
        self.mood_badge.setText(pet.mood_label())

        next_info = pet.next_unlock_info()
        if next_info:
            acc, rem = next_info
            self.interactions_label.setText(
                f"Cuddles: {pet.total_interactions} • {rem} more for {acc['icon']}"
            )
        else:
            self.interactions_label.setText(
                f"Cuddles: {pet.total_interactions} • All gifts unlocked! ✨"
            )

        self.hunger_bar.setValue(pet.hunger)
        self.hunger_pct.setText(f"{pet.hunger}%")
        affection = min(100, 5 * pet.internship.data.get("total_pets", 0))
        self.affection_bar.setValue(affection)
        self.affection_pct.setText(f"{affection}%")
        xp = pet.total_interactions * 10
        self.level_label.setText(f"Level {1 + xp // 100} · {xp} XP")
        self.happiness_bar.setValue(pet.happiness)
        self.happiness_pct.setText(f"{pet.happiness}%")
        self.energy_bar.setValue(pet.energy)
        self.energy_pct.setText(f"{pet.energy}%")

        self.sleep_btn.setText("☀️ Wake Up" if pet.state == "sleeping" else "🌙 Sleep")
        pm = render_frame(pet.state, 0, accessory=pet.equipped_accessory, scale=2)
        self.avatar_label.setPixmap(pm)


class FocusDialog(CozyBaseDialog):
    """Controls for the shared Pomodoro timer."""

    def __init__(self, pet_window: LunaPetWindow) -> None:
        super().__init__("Focus Mode", icon_name="clock", parent=pet_window)
        self.pet_window = pet_window
        self.timer = pet_window.pet.internship
        self.status = QLabel()
        self.count = QLabel()
        self.card_layout.addWidget(self.status)
        self.card_layout.addWidget(self.count)

        for mode, key, title in (
            ("focus", "focus_minutes", "Focus"),
            ("break", "short_break_minutes", "Short break"),
        ):
            row = QHBoxLayout()
            row.addWidget(QLabel(title))
            minutes = QSpinBox()
            minutes.setRange(1, 180)
            minutes.setSuffix(" min")
            minutes.setValue(self.timer.pomodoro_minutes(mode))
            minutes.valueChanged.connect(
                lambda value, field=key: self._save_option(field, value)
            )
            row.addWidget(minutes)
            self.card_layout.addLayout(row)

        sound = QCheckBox("Play a sound when a session ends")
        sound.setChecked(self.timer.data.get("focus_sound", False))
        sound.toggled.connect(lambda value: self._save_option("focus_sound", value))
        self.card_layout.addWidget(sound)

        actions = QHBoxLayout()
        self.toggle = QPushButton()
        self.toggle.clicked.connect(self._toggle_timer)
        actions.addWidget(self.toggle)
        reset = QPushButton("Reset")
        reset.clicked.connect(pet_window.reset_pomodoro)
        actions.addWidget(reset)
        self.card_layout.addLayout(actions)
        self.refresh_timer = QTimer(self, interval=200)
        self.refresh_timer.timeout.connect(self.refresh)
        self.refresh_timer.start()
        self.refresh()

    def _save_option(self, key: str, value: int | bool) -> None:
        mode = self.timer.pomo_mode
        untouched = (
            not self.timer.pomo_running
            and self.timer.pomo_remaining_seconds == self.timer.pomodoro_minutes(mode) * 60
        )
        self.timer.data[key] = value
        if untouched:
            self.timer.reset_pomodoro(mode)
        self.pet_window.pet.save()
        self.refresh()

    def _toggle_timer(self) -> None:
        if self.timer.pomo_running:
            self.pet_window.pause_pomodoro()
        else:
            self.pet_window.start_pomodoro()
        self.refresh()

    def refresh(self) -> None:
        mode = self.timer.pomo_mode
        elapsed = self.timer.pomo_remaining_seconds < self.timer.pomodoro_minutes(mode) * 60
        phase = "Focus" if mode == "focus" else "Short break"
        self.status.setText(f"{phase}  {self.timer.format_mmss(self.timer.pomo_remaining_seconds)}")
        self.count.setText(f"Sessions completed  {self.timer.data.get('total_pomodoros', 0)}")
        self.toggle.setText("Pause" if self.timer.pomo_running else "Resume" if elapsed else "Start")


class TasksDialog(CozyBaseDialog):
    """Local task list with optional deadlines and daily completion count."""

    def __init__(self, pet_window: LunaPetWindow) -> None:
        super().__init__("My Tasks", icon_name="calendar", parent=pet_window)
        self.pet_window = pet_window
        self.tasks = pet_window.pet.tasks
        self.progress = QLabel()
        self.card_layout.addWidget(self.progress)
        self.items = QListWidget()
        self.items.currentRowChanged.connect(self._load_task)
        self.card_layout.addWidget(self.items)
        self.title = QLineEdit(placeholderText="Task name", maxLength=150)
        self.card_layout.addWidget(self.title)
        self.has_deadline = QCheckBox("Deadline")
        self.deadline = QDateEdit(QDate.currentDate(), calendarPopup=True)
        self.has_deadline.toggled.connect(self.deadline.setEnabled)
        deadline_row = QHBoxLayout()
        deadline_row.addWidget(self.has_deadline)
        deadline_row.addWidget(self.deadline)
        self.card_layout.addLayout(deadline_row)
        actions = QHBoxLayout()
        for label, callback in (
            ("New", lambda: self.items.setCurrentRow(-1)),
            ("Save", self._save),
            ("Done / Undo", self._toggle_done),
            ("Delete", self._delete),
        ):
            button = QPushButton(label)
            button.clicked.connect(callback)
            actions.addWidget(button)
        self.card_layout.addLayout(actions)
        self._refresh()

    def _load_task(self, row: int) -> None:
        task = self.tasks[row] if 0 <= row < len(self.tasks) else {}
        self.title.setText(task.get("title", ""))
        deadline = QDate.fromString(task.get("deadline", ""), Qt.DateFormat.ISODate)
        self.has_deadline.setChecked(deadline.isValid())
        self.deadline.setEnabled(deadline.isValid())
        self.deadline.setDate(deadline if deadline.isValid() else QDate.currentDate())

    def _refresh(self, selected: int = -1) -> None:
        self.items.blockSignals(True)
        self.items.clear()
        for task in self.tasks:
            mark = "[x]" if task["completed"] else "[ ]"
            deadline = f" ({task['deadline']})" if task["deadline"] else ""
            self.items.addItem(f"{mark} {task['title']}{deadline}")
        self.items.setCurrentRow(selected)
        self.items.blockSignals(False)
        self._load_task(selected)
        today = date.today().isoformat()
        self.progress.setText(f"Completed today  {sum(t['completed'] == today for t in self.tasks)}")

    def _save(self) -> None:
        title = self.title.text().strip()
        if not title:
            return
        row = self.items.currentRow()
        if row < 0:
            row = len(self.tasks)
            self.tasks.append({"completed": ""})
        deadline = self.deadline.date().toString(Qt.DateFormat.ISODate) if self.has_deadline.isChecked() else ""
        self.tasks[row].update(title=title, deadline=deadline)
        self.pet_window.pet.save()
        self._refresh(row)

    def _toggle_done(self) -> None:
        row = self.items.currentRow()
        if row < 0:
            return
        task = self.tasks[row]
        task["completed"] = "" if task["completed"] else date.today().isoformat()
        self.pet_window.pet.save()
        self._refresh(row)
        if task["completed"]:
            self.pet_window.celebrate_task()

    def _delete(self) -> None:
        row = self.items.currentRow()
        if row >= 0:
            self.tasks.pop(row)
            self.pet_window.pet.save()
            self._refresh()


class MoodJournalDialog(CozyBaseDialog):
    """Private daily journal with a color-coded monthly calendar."""

    MOODS = {
        "Happy": "#E0BBE4", "Calm": "#F3E8FF", "Tired": "#D5C6EE",
        "Stressed": "#BA9AD8", "Sad": "#C1B0EA", "Motivated": "#D9A9EC",
    }

    def __init__(self, pet_window: LunaPetWindow) -> None:
        super().__init__("Mood Tracker", icon_name="calendar", parent=pet_window)
        self.pet_window = pet_window
        self.entries = pet_window.pet.mood_journal
        self.calendar = QCalendarWidget()
        self.calendar.setMaximumDate(QDate.currentDate())
        self.card_layout.addWidget(self.calendar)
        self.mood = QComboBox()
        self.mood.addItems(self.MOODS)
        self.card_layout.addWidget(self.mood)
        self.note = QLineEdit(placeholderText="Personal note (optional)", maxLength=240)
        self.card_layout.addWidget(self.note)
        save = QPushButton("Save mood")
        save.clicked.connect(self._save)
        self.card_layout.addWidget(save)
        self.calendar.selectionChanged.connect(self._load)
        for day, entry in self.entries.items():
            self._color_day(day, entry["mood"])
        self._load()

    def _day(self) -> str:
        return self.calendar.selectedDate().toString(Qt.DateFormat.ISODate)

    def _color_day(self, day: str, mood: str) -> None:
        from PySide6.QtGui import QTextCharFormat

        date_value = QDate.fromString(day, Qt.DateFormat.ISODate)
        if date_value.isValid() and mood in self.MOODS:
            style = QTextCharFormat()
            style.setBackground(QColor(self.MOODS[mood]))
            self.calendar.setDateTextFormat(date_value, style)

    def _load(self) -> None:
        entry = self.entries.get(self._day(), {})
        self.mood.setCurrentIndex(max(0, self.mood.findText(entry.get("mood", ""))))
        self.note.setText(entry.get("note", ""))

    def _save(self) -> None:
        day, mood = self._day(), self.mood.currentText()
        self.entries[day] = {"mood": mood, "note": self.note.text().strip()}
        self._color_day(day, mood)
        self.pet_window.pet.save()
        self.pet_window.speak("Luna teman awak, Fakiah. One step at a time ♡")


class InternshipDialog(CozyBaseDialog):
    """Internship Survival Mode hub: countdowns, work timer, Pomodoro, mood tracker & badges."""

    def __init__(self, pet_window: LunaPetWindow) -> None:
        super().__init__("Internship Survival Mode", icon_name="trophy", parent=pet_window)
        self.pet_window = pet_window
        self.setFixedWidth(400)

        self.tabs = QTabWidget()
        self.card_layout.addWidget(self.tabs)

        # --- Tab 1: Countdowns & Timers ---
        timers_tab = QWidget()
        t_layout = QVBoxLayout(timers_tab)
        t_layout.setContentsMargins(0, 8, 0, 0)
        t_layout.setSpacing(10)

        # 3-pill countdown row
        pills_row = QHBoxLayout()
        pills_row.setSpacing(8)
        self.intern_days_lbl = self._make_countdown_pill(pills_row, "calendar", "Intern End")
        self.payday_days_lbl = self._make_countdown_pill(pills_row, "coin", "Payday")
        self.streak_lbl = self._make_countdown_pill(pills_row, "trophy", "Streak")
        t_layout.addLayout(pills_row)

        # Work Timer card
        work_card = QFrame()
        work_card.setObjectName("WhiteTile")
        w_lay = QVBoxLayout(work_card)
        w_lay.setContentsMargins(12, 10, 12, 10)
        w_lay.setSpacing(6)
        w_header = _pixel_section_header("clock", "Work Timer")
        self.overtime_badge = QLabel("Normal")
        self.overtime_badge.setObjectName("BadgeLabel")
        w_header.addWidget(self.overtime_badge)
        w_lay.addLayout(w_header)

        self.work_time_lbl = QLabel("00:00:00")
        self.work_time_lbl.setObjectName("TimerDisplay")
        self.work_time_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        w_lay.addWidget(self.work_time_lbl)

        w_btns = QHBoxLayout()
        self.work_start_btn = QPushButton("▶ Start")
        self.work_start_btn.setObjectName("PrimaryButton")
        self.work_start_btn.clicked.connect(self.pet_window.start_work_timer)

        self.work_pause_btn = QPushButton("⏸ Pause")
        self.work_pause_btn.clicked.connect(self.pet_window.pause_work_timer)

        self.work_finish_btn = QPushButton("✅ Finish")
        self.work_finish_btn.clicked.connect(self.pet_window.finish_work_timer)

        w_btns.addWidget(self.work_start_btn)
        w_btns.addWidget(self.work_pause_btn)
        w_btns.addWidget(self.work_finish_btn)
        w_lay.addLayout(w_btns)
        t_layout.addWidget(work_card)

        # Pomodoro 25/5 card
        pomo_card = QFrame()
        pomo_card.setObjectName("WhiteTile")
        p_lay = QVBoxLayout(pomo_card)
        p_lay.setContentsMargins(12, 10, 12, 10)
        p_lay.setSpacing(6)
        p_header = _pixel_section_header("sparkle", "Pomodoro Mode")
        self.pomo_mode_badge = QLabel("Focus 🍅")
        self.pomo_mode_badge.setObjectName("BadgeLabel")
        p_header.addWidget(self.pomo_mode_badge)
        p_lay.addLayout(p_header)

        self.pomo_time_lbl = QLabel("25:00")
        self.pomo_time_lbl.setObjectName("TimerDisplay")
        self.pomo_time_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        p_lay.addWidget(self.pomo_time_lbl)

        p_btns = QHBoxLayout()
        self.pomo_start_btn = QPushButton("▶ Start")
        self.pomo_start_btn.setObjectName("PrimaryButton")
        self.pomo_start_btn.clicked.connect(self.pet_window.start_pomodoro)

        self.pomo_pause_btn = QPushButton("⏸ Pause")
        self.pomo_pause_btn.clicked.connect(self.pet_window.pause_pomodoro)

        self.pomo_reset_btn = QPushButton("↺ Reset")
        self.pomo_reset_btn.clicked.connect(self.pet_window.reset_pomodoro)

        p_btns.addWidget(self.pomo_start_btn)
        p_btns.addWidget(self.pomo_pause_btn)
        p_btns.addWidget(self.pomo_reset_btn)
        p_lay.addLayout(p_btns)
        t_layout.addWidget(pomo_card)

        self.tabs.addTab(timers_tab, "⏱️ Survival & Timers")

        # --- Tab 2: Daily Mood & Mini Achievements ---
        mood_tab = QWidget()
        m_layout = QVBoxLayout(mood_tab)
        m_layout.setContentsMargins(0, 8, 0, 0)
        m_layout.setSpacing(10)

        # Daily Mood Tracker
        mood_card = QFrame()
        mood_card.setObjectName("WhiteTile")
        mc_lay = QVBoxLayout(mood_card)
        mc_lay.setContentsMargins(12, 10, 12, 10)
        mc_lay.setSpacing(6)
        mc_lay.addLayout(_pixel_section_header("heart_purple", "Daily Mood Tracker"))

        self.mood_status_lbl = QLabel("How are you surviving today?")
        self.mood_status_lbl.setObjectName("MutedLabel")
        mc_lay.addWidget(self.mood_status_lbl)

        mood_grid = QGridLayout()
        mood_grid.setSpacing(6)
        self._mood_buttons: dict[str, QPushButton] = {}
        for idx, m in enumerate(MOOD_OPTIONS):
            btn = QPushButton(f"{m['icon']} {m['label']}")
            btn.clicked.connect(lambda _checked=False, mid=m["id"]: self._select_mood(mid))
            self._mood_buttons[m["id"]] = btn
            r, c = divmod(idx, 2)
            mood_grid.addWidget(btn, r, c)
        mc_lay.addLayout(mood_grid)
        m_layout.addWidget(mood_card)

        # Mini Achievements
        ach_card = QFrame()
        ach_card.setObjectName("WhiteTile")
        ac_lay = QVBoxLayout(ach_card)
        ac_lay.setContentsMargins(12, 10, 12, 10)
        ac_lay.setSpacing(6)
        ac_lay.addLayout(_pixel_section_header("trophy", "Mini Achievements"))

        self.ach_grid = QGridLayout()
        self.ach_grid.setSpacing(6)
        ac_lay.addLayout(self.ach_grid)
        m_layout.addWidget(ach_card)

        self.tabs.addTab(mood_tab, "💜 Mood & Badges")
        self.refresh()

    def _make_countdown_pill(self, parent_row: QHBoxLayout, icon_name: str, caption: str) -> QLabel:
        tile = QFrame()
        tile.setObjectName("SoftTile")
        v = QVBoxLayout(tile)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(2)

        top = QHBoxLayout()
        top.setSpacing(4)
        ic = QLabel()
        ic.setPixmap(render_pixel_icon(icon_name, scale=2))
        ic.setFixedSize(22, 22)
        cap = QLabel(caption)
        cap.setObjectName("MutedLabel")
        top.addWidget(ic)
        top.addWidget(cap)
        top.addStretch()
        v.addLayout(top)

        val = QLabel("--")
        val.setObjectName("BigNumber")
        val.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(val)
        parent_row.addWidget(tile)
        return val

    def _select_mood(self, mood_id: str) -> None:
        self.pet_window.log_daily_mood(mood_id)
        self.refresh()

    def refresh(self) -> None:
        intern = self.pet_window.pet.internship

        days_left = intern.days_until_internship_end()
        if days_left > 0:
            self.intern_days_lbl.setText(f"{days_left}d")
        elif days_left == 0:
            self.intern_days_lbl.setText("FREE! 🎉")
        else:
            self.intern_days_lbl.setText("Done! ✨")

        pay_days = intern.days_until_payday()
        self.payday_days_lbl.setText("TODAY! 💸" if pay_days == 0 else f"{pay_days}d")

        streak = int(intern.data.get("survival_streak", 0))
        self.streak_lbl.setText(f"{streak}d 🔥")

        # Work timer
        self.work_time_lbl.setText(intern.format_duration(intern.work_elapsed_seconds))
        self.work_start_btn.setEnabled(not intern.work_running)
        self.work_pause_btn.setEnabled(intern.work_running)
        self.work_finish_btn.setEnabled(intern.work_elapsed_seconds > 0 or intern.work_running)

        if intern.is_overtime():
            self.overtime_badge.setText("Overtime! 😭")
            self.overtime_badge.setStyleSheet(
                f"background-color: {COLORS['blush']}; color: {COLORS['text_primary']}; "
                "border-radius: 10px; padding: 3px 10px; font-size: 8.5pt; font-weight: 700;"
            )
        else:
            limit = intern.data.get("work_hours_limit", 8.0)
            self.overtime_badge.setText(f"Goal: {limit:g}h")
            self.overtime_badge.setStyleSheet("")

        # Pomodoro
        self.pomo_time_lbl.setText(intern.format_mmss(intern.pomo_remaining_seconds))
        self.pomo_mode_badge.setText("Focus 🍅" if intern.pomo_mode == "focus" else "Break ☕")
        self.pomo_start_btn.setEnabled(not intern.pomo_running)
        self.pomo_pause_btn.setEnabled(intern.pomo_running)

        # Mood buttons
        today_mood = intern.get_today_mood()
        if today_mood:
            self.mood_status_lbl.setText(f"Today's mood: {today_mood['icon']} {today_mood['label']}")
        else:
            self.mood_status_lbl.setText("Pick your mood today — Luna will cheer you up 💜")

        for mid, btn in self._mood_buttons.items():
            is_selected = today_mood is not None and today_mood["id"] == mid
            btn.setObjectName("PrimaryButton" if is_selected else "")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        # Achievements grid
        while self.ach_grid.count():
            item = self.ach_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        unlocked_ids = set(intern.data.get("unlocked_achievements", []))
        for idx, ach in enumerate(ACHIEVEMENTS):
            unlocked = ach["id"] in unlocked_ids
            badge = QFrame()
            bg = COLORS["mist"] if unlocked else COLORS["cloud"]
            border = COLORS["violet"] if unlocked else COLORS["lavender"]
            badge.setStyleSheet(
                f"QFrame {{ background-color: {bg}; border: 1.5px solid {border}; border-radius: 12px; }}"
            )
            bv = QVBoxLayout(badge)
            bv.setContentsMargins(8, 6, 8, 6)
            bv.setSpacing(2)

            title = QLabel(f"{ach['icon']} {ach['name']}" if unlocked else f"🔒 {ach['name']}")
            title.setStyleSheet("font-size: 8.5pt; font-weight: 700; border: none;")
            desc = QLabel(ach["description"])
            desc.setWordWrap(True)
            desc.setStyleSheet(f"font-size: 7.5pt; color: {COLORS['text_muted']}; border: none;")
            bv.addWidget(title)
            bv.addWidget(desc)

            r, c = divmod(idx, 2)
            self.ach_grid.addWidget(badge, r, c)


class WardrobeDialog(CozyBaseDialog):
    """Cozy pastel wardrobe for equipping unlocked accessories."""

    def __init__(self, pet_window: LunaPetWindow) -> None:
        super().__init__("Luna's Wardrobe", icon_name="sparkle", parent=pet_window)
        self.pet_window = pet_window
        self.setFixedWidth(360)

        self.subtitle = QLabel()
        self.subtitle.setObjectName("MutedLabel")
        self.subtitle.setWordWrap(True)
        self.card_layout.addWidget(self.subtitle)

        self.grid_widget = QWidget()
        self.grid_layout = QGridLayout(self.grid_widget)
        self.grid_layout.setSpacing(10)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.card_layout.addWidget(self.grid_widget)

        self._rebuild_items()

    def _rebuild_items(self) -> None:
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        pet = self.pet_window.pet
        self.subtitle.setText(
            f"Care for {pet.name} (feed, pet, play) to unlock cozy pixel accessories! "
            f"Total interactions: {pet.total_interactions} 💜"
        )

        for idx, acc in enumerate(ACCESSORIES):
            acc_id = acc["id"]
            unlocked = acc_id in pet.unlocked_accessories
            equipped = pet.equipped_accessory == acc_id

            tile = QFrame()
            border_color = COLORS["violet"] if equipped else COLORS["lavender"]
            bg_color = COLORS["mist"] if equipped else "#FFFFFF"
            tile.setStyleSheet(
                f"QFrame {{ background-color: {bg_color}; border: 2px solid {border_color}; border-radius: 14px; }}"
            )
            vbox = QVBoxLayout(tile)
            vbox.setContentsMargins(8, 8, 8, 8)
            vbox.setSpacing(4)

            preview = QLabel()
            preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
            preview_state = STATE_HAPPY if equipped else STATE_IDLE
            pm = render_frame(preview_state, 0, accessory=acc_id, scale=2)
            preview.setPixmap(pm)
            vbox.addWidget(preview)

            name_lbl = QLabel(f"{acc['icon']} {acc['name']}")
            name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            name_lbl.setStyleSheet("font-size: 8.5pt; font-weight: 700; border: none;")
            vbox.addWidget(name_lbl)

            btn = QPushButton()
            if equipped:
                btn.setText("Wearing 💜")
                btn.setEnabled(False)
            elif unlocked:
                btn.setText("Wear")
                btn.setObjectName("PrimaryButton")
                btn.clicked.connect(lambda _checked=False, aid=acc_id: self._equip(aid))
            else:
                remaining = max(0, acc["unlock_at"] - pet.total_interactions)
                btn.setText(f"🔒 {remaining} more")
                btn.setEnabled(False)
            vbox.addWidget(btn)

            row, col = divmod(idx, 2)
            self.grid_layout.addWidget(tile, row, col)

    def _equip(self, accessory_id: str) -> None:
        if self.pet_window.equip_accessory(accessory_id):
            self._rebuild_items()


class SettingsDialog(CozyBaseDialog):
    """Adorable pastel lavender settings popup with pixel-art icons & configurable reminders."""

    def __init__(self, pet_window: LunaPetWindow, initial_tab: int = 0) -> None:
        super().__init__("LunaPet Settings", icon_name="gear", parent=pet_window)
        self.pet_window = pet_window
        self.setFixedWidth(420)

        pet = pet_window.pet
        s = pet.settings
        intern = pet.internship.data
        self._scheduled_items: list[dict] = [dict(item) for item in pet.scheduled_messages]

        self.tabs = QTabWidget()
        tabs = self.tabs
        self.card_layout.addWidget(tabs)

        # --- Tab 1: Companion & Reminders ---
        gen_tab = QWidget()
        g_lay = QVBoxLayout(gen_tab)
        g_lay.setContentsMargins(0, 8, 0, 0)
        g_lay.setSpacing(8)

        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("🐾 Pet Name:"))
        self.name_input = QLineEdit(pet.name)
        self.name_input.setMaxLength(24)
        self.name_input.setPlaceholderText("Luna")
        name_row.addWidget(self.name_input)
        g_lay.addLayout(name_row)

        g_lay.addLayout(_pixel_section_header("water", "Optional Cozy Reminders"))

        break_row = QHBoxLayout()
        self.break_cb = QCheckBox("Break reminder every")
        self.break_cb.setChecked(bool(s.get("break_reminder_enabled", True)))
        self.break_spin = QSpinBox()
        self.break_spin.setRange(1, 240)
        self.break_spin.setSuffix(" min")
        self.break_spin.setValue(int(s.get("break_interval_minutes", 45)))
        break_row.addWidget(self.break_cb)
        break_row.addWidget(self.break_spin)
        g_lay.addLayout(break_row)

        hydro_row = QHBoxLayout()
        self.hydro_cb = QCheckBox("Hydration reminder every")
        self.hydro_cb.setChecked(bool(s.get("hydration_reminder_enabled", True)))
        self.hydro_spin = QSpinBox()
        self.hydro_spin.setRange(1, 240)
        self.hydro_spin.setSuffix(" min")
        self.hydro_spin.setValue(int(s.get("hydration_interval_minutes", 30)))
        hydro_row.addWidget(self.hydro_cb)
        hydro_row.addWidget(self.hydro_spin)
        g_lay.addLayout(hydro_row)

        g_lay.addLayout(_pixel_section_header("sparkle", "Desktop Companion"))

        self.on_top_cb = QCheckBox("Keep pet always on top of windows")
        self.on_top_cb.setChecked(bool(s.get("always_on_top", True)))
        g_lay.addWidget(self.on_top_cb)

        self.walk_cb = QCheckBox("Let pet wander around the screen")
        self.walk_cb.setChecked(bool(s.get("random_walk_enabled", True)))
        g_lay.addWidget(self.walk_cb)

        self.speech_cb = QCheckBox("Random motivational speech bubbles")
        self.speech_cb.setChecked(bool(s.get("random_speech_enabled", True)))
        g_lay.addWidget(self.speech_cb)

        self.insistent_cb = QCheckBox("🔔 Peringatan memaksa (Popup tengah skrin + Snooze)")
        self.insistent_cb.setChecked(bool(s.get("insistent_reminders", True)))
        g_lay.addWidget(self.insistent_cb)

        self.sound_cb = QCheckBox("🔊 Bunyi chime bila tiba masa peringatan")
        self.sound_cb.setChecked(bool(s.get("reminder_sound_enabled", True)))
        g_lay.addWidget(self.sound_cb)

        self.startup_cb = QCheckBox("Launch LunaPet on Windows startup")
        self.startup_cb.setChecked(bool(s.get("launch_on_startup", False)))
        g_lay.addWidget(self.startup_cb)

        tabs.addTab(gen_tab, "💜 Companion")

        # --- Tab 2: Internship Survival Config ---
        int_tab = QWidget()
        i_lay = QVBoxLayout(int_tab)
        i_lay.setContentsMargins(0, 8, 0, 0)
        i_lay.setSpacing(10)

        i_lay.addLayout(_pixel_section_header("calendar", "Internship Dates & Payday"))

        end_row = QHBoxLayout()
        end_row.addWidget(QLabel("🎓 Internship End Date:"))
        self.end_date_edit = QDateEdit()
        self.end_date_edit.setCalendarPopup(True)
        self.end_date_edit.setDisplayFormat("yyyy-MM-dd")
        try:
            parsed_end = date.fromisoformat(intern.get("end_date", ""))
        except ValueError:
            parsed_end = date.today()
        self.end_date_edit.setDate(QDate(parsed_end.year, parsed_end.month, parsed_end.day))
        end_row.addWidget(self.end_date_edit)
        i_lay.addLayout(end_row)

        pay_row = QHBoxLayout()
        pay_row.addWidget(QLabel("💸 Allowance Payday (Day):"))
        self.payday_spin = QSpinBox()
        self.payday_spin.setRange(1, 31)
        self.payday_spin.setValue(int(intern.get("payday_day", 28)))
        pay_row.addWidget(self.payday_spin)
        i_lay.addLayout(pay_row)

        i_lay.addLayout(_pixel_section_header("clock", "Work Hours & Overtime"))

        hrs_row = QHBoxLayout()
        hrs_row.addWidget(QLabel("⏰ Daily Work Hours:"))
        self.work_hours_spin = QDoubleSpinBox()
        self.work_hours_spin.setRange(0.5, 24.0)
        self.work_hours_spin.setSingleStep(0.5)
        self.work_hours_spin.setSuffix(" hrs")
        self.work_hours_spin.setValue(float(intern.get("work_hours_limit", 8.0)))
        hrs_row.addWidget(self.work_hours_spin)
        i_lay.addLayout(hrs_row)

        self.overtime_cb = QCheckBox("Funny overtime alerts when past work hours")
        self.overtime_cb.setChecked(bool(intern.get("overtime_alerts_enabled", True)))
        i_lay.addWidget(self.overtime_cb)
        i_lay.addStretch()

        tabs.addTab(int_tab, "🎓 Internship")

        # --- Tab 3: Scheduled Time-Based Messages (Mesej Ikut Masa) ---
        sched_tab = QWidget()
        sc_lay = QVBoxLayout(sched_tab)
        sc_lay.setContentsMargins(0, 8, 0, 0)
        sc_lay.setSpacing(8)
        sc_lay.addLayout(_pixel_section_header("clock", "Mesej Ikut Masa (Scheduled Messages)"))

        hint = QLabel("Tetapkan masa (24 jam) & mesej yang Luna akan ucap setiap hari 💜")
        hint.setObjectName("MutedLabel")
        hint.setWordWrap(True)
        sc_lay.addWidget(hint)

        add_row = QHBoxLayout()
        add_row.setSpacing(6)
        self.sched_time_edit = QTimeEdit(QTime(9, 0))
        self.sched_time_edit.setDisplayFormat("HH:mm")
        self.sched_time_edit.setFixedWidth(74)
        self.sched_msg_input = QLineEdit()
        self.sched_msg_input.setMaxLength(140)
        self.sched_msg_input.setPlaceholderText("Contoh: Minum air / Rehat / Balik kerja~")
        self.sched_msg_input.returnPressed.connect(self._add_scheduled_message)
        add_btn = QPushButton("+ Tambah")
        add_btn.setObjectName("PrimaryButton")
        add_btn.clicked.connect(self._add_scheduled_message)
        add_row.addWidget(self.sched_time_edit)
        add_row.addWidget(self.sched_msg_input)
        add_row.addWidget(add_btn)
        sc_lay.addLayout(add_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedHeight(195)
        scroll.setStyleSheet(
            f"QScrollArea {{ background: transparent; border: 1.5px solid {COLORS['lavender']}; border-radius: 12px; }}"
        )
        self._sched_list_widget = QWidget()
        self._sched_list_widget.setStyleSheet("background: transparent;")
        self._sched_list_layout = QVBoxLayout(self._sched_list_widget)
        self._sched_list_layout.setContentsMargins(6, 6, 6, 6)
        self._sched_list_layout.setSpacing(6)
        scroll.setWidget(self._sched_list_widget)
        sc_lay.addWidget(scroll)

        self._rebuild_scheduled_list()
        tabs.addTab(sched_tab, "⏰ Mesej Masa")

        if 0 <= initial_tab < tabs.count():
            tabs.setCurrentIndex(initial_tab)

        # Save / Cancel buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        save_btn = QPushButton("Save 💜")
        save_btn.setObjectName("PrimaryButton")
        save_btn.clicked.connect(self._save)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(save_btn)
        self.card_layout.addLayout(btn_row)

    def _add_scheduled_message(self) -> None:
        text = self.sched_msg_input.text().strip()
        if not text:
            return
        t = self.sched_time_edit.time()
        hhmm = f"{t.hour():02d}:{t.minute():02d}"
        self._scheduled_items.append({"time": hhmm, "message": text, "enabled": True})
        self._scheduled_items.sort(key=lambda item: item["time"])
        self.sched_msg_input.clear()
        self._rebuild_scheduled_list()

    def _toggle_scheduled_item(self, index: int, checked: bool) -> None:
        if 0 <= index < len(self._scheduled_items):
            self._scheduled_items[index]["enabled"] = bool(checked)

    def _delete_scheduled_item(self, index: int) -> None:
        if 0 <= index < len(self._scheduled_items):
            self._scheduled_items.pop(index)
            self._rebuild_scheduled_list()

    def _rebuild_scheduled_list(self) -> None:
        while self._sched_list_layout.count():
            item = self._sched_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not self._scheduled_items:
            empty = QLabel("Belum ada mesej ikut masa. Tambah satu di atas! ✨")
            empty.setObjectName("MutedLabel")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._sched_list_layout.addWidget(empty)
            self._sched_list_layout.addStretch()
            return

        for idx, entry in enumerate(self._scheduled_items):
            row_frame = QFrame()
            row_frame.setStyleSheet(
                f"QFrame {{ background-color: #FFFFFF; border: 1px solid {COLORS['lavender']}; border-radius: 10px; }}"
            )
            r_lay = QHBoxLayout(row_frame)
            r_lay.setContentsMargins(8, 5, 6, 5)
            r_lay.setSpacing(6)

            cb = QCheckBox()
            cb.setChecked(bool(entry.get("enabled", True)))
            cb.toggled.connect(lambda checked, i=idx: self._toggle_scheduled_item(i, checked))
            r_lay.addWidget(cb)

            time_badge = QLabel(entry["time"])
            time_badge.setObjectName("BadgeLabel")
            time_badge.setFixedWidth(54)
            time_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            r_lay.addWidget(time_badge)

            msg_lbl = QLabel(entry["message"])
            msg_lbl.setWordWrap(True)
            msg_lbl.setStyleSheet("font-size: 8.5pt; border: none;")
            r_lay.addWidget(msg_lbl, 1)

            del_btn = QPushButton("✕")
            del_btn.setFixedSize(24, 24)
            del_btn.setStyleSheet(
                f"QPushButton {{ background: transparent; border: none; color: {COLORS['text_muted']}; font-weight: 700; padding: 0; }}"
                f"QPushButton:hover {{ background-color: {COLORS['mist']}; color: {COLORS['violet_dark']}; border-radius: 6px; }}"
            )
            del_btn.clicked.connect(lambda _checked=False, i=idx: self._delete_scheduled_item(i))
            r_lay.addWidget(del_btn)

            self._sched_list_layout.addWidget(row_frame)

        self._sched_list_layout.addStretch()

    def _save(self) -> None:
        qd = self.end_date_edit.date()
        end_iso = f"{qd.year():04d}-{qd.month():02d}-{qd.day():02d}"
        self.pet_window.apply_settings(
            name=self.name_input.text(),
            always_on_top=self.on_top_cb.isChecked(),
            break_enabled=self.break_cb.isChecked(),
            break_minutes=self.break_spin.value(),
            hydration_enabled=self.hydro_cb.isChecked(),
            hydration_minutes=self.hydro_spin.value(),
            random_walk_enabled=self.walk_cb.isChecked(),
            random_speech_enabled=self.speech_cb.isChecked(),
            launch_on_startup=self.startup_cb.isChecked(),
            insistent_reminders=self.insistent_cb.isChecked(),
            reminder_sound_enabled=self.sound_cb.isChecked(),
            internship_end_date=end_iso,
            payday_day=self.payday_spin.value(),
            work_hours_limit=self.work_hours_spin.value(),
            overtime_alerts_enabled=self.overtime_cb.isChecked(),
            scheduled_messages=self._scheduled_items,
        )
        self.accept()


class WelcomeDialog(CozyBaseDialog):
    """Adorable 'Hi, Fakiah! ♡' welcome card shown on first launch."""

    def __init__(self, pet_window: LunaPetWindow) -> None:
        super().__init__(f"{pet_window.pet.name} ♡", icon_name="cat_mini", parent=pet_window)
        self.pet_window = pet_window
        self.setFixedWidth(340)

        cat_lbl = QLabel()
        cat_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cat_lbl.setPixmap(render_frame(STATE_LOVE, 0, accessory=pet_window.pet.equipped_accessory, scale=3))
        self.card_layout.addWidget(cat_lbl)

        hi_lbl = QLabel(f"Hi, {DEFAULT_OWNER_NAME}! ♡")
        hi_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hi_lbl.setStyleSheet(f"font-size: 16pt; font-weight: 800; color: {COLORS['text_primary']};")
        self.card_layout.addWidget(hi_lbl)

        body = QLabel(
            f"I'm {pet_window.pet.name}, your little desktop buddy!\n"
            "I'm here to keep you company, remind you to rest, "
            "and cheer you up while you work or study. ♡"
        )
        body.setWordWrap(True)
        body.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body.setStyleSheet("font-size: 9.5pt; line-height: 1.4;")
        self.card_layout.addWidget(body)

        friends_btn = QPushButton("🐾  Let's be friends! ♡  🐾")
        friends_btn.setObjectName("PrimaryButton")
        friends_btn.setStyleSheet(
            f"QPushButton {{ background-color: {COLORS['lavender']}; color: {COLORS['text_primary']}; "
            "border-radius: 16px; padding: 9px 16px; font-weight: 700; font-size: 10pt; }"
            f"QPushButton:hover {{ background-color: {COLORS['violet']}; color: #FFFFFF; }}"
        )
        friends_btn.clicked.connect(self._accept_friendship)
        self.card_layout.addWidget(friends_btn)

        footer = QLabel(f"With love, {pet_window.pet.name} ♡")
        footer.setObjectName("MutedLabel")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.card_layout.addWidget(footer)

    def _accept_friendship(self) -> None:
        self.pet_window.pet.welcome_seen = True
        self.pet_window.pet.save()
        self.pet_window.pet_cat()
        self.accept()


class NotesDialog(CozyBaseDialog):
    """'From Fakiah ♡' paginated comfort note viewer with pixel envelope."""

    def __init__(self, pet_window: LunaPetWindow) -> None:
        super().__init__("Little Notes from Luna ♡", icon_name="heart_purple", parent=pet_window)
        self.pet_window = pet_window
        self.notes = list(FROM_FAKI_NOTES)
        root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
        try:
            notes = json.loads((root / "config" / "messages.json").read_text(encoding="utf-8-sig"))["little_notes"]
            if isinstance(notes, list) and all(isinstance(note, str) and note.strip() for note in notes) and notes:
                self.notes = notes
        except (OSError, ValueError, KeyError, TypeError):
            pass
        self.index = date.today().toordinal() % len(self.notes)
        self.setFixedWidth(300)

        env_lbl = QLabel()
        env_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        env_lbl.setPixmap(render_pixel_icon("envelope", scale=4))
        self.card_layout.addWidget(env_lbl)

        self.note_label = QLabel()
        self.note_label.setWordWrap(True)
        self.note_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.note_label.setMinimumHeight(88)
        self.note_label.setStyleSheet("font-size: 9.5pt; font-weight: 600; padding: 4px 6px;")
        self.card_layout.addWidget(self.note_label)

        nav = QHBoxLayout()
        self.prev_btn = QPushButton("‹")
        self.prev_btn.setFixedWidth(36)
        self.prev_btn.clicked.connect(self.prev_note)

        self.page_label = QLabel()
        self.page_label.setObjectName("MutedLabel")
        self.page_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.next_btn = QPushButton("›")
        self.next_btn.setFixedWidth(36)
        self.next_btn.clicked.connect(self.next_note)

        nav.addWidget(self.prev_btn)
        nav.addStretch()
        nav.addWidget(self.page_label)
        nav.addStretch()
        nav.addWidget(self.next_btn)
        self.card_layout.addLayout(nav)

        self._render_note()

    def _render_note(self) -> None:
        self.note_label.setText(self.notes[self.index])
        self.page_label.setText(f"{self.index + 1} / {len(self.notes)}")

    def prev_note(self) -> None:
        self.index = (self.index - 1) % len(self.notes)
        self._render_note()

    def next_note(self) -> None:
        self.index = (self.index + 1) % len(self.notes)
        self._render_note()


class AboutDialog(CozyBaseDialog):
    """'About ♡' card for Luna for Fakiah."""

    def __init__(self, pet_window: LunaPetWindow) -> None:
        super().__init__("About ♡", icon_name="cat_mini", parent=pet_window)
        self.setFixedWidth(310)

        top = QHBoxLayout()
        top.setSpacing(12)
        cat_lbl = QLabel()
        cat_lbl.setPixmap(render_frame(STATE_IDLE, 0, accessory=pet_window.pet.equipped_accessory, scale=2))
        cat_lbl.setFixedSize(68, 68)
        cat_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(cat_lbl)

        info = QVBoxLayout()
        info.setSpacing(3)
        name_lbl = QLabel(f"{pet_window.pet.name} for {DEFAULT_OWNER_NAME}")
        name_lbl.setStyleSheet("font-size: 11.5pt; font-weight: 800;")
        ver_lbl = QLabel(f"v{__version__}")
        ver_lbl.setObjectName("MutedLabel")
        desc_lbl = QLabel(f"A desktop pet specially made for {DEFAULT_OWNER_NAME}. ♡")
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet("font-size: 9pt;")
        info.addWidget(name_lbl)
        info.addWidget(ver_lbl)
        info.addWidget(desc_lbl)
        top.addLayout(info)
        self.card_layout.addLayout(top)

        pill = QLabel("A little purple companion for your everyday journey.")
        pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pill.setWordWrap(True)
        pill.setStyleSheet(
            f"background-color: {COLORS['mist']}; color: {COLORS['text_primary']}; "
            f"border: 1.5px solid {COLORS['lavender']}; border-radius: 14px; "
            "padding: 8px 12px; font-size: 9pt; font-weight: 600;"
        )
        self.card_layout.addWidget(pill)
        self.card_layout.addWidget(QLabel("Made with ♡ by Fakiah."), alignment=Qt.AlignmentFlag.AlignCenter)


class DailyScheduleDialog(CozyBaseDialog):
    """Cozy 'Jadual Hari Ini ♡' routine planner showing what to do now & next."""

    def __init__(self, pet_window: LunaPetWindow) -> None:
        super().__init__("Jadual Hari Ini ♡", icon_name="calendar", parent=pet_window)
        self.pet_window = pet_window
        self.setFixedWidth(430)

        # Now / Next banner
        banner = QFrame()
        banner.setObjectName("SoftTile")
        b_lay = QVBoxLayout(banner)
        b_lay.setContentsMargins(12, 10, 12, 10)
        b_lay.setSpacing(4)
        self.now_label = QLabel()
        self.now_label.setWordWrap(True)
        self.now_label.setStyleSheet(f"font-size: 9.5pt; font-weight: 700; color: {COLORS['text_primary']};")
        self.next_label = QLabel()
        self.next_label.setWordWrap(True)
        self.next_label.setObjectName("MutedLabel")
        b_lay.addWidget(self.now_label)
        b_lay.addWidget(self.next_label)
        self.card_layout.addWidget(banner)

        # Quick add row
        add_row = QHBoxLayout()
        add_row.setSpacing(6)
        self.time_edit = QTimeEdit(QTime.currentTime())
        self.time_edit.setDisplayFormat("HH:mm")
        self.time_edit.setFixedWidth(72)

        self.activity_input = QLineEdit()
        self.activity_input.setMaxLength(120)
        self.activity_input.setPlaceholderText("Kena buat apa? (cth: Coding / Meeting / Lunch)")
        self.activity_input.returnPressed.connect(self._add_slot)

        self.repeat_combo = QComboBox()
        self.repeat_combo.addItems(["Setiap Hari", "Hari Ini"])
        self.repeat_combo.setFixedWidth(92)

        add_btn = QPushButton("+")
        add_btn.setObjectName("PrimaryButton")
        add_btn.setFixedWidth(34)
        add_btn.setToolTip("Tambah ke jadual")
        add_btn.clicked.connect(self._add_slot)

        add_row.addWidget(self.time_edit)
        add_row.addWidget(self.activity_input, 1)
        add_row.addWidget(self.repeat_combo)
        add_row.addWidget(add_btn)
        self.card_layout.addLayout(add_row)

        # Scrollable timeline
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedHeight(220)
        scroll.setStyleSheet(
            f"QScrollArea {{ background: transparent; border: 1.5px solid {COLORS['lavender']}; border-radius: 12px; }}"
        )
        self._list_widget = QWidget()
        self._list_widget.setStyleSheet("background: transparent;")
        self._list_layout = QVBoxLayout(self._list_widget)
        self._list_layout.setContentsMargins(6, 6, 6, 6)
        self._list_layout.setSpacing(6)
        scroll.setWidget(self._list_widget)
        self.card_layout.addWidget(scroll)

        # Hourly check-in & Insistent mode toggles + Test / Ask buttons
        toggles_row = QHBoxLayout()
        self.hourly_cb = QCheckBox("🔔 Ingatkan setiap jam")
        self.hourly_cb.setChecked(bool(pet_window.pet.settings.get("hourly_checkin_enabled", True)))
        self.hourly_cb.toggled.connect(self._toggle_hourly)
        toggles_row.addWidget(self.hourly_cb)

        self.insistent_cb = QCheckBox("⚡ Mod memaksa (Popup)")
        self.insistent_cb.setChecked(bool(pet_window.pet.settings.get("insistent_reminders", True)))
        self.insistent_cb.toggled.connect(self._toggle_insistent)
        toggles_row.addWidget(self.insistent_cb)
        toggles_row.addStretch()
        self.card_layout.addLayout(toggles_row)

        footer = QHBoxLayout()
        test_btn = QPushButton("🧪 Uji Popup")
        test_btn.clicked.connect(
            lambda: self.pet_window.trigger_attention_reminder(
                title="Peringatan Luna ♡",
                badge_text="⏰ CONTOH PERINGATAN",
                message="Fakiah! Ini contoh peringatan memaksa — senang nak perasan kan? 💜",
                force_popup=True,
            )
        )
        footer.addWidget(test_btn)
        footer.addStretch()

        ask_btn = QPushButton("💬 Semak Sekarang")
        ask_btn.clicked.connect(self.pet_window.announce_current_schedule)
        footer.addWidget(ask_btn)
        self.card_layout.addLayout(footer)

        self.refresh()

    def _toggle_hourly(self, checked: bool) -> None:
        self.pet_window.pet.settings["hourly_checkin_enabled"] = bool(checked)
        self.pet_window.pet.save()

    def _toggle_insistent(self, checked: bool) -> None:
        self.pet_window.pet.settings["insistent_reminders"] = bool(checked)
        self.pet_window.pet.save()

    def _add_slot(self) -> None:
        text = self.activity_input.text().strip()
        if not text:
            return
        t = self.time_edit.time()
        hhmm = f"{t.hour():02d}:{t.minute():02d}"
        repeat = "daily" if self.repeat_combo.currentIndex() == 0 else "today"
        self.pet_window.add_schedule_slot(hhmm, text, repeat=repeat)
        self.activity_input.clear()
        self.refresh()

    def _toggle_done(self, slot: dict, checked: bool) -> None:
        today_str = date.today().isoformat()
        slot["done_date"] = today_str if checked else ""
        self.pet_window.pet.save()
        if checked:
            self.pet_window.speak(f"Yay! '{slot['activity']}' dah siap! Bangga dengan Fakiah~ 💜✨")
        self.refresh()

    def _delete_slot(self, slot: dict) -> None:
        if slot in self.pet_window.pet.daily_schedule:
            self.pet_window.pet.daily_schedule.remove(slot)
            self.pet_window.pet.save()
            self.refresh()

    def refresh(self) -> None:
        today_str = date.today().isoformat()
        current_slot, next_slot = self.pet_window.get_current_and_next_slot()

        if current_slot:
            status = " ✅" if current_slot.get("done_date") == today_str else ""
            self.now_label.setText(
                f"🟣 Sekarang ({current_slot['time']}): {current_slot['activity']}{status}"
            )
        else:
            self.now_label.setText("🟣 Sekarang: Tiada jadual aktif lagi — tambah tugasan di bawah!")

        if next_slot:
            self.next_label.setText(f"⏭️ Seterusnya ({next_slot['time']}): {next_slot['activity']}")
        else:
            self.next_label.setText("⏭️ Seterusnya: Tiada lagi jadual hari ini ✨")

        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        slots = self.pet_window.get_today_schedule_slots()
        if not slots:
            empty = QLabel("Belum ada jadual hari ini. Tetapkan masa & aktiviti di atas! 💜")
            empty.setObjectName("MutedLabel")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._list_layout.addWidget(empty)
            self._list_layout.addStretch()
            return

        for slot in slots:
            is_done = slot.get("done_date") == today_str
            is_current = current_slot is slot

            row_frame = QFrame()
            bg = COLORS["mist"] if is_current else "#FFFFFF"
            border = COLORS["violet"] if is_current else COLORS["lavender"]
            row_frame.setStyleSheet(
                f"QFrame {{ background-color: {bg}; border: 1.5px solid {border}; border-radius: 10px; }}"
            )
            r_lay = QHBoxLayout(row_frame)
            r_lay.setContentsMargins(8, 5, 6, 5)
            r_lay.setSpacing(6)

            cb = QCheckBox()
            cb.setChecked(is_done)
            cb.toggled.connect(lambda checked, s=slot: self._toggle_done(s, checked))
            r_lay.addWidget(cb)

            t_lbl = QLabel(slot["time"])
            t_lbl.setObjectName("BadgeLabel")
            t_lbl.setFixedWidth(54)
            t_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            r_lay.addWidget(t_lbl)

            act_lbl = QLabel(slot["activity"])
            act_lbl.setWordWrap(True)
            strike = "text-decoration: line-through;" if is_done else ""
            color = COLORS["text_muted"] if is_done else COLORS["text_primary"]
            act_lbl.setStyleSheet(f"font-size: 8.5pt; font-weight: 600; color: {color}; {strike} border: none;")
            r_lay.addWidget(act_lbl, 1)

            tag = QLabel("Harian" if slot.get("repeat") == "daily" else "Hari ini")
            tag.setStyleSheet(f"font-size: 7.5pt; color: {COLORS['text_muted']}; border: none;")
            r_lay.addWidget(tag)

            del_btn = QPushButton("✕")
            del_btn.setFixedSize(22, 22)
            del_btn.setStyleSheet(
                f"QPushButton {{ background: transparent; border: none; color: {COLORS['text_muted']}; font-weight: 700; padding: 0; }}"
                f"QPushButton:hover {{ background-color: {COLORS['lilac']}; color: {COLORS['violet_dark']}; border-radius: 6px; }}"
            )
            del_btn.clicked.connect(lambda _checked=False, s=slot: self._delete_slot(s))
            r_lay.addWidget(del_btn)

            self._list_layout.addWidget(row_frame)

        self._list_layout.addStretch()


class ReminderAlertDialog(CozyBaseDialog):
    """Unmissable, attention-grabbing pastel reminder popup with gentle wiggle & 5-min snooze."""

    def __init__(
        self,
        pet_window: LunaPetWindow,
        *,
        title: str,
        badge_text: str,
        message: str,
        on_snooze=None,
    ) -> None:
        super().__init__(title, icon_name="clock", parent=None)
        self.pet_window = pet_window
        self._on_snooze = on_snooze
        self.setFixedWidth(370)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)

        top = QHBoxLayout()
        top.setSpacing(10)
        cat_lbl = QLabel()
        cat_lbl.setPixmap(render_frame(STATE_HAPPY, 0, accessory=pet_window.pet.equipped_accessory, scale=3))
        cat_lbl.setFixedSize(96, 96)
        cat_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(cat_lbl)

        text_col = QVBoxLayout()
        text_col.setSpacing(6)
        badge = QLabel(badge_text)
        badge.setObjectName("BadgeLabel")
        text_col.addWidget(badge, alignment=Qt.AlignmentFlag.AlignLeft)

        msg_lbl = QLabel(message)
        msg_lbl.setWordWrap(True)
        msg_lbl.setStyleSheet(
            f"font-size: 11pt; font-weight: 800; color: {COLORS['text_primary']};"
        )
        text_col.addWidget(msg_lbl)
        text_col.addStretch()
        top.addLayout(text_col, 1)
        self.card_layout.addLayout(top)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        snooze_btn = QPushButton("⏰ Snooze 5 min")
        snooze_btn.clicked.connect(self._do_snooze)
        btn_row.addWidget(snooze_btn)

        ok_btn = QPushButton("✅ Okay, Buat Sekarang!")
        ok_btn.setObjectName("PrimaryButton")
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(ok_btn, 1)
        self.card_layout.addLayout(btn_row)

        self._wiggle_step = 0
        self._wiggle_base_x = 0
        self._wiggle_timer = QTimer(self)
        self._wiggle_timer.timeout.connect(self._wiggle_tick)

    def show_centered_with_attention(self) -> None:
        """Center on the active screen, bring to front, and play a cute wiggle."""
        screen = self.pet_window.screen()
        if screen is not None:
            geo = screen.availableGeometry()
            self.adjustSize()
            cx = geo.center().x() - self.width() // 2
            cy = geo.center().y() - self.height() // 2
            self.move(cx, cy)
        self.show()
        self.raise_()
        self.activateWindow()
        self._wiggle_base_x = self.x()
        self._wiggle_step = 0
        self._wiggle_timer.start(35)

    def _wiggle_tick(self) -> None:
        offsets = (-10, 10, -8, 8, -5, 5, -2, 2, 0)
        if self._wiggle_step >= len(offsets):
            self._wiggle_timer.stop()
            self.move(self._wiggle_base_x, self.y())
            return
        self.move(self._wiggle_base_x + offsets[self._wiggle_step], self.y())
        self._wiggle_step += 1

    def _do_snooze(self) -> None:
        if callable(self._on_snooze):
            self._on_snooze()
        self.reject()
