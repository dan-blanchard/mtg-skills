"""Guard 6, what the owner himself is asked: a typed delete of old things below the
folders of our own work and a clean of named packages, from the main session in his own
window alone. Everything else stays refused."""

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
        "mtg/proj/alpha",
        "mtg/proj/beta",
        "mtg/proj/keep",
        "mtg/my old",
        "mtg/repo-holder/inner/.git",
        "mtg/bare-holder/x.git/objects",
        "mtg/bare-holder/x.git/refs",
        "mtg/work/scratch/kept",
        "mtg/many",
        "mtg-skills-work/other-agent",
        "mtg-skills-work/guards",
        ".cache/mtg-skills/old",
        ".cache/other",
        "Documents/photos",
        ".ssh",
        ".config/gh",
        "Library",
        "repos/other/.git",
        "repos/other/src",
        ".claude/projects/p",
    ):
        (home / folder).mkdir(parents=True)
    (mtg / "bare-holder" / "x.git" / "HEAD").write_text("ref: x\n")
    (mtg / "old" / "deep" / "a.bin").write_bytes(b"x" * 2_000_000)
    (mtg / "old2" / "b.bin").write_bytes(b"x" * 10)
    (mtg / "loose.txt").write_text("x\n")
    (home / "Documents" / "photos" / "p.jpg").write_text("x\n")
    for n in range(commands._MOST_NAMED + 1):
        (mtg / "many" / f"d{n}").mkdir()
    (made.temp / "the-list").write_text(f"{mtg}/old\n")
    (mtg / "link-to-main").symlink_to(made.main / "mtg-utils")
    (mtg / "link-to-docs").symlink_to(home / "Documents")
    (mtg / "link-to-old").symlink_to(mtg / "old2")
    (made.temp / "link-in").symlink_to(home / "Documents")
    made.git(made.main, "worktree", "add", "-q", "-b", "wt", str(mtg / "wt"))
    made.settings["temporary"] = [
        "/private/tmp/nowhere",
        str(mtg / "work" / "scratch"),
    ]
    with State(made.home) as state:  # the guards' folder is as old as the rest
        state.started("a0", HELD, "slice-builder", "")
    time.sleep(0.2)
    made.set(
        own_hours=0.1 / 3600
    )  # "older than a day" is older than a tenth of a second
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
        "{tree}": world.tree,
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


def _named(world: World, said: str) -> list[str]:
    """The paths an ask names, below ``~/mtg``."""
    assert said.startswith("ASK: a recursive delete"), said
    mtg = f"{world.temp}/home/mtg/"
    return sorted(
        part.split(" (")[0].removeprefix(mtg)
        for part in said.split("good: ", 1)[1].split("; ")
    )


@pytest.mark.parametrize("mode", ["default", "acceptEdits", "plan", "auto"])
def test_an_old_folder_is_asked_for_with_its_path_size_and_age(world, mode):
    said = _say(world, "rm -rf {mtg}/old", mode=mode)
    assert _named(world, said) == ["old"]
    assert "2.0 MB" in said
    assert "hours ago" in said or "age unknown" in said


def test_where_no_birth_time_is_kept_the_age_is_unknown(world, monkeypatch):
    monkeypatch.setattr(commands, "born", lambda _: 0.0)
    assert "age unknown" in _say(world, "rm -rf {mtg}/old")


@pytest.mark.parametrize(
    "command",
    [
        "rm -rf {home}/.cache/mtg-skills/old",
        "rm -rf {home}/mtg-skills-work/other-agent",
        "rm -rf {home}/MTG/OLD",
        'rm -rf "$HOME"/mtg/old',
        'rm -rf "{mtg}/my old"',
        "rm -rf {mtg}/old && rm -rf {mtg}/old2",
        "cd {mtg} && rm -rf old",
    ],
)
def test_what_is_offered(world, command):
    if "MTG" in command and not (world.temp / "home" / "MTG").exists():
        pytest.skip("this system tells the letters apart")
    assert _say(world, command).startswith("ASK: a recursive delete")


