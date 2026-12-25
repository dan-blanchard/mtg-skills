"""The precon scoring runs: the installed ``go-quick.sh`` and ``go-full.sh``, ported.

A run tunes the precon decks at one commit and lists the swaps that changed against a
base run. Its inputs are PRIVATE (the decks and the guide articles) and stay outside the
repo, in the scoring root (``roots.precon_score_root``): ``roots/<set>/`` for each of
the three sets (``SETS``), each holding ``decks/``, ``articles/``, ``budgets.json`` and
the Commander Spellbook cache. Every file a run writes lands in the scoring root, named
by the run's tag (``misses-<set>-<run>.json``, ``diff-<set>-<base>-<run>.txt``, ...).

QUICK (``go-quick.sh``): a detached worktree of the commit (``trees/t-<run>``), the
signals index built there (``build-signals-index``) into the run's private cache
(``cache-X/``, the installed name), ``docs/plans/precon-audit/misses.py`` OF THAT COMMIT
on each set, the changed-swap list against the base run's ``misses-<set>-<base>.json``
(``docs/plans/precon-audit/diffswaps.py`` of THIS checkout), the worktree removed. FULL
(``go-full.sh``) adds, first, CI's checks on the worktree (optional: ``ci``), and, after
the tuning, the three scoreboards side by side (``scoreboard.py`` of that commit, each
under ``/usr/bin/time -l``) against the last full run's ``sb-<set>-<sbbase>.json``.

The cache is refused as the proof kit's is (``cache.refuse``: never the real cache, the
bulk linked in, the kit's marker), and linked from the real card data only when it does
not exist yet (an existing scoring cache is used as it is: ``cache.mark`` gives it the
marker, or refuses it if it holds card data the kit did not link). ONE scoring run at a
time on this account (``lock.SCORE_LOCK``, every process of the run holding it); a
scoring run and a dump may overlap. A run refuses a tag whose files exist (a
run's output is never overwritten).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import IO

from mtg_utils._proof_kit import brawl_set as kit_brawl
from mtg_utils._proof_kit import cache as kit_cache
from mtg_utils._proof_kit import lock as kit_lock
from mtg_utils._proof_kit.dump import _side_by_side

SETS = ("25", "ho", "fresh")
#: the precon sets are required; the Brawl set runs when its folder exists
BRAWL = kit_brawl.SET
SHIM = Path(__file__).with_name("score_tune.py")
CACHE = "cache-X"
# every skill's test suite CI runs (.github/workflows/ci.yml)
SUITES = (
    "mtg-utils",
    "deck-wizard",
    "cube-wizard",
    "rules-lawyer",
    "deck-strat",
    "lgs-search",
    "deck-forge",
    "proxy-printer",
    "twohg-guide",
)
TAG = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


def _say(msg: str) -> None:
    print(msg, flush=True)  # a run's progress, read while it goes


def _now() -> str:
    return time.strftime("%H:%M:%S")


def _tail(p: Path, n: int) -> str:
    lines = p.read_text(errors="replace").splitlines() if p.exists() else []
    return "\n".join(lines[-n:])


#: the last lines of a failing check kept in the CI log (ruff's "Found N errors.")
FAIL_TAIL = 12


#: CI's processes side by side, at most (``$MTG_SKILLS_CI_WORKERS`` changes it)
CI_WORKERS = 4
CI_WORKERS_ENV = "MTG_SKILLS_CI_WORKERS"
#: the parts the long suite is split into, each of whole files
SPLIT_SUITE, SPLIT_PARTS = "mtg-utils", 4
SUMMARY = re.compile(r"\b\d+ (?:passed|failed)\b")


def ci_workers() -> int:
    raw = os.environ.get(CI_WORKERS_ENV)
    if not raw:
        return CI_WORKERS
    if not raw.isdigit() or int(raw) < 1:
        raise ValueError(f"${CI_WORKERS_ENV} is not a whole number above 0: {raw!r}")
    return int(raw)


def split_tests(folder: Path, parts: int = SPLIT_PARTS) -> list[list[Path]]:
    """Every ``test_*.py`` under ``folder`` in exactly one of at most ``parts`` parts,
    balanced by file size: the largest first, each to the lightest part."""
    files = sorted(folder.rglob("test_*.py"), key=lambda p: (-p.stat().st_size, p))
    if other := sorted(folder.rglob("*_test.py")):  # pytest would collect these too
        raise ValueError(f"a test file the split does not take: {other[0]}")
    out: list[list[Path]] = [[] for _ in range(min(parts, len(files)))]
    sizes = [0] * len(out)
    for f in files:
        i = sizes.index(min(sizes))
        out[i].append(f)
        sizes[i] += f.stat().st_size
    if sorted(f for part in out for f in part) != sorted(files):
        raise ValueError(f"the split of {folder} lost a file")
    return out


def _ci_env() -> dict[str, str]:
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("MTG_SKILLS_CACHE_DIR", "VIRTUAL_ENV")
    }
    env.setdefault("UV_CACHE_DIR", str(Path.home() / ".cache" / "uv"))
    return env


def ready(tree: Path) -> list[str]:
    """``uv sync`` in each skill folder, one after the other, so that no two of the
    ``uv run`` started later sync one folder at once. The log lines of any that fail."""
    env, bad = _ci_env(), []
    for suite in SUITES:
        if not (tree / suite / "pyproject.toml").is_file():
            continue
        out = subprocess.run(
            ["uv", "sync", "-q"],
            cwd=tree / suite,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if out.returncode != 0:
            bad += (out.stdout + out.stderr).splitlines()[-FAIL_TAIL:]
            bad.append(f"!! uv sync in {suite} FAILED (exit {out.returncode})")
    return bad


def ci_checks(tree: Path, log: Path, suite_file: Path | None = None) -> None:
    """CI's Python checks the way CI sees the machine (the installed ``tools/ci.sh``):
    ruff check and format, ty, then every suite under an empty HOME and cache, the real
    uv cache kept, side by side (``CI_WORKERS`` at once, the mtg-utils suite in
    ``SPLIT_PARTS`` parts). The tails go to ``log`` in that order once all are done.
    ``suite_file``: the mtg-utils suite's result already in hand, taken as it is."""
    env, fds = _ci_env(), kit_lock.pass_fds()
    synced = ready(tree)

    def run(
        cmd: list[str], cwd: Path, n: int = 1, label: str | None = None
    ) -> list[str]:
        """One check's lines of the log. A ``pytest`` one gets its own empty HOME."""
        with tempfile.TemporaryDirectory() as empty:
            extra = (
                {"HOME": empty, "MTG_SKILLS_CACHE_DIR": f"{empty}/cache"}
                if "pytest" in cmd
                else {}
            )
            out = subprocess.run(
                cmd,
                cwd=cwd,
                env={**env, **extra},
                pass_fds=fds,
                capture_output=True,
                text=True,
                check=False,
            )
        lines = (out.stdout + out.stderr).splitlines()
        name = label or " ".join(cmd)
        kept = lines[-max(n, FAIL_TAIL) :]
        if out.returncode != 0:  # said so, with more of its own last lines
            return [*kept, f"!! {name} FAILED (exit {out.returncode})"]
        if "pytest" in cmd and not any(SUMMARY.search(x) for x in lines[-n:]):
            return [*kept, f"!! {name} FAILED (no passed or failed line)"]
        return lines[-n:]

    def pytest(paths: list[str]) -> list[str]:
        return ["uv", "run", "pytest", *paths, "-q", "-x", "-p", "no:cacheprovider"]

    mu = tree / "mtg-utils"
    checks = [
        (["uv", "run", "ruff", "check", "src/", "../tests/"], 1),
        (["uv", "run", "ruff", "format", "--check", "src/", "../tests/"], 1),
        (["uvx", "ty", "check", "src/"], 2),
    ]
    with ThreadPoolExecutor(ci_workers()) as pool:
        parts, suites = [], {}
        if suite_file is None:  # the longest first
            split = split_tests(tree / "tests" / SPLIT_SUITE)
            for i, files in enumerate(split, 1):
                cmd = pytest([str(f.relative_to(mu, walk_up=True)) for f in files])
                label = f"uv run pytest ({SPLIT_SUITE} part {i} of {len(split)})"
                parts.append(pool.submit(run, cmd, mu, 3, label))
        for suite in SUITES:
            if suite != SPLIT_SUITE or (suite_file is None and not parts):
                cmd = pytest([f"../tests/{suite}/"])
                suites[suite] = pool.submit(run, cmd, tree / suite, 3)
        first = [pool.submit(run, cmd, mu, n) for cmd, n in checks]

    lines = [*synced, *(x for f in first for x in f.result())]
    for suite in SUITES:
        if suite == SPLIT_SUITE and suite_file is not None:
            said = suite_file.read_text(errors="replace").splitlines()[-1]
            lines += [said, f"{suite}: taken from {suite_file}"]
        elif suite in suites:
            lines += suites[suite].result()
        else:
            lines += [x for f in parts for x in f.result()]
        lines.append(f"== {suite} done")
    log.write_text("".join(f"{x}\n" for x in lines))


