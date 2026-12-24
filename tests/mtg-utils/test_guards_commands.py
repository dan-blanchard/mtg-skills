"""Guard 6: what nobody types here, whoever told him to. The command words alone."""

from __future__ import annotations

import os
import subprocess
import time
from types import SimpleNamespace

import pytest

from mtg_utils._guards import commands, config, pycode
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
    # programs a command runs by another way than `python x.py` and `sh x.sh`
    gone = f"import shutil\nshutil.rmtree('{made.temp}/old')\n"
    (made.temp / "wipe.py").write_text(gone)
    (made.temp / "clean").write_text("#!/usr/bin/env python3\n" + gone)
    (made.temp / "sweep").write_text(f"#!/bin/sh\nrm -rf {made.temp}/old\n")
    (made.temp / "box").mkdir()
    made.set(box=str(made.temp / "box"))
    (made.temp / "box" / "sweep.py").write_text(gone)
    (made.temp / "box" / "sweep.sh").write_text(f"rm -rf {made.temp}/old\n")
    # what an agent copies keeps its dates; what it clones is a checkout of its own
    subprocess.run(["cp", "-Rp", made.temp / "old", made.temp / "copied"], check=True)
    made.git(made.temp, "clone", "-q", str(made.main), "cloned")
    made.git(made.main, "branch", "side")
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
        (
            "find {temp} -maxdepth 1 -name 'ol*' -exec rm -rf {} +",
            "there before you began",
        ),
        (
            "find {temp} -maxdepth 1 -name 'ol*' | xargs rm -rf",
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
        ("echo x > {main}/.claude/settings.local.json", "ASK: this writes Claude"),
        ("cp /x ~/.claude/settings.json", "ASK: this writes Claude"),
        ("rm {temp}/guards/config.json", "ASK: this writes the guards' memory"),
        (
            "sed -i '' s/a/b/ {main}/mtg-utils/src/mtg_utils/_guards/hook.py",
            "ASK: this writes the guards' own code",
        ),
        (
            "python3 -c \"open('{main}/.claude/settings.json', 'w')\"",
            "ASK: this writes Claude",
        ),
        # what runs the guards' own files is theirs, whatever way it is spelled
        ("python3 -m mtg_utils._guards.passes pass 3 x", "method checker's word"),
        (
            "cd x && uv run python -m mtg_utils._guards.cli verdict x",
            "method checker's",
        ),
        ("python3 {tree}/mtg-utils/src/mtg_utils/_guards/methods.py x", "method check"),
        (
            (
                "python3 -c 'from mtg_utils._guards.state import State;"
                ' State().record_verdict("a", "allowed", p, "a", "method-checker")\''
            ),
            "written by the guards alone",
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
        # reading, checking, adding and committing the guards' files runs none of them
        "cat mtg-utils/src/mtg_utils/_guards/methods.py",
        "sed -n 1,9p mtg-utils/src/mtg_utils/_guards/passes.py | head",
        "grep -n x mtg-utils/src/mtg_utils/_guards/install.py",
        "uv run ruff check src/mtg_utils/_guards/methods.py",
        "uv run python -m pytest ../tests/mtg-utils/test_guards_methods.py -k passes",
        "python3 -m py_compile mtg-utils/src/mtg_utils/_guards/install.py",
        "git diff mtg-utils/src/mtg_utils/_guards/passes.py",
        "git add mtg-utils/src/mtg_utils/_guards/methods.py && git commit -qm x",
        # a text about them is no use of them
        (
            "python3 - <<'E'\np = 'own/test_x.py'\nopen(p, 'w').write('''\n"
            "from mtg_utils._guards.state import State\nstate.record_pass(1)\n"
            "world.main / '.claude/settings.local.json'\n''')\nE"
        ),
        (
            "MTG_SKILLS_GUARDS_DIR={temp}/own python3 -c 'from mtg_utils._guards.state"
            ' import State; State().record_verdict("a", "allowed", p, "a", "b")\''
        ),
        "python3 -c 'from mtg_utils._guards import state; state.State(d).record_pass(1)'",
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
    assert born == getattr(old.stat(), "st_birthtime", 0.0)


# invariant: with a time of birth the base refuses too; without one it did not
@pytest.mark.parametrize("keeps_birth", [True, False])
def test_an_old_folder_written_into_is_still_old(world, monkeypatch, keeps_birth):
    old = str(world.temp / "old")
    (world.temp / "old" / "written-now").write_text("x\n")
    real = os.lstat

    def lstat(path, *args, **kwargs):
        st = real(path, *args, **kwargs)
        if str(path) != old:
            return st
        held = {
            k: getattr(st, k) for k in ("st_mode", "st_mtime", "st_ctime", "st_size")
        }
        # this Mac's clock calls move the birth too: it is the stat that is patched
        return SimpleNamespace(**held, **({"st_birthtime": 1.0} if keeps_birth else {}))

    monkeypatch.setattr(os, "lstat", lstat)
    try:
        assert "there before you began" in _ask(world, "rm -rf {temp}/old")
        if not keeps_birth:  # everything in it is new, birth or no birth: it goes
            assert _ask(world, "rm -rf {temp}/own") == ""
    finally:
        monkeypatch.undo()
        (world.temp / "old" / "written-now").unlink()


# invariant: what an agent made itself goes, before and after
@pytest.mark.parametrize("how", ["-exec rm -rf {} +", "| xargs rm -rf"])
def test_an_agents_own_folder_found_by_name_goes(world: World, how: str):
    assert _ask(world, "find {temp} -maxdepth 1 -name 'ow*' " + how) == ""


MERGE = "by the merge alone"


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
        (
            (
                "python3 - <<'E'\nfrom pathlib import Path\n"
                "p = Path('{main}') / 'mtg-utils' / 'a.py'\np.write_text('x')\nE"
            ),
            "mtg-utils/a.py in",
        ),
    ],
)
def test_main_and_its_checkout_are_changed_by_the_merge_alone(world, command, why):
    said = _ask(world, command)
    assert why in said
    assert "worktree add" in said  # what to do instead
    assert "slice-kit merge" in said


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


