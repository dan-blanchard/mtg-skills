"""``proof-kit gate`` and ``proof-kit land``: the coordinator's merge gate and the step
after a merge, ported from ``tools/box/gate.sh`` and ``tools/box/adopt.sh`` (ADR-0072's
amendment "the merge gate and land are kit commands"). The same order, the same
refusals, the lock retry and each step's output saved under the outputs folder as the
scripts did, plus a machine-readable ``gate-<head>.json``.

THE GATE (``gate <head> <outputs> <baseline> [--score RUN BASE] [--review-copy DIR]``):

1. FREEZE the review copy at ``<head>`` (``git checkout --detach``); a copy that cannot
   be frozen REFUSES the gate (2). A baseline that is no folder refuses it too.
2. DUMP ``<head>`` into ``<outputs>/gate-dump-<head>`` under the kit's lock, retried (40
   tries, 90 s apart) while another run holds the lock; a dump that failed after it
   stamped its folder is not retried.
3. VERDICT of the baseline against that dump (``verdict-<head>.txt``).
4. The SOURCE STAMP: the dump's ``SRCHASH`` against the frozen copy's tree hash; a dump
   of another tree stops the gate.
5. COVERAGE ROWS with the slice's own kit (its worktree's ``proof-kit``) and COVERAGE
   against the baseline (``coverage-<head>.txt``).
6. CI on the frozen copy (``score.ci_checks``: ruff, ty and every suite under an empty
   HOME and cache). It STARTS WITH THE DUMP, once the copy is made ready
   (``score.ready``), and is waited for here; ``--ci-after`` runs it here instead.
   ``--suite-file`` takes the mtg-utils suite's result instead of running it.
7. Optionally a quick SCORING run (``precon-score quick``).

Every step's output lands in ``coordinator-gate-<head>.txt`` (ending ``## done``) and in
``gate-<head>.json`` (each step's name, return code, seconds and the lines the text file
shows; the verdict's lines as fields; the coverage headline; CI's pass counts). A failed
step stops the gate and says which (exit 1); a verdict that reads PROOF NOT VALID ends
it with 3, after every step has run.

THE LAND (``land <gated-head> <outputs> [--remove <old baseline> ...]``), after the
merge and the push: REFUSES unless main's ``mtg-utils/src`` tree is the gated head's,
copies the gate's dump in as main's baseline (an APFS clone copy), registers it
(``baseline main``: COMMIT and the coverage rows), duck-builds it, keeps the coverage
file, and removes only the baselines it is told to through the kit's own cleanup.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Generator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TextIO

from mtg_utils._proof_kit import lock as kit_lock
from mtg_utils._proof_kit import score as kit_score
from mtg_utils._proof_kit.dump import empty_srchash, kithash, srchash, stamp
from mtg_utils._proof_kit.lock import LockTimeout
from mtg_utils._proof_kit.verdict import verdict as kit_verdict

HOME = Path.home()
DEFAULT_REVIEW_COPY = HOME / "repos" / "mtg-skills-review-b"
REVIEW_COPY_ENV = "GATE_REVIEW_COPY"  # gate.sh's variable, still read
DEFAULT_POOL = HOME / "mtg/tuner-work/cause-graph/coverage/out/pool.csv"
DEFAULT_COVERAGE_KEPT = HOME / "mtg/tuner-work/w-2026-11-27"
DATA_VOLUME = "/System/Volumes/Data"
TRIES, RETRY_SLEEP = 40, 90

# the verdict lines the text file shows (gate.sh's grep, with the family values added)
VERDICT_LINES = (
    "NUMBERS",
    "CARD BASICS",
    "LINK FACTS",
    "LINK VALUES",
    "FAMILY VALUES",
    "LANES",
    "NEED PAGES",
    "VERDICT",
)
OK, FAILED, REFUSED, NOT_VALID = 0, 1, 2, 3
# a CI log line that says a check did not pass ("failed" as a whole word: "66 xfailed"
# are tests that wait for a rule, no failure)
CI_BAD = re.compile(
    r"\bFAILED\b|\berror\b|Would reformat|would be reformatted"
    r"|Found \d+ (?:errors?|diagnostics?)|fixable with|^!!",
    re.IGNORECASE,
)
PASSED = re.compile(r"\b(\d+) passed\b")
FAILED_N = re.compile(r"\b(\d+) failed\b")


def free_space() -> str:
    """The free space of the data volume as ``df -h`` words it (``32Gi``)."""
    return f"{shutil.disk_usage(DATA_VOLUME).free / 2**30:.0f}Gi"


def git_out(repo: Path, *args: str) -> str:
    out = subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=False
    )
    return out.stdout.strip() if out.returncode == 0 else ""


def frozen_state(copy: Path) -> tuple[str, int, list[str]]:
    """``copy`'`s HEAD, its HEAD reflog's length and its changed tracked files."""
    return (
        git_out(copy, "rev-parse", "HEAD"),
        len(git_out(copy, "reflog", "show", "--format=%H", "HEAD").splitlines()),
        git_out(copy, "status", "--short", "--untracked-files=no").splitlines(),
    )


