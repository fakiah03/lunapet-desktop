"""Main floating desktop pet window for LunaPet with full companion features."""

from __future__ import annotations

import random
import sys
from datetime import datetime
from typing import TYPE_CHECKING
from time import monotonic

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
    STATE_LOVE,
    STATE_CELEBRATE,
    STATE_CODING,
    STATE_SLEEPING,
    STATE_WALKING,
    STATE_STRETCH,
    STATE_GROOM,
    STATE_WAVE,
    STATE_POUNCE,
    STATE_YAWN,
    STATE_CURIOUS,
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
    DailyScheduleDialog,
    FocusDialog,
    TasksDialog,
    MoodJournalDialog,
    InternshipDialog,
    NotesDialog,
    ReminderAlertDialog,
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
        self._last_click = 0.0
        self._click_count = 0
        self.sprites = SpriteManager(scale=self.pet.settings.get("sprite_scale", SPRITE_SCALE))
        self.bubble = SpeechBubble()
        self.tray: LunaPetTray | None = None

        self._frame_index = 0
        self._gesture: str | None = None
        self._last_curious = -float("inf")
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
        self._schedule_dialog: DailyScheduleDialog | None = None
        self._active_reminder_dialogs: list[ReminderAlertDialog] = []
        self._active_hearts: list = []

        # Sync startup setting with actual Windows registry state on boot
        self.pet.settings["launch_on_startup"] = is_startup_enabled()

        self._setup_window()
        self._setup_timers()
        self._restore_position()
        self._configure_reminders()
        QApplication.instance().screenRemoved.connect(lambda _screen: QTimer.singleShot(0, self._keep_on_screen))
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
        size = SPRITE_LOGICAL_SIZE * self.sprites.scale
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

        # Random motivational speech bubbles
        self.speech_timer = QTimer(self)
        self.speech_timer.timeout.connect(self._random_speech)
        self.speech_timer.start(self.pet.settings["speech_interval_minutes"] * 60000)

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

        # Scheduled time-based messages checker (every 15 seconds)
        self._triggered_schedule_keys: set[tuple[str, str, str]] = set()
        self.schedule_timer = QTimer(self)
        self.schedule_timer.timeout.connect(self.check_scheduled_messages)
        self.schedule_timer.start(15_000)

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

    def clamp_to_screen(self, pos: QPoint, screen_point: QPoint | None = None) -> QPoint:
        target = pos + QPoint(self.width() // 2, self.height() // 2) if screen_point is None else screen_point
        screen = QApplication.screenAt(target)
        geo = screen.availableGeometry() if screen is not None else self._screen_bounds()
        if geo is None:
            return pos
        x = max(geo.left(), min(pos.x(), geo.right() - self.width()))
        y = max(geo.top(), min(pos.y(), geo.bottom() - self.height()))
        return QPoint(x, y)

    def _keep_on_screen(self) -> None:
        self.move(self.clamp_to_screen(self.pos()))
        self.pet.position = [self.x(), self.y()]
        self.pet.save()

    def set_pet_size(self, scale: int) -> None:
        self.sprites = SpriteManager(scale=scale)
        self.pet.settings["sprite_scale"] = scale
        size = SPRITE_LOGICAL_SIZE * scale
        self.setFixedSize(size, size)
        self.sprite_label.setFixedSize(size, size)
        self._keep_on_screen()
        self._update_sprite()

    def set_speech_interval(self, minutes: int) -> None:
        self.pet.settings["speech_interval_minutes"] = minutes
        self.speech_timer.start(minutes * 60000)
        self.pet.save()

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
        if self._frame_index == 0:
            self._gesture = None
        self._update_sprite()

    def _play_gesture(self, state: str) -> None:
        self._gesture = None if self._paused else state
        self._frame_index = 0
        self.anim_timer.start()
        self._update_sprite()

    def _update_sprite(self) -> None:
        state = self.pet.state
        if self.is_focusing and state in (STATE_IDLE, STATE_SAD):
            state = STATE_CODING
        if self._gesture is not None:
            state = self._gesture
        pixmap = self.sprites.get_frame(
            state=state,
            frame_index=self._frame_index,
            accessory=self.pet.equipped_accessory,
            facing_left=self.pet.facing_left,
        )
        self.sprite_label.setPixmap(pixmap)
        self._update_tooltip()
        if self._care_dialog is not None and self._care_dialog.isVisible():
            self._care_dialog.refresh()

    def _finish_temp_action(self) -> None:
        if self.pet.state in (STATE_EATING, STATE_HAPPY, STATE_PLAYING, STATE_LOVE, STATE_CELEBRATE):
            self._gesture = None
            self.pet.set_idle_or_sad()
            self._update_sprite()

    # --- Autonomous Walking ---

    @property
    def is_focusing(self) -> bool:
        timer = self.pet.internship
        return timer.pomo_running and timer.pomo_mode == "focus"

    def _maybe_start_walk(self) -> None:
        if self.is_focusing:
            return
        if self._paused or self._dragging or self._gesture is not None or not self.isVisible():
            return
        if not self.pet.settings.get("random_walk_enabled", True):
            return
        if self.pet.state not in (STATE_IDLE, STATE_SAD):
            return
        roll = random.random()
        if roll < 0.05 and self.pet.state == STATE_IDLE:
            self._play_gesture(STATE_GROOM)
            return
        if roll > 0.55:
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
        if self.is_focusing or self._paused or not self.isVisible():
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
        self.trigger_attention_reminder(
            title=f"{self.pet.name} — Rehat Kejap ♡",
            badge_text="☕ BREAK TIME",
            message=msg,
        )

    def _trigger_hydration_reminder(self) -> None:
        self.pet.internship.data["hydration_reminders"] += 1
        self._announce_achievements(self.pet.internship.check_achievements())
        self.pet.save()
        msg = random.choice(HYDRATION_REMINDER_MESSAGES)
        self.trigger_attention_reminder(
            title=f"{self.pet.name} — Minum Air ♡",
            badge_text="💧 HYDRATION CHECK",
            message=msg,
        )

    def _tick_needs(self) -> None:
        self.pet.tick_needs()
        self._update_sprite()
        self._notify_tray_sync()

    # --- Core Interactions ---

    def feed_pet(self) -> None:
        self._gesture = None
        self.stop_walk()
        unlocked = self.pet.feed()
        self._frame_index = 0
        self._update_sprite()
        self.action_timer.start(3200)
        self.speak(random.choice(FEED_MESSAGES))
        self._announce_unlocks(unlocked)
        self._notify_tray_sync()

    def pet_cat(self) -> None:
        self._gesture = None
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
        self._play_gesture(STATE_POUNCE)
        self.action_timer.start(3200)
        self.speak(random.choice(PLAY_MESSAGES))
        self._announce_unlocks(unlocked)
        self._notify_tray_sync()

    def toggle_sleep(self) -> None:
        self.stop_walk()
        self.action_timer.stop()
        sleeping = self.pet.toggle_sleep()
        self._play_gesture(STATE_YAWN if sleeping else STATE_STRETCH)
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
        if pomo_event and intern.data.get("focus_sound"):
            QApplication.beep()
        if pomo_event == "focus_complete":
            if self.pet.state != STATE_SLEEPING:
                self.pet.state = STATE_CELEBRATE
                self.action_timer.start(1700)
                self._update_sprite()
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

        if intern.work_running or intern.pomo_running or pomo_event:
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
        self._gesture = None
        self.stop_walk()
        self.pet.internship.start_pomodoro()
        self._update_sprite()
        self._refresh_internship_dialog()
        self.speak(random.choice(POMODORO_WORK_START_MESSAGES))

    def pause_pomodoro(self) -> None:
        self.pet.internship.pause_pomodoro()
        self._update_sprite()
        self._refresh_internship_dialog()
        self.speak("Pomodoro paused~ 🍅")

    def reset_pomodoro(self) -> None:
        self.pet.internship.reset_pomodoro("focus")
        self._update_sprite()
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
        was_hidden = not self.isVisible()
        self.show()
        self.raise_()
        if was_hidden and self.pet.state == STATE_IDLE and not self.is_focusing:
            self._play_gesture(STATE_WAVE)
        self.speak(f"{self.pet.name} is back! 💜", duration_ms=3000)
        self._notify_tray_sync()

    def toggle_visibility(self) -> None:
        if self.isVisible():
            self.hide_pet()
        else:
            self.show_pet()

    # --- Dialogs ---

    def open_tasks(self) -> None:
        TasksDialog(self).exec()

    def open_mood_journal(self) -> None:
        MoodJournalDialog(self).exec()

    def celebrate_task(self) -> None:
        self.pet.internship.data["total_tasks_completed"] += 1
        self._announce_achievements(self.pet.internship.check_achievements())
        self.pet.save()
        self.stop_walk()
        if self.pet.state != STATE_SLEEPING:
            self.pet.state = STATE_CELEBRATE
            self.action_timer.start(1700)
            self._update_sprite()
        self.speak("Satu lagi task selesai, Fakiah! ♡")

    def open_focus_mode(self) -> None:
        dialog = FocusDialog(self)
        dialog.exec()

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

    def get_today_schedule_slots(self, now: datetime | None = None) -> list[dict]:
        """Return today's active schedule slots (daily + today-only) sorted by HH:MM."""
        today_str = (now or datetime.now()).date().isoformat()
        slots = [
            s
            for s in self.pet.daily_schedule
            if s.get("repeat", "daily") == "daily" or s.get("date") == today_str
        ]
        slots.sort(key=lambda item: item.get("time", "00:00"))
        return slots

    def get_current_and_next_slot(self, now: datetime | None = None) -> tuple[dict | None, dict | None]:
        """Return (current_active_slot, next_upcoming_slot) for the given time."""
        current = now or datetime.now()
        hhmm = current.strftime("%H:%M")
        slots = self.get_today_schedule_slots(current)
        current_slot: dict | None = None
        next_slot: dict | None = None
        for slot in slots:
            if slot["time"] <= hhmm:
                current_slot = slot
            elif next_slot is None:
                next_slot = slot
        return current_slot, next_slot

    def add_schedule_slot(
        self,
        hhmm: str,
        activity: str,
        repeat: str = "daily",
        now: datetime | None = None,
    ) -> dict:
        today_str = (now or datetime.now()).date().isoformat()
        entry = {
            "time": hhmm,
            "activity": activity.strip()[:120],
            "repeat": "daily" if repeat == "daily" else "today",
            "date": "" if repeat == "daily" else today_str,
            "done_date": "",
        }
        self.pet.daily_schedule.append(entry)
        self.pet.daily_schedule.sort(key=lambda item: item.get("time", "00:00"))
        self.pet.save()
        return entry

    def announce_current_schedule(self, now: datetime | None = None) -> str:
        current = now or datetime.now()
        today_str = current.date().isoformat()
        cur, nxt = self.get_current_and_next_slot(current)
        if cur and cur.get("done_date") != today_str:
            msg = f"🟣 Sekarang ({cur['time']}): {cur['activity']}!"
            if nxt:
                msg += f" Lepas ni ({nxt['time']}): {nxt['activity']} 💜"
        elif nxt:
            msg = f"✨ Sekarang free kejap! Seterusnya ({nxt['time']}): {nxt['activity']} 💜"
        else:
            msg = "📅 Belum ada jadual hari ni! Buka 'Jadual Hari Ini' untuk tambah tau 💜"
        self.speak(msg, duration_ms=6500)
        return msg

    def open_daily_schedule(self) -> None:
        if self._schedule_dialog is None:
            self._schedule_dialog = DailyScheduleDialog(self)
        self._schedule_dialog.refresh()
        self._schedule_dialog.show()
        self._schedule_dialog.raise_()
        self._schedule_dialog.activateWindow()

    def _play_reminder_chime(self) -> None:
        if not self.pet.settings.get("reminder_sound_enabled", True):
            return
        if sys.platform == "win32":
            try:
                import winsound

                winsound.MessageBeep(winsound.MB_ICONASTERISK)
                QTimer.singleShot(240, lambda: winsound.MessageBeep(winsound.MB_OK))
                return
            except Exception:
                pass
        QApplication.beep()

    def trigger_attention_reminder(
        self,
        *,
        title: str,
        badge_text: str,
        message: str,
        force_popup: bool = False,
    ) -> ReminderAlertDialog | None:
        """Deliver a reminder: speech bubble + tray + optional unmissable center popup, chime & snooze."""
        if self.isVisible():
            self.raise_()
            self._play_gesture(STATE_WAVE)
            self.speak(message, duration_ms=7500)
            origin = QPoint(self.x() + self.width() // 2 - 12, self.y() + 18)
            hearts = spawn_heart_burst(
                origin,
                count=5,
                always_on_top=bool(self.pet.settings.get("always_on_top", True)),
            )
            self._active_hearts = [h for h in self._active_hearts if h is not None] + hearts
        elif self.tray is not None:
            self.tray.notify(title, message)

        if not (force_popup or self.pet.settings.get("insistent_reminders", True)):
            return None

        self._play_reminder_chime()

        def _snooze() -> None:
            self.speak("Okay, Luna ingatkan lagi dalam 5 minit tau! ⏰💜", duration_ms=4000)
            QTimer.singleShot(
                5 * 60 * 1000,
                lambda: self.trigger_attention_reminder(
                    title=title,
                    badge_text=f"⏰ SNOOZE • {badge_text}",
                    message=message,
                    force_popup=True,
                ),
            )

        dlg = ReminderAlertDialog(
            self,
            title=title,
            badge_text=badge_text,
            message=message,
            on_snooze=_snooze,
        )
        self._active_reminder_dialogs = [d for d in self._active_reminder_dialogs if d.isVisible()]
        self._active_reminder_dialogs.append(dlg)
        dlg.show_centered_with_attention()
        return dlg

    def check_scheduled_messages(self, now: datetime | None = None) -> list[str]:
        """Check scheduled time-based messages, daily schedule slots, and optional hourly check-in."""
        current = now or datetime.now()
        today_str = current.date().isoformat()
        hhmm = current.strftime("%H:%M")

        # Prune keys from previous days so reminders fire again every new day
        if self._triggered_schedule_keys:
            self._triggered_schedule_keys = {
                k for k in self._triggered_schedule_keys if k[0] == today_str
            }

        fired: list[str] = []

        # 1. Custom scheduled messages
        for entry in self.pet.scheduled_messages:
            if not entry.get("enabled", True):
                continue
            if entry.get("time") != hhmm:
                continue
            msg = str(entry.get("message", "")).strip()
            if not msg:
                continue
            key = (today_str, hhmm, f"msg:{msg}")
            if key in self._triggered_schedule_keys:
                continue
            self._triggered_schedule_keys.add(key)
            fired.append(msg)
            self.trigger_attention_reminder(
                title=f"{self.pet.name} — Mesej {hhmm} ♡",
                badge_text=f"⏰ {hhmm} • MESEJ IKUT MASA",
                message=msg,
            )

        # 2. Daily routine time-slot reminders ("sekarang kena buat apa")
        slot_fired_this_minute = False
        for slot in self.get_today_schedule_slots(current):
            if slot.get("time") != hhmm or slot.get("done_date") == today_str:
                continue
            act = str(slot.get("activity", "")).strip()
            if not act:
                continue
            key = (today_str, hhmm, f"slot:{act}")
            if key in self._triggered_schedule_keys:
                continue
            self._triggered_schedule_keys.add(key)
            slot_fired_this_minute = True
            reminder_text = f"⏰ {hhmm} — Masa untuk: {act}! You got this, Fakiah! 💜"
            fired.append(reminder_text)
            self.trigger_attention_reminder(
                title=f"{self.pet.name} — Jadual {hhmm} ♡",
                badge_text=f"📅 {hhmm} • JADUAL HARI INI",
                message=reminder_text,
            )

        # 3. Optional hourly check-in on the hour (:00)
        if (
            not slot_fired_this_minute
            and current.minute == 0
            and self.pet.settings.get("hourly_checkin_enabled", True)
        ):
            hour_key = (today_str, hhmm, "hourly_checkin")
            if hour_key not in self._triggered_schedule_keys:
                cur, nxt = self.get_current_and_next_slot(current)
                hourly_msg = ""
                if cur and cur.get("done_date") != today_str:
                    hourly_msg = f"🔔 Pukul {hhmm} dah! Sekarang jadual: {cur['activity']}. Semangat tau! 💜"
                elif nxt:
                    hourly_msg = f"🔔 Pukul {hhmm} dah! Seterusnya ({nxt['time']}): {nxt['activity']} ✨"
                if hourly_msg:
                    self._triggered_schedule_keys.add(hour_key)
                    fired.append(hourly_msg)
                    self.trigger_attention_reminder(
                        title=f"{self.pet.name} — Semakan {hhmm} ♡",
                        badge_text=f"🔔 SEMAKAN JAM {hhmm}",
                        message=hourly_msg,
                    )

        if self._schedule_dialog is not None and self._schedule_dialog.isVisible():
            self._schedule_dialog.refresh()

        return fired

    def open_settings(self, initial_tab: int = 0) -> None:
        dialog = SettingsDialog(self, initial_tab=initial_tab)
        dialog.exec()

    def open_scheduled_messages(self) -> None:
        self.open_settings(initial_tab=2)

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
        scheduled_messages: list[dict] | None = None,
        insistent_reminders: bool | None = None,
        reminder_sound_enabled: bool | None = None,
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
        if scheduled_messages is not None:
            self.pet.scheduled_messages = [dict(item) for item in scheduled_messages]
        if insistent_reminders is not None:
            self.pet.settings["insistent_reminders"] = bool(insistent_reminders)
        if reminder_sound_enabled is not None:
            self.pet.settings["reminder_sound_enabled"] = bool(reminder_sound_enabled)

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

    def enterEvent(self, event) -> None:  # noqa: N802
        now = monotonic()
        if (
            not self._paused and not self._dragging and self._gesture is None
            and self.pet.state == STATE_IDLE and not self.is_focusing
            and now - self._last_curious >= 30
        ):
            self._last_curious = now
            self._play_gesture(STATE_CURIOUS)
        super().enterEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._gesture is not None:
            self._gesture = None
            self._update_sprite()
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
            self.mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._dragging and (event.buttons() & Qt.MouseButton.LeftButton):
            cursor = event.globalPosition().toPoint()
            new_pos = self.clamp_to_screen(cursor - self._drag_offset, cursor)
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
                now = monotonic()
                self._click_count = self._click_count + 1 if now - self._last_click < 0.9 else 1
                self._last_click = now
                if self._click_count == 5:
                    self._click_count = 0
                    self._show_secret_note()
            else:
                self.pet.position = [self.x(), self.y()]
                self.pet.save()
            event.accept()

    def _show_secret_note(self) -> None:
        self.pet.state = STATE_LOVE
        self.action_timer.start(3500)
        self._update_sprite()
        self.speak("A little letter for you, Fakiah ♡")
        from lunapet.ui_dialogs import CozyBaseDialog

        note = CozyBaseDialog("Dear Fakiah", icon_name="envelope", parent=self)
        message = QLabel(
            "You've been working really hard. Don't forget to appreciate yourself for "
            "everything you've achieved.\n\n"
            "Whenever you feel tired, remember that you can always rest and try again.\n\n"
            "Your little companion,\nLuna ♡"
        )
        message.setWordWrap(True)
        note.card_layout.addWidget(message)
        note.exec()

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

        menu.addAction("Focus Mode", self.open_focus_mode)
        menu.addAction("Mood Tracker", self.open_mood_journal)
        menu.addAction("My Tasks", self.open_tasks)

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

        sched_daily_act = QAction("📅 Jadual Hari Ini", self)
        sched_daily_act.triggered.connect(self.open_daily_schedule)
        menu.addAction(sched_daily_act)

        sched_act = QAction("⏰ Mesej Ikut Masa", self)
        sched_act.triggered.connect(self.open_scheduled_messages)
        menu.addAction(sched_act)

        settings_act = QAction("⚙️ Settings & Reminders", self)
        settings_act.triggered.connect(self.open_settings)
        menu.addAction(settings_act)

        about_act = QAction("ℹ️ About ♡", self)
        about_act.triggered.connect(self.open_about)
        menu.addAction(about_act)

        menu.addSeparator()

        sizes = menu.addMenu("Luna size")
        for scale in (2, 3, 4, 5):
            size = sizes.addAction(f"{scale * SPRITE_LOGICAL_SIZE} px")
            size.setCheckable(True)
            size.setChecked(self.sprites.scale == scale)
            size.triggered.connect(lambda checked=False, value=scale: self.set_pet_size(value))

        messages = menu.addMenu("Random messages")
        for minutes in (1, 2, 5, 10, 30):
            action = messages.addAction(f"Every {minutes} min")
            action.setCheckable(True)
            action.setChecked(self.pet.settings.get("speech_interval_minutes") == minutes)
            action.triggered.connect(lambda checked=False, value=minutes: self.set_speech_interval(value))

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
        if self._schedule_dialog is not None:
            self._schedule_dialog.close()
        for dlg in self._active_reminder_dialogs:
            dlg.close()
        super().closeEvent(event)