@pytest.mark.parametrize("tool", ["Write", "Edit", "NotebookEdit"])
def test_a_tracked_file_of_main_is_not_edited(world: World, tool: str):
    key = "notebook_path" if tool == "NotebookEdit" else "file_path"
    got, said = world.say(tool, {key: f"{world.main}/mtg-utils/a.py"})
    assert got == "refuse"
    assert "mtg-utils/a.py in" in said
    assert world.say(tool, {key: f"{world.main}/scratch.py"})[0] == "pass"
    assert world.say(tool, {key: f"{world.tree}/mtg-utils/a.py"})[0] == "pass"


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
        "python3 -c \"subprocess.run(['gh', 'pr', 'merge', '3'])\"",
    ],
)
def test_github_is_not_written_by_hand(world: World, command: str):
    said = _ask(world, command)
    assert "by hand" in said
    assert "slice-kit merge" in said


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


@pytest.mark.parametrize(
    ("command", "why"),
    [
        ("uv run {temp}/wipe.py", "there before you began"),
        ("uv run --with x python {temp}/wipe.py", "there before you began"),
        ("cd {temp} && ./clean", "there before you began"),
        ("{temp}/sweep --all", "there before you began"),
        ("python3 -c \"os.system('rm -rf {temp}/old')\"", "there before you began"),
        (
            "python3 -c \"subprocess.run('rm -rf {temp}/old', shell=True)\"",
            "there before you began",
        ),
        ("python3 -c \"run('git push origin x'.split())\"", "pushed by hand"),
        ("python3 -c \"run(['bash', '-c', 'git stash'])\"", "shared by every worktree"),
        (
            (
                "python3 - <<'E'\nR = Path('{temp}')\nfor name in ['old', 'logs']:\n"
                "    shutil.rmtree(R / name)\nE"
            ),
            "there before you began",
        ),
        (
            (
                "python3 - <<'E'\nfor p in Path('{temp}').glob('ol*'):\n"
                "    shutil.rmtree(p, ignore_errors=True)\nE"
            ),
            "there before you began",
        ),
        (
            (
                "python3 - <<'E'\ndef gone(d):\n    shutil.rmtree(d)\n"
                "gone('{temp}/old')\nE"
            ),
            "there before you began",
        ),
        ("python3 -c 'shutil.rmtree(json.load(open(x))[0])'", "does not settle"),
        ("pgrep -f x | while read p; do kill $p; done", "not stopped by its name"),
        ("rm -rf {temp}/copied/../old", "there before you began"),
        ("ls -d {temp}/old | while read x; do rm -rf $x; done", "there before you"),
        ("ls {temp} | while read x; do rm -r {temp}/$x; done", "there before you"),
        (
            "find {temp}/ol* -maxdepth 0 | while read x; do find $x -delete; done",
            "there before you began",
        ),
    ],
)
def test_a_delete_is_found_whatever_program_it_stands_in(world, command, why):
    assert why in _ask(world, command)


