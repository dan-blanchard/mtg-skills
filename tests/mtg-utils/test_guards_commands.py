"""Guard 6: what nobody types here, whoever told him to. The command words alone."""

from __future__ import annotations

import os
import time

import pytest

from mtg_utils._guards import commands, config
from mtg_utils._guards.selftest import HELD, World
from mtg_utils._guards.state import FOLDER_VAR, State


@pytest.fixture(scope="module")
def world(tmp_path_factory) -> World:
    made = World(tmp_path_factory.mktemp("w"), temporary=["/private/tmp"])
    for folder in ("old/deep", "logs"):
        (made.temp / folder).mkdir(parents=True)
    (made.temp / "logs" / "a.log").write_text("x\n")
    time.sleep(0.05)
    with State(made.home) as state:
        state.started("a1", HELD, "slice-builder", "")
    time.sleep(0.05)
    (made.temp / "own").mkdir()
    (made.temp / "kill.py").write_text("run(['pkill', '-f', name])\n")
    (made.temp / "push.sh").write_text("cd /w\ngit push origin main\n")
    return made


@pytest.fixture(autouse=True)
def _its_own_folder(world, monkeypatch):
    """After ``conftest``'s, which points every test at an empty one."""
    monkeypatch.setenv(FOLDER_VAR, str(world.home))


def _ask(world: World, command: str, kind: str = "slice-builder") -> str:
    """``why`` it is refused, ``ASK: why`` for the owner, "" where it goes through."""
    words = {"{main}": world.main, "{temp}": world.temp, "{tree}": world.tree}
    for mark, real in words.items():
        command = command.replace(mark, str(real))
    event = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "session_id": HELD,
        "cwd": str(world.tree),
        "agent_id": "a1",
        "agent_type": kind,
    }
    with State(world.home) as state:
        said = commands.guard(event, state, config.load(world.home))
    if said is None:
        return ""
    return f"ASK: {said.why}" if isinstance(said, config.Ask) else said.why


@pytest.mark.parametrize(
    ("command", "why"),
    [
        ("rm -rf {temp}/old", "there before you began"),
        ("rm -r -f {temp}/ol*", "there before you began"),
        ("cd {temp} && rm -rf ./old/deep", "there before you began"),
        ("D={temp}/old; sudo -A rm -fr $D", "there before you began"),
        ("find {temp}/old -delete", "there before you began"),
        ("find {temp}/old -type d -exec rm -r {} +", "there before you began"),
        ("echo {temp}/old | xargs rm -rf", "there before you began"),
        ("python3 -c \"shutil.rmtree('{temp}/old')\"", "there before you began"),
        ("find {temp}/old -print0 | xargs -0 rm -rf", "there before you began"),
        ("rsync -a --delete /tmp/none/ {temp}/old/", "there before you began"),
        (
            "python3 -c \"p = Path('{temp}/old'); shutil.rmtree(p)\"",
            "there before you began",
        ),
        ("rm -rf {tree}", "it is a checkout"),
        ("rm -rf {main}/.git/objects", "git's own folder"),
        ("rm -rf $UNKNOWN", "does not settle"),
        ("rm -rf {temp}/$UNKNOWN", "does not settle"),
        ("rm -rf /private/tmp/claude-501/-a-project/another/x", "other sessions' work"),
        ("git push", "nothing is pushed by hand"),
        ("cd {temp} && git -C {tree} push origin x", "nothing is pushed by hand"),
        ("sh {temp}/push.sh", "nothing is pushed by hand"),
        ("cat > x.sh <<'E'\ngit stash\nE\nsh x.sh", "shared by every worktree"),
        (
            "python3 - <<'E'\nsubprocess.run(['git', 'stash'], cwd=x)\nE",
            "shared by every worktree",
        ),
        ("python3 {temp}/kill.py", "not stopped by its name"),
        ("git stash", "shared by every worktree"),
        ("git -C {main} stash pop", "shared by every worktree"),
        ("true && (cd {tree}; git gc)", "store all worktrees share"),
        ("git fsck --lost-found", "store all worktrees share"),
        ("git -C {main} reset --hard HEAD~1", "in the main checkout"),
        ("git -C {main} clean -fd", "in the main checkout"),
        ("cd $W && git reset --hard", "does not settle"),
        ("git commit --no-verify -m x", "not skipped"),
        ("git commit -qnm x", "not skipped"),
        ("git -c core.hooksPath=/dev/null commit -m x", "not switched off"),
        ("git config core.hooksPath /x", "not switched off"),
        ("git config --unset core.hooksPath", "not switched off"),
        ("pkill -f pytest", "not stopped by its name"),
        ("pkill -P 1 -f x.sh", "not stopped by its name"),
        ("killall python3", "not stopped by its name"),
        ("kill $(pgrep -f x)", "not stopped by its name"),
        ("pgrep x | xargs kill -9", "not stopped by its name"),
        ("ps ax | grep x | awk '{print $1}' | xargs kill", "not stopped by its name"),
        ("kill $(ps ax | grep x | cut -c1-5)", "not stopped by its name"),
        ("uv cache clean", "package cache"),
        ("uv cache prune --force", "package cache"),
        ("uv run deck-tune x.json", "real signals index"),
        (
            "MTG_SKILLS_CACHE_DIR=~/.cache/mtg-skills build-signals-index",
            "real signals",
        ),
        ("dev-guards pass 3 'it is wrong'", "method checker's word alone"),
        ("dev-guards install", "coordinator alone"),
        ("echo x > {main}/.claude/settings.local.json", "ASK: this writes Claude"),
        ("cp /x ~/.claude/settings.json", "ASK: this writes Claude"),
        ("rm {temp}/guards/config.json", "ASK: this writes the guards' memory"),
        (
            "sed -i '' s/a/b/ {main}/mtg-utils/src/mtg_utils/_guards/hook.py",
            "ASK: this writes the guards' own code",
        ),
        (
            "python3 -c \"open('{main}/.claude/settings.json', 'w')\"",
            "ASK: this code writes near",
        ),
    ],
)
def test_what_is_refused(world: World, command: str, why: str):
    assert why in _ask(world, command)


