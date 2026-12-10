"""Local JSON persistence for LunaPet with graceful fallback on missing/corrupt files."""

from __future__ import annotations

import json
import os
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from lunapet.constants import (
    DEFAULT_BREAK_MINUTES,
    DEFAULT_HYDRATION_MINUTES,
    DEFAULT_PAYDAY_DAY,
    DEFAULT_PET_NAME,
    DEFAULT_SCHEDULED_MESSAGES,
    DEFAULT_WORK_HOURS_LIMIT,
    SPRITE_SCALE,
)


def default_save_path() -> Path:
    """Return the default user-local JSON save path."""
    local = os.environ.get("LOCALAPPDATA")
    if local:
        return Path(local) / "LunaForFakiah" / "lunapet_save.json"
    appdata = os.environ.get("APPDATA")
    if appdata:
        base_dir = Path(appdata) / "LunaPet"
    else:
        base_dir = Path.home() / ".lunapet"
    return base_dir / "lunapet_save.json"


def default_internship_data() -> dict[str, Any]:
    """Default local state for Internship Survival Mode."""
    default_end = (date.today() + timedelta(days=90)).isoformat()
    return {
        "end_date": default_end,
        "payday_day": DEFAULT_PAYDAY_DAY,
        "work_hours_limit": DEFAULT_WORK_HOURS_LIMIT,
        "overtime_alerts_enabled": True,
        "survival_streak": 0,
        "best_streak": 0,
        "last_work_date": None,
        "total_work_sessions": 0,
        "total_work_seconds": 0,
        "total_pomodoros": 0,
        "focus_minutes": 25,
        "short_break_minutes": 5,
        "focus_sound": False,
        "total_pets": 0,
        "total_tasks_completed": 0,
        "hydration_reminders": 0,
        "overtime_triggered_count": 0,
        "mood_history": {},  # {"YYYY-MM-DD": "thriving"}
        "unlocked_achievements": [],
    }


def default_data() -> dict[str, Any]:
    """Return a clean default save dictionary."""
    return {
        "name": DEFAULT_PET_NAME,
        "hunger": 80,
        "happiness": 85,
        "energy": 90,
        "total_interactions": 0,
        "unlocked_accessories": ["none"],
        "equipped_accessory": "none",
        "position": None,
        "tasks": [],
        "mood_journal": {},
        "scheduled_messages": [dict(item) for item in DEFAULT_SCHEDULED_MESSAGES],
        "daily_schedule": [],
        "welcome_seen": False,
        "settings": {
            "always_on_top": True,
            "break_reminder_enabled": True,
            "break_interval_minutes": DEFAULT_BREAK_MINUTES,
            "hydration_reminder_enabled": True,
            "hydration_interval_minutes": DEFAULT_HYDRATION_MINUTES,
            "hourly_checkin_enabled": True,
            "insistent_reminders": True,
            "reminder_sound_enabled": True,
            "sprite_scale": SPRITE_SCALE,
            "speech_interval_minutes": 2,
            "random_walk_enabled": True,
            "random_speech_enabled": True,
            "launch_on_startup": False,
        },
        "internship": default_internship_data(),
    }


def _clamp_stat(value: Any, fallback: int) -> int:
    try:
        num = int(round(float(value)))
    except (TypeError, ValueError):
        return fallback
    return max(0, min(100, num))


