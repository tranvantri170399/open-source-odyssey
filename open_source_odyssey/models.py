"""Data models and serialization helpers for Open Source Odyssey."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Choice:
    """A player decision leading from one scene to another."""

    label: str
    next_scene_id: str
    outcome_text: str
    reputation_delta: int = 0
    energy_delta: int = 0
    grant_item: str | None = None
    requires_item: str | None = None
    min_reputation: int | None = None


@dataclass(frozen=True)
class Scene:
    """A story node with narrative text and optional branching choices."""

    scene_id: str
    title: str
    narrative: str
    choices: tuple[Choice, ...] = ()
    ending_tag: str | None = None

    @property
    def is_ending(self) -> bool:
        """Return True when this scene terminates the current playthrough."""
        return len(self.choices) == 0


@dataclass(frozen=True)
class GameState:
    """Immutable snapshot of the player's current adventure state."""

    current_scene_id: str
    reputation: int = 0
    energy: int = 10
    inventory: tuple[str, ...] = ()
    history: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the game state into a JSON-compatible dictionary."""
        return {
            "current_scene_id": self.current_scene_id,
            "reputation": self.reputation,
            "energy": self.energy,
            "inventory": list(self.inventory),
            "history": list(self.history),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> GameState:
        """Validate and construct a GameState from a parsed JSON mapping."""
        if not isinstance(payload, dict):
            raise ValueError("Save data must be a JSON object.")

        scene_id = payload.get("current_scene_id")
        reputation = payload.get("reputation")
        energy = payload.get("energy")
        inventory = payload.get("inventory")
        history = payload.get("history")

        if not isinstance(scene_id, str) or not scene_id:
            raise ValueError("Invalid or missing 'current_scene_id'.")
        if not isinstance(reputation, int) or isinstance(reputation, bool):
            raise ValueError("Invalid or missing 'reputation'.")
        if not isinstance(energy, int) or isinstance(energy, bool):
            raise ValueError("Invalid or missing 'energy'.")
        if not isinstance(inventory, list) or not all(isinstance(x, str) for x in inventory):
            raise ValueError("Invalid or missing 'inventory'.")
        if not isinstance(history, list) or not all(isinstance(x, str) for x in history):
            raise ValueError("Invalid or missing 'history'.")

        return cls(
            current_scene_id=scene_id,
            reputation=reputation,
            energy=energy,
            inventory=tuple(inventory),
            history=tuple(history),
        )
