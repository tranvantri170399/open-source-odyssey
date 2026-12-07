"""Interactive command-line runner for Open Source Odyssey."""

from __future__ import annotations

import argparse
import sys
import textwrap
from pathlib import Path
from typing import Callable, TextIO

from .engine import InvalidChoiceError, SaveFileError, StoryEngine
from .models import GameState, Scene

DEFAULT_SAVE_PATH = Path("savegame.json")


class AnsiPalette:
    """Minimal ANSI color formatter that disables itself cleanly when requested."""

    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled

    def wrap(self, text: str, code: str) -> str:
        """Wrap text with an ANSI SGR escape code if color is enabled."""
        if not self.enabled:
            return text
        return f"\033[{code}m{text}\033[0m"

    def header(self, text: str) -> str:
        return self.wrap(text, "1;36")

    def success(self, text: str) -> str:
        return self.wrap(text, "1;32")

    def warn(self, text: str) -> str:
        return self.wrap(text, "1;33")

    def error(self, text: str) -> str:
        return self.wrap(text, "1;31")

    def dim(self, text: str) -> str:
        return self.wrap(text, "2")


def render_scene(scene: Scene, state: GameState, engine: StoryEngine, palette: AnsiPalette) -> str:
    """Format the current scene, player status, and available choices for terminal output."""
    items = ", ".join(state.inventory) if state.inventory else "none"
    lines = [
        "",
        palette.header(f"=== {scene.title} ==="),
        palette.dim(
            f"[Reputation: {state.reputation} | Energy: {state.energy} | Inventory: {items}]"
        ),
        "",
        textwrap.fill(scene.narrative, width=78),
        "",
    ]
    choices = engine.available_choices(state)
    for idx, choice in enumerate(choices, start=1):
        lines.append(f"  {idx}. {choice.label}")
    if choices:
        lines.append("")
        lines.append(palette.dim("Commands: [1-N] choose | [s] save | [r] restart | [q] quit"))
    return "\n".join(lines)


def parse_scripted_choices(raw: str) -> list[int]:
    """Parse a comma-separated sequence of 1-based choice integers."""
    tokens = [part.strip() for part in raw.split(",") if part.strip()]
    if not tokens:
        raise ValueError("--scripted requires at least one numeric choice.")
    parsed: list[int] = []
    for token in tokens:
        value = int(token)
        if value < 1:
            raise ValueError(f"Scripted choice must be >= 1, got {value}.")
        parsed.append(value)
    return parsed


def run_game(
    engine: StoryEngine,
    initial_state: GameState,
    save_path: Path,
    palette: AnsiPalette,
    input_fn: Callable[[str], str] = input,
    out: TextIO = sys.stdout,
    scripted_choices: list[int] | None = None,
) -> GameState:
    """Run the adventure loop until an ending or user exit."""
    state = initial_state
    script_iter = iter(scripted_choices) if scripted_choices is not None else None

    print(palette.header("OPEN SOURCE ODYSSEY — Choose Your Own Adventure"), file=out)

    while True:
        scene = engine.current_scene(state)
        print(render_scene(scene, state, engine, palette), file=out)

        if scene.is_ending:
            print(palette.success(f"Outcome: {scene.ending_tag}"), file=out)
            print(f"Final Reputation: {state.reputation} | Steps Taken: {len(state.history)}", file=out)
            return state

        if script_iter is not None:
            try:
                choice_num = next(script_iter)
                print(f"> {choice_num}", file=out)
            except StopIteration:
                print(palette.warn("Scripted input finished before reaching an ending."), file=out)
                return state
        else:
            try:
                raw_cmd = input_fn("Your move > ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                print("\nExiting game.", file=out)
                return state

            if raw_cmd == "q":
                print("Goodbye! Keep shipping open source.", file=out)
                return state
            if raw_cmd == "r":
                state = engine.new_game()
                print(palette.warn("Adventure restarted."), file=out)
                continue
            if raw_cmd == "s":
                saved = engine.save_state(state, save_path)
                print(palette.success(f"Saved progress to {saved}"), file=out)
                continue
            try:
                choice_num = int(raw_cmd)
            except ValueError:
                print(palette.error("Enter a valid choice number or command (s, r, q)."), file=out)
                continue

        try:
            state, chosen = engine.apply_choice(state, choice_num)
        except InvalidChoiceError as exc:
            print(palette.error(str(exc)), file=out)
            if script_iter is not None:
                raise
            continue

        print("", file=out)
        print(palette.success(f"-> {chosen.outcome_text}"), file=out)


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="open-source-odyssey",
        description="Interactive CLI choose-your-own-adventure game.",
    )
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI color output.")
    parser.add_argument(
        "--save-file",
        type=Path,
        default=DEFAULT_SAVE_PATH,
        help="Path used when saving progress with [s] (default: savegame.json).",
    )
    parser.add_argument(
        "--load",
        type=Path,
        default=None,
        help="Resume an existing savegame JSON file.",
    )
    parser.add_argument(
        "--scripted",
        type=str,
        default=None,
        help="Run non-interactively with comma-separated choice numbers, e.g. '1,1,1'.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = build_parser()
    args = parser.parse_args(argv)
    use_color = (not args.no_color) and sys.stdout.isatty()
    palette = AnsiPalette(enabled=use_color)
    engine = StoryEngine()

    try:
        state = engine.load_state(args.load) if args.load else engine.new_game()
        scripted = parse_scripted_choices(args.scripted) if args.scripted else None
        run_game(
            engine=engine,
            initial_state=state,
            save_path=args.save_file,
            palette=palette,
            scripted_choices=scripted,
        )
    except (SaveFileError, InvalidChoiceError, ValueError) as exc:
        print(palette.error(f"Error: {exc}"), file=sys.stderr)
        return 1
    return 0
