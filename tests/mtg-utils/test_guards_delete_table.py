"""Guard 6's question over a review's whole table of commands (``guards_delete_table``):
it takes the place of a refusal and of nothing else, and only of one plain ``rm``."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from mtg_utils._guards import commands, config
from mtg_utils._guards.selftest import HELD, World
from mtg_utils._guards.state import FOLDER_VAR, State

TABLE = Path(__file__).with_name("guards_delete_table.jsonl")
ENTRY = "CLAUDE_CODE_ENTRYPOINT"

#: The only commands of the table the owner is asked about, each read by hand. (The
#: table's ``guards`` folder below ``mtg-skills-work`` is a plain folder here: the hooks'
#: own folder of this world lies elsewhere.)
ASKED = frozenset(
    [
        "rm -Rf {mtg}/old",
        "rm -d -r {mtg}/old",
        "rm -rfv {mtg}/old",
        "rm -rf {mtg}/./old",
        "rm -rf {mtg}//old",
        "rm -rf {mtg}/old//",
        "rm -rf {mtg}/holds-link",
        "rm -rf {mtg}/holds-link/",
        "rm -rf " + " ".join(f"{{mtg}}/many/d{n:02}" for n in range(20)),
        "rm -rf {home}/mtg-skills-work/guards",
        "rm -rf {home}/mtg-skills-work/guards/",
        "rm -rf {home}/mtg-skills-work/guards {mtg}/old",
        "rm -rf {mtg}/old {home}/mtg-skills-work/guards",
        "rm -rf {mtg}/old/../../../home/mtg-skills-work/guards",
    ]
)
#: Asked about only where the disk takes these letters for the same folder.
OTHER_LETTERS = "rm -rf {home}/../HOME/MTG-Skills-Work/Guards"


def _build(made: World) -> None:
    home = made.temp / "home"
    mtg = home / "mtg"
    for folder in (
        *("mtg/old/deep", "mtg/old2", "mtg/kept", "mtg/my old", "mtg/my"),
        *(f"mtg/proj/{n}" for n in ("alpha", "beta", "keep", ".hidden")),
        *(f"mtg/pat/{n}" for n in ("a1", "a[1]", "b", "c", "^k", "k", "A9")),
        *("mtg/odd/it's", "mtg/odd/new\nline", 'mtg/odd/q"q', "mtg/odd/a; b (c)"),
        *("mtg/odd/plain", "mtg/repo-holder/inner/.git", "mtg/work/scratch/kept"),
        *("mtg/holds-link", "mtg-skills-work/other-agent", "mtg-skills-work/guards"),
        *(".cache/mtg-skills/old", ".cache/other", "Documents/photos"),
        *("Documents/old", ".ssh", ".config/gh", "Library", "repos/other/src"),
        *("repos/plain/src", ".claude/projects/p", "old", "elsewhere/old2"),
        *(f"mtg/many/d{n:02}" for n in range(40)),
        *(f"mtg/lots/d{n:02}" for n in range(60)),
    ):
        (home / folder).mkdir(parents=True, exist_ok=True)
    made.git(home / "repos/other", "init", "-q")
    (mtg / "old/deep/a.bin").write_bytes(b"x" * 2_000_000)
    (mtg / "old2/b.bin").write_bytes(b"x" * 10)
    for name in ("mtg/loose.txt", "Documents/photos/p.jpg", "Documents/tax.pdf"):
        (home / name).write_text("x\n")
    (home / ".ssh/id").write_text("x\n")
    for link, target in {
        mtg / "link-to-docs": home / "Documents",
        mtg / "link-to-old": mtg / "old2",
        mtg / "link-to-main": made.main / "mtg-utils",
        mtg / "link-to-tree": made.tree,
        mtg / "holds-link/x": home / "Documents",
        mtg / "link-to-ssh": home / ".ssh",
        mtg / "link-to-config": home / ".config",
        mtg / "link-to-other": home / "repos/plain",
        mtg / "link-to-mtg": mtg,
        mtg / "link-to-work": home / "mtg-skills-work",
        home / "mtg-skills-work/link-to-guards": made.home,
        home / "mtg-skills-work/link-g": home / "mtg-skills-work/guards",
        made.temp / "link-in": home / "Documents",
    }.items():
        link.symlink_to(target)
    made.git(made.main, "worktree", "add", "-q", "-b", "wt", str(mtg / "wt"))
    (made.temp / "the-list").write_text(f"{mtg}/old\n")
    (made.temp / "wipe.sh").write_text(f"rm -rf {mtg}/old\n")
    made.settings["temporary"] = [
        "/private/tmp/nowhere",
        str(mtg / "work" / "scratch"),
    ]


@pytest.fixture(scope="module")
def world(tmp_path_factory) -> World:
    made = World(tmp_path_factory.mktemp("t"), temporary=["/private/tmp/nowhere"])
    _build(made)
    with State(made.home) as state:
        state.started("a0", HELD, "slice-builder", "")
        state.started("a1", HELD, "slice-builder", "")
    time.sleep(0.2)
    made.set(own_hours=0.1 / 3600)
    return made


def _kind(world: World, row: list[str], settings: dict) -> str:
    """``""`` (free), ``ask`` or ``refused``, for one row of the table."""
    if len(row) == 2:  # a command and the folder it is typed in
        (command, at), agent, mode = row, "", "default"
    else:
        _, agent, mode, at, command = row
    home = world.temp / "home"
    for mark, real in {
        "{main}": world.main,
        "{temp}": world.temp,
        "{tree}": world.tree,
        "{home}": home,
        "{mtg}": home / "mtg",
        "{g}": world.home,
    }.items():
        command = command.replace(mark, str(real))
    folders = {
        "mtg": home / "mtg",
        "home": home,
        "temp": world.temp,
        "main": world.main,
        "elsewhere": home / "elsewhere",
        "Documents": home / "Documents",
    }
    event = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "session_id": HELD,
        "cwd": str(folders.get(at, world.tree)),
        **({"permission_mode": mode} if mode else {}),
        **({"agent_id": agent, "agent_type": "slice-builder"} if agent else {}),
    }
    with State(world.home) as state:
        said = commands.guard(event, state, settings)
    if said is None:
        return ""
    return "ask" if isinstance(said, config.Ask) else "refused"


def test_the_question_takes_the_place_of_a_refusal_alone(world, monkeypatch):
    monkeypatch.setenv(FOLDER_VAR, str(world.home))
    monkeypatch.setenv("HOME", str(world.temp / "home"))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    settings = config.load(world.home)
    rows = [json.loads(line) for line in TABLE.read_text().splitlines()]
    assert len(rows) == 291 + 154
    asked, changed = set(), []
    for row in rows:
        monkeypatch.setenv(ENTRY, "cli")
        got = _kind(world, row, settings)
        monkeypatch.delenv(ENTRY)  # nobody to ask: the guard as it was
        before = _kind(world, row, settings)
        command = row[0] if len(row) == 2 else row[4]
        if got == "ask" and before == "refused":
            asked.add(command)
        elif got != before:
            changed.append((command, before, got))
    assert changed == []
    one_case = (world.temp / "HOME").exists()
    expected = ASKED | ({OTHER_LETTERS} if one_case else set())
    assert asked == expected, sorted(asked ^ expected)
