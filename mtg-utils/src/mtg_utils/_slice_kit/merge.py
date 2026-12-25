"""``slice-kit merge``: a reviewed, gated slice onto main, through GitHub's own checks.

``merge <gated-head> <outputs-dir> <branch> --review <verdict.json> [--review ...]
[--remove <old baseline> ...] [--main <checkout>]``. Everything below is asked in this order,
and each thing that is not so is REFUSED: exit 2, one line, main as it was.

1. The merge gate passed: ``<outputs-dir>/gate-<gated-head>.json`` exists, names the same
   commit in its own ``head`` and says so (``ok`` true, ``exit`` 0, no ``failed_step``).
   A slice that changes no program (``mtg-utils/src``, every ``pyproject.toml`` and
   ``uv.lock`` as on main and on origin's main) and has no such file needs none: its dump
   would be main's own. One line says so, and ``proof-kit land`` is left out too.
2. Main's checkout is on ``main`` and clean, and holds no commit that origin's main lacks
   (but the tip itself, after a merge cut short): one made there by hand would ride in under
   this slice's review, so the STRANGER is named. ``<branch>`` (read to one sha, once: the
   TIP) contains the gated head and differs from it ONLY in ``AGENTS.md``, ``CLAUDE.md`` and
   ``*.md`` files under ``docs/`` (the merge text; a rename counts as a delete and an add); main and
   origin's main fast-forward to it. The kit that merges is main's own, never the slice's.
3. The guards refuse what they should (``dev-guards selftest``) and are on in main's
   checkout (``_guards.install.hooks_on``).
4. Every ``--review`` is a verdict file (``_guards/verdicts.py``) that says MERGE, that the
   guards' state saw a ``slice-reviewer`` hand back, on the gated head or on a commit before
   the tip that differs from it only in text (``docs/**/*.md``, ``AGENTS.md``,
   ``CLAUDE.md``) and the card snapshot. At least one is needed; and no other reviewer's LAST
   word on any commit from the gated head, or from a reviewed one before it, to the tip, in
   the state or in ``<outputs-dir>``, is anything but MERGE or STANDS. A SEND BACK or MEND
   FIRST ends where one of the ``--review`` files says MERGE on a LATER commit that holds it
   and changed something since, handed back after it.
5. Main's own file checks find nothing in the tip; its list of files that need no method note
   did not grow; what the tip changes of the guards, the agents and GitHub's jobs is printed;
   each method note that is new in it was ruled ``allowed`` by a method checker, as the state
   kept it (or is ``measured``). The new notes are printed, a line each.
6. GitHub is green on that very commit: every ``candidate/*`` a killed run left is taken off
   origin, the tip is pushed to ``candidate/<the outputs folder's name>`` and its check
   runs are asked for every 30 seconds, 45 minutes at most (``candidate.py``). Red, or out
   of time: the job and its address are named.

Then main moves: fast-forward to the tip, push ``origin main``, delete the candidate branch,
``sync``, ``proof-kit land`` with the ``--remove`` list, then each command of ``after_merge``
in the guards' ``config.json`` (what clears finished work away), ten minutes at most each;
each step's last line is printed. A step that fails AFTER the merge began raises
``StepFailed``: exit 1, naming the step and the state main is left in. Nothing is ever forced, no branch but a candidate is deleted, and this
one's is deleted however the command ends (one left by a killed run goes at the next).
Exit 0: done; 1: failed after main changed; 2: refused. It takes as long as GitHub does: run
it in the background.
"""

from __future__ import annotations

import contextlib
import fcntl
import importlib
import io
import json
import os
import shlex
import signal
import sqlite3
import subprocess
import tarfile
import tempfile
from collections.abc import Callable, Generator, Sequence
from pathlib import Path

from mtg_utils._guards import config, files, methods, verdicts
from mtg_utils._guards.state import Handed, State, folder
from mtg_utils._slice_kit import candidate, gitutil
from mtg_utils._slice_kit.roots import KitError, StepFailed

