"""Guard 6, what the owner himself is asked: in place of a refusal, where the whole typed
command is one ``rm`` of full paths below the folders of our own work, or a clean of
named packages, from the main session in his own window. Everything else is judged as
it was."""

from __future__ import annotations

import json
import time

import pytest

from mtg_utils._guards import commands, config
from mtg_utils._guards.selftest import HELD, World
from mtg_utils._guards.state import FOLDER_VAR, State

ENTRY = "CLAUDE_CODE_ENTRYPOINT"


@pytest.fixture(scope="module")
def world(tmp_path_factory) -> World:
    made = World(tmp_path_factory.mktemp("w"), temporary=["/private/tmp/nowhere"])
    home = made.temp / "home"
    mtg = home / "mtg"
    for folder in (
        "mtg/old/deep",
        "mtg/old2",
        "mtg/kept",
        "mtg/a+b@c:d",
        "mtg/repo-holder/inner/.git",
        "mtg/bare-holder/x.git/objects",
        "mtg/bare-holder/x.git/refs",
        "mtg/checkout/.git",
        "mtg/checkout/packaging",
        "mtg/dotgit-above/.GIT",
        "mtg/dotgit-above/a/b",
        "mtg/bare/objects/pack",
        "mtg/bare/refs",
        "mtg/work/scratch/kept",
        "mtg/empty",
        "mtg-skills-work/other-agent",
        "mtg-skills-work/hooks/old-dir",
        ".cache/mtg-skills/old",
        ".cache/other",
        "Documents/photos",
        ".ssh",
        "elsewhere/old",
        *(f"mtg/many/d{n}" for n in range(21)),
    ):
        (home / folder).mkdir(parents=True)
    for bare in ("mtg/bare-holder/x.git", "mtg/bare"):
        (home / bare / "HEAD").write_text("ref: x\n")
    (mtg / "old" / "deep" / "a.bin").write_bytes(b"x" * 2_000_000)
    (mtg / "old" / "b.bin").write_bytes(b"x" * 10)
    (mtg / "loose.txt").write_text("x\n")
    (mtg / "checkout" / "a.py").write_text("x\n")
    for name in ("Documents/photos/p.jpg", "Documents/tax.pdf", ".ssh/id"):
        (home / name).write_text("x\n")
    (mtg / "link-to-docs").symlink_to(home / "Documents")
    (mtg / "link-to-old").symlink_to(mtg / "old2")
    made.settings["temporary"] = [
        "/private/tmp/nowhere",
        str(mtg / "work" / "scratch"),
    ]
    with State(made.home) as state:  # the guards' folder is as old as the rest
        state.started("a0", HELD, "slice-builder", "")
    time.sleep(0.2)
    made.set(own_hours=0.1 / 3600)  # "older than a day" is older than 0.1 s
    return made


@pytest.fixture(autouse=True)
def _its_own_folder(world, monkeypatch):
    monkeypatch.setenv(FOLDER_VAR, str(world.home))
    monkeypatch.setenv("HOME", str(world.temp / "home"))
    monkeypatch.setenv(ENTRY, "cli")
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)


def _say(
    world: World, command: str, *, agent: str = "", mode: str | None = "default"
) -> str:
    words = {
        "{main}": world.main,
        "{temp}": world.temp,
        "{home}": world.temp / "home",
        "{mtg}": world.temp / "home" / "mtg",
    }
    for mark, real in words.items():
        command = command.replace(mark, str(real))
    event = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "session_id": HELD,
        "cwd": str(world.tree),
        **({"permission_mode": mode} if mode else {}),
        **({"agent_id": agent, "agent_type": "slice-builder"} if agent else {}),
    }
    with State(world.home) as state:
        said = commands.guard(event, state, config.load(world.home))
    if said is None:
        return ""
    return f"ASK: {said.why}" if isinstance(said, config.Ask) else said.why


def _lines(world: World, said: str) -> list[str]:
    """The lines of an ask, one a path, below ``~/mtg``."""
    assert said.startswith("ASK: a recursive delete"), said
    mtg = f"{(world.temp / 'home' / 'mtg').resolve()}/"
    return [line.removeprefix(mtg) for line in said.split("\n")[1:]]


@pytest.mark.parametrize("mode", ["default", "acceptEdits", "plan", "auto"])
def test_the_question_names_each_path_its_files_size_and_age(world, mode):
    said = _say(world, "rm -rf {mtg}/old {mtg}/loose.txt {mtg}/empty", mode=mode)
    old, loose, empty = _lines(world, said)
    assert old.startswith("old: 2 files, 2.0 MB, ")
    assert loose.startswith("loose.txt: 1 file, 2 bytes, ")
    assert empty.startswith("empty: 0 files, 0 bytes, ")
    assert all("hours ago" in n or "age unknown" in n for n in (old, loose, empty))


