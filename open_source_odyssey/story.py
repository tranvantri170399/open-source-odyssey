"""Story graph definition and integrity validation for Open Source Odyssey."""

from __future__ import annotations

from collections import deque

from .models import Choice, Scene

START_SCENE_ID = "start"


def build_story() -> dict[str, Scene]:
    """Return the complete story graph keyed by scene_id."""
    scenes = (
        Scene(
            scene_id="start",
            title="Morning Issue Triage",
            narrative=(
                "It is Day 3 of Global Hack Week: Open Source Week. You clone a popular "
                "developer CLI repository that has an open 'good first issue' labeled "
                "'intermittent test timeout'. How do you kick off your contribution?"
            ),
            choices=(
                Choice(
                    label="Read CONTRIBUTING.md and run the full local test suite first.",
                    next_scene_id="bug_hunt",
                    outcome_text=(
                        "You spot an undocumented environment flag and capture the failing "
                        "seed in a clean test log."
                    ),
                    reputation_delta=2,
                    energy_delta=-1,
                    grant_item="Test Log",
                ),
                Choice(
                    label="Jump straight into editing main without reading the docs.",
                    next_scene_id="quick_patch",
                    outcome_text=(
                        "You tweak two functions quickly, only to realize you committed "
                        "directly onto a dirty main branch."
                    ),
                    reputation_delta=-1,
                    energy_delta=-1,
                ),
                Choice(
                    label="Reproduce two user bug reports and post minimal repro steps.",
                    next_scene_id="community_sync",
                    outcome_text=(
                        "Maintainers notice your concise reproduction scripts and invite "
                        "you to their afternoon triage session."
                    ),
                    reputation_delta=2,
                    energy_delta=-2,
                    grant_item="Repro Script",
                ),
            ),
        ),
        Scene(
            scene_id="bug_hunt",
            title="Tracking the Race Condition",
            narrative=(
                "Your test output points to an async worker pool shutting down before "
                "flushing buffered events. The maintainers value root-cause fixes."
            ),
            choices=(
                Choice(
                    label="Isolate the shutdown barrier and write a deterministic regression test.",
                    next_scene_id="pr_review",
                    outcome_text=(
                        "The race disappears across 100 consecutive test runs, and your new "
                        "regression suite catches the exact edge case."
                    ),
                    reputation_delta=3,
                    energy_delta=-2,
                    grant_item="Regression Suite",
                    requires_item="Test Log",
                ),
                Choice(
                    label="Add a 200ms sleep delay and hope CI stops flaking.",
                    next_scene_id="merge_conflict_boss",
                    outcome_text=(
                        "The delay hides the bug locally, while upstream refactors the "
                        "exact same file and triggers conflicts."
                    ),
                    reputation_delta=-2,
                    energy_delta=-1,
                ),
            ),
        ),
        Scene(
            scene_id="quick_patch",
            title="Detached HEAD Panic",
            narrative=(
                "Git warns that upstream has diverged by 14 commits while your local "
                "changes sit unbranched on main."
            ),
            choices=(
                Choice(
                    label="Create a clean feature branch and cherry-pick only your fix.",
                    next_scene_id="pr_review",
                    outcome_text=(
                        "You recover cleanly with a focused diff and open a well-structured PR."
                    ),
                    reputation_delta=2,
                    energy_delta=-2,
                    grant_item="Clean Diff",
                ),
                Choice(
                    label="Reset blindly and push whatever compiles locally.",
                    next_scene_id="merge_conflict_boss",
                    outcome_text=(
                        "CI rejects the patch immediately and upstream lands a breaking refactor."
                    ),
                    reputation_delta=-2,
                    energy_delta=-2,
                ),
            ),
        ),
        Scene(
            scene_id="community_sync",
            title="Maintainer Office Hours",
            narrative=(
                "During live office hours, the core team prepares the upcoming v1.0.0 "
                "community milestone and asks how you want to help finish it."
            ),
            choices=(
                Choice(
                    label="Turn your repro script into a tested guide and example PR.",
                    next_scene_id="release_prep",
                    outcome_text=(
                        "New contributors test your guide live on stream and verify every command."
                    ),
                    reputation_delta=3,
                    energy_delta=-1,
                    grant_item="Contributor Badge",
                    requires_item="Repro Script",
                ),
                Choice(
                    label="Verify every open PR's release notes entry before tagging.",
                    next_scene_id="release_prep",
                    outcome_text=(
                        "You catch three broken changelog links and standardize the checklist."
                    ),
                    reputation_delta=2,
                    energy_delta=-2,
                ),
            ),
        ),
        Scene(
            scene_id="pr_review",
            title="Pull Request Review",
            narrative=(
                "A lead maintainer reviews your pull request and leaves two thoughtful "
                "questions about edge-case handling and test coverage."
            ),
            choices=(
                Choice(
                    label="Share your regression suite results and explain the invariant clearly.",
                    next_scene_id="ending_maintainer_hero",
                    outcome_text=(
                        "Your clear verification convinces the team immediately—PR merged!"
                    ),
                    reputation_delta=3,
                    energy_delta=-1,
                    requires_item="Regression Suite",
                ),
                Choice(
                    label="Apply every review suggestion, squash commits, and re-run CI.",
                    next_scene_id="ending_silent_debugger",
                    outcome_text=(
                        "Every check turns green and the maintainer merges your clean commit."
                    ),
                    reputation_delta=2,
                    energy_delta=-1,
                    min_reputation=1,
                ),
                Choice(
                    label="Push back without re-running the linter or tests.",
                    next_scene_id="ending_merge_mayhem",
                    outcome_text=(
                        "The review stalls as CI fails on formatting and broken imports."
                    ),
                    reputation_delta=-2,
                    energy_delta=-1,
                ),
            ),
        ),
        Scene(
            scene_id="merge_conflict_boss",
            title="42 Merge Conflicts in upstream/main",
            narrative=(
                "Your branch collides with a major module reorganization. Red conflict "
                "markers span six files."
            ),
            choices=(
                Choice(
                    label="Rebase commit by commit, resolve conflicts, and verify every test.",
                    next_scene_id="ending_silent_debugger",
                    outcome_text=(
                        "Methodical patience pays off: tests pass and your patch lands cleanly."
                    ),
                    reputation_delta=2,
                    energy_delta=-3,
                ),
                Choice(
                    label="Click 'Accept Both Changes' across all six files without testing.",
                    next_scene_id="ending_merge_mayhem",
                    outcome_text=(
                        "Duplicate definitions break the build and close the PR automatically."
                    ),
                    reputation_delta=-3,
                    energy_delta=-1,
                ),
            ),
        ),
        Scene(
            scene_id="release_prep",
            title="Cutting Release v1.0.0",
            narrative=(
                "All critical issues are closed and the release branch is frozen. "
                "One final action remains before publishing."
            ),
            choices=(
                Choice(
                    label="Publish the verified migration guide and tag v1.0.0.",
                    next_scene_id="ending_docs_champion",
                    outcome_text=(
                        "The release ships smoothly and dozens of newcomers star the guide."
                    ),
                    reputation_delta=3,
                    energy_delta=-1,
                    requires_item="Contributor Badge",
                ),
                Choice(
                    label="Run final CLI smoke checks and credit every contributor.",
                    next_scene_id="ending_maintainer_hero",
                    outcome_text=(
                        "Release v1.0.0 passes smoke checks and ships ahead of schedule."
                    ),
                    reputation_delta=2,
                    energy_delta=-1,
                ),
            ),
        ),
        Scene(
            scene_id="ending_maintainer_hero",
            title="Ending: Maintainer Hero",
            narrative=(
                "Your verified fix and clean collaboration earned the team's full trust. "
                "You receive an invitation to join the project's triage team for the next release."
            ),
            ending_tag="MAINTAINER HERO",
        ),
        Scene(
            scene_id="ending_silent_debugger",
            title="Ending: Silent Debugger",
            narrative=(
                "Through careful debugging and clean Git hygiene, you turned a messy bug "
                "into a merged contribution that keeps production reliable."
            ),
            ending_tag="SILENT DEBUGGER",
        ),
        Scene(
            scene_id="ending_docs_champion",
            title="Ending: Docs Champion",
            narrative=(
                "Great open-source tools thrive on clear documentation. Your verified guide "
                "unlocked dozens of first-time contributors during Open Source Week."
            ),
            ending_tag="DOCS CHAMPION",
        ),
        Scene(
            scene_id="ending_merge_mayhem",
            title="Ending: Merge Conflict Mayhem",
            narrative=(
                "Skipping tests and rushing merges stalled your pull request—but every failed "
                "CI run teaches better engineering habits for the next branch."
            ),
            ending_tag="MERGE CONFLICT MAYHEM",
        ),
    )
    story = {scene.scene_id: scene for scene in scenes}
    validate_story_graph(story)
    return story


def validate_story_graph(story: dict[str, Scene], start_id: str = START_SCENE_ID) -> None:
    """Ensure the story graph has a valid root, valid links, and all nodes are reachable."""
    if start_id not in story:
        raise ValueError(f"Missing start scene: {start_id!r}")

    for scene in story.values():
        for choice in scene.choices:
            if choice.next_scene_id not in story:
                raise ValueError(
                    f"Scene {scene.scene_id!r} references missing target {choice.next_scene_id!r}"
                )

    visited: set[str] = set()
    queue: deque[str] = deque([start_id])
    while queue:
        current = queue.popleft()
        if current in visited:
            continue
        visited.add(current)
        for choice in story[current].choices:
            queue.append(choice.next_scene_id)

    unreachable = set(story.keys()) - visited
    if unreachable:
        raise ValueError(f"Unreachable scenes detected: {sorted(unreachable)}")