@pytest.mark.parametrize(
    "command",
    [
        "rm -rf {temp}/copied",  # its dates are the old ones', it is not
        "rm -rf {temp}/cloned",
        "python3 -c \"shutil.rmtree('{temp}/own')\"",
        "python3 - <<'E'\nT = tempfile.mkdtemp()\nshutil.rmtree(T)\nE",
        (
            "python3 - <<'E'\nwith tempfile.TemporaryDirectory() as t:\n"
            "    shutil.rmtree(Path(t) / 'x')\nE"
        ),
        "python3 -c \"print('shutil.rmtree(x)')\"",
        "python3 -c \"run('git log -1'.split())\"",
        "ls | while read p; do echo $p; done",
        "find {temp}/own -maxdepth 0 | while read x; do rm -rf $x; done",
        # the children of one program, by its number: no name in it
        "kill 95 $(pgrep -P 95) $(pgrep -P 96 2>/dev/null)",
        "K=($(pgrep -P 95)); for k in $K; do kill $k; done",
        "pgrep -P 95 | xargs kill",
        "pgrep -P 95 | while read p; do kill $p; done",
        "mkdir /tmp/x.$$; rm -rf /tmp/x.$$",
        "I=$(mktemp); GIT_INDEX_FILE=$I git -C {main} read-tree HEAD",
        "cat > again.sh <<'E'\ngit -C $1 reset --hard x\nE\nsh again.sh {tree}",
        "echo x > /private/tmp/a-try/.claude/settings.json",
        # a program of the toolbox is the way such a delete is made
        "python3 -I {temp}/box/sweep.py --delete",
        "sh {temp}/box/sweep.sh",
    ],
)
def test_ordinary_work_that_deletes_goes_through(world: World, command: str):
    assert _ask(world, command) == ""


def test_an_old_file_in_a_new_folder_makes_it_no_own_folder(world: World):
    """A folder with old dates is the agent's only where nothing in it was there before."""
    kept = world.temp / "old" / "deep"
    assert not commands._made_since(str(world.temp / "old"), time.time())
    assert "there before you began" in _ask(world, f"rm -rf {kept}")


def test_names_given_by_one_another_are_read_in_no_time():
    """One real step was read for three minutes: a hook that runs out of time refuses."""
    ring = "\n".join(
        f"{a} = [{b} + c, {b} + d, f({b})]"
        for a, b in zip("abcdefgh", "bcdefgha", strict=True)
    )
    code = "def f(x):\n    return g(x)\nfor _ in y:\n" + "\n".join(
        f"    {line}" for line in ring.splitlines()
    )
    code += "\nfor p in a + b + h:\n    shutil.rmtree(f(p) / a / h)\n"
    began = time.perf_counter()
    got = pycode.read(code, "/w", [])
    assert time.perf_counter() - began < 0.5
    assert got.deletes[0][0].startswith("$")