def run_logged(
    cmd: Sequence[str], cwd: Path, log: Path, env: dict[str, str] | None = None
) -> int:
    """``cmd`` in ``cwd``, its output to ``log``: the return code."""
    with log.open("w") as fh:
        return subprocess.run(
            list(cmd),
            cwd=cwd,
            env={**os.environ, **(env or {})},
            stdout=fh,
            stderr=subprocess.STDOUT,
            check=False,
        ).returncode


@dataclass
class Hooks:
    """What the gate does to the machine, each one replaceable (the tests' fakes)."""

    #: ``git -C <copy> checkout -q --detach <head>``: whether it froze
    freeze: Callable[[Path, str], bool] = lambda copy, head: (
        subprocess.run(
            ["git", "-C", str(copy), "checkout", "-q", "--detach", head],
            capture_output=True,
            check=False,
        ).returncode
        == 0
    )
    #: the dump of ``head`` into ``out`` (the kit's own, under its lock): the return
    #: code; a ``LockTimeout`` is another run holding the lock
    dump: Callable[[str, Path], int] = lambda _head, _out: FAILED
    #: ``cmd`` in ``cwd`` with its output to ``log`` (the slice's own kit's commands)
    run: Callable[..., int] = run_logged
    #: CI's checks on the frozen copy, the tails to the log (``suite_file=`` only
    #: where ``--suite-file`` was given)
    ci: Callable[..., None] = kit_score.ci_checks
    #: the frozen copy made ready before the dump and CI run side by side
    ready: Callable[[Path], object] = kit_score.ready
    sleep: Callable[[float], None] = time.sleep
    now: Callable[[], str] = lambda: time.strftime("%a %b %d %H:%M:%S %Y")
    free: Callable[[], str] = free_space
    #: the frozen copy's tree hash (what a dump of its source stamps)
    tree_hash: Callable[[Path], str] = srchash
    #: the frozen copy's HEAD, reflog length and changed tracked files
    frozen_state: Callable[[Path], tuple[str, int, list[str]]] = frozen_state
    main_short: Callable[[Path], str] = lambda repo: git_out(
        repo, "rev-parse", "--short", "main"
    )


@dataclass
class Plan:
    head: str
    outputs: Path
    baseline: Path
    repo: Path  # the kit's own checkout (where ``main`` is read)
    review_copy: Path = field(default_factory=lambda: DEFAULT_REVIEW_COPY)
    pool: Path = field(default_factory=lambda: DEFAULT_POOL)
    score: tuple[str, str] | None = None  # (run, base run)
    tries: int = TRIES
    retry_sleep: float = RETRY_SLEEP
    suite_file: Path | None = None  # the mtg-utils suite's result, already run
    ci_after: bool = False  # CI after the coverage, not beside the dump