@pytest.mark.parametrize(
    ("command", "named"),
    [
        ("rm -rf {mtg}/ol*", ["old", "old2"]),
        # "all but", as the shell reads it: never the one folder that stays
        ("rm -rf {mtg}/proj/[^k]*", ["proj/alpha", "proj/beta"]),
        ("rm -rf {mtg}/proj/[!k]*", ["proj/alpha", "proj/beta"]),
        ("rm -rf {mtg}/old {mtg}/loose.txt", ["loose.txt", "old"]),
        ("rm -rf {mtg}/old {mtg}/link-to-docs", ["link-to-docs", "old"]),
        ("rm -rf {mtg}/link-to-old/", ["old2"]),
    ],
)
def test_every_path_that_would_go_is_named(world, command, named):
    assert _named(world, _say(world, command)) == named


def test_a_link_without_a_slash_is_named_as_a_link(world):
    said = _say(world, "rm -rf {mtg}/old {mtg}/link-to-docs")
    assert "the link alone goes" in said


@pytest.mark.parametrize(
    ("command", "why"),
    [
        # not a place that may be offered
        ("rm -rf {home}/Documents", "asked only about what lies below"),
        ("rm -rf {home}/.ssh", "asked only about what lies below"),
        ("rm -rf {home}/.config/gh", "asked only about what lies below"),
        ("rm -rf {home}/Library", "asked only about what lies below"),
        ("rm -rf {home}/repos/other/src", "asked only about what lies below"),
        ("rm -rf {home}/.cache/other", "asked only about what lies below"),
        ("rm -rf {home}/mtg-skills-work", "asked only about what lies below"),
        ("rm -rf {home}/mtg", "asked only about what lies below"),
        ("rm -rf /usr", "asked only about what lies below"),
        ("rm -rf {home}/repos/other", "it is a checkout"),
        ("rm -rf {home}/.claude/projects", "asked only about what lies below"),
        ("rm -rf ~", "asked only about what lies below"),
        ("rm -rf {home}/.ssh {home}/Documents", "asked only about what lies below"),
        ("rm -rf {mtg}/old {home}/.ssh", "asked only about what lies below"),
        ("rm -rf {mtg}/link-to-docs/", "asked only about what lies below"),
        ("rm -rf {mtg}/old {mtg}/link-to-main/", "asked only about what lies below"),
        ("rm -rf {mtg}/link-to-docs/photos", "asked only about what lies below"),
        ("rm -rf {temp}/link-in/photos", "asked only about what lies below"),
        ("rm -rf {mtg}/old/../../Documents", "asked only about what lies below"),
        # main's checkout, git's folders, and what holds other work
        ("rm -rf {main}/mtg-utils", "asked only about what lies below"),
        ("rm -rf {main}", "checkout"),
        ("rm -rf {tree}", "it is a checkout"),
        ("rm -rf {tree}/mtg-utils", "asked only about what lies below"),
        ("rm -rf {main}/.git", "git's own folder"),
        ("rm -rf {mtg}/wt", "it is a checkout"),
        ("rm -rf {mtg}/w*", "a recursive delete"),
        ("rm -rf {mtg}/repo-holder", "a repository lies in it"),
        ("rm -rf {mtg}/bare-holder", "a repository lies in it"),
        ("rm -rf {mtg}/old {mtg}/repo-holder", "a repository lies in it"),
        ("rm -rf {mtg}/work", "other sessions' work"),
        ("rm -rf /private/tmp/claude-501/-a-project/another", "other sessions' work"),
        ("rm -rf {mtg}/many/*", "name 20 at most"),
        ("rm -rf $UNKNOWN", "does not settle"),
        ("rm -rf {mtg}/old/$UNKNOWN", "does not settle"),
        ("rm -rf {mtg}/$UNKNOWN", "does not settle"),
        # a pattern or a list whose meaning this text does not settle
        ("rm -rf {mtg}/old{2..3}", "asked only about a plain"),
        ("rm -rf {mtg}/{old,old2}", "asked only about a plain"),
        ("rm -rf {mtg}/old{,2}", "asked only about a plain"),
        ("rm -rf {mtg}/**/deep", "there before you began"),
        ("rm -rf {mtg}/old {mtg}/proj/[[:alpha:]]*", "asked only about a plain"),
        ("rm -rf {mtg}/old {mtg}/proj/a*~*beta", "asked only about a plain"),
        ("rm -rf {mtg}/old {mtg}/proj/a*#", "asked only about a plain"),
        ("rm -rf '{mtg}/proj/al*'", "there before you began"),
        ("rm -rf {mtg}/proj/al\\*", "there before you began"),
        ("rm -rf {mtg}/old; echo '(done)'", "asked only about a plain"),
        ("find {mtg}/old -delete", "there before you began"),
        ("find {mtg}/old -exec rm -rf {} +", "there before you began"),
        ("echo {mtg}/old | xargs rm -rf", "there before you began"),
        ("sudo -A rm -rf {mtg}/old", "there before you began"),
        ("D={mtg}/old; rm -rf $D", "asked only about a plain"),
        ("rm -rf $(cat {temp}/the-list)", "asked only about a plain"),
        ("rm -rf {mtg}/old `true`", "does not settle"),
        ("python3 -c \"shutil.rmtree('{mtg}/old')\"", "there before you began"),
        ("cat > x.sh <<'E'\nrm -rf {mtg}/old\nE\nsh x.sh", "there before you began"),
        # one refusal in the step wins over the ask
        ("rm -rf {mtg}/old; git stash", "shared by every worktree"),
        ("rm -rf {mtg}/old; git -C {main} checkout side", "main"),
    ],
)
def test_what_stays_refused_in_the_main_session(world, command, why):
    said = _say(world, command)
    assert said, command
    assert not said.startswith("ASK"), said
    assert why in said


