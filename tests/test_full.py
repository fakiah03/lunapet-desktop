"""Comprehensive automated tests for all LunaPet features."""

from __future__ import annotations

import os
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt, QTime
from PySide6.QtWidgets import QApplication

from lunapet.constants import (
    STATE_HAPPY,
    STATE_IDLE,
    STATE_PLAYING,
    STATE_SAD,
    STATE_SLEEPING,
    STATE_WALKING,
    STATE_POUNCE,
    STATE_STRETCH,
    STATE_YAWN,
)
from lunapet.pet_state import PetState
from lunapet.pet_window import LunaPetWindow
from lunapet.startup import get_startup_command
from lunapet.storage import StorageManager
from lunapet.ui_dialogs import (
    AboutDialog,
    CareCardDialog,
    DailyScheduleDialog,
    FocusDialog,
    MoodJournalDialog,
    NotesDialog,
    SettingsDialog,
    TasksDialog,
    WardrobeDialog,
    WelcomeDialog,
)


class TestLunaPetFullFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def _make_window(self, tmp_dir: str) -> tuple[LunaPetWindow, Path]:
        save_path = Path(tmp_dir) / "full_save.json"
        pet = PetState(StorageManager(save_path))
        win = LunaPetWindow(pet_state=pet)
        win.show()
        return win, save_path

    def test_walking_and_screen_boundaries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win, _ = self._make_window(tmp)
            win.start_walk(dx=-5, dy=0, steps=10)
            self.assertEqual(win.pet.state, STATE_WALKING)
            self.assertTrue(win.pet.facing_left)

            # Force near left edge and step to confirm bounce & clamping
            win.move(0, 50)
            win._walk_step()
            self.assertGreaterEqual(win.x(), 0)
            self.assertGreater(win._walk_dx, 0)  # bounced right
            self.assertFalse(win.pet.facing_left)

            win.stop_walk()
            self.assertEqual(win.pet.state, STATE_IDLE)
            win.close()

    def test_play_sleep_and_sad_mood(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win, _ = self._make_window(tmp)
            initial_energy = win.pet.energy

            win.play_with_pet()
            self.assertEqual(win.pet.state, STATE_PLAYING)
            self.assertLess(win.pet.energy, initial_energy)

            win.toggle_sleep()
            self.assertEqual(win.pet.state, STATE_SLEEPING)
            energy_before_nap = win.pet.energy
            win.pet.tick_needs()
            self.assertGreater(win.pet.energy, energy_before_nap)

            win.toggle_sleep()
            self.assertNotEqual(win.pet.state, STATE_SLEEPING)

            # Trigger sad state when hunger drops low
            win.pet.hunger = 15
            win.pet.set_idle_or_sad()
            self.assertEqual(win.pet.state, STATE_SAD)
            self.assertTrue(win.pet.is_sad())
            win.close()

    def test_accessory_unlocks_and_wardrobe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win, save_path = self._make_window(tmp)
            self.assertEqual(win.pet.unlocked_accessories, ["none"])

            # 3 interactions unlock the pastel ribbon
            win.feed_pet()
            win.pet_cat()
            win.play_with_pet()
            self.assertIn("ribbon", win.pet.unlocked_accessories)
            self.assertTrue(win.equip_accessory("ribbon"))
            self.assertEqual(win.pet.equipped_accessory, "ribbon")

            # Cannot equip locked crown yet
            self.assertFalse(win.equip_accessory("crown"))

            # Verify persistence of equipped accessory
            reloaded = PetState(StorageManager(save_path))
            self.assertEqual(reloaded.equipped_accessory, "ribbon")
            self.assertIn("ribbon", reloaded.unlocked_accessories)

            wardrobe = WardrobeDialog(win)
            wardrobe.show()
            wardrobe.close()
            win.close()

    def test_settings_reminders_name_pause_hide_and_on_top(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win, save_path = self._make_window(tmp)

            win.apply_settings(
                name="Mochi",
                always_on_top=False,
                break_enabled=True,
                break_minutes=20,
                hydration_enabled=True,
                hydration_minutes=15,
                random_walk_enabled=False,
                random_speech_enabled=True,
                launch_on_startup=False,
            )

            self.assertEqual(win.pet.name, "Mochi")
            self.assertFalse(bool(win.windowFlags() & Qt.WindowType.WindowStaysOnTopHint))
            self.assertEqual(win.break_timer.interval(), 20 * 60 * 1000)
            self.assertEqual(win.hydration_timer.interval(), 15 * 60 * 1000)

            # Trigger reminders directly
            win._trigger_break_reminder()
            self.assertTrue(win.bubble.isVisible())
            win._trigger_hydration_reminder()
            self.assertTrue(win.bubble.isVisible())

            # Pause & Hide/Show
            win.toggle_pause(True)
            self.assertTrue(win.is_paused)
            win.hide_pet()
            self.assertFalse(win.isVisible())
            win.show_pet()
            self.assertTrue(win.isVisible())

            # Open Care Card & Settings Dialog
            care = CareCardDialog(win)
            care.refresh()
            self.assertIn("Mochi", care.title_label.text())
            care.close()

            settings_dlg = SettingsDialog(win)
            self.assertEqual(settings_dlg.name_input.text(), "Mochi")
            settings_dlg.close()

            reloaded = PetState(StorageManager(save_path))
            self.assertEqual(reloaded.name, "Mochi")
            self.assertFalse(reloaded.settings["always_on_top"])
            win.close()

    def test_startup_command_format(self) -> None:
        cmd = get_startup_command()
        self.assertTrue(len(cmd) > 0)
        self.assertIn("main.py", cmd)

    def test_welcome_notes_and_about_dialogs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win, _ = self._make_window(tmp)

            welcome = WelcomeDialog(win)
            welcome.show()
            welcome.close()

            notes = NotesDialog(win)
            first = notes.index
            count = len(notes.notes)
            self.assertEqual(notes.page_label.text(), f"{first + 1} / {count}")
            notes.next_note()
            self.assertEqual(notes.page_label.text(), f"{(first + 1) % count + 1} / {count}")
            notes.prev_note()
            self.assertEqual(notes.page_label.text(), f"{first + 1} / {count}")
            notes.close()

            about = AboutDialog(win)
            about.show()
            about.close()
            win.close()

    def test_focus_tasks_and_mood_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win, save_path = self._make_window(tmp)
            focus = FocusDialog(win)
            focus._save_option("focus_minutes", 2)
            focus._save_option("short_break_minutes", 3)
            focus._toggle_timer()
            self.assertTrue(win.is_focusing)
            self.assertEqual(win.pet.internship.pomo_remaining_seconds, 120)
            win.pet.internship.pomo_remaining_seconds = 1
            win._tick_survival_timers()
            self.assertFalse(win.is_focusing)
            self.assertEqual(win.pet.internship.pomo_remaining_seconds, 180)
            focus.close()

            tasks = TasksDialog(win)
            tasks.title.setText("Send weekly report")
            tasks._save()
            tasks._toggle_done()
            tasks.close()
            journal = MoodJournalDialog(win)
            journal.mood.setCurrentText("Calm")
            journal.note.setText("Steady progress")
            journal._save()
            journal.close()

            reloaded = PetState(StorageManager(save_path))
            today = date.today().isoformat()
            self.assertEqual(reloaded.internship.pomodoro_minutes("focus"), 2)
            self.assertEqual(reloaded.internship.data["total_pomodoros"], 1)
            self.assertEqual(reloaded.tasks[0]["completed"], today)
            self.assertEqual(reloaded.mood_journal[today], {"mood": "Calm", "note": "Steady progress"})
            win.close()

    def test_play_and_sleep_gestures_return_to_base_animation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win, _ = self._make_window(tmp)
            for trigger, gesture, sleeping in (
                (win.play_with_pet, STATE_POUNCE, False),
                (win.toggle_sleep, STATE_YAWN, True),
                (win.toggle_sleep, STATE_STRETCH, False),
            ):
                trigger()
                self.assertEqual(win._gesture, gesture)
                self.assertEqual(win.pet.state == STATE_SLEEPING, sleeping)
                for _ in range(4):
                    win._next_frame()
                self.assertIsNone(win._gesture)
                self.assertEqual(win.pet.state == STATE_SLEEPING, sleeping)
            win.close()

    def test_scheduled_time_messages(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win, save_path = self._make_window(tmp)

            # Open Settings straight to Tab 3 (Mesej Masa), add a custom scheduled message & save
            dlg = SettingsDialog(win, initial_tab=2)
            self.assertEqual(dlg.tabs.currentIndex(), 2)
            dlg.sched_time_edit.setTime(QTime(14, 15))
            dlg.sched_msg_input.setText("Minum kopi petang, Fakiah! ☕💜")
            dlg._add_scheduled_message()
            dlg._save()

            # Verify JSON persistence
            reloaded = PetState(StorageManager(save_path))
            self.assertTrue(
                any(
                    item["time"] == "14:15" and "kopi petang" in item["message"]
                    for item in reloaded.scheduled_messages
                )
            )

            # Exact time match triggers once per day
            t1 = datetime(2026, 12, 10, 14, 15, 0)
            fired1 = win.check_scheduled_messages(now=t1)
            self.assertEqual(fired1, ["Minum kopi petang, Fakiah! ☕💜"])
            self.assertTrue(win.bubble.isVisible())

            # Same minute same day does NOT duplicate
            fired2 = win.check_scheduled_messages(now=datetime(2026, 12, 10, 14, 15, 30))
            self.assertEqual(fired2, [])

            # Next day fires again!
            fired3 = win.check_scheduled_messages(now=datetime(2026, 12, 11, 14, 15, 0))
            self.assertEqual(fired3, ["Minum kopi petang, Fakiah! ☕💜"])

            # Disabled entry does not fire
            win.pet.scheduled_messages = [{"time": "16:00", "message": "Off", "enabled": False}]
            self.assertEqual(win.check_scheduled_messages(now=datetime(2026, 12, 11, 16, 0, 0)), [])
            win.close()

    def test_daily_schedule_and_hourly_checkin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win, save_path = self._make_window(tmp)
            win.pet.scheduled_messages = []  # isolate daily schedule test

            win.add_schedule_slot("09:00", "Standup & semak emel", repeat="daily")
            win.add_schedule_slot("10:30", "Coding modul laporan", repeat="daily")
            win.add_schedule_slot("14:00", "Meeting dengan SV", repeat="today", now=datetime(2026, 12, 10, 9, 0))

            # Current & Next calculation at 10:45
            cur, nxt = win.get_current_and_next_slot(now=datetime(2026, 12, 10, 10, 45))
            self.assertIsNotNone(cur)
            self.assertEqual(cur["activity"], "Coding modul laporan")
            self.assertIsNotNone(nxt)
            self.assertEqual(nxt["activity"], "Meeting dengan SV")

            # Exact slot start time triggers reminder
            fired_slot = win.check_scheduled_messages(now=datetime(2026, 12, 10, 10, 30))
            self.assertTrue(any("Coding modul laporan" in m for m in fired_slot))

            # Hourly check-in on the hour (11:00) reminds current active slot
            fired_hourly = win.check_scheduled_messages(now=datetime(2026, 12, 10, 11, 0))
            self.assertTrue(any("Pukul 11:00" in m and "Coding modul laporan" in m for m in fired_hourly))

            # Open DailyScheduleDialog cleanly & verify JSON persistence
            dlg = DailyScheduleDialog(win)
            dlg.refresh()
            dlg.show()
            dlg.close()

            reloaded = PetState(StorageManager(save_path))
            self.assertEqual(len(reloaded.daily_schedule), 3)

            # Insistent reminder popup test (sound off during headless test)
            win.pet.settings["reminder_sound_enabled"] = False
            win.pet.settings["insistent_reminders"] = True
            alert = win.trigger_attention_reminder(
                title="Test Alert",
                badge_text="⏰ TEST",
                message="Buat kerja sekarang!",
            )
            self.assertIsNotNone(alert)
            self.assertTrue(alert.isVisible())
            alert.close()

            win.pet.settings["insistent_reminders"] = False
            no_alert = win.trigger_attention_reminder(
                title="Quiet Alert",
                badge_text="⏰ QUIET",
                message="Senyap je",
            )
            self.assertIsNone(no_alert)
            win.close()


if __name__ == "__main__":
    unittest.main()