class _CI:
    """CI's run: in a thread beside the dump, or in place when waited for."""

    def __init__(self, plan: Plan, hooks: Hooks) -> None:
        self.log = plan.outputs / f"ci-{plan.head}.log"
        more = {"suite_file": plan.suite_file} if plan.suite_file else {}
        self.run = lambda: hooks.ci(plan.review_copy, self.log, **more)
        self.thread: threading.Thread | None = None
        self.raised: BaseException | None = None

    def start(self) -> None:
        self.log.unlink(missing_ok=True)  # an earlier gate's log is not this one's
        fds = kit_lock.pass_fds()  # before the dump takes its lock

        def work() -> None:
            try:
                with kit_lock.passing(fds):
                    self.run()
            except BaseException as exc:  # noqa: BLE001 - raised again by ``wait``
                self.raised = exc

        self.thread = threading.Thread(target=work, name="gate-ci")
        self.thread.start()

    def join(self) -> None:
        if self.thread:
            self.thread.join()

    def wait(self) -> None:
        if not self.thread:
            self.run()
            return
        self.join()
        if self.raised:
            raise self.raised


class _Gate:
    def __init__(self, plan: Plan, hooks: Hooks, say: Callable[[str], object]) -> None:
        self.p, self.h, self.say = plan, hooks, say
        self.text: list[str] = []
        self.steps: list[dict] = []
        self.fields: dict = {}
        self.failed: str | None = None
        self.ci = _CI(plan, hooks)
        self.dump_dir = plan.outputs / f"gate-dump-{plan.head}"
        # read at once after the freeze: the gated head, and the reflog's length
        self.head, self.reflog, _ = hooks.frozen_state(plan.review_copy)

    def moved(self) -> str:
        """How the frozen copy differs from what was frozen (``""``: it does not)."""
        head, reflog, changed = self.h.frozen_state(self.p.review_copy)
        what = []
        if head != self.head:
            what.append(f"HEAD is {head[:9] or 'unreadable'}, not {self.head[:9]}")
        if reflog > self.reflog:
            what.append(f"its HEAD reflog grew by {reflog - self.reflog}")
        if changed:
            what.append(f"tracked files changed: {', '.join(changed[:5])}")
        return "; ".join(what)

    def line(self, s: str) -> None:
        self.text.append(s)

    def step(
        self, name: str, fn: Callable[[], tuple[int, list[str]]]
    ) -> tuple[int, list[str]]:
        """Run one step: its return code, seconds and the lines the text file shows."""
        t0 = time.monotonic()
        rc, lines = fn()
        what = self.moved()
        if what:
            said = f"the frozen copy moved during {name}: {what}"
            rc, lines = rc or FAILED, [*lines, said]
            self.fields["frozen_copy_moved"] = {"step": name, "what": what}
            self.say(said)
        self.steps.append(
            {
                "name": name,
                "rc": rc,
                "seconds": round(time.monotonic() - t0, 1),
                "lines": lines,
            }
        )
        for s in lines:
            self.line(s)
        if rc != 0 and self.failed is None:
            self.failed = name
        return rc, lines

    @property
    def stopped(self) -> bool:
        return self.failed is not None

    def write(self, exit_code: int) -> None:
        h = self.p.head
        self.ci.join()  # a stopped gate still waits for CI to end
        if self.failed:
            self.line(f"## FAILED at step {self.failed}: the gate stopped")
        self.line(f"free {self.h.free()}")
        self.line(f"## done {self.h.now()}")
        text = self.p.outputs / f"coordinator-gate-{h}.txt"
        text.write_text("\n".join(self.text) + "\n")
        doc = {
            "head": h,
            "ok": exit_code == OK,
            "exit": exit_code,
            "failed_step": self.failed,
            "baseline": str(self.p.baseline),
            "outputs": str(self.p.outputs),
            "review_copy": str(self.p.review_copy),
            "steps": self.steps,
            **self.fields,
        }
        (self.p.outputs / f"gate-{h}.json").write_text(
            json.dumps(doc, indent=1, sort_keys=False) + "\n"
        )


