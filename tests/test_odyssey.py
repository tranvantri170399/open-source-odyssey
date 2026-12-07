"""Unit and CLI integration tests for Open Source Odyssey."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from open_source_odyssey import InvalidChoiceError, SaveFileError, StoryEngine
from open_source_odyssey.cli import AnsiPalette, parse_scripted_choices, run_game
from open_source_odyssey.models import Choice, GameState, Scene
from open_source_odyssey.story import START_SCENE_ID, build_story, validate_story_graph

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class StoryGraphTests(unittest.TestCase):
    """Validate story connectivity, links, and reachability of every ending."""

    def test_default_story_graph_is_valid_and_has_four_endings(self) -> None:
        story = build_story()
        endings = [scene for scene in story.values() if scene.is_ending]
        self.assertEqual(len(endings), 4)
        self.assertEqual(
            {scene.ending_tag for scene in endings},
            {
                "MAINTAINER HERO",
                "SILENT DEBUGGER",
                "DOCS CHAMPION",
                "MERGE CONFLICT MAYHEM",
            },
        )

    def test_validate_story_graph_rejects_broken_link(self) -> None:
        broken = {
            START_SCENE_ID: Scene(
                scene_id=START_SCENE_ID,
                title="Start",
                narrative="Broken link.",
                choices=(Choice(label="Go", next_scene_id="missing", outcome_text="Nope"),),
            )
        }
        with self.assertRaises(ValueError):
            validate_story_graph(broken)

    def test_validate_story_graph_rejects_unreachable_scene(self) -> None:
        graph = {
            START_SCENE_ID: Scene(scene_id=START_SCENE_ID, title="Start", narrative="End."),
            "island": Scene(scene_id="island", title="Island", narrative="Unreachable."),
        }
        with self.assertRaises(ValueError):
            validate_story_graph(graph)


class EngineStateTests(unittest.TestCase):
    """Verify state transitions, locked choice rules, and persistence."""

    def setUp(self) -> None:
        self.engine = StoryEngine()

    def test_apply_choice_updates_reputation_energy_and_inventory(self) -> None:
        start_state = self.engine.new_game()
        next_state, chosen = self.engine.apply_choice(start_state, 1)
        self.assertEqual(chosen.next_scene_id, "bug_hunt")
        self.assertEqual(next_state.current_scene_id, "bug_hunt")
        self.assertEqual(next_state.reputation, 2)
        self.assertEqual(next_state.energy, 9)
        self.assertIn("Test Log", next_state.inventory)
        self.assertEqual(len(start_state.history), 0)
        self.assertEqual(len(next_state.history), 1)

    def test_locked_choice_hidden_when_prerequisite_missing(self) -> None:
        custom_story = {
            START_SCENE_ID: Scene(
                scene_id=START_SCENE_ID,
                title="Root",
                narrative="Pick",
                choices=(
                    Choice(
                        label="Secret",
                        next_scene_id="end",
                        outcome_text="Unlocked",
                        requires_item="Key",
                    ),
                    Choice(label="Normal", next_scene_id="end", outcome_text="Done"),
                ),
            ),
            "end": Scene(scene_id="end", title="End", narrative="Done."),
        }
        engine = StoryEngine(custom_story)
        choices = engine.available_choices(engine.new_game())
        self.assertEqual([c.label for c in choices], ["Normal"])

    def test_invalid_choice_raises_error(self) -> None:
        state = self.engine.new_game()
        with self.assertRaises(InvalidChoiceError):
            self.engine.apply_choice(state, 99)

    def test_save_and_load_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            save_path = Path(tmpdir) / "nested" / "savegame.json"
            state, _ = self.engine.apply_choice(self.engine.new_game(), 3)
            written = self.engine.save_state(state, save_path)
            loaded = self.engine.load_state(written)
            self.assertEqual(loaded, state)

    def test_load_corrupt_or_invalid_save_raises_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_json = Path(tmpdir) / "bad.json"
            bad_json.write_text("{not valid json", encoding="utf-8")
            with self.assertRaises(SaveFileError):
                self.engine.load_state(bad_json)

            unknown_scene = Path(tmpdir) / "unknown_scene.json"
            unknown_scene.write_text(
                json.dumps(
                    {
                        "current_scene_id": "nonexistent",
                        "reputation": 1,
                        "energy": 5,
                        "inventory": [],
                        "history": [],
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaises(SaveFileError):
                self.engine.load_state(unknown_scene)

    def test_game_state_rejects_boolean_stats(self) -> None:
        with self.assertRaises(ValueError):
            GameState.from_dict(
                {
                    "current_scene_id": START_SCENE_ID,
                    "reputation": True,
                    "energy": 10,
                    "inventory": [],
                    "history": [],
                }
            )


class CliIntegrationTests(unittest.TestCase):
    """Verify full playthroughs and CLI flags."""

    def test_scripted_paths_reach_all_four_endings(self) -> None:
        paths = {
            (1, 1, 1): "ending_maintainer_hero",
            (2, 1, 1): "ending_silent_debugger",
            (3, 1, 1): "ending_docs_champion",
            (1, 2, 2): "ending_merge_mayhem",
        }
        engine = StoryEngine()
        palette = AnsiPalette(enabled=False)

        for choices, expected_scene in paths.items():
            buffer = io.StringIO()
            final_state = run_game(
                engine=engine,
                initial_state=engine.new_game(),
                save_path=Path("unused.json"),
                palette=palette,
                out=buffer,
                scripted_choices=list(choices),
            )
            self.assertEqual(final_state.current_scene_id, expected_scene)
            self.assertIn("Outcome:", buffer.getvalue())

    def test_interactive_save_and_quit_commands(self) -> None:
        engine = StoryEngine()
        palette = AnsiPalette(enabled=False)
        commands = iter(["bad", "1", "s", "q"])
        with tempfile.TemporaryDirectory() as tmpdir:
            save_file = Path(tmpdir) / "save.json"
            buf = io.StringIO()
            end_state = run_game(
                engine=engine,
                initial_state=engine.new_game(),
                save_path=save_file,
                palette=palette,
                input_fn=lambda _prompt: next(commands),
                out=buf,
            )
            self.assertEqual(end_state.current_scene_id, "bug_hunt")
            self.assertTrue(save_file.exists())
            self.assertIn("Enter a valid choice number", buf.getvalue())
            self.assertIn("Saved progress", buf.getvalue())

    def test_subprocess_cli_scripted_invocation(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-m", "open_source_odyssey", "--no-color", "--scripted", "3,1,1"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("DOCS CHAMPION", proc.stdout)

    def test_parse_scripted_choices_validation(self) -> None:
        self.assertEqual(parse_scripted_choices("1, 2, 3"), [1, 2, 3])
        with self.assertRaises(ValueError):
            parse_scripted_choices("0,1")


if __name__ == "__main__":
    unittest.main()