#: How ``tools/box/suite_locked.py`` ends a run, once every chunk has ended. The line of
#: a chunk says ``N passed`` too: a run that was stopped ends with one of those.
WHOLE_RUN = re.compile(r"[1-9]\d* passed\b[^()]*\((\d+) files in \d+ chunks, \d+ s\)")


def suite_file_refusal(path: Path, head: str, tree: Path) -> str | None:
    """Why ``path`` is not the whole mtg-utils suite's passing result on ``head``, whose
    files stand in ``tree``."""
    if head[:9] not in path.name:
        return f"{path.name} does not hold the head's {head[:9]}"
    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError as exc:
        return f"{path} cannot be read: {exc}"
    last = lines[-1] if lines else ""
    # whole words: "66 xfailed" are tests that wait for a rule, no failure
    if re.search(r"\b(?:failed|errors?)\b", last, re.IGNORECASE):
        return f"{path.name}'s last line says failed or error: {last[:120]!r}"
    if "(only " in last:  # suite_locked.py --only
        return f"{path.name} is of part of the suite: {last[:120]!r}"
    whole = WHOLE_RUN.fullmatch(last)
    if whole is None:
        return (
            f"{path.name} does not end as a whole run does, `N passed (F files in C "
            f"chunks, S s)`: it was cut short, or still runs: {last[:120]!r}"
        )
    folder = tree / "tests" / SPLIT_SUITE
    held = len({*folder.rglob("test_*.py"), *folder.rglob("*_test.py")})
    if int(whole[1]) != held:
        return f"{path.name} ran {whole[1]} test files, the head has {held}"
    return None


