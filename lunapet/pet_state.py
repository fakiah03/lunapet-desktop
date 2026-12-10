"""Pet state model managing LunaPet's stats, mood, interactions, and unlockable accessories."""

from __future__ import annotations

from typing import Any

from lunapet.constants import (
    ACCESSORIES,
    STATE_EATING,
    STATE_HAPPY,
    STATE_IDLE,
    STATE_PLAYING,
    STATE_SAD,
    STATE_SLEEPING,
    STATE_WALKING,
)
from lunapet.internship import InternshipManager
from lunapet.storage import StorageManager


class PetState:
    """Encapsulates LunaPet's stats, animation state, settings, and persistence."""

    def __init__(self, storage: StorageManager | None = None) -> None:
        self.storage = storage or StorageManager()
        data = self.storage.load()

        self.name: str = data["name"]
        self.hunger: int = data["hunger"]
        self.happiness: int = data["happiness"]
        self.energy: int = data["energy"]
        self.total_interactions: int = data["total_interactions"]
        self.unlocked_accessories: list[str] = list(data["unlocked_accessories"])
        self.equipped_accessory: str = data["equipped_accessory"]
        self.position: list[int] | None = data["position"]
        self.tasks = data["tasks"]
        self.mood_journal = data["mood_journal"]
        self.scheduled_messages: list[dict[str, Any]] = [
            dict(item) for item in data.get("scheduled_messages", [])
        ]
        self.daily_schedule: list[dict[str, Any]] = [
            dict(item) for item in data.get("daily_schedule", [])
        ]
        self.welcome_seen: bool = bool(data.get("welcome_seen", False))
        self.settings: dict[str, Any] = dict(data["settings"])
        self.internship: InternshipManager = InternshipManager(dict(data["internship"]))

        self.state: str = STATE_IDLE
        self.facing_left: bool = False
        self._check_unlocks()
        self._refresh_mood_state()

    @staticmethod
    def _clamp(value: int) -> int:
        return max(0, min(100, int(value)))

    def _check_unlocks(self) -> list[dict[str, Any]]:
        """Unlock any accessories whose interaction threshold has been met."""
        newly_unlocked: list[dict[str, Any]] = []
        for acc in ACCESSORIES:
            acc_id = acc["id"]
            if (
                self.total_interactions >= acc["unlock_at"]
                and acc_id not in self.unlocked_accessories
            ):
                self.unlocked_accessories.append(acc_id)
                newly_unlocked.append(acc)
        return newly_unlocked

    def _record_interaction(self) -> list[dict[str, Any]]:
        self.total_interactions += 1
        return self._check_unlocks()

    def _refresh_mood_state(self) -> None:
        if self.state in (STATE_EATING, STATE_HAPPY, STATE_PLAYING, STATE_SLEEPING, STATE_WALKING):
            return
        if self.is_sad():
            self.state = STATE_SAD
        else:
            self.state = STATE_IDLE

    def is_sad(self) -> bool:
        return self.hunger <= 25 or self.happiness <= 25

    def is_tired(self) -> bool:
        return self.energy <= 20

    def mood_label(self) -> str:
        if self.state == STATE_SLEEPING:
            return "Sleeping 🌙"
        if self.state == STATE_EATING:
            return "Munching 🐟"
        if self.is_sad():
            return "Needs Love 🥺"
        if self.is_tired():
            return "Sleepy 💤"
        if self.happiness >= 80 and self.hunger >= 60:
            return "Purrfect 💜"
        return "Cozy ✨"

    def feed(self) -> list[dict[str, Any]]:
        """Feed the pet, restoring hunger and boosting happiness."""
        self.hunger = self._clamp(self.hunger + 25)
        self.happiness = self._clamp(self.happiness + 8)
        self.energy = self._clamp(self.energy + 5)
        self.state = STATE_EATING
        unlocked = self._record_interaction()
        self.save()
        return unlocked

    def pet(self) -> list[dict[str, Any]]:
        """Pet / headpat the cat, boosting happiness."""
        self.happiness = self._clamp(self.happiness + 18)
        self.state = STATE_HAPPY
        unlocked = self._record_interaction()
        self.save()
        return unlocked

    def play(self) -> list[dict[str, Any]]:
        """Play with the cat: big happiness boost, costs a little energy & hunger."""
        self.happiness = self._clamp(self.happiness + 24)
        self.energy = self._clamp(self.energy - 12)
        self.hunger = self._clamp(self.hunger - 6)
        self.state = STATE_PLAYING
        unlocked = self._record_interaction()
        self.save()
        return unlocked

    def toggle_sleep(self) -> bool:
        """Toggle sleeping state. Returns True if now sleeping."""
        if self.state == STATE_SLEEPING:
            self.state = STATE_SAD if self.is_sad() else STATE_IDLE
            self.save()
            return False
        self.state = STATE_SLEEPING
        self.save()
        return True

    def wake_up(self) -> None:
        if self.state == STATE_SLEEPING:
            self.state = STATE_SAD if self.is_sad() else STATE_IDLE

    def set_idle_or_sad(self) -> None:
        self.state = STATE_SAD if self.is_sad() else STATE_IDLE

    def tick_needs(self) -> None:
        """Periodic stat decay (or energy recovery while sleeping)."""
        if self.state == STATE_SLEEPING:
            self.energy = self._clamp(self.energy + 6)
            self.hunger = self._clamp(self.hunger - 1)
            if self.energy >= 100:
                self.set_idle_or_sad()
        else:
            self.hunger = self._clamp(self.hunger - 2)
            self.happiness = self._clamp(self.happiness - 1)
            self.energy = self._clamp(self.energy - 1)
            if self.state == STATE_IDLE and self.is_sad():
                self.state = STATE_SAD
        self.save()

    def set_name(self, new_name: str) -> str:
        clean = new_name.strip()[:24]
        if clean:
            self.name = clean
            self.save()
        return self.name

    def equip_accessory(self, accessory_id: str) -> bool:
        if accessory_id in self.unlocked_accessories:
            self.equipped_accessory = accessory_id
            self.save()
            return True
        return False

    def next_unlock_info(self) -> tuple[dict[str, Any], int] | None:
        """Return (accessory_dict, remaining_interactions) for the next locked item."""
        for acc in ACCESSORIES:
            if acc["id"] not in self.unlocked_accessories:
                remaining = max(0, acc["unlock_at"] - self.total_interactions)
                return acc, remaining
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "hunger": self.hunger,
            "happiness": self.happiness,
            "energy": self.energy,
            "total_interactions": self.total_interactions,
            "unlocked_accessories": list(self.unlocked_accessories),
            "equipped_accessory": self.equipped_accessory,
            "position": self.position,
            "tasks": self.tasks,
            "mood_journal": self.mood_journal,
            "scheduled_messages": [dict(item) for item in self.scheduled_messages],
            "daily_schedule": [dict(item) for item in self.daily_schedule],
            "welcome_seen": self.welcome_seen,
            "settings": dict(self.settings),
            "internship": dict(self.internship.data),
        }

    def save(self) -> bool:
        return self.storage.save(self.to_dict())