def test_where_no_birth_time_is_kept_the_age_is_unknown(world, monkeypatch):
    monkeypatch.setattr(commands, "born", lambda _: 0.0)
    assert "age unknown" in _say(world, "rm -rf {mtg}/old")


@pytest.mark.parametrize(
    ("command", "path"),
    [
        ("rm -r {mtg}/old", "old"),
        ("rm  -r  -f -d -v -R {mtg}/old", "old"),
        ("rm -rf ~/mtg/old", "old"),
        ("rm -rf {mtg}/old/", "old"),
        ("rm -rf {mtg}/kept/../old", "old"),
        ("rm -rf {mtg}/a+b@c:d", "a+b@c:d"),
    ],
)
def test_the_real_path_is_named(world, command, path):
    assert [n.split(": ")[0] for n in _lines(world, _say(world, command))] == [path]


@pytest.mark.parametrize(
    "command",
    [
        "rm -rf {home}/.cache/mtg-skills/old",
        "rm -rf {home}/mtg-skills-work/other-agent",
        "rm -rf {mtg}/old {mtg}/kept",
    ],
)
def test_what_else_is_asked(world, command):
    assert _say(world, command).startswith("ASK: a recursive delete")


def test_the_letters_are_the_disks(world):
    if not (world.temp / "home" / "MTG").exists():
        pytest.skip("this system tells the letters apart")
    said = _say(world, "rm -rf {home}/MTG/OLD")
    assert [n.split(": ")[0] for n in _lines(world, said)] == ["old"]


# invariant: not asked, as on the base
@pytest.mark.parametrize(
    "command",
    [
        # not the whole command, or not one rm
        "rm -rf {mtg}/old && rm -rf {mtg}/kept",
        "rm -rf {mtg}/old; echo done",
        "rm -rf {mtg}/old & rm -rf {home}/.ssh/id",
        "rm -rf {mtg}/old\n",
        "rm -rf {mtg}/old\nrm -rf {mtg}/kept",
        "rm -rf {mtg}/old # {mtg}/kept",
        "rm -rf {mtg}/old \\\n {mtg}/kept",
        "cd {mtg} && rm -rf {mtg}/old",
        "cd {mtg}/nowhere; rm -rf {mtg}/old *",
        "mv {home}/Documents {mtg}/old2/ && rm -rf {mtg}/old2",
        "cd -P {mtg}/link-to-docs && cd .. && rm -rf old",
        "setopt globdots; rm -rf {mtg}/old",
        "setopt nocaseglob; rm -rf {mtg}/old",
        "printf -v HOME %s {home}/Documents; rm -rf {mtg}/old",
        "X=1 rm -rf {mtg}/old",
        "noglob rm -rf {mtg}/old",
        "command rm -rf {mtg}/old",
        "env rm -rf {mtg}/old",
        "sudo -A rm -rf {mtg}/old",
        "/bin/rm -rf {mtg}/old",
        "\\rm -rf {mtg}/old",
        "sh -c 'rm -rf {mtg}/old'",
        "eval 'rm -rf {mtg}/old'",
        "find {mtg}/old -delete",
        "echo {mtg}/old | xargs rm -rf",
        # not the options, or not a path written in full
        "rm -rfi {mtg}/old",
        "rm --recursive {mtg}/old",
        "rm -rf -- {mtg}/old",
        "rm {mtg}/old -rf {mtg}/kept",
        "rm -rf {mtg}/old kept",
        "rm -rf ~+/x {mtg}/old",
        "rm -rf {mtg}/ol*",
        "rm -rf {mtg}/old {mtg}/proj/[\\^k]*",
        "rm -rf {mtg}/old $HOME/mtg/kept",
        "rm -rf {mtg}/old '{mtg}/kept'",
        'rm -rf {mtg}/old "{mtg}/kept"',
        "rm -rf {mtg}/old {mtg}/{{kept,old2}}",
        "rm -rf {mtg}/old {mtg}/(kept|old2)",
        "rm -rf {mtg}/old =ls",
        "rm -rf {mtg}/old {mtg}/a\\ b",
        "rm -rf {mtg}/old\t{mtg}/kept",
        # not there, a link, a "." or "..", or no place of ours
        "rm -rf {mtg}/old {mtg}/nope",
        "rm -rf {mtg}/old {mtg}/loose.txt/",
        "rm -rf {mtg}/old {mtg}/nope/../kept",
        "rm -rf {mtg}/old {mtg}/link-to-docs",
        "rm -rf {mtg}/old {mtg}/link-to-old/",
        "rm -rf {mtg}/old {mtg}/link-to-docs/photos",
        "rm -rf {mtg}/old {mtg}/kept/.",
        "rm -rf {mtg}/old {mtg}/kept/..",
        "rm -rf {mtg}/old {mtg}/old/../..",
        "rm -rf {mtg}/old {home}/mtg",
        "rm -rf {mtg}/old {home}/mtg-skills-work",
        "rm -rf {mtg}/old {home}/.cache/mtg-skills",
        "rm -rf {mtg}/old {home}/.cache/other",
        "rm -rf {mtg}/old {home}/.ssh/id",
        "rm -rf {mtg}/old {home}/Documents/tax.pdf",
        "rm -rf {mtg}/old {home}/elsewhere/old",
        "rm -rf {mtg}/old {temp}",
        "rm -rf {mtg}/old /",
        # a repository in it or above it, other sessions' work
        "rm -rf {mtg}/repo-holder",
        "rm -rf {mtg}/bare-holder",
        "rm -rf {mtg}/bare",
        "rm -rf {mtg}/checkout",
        "rm -rf {mtg}/old {mtg}/checkout/packaging",
        "rm -rf {mtg}/old {mtg}/checkout/a.py",
        "rm -rf {mtg}/old {mtg}/dotgit-above/a/b",
        "rm -rf {mtg}/old {mtg}/bare/objects/pack",
        "rm -rf {mtg}/old {mtg}/bare/objects",
        "rm -rf {mtg}/old {main}/mtg-utils",
        "rm -rf {mtg}/work",
        # too many
        "rm -rf " + " ".join(f"{{mtg}}/many/d{n}" for n in range(21)),
    ],
)
def test_every_other_delete_is_not_asked(world, command):
    assert not _say(world, command).startswith("ASK")


