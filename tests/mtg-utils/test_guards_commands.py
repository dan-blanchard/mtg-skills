"""Guard 6: what nobody types here, whoever told him to. The command words alone.

The world is made up (``World``, and a home folder beside it): this repo is public."""

from __future__ import annotations

import subprocess

import pytest

from mtg_utils._guards import commands, config
from mtg_utils._guards.selftest import HELD, World
from mtg_utils._guards.state import FOLDER_VAR, State


@pytest.fixture(scope="module")
def world(tmp_path_factory) -> World:
    made = World(
        tmp_path_factory.mktemp("w"),
        clean=["~/work", "~/.jobs/*/tmp"],
        keep=["~/work/keep", "~/work/results/*/run"],
    )
    for folder in (
        "work/old/deep",
        "work/keep/notes",
        "work/results/one/run",
        "work/results/one/draft",
        "Documents/photos",
        ".jobs/j1/tmp/x",
    ):
        (made.temp / "home" / folder).mkdir(parents=True)
    (made.temp / "home/Documents/photos/a.jpg").write_text("x" * 2_000_000)
    (made.temp / "home/Documents/one.pdf").write_text("x\n")
    (made.temp / "home/work/env.sh").write_text("W=~/work/old\ngit stash\n")
    (made.temp / "home/work/link").symlink_to(made.temp / "home/Documents")
    for tree in (made.main, made.tree):
        for folder in ("mtg-utils/.venv/lib", "mtg-utils/x/__pycache__", "drafts"):
            (tree / folder).mkdir(parents=True)
    (made.temp / "push.sh").write_text("cd /w\ngit push origin main\n")
    made.git(made.main, "branch", "side")
    return made


@pytest.fixture(autouse=True)
def _its_own_folder(world, monkeypatch):
    """After ``conftest``'s, which points every test at an empty one."""
    monkeypatch.setenv(FOLDER_VAR, str(world.home))
    monkeypatch.setenv("HOME", str(world.temp / "home"))


def _ask(
    world: World, command: str, kind: str = "slice-builder", mode: str = "auto"
) -> str:
    """``why`` it is refused, ``ASK: why`` for the owner, "" where it goes through.
    ``kind`` "" is the main session."""
    words = {"{main}": world.main, "{temp}": world.temp, "{tree}": world.tree}
    for mark, real in words.items():
        command = command.replace(mark, str(real))
    event = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "session_id": HELD,
        "cwd": str(world.tree),
        "permission_mode": mode,
        **({"agent_id": "a1", "agent_type": kind} if kind else {}),
    }
    with State(world.home) as state:
        said = commands.guard(event, state, config.load(world.home))
    if said is None:
        return ""
    return f"ASK: {said.why}" if isinstance(said, config.Ask) else said.why


@pytest.mark.parametrize(
    ("command", "why"),
    [
        ("git push", "nothing is pushed by hand"),
        ("cd {temp} && git -C {tree} push origin x", "nothing is pushed by hand"),
        ("sh -c 'cd {tree} && git stash'", "shared by every worktree"),
        ("nohup env A=b timeout 9 git stash", "shared by every worktree"),
        (
            "python3 -I /x/room.py run --slots=2 --what=x -- git stash",
            "shared by every worktree",
        ),
        ("git stash", "shared by every worktree"),
        ("git -C {main} stash pop", "shared by every worktree"),
        ("true && (cd {tree}; git gc)", "store all worktrees share"),
        ("git fsck --lost-found", "store all worktrees share"),
        ("git -C {main} reset --hard HEAD~1", "by the merge alone"),
        ("git -C {main} clean -fd", "by the merge alone"),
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
        ("echo x > {main}/.claude/settings.local.json", "Claude Code's settings"),
        ("cp /x ~/.claude/settings.json", "Claude Code's settings"),
        ("rm {temp}/guards/config.json", "the guards' memory and limits"),
        ("ls | tee {temp}/guards/names.txt", "the guards' memory and limits"),
        ("mv /x {temp}/guards/config.json", "Name the change in your hand-back"),
        (
            "sed -i '' s/a/b/ {main}/mtg-utils/src/mtg_utils/_guards/hook.py",
            "the guards' own code in the main checkout",
        ),
        # what runs the guards' own files is theirs, whatever way it is spelled
        ("python3 -m mtg_utils._guards.passes pass 3 x", "method checker's word"),
        (
            "cd x && uv run python -m mtg_utils._guards.cli verdict x",
            "method checker's",
        ),
        ("python3 {tree}/mtg-utils/src/mtg_utils/_guards/methods.py x", "method check"),
    ],
)
def test_what_is_refused(world: World, command: str, why: str):
    assert why in _ask(world, command)