def verdict_fields(lines: list[str]) -> dict:
    """The verdict's lines as fields: one list per leading word, and the VERDICT."""
    out: dict = {}
    for ln in lines:
        for key in VERDICT_LINES:
            if ln.startswith((key + ":", key + " (")):
                out.setdefault(key.lower().replace(" ", "_"), []).append(ln)
    last = out.get("verdict", [""])[-1]
    return {
        **out,
        "verdict_line": last,
        "proof_valid": bool(last) and "PROOF NOT VALID" not in last,
        "tuner_read_moved": "TUNER-READ VALUES MOVED" in last,
        "nothing_the_tuner_reads_moved": last.startswith(
            "VERDICT: nothing the tuner reads moved"
        ),
    }


#: Limited's pool, the figure the 95% is held against (outside the repo).
LIMITED_POOL = (
    Path.home() / "mtg/tuner-work/cause-graph/impact/limited-build/limited-pool.jsonl"
)


def coverage_fields(lines: list[str]) -> dict:
    """The coverage summary's headline table as numbers, and its "Against" block."""
    table, header = {}, []
    for ln in lines[:14]:
        if not ln.startswith("|") or set(ln) <= set("|-"):
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if not header:
            header = cells[1:]
        else:
            table[cells[0]] = dict(zip(header, cells[1:], strict=False))
    against: list[str] = []
    for i, ln in enumerate(lines):
        if "Against the other dump" in ln:
            against = lines[i : i + 11]
            break
    meter = [ln for ln in lines if ln.startswith(("READ (", "PRICED (", "OWED ("))]
    return {"columns": header, "headline": table, "against": against, "meter": meter}


def ci_fields(lines: list[str]) -> dict:
    """CI's pass counts: each suite's ``N passed`` and any ``N failed``."""
    return {
        "passed": [int(m.group(1)) for ln in lines for m in PASSED.finditer(ln)],
        # the commands that exited non-zero (``score.ci_checks`` writes
        # ``!! <cmd> FAILED (exit N)`` for each), and apart the suites' own
        # "N failed" counts
        "failed": [ln[3:] for ln in lines if ln.startswith("!! ")],
        "tests_failed": [
            int(m.group(1)) for ln in lines for m in FAILED_N.finditer(ln)
        ],
        "suites_done": sum(
            ln.startswith("== ") and ln.endswith(" done") for ln in lines
        ),
        "bad_lines": [ln for ln in lines if CI_BAD.search(ln)][:20],
    }


class _Tee(io.TextIOBase):
    """Writes to the stream it replaced and to the log."""

    def __init__(self, first: TextIO, log: TextIO) -> None:
        self.first, self.log = first, log

    def write(self, text: str) -> int:
        self.first.write(text)
        self.log.write(text)
        self.log.flush()
        return len(text)

    def flush(self) -> None:
        self.first.flush()


@contextlib.contextmanager
def _teed(path: Path) -> Generator[None]:
    """The dump's output (stdout and stderr, in-process) still shows and is saved to
    ``path`` (``gate-dump-<head>.log``), every try after the last."""
    with (
        path.open("a") as log,
        contextlib.redirect_stdout(_Tee(sys.stdout, log)),
        contextlib.redirect_stderr(_Tee(sys.stderr, log)),
    ):
        yield