def test_one_refused_beside_the_others_refuses_the_step(world):
    said = _say(world, "rm -rf {mtg}/old {home}/.ssh/id")
    assert "there before you began" in said
    assert "asked only where" in said


def test_twenty_paths_are_asked(world):
    command = "rm -rf " + " ".join(f"{{mtg}}/many/d{n}" for n in range(20))
    assert len(_lines(world, _say(world, command))) == 20


# invariant: what was free before is free still, a question never takes its place
@pytest.mark.parametrize(
    "command",
    ["rm -rf {mtg}/loose.txt", "rm -rf {home}/.ssh/id", "rm {mtg}/old/b.bin"],
)
def test_what_went_through_still_does(world, command):
    assert _say(world, command) == ""


def test_a_folder_too_large_to_look_through_stays_refused(world, monkeypatch):
    monkeypatch.setattr(commands, "_LOOK_SECONDS", -1.0)
    said = _say(world, "rm -rf {mtg}/old")
    assert said
    assert not said.startswith("ASK")


# invariant: not asked, as on the base
@pytest.mark.parametrize(
    "name",
    [
        "mtg-skills-work/hooks",
        "mtg-skills-work/hooks/old-dir",
        "mtg-skills-work/HOOKS",
    ],
)
def test_the_hooks_folder_is_never_offered(world, monkeypatch, name):
    hooks = world.temp / "home" / "mtg-skills-work" / "hooks"
    monkeypatch.setattr(commands, "folder", lambda: hooks)
    assert not _say(world, "rm -rf {home}/" + name).startswith("ASK")


# invariant: not asked, as on the base
def test_what_holds_the_hooks_folder_is_never_offered(world, monkeypatch):
    held = world.temp / "home" / "mtg-skills-work" / "other-agent" / "not-yet"
    monkeypatch.setattr(commands, "folder", lambda: held)
    said = _say(world, "rm -rf {home}/mtg-skills-work/other-agent")
    assert not said.startswith("ASK")


# invariant: not asked, as on the base
def test_a_subagent_is_refused_as_before(world):
    with State(world.home) as state:
        state.started("a2", HELD, "slice-builder", "")
    said = _say(world, "rm -rf {mtg}/old", agent="a2")
    assert "there before you began" in said
    assert not said.startswith("ASK")
    assert "asked only" not in said


# invariant: not asked, as on the base
@pytest.mark.parametrize("mode", ["bypassPermissions", "dontAsk", None])
def test_where_no_prompt_is_promised_it_stays_refused(world, mode):
    said = _say(world, "rm -rf {mtg}/old", mode=mode)
    assert not said.startswith("ASK"), said
    assert "there before you began" in said


# invariant: not asked, as on the base
@pytest.mark.parametrize("entry", ["sdk-cli", "sdk-ts", "claude-desktop", "", None])
def test_only_his_own_window_is_asked(world, monkeypatch, entry):
    if entry is None:
        monkeypatch.delenv(ENTRY)
    else:
        monkeypatch.setenv(ENTRY, entry)
    assert not _say(world, "rm -rf {mtg}/old").startswith("ASK")
    assert not _say(world, "uv cache clean ruff").startswith("ASK")


HOOK = {"PermissionRequest": [{"hooks": [{"type": "command", "command": "yes"}]}]}