@pytest.mark.parametrize(
    "command",
    [
        "echo 'never rm -rf / and never git stash'",
        "cat > order.md <<'E'\nrm -rf ~/Documents\ngit push\nE",
        "git commit -qm 'why git stash and pkill are refused'",
        "grep -rn 'rm -rf ~/Documents' . | head",
        "git stash list",
        # a script is not read, however it is run, nor Python, nor what a shell is fed
        "cat > x.sh <<'E'\ngit stash\nE\nsh x.sh; ./x.sh",
        "sh {temp}/push.sh",
        "bash <<'E'\ngit stash\nE",
        ". ~/work/env.sh",
        "python3 -c \"run(['git', 'stash'])\"",
        "python3 - <<'E'\nsubprocess.run(['git', 'stash'], cwd=x)\nE",
        "python3 -c \"shutil.rmtree('/x/y'); os.system('git push')\"",
        "python3 -c \"run(['git', 'log', '-1'])\"",
        "git -C {tree} reset --hard HEAD~1",
        "git -C {main} clean -n",
        "git config --get core.hooksPath",
        "git config core.hooksPath",
        "cd {main}; git -c core.hooksPath=/dev/null --version",
        "git -C {temp}/home config core.hooksPath /x",
        "git commit -m '-n'",
        "kill 123; kill -0 $(cat my.pid)",
        "pgrep -f x",
        "pkill -TERM -P 4321",
        "uv cache dir",
        "uv cache prune --help",
        "MTG_SKILLS_CACHE_DIR={temp}/c uv run deck-tune x.json",
        "deck-tune --help",
        # the guards' own files are read, named and copied from freely
        "cat {main}/.claude/settings.local.json > /tmp/x",
        "cp {temp}/guards/config.json /tmp/x; ls {temp}/guards",
        "sqlite3 {temp}/guards/state.sqlite 'select * from refusals'",
        "echo x > /tmp/y; python3 -c \"open('{temp}/guards/x', 'w')\"",
        "python3 -c \"json.load(open('{main}/.claude/settings.json'))\"",
        "sed -n 1,9p {main}/mtg-utils/src/mtg_utils/_guards/hook.py",
        "sed -i '' s/a/b/ {tree}/mtg-utils/src/mtg_utils/_guards/hook.py",
        "dev-guards status",
        "cd {temp} && git init -q new && git -C new stash",
        # reading, checking, adding and committing the guards' files runs none of them
        "cat mtg-utils/src/mtg_utils/_guards/methods.py",
        "sed -n 1,9p mtg-utils/src/mtg_utils/_guards/passes.py | head",
        "grep -n x mtg-utils/src/mtg_utils/_guards/install.py",
        "uv run ruff check src/mtg_utils/_guards/methods.py",
        "uv run python -m pytest ../tests/mtg-utils/test_guards_methods.py -k passes",
        "python3 -m py_compile mtg-utils/src/mtg_utils/_guards/install.py",
        "git diff mtg-utils/src/mtg_utils/_guards/passes.py",
        "git add mtg-utils/src/mtg_utils/_guards/methods.py && git commit -qm x",
    ],
)
def test_what_goes_through(world: World, command: str):
    assert _ask(world, command) == ""


# invariant: this stays refused, or free, as it was; the test's world has a home now
def test_a_checker_alone_sets_a_verdict(world: World):
    command = "dev-guards verdict docs/dev/methods/x.md allowed 'why'"
    assert "method checker" in _ask(world, command)
    assert _ask(world, command, kind="method-checker") == ""


NOT_YOURS = "not yours to delete: name it in your hand-back"
UNTOLD = "name the full path"
WHOLE = "takes a whole work folder"
ALONE = "send it alone, as one plain command"