def gate(
    plan: Plan,
    hooks: Hooks | None = None,
    say: Callable[[str], object] = print,
) -> int:
    """The merge gate (the module's docstring). 0 done, 1 a step failed, 2 refused, 3
    the verdict reads PROOF NOT VALID."""
    hooks = hooks or Hooks()
    h, out, base, w = plan.head, plan.outputs, plan.baseline, plan.review_copy
    if not base.is_dir():
        say(f"REFUSED: the baseline {base} is no folder")
        return REFUSED
    if not hooks.freeze(w, h):
        say(f"cannot freeze {w} at {h}")
        return REFUSED
    out.mkdir(parents=True, exist_ok=True)
    g = _Gate(plan, hooks, say)
    if plan.suite_file:
        why = kit_score.suite_file_refusal(plan.suite_file, g.head, w)
        if why:
            say(f"REFUSED: --suite-file: {why}")
            return REFUSED
    g.line(
        f"# coordinator's merge gate for {h} on main "
        f"{hooks.main_short(plan.repo)} ({hooks.now()})"
    )
    g.line(f"free {hooks.free()}")
    g.fields["main"] = hooks.main_short(plan.repo)
    g.fields["free_at_start"] = hooks.free()

    # 2. the dump, retried while another run holds the kit's lock
    def dump_step() -> tuple[int, list[str]]:
        notes, rc, tries = [], 1, 0
        while rc != 0 and tries < plan.tries:
            tries += 1
            try:
                with _teed(out / f"gate-dump-{h}.log"):
                    rc = hooks.dump(h, g.dump_dir)
                why = f"rc={rc}"
            except LockTimeout as exc:
                rc, why = 1, f"lock: {exc}"
            if rc != 0:
                if (g.dump_dir / "SRCHASH").exists():
                    break  # it ran and failed: another try would not help
                notes.append(f"dump try {tries} {why}"[:140])
                hooks.sleep(plan.retry_sleep)
        return rc, [*notes, f"dump rc={rc} (tries {tries})"]

    if not plan.ci_after:
        hooks.ready(w)
        g.ci.start()
    g.step("dump", dump_step)
    if g.stopped:
        g.write(FAILED)
        return FAILED

    # 3. the verdict
    def verdict_step() -> tuple[int, list[str]]:
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                kit_verdict(str(base), str(g.dump_dir))
            rc = 0
        except Exception as exc:  # noqa: BLE001 - a dump the verdict cannot read
            buf.write(f"verdict raised {type(exc).__name__}: {exc}\n")
            rc = 1
        (out / f"verdict-{h}.txt").write_text(buf.getvalue())
        vlines = buf.getvalue().splitlines()
        shown = [
            f"{i}:{ln[:300]}"
            for i, ln in enumerate(vlines, 1)
            if any(ln.startswith(k) for k in VERDICT_LINES)
        ]
        g.fields["verdict"] = verdict_fields(
            [ln for ln in vlines if any(ln.startswith(k) for k in VERDICT_LINES)]
        )
        return rc, [f"verdict rc={rc}", "## verdict", *shown]

    g.step("verdict", verdict_step)
    if g.stopped:
        g.write(FAILED)
        return FAILED

    # 4. the source stamp: the dump is of the frozen copy's tree
    def stamp_step() -> tuple[int, list[str]]:
        dumped = stamp(g.dump_dir, "SRCHASH") or ""
        tree = hooks.tree_hash(w)
        same = dumped == tree and not empty_srchash(dumped)
        g.fields["source_stamp"] = {"dump": dumped, "tree": tree, "same": same}
        lines = [f"dump SRCHASH {dumped}", f"tree SRCHASH {tree}"]
        if not same:
            lines.append("SRCHASH MISMATCH: the dump is not of the frozen copy's tree")
        return (0 if same else 1), lines

    g.step("source stamp", stamp_step)
    if g.stopped:
        g.write(FAILED)
        return FAILED

    # 5. the coverage rows (the slice's own kit) and the coverage against the baseline
    mu = w / "mtg-utils"

    def rows_step() -> tuple[int, list[str]]:
        argv = ["uv", "run", "proof-kit", "coverage-rows", str(w), str(g.dump_dir)]
        rc = hooks.run(argv, mu, out / f"coverage-rows-{h}.log")
        notes = [f"coverage-rows rc={rc}"]
        if rc == 0:  # limited's rows too, for `coverage --board limited`
            log = out / f"coverage-rows-limited-{h}.log"
            rc = hooks.run([*argv, "--board", "limited"], mu, log)
            notes.append(f"coverage-rows --board limited rc={rc}")
        return rc, notes

    def coverage_step() -> tuple[int, list[str]]:
        cov = out / f"coverage-{h}.txt"
        rc = hooks.run(
            [
                "uv", "run", "proof-kit", "coverage", str(g.dump_dir),
                "--pool", str(plan.pool), "--against", str(base), "--summary",
            ],
            mu,
            cov,
            {"PYTHONHASHSEED": "0"},
        )  # fmt: skip
        clines = cov.read_text(errors="replace").splitlines() if cov.exists() else []
        shown = [ln[:200] for ln in clines[:12]]
        for i, ln in enumerate(clines):
            if "Against the other dump" in ln:
                shown += [f"{i + 1}:{x[:240]}" for x in clines[i : i + 11]]
                break
        g.fields["coverage"] = coverage_fields(clines)
        lim = out / f"coverage-limited-{h}.txt"
        if rc == 0:
            rc = hooks.run(
                [
                    "uv", "run", "proof-kit", "coverage", str(g.dump_dir),
                    "--pool", str(LIMITED_POOL), "--board", "limited", "--summary",
                ],
                mu,
                lim,
                {"PYTHONHASHSEED": "0"},
            )  # fmt: skip
        if lim.exists():
            meter = coverage_fields(lim.read_text(errors="replace").splitlines())
            g.fields["coverage"]["meter_limited"] = meter["meter"]
            shown += [f"limited: {ln}" for ln in meter["meter"]]
        return rc, [f"coverage rc={rc}", "## coverage", *shown]

    g.step("coverage rows", rows_step)
    if not g.stopped:
        g.step("coverage", coverage_step)
    if g.stopped:
        g.write(FAILED)
        return FAILED

    # 6. CI on the frozen copy
    def ci_step() -> tuple[int, list[str]]:
        g.ci.wait()
        log = g.ci.log
        clines = log.read_text(errors="replace").splitlines() if log.exists() else []
        fields = ci_fields(clines)
        g.fields["ci"] = fields
        bad = bool(fields["bad_lines"]) or fields["suites_done"] < len(kit_score.SUITES)
        shown = [ln[:200] for ln in clines if CI_BAD.search(ln) or " passed" in ln][:40]
        return (1 if bad else 0), [f"ci rc={1 if bad else 0}", "## ci", *shown]

    g.step("ci", ci_step)
    if g.stopped:
        g.write(FAILED)
        return FAILED

    # 7. a quick scoring run
    if plan.score:
        run_name, base_run = plan.score

        def score_step() -> tuple[int, list[str]]:
            log = out / f"precon-quick-{run_name}.log"
            rc = hooks.run(
                ["uv", "run", "precon-score", "quick", run_name, h, base_run],
                plan.repo / "mtg-utils",
                log,
            )
            tail = (
                log.read_text(errors="replace").splitlines()[-15:]
                if log.exists()
                else []
            )
            return rc, [
                f"precon-score rc={rc}",
                f"## precon-score quick {run_name} against {base_run}",
                *[ln[:220] for ln in tail],
            ]

        g.step("precon-score", score_step)
        if g.stopped:
            g.write(FAILED)
            return FAILED

    g.fields["free_at_end"] = hooks.free()
    code = (
        OK if g.fields["verdict"]["proof_valid"] else NOT_VALID
    )  # every step ran; the proof may still read not valid
    g.write(code)
    for ln in (out / f"coordinator-gate-{h}.txt").read_text().splitlines():
        if re.search(r"rc=|VERDICT|covered \+|passed|failed|done", ln):
            say(ln[:200])
    return code