class StorageManager:
    """Reads and writes LunaPet state to a local JSON file."""

    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path is not None else default_save_path()
        appdata = os.environ.get("APPDATA")
        self.legacy_path = Path(appdata) / "LunaPet" / "lunapet_save.json" if path is None and appdata else None

    def load(self) -> dict[str, Any]:
        """Load saved data, merging safely with defaults if fields are missing or corrupt."""
        defaults = default_data()
        source = self.path
        if not source.exists() and self.legacy_path is not None:
            source = self.legacy_path
        if not source.exists():
            return defaults

        try:
            raw = source.read_text(encoding="utf-8")
            parsed = json.loads(raw)
            if not isinstance(parsed, dict):
                return defaults
        except (OSError, json.JSONDecodeError, ValueError):
            return defaults

        merged = defaults.copy()
        tasks = parsed.get("tasks")
        if isinstance(tasks, list):
            merged["tasks"] = [
                {field: item.get(field, "") for field in ("title", "deadline", "completed")}
                for item in tasks
                if isinstance(item, dict) and isinstance(item.get("title"), str)
                and all(isinstance(item.get(field, ""), str) for field in ("deadline", "completed"))
            ]
        journal = parsed.get("mood_journal")
        if isinstance(journal, dict):
            merged["mood_journal"] = {
                day: entry for day, entry in journal.items()
                if isinstance(entry, dict) and isinstance(entry.get("mood"), str)
                and isinstance(entry.get("note"), str)
            }
        sched = parsed.get("scheduled_messages")
        if isinstance(sched, list):
            clean_sched = []
            for item in sched:
                if not isinstance(item, dict):
                    continue
                t_val = item.get("time")
                m_val = item.get("message")
                if not (isinstance(t_val, str) and isinstance(m_val, str) and m_val.strip()):
                    continue
                parts = t_val.strip().split(":")
                if len(parts) != 2:
                    continue
                try:
                    hh, mm = int(parts[0]), int(parts[1])
                except ValueError:
                    continue
                if 0 <= hh <= 23 and 0 <= mm <= 59:
                    clean_sched.append(
                        {
                            "time": f"{hh:02d}:{mm:02d}",
                            "message": m_val.strip()[:140],
                            "enabled": bool(item.get("enabled", True)),
                        }
                    )
            merged["scheduled_messages"] = clean_sched
        daily_sched = parsed.get("daily_schedule")
        if isinstance(daily_sched, list):
            clean_daily = []
            for item in daily_sched:
                if not isinstance(item, dict):
                    continue
                t_val = item.get("time")
                act_val = item.get("activity")
                if not (isinstance(t_val, str) and isinstance(act_val, str) and act_val.strip()):
                    continue
                parts = t_val.strip().split(":")
                if len(parts) != 2:
                    continue
                try:
                    hh, mm = int(parts[0]), int(parts[1])
                except ValueError:
                    continue
                if 0 <= hh <= 23 and 0 <= mm <= 59:
                    clean_daily.append(
                        {
                            "time": f"{hh:02d}:{mm:02d}",
                            "activity": act_val.strip()[:120],
                            "repeat": "daily" if item.get("repeat", "daily") == "daily" else "today",
                            "date": str(item.get("date", "")),
                            "done_date": str(item.get("done_date", "")),
                        }
                    )
            clean_daily.sort(key=lambda entry: entry["time"])
            merged["daily_schedule"] = clean_daily
        name = parsed.get("name")
        if isinstance(name, str) and name.strip():
            merged["name"] = name.strip()[:24]

        merged["hunger"] = _clamp_stat(parsed.get("hunger"), defaults["hunger"])
        merged["happiness"] = _clamp_stat(parsed.get("happiness"), defaults["happiness"])
        merged["energy"] = _clamp_stat(parsed.get("energy"), defaults["energy"])

        try:
            interactions = int(parsed.get("total_interactions", 0))
            merged["total_interactions"] = max(0, interactions)
        except (TypeError, ValueError):
            merged["total_interactions"] = 0

        unlocked = parsed.get("unlocked_accessories")
        if isinstance(unlocked, list):
            clean_unlocked = [str(item) for item in unlocked if isinstance(item, str)]
            if "none" not in clean_unlocked:
                clean_unlocked.insert(0, "none")
            merged["unlocked_accessories"] = clean_unlocked

        equipped = parsed.get("equipped_accessory")
        if isinstance(equipped, str) and equipped in merged["unlocked_accessories"]:
            merged["equipped_accessory"] = equipped

        pos = parsed.get("position")
        if (
            isinstance(pos, list)
            and len(pos) == 2
            and all(isinstance(v, (int, float)) for v in pos)
        ):
            merged["position"] = [int(pos[0]), int(pos[1])]

        merged["welcome_seen"] = bool(parsed.get("welcome_seen", False))

        saved_settings = parsed.get("settings")
        if isinstance(saved_settings, dict):
            settings = defaults["settings"].copy()
            for key, default_val in defaults["settings"].items():
                val = saved_settings.get(key, default_val)
                if isinstance(default_val, bool):
                    settings[key] = bool(val)
                elif isinstance(default_val, int):
                    try:
                        settings[key] = max(1, min(240, int(val)))
                    except (TypeError, ValueError):
                        settings[key] = default_val
            for key, lower, upper in (("sprite_scale", 2, 5), ("speech_interval_minutes", 1, 60)):
                try:
                    settings[key] = max(lower, min(upper, int(saved_settings.get(key, settings[key]))))
                except (ValueError, TypeError, OverflowError):
                    pass
            merged["settings"] = settings

        saved_intern = parsed.get("internship")
        if isinstance(saved_intern, dict):
            intern = default_internship_data()
            end_str = saved_intern.get("end_date")
            if isinstance(end_str, str):
                try:
                    date.fromisoformat(end_str)
                    intern["end_date"] = end_str
                except ValueError:
                    pass
            try:
                intern["payday_day"] = max(1, min(31, int(saved_intern.get("payday_day", intern["payday_day"]))))
            except (TypeError, ValueError):
                pass
            try:
                hours = float(saved_intern.get("work_hours_limit", intern["work_hours_limit"]))
                intern["work_hours_limit"] = max(0.5, min(24.0, round(hours, 2)))
            except (TypeError, ValueError):
                pass
            intern["overtime_alerts_enabled"] = bool(
                saved_intern.get("overtime_alerts_enabled", True)
            )
            for key in ("focus_minutes", "short_break_minutes"):
                try:
                    intern[key] = max(1, min(180, int(saved_intern.get(key, intern[key]))))
                except (ValueError, TypeError, OverflowError):
                    pass
            intern["focus_sound"] = saved_intern.get("focus_sound") is True
            for int_key in (
                "survival_streak",
                "best_streak",
                "total_work_sessions",
                "total_work_seconds",
                "total_pomodoros",
                "total_pets",
                "total_tasks_completed",
                "hydration_reminders",
                "overtime_triggered_count",
            ):
                try:
                    intern[int_key] = max(0, int(saved_intern.get(int_key, 0)))
                except (TypeError, ValueError):
                    intern[int_key] = 0

            last_wd = saved_intern.get("last_work_date")
            if isinstance(last_wd, str):
                try:
                    date.fromisoformat(last_wd)
                    intern["last_work_date"] = last_wd
                except ValueError:
                    intern["last_work_date"] = None

            mh = saved_intern.get("mood_history")
            if isinstance(mh, dict):
                intern["mood_history"] = {
                    str(k): str(v) for k, v in mh.items() if isinstance(k, str) and isinstance(v, str)
                }

            ach = saved_intern.get("unlocked_achievements")
            if isinstance(ach, list):
                intern["unlocked_achievements"] = [str(a) for a in ach if isinstance(a, str)]

            merged["internship"] = intern

        return merged

    def save(self, data: dict[str, Any]) -> bool:
        """Atomically save data to disk as formatted JSON."""
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self.path.with_suffix(".json.tmp")
            tmp_path.write_text(
                json.dumps(data, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            tmp_path.replace(self.path)
            return True
        except OSError:
            return False