class Run:
    """One scoring run's names and steps (``kind`` ``quick`` or ``full``)."""

    def __init__(
        self,
        root: Path,
        repo: Path,
        kind: str,
        tag: str,
        commit: str,
        base: str,
        sbbase: str | None = None,
        *,
        ci: bool = True,
        say: Callable[[str], object] | None = None,
        only: tuple[str, ...] | None = None,
    ) -> None:
        for t in (tag, base, *([sbbase] if sbbase else [])):
            if not TAG.match(t):
                raise ValueError(f"a run's tag is letters and digits: {t!r}")
        self.root, self.repo, self.kind, self.tag = root, repo, kind, tag
        self.commit, self.base, self.sbbase = commit, base, sbbase or base
        self.ci = ci
        self.say = say or _say
        self.tree = root / "trees" / f"t-{tag}"
        self.cache = root / CACHE
        self.diffswaps = repo / "docs" / "plans" / "precon-audit" / "diffswaps.py"
        every = (*SETS, BRAWL)
        bad = [x for x in (only or ()) if x not in every]
        if bad:
            raise ValueError(f"no such set: {bad} (the sets are {every})")
        #: the sets this run tunes: the precon sets, and the Brawl set when it is built
        self.sets = tuple(
            x
            for x in every
            if x in (only or every) and (x != BRAWL or kit_brawl.present(root))
        )
        if not self.sets:
            raise ValueError("no brawl set: skipped (nothing to run)")
        #: the sets whose base files are required (the Brawl set's base is optional)
        self.required = tuple(x for x in self.sets if x != BRAWL)

    def outputs(self) -> list[Path]:
        names = [f"index-{self.tag}.log"]
        for s in self.sets:
            names += [f"misses-{s}-{self.tag}.json", f"misses-{s}-{self.tag}.log"]
            names += [f"scorecards-{s}-{self.tag}.json"]
            names += [f"diff-{s}-{self.base}-{self.tag}.txt"]
            if self.kind == "full":
                names += [f"sb-{s}-{self.tag}.json", f"sb-{s}-{self.tag}.txt"]
        return [self.root / n for n in names]

    def refusal(self) -> str | None:
        exist = [p.name for p in self.outputs() if p.exists()]
        if exist:
            return (
                f"REFUSED: run {self.tag}'s files exist ({', '.join(exist[:4])}): a "
                "run never overwrites"
            )
        missing = [
            str(self.root / f"misses-{s}-{self.base}.json")
            for s in self.required
            if not (self.root / f"misses-{s}-{self.base}.json").exists()
        ]
        if missing:
            return f"REFUSED: the base run's files are missing: {', '.join(missing)}"
        if self.kind == "full":
            sb = [
                s
                for s in self.required
                if not (self.root / f"sb-{s}-{self.sbbase}.json").exists()
            ]
            if sb:
                return (
                    f"REFUSED: the scoreboard base {self.sbbase} has no "
                    f"sb-<set>-{self.sbbase}.json for {sb}"
                )
        roots = [
            s for s in self.sets if not (self.root / "roots" / s / "decks").is_dir()
        ]
        if roots:
            return f"REFUSED: {self.root / 'roots'} lacks the sets {roots}"
        if not self.diffswaps.exists():
            return f"REFUSED: {self.diffswaps} is missing (run from a checkout)"
        if self.tree.exists():
            return (
                f"REFUSED: {self.tree} exists (a run of this tag is going, or was left)"
            )
        return None

    def env(self) -> dict[str, str]:
        env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
        env.update(PYTHONHASHSEED="0", MTG_SKILLS_CACHE_DIR=str(self.cache))
        return env

    def go(self) -> int:
        why = self.refusal()
        if why:
            self.say(why)
            return 2
        if not self.cache.exists():
            kit_cache.prepare(self.cache)
        else:  # an existing scoring cache is used as it is: marked, nothing linked
            kit_cache.mark(self.cache)
        kit_cache.refuse(self.cache)
        self.tree.parent.mkdir(parents=True, exist_ok=True)
        add = subprocess.run(
            [
                "git",
                "-C",
                str(self.repo),
                "worktree",
                "add",
                "--detach",
                str(self.tree),
                self.commit,
            ],
            capture_output=True,
            check=False,
        )
        if add.returncode != 0:
            self.say(f"worktree failed: {self.tree} {self.commit}")
            return 1
        try:
            return self._steps()
        finally:
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(self.repo),
                    "worktree",
                    "remove",
                    "--force",
                    str(self.tree),
                ],
                capture_output=True,
                check=False,
            )
            subprocess.run(
                ["git", "-C", str(self.repo), "worktree", "prune"], check=False
            )
            self.say(f"### done {_now()}")

    def _steps(self) -> int:
        short = subprocess.run(
            ["git", "-C", str(self.tree), "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
        if self.kind == "quick":
            self.say(f"### quick {self.tag} {short} base {self.base}, start {_now()}")
        else:
            self.say(
                f"### full {self.tag} {short} base {self.base} (scoreboard base "
                f"{self.sbbase}), start {_now()}"
            )
            if self.ci:
                log = self.root / f"ci-{self.tag}.log"
                ci_checks(self.tree, log)
                hits = [
                    ln
                    for ln in log.read_text().splitlines()
                    if "passed" in ln or "failed" in ln
                ]
                self.say(f"### ci done {_now()}: {' '.join(hits)}")
        mu = self.tree / "mtg-utils"
        env = self.env()
        index_log = self.root / f"index-{self.tag}.log"
        with index_log.open("w") as fh:
            rc = subprocess.run(
                ["uv", "run", "build-signals-index"],
                cwd=mu,
                env=env,
                pass_fds=kit_lock.pass_fds(),
                stdout=fh,
                stderr=subprocess.STDOUT,
                check=False,
            ).returncode
        if rc != 0:
            self.say(f"index failed\n{_tail(index_log, 5)}")
            return 1
        self.say(f"### index done {_now()}")
        audit = "../docs/plans/precon-audit"
        if BRAWL not in self.sets:
            self.say("no brawl set: skipped")
        skipped_brawl: str | None = None
        for s in tuple(self.sets):
            sroot = self.root / "roots" / s
            log = self.root / f"misses-{s}-{self.tag}.log"
            for stale in ("scorecards", "skipped"):  # a shim's files: this run's only
                shutil.rmtree(sroot / stale, ignore_errors=True)
            (sroot / "misses.json").unlink(missing_ok=True)  # never an earlier run's
            with log.open("w") as fh:
                try:
                    rc = self._tune(s, fh, sroot, mu, env)
                except Exception as exc:  # the Brawl set is no gate
                    if s != BRAWL:
                        raise
                    fh.write(f"{type(exc).__name__}: {exc}\n")
                    rc = 1
            if rc != 0:
                if s == BRAWL:  # optional, never a gate: skipped, with its reason
                    why = " | ".join(_tail(log, 3).strip().splitlines())
                    skipped_brawl = f"exit {rc}: {why}"
                    self.say(f"brawl set failed: skipped\n{_tail(log, 20)}")
                    self.sets = tuple(x for x in self.sets if x != BRAWL)
                    continue
                self.say(f"misses {s} failed\n{_tail(log, 20)}")
                return 1
            try:
                shutil.copy(
                    sroot / "misses.json", self.root / f"misses-{s}-{self.tag}.json"
                )
                (self.root / f"scorecards-{s}-{self.tag}.json").write_text(
                    json.dumps(kit_brawl.read_scorecards(sroot))
                )
            except Exception as exc:
                if s != BRAWL:
                    raise
                skipped_brawl = f"its outputs: {type(exc).__name__}: {exc}"
                self.say(f"brawl set failed: skipped ({skipped_brawl})")
                self._drop_brawl()
                continue
            self.say(f"### misses {s} done {_now()}")
        if self.kind == "full":

            def board(s: str) -> None:
                with (
                    (self.root / f"sb-{s}-{self.tag}.txt").open("w") as out,
                    (self.root / f"sbtime-{s}-{self.tag}.txt").open("w") as err,
                ):
                    subprocess.run(
                        [
                            "/usr/bin/time",
                            "-l",
                            "uv",
                            "run",
                            "python",
                            f"{audit}/scoreboard.py",
                            str(self.root / f"misses-{s}-{self.tag}.json"),
                            str(self.root / "roots" / s),
                            "--json",
                            str(self.root / f"sb-{s}-{self.tag}.json"),
                            "--diff",
                            str(self.root / f"sb-{s}-{self.sbbase}.json"),
                        ],
                        cwd=mu,
                        env=env,
                        pass_fds=kit_lock.pass_fds(),
                        stdout=out,
                        stderr=err,
                        check=False,
                    )

            _side_by_side(*(lambda s=s: board(s) for s in self.required))
            peaks = []
            for s in self.required:
                for ln in (
                    (self.root / f"sbtime-{s}-{self.tag}.txt").read_text().splitlines()
                ):
                    if "maximum resident" in ln:
                        peaks.append(f"{int(ln.split()[0]) / 1073741824:.1f}")
            self.say(f"### scoreboards done {_now()}: peak GB {' '.join(peaks)}")
        summary: list[str] = []
        for s in self.sets:
            diff = self.root / f"diff-{s}-{self.base}-{self.tag}.txt"
            try:
                summary += self._diff(s, diff)
            except Exception as exc:
                if s != BRAWL:
                    raise
                skipped_brawl = f"its diff: {type(exc).__name__}: {exc}"
                continue
            if self.kind == "full" and s in self.required:
                sb = (self.root / f"sb-{s}-{self.tag}.txt").read_text().splitlines()
                for i, ln in enumerate(sb, 1):
                    if ln.startswith("TOTAL"):
                        self.say(f"{i}:{ln}"[:200])
                for ln in sb:
                    if "PLAN  plan" in ln:
                        self.say(ln[:60])
        if skipped_brawl is not None:
            summary.append(f"brawl: skipped: {skipped_brawl}")
        for ln in summary:  # the last lines of the log: the gate tails them
            self.say(ln)
        return 0

    def _drop_brawl(self) -> None:
        """The Brawl set leaves the run: files it began are removed, so no later step
        reads half of them."""
        self.sets = tuple(x for x in self.sets if x != BRAWL)
        for name in (
            f"misses-{BRAWL}-{self.tag}.json",
            f"scorecards-{BRAWL}-{self.tag}.json",
        ):
            (self.root / name).unlink(missing_ok=True)

    def _tune(
        self, s: str, fh: IO[str], sroot: Path, mu: Path, env: dict[str, str]
    ) -> int:
        """One set's tuning process (the shim over the commit's ``misses.py``)."""
        return subprocess.run(
            [
                "uv",
                "run",
                "python",
                str(SHIM),
                str(self.tree / "docs" / "plans" / "precon-audit" / "misses.py"),
                str(sroot),
                "brawl" if s == BRAWL else "precon",
                json.dumps(kit_brawl.PURSE),
            ],
            cwd=mu,
            env=env,
            pass_fds=kit_lock.pass_fds(),
            stdout=fh,
            stderr=subprocess.STDOUT,
            check=False,
        ).returncode

    def _json(self, name: str) -> dict | None:
        p = self.root / name
        return json.loads(p.read_text()) if p.exists() else None

    def _diff(self, s: str, diff: Path) -> list[str]:
        """Write set ``s``'s diff file; return its summary lines (the TOTAL and the
        floor lines, each beginning with the set)."""
        run_cards = self._json(f"scorecards-{s}-{self.tag}.json") or {}
        base_cards = self._json(f"scorecards-{s}-{self.base}.json")
        if s == BRAWL:
            sroot = self.root / "roots" / s
            base = self._json(f"misses-{s}-{self.base}.json")
            meta = kit_brawl.manifest(self.root)
            skipped = {
                p.stem: p.read_text() for p in sorted((sroot / "skipped").glob("*.txt"))
            }
            lines = kit_brawl.diff_lines(
                self.repo,
                base,
                self._json(f"misses-{s}-{self.tag}.json") or {},
                base_cards,
                run_cards,
                meta.get("decks") or {},
                skipped,
                meta.get("source_sums_sha256", "?"),
            )
            diff.write_text("\n".join(lines) + "\n")
            keep = [
                ln
                for ln in lines
                if ln.startswith(("TOTAL", "decks with a changed", "decks under"))
            ]
            if base is None:
                keep.insert(0, "no base: first run")
            return [f"{s}: {ln}" for ln in keep]
        with diff.open("w") as fh:
            subprocess.run(
                [
                    sys.executable,
                    str(self.diffswaps),
                    str(self.root / f"misses-{s}-{self.base}.json"),
                    str(self.root / f"misses-{s}-{self.tag}.json"),
                ],
                stdout=fh,
                pass_fds=kit_lock.pass_fds(),
                check=False,
            )
        floor = kit_brawl.floor_line(base_cards, run_cards)
        with diff.open("a") as fh:
            fh.write(floor + "\n")
        total = [ln for ln in diff.read_text().splitlines() if ln.startswith("TOTAL")]
        return [f"{s}: {ln}" for ln in (*total[-1:], floor)]
