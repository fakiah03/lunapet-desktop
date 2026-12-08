"""Main floating desktop pet window for LunaPet with full companion features."""

from __future__ import annotations

import random
from typing import TYPE_CHECKING

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QAction, QCursor, QMouseEvent
from PySide6.QtWidgets import QApplication, QLabel, QMenu, QWidget

from lunapet.constants import (
    BREAK_REMINDER_MESSAGES,
    COLORS,
    FEED_MESSAGES,
    HYDRATION_REMINDER_MESSAGES,
    OVERTIME_MESSAGES,
    PAYDAY_MESSAGES,
    PET_MESSAGES,
    PLAY_MESSAGES,
    POMODORO_BREAK_END_MESSAGES,
    POMODORO_BREAK_START_MESSAGES,
    POMODORO_WORK_START_MESSAGES,
    SAD_MESSAGES,
    SLEEP_MESSAGES,
    SPEECH_BUBBLES,
    SPRITE_LOGICAL_SIZE,
    SPRITE_SCALE,
    STATE_EATING,
    STATE_HAPPY,
    STATE_IDLE,
    STATE_PLAYING,
    STATE_SAD,
    STATE_SLEEPING,
    STATE_WALKING,
    WORK_FINISH_MESSAGES,
)
from lunapet.particles import spawn_heart_burst
from lunapet.pet_state import PetState
from lunapet.speech_bubble import SpeechBubble
from lunapet.sprites import SpriteManager
from lunapet.startup import is_startup_enabled, set_startup_enabled
from lunapet.ui_dialogs import (
    AboutDialog,
    CareCardDialog,
    InternshipDialog,
    NotesDialog,
    SettingsDialog,
    WardrobeDialog,
    WelcomeDialog,
)

if TYPE_CHECKING:
    from lunapet.tray import LunaPetTray