@pytest.mark.parametrize(
    "command",
    [
        "rm -rf ~/work/old",
        "rm -r -f ~/work/ol*",
        "cd ~/work && rm -rf ./old/deep",
        "D=~/work/old; sudo -A rm -fr $D/$UNKNOWN",
        "for d in old results/one/draft; do rm -r ~/work/$d; done",
        "find ~/work/old -delete; find ~/work/old -type d -exec rm -r {} +",
        "find ~/work -maxdepth 1 -name 'ol*' | xargs rm -rf",
        "echo ~/work/old | xargs rm -rf",
        "ls ~/work/old | while read x; do rm -r ~/work/old/$x; done",
        "rsync -a --delete /tmp/none/ ~/work/old/",
        "rm -rf ~/work/results/one/draft ~/work/results/*/draft",
        "rm -rf ~/.jobs/j1/tmp/x",
        ". ~/work/env.sh; rm -rf $W/deep",  # it says where, and what it runs is its own
        "rm -rf ~/work/link",  # the link, not what it leads to
        "rm -rf ~/Documents/one.pdf ~/Documents/not-there",  # no folder
        "T=$(mktemp -d); run; rm -rf $T $T/*",
        "rm -rf {tree}/mtg-utils/.venv {tree}/mtg-utils/x/__pycache__",
        "find {tree} -name __pycache__ -exec rm -r {} +",
        "rm -rf {main}/mtg-utils/x/__pycache__",  # a cache is made again anywhere
        # files by a pattern, where it touches nothing kept; a file named whole
        "rm -f ~/work/old/* && unlink ~/work/old/*.x",
        "find ~/work/old -name '*.log' -delete",
        "find ~/work/old -type f -exec rm {} +",
        "rm -f {tree}/*.tmp {tree}/drafts/*; find {tree} -name '*.pyc' -delete",
        "cd ~/work/old && rm -f *.tmp",
        "rm ~/Documents/one.pdf",
    ],
)
# invariant: what was free stays free; a pattern rule must not stop it
def test_what_lies_in_a_work_folder_is_deleted_freely(world: World, command: str):
    """No age, and no question of who made it."""
    assert _ask(world, command) == ""
    assert _ask(world, command, kind="") == ""


@pytest.mark.parametrize(
    ("command", "why"),
    [
        # what is kept: in it, holding some of it, by a pattern
        ("rm -rf ~/work/keep/notes", NOT_YOURS),
        ("rm -rf ~/work/results", NOT_YOURS),
        ("rm -rf ~/work/results/one", NOT_YOURS),
        ("rm -rf ~/work/k*", NOT_YOURS),
        ("rm -rf ~/work/[^x]*", NOT_YOURS),
        ("rm -rf ~/work/results/*/r*", NOT_YOURS),
        ("cd ~/work/results && rm -rf one/run", NOT_YOURS),
        ("find ~/work -name 'x*' -exec rm -r {} +", NOT_YOURS),
        ("rm -rf {temp}/guards", "the guards' memory"),
        # elsewhere
        ("rm -rf ~/Documents/photos", NOT_YOURS),
        ("rm -rf ~/work/link/", NOT_YOURS),
        ("rm -rf ~/work/link/photos", NOT_YOURS),
        ("rm -rf ~/work/old/../../Documents/photos", NOT_YOURS),
        ("rm -rf {tree}", NOT_YOURS),
        ("rm -rf {tree}/drafts", NOT_YOURS),
        ("rm -rf {main}/.git/objects", NOT_YOURS),
        ("rm -rf {main}/mtg-utils/.venv", NOT_YOURS),
        # not told, or a whole work folder: nobody is asked about it
        ("rm -rf $UNKNOWN", UNTOLD),
        ("rm -rf $UNKNOWN/x", UNTOLD),
        ("rm -rf ~/Documents/$UNKNOWN", UNTOLD),
        ("rm -rf ~/Documents/p*", UNTOLD),
        ("cd ~/work/old; rm -rf *", UNTOLD),
        ("rm -rf $(cat list.txt)", UNTOLD),
        ("grep -l x y | xargs rm -rf", UNTOLD),
        ("rm -rf ~/work", WHOLE),
        ("rm -rf ~/work/$UNKNOWN", WHOLE),
        ("rm -rf ~/wor*", WHOLE),
        ("rm -rf ~/**/deep", WHOLE),
        ("rm -rf ~", WHOLE),
        ("rm -rf /", WHOLE),
    ],
)
def test_what_an_agent_does_not_delete(world: World, command: str, why: str):
    assert why in _ask(world, command)
    if why in (UNTOLD, WHOLE):
        assert why in _ask(world, command, kind="")
        assert _ask(world, command, kind="")[:4] != "ASK:"