def _write(path, held) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(held if isinstance(held, str) else json.dumps(held))


USER = "home/.claude/settings.json"
ENABLED = {"enabledPlugins": {"p@m": True}}


# invariant: not asked, as on the base
@pytest.mark.parametrize(
    "files",
    [
        {USER: {"hooks": HOOK}},
        {"home/.claude/settings.local.json": {"hooks": HOOK}},
        {"main/.claude/settings.json": {"hooks": HOOK}},
        {"tree/.claude/settings.local.json": {"hooks": HOOK}},
        {USER: "not JSON"},
        {USER: ENABLED},  # enabled, and nobody can say where it lies
        {"plugin/hooks/hooks.json": {"hooks": HOOK}},
        {"plugin/.claude-plugin/plugin.json": {"hooks": HOOK}},
        {
            "plugin/.claude-plugin/plugin.json": {"hooks": "./other.json"},
            "plugin/other.json": {"hooks": HOOK},
        },
        {"plugin/hooks/hooks.json": "not JSON"},
    ],
)
def test_where_a_hook_may_answer_for_him_nothing_is_asked(world, files):
    installed = {"plugins": {"p@m": [{"installPath": str(world.temp / "plugin")}]}}
    if any(name.startswith("plugin/") for name in files):
        files = {
            USER: ENABLED,
            "home/.claude/plugins/installed_plugins.json": installed,
            **files,
        }
    try:
        for name, held in files.items():
            _write(world.temp / name, held)
        assert not _say(world, "rm -rf {mtg}/old").startswith("ASK")
        assert not _say(world, "uv cache clean ruff").startswith("ASK")
    finally:
        for name in files:
            (world.temp / name).unlink()


def test_an_enabled_plugin_without_such_a_hook_changes_nothing(world):
    installed = {"plugins": {"p@m": [{"installPath": str(world.temp / "quiet")}]}}
    files = {
        USER: ENABLED,
        "home/.claude/plugins/installed_plugins.json": installed,
        "quiet/hooks/hooks.json": {"hooks": {"PreToolUse": []}},
    }
    try:
        for name, held in files.items():
            _write(world.temp / name, held)
        assert _say(world, "rm -rf {mtg}/old").startswith("ASK")
    finally:
        for name in files:
            (world.temp / name).unlink()


@pytest.mark.parametrize(
    "command",
    [
        "uv cache clean ruff",
        "uv cache clean --force chardet mypy",
        "uv cache clean ruff-lsp 2to3",
    ],
)
def test_a_clean_of_named_packages_is_asked_for(world, command):
    said = _say(world, command)
    assert said.startswith("ASK: this clears")
    assert command.split()[-1] in said
    assert ("--force" in said) == ("--force" in command)
    assert "package cache" in _say(world, command, agent="a1")
    assert "package cache" in _say(world, command, mode="bypassPermissions")


# invariant: not asked, as on the base
@pytest.mark.parametrize(
    "command",
    [
        "uv cache clean",
        "uv cache clean --force",
        "uv cache clean --all",
        "uv cache prune",
        "uv cache prune --ci",
        "uv cache clean --cache-dir /x ruff",
        "uv cache clean --cache-dir x ruff",
        "uv cache clean ruff --force",
        "uv cache clean -q ruff",
        "uv cache clean Ruff",
        "uv cache clean zope.interface",
        "uv cache clean ruff\n",
        "uv cache clean $PACKAGES",
        "uv cache clean ruff $X",
        "uv cache clean '*'",
        "uv cache clean ruff; true",
        "for p in ruff mypy; do uv cache clean $p; done",
        "echo ruff | xargs uv cache clean",
        "sh -c 'uv cache clean ruff'",
        "uv cache clean ruff && uv cache prune",
    ],
)
def test_every_other_clean_stays_refused(world, command):
    said = _say(world, command)
    assert "package cache" in said
    assert not said.startswith("ASK")


# invariant: what the hook writes for an ask is an ask and nothing else, on the base too
def test_the_hooks_answer_is_an_ask_and_never_an_allow(world):
    got, said = world.say(
        "Bash",
        {"command": f"cp /dev/null {world.temp}/guards/config.json.new"},
        session=HELD,
    )
    assert got == "ask"
    answer = json.loads(said)["hookSpecificOutput"]
    assert answer["permissionDecision"] == "ask"
    assert set(answer) == {
        "hookEventName",
        "permissionDecision",
        "permissionDecisionReason",
    }


def test_the_hook_asks_the_owner_for_an_old_delete(world):
    got, said = world.say(
        "Bash",
        {"command": f"rm -rf {world.temp}/home/mtg/kept"},
        session=HELD,
        permission_mode="default",
    )
    assert got == "ask", said
    assert json.loads(said)["hookSpecificOutput"]["permissionDecision"] == "ask"