class LunaPetWindow(QWidget):
    """Frameless, transparent, always-on-top floating cat companion."""

    def __init__(self, pet_state: PetState | None = None) -> None:
        super().__init__()
        self.pet = pet_state or PetState()
        self.sprites = SpriteManager(scale=SPRITE_SCALE)
        self.bubble = SpeechBubble()
        self.tray: LunaPetTray | None = None

        self._frame_index = 0
        self._dragging = False
        self._drag_offset = QPoint()
        self._drag_start_global = QPoint()
        self._paused = False

        # Random walking state
        self._walk_dx = 0
        self._walk_dy = 0
        self._walk_steps_left = 0

        # Active modeless dialogs (keep single instance of each)
        self._care_dialog: CareCardDialog | None = None
        self._wardrobe_dialog: WardrobeDialog | None = None
        self._internship_dialog: InternshipDialog | None = None
        self._notes_dialog: NotesDialog | None = None
        self._active_hearts: list = []

        # Sync startup setting with actual Windows registry state on boot
        self.pet.settings["launch_on_startup"] = is_startup_enabled()

        self._setup_window()
        self._setup_timers()
        self._restore_position()
        self._configure_reminders()
        self._update_sprite()

    @property
    def is_paused(self) -> bool:
        return self._paused

    def attach_tray(self, tray: LunaPetTray) -> None:
        self.tray = tray
        self.tray.sync_state()

    def _notify_tray_sync(self) -> None:
        if self.tray is not None:
            self.tray.sync_state()

    def _setup_window(self) -> None:
        size = SPRITE_LOGICAL_SIZE * SPRITE_SCALE
        self.setFixedSize(size, size)

        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self.pet.settings.get("always_on_top", True):
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setCursor(QCursor(Qt.CursorShape.OpenHandCursor))
        self._update_tooltip()

        self.sprite_label = QLabel(self)
        self.sprite_label.setFixedSize(size, size)
        self.sprite_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sprite_label.setStyleSheet("background: transparent;")

    def _update_tooltip(self) -> None:
        self.setToolTip(
            f"{self.pet.name} 💜 ({self.pet.mood_label()})\n"
            "Click to pet • Double-click for Care Card • Drag to move • Right-click for menu"
        )

    def _setup_timers(self) -> None:
        # Sprite animation timer (~4 FPS for cozy pixel-art cadence)
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self._next_frame)
        self.anim_timer.start(260)

        # Temporary action timer (return to idle after eating / happy)
        self.action_timer = QTimer(self)
        self.action_timer.setSingleShot(True)
        self.action_timer.timeout.connect(self._finish_temp_action)

        # Smooth walking movement timer (~25 FPS)
        self.walk_step_timer = QTimer(self)
        self.walk_step_timer.timeout.connect(self._walk_step)
        self.walk_step_timer.start(40)

        # Autonomous wander decision timer (every 9 seconds)
        self.wander_timer = QTimer(self)
        self.wander_timer.timeout.connect(self._maybe_start_walk)
        self.wander_timer.start(9000)

        # Random motivational speech bubble timer (every 55 seconds)
        self.speech_timer = QTimer(self)
        self.speech_timer.timeout.connect(self._random_speech)
        self.speech_timer.start(55_000)

        # Periodic needs decay (every 3 minutes)
        self.needs_timer = QTimer(self)
        self.needs_timer.timeout.connect(self._tick_needs)
        self.needs_timer.start(180_000)

        # Productivity reminders
        self.break_timer = QTimer(self)
        self.break_timer.timeout.connect(self._trigger_break_reminder)

        self.hydration_timer = QTimer(self)
        self.hydration_timer.timeout.connect(self._trigger_hydration_reminder)

        # 1-second tick for Internship Work Timer & Pomodoro Mode
        self.survival_timer = QTimer(self)
        self.survival_timer.timeout.connect(self._tick_survival_timers)
        self.survival_timer.start(1000)

    def _configure_reminders(self) -> None:
        s = self.pet.settings
        if s.get("break_reminder_enabled", True):
            mins = max(1, int(s.get("break_interval_minutes", 45)))
            self.break_timer.start(mins * 60 * 1000)
        else:
            self.break_timer.stop()

        if s.get("hydration_reminder_enabled", True):
            mins = max(1, int(s.get("hydration_interval_minutes", 30)))
            self.hydration_timer.start(mins * 60 * 1000)
        else:
            self.hydration_timer.stop()

    def _screen_bounds(self):
        screen = self.screen() or QApplication.primaryScreen()
        if screen is not None:
            return screen.availableGeometry()
        return None

    def clamp_to_screen(self, pos: QPoint) -> QPoint:
        geo = self._screen_bounds()
        if geo is None:
            return pos
        x = max(geo.left(), min(pos.x(), geo.right() - self.width()))
        y = max(geo.top(), min(pos.y(), geo.bottom() - self.height()))
        return QPoint(x, y)

    def _restore_position(self) -> None:
        geo = self._screen_bounds()
        if self.pet.position and len(self.pet.position) == 2:
            target = QPoint(self.pet.position[0], self.pet.position[1])
            self.move(self.clamp_to_screen(target))
        elif geo is not None:
            x = geo.right() - self.width() - 48
            y = geo.bottom() - self.height() - 24
            self.move(QPoint(x, y))

    def _bubble_anchor(self) -> QPoint:
        return QPoint(self.x() + self.width() // 2, self.y() + 8)

    def speak(self, text: str, duration_ms: int = 4500) -> None:
        if not self.isVisible():
            return
        self.bubble.show_message(text, self._bubble_anchor(), duration_ms=duration_ms)

    def _next_frame(self) -> None:
        if self._paused:
            return
        self._frame_index = (self._frame_index + 1) % 4
        self._update_sprite()

    def _update_sprite(self) -> None:
        pixmap = self.sprites.get_frame(
            state=self.pet.state,
            frame_index=self._frame_index,
            accessory=self.pet.equipped_accessory,
            facing_left=self.pet.facing_left,
        )
        self.sprite_label.setPixmap(pixmap)
        self._update_tooltip()
        if self._care_dialog is not None and self._care_dialog.isVisible():
            self._care_dialog.refresh()

    def _finish_temp_action(self) -> None:
        if self.pet.state in (STATE_EATING, STATE_HAPPY, STATE_PLAYING):
            self.pet.set_idle_or_sad()
            self._update_sprite()

    # --- Autonomous Walking ---

    def _maybe_start_walk(self) -> None:
        if self._paused or self._dragging or not self.isVisible():
            return
        if not self.pet.settings.get("random_walk_enabled", True):
            return
        if self.pet.state not in (STATE_IDLE, STATE_SAD):
            return
        # ~55% chance to go for a little stroll
        if random.random() > 0.55:
            return

        speed_x = random.choice([-2, -1, 1, 2])
        speed_y = random.choice([-1, 0, 0, 1])
        self.start_walk(dx=speed_x, dy=speed_y, steps=random.randint(35, 95))

    def start_walk(self, dx: int, dy: int = 0, steps: int = 50) -> None:
        """Begin a bounded desktop walk in the specified direction."""
        self._walk_dx = dx
        self._walk_dy = dy
        self._walk_steps_left = max(1, steps)
        self.pet.facing_left = dx < 0
        self.pet.state = STATE_WALKING
        self._update_sprite()

    def stop_walk(self) -> None:
        self._walk_steps_left = 0
        self._walk_dx = 0
        self._walk_dy = 0
        if self.pet.state == STATE_WALKING:
            self.pet.set_idle_or_sad()
            self._update_sprite()

    def _walk_step(self) -> None:
        if self._paused or self._dragging or self.pet.state != STATE_WALKING:
            return
        if self._walk_steps_left <= 0:
            self.stop_walk()
            self.pet.position = [self.x(), self.y()]
            self.pet.save()
            return

        geo = self._screen_bounds()
        next_x = self.x() + self._walk_dx
        next_y = self.y() + self._walk_dy

        if geo is not None:
            min_x, max_x = geo.left(), geo.right() - self.width()
            min_y, max_y = geo.top(), geo.bottom() - self.height()

            if next_x <= min_x or next_x >= max_x:
                self._walk_dx = -self._walk_dx
                self.pet.facing_left = self._walk_dx < 0
                next_x = max(min_x, min(next_x, max_x))

            if next_y <= min_y or next_y >= max_y:
                self._walk_dy = -self._walk_dy
                next_y = max(min_y, min(next_y, max_y))

        self.move(next_x, next_y)
        if self.bubble.isVisible():
            self.bubble.reposition(self._bubble_anchor())
        self._walk_steps_left -= 1

    # --- Speech & Reminders ---

    def _random_speech(self) -> None:
        if self._paused or not self.isVisible():
            return
        if not self.pet.settings.get("random_speech_enabled", True):
            return
        if self.pet.state == STATE_SLEEPING:
            return
        if self.pet.is_sad():
            self.speak(random.choice(SAD_MESSAGES))
        else:
            self.speak(random.choice(SPEECH_BUBBLES))

    def _trigger_break_reminder(self) -> None:
        msg = random.choice(BREAK_REMINDER_MESSAGES)
        if self.isVisible():
            self.speak(msg, duration_ms=6500)
        elif self.tray is not None:
            self.tray.notify(f"{self.pet.name} — Break Time 💜", msg)

    def _trigger_hydration_reminder(self) -> None:
        msg = random.choice(HYDRATION_REMINDER_MESSAGES)
        if self.isVisible():
            self.speak(msg, duration_ms=6500)
        elif self.tray is not None:
            self.tray.notify(f"{self.pet.name} — Hydration Check 💧", msg)

    def _tick_needs(self) -> None:
        self.pet.tick_needs()
        self._update_sprite()
        self._notify_tray_sync()

    # --- Core Interactions ---

    def feed_pet(self) -> None:
        self.stop_walk()
        unlocked = self.pet.feed()
        self._frame_index = 0
        self._update_sprite()
        self.action_timer.start(3200)
        self.speak(random.choice(FEED_MESSAGES))
        self._announce_unlocks(unlocked)
        self._notify_tray_sync()

    def pet_cat(self) -> None:
        self.stop_walk()
        unlocked = self.pet.pet()
        ach_unlocked = self.pet.internship.record_pet()
        self.pet.save()
        self._frame_index = 0
        self._update_sprite()
        self.action_timer.start(2600)
        self.speak(random.choice(PET_MESSAGES))
        # Stress relief: release animated pastel-purple pixel hearts!
        if self.isVisible():
            origin = QPoint(self.x() + self.width() // 2 - 12, self.y() + 18)
            hearts = spawn_heart_burst(
                origin,
                count=4,
                always_on_top=bool(self.pet.settings.get("always_on_top", True)),
            )
            self._active_hearts = [h for h in self._active_hearts if h is not None] + hearts
        self._announce_unlocks(unlocked)
        self._announce_achievements(ach_unlocked)
        self._refresh_internship_dialog()
        self._notify_tray_sync()

    def play_with_pet(self) -> None:
        self.stop_walk()
        unlocked = self.pet.play()
        self._frame_index = 0
        self._update_sprite()
        self.action_timer.start(3200)
        self.speak(random.choice(PLAY_MESSAGES))
        self._announce_unlocks(unlocked)
        self._notify_tray_sync()

    def toggle_sleep(self) -> None:
        self.stop_walk()
        self.action_timer.stop()
        sleeping = self.pet.toggle_sleep()
        self._frame_index = 0
        self._update_sprite()
        if sleeping:
            self.speak(random.choice(SLEEP_MESSAGES))
        else:
            self.speak(f"Yawn~ {self.pet.name} is awake! ✨")
        self._notify_tray_sync()

    def equip_accessory(self, accessory_id: str) -> bool:
        if self.pet.equip_accessory(accessory_id):
            self._update_sprite()
            self.speak("Ooh, how do I look? ✨💜")
            return True
        return False

    def _announce_unlocks(self, unlocked: list[dict]) -> None:
        if unlocked:
            item = unlocked[0]
            QTimer.singleShot(
                2800,
                lambda: self.speak(
                    f"Unlocked {item['icon']} {item['name']}! Open Wardrobe 💜",
                    duration_ms=5200,
                ),
            )

    def _announce_achievements(self, achievements: list[dict]) -> None:
        if achievements:
            ach = achievements[0]
            msg = f"Badge Unlocked: {ach['icon']} {ach['name']}! Mantap intern! ✨💜"
            QTimer.singleShot(2600, lambda: self.speak(msg, duration_ms=5500))

    # --- Internship Survival Mode Controls ---

    def _refresh_internship_dialog(self) -> None:
        if self._internship_dialog is not None and self._internship_dialog.isVisible():
            self._internship_dialog.refresh()

    def _tick_survival_timers(self) -> None:
        intern = self.pet.internship
        ot_alert, ot_ach = intern.tick_work_second()
        if ot_alert:
            self.pet.save()
            msg = random.choice(OVERTIME_MESSAGES)
            if self.isVisible():
                self.speak(msg, duration_ms=6500)
            elif self.tray is not None:
                self.tray.notify(f"{self.pet.name} — Overtime Alert! 😭", msg)
            self._announce_achievements(ot_ach)

        pomo_event, pomo_ach = intern.tick_pomodoro_second()
        if pomo_event == "focus_complete":
            self.pet.save()
            msg = random.choice(POMODORO_BREAK_START_MESSAGES)
            if self.isVisible():
                self.speak(msg, duration_ms=6000)
            elif self.tray is not None:
                self.tray.notify(f"{self.pet.name} — Pomodoro Break 🍅", msg)
            self._announce_achievements(pomo_ach)
        elif pomo_event == "break_complete":
            msg = random.choice(POMODORO_BREAK_END_MESSAGES)
            if self.isVisible():
                self.speak(msg, duration_ms=5500)
            elif self.tray is not None:
                self.tray.notify(f"{self.pet.name} — Break Over! 💜", msg)

        if intern.work_running or intern.pomo_running:
            self._refresh_internship_dialog()

    def start_work_timer(self) -> None:
        self.pet.internship.start_work()
        self._refresh_internship_dialog()
        if self.pet.internship.days_until_payday() == 0:
            self.speak(random.choice(PAYDAY_MESSAGES), duration_ms=5200)
        else:
            self.speak("Work timer ON! Jom survive hari ni~ 💻💜")

    def pause_work_timer(self) -> None:
        self.pet.internship.pause_work()
        self._refresh_internship_dialog()
        self.speak("Work timer paused~ Rehat kejap tau! ☕")

    def finish_work_timer(self) -> None:
        _elapsed, ach = self.pet.internship.finish_work_session()
        self.pet.save()
        self._refresh_internship_dialog()
        self.speak(random.choice(WORK_FINISH_MESSAGES), duration_ms=5500)
        self._announce_achievements(ach)

    def start_pomodoro(self) -> None:
        self.pet.internship.start_pomodoro()
        self._refresh_internship_dialog()
        self.speak(random.choice(POMODORO_WORK_START_MESSAGES))

    def pause_pomodoro(self) -> None:
        self.pet.internship.pause_pomodoro()
        self._refresh_internship_dialog()
        self.speak("Pomodoro paused~ 🍅")

    def reset_pomodoro(self) -> None:
        self.pet.internship.reset_pomodoro("focus")
        self._refresh_internship_dialog()

    def log_daily_mood(self, mood_id: str) -> None:
        mood_obj, ach = self.pet.internship.set_today_mood(mood_id)
        if mood_obj:
            self.pet.save()
            self.speak(mood_obj["reply"], duration_ms=5200)
            self._announce_achievements(ach)
            self._refresh_internship_dialog()

    # --- Window / Visibility / Behavior Controls ---

    def set_always_on_top(self, on_top: bool) -> None:
        self.pet.settings["always_on_top"] = bool(on_top)
        self.pet.save()
        was_visible = self.isVisible()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, bool(on_top))
        self.bubble.set_always_on_top(bool(on_top))
        if was_visible:
            self.show()
        self._notify_tray_sync()

    def toggle_pause(self, paused: bool | None = None) -> None:
        self._paused = (not self._paused) if paused is None else bool(paused)
        if self._paused:
            self.stop_walk()
            self.speak("Animations paused~ ⏸️", duration_ms=2200)
        else:
            self.speak("Back in motion! 🐾", duration_ms=2200)
        self._notify_tray_sync()

    def hide_pet(self) -> None:
        self.stop_walk()
        self.bubble.hide()
        self.hide()
        self._notify_tray_sync()

    def show_pet(self) -> None:
        self.show()
        self.raise_()
        self.speak(f"{self.pet.name} is back! 💜", duration_ms=3000)
        self._notify_tray_sync()

    def toggle_visibility(self) -> None:
        if self.isVisible():
            self.hide_pet()
        else:
            self.show_pet()

    # --- Dialogs ---

    def open_care_card(self) -> None:
        if self._care_dialog is None:
            self._care_dialog = CareCardDialog(self)
        self._care_dialog.refresh()
        self._care_dialog.show()
        self._care_dialog.raise_()
        self._care_dialog.activateWindow()

    def open_internship_mode(self) -> None:
        if self._internship_dialog is None:
            self._internship_dialog = InternshipDialog(self)
        self._internship_dialog.refresh()
        self._internship_dialog.show()
        self._internship_dialog.raise_()
        self._internship_dialog.activateWindow()

    def open_wardrobe(self) -> None:
        if self._wardrobe_dialog is not None:
            self._wardrobe_dialog.close()
        self._wardrobe_dialog = WardrobeDialog(self)
        self._wardrobe_dialog.show()
        self._wardrobe_dialog.raise_()
        self._wardrobe_dialog.activateWindow()

    def open_welcome(self) -> None:
        dialog = WelcomeDialog(self)
        dialog.exec()

    def open_notes(self) -> None:
        if self._notes_dialog is None:
            self._notes_dialog = NotesDialog(self)
        self._notes_dialog.show()
        self._notes_dialog.raise_()
        self._notes_dialog.activateWindow()

    def open_about(self) -> None:
        dialog = AboutDialog(self)
        dialog.exec()

    def open_settings(self) -> None:
        dialog = SettingsDialog(self)
        dialog.exec()

    def apply_settings(
        self,
        *,
        name: str,
        always_on_top: bool,
        break_enabled: bool,
        break_minutes: int,
        hydration_enabled: bool,
        hydration_minutes: int,
        random_walk_enabled: bool,
        random_speech_enabled: bool,
        launch_on_startup: bool,
        internship_end_date: str | None = None,
        payday_day: int | None = None,
        work_hours_limit: float | None = None,
        overtime_alerts_enabled: bool | None = None,
    ) -> None:
        self.pet.set_name(name)
        self.pet.settings["break_reminder_enabled"] = bool(break_enabled)
        self.pet.settings["break_interval_minutes"] = max(1, int(break_minutes))
        self.pet.settings["hydration_reminder_enabled"] = bool(hydration_enabled)
        self.pet.settings["hydration_interval_minutes"] = max(1, int(hydration_minutes))
        self.pet.settings["random_walk_enabled"] = bool(random_walk_enabled)
        self.pet.settings["random_speech_enabled"] = bool(random_speech_enabled)

        intern_data = self.pet.internship.data
        if internship_end_date is not None:
            intern_data["end_date"] = internship_end_date
        if payday_day is not None:
            intern_data["payday_day"] = max(1, min(31, int(payday_day)))
        if work_hours_limit is not None:
            intern_data["work_hours_limit"] = max(0.5, min(24.0, float(work_hours_limit)))
        if overtime_alerts_enabled is not None:
            intern_data["overtime_alerts_enabled"] = bool(overtime_alerts_enabled)

        if not random_walk_enabled:
            self.stop_walk()

        if launch_on_startup != self.pet.settings.get("launch_on_startup", False):
            ok = set_startup_enabled(bool(launch_on_startup))
            self.pet.settings["launch_on_startup"] = bool(launch_on_startup) if ok else False

        self.set_always_on_top(always_on_top)
        self._configure_reminders()
        self.pet.save()
        self._update_tooltip()
        self._refresh_internship_dialog()
        self._notify_tray_sync()
        self.speak("Settings saved! Meow~ 💜", duration_ms=3200)

    # --- Mouse Events ---

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self.stop_walk()
            self._drag_start_global = event.globalPosition().toPoint()
            self._drag_offset = self._drag_start_global - self.frameGeometry().topLeft()
            self.setCursor(QCursor(Qt.CursorShape.ClosedHandCursor))
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            self._show_context_menu(event.globalPosition().toPoint())
            event.accept()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.open_care_card()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._dragging and (event.buttons() & Qt.MouseButton.LeftButton):
            new_pos = self.clamp_to_screen(event.globalPosition().toPoint() - self._drag_offset)
            self.move(new_pos)
            if self.bubble.isVisible():
                self.bubble.reposition(self._bubble_anchor())
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self._dragging:
            self._dragging = False
            self.setCursor(QCursor(Qt.CursorShape.OpenHandCursor))
            moved_dist = (event.globalPosition().toPoint() - self._drag_start_global).manhattanLength()
            if moved_dist < 6:
                self.pet_cat()
            else:
                self.pet.position = [self.x(), self.y()]
                self.pet.save()
            event.accept()

    def _show_context_menu(self, global_pos: QPoint) -> None:
        menu = QMenu(self)
        menu.setStyleSheet(
            f"""
            QMenu {{
                background-color: {COLORS['cloud']};
                color: {COLORS['text_primary']};
                border: 2px solid {COLORS['lavender']};
                border-radius: 14px;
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

        # Interactions
        feed_act = QAction("🐟 Feed Treat", self)
        feed_act.triggered.connect(self.feed_pet)
        menu.addAction(feed_act)

        pet_act = QAction(f"💜 Pet {self.pet.name}", self)
        pet_act.triggered.connect(self.pet_cat)
        menu.addAction(pet_act)

        play_act = QAction("🧶 Play Together", self)
        play_act.triggered.connect(self.play_with_pet)
        menu.addAction(play_act)

        sleep_label = "☀️ Wake Up" if self.pet.state == STATE_SLEEPING else "🌙 Take a Nap"
        sleep_act = QAction(sleep_label, self)
        sleep_act.triggered.connect(self.toggle_sleep)
        menu.addAction(sleep_act)

        talk_act = QAction("💬 Say Something Cute", self)
        talk_act.triggered.connect(lambda: self.speak(random.choice(SPEECH_BUBBLES)))
        menu.addAction(talk_act)

        menu.addSeparator()

        # Companion Popups
        notes_act = QAction("💌 From Fakiah ♡", self)
        notes_act.triggered.connect(self.open_notes)
        menu.addAction(notes_act)

        intern_act = QAction("🎓 Internship Survival Mode", self)
        intern_act.triggered.connect(self.open_internship_mode)
        menu.addAction(intern_act)

        care_act = QAction("💗 Luna's Status ♡", self)
        care_act.triggered.connect(self.open_care_card)
        menu.addAction(care_act)

        wardrobe_act = QAction("🎀 Wardrobe & Accessories", self)
        wardrobe_act.triggered.connect(self.open_wardrobe)
        menu.addAction(wardrobe_act)

        settings_act = QAction("⚙️ Settings & Reminders", self)
        settings_act.triggered.connect(self.open_settings)
        menu.addAction(settings_act)

        about_act = QAction("ℹ️ About ♡", self)
        about_act.triggered.connect(self.open_about)
        menu.addAction(about_act)

        menu.addSeparator()

        # Quick Toggles
        on_top_act = QAction("📌 Always on Top", self)
        on_top_act.setCheckable(True)
        on_top_act.setChecked(bool(self.pet.settings.get("always_on_top", True)))
        on_top_act.triggered.connect(self.set_always_on_top)
        menu.addAction(on_top_act)

        pause_act = QAction("⏸️ Pause Animations", self)
        pause_act.setCheckable(True)
        pause_act.setChecked(self._paused)
        pause_act.triggered.connect(self.toggle_pause)
        menu.addAction(pause_act)

        hide_act = QAction("👁️ Hide Pet to Tray", self)
        hide_act.triggered.connect(self.hide_pet)
        menu.addAction(hide_act)

        menu.addSeparator()

        quit_act = QAction("🌙 Quit LunaPet", self)
        quit_act.triggered.connect(self._quit_application)
        menu.addAction(quit_act)

        menu.exec(global_pos)

    def _quit_application(self) -> None:
        self.close()
        if self.tray is not None:
            self.tray.hide()
        QApplication.quit()

    def closeEvent(self, event) -> None:  # noqa: N802
        self.pet.position = [self.x(), self.y()]
        self.pet.save()
        self.bubble.close()
        if self._care_dialog is not None:
            self._care_dialog.close()
        if self._wardrobe_dialog is not None:
            self._wardrobe_dialog.close()
        if self._internship_dialog is not None:
            self._internship_dialog.close()
        if self._notes_dialog is not None:
            self._notes_dialog.close()
        super().closeEvent(event)