LAND = ("uv", "run", "proof-kit", "land")
SYNC = ("uv", "sync", "-q")
GUARDS = "mtg-utils/src/mtg_utils/_guards"
FROZEN = f"{GUARDS}/{files.FROZEN.name}"
REVIEWER = "slice-reviewer"
#: What may change after a review without another, beside the merge text: the snapshot the
#: merge remakes. (A program under ``docs/`` is none: the gate runs some.)
_AFTER_A_REVIEW = ("tests/fixtures/card_snapshot.json",)
#: A review's word that holds no merge up.
_FINE = (verdicts.MERGE, "STANDS")
#: The words that send a commit back: a later MERGE on a commit that holds it ends them.
_SENT_BACK = ("MEND FIRST", "SEND BACK")
#: A verdict file is a page; an outputs folder holds dumps too.
_VERDICT_IS_SMALL = 64_000
#: What the merge gate dumps from. A slice that changes none of it dumps main's own.
_PROGRAMS = ("mtg-utils/src", ":(glob)**/pyproject.toml", ":(glob)**/uv.lock")
#: How long one command of ``after_merge`` may take.
AFTER_SECONDS = 600.0
#: What a tip changes here changes what holds everybody: a reviewer's eye belongs on it.
_LOOK_AT = (f"{GUARDS}/", ".claude/agents/", ".claude/skills/", ".github/", "prek.toml")


def merge_text_only(path: str) -> bool:
    """Whether a path is merge text: ``AGENTS.md``, ``CLAUDE.md``, markdown under ``docs/``.

    Nothing else: the gate's scoring step RUNS ``docs/plans/precon-audit/*.py``.
    """
    return path in ("AGENTS.md", "CLAUDE.md") or (
        path.startswith("docs/") and path.endswith(".md")
    )


def main_checkout(start: Path) -> Path:
    """The primary checkout of the repository ``start`` is in (never a linked worktree)."""
    return _git_folder(start).parent


def _git_folder(start: Path) -> Path:
    return Path(
        gitutil.out(
            start, "rev-parse", "--path-format=absolute", "--git-common-dir"
        ).strip()
    )


def _refuse(why: str) -> KitError:
    return KitError(f"REFUSED: {why}")


def _sha(main: Path, rev: str) -> str | None:
    """The full sha of ``rev`` as a commit in main's checkout, or ``None``."""
    r = gitutil.run(main, "rev-parse", "--verify", "-q", f"{rev}^{{commit}}")
    return r.stdout.strip() if r.returncode == 0 else None


def _before(main: Path, old: str, new: str) -> bool:
    """Whether ``old`` is ``new`` or a commit before it."""
    return gitutil.run(main, "merge-base", "--is-ancestor", old, new).returncode == 0


def _changed(main: Path, old: str, new: str, *paths: str) -> list[str]:
    told = gitutil.out(
        main, "diff", "--name-only", "--no-renames", "-z", old, new, "--", *paths
    )
    return [path for path in told.split("\0") if path]


def _passed(path: Path, head: str, main: Path) -> None:
    if not path.is_file():
        raise _refuse(f"no {path}")
    try:
        g = json.loads(path.read_text())
    except ValueError:
        raise _refuse(f"{path} is not JSON") from None
    if not (
        isinstance(g, dict)
        and g.get("ok") is True
        and g.get("exit") == 0
        and not g.get("failed_step")
    ):
        raise _refuse(f"the merge gate did not pass for {head}")
    # the file's own head, not only its name: another commit's JSON under this name
    full = _sha(main, head)
    said = g.get("head")
    if full is None or not isinstance(said, str) or _sha(main, said) != full:
        raise _refuse(f"{path} is for {said!r}, not for {head}")


def _origins(main: Path) -> str:
    """Where origin's main stands now; "" where origin has none."""
    theirs = gitutil.run(main, "ls-remote", "origin", "refs/heads/main")
    if theirs.returncode:
        raise _refuse(f"origin does not answer: {_last_line(theirs.stderr)}")
    return theirs.stdout.partition("\t")[0].strip()


def _needs_a_gate(main: Path, gate: Path, tip: str) -> bool:
    """Whether the merge gate is asked: a program changed, or a gate ran all the same. Main
    is asked where it stands here AND on origin: one merged here by a run cut short, or by
    hand, is not yet main. What origin holds and nobody fetched counts as changed."""
    if gate.exists():
        return True
    for held in {"HEAD", _origins(main) or "HEAD"}:
        if _sha(main, held) is None or _changed(main, held, tip, *_PROGRAMS):
            return True
    return False


