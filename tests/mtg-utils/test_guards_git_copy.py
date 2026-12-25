"""Guard 6: git that a Python script runs in a copy of its own, and in main's checkout."""

# ruff: noqa: F811 (the fixture imported below is named again by each test that takes it)

from __future__ import annotations

import pytest
from test_guards_commands import _ask, _its_own_folder, world  # noqa: F401

from mtg_utils._guards.selftest import World


def _script(world: World, lines: str, name: str = "sweeps.py") -> str:
    """A script of the toolbox's kind: it makes a copy of its own and works in it."""
    text = (
        "import subprocess, tempfile\nfrom pathlib import Path\n"
        "REPO = '{main}'\nwith tempfile.TemporaryDirectory() as tmp:\n"
        "    C = Path(tmp) / 'f-clone/clone'\n"
        "    subprocess.run(['git', 'clone', '-q', '--shared', REPO, str(C)])\n"
    )
    text += "".join(f"    {line}\n" for line in lines.splitlines())
    path = world.temp / "own" / name
    path.write_text(text.replace("{main}", str(world.main)))
    return f"python3 -I {path}"


_G = "g = ['git', '-C', str(C), '-c', 'user.name=nobody']\n"


@pytest.mark.parametrize(
    "lines",
    [
        _G + "subprocess.run([*g, 'checkout', '-q', 'main'], check=True)",
        _G + "subprocess.run([*g, 'commit', '-q', '--no-verify', '-am', 'x'])",
        "subprocess.run(['git', '-C', str(C), 'checkout', '-q', 'main'])",
        "subprocess.run(['git', 'checkout', '-q', 'main'], cwd=str(C))",
        _G + "more = [*g, '-c', 'a.b=c']\nsubprocess.run([*more, 'reset', '--hard'])",
        _G + "p.stat(follow_symlinks=False)\nsubprocess.run([*g, 'checkout', 'side'])",
    ],
)
def test_git_in_a_copy_that_is_not_mains_goes_through(world: World, lines: str):
    command = _script(world, lines)
    assert _ask(world, "cd {main} && " + command) == ""


@pytest.mark.parametrize(
    "lines",
    [
        "g = ['git', '-C', REPO]\nsubprocess.run([*g, 'checkout', 'side'])",
        "g = ['git', '-c', 'a.b=c']\nsubprocess.run([*g, 'checkout', 'side'])",
        "g = ['git', '-C', str(somewhere())]\nsubprocess.run([*g, 'checkout', 'side'])",
        "g = ['git', *more()]\nsubprocess.run([*g, 'checkout', 'side'])",
        _G + "subprocess.run([*g, 'checkout', 'side'], env=theirs)",
        _G + "subprocess.run([*g, '--git-dir=' + REPO, 'checkout', 'side'])",
        _G + "subprocess.run([*g, '-c', 'core.worktree=' + REPO, 'reset', '--hard'])",
        "subprocess.run(['git', 'checkout', 'side'])",
        "subprocess.run(['git', 'checkout', 'side'], cwd=REPO)",
        "g = ['git', '-C', REPO]\nsubprocess.run([*g, 'push'])",
        (
            "for where in (str(C), REPO):\n    g = ['git', '-C', where]\n"
            "    subprocess.run([*g, 'checkout', 'side'])"
        ),
        # a list that may have changed since it was written is judged as before
        _G + "g[2] = REPO\nsubprocess.run([*g, 'checkout', 'side'])",
        _G + "del g[1:]\nsubprocess.run([*g, 'checkout', 'side'])",
        _G + "g.extend(['-C', REPO])\nsubprocess.run([*g, 'checkout', 'side'])",
        _G
        + "g.append('-C')\ng.insert(1, REPO)\nsubprocess.run([*g, 'reset', '--hard'])",
        _G + "h = g\nh[2] = REPO\nsubprocess.run([*g, 'checkout', 'side'])",
        _G + "change(g)\nsubprocess.run([*g, 'checkout', 'side'])",
        (
            "g = ['git', '-C', REPO]\nif tmp:\n    g = ['git', '-C', str(C)]\n"
            "subprocess.run([*g, 'checkout', 'side'])"
        ),
        _G + "more = [*g, 'checkout', 'side']\nmore[2] = REPO\nsubprocess.run(more)",
        # a worktree of the repository is no copy of its own, nor is a link to it
        (
            "subprocess.run(['git', '-C', REPO, 'worktree', 'add', '--detach', str(C)])"
            "\n" + _G + "subprocess.run([*g, 'stash'])"
        ),
        (
            "subprocess.run(['git', '-C', REPO, 'worktree', 'add', str(C)])\n"
            + _G
            + "subprocess.run([*g, 'update-ref', 'refs/heads/main', 'HEAD~1'])"
        ),
        # the name is taken a second way, or given other than by a plain ``g = [...]``
        "g = h = ['git', '-C', str(C)]\nh[2] = REPO\nsubprocess.run([*g, 'stash'])",
        _G + "*g, x = ['git', '-C', REPO, 'x']\nsubprocess.run([*g, 'stash'])",
        _G
        + "match ['git', '-C', REPO]:\n    case [*g]:\n        pass\n"
        + "subprocess.run([*g, 'stash'])",
        _G + "(lambda g: subprocess.run([*g, 'stash']))(['git', '-C', REPO])",
        _G + "def g():\n    pass\nsubprocess.run([*g, 'stash'])",
        _G + "if (g := ['git', '-C', REPO]):\n    subprocess.run([*g, 'stash'])",
        "import os\nos.symlink(REPO, C)\n" + _G + "subprocess.run([*g, 'stash'])",
        "import os\nos.environ['GIT_DIR'] = REPO\n"
        + _G
        + "subprocess.run([*g, 'stash'])",
    ],
)
# invariant: what was refused before stays refused
def test_a_script_still_changes_nothing_in_mains_checkout(world: World, lines: str):
    command = _script(world, lines, "changes.py")
    said = _ask(world, "cd {main} && " + command)
    assert said
    assert not said.startswith("ASK")


@pytest.mark.parametrize(
    "lines",
    [
        _G + "subprocess.run([*g, 'checkout', 'side'])",
        _G + "cmd = [*g, 'checkout', 'side']\nsubprocess.run(cmd)\nsubprocess.run(cmd)",
    ],
)
def test_the_same_list_left_alone_goes_through(world: World, lines: str):
    command = _script(world, lines, "kept.py")
    assert _ask(world, "cd {main} && " + command) == ""


# invariant: what was refused before stays refused
def test_a_worktree_on_disk_is_no_copy_of_its_own(world: World):
    command = _script(
        world,
        f"g = ['git', '-C', '{world.tree}']\nsubprocess.run([*g, 'checkout', 'side'])",
        "there.py",
    )
    assert "by hand" in _ask(world, "cd {main} && " + command)


# invariant: what was refused before stays refused
def test_git_dir_on_the_line_is_no_copy_of_its_own(world: World):
    command = _script(world, _G + "subprocess.run([*g, 'checkout', 'side'])", "env.py")
    said = _ask(world, "cd {main} && GIT_DIR={main}/.git " + command)
    assert "by hand" in said