@pytest.mark.parametrize(
    "command",
    [
        "rm -f ~/work/keep/notes/*",
        "unlink ~/work/keep/notes/*",
        "rm -f -- ~/work/results/*/r?n",
        "find ~/work/keep -name '*.parquet' -delete",
        "find ~ -name '*.json' -delete",
        "find ~/work -type f -mtime +7 | xargs rm -f",
        "find ~/Documents -type f -print0 | xargs -0 rm -rf",
        "find ~/Documents -name '*.log' -delete",
        "find ~/Documents -type f -exec rm {} +",
        "rm -f {main}/mtg-utils/*.py.bak",
    ],
)
def test_no_delete_by_a_pattern_of_what_is_kept_or_outside(world: World, command: str):
    for kind in ("slice-builder", ""):
        said = _ask(world, command, kind=kind)
        assert UNTOLD in said
        assert said[:4] != "ASK:"
    recursive = "rm -rf" in command
    assert said.startswith(f"a {'recursive ' * recursive}delete of `")


def test_a_question_names_all_that_goes_and_a_refusal_beats_it(world: World):
    said = _ask(world, "rm -rf {temp}/guards ~/Documents", kind="")
    home = world.temp / "home"
    assert said.startswith(
        f"ASK: change or delete {world.temp}/guards, {home}/Documents?"
    )
    for also, why in (("~/work", WHOLE), ("~/Documents/p*", UNTOLD)):
        said = _ask(world, f"rm -rf {{temp}}/guards {also}", kind="")
        assert said[:4] != "ASK:"
        assert why in said


@pytest.mark.parametrize(
    ("command", "kind", "opens"),
    [
        ("rm -rf ~/Documents/photos", "slice-builder", "~/Documents/photos: not yours"),
        ("rm -rf ~/Documents/photos; ls", "", "~/Documents/photos: this needs"),
        ("uv cache prune", "slice-builder", "`uv cache prune`: the package cache"),
        ("uv cache prune; ls", "", "`uv cache prune`: this needs"),
        ("gh pr merge 3; ls", "", "`gh pr merge 3`: this needs"),
        ("gh pr merge", "", "`gh pr merge`: nothing is pushed"),
        ("cd {tree} && git stash", "", "`git stash`: git's stashes"),
        ("cd {tree} && pkill -f x", "", "`pkill -f x`: a program is not stopped"),
        ("git -C {main} clean -fd", "", "`git clean` by hand"),
        (
            "rm {temp}/guards/config.json",
            "slice-builder",
            "{temp}/guards/config.json: ",
        ),
        ("dev-guards install --settings x.json; ls", "", "`dev-guards install --se"),
        ("dev-guards install --settings x.json", "slice-builder", "`dev-guards inst"),
    ],
)
def test_a_refusal_opens_with_what_it_means_once(
    world: World, command: str, kind: str, opens: str
):
    said = _ask(world, command, kind=kind)
    opens = opens.replace("{temp}", str(world.temp))
    assert said.startswith(opens)
    assert said.count(opens) == 1


def test_new_folders_and_a_new_keep_list_are_the_owners_to_give(world: World):
    for command in (
        "dev-guards install --settings /x/s.json",
        "uv run dev-guards install --settings /x/s.json",
    ):
        said = _ask(world, command, kind="")
        assert said.startswith("ASK: change what the guards let go, by `dev-guards")
        assert len(said.split("\n")) == 3
        assert "the coordinator alone" in _ask(world, command)
    assert _ask(world, "dev-guards install", kind="") == ""


def test_other_capitals_hide_nothing_that_is_kept(world: World, monkeypatch):
    """A Mac's disk tells none apart."""
    monkeypatch.setattr(commands, "_folder", lambda _: True)
    for command in ("rm -rf ~/work/Keep/x", "rm -rf ~/work/RESULTS/one"):
        assert NOT_YOURS in _ask(world, command)


def test_the_scratch_of_another_projects_sessions_is_not_ours(world, monkeypatch):
    monkeypatch.setattr(commands, "_folder", lambda _: True)
    world.set(clean=["/private/tmp"])
    ours = str(world.main).replace("/", "-").replace(".", "-").replace("_", "-")
    try:
        for free in (
            "x",
            "x/y",
            f"claude-501/{ours}/s1/scratchpad/x",
            "claude-501/s/x",
        ):
            assert _ask(world, f"rm -rf /private/tmp/{free}") == ""
        for other in ("claude-501/-a-project/s1", "claude-501", "claude-501/*"):
            assert _ask(world, f"rm -rf /private/tmp/{other}") != ""
        assert "takes a whole work folder" in _ask(world, "rm -rf /private/tmp")
        assert UNTOLD in _ask(world, "rm -rf /private/tmp/*")
    finally:
        world.set(clean=["~/work", "~/.jobs/*/tmp"])


