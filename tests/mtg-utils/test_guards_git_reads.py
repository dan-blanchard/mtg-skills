"""Guard 6: a git command that only reads, with the hooks set to /dev/null."""

# ruff: noqa: F811 (the fixture imported below is named again by each test that takes it)

from __future__ import annotations

import pytest
from test_guards_commands import _ask, _its_own_folder, world  # noqa: F401

_UNHOOKED = "git -c core.hooksPath=/dev/null "


@pytest.mark.parametrize(
    "how",
    [
        "status --short",
        "log --oneline -3",
        "diff HEAD~1",
        "show HEAD:mtg-utils/a.py",
        "ls-files",
        "rev-parse HEAD",
        "cat-file -t HEAD",
        "blame mtg-utils/a.py",
    ],
)
def test_a_reading_of_git_goes_through_with_the_hooks_set_away(world, how):
    assert _ask(world, _UNHOOKED + how) == ""
    assert _ask(world, "git -C {main} -c core.hooksPath=/dev/null " + how) == ""


@pytest.mark.parametrize(
    "command",
    [
        _UNHOOKED + "commit -qm x",
        _UNHOOKED + "add -A",
        _UNHOOKED + "rebase main",
        _UNHOOKED + "branch other",
        "git -c core.hooksPath=/x log",
        "git -c core.hooksPath=/dev/null -c core.hooksPath=/x status",
        "git --config-env=core.hooksPath=X status",
        "GIT_CONFIG_KEY_0=core.hooksPath git status",
        "git config core.hooksPath /dev/null",
    ],
)
# invariant: what was refused before stays refused
def test_the_commit_check_is_still_not_switched_off(world, command):
    assert "not switched off" in _ask(world, command)
