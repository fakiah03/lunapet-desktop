"""Comprehensive automated tests for all LunaPet features."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from lunapet.constants import (
    STATE_HAPPY,
    STATE_IDLE,
    STATE_PLAYING,
    STATE_SAD,
    STATE_SLEEPING,
    STATE_WALKING,
)
from lunapet.pet_state import PetState
from lunapet.pet_window import LunaPetWindow
from lunapet.startup import get_startup_command
from lunapet.storage import StorageManager
from lunapet.ui_dialogs import (
    AboutDialog,
    CareCardDialog,
    NotesDialog,
    SettingsDialog,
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
            self.assertEqual(notes.page_label.text(), "1 / 8")
            notes.next_note()
            self.assertEqual(notes.page_label.text(), "2 / 8")
            notes.prev_note()
            self.assertEqual(notes.page_label.text(), "1 / 8")
            notes.close()

            about = AboutDialog(win)
            about.show()
            about.close()
            win.close()


if __name__ == "__main__":
    unittest.main()