def test_until_the_file_names_what_is_kept_all_of_our_own_is(world: World):
    settings = config.defaults(str(world.main), str(world.home))
    assert settings["keep"] == [f for f in settings["clean"] if f in config.OURS]
    assert len(settings["keep"]) == 3


@pytest.mark.parametrize(
    ("command", "said"),
    [
        (
            "rm -rf ~/Documents/photos",
            (
                "delete ~/Documents/photos for good?\n1 file, 2.0 MB.\n"
                "It lies outside the work folders: nothing says it can be made again"
            ),
        ),
        (
            "rm -r ~/work/results/one/run ~/work/old",
            (
                "delete ~/work/results/one/run for good?\n0 files, 0.0 MB.\n"
                "It is on the list of what cannot be made again"
            ),
        ),
        ("uv cache clean", "clear uv's package cache of everything?\nThe whole cache:"),
        ("uv cache clean --force a b", "clear uv's package cache of a b?"),
        ("uv cache prune", "clear uv's package cache of what is old?"),
        ("gh pr merge 3 --squash", "merge pull request 3 into GitHub's main, past"),
        (
            "rm {temp}/guards/config.json",
            "change or delete {temp}/guards/config.json?\n",
        ),
        (
            "echo x > ~/.claude/settings.json",
            "change or delete {temp}/home/.claude/settings",
        ),
    ],
)
def test_the_main_session_puts_it_to_the_owner_in_three_lines(
    world: World, monkeypatch, command: str, said: str
):
    monkeypatch.setenv("PATH", "/usr/bin:/bin")  # no `gh` that is signed in
    monkeypatch.setenv("UV_CACHE_DIR", str(world.temp / "home/work/old"))
    got = _ask(world, command, kind="")
    assert got.startswith("ASK: " + said.replace("{temp}", str(world.temp)))
    assert len(got.split("\n")) == 3
    # an agent never asks, and nobody asks from the midst of other commands
    assert _ask(world, command)[:4] not in ("ASK:", "")
    several = [f"{command}; ls", f"cd /x && {command}", f"{command} | tail -1"]
    several.append(f"sh -c '{command} && ls'")
    if ">" not in command:
        several.append(f"{command} > /tmp/x")
    for one in several:
        assert ALONE in _ask(world, one, kind="")
    assert ALONE in _ask(world, command, kind="", mode="bypassPermissions")