def _main_can_move(main: Path, branch: str, tip: str) -> None:
    """Asked twice: before anything is pushed, and once GitHub has answered."""
    cur = gitutil.run(main, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if cur != "main":
        raise _refuse(f"main's checkout is on {cur or 'no branch'}, not main")
    if gitutil.out(main, "status", "--short").strip():
        raise _refuse("main's checkout is not clean")
    if not _before(main, "HEAD", tip):
        raise _refuse(f"{branch} is not a fast-forward of main")
    sha = _origins(main)
    if sha and not _before(main, sha, tip):
        raise _refuse(
            f"origin's main ({sha[:9]}) has commits {branch} lacks: fetch them"
        )
    here = gitutil.out(main, "rev-parse", "HEAD").strip()
    if sha and here != tip:
        only = gitutil.out(main, "log", "--format=%h %s", f"{sha}..HEAD").splitlines()
        if only:
            more = f" (and {len(only) - 1} more)" * (len(only) > 1)
            raise _refuse(
                f"main's checkout holds a commit made by hand that origin's main lacks: "
                f"{only[-1][:90]}{more}. Bring it by a branch of its own, reviewed; the "
                f"owner takes it off main (git -C {main} reset --keep {sha[:9]})"
            )


def _only_merge_text_since_the_gate(
    main: Path, branch: str, head: str, tip: str
) -> None:
    if not _before(main, head, tip):
        raise _refuse(f"{branch} does not contain the gated head {head}")
    other = [p for p in _changed(main, head, tip) if not merge_text_only(p)]
    if other:
        first = ", ".join(other[:5])
        raise _refuse(
            f"{branch} differs from the gated head outside docs, AGENTS.md and CLAUDE.md: "
            f"{first}"
        )


def _guards_are_on(main: Path) -> None:
    """The guards' own examples, then main's hooks. Loaded here: the hooks' half of the
    package is not needed to read this module."""
    told = io.StringIO()
    try:
        selftest = importlib.import_module("mtg_utils._guards.selftest")
        install = importlib.import_module("mtg_utils._guards.install")
        with contextlib.redirect_stdout(told), contextlib.redirect_stderr(told):
            code = selftest.main(["selftest"])
        missing = install.hooks_on(main)
    except Exception as e:  # noqa: BLE001  # one that cannot be asked is off
        raise _refuse(f"the guards cannot be asked: {type(e).__name__}: {e}") from None
    if code:
        raise _refuse(f"the guards fail their self-test: {_last_line(told.getvalue())}")
    if missing:
        raise _refuse(f"the guards are not on: {missing}")


def _finished(state: State, *heads: str) -> None:
    """Refuse a commit an agent last handed back as ``NOT DONE:`` (the hook wrote it
    down with exit 1)."""
    for head in heads:
        handed = state.checks("hand-back", head)
        if handed and handed[0].code:
            raise _refuse(f"{head[:9]} was handed back as NOT DONE")


def _reviewed(
    main: Path,
    reviews: Sequence[str | Path],
    head: str,
    tip: str,
    state: State,
    outputs: Path,
) -> None:
    if not reviews:
        raise _refuse("no --review <verdict.json>: an independent review of this head")
    heads = {_sha(main, head) or head, tip}
    _finished(state, *heads)
    passed: list[tuple[str, float]] = []  # each given MERGE: its commit, when
    for given in reviews:
        try:
            said = verdicts.read(Path(given))
        except ValueError as fault:
            raise _refuse(str(fault)) from None
        if said.verdict != verdicts.MERGE:
            raise _refuse(f"{given} says {said.verdict}, not {verdicts.MERGE}")
        seen = [
            h for h in state.verdicts(said.head) if Path(h.path).resolve() == said.path
        ]
        if not seen or (seen[0].kind, seen[0].verdict) != (REVIEWER, verdicts.MERGE):
            how = f"{seen[0].verdict} by a {seen[0].kind or '?'}" if seen else "nothing"
            raise _refuse(
                f"no {REVIEWER} handed back {given} as {verdicts.MERGE} on "
                f"{said.head[:9]}: the guards saw {how}"
            )
        _finished(state, said.head)
        heads.add(said.head)
        passed.append((said.head, seen[0].at))
        if said.head == _sha(main, head):
            continue
        if _sha(main, said.head) is None or not _before(main, said.head, tip):
            raise _refuse(
                f"{given} is on {said.head[:9]}, which the tip does not contain"
            )
        other = [
            path
            for path in _changed(main, said.head, tip)
            if not merge_text_only(path) and path not in _AFTER_A_REVIEW
        ]
        if other:
            raise _refuse(
                f"{given} is on {said.head[:9]}, and since then more than text changed: "
                f"{', '.join(other[:5])}"
            )
    # a reviewer's word on any commit from the gated head, or from a reviewed one before
    # it, to the tip counts
    for first in {head, *(commit for commit, _ in passed)}:
        heads |= set(gitutil.run(main, "rev-list", f"{first}..{tip}").stdout.split())

    def answered(commit: str, word: str, at: float) -> bool:
        return word in _SENT_BACK and any(
            when > at
            and later != commit
            and _before(main, commit, later)
            and _changed(main, commit, later)
            for later, when in passed
        )

    _nobody_objects(state, outputs, heads, answered)


def _nobody_objects(
    state: State,
    outputs: Path,
    heads: set[str],
    answered: Callable[[str, str, float], bool],
) -> None:
    """Refuse where another reviewer's last word on one of these commits is not fine: as
    the state kept it, or in a verdict file of the outputs folder no hook ever saw."""
    known: set[Path] = set()
    for head in sorted(heads):
        last: dict[str, Handed] = {}
        for handed in state.verdicts(head):
            known.add(Path(handed.path).resolve())
            if handed.kind == REVIEWER:
                last.setdefault(handed.agent, handed)
        for agent, handed in last.items():
            word = handed.verdict
            if word not in _FINE and not answered(head, word, handed.at):
                name = state.agent(agent).name or agent
                raise _refuse(
                    f"{name} said {handed.verdict} on {head[:9]} ({handed.path}): mend it, "
                    "or have that reviewer hand back a new verdict"
                )
    for path in sorted([*outputs.glob("*.json"), *outputs.glob("*/*.json")]):
        if path.resolve() in known or path.stat().st_size > _VERDICT_IS_SMALL:
            continue
        try:
            held = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(held, dict) or held.get("head") not in heads:
            continue
        word = held.get("verdict")
        if word not in verdicts.WORDS or word in _FINE:
            continue
        if not answered(str(held["head"]), word, path.stat().st_mtime):
            raise _refuse(f"{path} says {word} on {str(held['head'])[:9]}: mend it")


@contextlib.contextmanager
def _exported(main: Path, tip: str) -> Generator[Path]:
    """The folders the file checks read, as they stand in ``tip``."""
    wanted = [files.PARSER, files.TABLES, methods.FOLDER]
    held = gitutil.out(
        main, "ls-tree", "--name-only", "-z", tip, *(w[:-1] for w in wanted)
    )
    with tempfile.TemporaryDirectory() as folder:
        if held:
            packed = subprocess.run(
                [
                    "git",
                    "-C",
                    str(main),
                    "archive",
                    tip,
                    *held.rstrip("\0").split("\0"),
                ],
                capture_output=True,
                check=True,
            )
            with tarfile.open(fileobj=io.BytesIO(packed.stdout)) as tar:
                tar.extractall(folder, filter="data")
        yield Path(folder)


def _after_merge() -> list[list[str]]:
    """The commands ``config.json`` lists for once main has moved. Read before anything
    begins: a list nobody can run is no reason to stop half way."""
    held = folder()
    try:
        told = config.load(held)["after_merge"]
    except (OSError, ValueError) as e:
        raise _refuse(str(e)) from None
    if not isinstance(told, list) or not all(
        isinstance(one, list) and one and all(isinstance(w, str) for w in one)
        for one in told
    ):
        raise _refuse(
            f"{held / config.FILE}: `after_merge` is a list of commands, each a list of words"
        )
    return told


def _files_may_stand(
    main: Path, tip: str, state: State, say: Callable[[str], None]
) -> None:
    """The tip by the checks of the kit that merges, and each note new in it by the ruling
    the state kept: a ``verdict:`` anyone typed is no ruling."""
    ours, theirs = (gitutil.show(main, rev, FROZEN) for rev in ("HEAD", tip))
    if ours is not None:
        grown = set((theirs or b"").splitlines()) - set(ours.splitlines())
        if grown:
            first = min(grown).decode(errors="replace")
            raise _refuse(f"{FROZEN} may only shrink; the tip adds {first}")
    for path in _changed(main, "HEAD", tip):
        if path.startswith(_LOOK_AT):
            say(f"LOOK, it holds everybody: {path}")
    new = [p for p in _changed(main, "HEAD", tip, methods.FOLDER) if methods.is_note(p)]
    with _exported(main, tip) as tree:
        found = files.check_tree(tree)
        if found:
            more = f" (and {len(found) - 1} more: dev-guards check)" * (len(found) > 1)
            raise _refuse(f"the file checks: {found[0]}{more}")
        for path in new:
            if not (tree / path).is_file():
                continue  # the note went, and what it named with it: the checks passed
            try:
                note = methods.read(tree / path)
            except ValueError as fault:
                raise _refuse(f"{path}: {fault}") from None
            held = ", ".join(Path(file).name for file in note.files)
            if note.kind == "measured":
                say(f"note: {path}: measured by {note.script}: {held}")
                continue
            if note.verdict != "allowed":
                raise _refuse(f'{path} says "{note.verdict}", not "allowed"')
            ruled = state.verdicts(note.digest)
            if not ruled or (ruled[0].kind, ruled[0].verdict) != (
                methods.CHECKER,
                "allowed",
            ):
                raise _refuse(
                    f"{path} says allowed, and no {methods.CHECKER} ruled so on its text "
                    "as it stands: one rules by `dev-guards verdict`"
                )
            say(f"note: {path}: allowed: {held}: {note.why}")


@contextlib.contextmanager
def _alone(main: Path) -> Generator[None]:
    """One merge at a time: it may wait 45 minutes for GitHub."""
    with (_git_folder(main) / "slice-kit-merge.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise _refuse("another `slice-kit merge` is running") from None
        yield


def _say(line: str) -> None:
    """At once: whoever waits for a run in the background reads its file."""
    print(line, flush=True)


def _last_line(text: str) -> str:
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    return lines[-1][:160] if lines else ""


def merge(
    head: str,
    outputs: Path,
    branch: str,
    remove: Sequence[str] = (),
    *,
    main: Path,
    reviews: Sequence[str | Path] = (),
    land_cmd: Sequence[str] = LAND,
    sync_cmd: Sequence[str] = SYNC,
    every: float = candidate.EVERY,
    limit: float = candidate.LIMIT,
    say: Callable[[str], None] = _say,
) -> int:
    """Ask everything the module's docstring lists, then move main. ``every`` and
    ``limit``: how often GitHub is asked and for how long, in seconds."""
    # the branch is read ONCE: every check below and the merge use this sha, so a commit
    # made while the command runs cannot ride in
    tip = _sha(main, branch)
    if tip is None:
        raise _refuse(f"{branch} is not a branch or commit")
    kit = gitutil.checkout()
    if (main / GUARDS).is_dir() and kit != main.resolve():
        raise _refuse(
            f"this kit is {kit}'s: run the one of {main}, whose checks are main's"
        )
    clears = _after_merge()
    gate = outputs / f"gate-{head}.json"
    gated = _needs_a_gate(main, gate, tip)
    if gated:
        _passed(gate, head, main)
    else:
        say(
            "no program changed (mtg-utils/src, every pyproject.toml and uv.lock are "
            "main's): no merge gate is asked, and `proof-kit land` is left out"
        )
    with _alone(main):
        _main_can_move(main, branch, tip)
        _only_merge_text_since_the_gate(main, branch, head, tip)
        _guards_are_on(main)
        try:
            with State() as state:
                _reviewed(main, reviews, head, tip, state, outputs)
                _files_may_stand(main, tip, state, say)
        except (OSError, sqlite3.Error) as e:
            raise _refuse(f"the guards' state cannot be read: {e}") from None
        name = candidate.branch_of(outputs)
        with _candidate(main, name, tip, say) as before:
            why = candidate.wait(main, tip, before, every=every, limit=limit, say=say)
            if why:
                raise _refuse(f"{why}; main is unmoved")
            _main_can_move(main, branch, tip)
            say(f"GitHub is green on {tip[:9]}: {', '.join(candidate.REQUIRED)}")
            _move_main(main, tip, say)
        land = [*land_cmd, head, str(outputs)] if gated else []
        _settle(main, land, remove, sync_cmd, say)
        _clear(main, clears, say)
    return 0


@contextlib.contextmanager
def _candidate(
    main: Path, name: str, tip: str, say: Callable[[str], None]
) -> Generator[frozenset[int]]:
    """``tip`` on origin as ``name`` for as long as the block runs; gives the check runs the
    commit had before."""
    try:
        before = frozenset(run.id for run in candidate.runs(main, tip))
    except KitError as e:
        raise _refuse(str(e)) from None
    for left in candidate.standing(main):  # a killed run's: this one holds the lock
        candidate.delete(main, left)
    try:
        pushed = gitutil.run(main, "push", "-q", "origin", f"{tip}:refs/heads/{name}")
        if pushed.returncode:
            raise _refuse(f"{name} cannot be pushed: {_last_line(pushed.stderr)}")
        say(f"pushed {tip[:9]} to {name}")
        yield before
    finally:
        left = candidate.delete(main, name)
        if left:
            say(f"{name} is still on origin ({left}): the next merge takes it off")


def _step(
    name: str, argv: Sequence[str], cwd: Path, state: str, say: Callable[[str], None]
) -> None:
    r = subprocess.run(list(argv), cwd=cwd, capture_output=True, text=True, check=False)
    say(f"{name}: {_last_line(r.stdout + chr(10) + r.stderr)}")
    if r.returncode:
        raise StepFailed(f"FAILED at {name} (exit {r.returncode}): {state}")


def _move_main(main: Path, tip: str, say: Callable[[str], None]) -> None:
    _step("merge", ["git", "merge", "--ff-only", tip], main, "main is unchanged", say)
    say(gitutil.out(main, "log", "--oneline", "-1").strip()[:90])
    _step(
        "push",
        ["git", "push", "origin", "main"],
        main,
        "main IS merged locally but NOT pushed; mend the cause and run this same command "
        "again",
        say,
    )


def _settle(
    main: Path,
    land: Sequence[str],
    remove: Sequence[str],
    sync_cmd: Sequence[str],
    say: Callable[[str], None],
) -> None:
    if sync_cmd:
        _step(
            "sync",
            sync_cmd,
            main / "mtg-utils",
            "main is merged and pushed; sync failed, so `proof-kit land` did not run",
            say,
        )
    if land:
        _step(
            "land",
            [*land, *(a for r in remove for a in ("--remove", r))],
            main / "mtg-utils",
            "main is merged and pushed; `proof-kit land` did not finish, run it by hand",
            say,
        )


def _clear(
    main: Path, commands: Sequence[Sequence[str]], say: Callable[[str], None]
) -> None:
    """Run each of them, whatever the one before it did; then name those that failed."""
    failed = []
    for words in commands:
        wrong, last = _timed(words, main)
        say(f"after the merge: {shlex.join(words)}: {last}")
        if wrong:
            failed.append(f"{shlex.join(words)} ({wrong})")
    if failed:
        raise StepFailed(
            "FAILED at after_merge: main is merged, pushed and landed; run by hand: "
            + "; ".join(failed)
        )


def _timed(words: Sequence[str], cwd: Path) -> tuple[str, str]:
    """What went wrong with a command ("" where nothing did), and its last line. Its output
    goes to a file: a program it left running holds nobody up."""
    with tempfile.TemporaryFile("w+", errors="replace") as told:
        try:
            ran = subprocess.Popen(
                list(words),
                cwd=cwd,
                stdin=subprocess.DEVNULL,
                stdout=told,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        except OSError as e:
            return str(e), str(e)
        try:
            code = ran.wait(timeout=AFTER_SECONDS)
            wrong = f"exit {code}" if code else ""
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(ran.pid, signal.SIGKILL)
            ran.wait()
            wrong = f"not done after {AFTER_SECONDS:.0f} seconds"
        told.seek(0)
        return wrong, _last_line(told.read()) or wrong