# ------------------------------------------------------------------ land
@dataclass
class LandHooks:
    """What ``land`` does to the machine, each one replaceable."""

    #: ``git rev-parse <rev>:mtg-utils/src`` in the repo
    tree_of: Callable[[Path, str], str] = lambda repo, rev: git_out(
        repo, "rev-parse", f"{rev}:mtg-utils/src"
    )
    #: an APFS clone copy of a folder (``cp -Rc``), elsewhere an ordinary copy
    clone: Callable[[Path, Path], None] = lambda src, dst: _clone(src, dst)  # noqa: PLW0108
    #: ``uv sync -q`` in the repo's ``mtg-utils``
    sync: Callable[[Path], int] = lambda repo: (
        subprocess.run(
            ["uv", "sync", "-q"], cwd=repo / "mtg-utils", check=False
        ).returncode
    )
    #: ``baseline main``: the kit's own, under its lock
    register: Callable[[], int] = lambda: FAILED
    #: ``duck-build <baseline>``
    duck_build: Callable[[Path], int] = lambda _baseline: FAILED
    #: the kit's cleanup of one named baseline, deleting it
    remove: Callable[[str], int] = lambda _tree: FAILED
    #: this kit's hash (what a dump of it stamps as KITHASH)
    kithash: Callable[[], str] = kithash
    #: the tail line of a step's own output, said as the script said it
    say: Callable[[str], object] = print