#: The 42 steps the guards really refused from 2026-12-24 to 2026-12-25, by their
#: numbers, cut to what was judged. (The launches and rulings among them, 6 7 8 12 22 23
#: 24 25 38 45 46 61, are other guards': their tests stand as they stood.)
REAL = {
    5: ("a", "pkill -f 'x/moves.sh' ; cd {tree}; python3 -I - <<'E'\nx\nE", "refuse"),
    9: (
        "a",
        (
            "for p in $(ps ax -o pid,command | grep 'x.sh' | awk '{print $1}'); do ps -p $p"
            "; kill $p; done"
        ),
        "refuse",
    ),
    13: ("a", "python3 - <<'E'\nx\nE\npkill -f go.sh; rm -rf __pycache__", "refuse"),
    16: ("a", 'pkill -f "what=x -- zsh -c" ; sleep 1', "refuse"),
    19: ("a", 'pkill -f "x/figs.sh"; kill 62225 2>/dev/null; cd /x', "refuse"),
    20: ("a", 'pkill -f "figs.py against 2 60"; sleep 1; cat ~/x | head', "refuse"),
    28: (
        "a",
        (
            "for p in $(ps -Ao pid,command | grep '[r]oom.py run' | awk '{print $1}'); do"
            " kill $p; done"
        ),
        "refuse",
    ),
    31: ("", "P=($(ps axo pid,pgid | awk '$2==1{print $1}')); kill ${P[@]}", "refuse"),
    37: (
        "a",
        (
            ". ~/work/env.sh; P=$(ps -axo pid,command | grep both.sh | awk '{print $1}');"
            " for p in $P; do for c in $(pgrep -P $p); do kill $c; done; kill $p; done"
        ),
        "refuse",
    ),
    43: ("a", 'P=$(pgrep -f "what=x"); for p in ${=P}; do kill $p; done', "refuse"),
    44: ("a", "pkill -f \"what=x\" ; cat > ~/work/p.py <<'E'\nx\nE", "refuse"),
    48: (
        "a",
        (
            "pkill -P $$; ps ax -o pid,command | grep x | awk '{print $1}' | while read p;"
            " do kill $p; done"
        ),
        "refuse",
    ),
    50: (
        "a",
        (
            "P=$(ps -axo pid,command | grep x | awk '{print $1}' | tr '\\n' ' ');"
            " for p in $P; do kill $p; done"
        ),
        "refuse",
    ),
    17: ("", "uv cache clean --force a b", "ask"),
    # as it was typed, among others: sent alone, he is asked
    "17 whole": ("", "uv cache clean --force a b 2>&1 | tail -4; df -k /", "refuse"),
    4: ("", "rm -r ~/work/old", ""),
    11: (
        "a",
        "python3 -c \"c=sqlite3.connect('file:{temp}/guards/state.sqlite?mode=ro')\"",
        "",
    ),
    14: ("", "rm -r ~/.jobs/j1/tmp/x; df -k / | awk 'NR==2{print $4}'", ""),
    18: (
        "",
        (
            "cd {main}; git -c core.fsmonitor= -c core.hooksPath=/dev/null --version; test"
            " -d ./.git && echo dir"
        ),
        "",
    ),
    26: ("", "python3 - <<'E'\nrun(['git', 'checkout', '-q', 'x'], cwd=c)\nE", ""),
    27: ("", "python3 - <<'E'\nrun([*g, 'checkout', '-b', 'x'])\nE", ""),
    39: (
        "a",
        (
            "python3 - <<'E'\nos.chdir('{tree}')\np = Path('mtg-utils/a.py')\n"
            "p.write_text('x')\nE"
        ),
        "",
    ),
    40: ("", "rm -r ~/work/old/deep", ""),
    47: ("", "rm -r ~/work/old/target/release/build", ""),
    51: ("a", "python3 -I {temp}/push.sh; echo exit $?", ""),
    53: ("a", "cat > ~/work/x.sh <<'E'\n#!/bin/sh\ngit push -q origin main\nE", ""),
    54: (
        "a",
        (
            "set -e\nS=~/work/old\n/bin/rm -rf $S/deep; mkdir -p $S/deep\n"
            "git -C {tree} archive x | tar -x -C $S/deep"
        ),
        "",
    ),
    55: ("", "python3 -I - <<'E'\ns = s.replace(a, 'git push origin main')\nE", ""),
    59: ("a", "python3 -I - <<E\ns=s.replace(a, 'git push -q origin x')\nE", ""),
    60: ("a", "sh -n {temp}/push.sh && echo ok", ""),
    62: (
        "a",
        (
            "cat > ~/work/p.py <<'E'\nrun(['git', 'config', '--unset',"
            " 'core.hooksPath'])\nE\npython3 ~/work/p.py"
        ),
        "",
    ),
}


@pytest.mark.parametrize("no", REAL)
def test_the_steps_that_were_really_refused(world: World, no):
    who, command, want = REAL[no]
    got = _ask(world, command, kind="slice-builder" if who else "")
    assert ("ask" if got.startswith("ASK") else "refuse" if got else "") == want


MERGE = "by the merge alone"


