"""Automated tests for the LunaPet MVP."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication

from lunapet.constants import (
    ACCESSORIES,
    ALL_STATES,
    STATE_EATING,
    STATE_HAPPY,
)
from lunapet.pet_state import PetState
from lunapet.pet_window import LunaPetWindow
from lunapet.sprites import SpriteManager
from lunapet.storage import StorageManager


class TestLunaPetMVP(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_storage_missing_and_corrupt_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing_path = Path(tmp) / "does_not_exist.json"
            storage = StorageManager(missing_path)
            data = storage.load()
            self.assertEqual(data["name"], "Luna")
            self.assertEqual(data["hunger"], 80)

            corrupt_path = Path(tmp) / "corrupt.json"
            corrupt_path.write_text("{not valid json!!!", encoding="utf-8")
            corrupt_storage = StorageManager(corrupt_path)
            recovered = corrupt_storage.load()
            self.assertEqual(recovered["name"], "Luna")
            self.assertIn("none", recovered["unlocked_accessories"])

    def test_pet_state_feed_pet_and_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            save_file = Path(tmp) / "save.json"
            pet = PetState(StorageManager(save_file))
            pet.hunger = 50
            pet.happiness = 60

            pet.feed()
            self.assertEqual(pet.state, STATE_EATING)
            self.assertEqual(pet.hunger, 75)
            self.assertEqual(pet.happiness, 68)
            self.assertTrue(save_file.exists())

            pet.pet()
            self.assertEqual(pet.state, STATE_HAPPY)
            self.assertEqual(pet.happiness, 86)

            # Reload from disk and verify values persisted
            reloaded = PetState(StorageManager(save_file))
            self.assertEqual(reloaded.hunger, 75)
            self.assertEqual(reloaded.happiness, 86)
            self.assertEqual(reloaded.total_interactions, 2)

    def test_sprite_generation_all_states_and_accessories(self) -> None:
        sm = SpriteManager(scale=4)
        for state in ALL_STATES:
            for acc in ACCESSORIES:
                frames = sm.get_frames(state, accessory=acc["id"], facing_left=False)
                self.assertEqual(len(frames), 4)
                for pm in frames:
                    self.assertFalse(pm.isNull())
                    self.assertEqual(pm.width(), 128)
                    self.assertEqual(pm.height(), 128)
        icon = sm.create_app_icon()
        self.assertFalse(icon.isNull())

    def test_mvp_window_interactions_and_speech_bubble(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            save_file = Path(tmp) / "window_save.json"
            pet = PetState(StorageManager(save_file))
            win = LunaPetWindow(pet_state=pet)
            win.show()

            # Frameless + always-on-top + translucent
            self.assertTrue(bool(win.windowFlags() & Qt.WindowType.FramelessWindowHint))
            self.assertTrue(bool(win.windowFlags() & Qt.WindowType.WindowStaysOnTopHint))
            self.assertTrue(win.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground))

            # Feed & speech bubble
            win.feed_pet()
            self.assertEqual(win.pet.state, STATE_EATING)
            self.assertTrue(win.bubble.isVisible())
            self.assertTrue(len(win.bubble.label.text()) > 0)

            # Pet interaction
            win.pet_cat()
            self.assertEqual(win.pet.state, STATE_HAPPY)

            # Position clamping & saving
            clamped = win.clamp_to_screen(QPoint(-9999, -9999))
            self.assertGreaterEqual(clamped.x(), 0)
            self.assertGreaterEqual(clamped.y(), 0)

            win.close()
            self.assertTrue(save_file.exists())


if __name__ == "__main__":
    unittest.main()
