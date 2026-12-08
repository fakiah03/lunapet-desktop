"""Internship Survival Mode logic: countdowns, work timer, Pomodoro, mood tracker, streaks & achievements."""

from __future__ import annotations

import calendar
from datetime import date, timedelta
from typing import Any

from lunapet.constants import (
    ACHIEVEMENTS,
    MOOD_OPTIONS,
    POMODORO_BREAK_MINUTES,
    POMODORO_FOCUS_MINUTES,
)


class InternshipManager:
    """Manages all local Internship Survival Mode state & timers."""

    def __init__(self, data: dict[str, Any]) -> None:
        self.data = data

        # Live work timer (runtime only)
        self.work_running: bool = False
        self.work_elapsed_seconds: int = 0
        self._overtime_announced: bool = False
        self._seconds_since_overtime_nag: int = 0

        # Live Pomodoro timer (runtime only)
        self.pomo_running: bool = False
        self.pomo_mode: str = "focus"  # "focus" or "break"
        self.pomo_remaining_seconds = self.pomodoro_minutes("focus") * 60

    # --- Countdowns ---

    def days_until_internship_end(self, today: date | None = None) -> int:
        ref = today or date.today()
        try:
            end_dt = date.fromisoformat(self.data["end_date"])
        except (ValueError, KeyError, TypeError):
            return 0
        return (end_dt - ref).days

    def days_until_payday(self, today: date | None = None) -> int:
        ref = today or date.today()
        payday_day = max(1, min(31, int(self.data.get("payday_day", 28))))

        last_day_this_month = calendar.monthrange(ref.year, ref.month)[1]
        this_month_target = date(ref.year, ref.month, min(payday_day, last_day_this_month))
        if this_month_target >= ref:
            return (this_month_target - ref).days

        # Next month
        next_year = ref.year + (1 if ref.month == 12 else 0)
        next_month = 1 if ref.month == 12 else ref.month + 1
        last_day_next = calendar.monthrange(next_year, next_month)[1]
        next_target = date(next_year, next_month, min(payday_day, last_day_next))
        return (next_target - ref).days

    # --- Work Timer & Overtime Detection ---

    def start_work(self) -> None:
        self.work_running = True

    def pause_work(self) -> None:
        self.work_running = False

    def is_overtime(self) -> bool:
        limit_secs = int(float(self.data.get("work_hours_limit", 8.0)) * 3600)
        return self.work_elapsed_seconds >= limit_secs

    def tick_work_second(self) -> tuple[bool, list[dict[str, Any]]]:
        """Advance work timer by 1 second.

        Returns (should_show_overtime_alert, newly_unlocked_achievements).
        """
        if not self.work_running:
            return False, []

        self.work_elapsed_seconds += 1
        if not self.data.get("overtime_alerts_enabled", True):
            return False, []

        if self.is_overtime():
            if not self._overtime_announced:
                self._overtime_announced = True
                self._seconds_since_overtime_nag = 0
                self.data["overtime_triggered_count"] = int(self.data.get("overtime_triggered_count", 0)) + 1
                unlocked = self.check_achievements()
                return True, unlocked
            self._seconds_since_overtime_nag += 1
            if self._seconds_since_overtime_nag >= 1800:  # gentle funny reminder every 30 min in OT
                self._seconds_since_overtime_nag = 0
                return True, []

        return False, []

    def finish_work_session(self, today: date | None = None) -> tuple[int, list[dict[str, Any]]]:
        """Finish current work session, update survival streak, and check achievements.

        Returns (elapsed_seconds, newly_unlocked_achievements).
        """
        elapsed = self.work_elapsed_seconds
        self.work_running = False
        self.work_elapsed_seconds = 0
        self._overtime_announced = False
        self._seconds_since_overtime_nag = 0

        self.data["total_work_sessions"] = int(self.data.get("total_work_sessions", 0)) + 1
        self.data["total_work_seconds"] = int(self.data.get("total_work_seconds", 0)) + elapsed

        # Update Survival Streak
        ref = today or date.today()
        ref_str = ref.isoformat()
        last_str = self.data.get("last_work_date")
        if last_str != ref_str:
            yesterday_str = (ref - timedelta(days=1)).isoformat()
            if last_str == yesterday_str:
                self.data["survival_streak"] = int(self.data.get("survival_streak", 0)) + 1
            else:
                self.data["survival_streak"] = 1
            self.data["last_work_date"] = ref_str
            if self.data["survival_streak"] > int(self.data.get("best_streak", 0)):
                self.data["best_streak"] = self.data["survival_streak"]

        unlocked = self.check_achievements()
        return elapsed, unlocked

    @staticmethod
    def format_duration(seconds: int) -> str:
        s = max(0, int(seconds))
        hrs, rem = divmod(s, 3600)
        mins, secs = divmod(rem, 60)
        return f"{hrs:02d}:{mins:02d}:{secs:02d}"

    # --- Pomodoro Mode (25 min focus / 5 min break) ---

    def pomodoro_minutes(self, mode: str) -> int:
        if mode == "break":
            return int(self.data.get("short_break_minutes", POMODORO_BREAK_MINUTES))
        return int(self.data.get("focus_minutes", POMODORO_FOCUS_MINUTES))

    def start_pomodoro(self) -> None:
        self.pomo_running = True

    def pause_pomodoro(self) -> None:
        self.pomo_running = False

    def reset_pomodoro(self, mode: str = "focus") -> None:
        self.pomo_running = False
        self.pomo_mode = mode if mode in ("focus", "break") else "focus"
        minutes = self.pomodoro_minutes(self.pomo_mode)
        self.pomo_remaining_seconds = minutes * 60

    def tick_pomodoro_second(self) -> tuple[str | None, list[dict[str, Any]]]:
        """Advance Pomodoro countdown by 1 second.

        Returns (event_name_or_None, newly_unlocked_achievements) where event_name
        is 'focus_complete' or 'break_complete'.
        """
        if not self.pomo_running:
            return None, []

        if self.pomo_remaining_seconds > 0:
            self.pomo_remaining_seconds -= 1

        if self.pomo_remaining_seconds <= 0:
            if self.pomo_mode == "focus":
                self.data["total_pomodoros"] = int(self.data.get("total_pomodoros", 0)) + 1
                self.pomo_mode = "break"
                self.pomo_remaining_seconds = self.pomodoro_minutes("break") * 60
                unlocked = self.check_achievements()
                return "focus_complete", unlocked
            else:
                self.pomo_mode = "focus"
                self.pomo_remaining_seconds = self.pomodoro_minutes("focus") * 60
                self.pomo_running = False
                return "break_complete", []

        return None, []

    @staticmethod
    def format_mmss(seconds: int) -> str:
        s = max(0, int(seconds))
        mins, secs = divmod(s, 60)
        return f"{mins:02d}:{secs:02d}"

    # --- Daily Mood Tracker ---

    def set_today_mood(self, mood_id: str, today: date | None = None) -> tuple[dict[str, str] | None, list[dict[str, Any]]]:
        mood_obj = next((m for m in MOOD_OPTIONS if m["id"] == mood_id), None)
        if mood_obj is None:
            return None, []
        ref_str = (today or date.today()).isoformat()
        history = self.data.setdefault("mood_history", {})
        history[ref_str] = mood_id
        unlocked = self.check_achievements()
        return mood_obj, unlocked

    def get_today_mood(self, today: date | None = None) -> dict[str, str] | None:
        ref_str = (today or date.today()).isoformat()
        mood_id = self.data.get("mood_history", {}).get(ref_str)
        if not mood_id:
            return None
        return next((m for m in MOOD_OPTIONS if m["id"] == mood_id), None)

    # --- Stress Relief & Achievements ---

    def record_pet(self) -> list[dict[str, Any]]:
        self.data["total_pets"] = int(self.data.get("total_pets", 0)) + 1
        return self.check_achievements()

    def check_achievements(self) -> list[dict[str, Any]]:
        unlocked_ids: list[str] = self.data.setdefault("unlocked_achievements", [])
        newly_unlocked: list[dict[str, Any]] = []

        conditions = {
            "first_friend": self.data.get("total_pets", 0) >= 1,
            "focus_queen": self.data.get("total_pomodoros", 0) >= 5,
            "coding_princess": self.data.get("total_pomodoros", 0) >= 10,
            "hydration_hero": self.data.get("hydration_reminders", 0) >= 5,
            "task_master": self.data.get("total_tasks_completed", 0) >= 5,
            "internship_survivor": self.data.get("best_streak", 0) >= 3,
            "bug_slayer": int(self.data.get("total_pomodoros", 0)) >= 1,
            "deadline_survivor": int(self.data.get("total_work_sessions", 0)) >= 1,
            "database_warrior": (
                len(self.data.get("mood_history", {})) >= 3
                or int(self.data.get("total_pomodoros", 0)) >= 3
            ),
            "intern_legend": (
                int(self.data.get("best_streak", 0)) >= 7
                or int(self.data.get("total_work_sessions", 0)) >= 5
            ),
            "stress_buster": int(self.data.get("total_pets", 0)) >= 10,
            "overtime_warrior": int(self.data.get("overtime_triggered_count", 0)) >= 1,
        }

        for ach in ACHIEVEMENTS:
            aid = ach["id"]
            if conditions.get(aid, False) and aid not in unlocked_ids:
                unlocked_ids.append(aid)
                newly_unlocked.append(ach)

        return newly_unlocked