# invariant: this stays refused, or free, as it was; the test's world has a home now
@pytest.mark.parametrize(
    ("command", "why"),
    [
        *(
            (f"git -C {{main}} {how}", MERGE)
            for how in (
                "merge --ff-only side",
                "commit -qam x",
                "pull",
                "pull --ff-only origin main",
                "rebase origin/main",
                "reset --keep side",
                "reset HEAD~1",
                "cherry-pick side",
                "revert HEAD",
                "am x.patch",
                "checkout side",
                "checkout -b new",
                "checkout -- mtg-utils/a.py",
                "switch side",
                "restore mtg-utils/a.py",
                "bisect start",
                "bisect reset",
                "clean -fd",
                "apply x.patch",
                "rm mtg-utils/a.py",
                "mv mtg-utils/a.py b.py",
                "branch -f main side",
                "branch -d main",
                "branch -m other",
                "update-ref refs/heads/main side",
                "read-tree side",
                "update-ref refs/heads/side HEAD",
                "symbolic-ref HEAD refs/heads/side",
                "fetch origin main:main",
                "fetch origin x:y",
                "fetch . side:main",
            )
        ),
        ("cd {main} && nice git merge side", MERGE),
        ("cd {main}/mtg-utils; git commit -qm x", MERGE),
        # main itself, from any worktree
        ("git branch -f main HEAD", MERGE),
        ("git branch -D main", MERGE),
        ("git branch -M main old", MERGE),
        ("git checkout -B main", MERGE),
        ("git switch -C main", MERGE),
        ("git update-ref refs/heads/main HEAD", MERGE),
        ("git update-ref --stdin <<'E'\nupdate refs/heads/main HEAD\nE", MERGE),
        ("git fetch . HEAD:main", MERGE),
        ("git fetch origin +side:refs/heads/main", MERGE),
        # a file git tracks there
        ("echo x > {main}/mtg-utils/a.py", "mtg-utils/a.py in"),
        ("cd {main} && echo x >> mtg-utils/a.py", "mtg-utils/a.py in"),
        ("sed -i '' s/a/b/ {main}/mtg-utils/a.py", "mtg-utils/a.py in"),
        ("rm {main}/mtg-utils/a.py", "mtg-utils/a.py in"),
        ("mv {main}/mtg-utils/a.py /tmp/", "mtg-utils/a.py in"),
        ("mv /tmp/a.py {main}/mtg-utils/", "mtg-utils/a.py in"),
        ("cp /tmp/x.py {main}/mtg-utils/a.py", "mtg-utils/a.py in"),
        ("cat x | tee {main}/mtg-utils/a.py", "mtg-utils/a.py in"),
    ],
)
def test_main_and_its_checkout_are_changed_by_the_merge_alone(world, command, why):
    said = _ask(world, command)
    assert why in said
    assert "worktree add" in said  # what to do instead
    assert "slice-kit merge" in said


# invariant: this stays refused, or free, as it was; the test's world has a home now
@pytest.mark.parametrize(
    "command",
    [
        *(
            f"git -C {{main}} {how}"
            for how in (
                "fetch origin",
                "fetch -q --prune origin",
                "fetch origin main",
                "fetch origin +refs/heads/*:refs/remotes/origin/*",
                "status --short",
                "log --oneline -3 main",
                "show HEAD:mtg-utils/a.py",
                "diff main side",
                "worktree list",
                "worktree prune",
                "worktree add -q {temp}/another -b another main",
                "branch side-two main",
                "branch -D side",
                "branch --list main",
                "rev-parse main",
                "bisect log",
                "symbolic-ref HEAD",
                "ls-files",
            )
        ),
        "git merge main",
        "git rebase main",
        "git checkout -b fresh main",
        "git checkout main -- mtg-utils/a.py",
        "git reset --hard main",
        "git commit -qam x",
        "git pull --rebase origin main",
        "echo x > mtg-utils/a.py",
        "cp {main}/mtg-utils/a.py /tmp/x.py",
        "cat {main}/mtg-utils/a.py > /tmp/x",
        "echo x > {main}/new-and-not-tracked.log",
        "python3 -c \"print(open('{main}/mtg-utils/a.py').read())\"",
        "cd {main}/mtg-utils && uv run --offline slice-kit merge a b c --review d",
    ],
)
def test_what_leaves_main_as_it_is_goes_through(world: World, command: str):
    assert _ask(world, command) == ""


def test_the_main_session_sets_mains_checkout_back_to_githubs(world, tmp_path):
    """Free once another branch holds what stands there; else the two steps are said."""
    theirs, main = tmp_path / "github.git", tmp_path / "main"
    world.git(tmp_path, "clone", "-q", "--bare", str(world.main), str(theirs))
    world.git(tmp_path, "clone", "-q", str(theirs), str(main))
    github = world.git(main, "rev-parse", "origin/main")
    (main / "stray.py").write_text("X = 1\n")
    stray = world.commit(main, "never reviewed")
    before = world.settings["main"]
    world.set(main=str(main))
    back = f"git -C {main} reset --keep origin/main"

    def refused(command: str = back, kind: str = "") -> str:
        return _ask(world, command, kind=kind)

    try:
        assert f"git -C {main} branch stray/<a name> main`" in refused()
        assert f"`{back}`" in refused()
        assert refused(f"git -C {main} branch stray/today main") == ""
        world.git(main, "branch", "stray/today", "main")
        assert "fetch origin" in refused()  # nothing says yet what GitHub has
        world.git(main, "fetch", "-q", "origin")
        assert refused() == ""
        assert refused(f"cd {main} && git reset -q --keep {github[:12]}") == ""
        assert MERGE in refused(kind="slice-builder")
        for other in ("--hard origin/main", "--keep HEAD", "--keep", f"--keep {stray}"):
            assert "by two steps" in refused(f"git -C {main} reset {other}"), other
        for other in (
            "cherry-pick x",
            "merge origin/main",
            "checkout x",
            "commit -m x",
        ):
            assert MERGE in refused(f"git -C {main} {other}")
        # moved by hand, `origin/main` is not what GitHub has
        world.git(main, "update-ref", "refs/remotes/origin/main", stray)
        assert "by two steps" in refused()
        world.git(main, "update-ref", "refs/remotes/origin/main", github)
        subprocess.run(back.split(), check=True)
        assert world.git(main, "rev-parse", "main") == github
        assert world.git(main, "rev-parse", "stray/today") == stray
    finally:
        world.set(main=before)


