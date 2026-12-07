"""State machine and persistence helpers for Open Source Odyssey."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from .models import Choice, GameState, Scene
from .story import START_SCENE_ID, build_story


class InvalidChoiceError(ValueError):
    """Raised when a player selects an out-of-range or locked choice."""


class SaveFileError(OSError):
    """Raised when saving or loading game state fails validation or I/O."""


class StoryEngine:
    """Deterministic story state engine."""

    def __init__(self, story: dict[str, Scene] | None = None) -> None:
        self._story = story if story is not None else build_story()

    @property
    def story(self) -> dict[str, Scene]:
        """Return the story scene mapping."""
        return self._story

    def new_game(self) -> GameState:
        """Create a fresh starting GameState."""
        return GameState(current_scene_id=START_SCENE_ID, reputation=0, energy=10)

    def current_scene(self, state: GameState) -> Scene:
        """Return the Scene for the given GameState."""
        scene = self._story.get(state.current_scene_id)
        if scene is None:
            raise SaveFileError(f"Unknown scene ID in state: {state.current_scene_id!r}")
        return scene

    def is_choice_unlocked(self, state: GameState, choice: Choice) -> bool:
        """Check whether a choice meets inventory and reputation prerequisites."""
        if choice.requires_item and choice.requires_item not in state.inventory:
            return False
        if choice.min_reputation is not None and state.reputation < choice.min_reputation:
            return False
        return True

    def available_choices(self, state: GameState) -> tuple[Choice, ...]:
        """Return the ordered tuple of unlocked choices in the current scene."""
        scene = self.current_scene(state)
        return tuple(
            choice for choice in scene.choices if self.is_choice_unlocked(state, choice)
        )

    def apply_choice(self, state: GameState, choice_number: int) -> tuple[GameState, Choice]:
        """Apply a 1-based choice index and return the next GameState and chosen Choice."""
        choices = self.available_choices(state)
        if not choices:
            raise InvalidChoiceError("Current scene has no available choices.")
        if choice_number < 1 or choice_number > len(choices):
            raise InvalidChoiceError(
                f"Choice must be between 1 and {len(choices)}, got {choice_number}."
            )

        selected = choices[choice_number - 1]
        new_inventory = list(state.inventory)
        if selected.grant_item and selected.grant_item not in new_inventory:
            new_inventory.append(selected.grant_item)

        next_state = GameState(
            current_scene_id=selected.next_scene_id,
            reputation=state.reputation + selected.reputation_delta,
            energy=max(0, state.energy + selected.energy_delta),
            inventory=tuple(new_inventory),
            history=(*state.history, selected.label),
        )
        return next_state, selected

    def save_state(self, state: GameState, file_path: str | Path) -> Path:
        """Persist GameState atomically as UTF-8 JSON."""
        target = Path(file_path).expanduser().resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(state.to_dict(), indent=2, ensure_ascii=False) + "\n"

        fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=".save-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
            os.replace(tmp_name, target)
        except OSError as exc:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise SaveFileError(f"Failed to save game to {target}: {exc}") from exc
        return target

    def load_state(self, file_path: str | Path) -> GameState:
        """Load and validate a previously saved GameState JSON file."""
        target = Path(file_path).expanduser().resolve()
        try:
            raw = target.read_text(encoding="utf-8")
            parsed = json.loads(raw)
            state = GameState.from_dict(parsed)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            raise SaveFileError(f"Failed to load save file {target}: {exc}") from exc

        if state.current_scene_id not in self._story:
            raise SaveFileError(f"Save file references unknown scene {state.current_scene_id!r}")
        return state