def test_the_guards_folder_is_never_offered(world, monkeypatch):
    guards = world.temp / "home" / "mtg-skills-work" / "guards"
    monkeypatch.setattr(commands, "folder", lambda: guards)
    for name in ("guards", "GUARDS"):
        said = _say(world, "rm -rf {home}/mtg-skills-work/" + name)
        assert not said.startswith("ASK"), said


def test_a_subagent_is_refused_as_before(world):
    with State(world.home) as state:
        state.started("a2", HELD, "slice-builder", "")
    said = _say(world, "rm -rf {mtg}/old", agent="a2")
    assert "there before you began" in said
    assert not said.startswith("ASK")
    assert "asked only" not in said


@pytest.mark.parametrize("mode", ["bypassPermissions", "dontAsk", None])
def test_where_no_prompt_is_promised_it_stays_refused(world, mode):
    said = _say(world, "rm -rf {mtg}/old", mode=mode)
    assert not said.startswith("ASK"), said
    assert "there before you began" in said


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
        "uv cache clean ruff polars --force",
    ],
)
def test_a_clean_of_named_packages_is_asked_for(world, command):
    said = _say(world, command)
    assert said.startswith("ASK: this clears")
    assert "ruff" in said
    assert not _say(world, command, agent="a1").startswith("ASK")
    assert "package cache" in _say(world, command, agent="a1")
    assert "package cache" in _say(world, command, mode="bypassPermissions")


@pytest.mark.parametrize(
    "command",
    [
        "uv cache clean",
        "uv cache clean --force",
        "uv cache clean --all",
        "uv cache prune",
        "uv cache prune --ci",
        "uv cache clean --cache-dir /x",
        "uv cache clean $PACKAGES",
        "uv cache clean ruff $X",
        "uv cache clean '*'",
        "for p in ruff mypy; do uv cache clean $p; done",
        "echo ruff | xargs uv cache clean",
        "cat > x.sh <<'E'\nuv cache clean ruff\nE\nsh x.sh",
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