def _clone(src: Path, dst: Path) -> None:
    if sys.platform == "darwin":
        subprocess.run(["cp", "-Rc", str(src), str(dst)], check=True)
    else:
        shutil.copytree(src, dst)


def land(
    head: str,
    outputs: Path,
    *,
    repo: Path,
    root: Path,
    remove: Sequence[str] = (),
    coverage_kept: Path = DEFAULT_COVERAGE_KEPT,
    hooks: LandHooks | None = None,
) -> int:
    """After the merge and the push: the gate's dump becomes main's baseline. 0 done, 1
    a
    step failed, 2 refused."""
    hooks = hooks or LandHooks()
    say = hooks.say
    new = hooks.tree_of(repo, "HEAD")
    gated = hooks.tree_of(repo, head)
    if not new or new != gated:
        say("main's source is not the gated head's: stop")
        return REFUSED
    for old in remove:  # the baseline it is about to make is no old one
        if Path(old).name == new:
            say(f"REFUSED: --remove names {new}, the baseline just landed")
            return REFUSED
    dump = outputs / f"gate-dump-{head}"
    if not dump.is_dir():
        say(f"REFUSED: {dump} is no folder (the gate's dump)")
        return REFUSED
    # the dump becomes main's baseline only if it is a finished dump of THIS kit
    # that the gate passed: checked before anything is cloned or removed
    if not (dump / "DONE").exists():
        say(f"REFUSED: {dump} has no DONE (an unfinished dump)")
        return REFUSED
    if stamp(dump, "KITHASH") != hooks.kithash():
        say(
            f"REFUSED: {dump}'s KITHASH is another kit's "
            f"({stamp(dump, 'KITHASH')} vs {hooks.kithash()}): "
            "`baseline main` would refuse it"
        )
        return REFUSED
    gate_json = outputs / f"gate-{head}.json"
    try:
        gate_exit = json.loads(gate_json.read_text()).get("exit")
    except (OSError, ValueError):
        say(
            f"REFUSED: {gate_json} is missing or unreadable: no passing gate for {head}"
        )
        return REFUSED
    if gate_exit != OK:
        say(f"REFUSED: {gate_json} says exit {gate_exit}: the gate did not pass")
        return REFUSED
    dest = root / "baselines" / new
    if dest.exists():
        say(f"REFUSED: {dest} exists")
        return REFUSED
    cov = outputs / f"coverage-{head}.txt"
    dest.parent.mkdir(parents=True, exist_ok=True)
    hooks.clone(dump, dest)
    shutil.rmtree(dump)
    if cov.is_file():
        coverage_kept.mkdir(parents=True, exist_ok=True)
        short = git_out(repo, "rev-parse", "--short", "HEAD") or new[:9]
        shutil.copy2(cov, coverage_kept / f"coverage-{short}.txt")
    if hooks.sync(repo) != 0:
        say("uv sync failed: stop")
        return FAILED
    rc = hooks.register()
    say(f"baseline registered: rc={rc}")
    if rc != 0:
        return FAILED
    rc = hooks.duck_build(dest)
    say(f"duck-build: rc={rc}")
    if rc != 0:
        return FAILED
    for old in remove:
        tree = Path(old).name  # a baseline named by tree or by its folder
        rc = hooks.remove(tree)
        say(f"cleanup {tree}: rc={rc}")
        if rc != 0:
            return FAILED
    say(f"baseline {new}")
    for d in sorted((root / "baselines").iterdir()):
        say(d.name)
    return OK


__all__ = ["Hooks", "LandHooks", "Plan", "gate", "land"]