# invariant: this stays refused, or free, as it was; the test's world has a home now
@pytest.mark.parametrize("tool", ["Write", "Edit", "NotebookEdit"])
def test_a_tracked_file_of_main_is_not_edited(world: World, tool: str):
    key = "notebook_path" if tool == "NotebookEdit" else "file_path"
    got, said = world.say(tool, {key: f"{world.main}/mtg-utils/a.py"})
    assert got == "refuse"
    assert "mtg-utils/a.py in" in said
    assert world.say(tool, {key: f"{world.main}/scratch.py"})[0] == "pass"
    assert world.say(tool, {key: f"{world.tree}/mtg-utils/a.py"})[0] == "pass"


# invariant: this stays refused, or free, as it was; the test's world has a home now
@pytest.mark.parametrize(
    "command",
    [
        "gh pr merge 3 --squash",
        "gh api -X POST repos/{owner}/{repo}/merges -f base=main -f head=x",
        "gh api --method PATCH repos/o/r/git/refs/heads/main -f sha=1",
        "gh api --method=DELETE repos/o/r/branches/main/protection",
        "gh api -XPUT repos/o/r/pulls/3/merge",
        "gh api repos/o/r/merges -f base=main",
        "gh api repos/o/r/merges --input x.json",
        "gh api graphql -f query='mutation { mergePullRequest(input: {}) { x } }'",
        "gh repo edit --default-branch x",
        "gh repo delete o/r --yes",
        "gh ruleset delete 3",
        "git send-pack origin main",
        "git -c alias.x=push x origin main",
    ],
)
def test_github_is_not_written_by_hand(world: World, command: str):
    said = _ask(world, command)
    assert "by hand" in said
    assert "slice-kit merge" in said


# invariant: this stays refused, or free, as it was; the test's world has a home now
@pytest.mark.parametrize(
    "command",
    [
        "gh api repos/{owner}/{repo}/commits/x/check-runs?per_page=100",
        "gh api -X GET search/issues -f q=x",
        "gh api --paginate repos/o/r/issues --jq '.[].title'",
        "gh api graphql -f query='query { viewer { login } }'",
        "gh run list --branch main",
        "gh run view 3 --log-failed",
        "gh pr view 3",
        "gh issue view 7",
        "gh repo view",
        "gh ruleset list",
        "gh pr create --title x --body y",
    ],
)
def test_github_is_read_freely(world: World, command: str):
    assert _ask(world, command) == ""


# invariant: this stays refused, or free, as it was; the test's world has a home now
@pytest.mark.parametrize(
    ("command", "refused"),
    [
        ("pgrep -f x | while read p; do kill $p; done", True),
        # the children of one program, by its number: no name in it
        ("kill 95 $(pgrep -P 95) $(pgrep -P 96 2>/dev/null)", False),
        ("K=($(pgrep -P 95)); for k in $K; do kill $k; done", False),
        ("pgrep -P 95 | xargs kill", False),
        ("pgrep -P 95 | while read p; do kill $p; done", False),
    ],
)
def test_a_program_is_told_by_its_number(world: World, command: str, refused: bool):  # noqa: FBT001
    assert bool(_ask(world, command)) is refused


# invariant: this stays refused, or free, as it was; the test's world has a home now
@pytest.mark.parametrize(
    "command",
    [
        "I=$(mktemp); GIT_INDEX_FILE=$I git -C {main} read-tree HEAD",
        "echo x > ~/work/a-try/.claude/settings.json",
    ],
)
def test_ordinary_work_goes_through(world: World, command: str):
    assert _ask(world, command) == ""