@pytest.mark.parametrize(
    "command",
    [
        "echo 'never rm -rf / and never git stash'",
        "cat > {temp}/own/order.md <<'E'\nrm -rf {temp}/old\ngit push\nE",
        "git commit -qm 'why git stash and pkill are refused'",
        "rm -rf {temp}/own",
        "rm -rf {temp}/old/not-there",
        "rm -r {temp}/logs/a.log",
        "rm {temp}/old/*.txt",
        "T=$(mktemp -d); run; rm -rf $T",
        "H=$(mktemp -d {temp}/old/home.XXXX); rm -rf $H",
        "rm -rf /tmp/mine /private/tmp/claude-501/-a-project/{held}/scratchpad/x",
        "find {tree} -name __pycache__ -exec rm -r {} +",
        "rm -rf {tree}/.ruff_cache",
        "find {temp}/old -name '*.log' -delete",
        "find {temp}/old -type f -print0 | xargs -0 rm -rf",
        "git stash list",
        "cat > x.sh <<'E'\ngit stash\nE\nchmod +x x.sh",
        "python3 -c \"run(['git', 'log', '-1'])\"",
        "git -C {tree} reset --hard HEAD~1",
        "git -C {main} clean -n",
        "git config --get core.hooksPath",
        "git commit -m '-n'",
        "kill 123; kill -0 $(cat my.pid)",
        "pgrep -f x",
        "pkill -TERM -P 4321",
        "uv cache dir",
        "uv cache prune --help",
        "MTG_SKILLS_CACHE_DIR={temp}/c uv run deck-tune x.json",
        "deck-tune --help",
        "cat {main}/.claude/settings.local.json > /tmp/x",
        "python3 -c \"json.load(open('{main}/.claude/settings.json'))\"",
        "sed -n 1,9p {main}/mtg-utils/src/mtg_utils/_guards/hook.py",
        "sed -i '' s/a/b/ {tree}/mtg-utils/src/mtg_utils/_guards/hook.py",
        "dev-guards status",
        "cd {temp} && git init -q new && git -C new stash",
    ],
)
def test_what_goes_through(world: World, command: str):
    assert _ask(world, command.replace("{held}", HELD)) == ""


def test_a_checker_alone_sets_a_verdict(world: World):
    command = "dev-guards verdict docs/dev/methods/x.md allowed 'why'"
    assert "method checker" in _ask(world, command)
    assert _ask(world, command, kind="method-checker") == ""


def test_a_folder_is_dated_by_its_birth_not_its_last_change(world: World):
    assert commands.born(str(world.temp / "nowhere")) is None
    old = world.temp / "old"
    os.utime(old, (1, 1))
    born = commands.born(str(old))
    assert born == getattr(old.stat(), "st_birthtime", 1.0)
