"""Automated tests for LunaPet Internship Survival Mode."""

from __future__ import annotations

import os
import tempfile
import unittest
from datetime import date
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from lunapet.pet_state import PetState
from lunapet.pet_window import LunaPetWindow
from lunapet.sprites import render_pixel_icon
from lunapet.storage import StorageManager
from lunapet.ui_dialogs import InternshipDialog, SettingsDialog


class TestInternshipSurvivalMode(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def _make_window(self, tmp_dir: str) -> tuple[LunaPetWindow, Path]:
        save_path = Path(tmp_dir) / "intern_save.json"
        pet = PetState(StorageManager(save_path))
        win = LunaPetWindow(pet_state=pet)
        win.show()
        return win, save_path

    def test_internship_and_salary_countdowns(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win, _ = self._make_window(tmp)
            intern = win.pet.internship

            intern.data["end_date"] = "2026-12-31"
            self.assertEqual(intern.days_until_internship_end(today=date(2026, 12, 1)), 30)
            self.assertEqual(intern.days_until_internship_end(today=date(2026, 12, 31)), 0)

            # Payday same month, payday today, and short-month February clamping
            intern.data["payday_day"] = 28
            self.assertEqual(intern.days_until_payday(today=date(2026, 12, 20)), 8)
            self.assertEqual(intern.days_until_payday(today=date(2026, 12, 28)), 0)
            self.assertEqual(intern.days_until_payday(today=date(2026, 12, 29)), 30)  # Jan 28

            intern.data["payday_day"] = 31
            # Feb 2026 has 28 days -> clamps cleanly to Feb 28
            self.assertEqual(intern.days_until_payday(today=date(2026, 2, 20)), 8)
            win.close()

    def test_work_timer_overtime_and_survival_streak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win, save_path = self._make_window(tmp)
            intern = win.pet.internship
            intern.data["work_hours_limit"] = 1.0  # 3600s
            intern.data["overtime_alerts_enabled"] = True

            intern.start_work()
            intern.work_elapsed_seconds = 3599
            ot_alert, ach = intern.tick_work_second()
            self.assertTrue(ot_alert)
            self.assertTrue(intern.is_overtime())
            self.assertIn("overtime_warrior", intern.data["unlocked_achievements"])
            self.assertTrue(any(a["id"] == "overtime_warrior" for a in ach))

            # Finish Day 1 -> streak = 1, unlocks Deadline Survivor
            elapsed, ach1 = intern.finish_work_session(today=date(2026, 12, 8))
            self.assertEqual(elapsed, 3600)
            self.assertEqual(intern.data["survival_streak"], 1)
            self.assertIn("deadline_survivor", intern.data["unlocked_achievements"])
            self.assertTrue(any(a["id"] == "deadline_survivor" for a in ach1))

            # Finish Day 2 (consecutive) -> streak = 2
            intern.start_work()
            intern.work_elapsed_seconds = 120
            intern.finish_work_session(today=date(2026, 12, 9))
            self.assertEqual(intern.data["survival_streak"], 2)
            self.assertEqual(intern.data["best_streak"], 2)

            win.pet.save()
            reloaded = PetState(StorageManager(save_path))
            self.assertEqual(reloaded.internship.data["survival_streak"], 2)
            self.assertIn("deadline_survivor", reloaded.internship.data["unlocked_achievements"])
            win.close()

    def test_pomodoro_mood_tracker_and_badges(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win, _ = self._make_window(tmp)
            intern = win.pet.internship

            # Pomodoro 25m focus -> 5m break transition unlocks Bug Slayer
            intern.start_pomodoro()
            intern.pomo_remaining_seconds = 1
            evt, ach = intern.tick_pomodoro_second()
            self.assertEqual(evt, "focus_complete")
            self.assertEqual(intern.pomo_mode, "break")
            self.assertEqual(intern.pomo_remaining_seconds, 5 * 60)
            self.assertIn("bug_slayer", intern.data["unlocked_achievements"])
            self.assertTrue(any(a["id"] == "bug_slayer" for a in ach))

            # Break complete
            intern.pomo_remaining_seconds = 1
            evt2, _ = intern.tick_pomodoro_second()
            self.assertEqual(evt2, "break_complete")
            self.assertEqual(intern.pomo_mode, "focus")
            self.assertFalse(intern.pomo_running)

            # Mood Tracker -> 3 days unlocks Database Warrior
            intern.set_today_mood("thriving", today=date(2026, 12, 6))
            intern.set_today_mood("stressed", today=date(2026, 12, 7))
            mood_obj, ach_m = intern.set_today_mood("bug_crisis", today=date(2026, 12, 8))
            self.assertIsNotNone(mood_obj)
            self.assertIn("database_warrior", intern.data["unlocked_achievements"])
            self.assertTrue(any(a["id"] == "database_warrior" for a in ach_m))
            win.close()

    def test_stress_relief_hearts_and_dialogs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win, _ = self._make_window(tmp)

            # Pixel icons render cleanly
            for name in ("heart_purple", "heart_lilac", "calendar", "clock", "coin", "water", "gear", "trophy"):
                pm = render_pixel_icon(name, scale=2)
                self.assertFalse(pm.isNull())
                self.assertEqual(pm.width(), 24)

            # Petting spawns stress relief hearts and counts toward Stress Buster
            for _ in range(10):
                win.pet_cat()
            self.assertIn("stress_buster", win.pet.internship.data["unlocked_achievements"])

            # Open InternshipDialog & SettingsDialog cleanly
            dlg = InternshipDialog(win)
            dlg.refresh()
            dlg.show()
            dlg.close()

            settings_dlg = SettingsDialog(win)
            settings_dlg.show()
            settings_dlg.close()
            win.close()


if __name__ == "__main__":
    unittest.main()
