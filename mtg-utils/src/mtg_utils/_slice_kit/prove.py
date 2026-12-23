"""``slice-kit prove``: a work order's proof and its build in one command.

``proof.toml`` (beside the slice's ``slice.toml``, outside the repo; ``slice-kit init
--proof`` writes it commented) holds the diff and what is EXPECTED of it. The twelve steps
(``STEPS``) run in order on a clean linked worktree at the declaration's base. A MUST that
fails stops the run (exit 1); a COMPARE that differs is recorded and the run goes on (exit
3). Without ``--commit`` the worktree is put back at the base, detached and clean, whatever
happened. Nothing is pushed or merged and nothing is downloaded.

``--from`` / ``--only`` choose among the steps; the steps that make the state (``base``,
``apply``, ``commit``) always run. The heavy actions are :class:`Hooks` (the tests hand in
stubs); git is run for real.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
import tomllib
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from mtg_utils._proof_kit import coverage as kit_coverage
from mtg_utils._proof_kit import dump as kit_dump
from mtg_utils._proof_kit import lock as kit_lock
from mtg_utils._proof_kit import roots as kit_roots
from mtg_utils._proof_kit.sources import Source
from mtg_utils._slice_kit import (
    census,
    declaration,
    gitutil,
    isolation,
    merge,
    mutate,
    prereview,
)
from mtg_utils._slice_kit.roots import KitError

STEPS = (
    "base",
    "apply",
    "checks",
    "targeted",
    "commit",
    "mutations",
    "suites",
    "quick",
    "census",
    "standing",
    "coverage",
    "pre-review",
)
SETUP = ("base", "apply", "commit")  # they make the state: always run
MUST = ("base", "apply", "checks", "targeted", "commit")
OK, FAILED, DIFFERS = 0, 1, 3
PAGE_LINES, PAGE_WIDTH = 30, 180
MARK = "<CENSUS>"
KEYS = (
    "slice",
    "diff",
    "sha256",
    "message",
    "force_add",
    "targeted",
    "standing_script",
    "standing_base",
    "mutation",
    "expect",
)
EXPECT_KEYS = (
    "mtg_utils",
    "deck_forge",
    "quick",
    "census_families",
    "census_names",
    "classes_changed",
)
MUTATION_KEYS = ("id", "file", "sed", "tests", "fails", "among")

SKELETON = """\
# The slice's proof (slice-kit prove). Beside slice.toml, outside the repo. Paths are
# relative to this file's folder; test and repo paths are relative to the repo root.
slice = "slice.toml"
diff = "{name}.diff"
sha256 = ""
message = "fix(links): ..."
force_add = []  # e.g. ["tests/fixtures/card_snapshot.json"]
targeted = []  # e.g. ["tests/mtg-utils/test_a.py"]
standing_script = ""  # the standing-checks script
standing_base = ""  # the base's standing-checks output

# one table a mutation
# [[mutation]]
# id = "M1"
# file = "mtg-utils/src/mtg_utils/..."
# sed = "s/.../.../"
# fails = 1            # how many tests fail
# among = "test_name"  # one of them holds this text (a list: one for each text)
# tests = []           # default: targeted

[expect]
mtg_utils = ""  # e.g. "19829 passed, 981 skipped"
deck_forge = ""
quick = []  # regular expressions, each matching a line of the quick verdict
census_families = []
# census_names = "census-names.txt"  # the only cards that may move, one a line
classes_changed = 0
"""


def init_proof(name: str, outputs: str | Path) -> Path:
    out = Path(outputs).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    path = out / "proof.toml"
    if path.exists():
        raise KitError(f"REFUSED: {path} exists: a proof is written once")
    path.write_text(SKELETON.format(name=name))
    return path


@dataclass
class Proof:
    slice_file: Path
    diff: Path
    sha256: str
    message: str
    force_add: list[str]
    targeted: list[str]
    mutations: list[dict]
    standing_script: Path
    standing_base: Path
    expect: dict
    census_names: set[str] | None = None


def load_proof(path: str | Path) -> Proof:
    p = Path(path).expanduser().resolve()
    try:
        raw = tomllib.loads(p.read_text())
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise KitError(f"REFUSED: cannot read the proof {p}: {exc}") from exc
    expect = raw.get("expect", {})
    muts = raw.get("mutation", [])
    for where, got, known in (
        ("proof", raw, KEYS),
        ("[expect]", expect, EXPECT_KEYS),
        *(("[[mutation]]", m, MUTATION_KEYS) for m in muts),
    ):
        if extra := sorted(set(got) - set(known)):
            raise KitError(f"REFUSED: {p}: unknown key(s) in {where}: {extra}")
    needed = ("slice", "diff", "sha256", "message", "targeted")
    needed += ("standing_script", "standing_base")
    missing = [k for k in needed if not raw.get(k)]
    missing += [
        f"expect.{k}" for k in EXPECT_KEYS if k != "census_names" and k not in expect
    ]
    for m in muts:
        missing += [
            f"mutation.{k}" for k in ("id", "file", "sed", "fails") if k not in m
        ]
    if missing:
        raise KitError(f"REFUSED: {p} needs {missing}")

    def at(rel: str) -> Path:
        f = Path(rel).expanduser()
        f = f if f.is_absolute() else p.parent / f
        if not f.is_file():
            raise KitError(f"REFUSED: {p}: no file {f}")
        return f

    names = None
    if expect.get("census_names"):
        text = at(expect["census_names"]).read_text()
        names = {ln.strip() for ln in text.splitlines() if ln.strip()}
    return Proof(
        slice_file=at(raw["slice"]),
        diff=at(raw["diff"]),
        sha256=raw["sha256"],
        message=raw["message"],
        force_add=list(raw.get("force_add", [])),
        targeted=list(raw["targeted"]),
        mutations=muts,
        standing_script=at(raw["standing_script"]),
        standing_base=at(raw["standing_base"]),
        expect=expect,
        census_names=names,
    )


# ------------------------------------------------------------------ the heavy actions
def _logged(cmd: Sequence[str], cwd: Path, env: dict[str, str]) -> tuple[int, str]:
    r = subprocess.run(
        list(cmd),
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        check=False,
    )
    return r.returncode, f"$ {' '.join(cmd)}\n{r.stdout}"


def _closed(cmds: Sequence[Sequence[str]], cwd: Path) -> tuple[int, str]:
    """Each command under an empty HOME and cache, the real uv cache, no network."""
    rc, text = 0, ""
    with tempfile.TemporaryDirectory() as home:
        env = isolation.env(Path(home), Path(home) / "cache")
        for cmd in cmds:
            code, out = _logged(cmd, cwd, env)
            text += out
            if code:
                rc, text = code, text + f"!! exit {code}\n"
    return rc, text


def run_checks(w: Path) -> tuple[int, str]:
    paths = ["src/", "../tests/mtg-utils/"]
    return _closed(
        [
            ["uv", "run", "--offline", "ruff", "check", *paths],
            ["uv", "run", "--offline", "ruff", "format", "--check", *paths],
            ["uvx", "--offline", "ty", "check", "src/"],
        ],
        w / "mtg-utils",
    )


def run_pytest(w: Path, skill: str, targets: Sequence[str]) -> tuple[int, str]:
    """``targets`` (repo-relative) from the skill's folder, as CI runs them."""
    cmd = ["uv", "run", "--offline", "pytest", *(f"../{t}" for t in targets)]
    return _closed([[*cmd, "-q", "-p", "no:cacheprovider"]], w / skill)


def run_suite(w: Path, skill: str) -> tuple[int, str]:
    if skill != "mtg-utils":
        return run_pytest(w, skill, [f"tests/{skill}/"])
    # the lock ``tools/box/suite_locked.py`` takes (beside the kits' work roots): one
    # whole suite on the machine at a time
    lock = kit_roots._root(None, "", "suite.lock")  # noqa: SLF001
    with kit_lock.held(lock, f"prove: the mtg-utils suite of {w}"):
        return run_pytest(w, skill, [f"tests/{skill}/"])


def run_mutation(root: Path, w: Path, spec: dict, tests: Sequence[str]) -> list[str]:
    said: list[str] = []
    mutate.mutate(
        root,
        gitutil.checkout(),
        str(w),
        tests=" ".join(tests),
        sed=spec["sed"],
        file=spec["file"],
        say=lambda s: said.append(str(s)),
    )
    return said


def run_quick(w: Path, base: Path, out: Path) -> tuple[int, str]:
    """The quick dump and its verdict by the SLICE's own kit; the verdict's text."""
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    kit = ["uv", "run", "--offline", "proof-kit"]
    rc, text = _logged(
        [*kit, "quick", str(w), str(out), str(base)], w / "mtg-utils", env
    )
    if rc == 0:
        rc, more = _logged(
            [*kit, "quick-verdict", str(base), str(out)], w / "mtg-utils", env
        )
        text += more
    shutil.rmtree(out, ignore_errors=True)  # a dump goes once its text is saved
    return rc, text


def run_census(root: Path, base: str, w: Path, pool: Path) -> tuple[str, set[str]]:
    """The census table of base against ``w``, and the names of the cards that moved."""
    repo = gitutil.checkout()
    said: list[str] = []
    a = census.side(root, repo, base, "played", pool, said.append)
    b = census.side(root, repo, str(w), "played", pool, said.append)
    with tempfile.TemporaryDirectory() as td:
        names = Path(td) / "names"
        done = census.values_census(a, b, capture=True, names=names)
        rc, text = done if isinstance(done, tuple) else (done, "")
        if rc:
            raise KitError(f"the census failed: exit {rc}: {text[-200:]}")
        return text, set(names.read_text().splitlines())


def run_standing(script: Path, w: Path) -> tuple[int, str, str]:
    """The script's exit code, the text of the output file it names, and its own print."""
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    env["UV_OFFLINE"] = "1"
    rc, text = _logged(["zsh", str(script), str(w)], w, env)
    made = [
        ln.strip()
        for ln in text.splitlines()
        if "standing-checks" in ln and ln.strip().endswith(".txt")
    ]
    out = Path(made[-1]) if made else None
    return rc, out.read_text() if out and out.is_file() else "", text


def run_coverage(w: Path, base: Path, out: Path, pool: Path) -> tuple[list[str], str]:
    """The pool cards that change class against ``base`` (rows made for ``w`` alone, by
    the coverage worker under the kit's lock), and the table of the changes."""
    from mtg_utils.proof_kit import _cache

    root = kit_roots.proof_kit_root(None)
    out.mkdir(parents=True, exist_ok=True)
    rows = out / kit_coverage.ROWS
    what = f"prove: coverage rows of {w}"
    with kit_lock.held(kit_lock.lock_path(kit_lock.DUMP_LOCK), what):
        cache = _cache(root)
        with Source(str(w), gitutil.checkout(), root / "tmp") as src:
            log = out / "coverage.log"
            rc = kit_dump.run_worker(src, kit_coverage.WORKER, [str(rows)], log, cache)
    if rc or not rows.is_file():
        raise KitError(f"the coverage rows failed (see {out / 'coverage.log'})")
    cards, _old = kit_coverage.read_pool(pool)
    a = kit_coverage.Census.of(kit_coverage.read_rows(base), cards)
    b = kit_coverage.Census.of(kit_coverage.read_rows(out), cards)
    changed = [n for n in cards if a.classes.get(n) != b.classes.get(n)]
    return changed, "\n".join(kit_coverage.diff(a, b)) + "\n"


def run_prereview(
    root: Path, w: Path, base: str, decl: declaration.Declaration, pool: Path, out: Path
) -> tuple[int, str]:
    said: list[str] = []
    code = prereview.run(
        gitutil.checkout(),
        root,
        str(w),
        base,
        decl,
        pool=pool,
        out=out,
        say=lambda s: said.append(str(s)),
    )
    return code, "\n".join(said) + "\n"


@dataclass
class Hooks:
    """What the heavy steps do to the machine, each one replaceable (the tests' stubs)."""

    checks: Callable[[Path], tuple[int, str]] = run_checks
    pytest: Callable[[Path, str, Sequence[str]], tuple[int, str]] = run_pytest
    suite: Callable[[Path, str], tuple[int, str]] = run_suite
    mutation: Callable[[Path, Path, dict, Sequence[str]], list[str]] = run_mutation
    quick: Callable[[Path, Path, Path], tuple[int, str]] = run_quick
    census: Callable[[Path, str, Path, Path], tuple[str, set[str]]] = run_census
    standing: Callable[[Path, Path], tuple[int, str, str]] = run_standing
    coverage: Callable[[Path, Path, Path, Path], tuple[list[str], str]] = run_coverage
    prereview: Callable[..., tuple[int, str]] = run_prereview


# ------------------------------------------------------------------ the run
def _summary(text: str) -> str:
    """pytest's last count line, without its time and rule characters."""
    found = [
        ln for ln in text.splitlines() if re.search(r"\d+ (passed|failed|error)", ln)
    ]
    last = found[-1] if found else "no pytest summary"
    return re.sub(r" in [\d.]+s.*$", "", last.strip("= ")).strip()


def _table_families(text: str) -> set[str]:
    row = re.compile(r"^(\S.*?)\s{2,}(?:limited|brawl|commander)\s+\d+\s+\d+")
    return {m.group(1) for ln in text.splitlines() if (m := row.match(ln))}


def _normal(text: str) -> list[str]:
    """A standing output without what names its commit, its tree and its time."""
    lines = text.splitlines()
    sha = next(
        (ln.split()[1] for ln in lines if ln.startswith("commit:") and ln.split()[1:]),
        "",
    )
    kept = [ln for ln in lines if not ln.startswith(("commit:", "tree:", "run:"))]
    if not sha:
        return kept
    return [re.sub(rf"{sha[:7]}[0-9a-f]*", "<sha>", ln) for ln in kept]


@dataclass
class Result:
    ok: bool = True
    expected: str = ""
    got: str = ""
    text: str = ""
    diffs: list[str] = field(default_factory=list)

    def differ(self, what: str, expected: object, got: object) -> None:
        self.ok = False
        self.diffs.append(f"{what}: expected {expected}; got {got}")


class Prove:
    def __init__(
        self,
        proof: Proof,
        w: Path,
        out: Path,
        *,
        root: Path,
        pool: Path,
        baseline: Path | None,
        coverage_pool: Path,
        branch: str | None,
        trailer: str,
        hooks: Hooks,
    ) -> None:
        self.proof, self.w, self.out, self.root = proof, w, out, root
        self.pool, self.baseline, self.branch = pool, baseline, branch
        self.coverage_pool = coverage_pool
        self.trailer, self.h = trailer, hooks
        self.base = ""
        self.decl: declaration.Declaration | None = None
        self.summary = ""  # the census's table, for the amendment
        self.restore = False  # only a worktree the base step accepted is ever reset
        self.notes: list[str] = []

    def git(self, *args: str) -> str:
        return gitutil.out(self.w, *args)

    def commit_message(self, message: str) -> str:
        return f"{message}\n\n{self.trailer}".rstrip() + "\n"

    # 1
    def step_base(self) -> Result:
        r = Result()
        top = gitutil.toplevel(self.w).resolve()
        if top != self.w:
            r.differ("worktree", "a checkout's top folder", top)
            return r
        want = tomllib.loads(self.proof.slice_file.read_text()).get("base", "")
        head = self.git("rev-parse", "HEAD").strip()
        r.expected, r.got = f"clean at {want}", f"at {head[:9]}"
        full = gitutil.run(self.w, "rev-parse", "--verify", "-q", f"{want}^{{commit}}")
        if not want or full.stdout.strip() != head:
            r.differ("HEAD", f"the declaration's base {want}", head[:9])
        if dirt := self.git("status", "--porcelain").strip():
            r.differ("status", "clean", dirt.splitlines()[0])
        if merge.main_checkout(self.w).resolve() == self.w:
            r.differ("worktree", "a linked worktree", "the main checkout")
        if self.branch:
            tip = gitutil.run(
                self.w, "rev-parse", "--verify", "-q", f"refs/heads/{self.branch}"
            ).stdout.strip()
            if tip and tip != head:
                r.differ("branch", f"{self.branch} absent or at the base", tip[:9])
        if r.ok:
            self.base, self.restore = head, not self.branch
        return r

    # 2
    def step_apply(self) -> Result:
        sha = hashlib.sha256(self.proof.diff.read_bytes()).hexdigest()
        r = Result(expected=self.proof.sha256[:16], got=sha[:16])
        if sha != self.proof.sha256:
            r.differ("sha256", self.proof.sha256, sha)
            return r
        self.git("checkout", "-q", "--detach")  # never commit on W's own branch
        for extra in (["--check"], ["--index"]):
            done = gitutil.run(self.w, "apply", *extra, str(self.proof.diff))
            if done.returncode:
                r.differ(f"git apply {extra[0]}", "applies", done.stderr.strip()[:150])
                return r
        self.decl = declaration.load(
            self.proof.slice_file, head=self.w, repo=gitutil.checkout()
        )
        return r

    # 3, 4
    def step_checks(self) -> Result:
        rc, text = self.h.checks(self.w)
        r = Result(expected="exit 0", got=f"exit {rc}", text=text)
        if rc:
            r.differ("lint, format, types", r.expected, r.got)
        return r

    def step_targeted(self) -> Result:
        rc, text = self.h.pytest(self.w, "mtg-utils", self.proof.targeted)
        r = Result(expected="all pass", got=_summary(text), text=text)
        if rc:
            r.differ("targeted", r.expected, r.got)
        return r

    # 5
    def step_commit(self) -> Result:
        if self.branch:
            self.git("switch", "-q", "-C", self.branch)
        if self.proof.force_add:
            self.git("add", "-f", "--", *self.proof.force_add)
        self.git("commit", "-q", "-m", self.commit_message(self.proof.message))
        head = self.git("rev-parse", "--short", "HEAD").strip()
        r = Result(got=f"{head} on {self.branch or 'a detached HEAD'}")
        r.text = self.git("show", "--stat", "HEAD")
        if dirt := self.git("status", "--porcelain").strip():
            r.differ("status after the commit", "clean", dirt.splitlines()[0])
        return r

    # 6
    def step_mutations(self) -> Result:
        r = Result(expected=f"{len(self.proof.mutations)} caught")
        caught = 0
        for spec in self.proof.mutations:
            tests = spec.get("tests") or self.proof.targeted
            tests = tests.split() if isinstance(tests, str) else list(tests)
            said = self.h.mutation(self.root, self.w, spec, tests)
            r.text += f"== {spec['id']}\n" + "\n".join(said) + "\n"
            failed = [ln[8:] for ln in said if ln.startswith("FAILED: ")]
            among = spec.get("among") or []
            among = [among] if isinstance(among, str) else among
            unnamed = [text for text in among if not any(text in f for f in failed)]
            if not failed:
                got = next((ln for ln in said if ln.startswith("SURVIVED")), None)
                got = got or " / ".join(said[:3])[:100]
                r.differ(spec["id"], f"{spec['fails']} fail", got)
            elif len(failed) != spec["fails"]:
                r.differ(spec["id"], f"{spec['fails']} fail", f"{len(failed)} fail")
            elif unnamed:
                r.differ(spec["id"], f"among them {', '.join(unnamed)}", failed[0])
            else:
                caught += 1
        r.got = f"{caught} of {len(self.proof.mutations)} as expected"
        return r

    # 7
    def step_suites(self) -> Result:
        r = Result()
        got = []
        for skill, key in (("mtg-utils", "mtg_utils"), ("deck-forge", "deck_forge")):
            rc, text = self.h.suite(self.w, skill)
            r.text += text
            seen, want = _summary(text), self.proof.expect[key]
            got.append(f"{skill} {seen}")
            if seen != want or rc:
                r.differ(skill, want, f"{seen} (exit {rc})")
        r.expected = (
            f"{self.proof.expect['mtg_utils']}; {self.proof.expect['deck_forge']}"
        )
        r.got = "; ".join(got)
        return r

    # 8
    def step_quick(self) -> Result:
        assert self.baseline
        rc, text = self.h.quick(self.w, self.baseline, self.out / "quick")
        r = Result(expected=f"{len(self.proof.expect['quick'])} lines", text=text)
        lines = text.splitlines()
        if rc:
            r.differ("quick", "exit 0", f"exit {rc}: {lines[-1] if lines else ''}")
        for want in self.proof.expect["quick"]:
            if not any(re.search(want, ln) for ln in lines):
                near = difflib.get_close_matches(want, lines, n=1, cutoff=0.3)
                r.differ(
                    "quick verdict", f"a line /{want}/", near[0] if near else "none"
                )
        r.got = f"{len(self.proof.expect['quick']) - len(r.diffs)} matched"
        return r

    # 9
    def step_census(self) -> Result:
        text, moved = self.h.census(self.root, self.base, self.w, self.pool)
        start = max(text.find("cells compared"), 0)
        self.summary = text[start:].strip()
        want = set(self.proof.expect["census_families"])
        seen = _table_families(text)
        r = Result(
            expected=", ".join(sorted(want)) or "nothing moves",
            got=f"{', '.join(sorted(seen)) or 'nothing moves'} ({len(moved)} cards)",
            text=text + "\nmoved:\n" + "\n".join(sorted(moved)) + "\n",
        )
        if seen != want:
            r.differ("census families", r.expected, ", ".join(sorted(seen)) or "none")
        names = self.proof.census_names
        if names is not None and (outside := sorted(moved - names)):
            r.differ(
                "census names",
                f"within the {len(names)} listed",
                f"{len(outside)} outside: {'; '.join(outside[:4])}",
            )
        return r

    # 10
    def step_standing(self) -> Result:
        rc, output, said = self.h.standing(self.proof.standing_script, self.w)
        r = Result(expected="the base's output", text=output or said)
        a, b = _normal(self.proof.standing_base.read_text()), _normal(output)
        changed = [
            ln
            for ln in difflib.unified_diff(a, b, lineterm="", n=0)
            if ln[:1] in "+-" and not ln.startswith(("+++", "---"))
        ]
        r.got = f"exit {rc}, {len(changed)} lines differ"
        if rc:
            r.differ("standing checks", "exit 0", f"exit {rc}")
        if changed:
            old = next((ln[1:] for ln in changed if ln[0] == "-"), "(no line)")
            new = next((ln[1:] for ln in changed if ln[0] == "+"), "(no line)")
            r.differ("standing line", old.strip()[:70], new.strip()[:70])
        return r

    # 11
    def step_coverage(self) -> Result:
        assert self.baseline
        changed, table = self.h.coverage(
            self.w, self.baseline, self.out / "coverage", self.coverage_pool
        )
        want = self.proof.expect["classes_changed"]
        r = Result(
            expected=f"{want} cards change class",
            got=f"{len(changed)} cards change class",
            text=table + "\n".join(changed) + "\n",
        )
        if len(changed) != want:
            r.differ(
                "coverage", r.expected, f"{len(changed)}: {'; '.join(changed[:4])}"
            )
        return r

    # 12
    def step_pre_review(self) -> Result:
        assert self.decl
        code, text = self.h.prereview(
            self.root, self.w, self.base, self.decl, self.pool, self.out / "pre-review"
        )
        flags = [
            ln
            for ln in text.splitlines()
            if ln.startswith(("SEND BACK", "LOOK / HARD", "NOT CHECKED"))
        ]
        r = Result(expected="exit 0", got=f"exit {code}", text=text)
        if code:
            r.differ("pre-review", "exit 0", f"exit {code}: {' '.join(flags[:1])}")
        return r

    def amendment(self) -> None:
        """``<CENSUS>`` in the amendment becomes the census's summary, committed."""
        assert self.decl
        path = self.w / self.decl.amendment if self.decl.amendment else None
        text = path.read_text() if path and path.is_file() else ""
        if MARK not in text:
            self.notes.append(f"the amendment holds no {MARK}: one commit")
            return
        assert path
        block = f"```\n{self.summary}\n```"
        lines = [block if MARK in ln else ln for ln in text.split("\n")]
        path.write_text("\n".join(lines))
        self.git("add", "-f", "--", self.decl.amendment)
        message = "docs(adr-0070): the census's summary in the amendment"
        self.git("commit", "-q", "-m", self.commit_message(message))
        self.notes.append(
            f"{MARK} filled in {self.git('rev-parse', '--short', 'HEAD').strip()}"
        )

    def put_back(self) -> None:
        """W detached at the base and clean (only after the base step accepted it)."""
        if not self.restore:
            return
        for args in (
            ("checkout", "-q", "-f", "--detach", self.base),
            ("clean", "-fdq"),
        ):
            done = gitutil.run(self.w, *args)
            if done.returncode:
                self.notes.append(f"RESTORE FAILED: git {args[0]}: {done.stderr[:100]}")


def _chosen(start: str | None, only: str | None) -> set[str]:
    def name(x: str) -> str:
        x = x.strip()
        if x.isdigit() and 1 <= int(x) <= len(STEPS):
            return STEPS[int(x) - 1]
        if x in STEPS:
            return x
        raise KitError(f"REFUSED: no step {x!r} (1-{len(STEPS)} or {list(STEPS)})")

    if start and only:
        raise KitError("REFUSED: give --from or --only, not both")
    if only:
        return {name(x) for x in only.split(",")} | set(SETUP)
    first = STEPS.index(name(start)) if start else 0
    return set(STEPS[first:]) | set(SETUP)


def _page(head: str, rows: list[dict], notes: list[str]) -> list[str]:
    lines = [head]
    for row in rows:
        mark = "skip" if row["ok"] is None else "ok" if row["ok"] else "DIFF"
        if row["ok"] is False and row["step"] in MUST:
            mark = "FAIL"
        lines.append(f"{row['n']:>2} {row['step']:<11} {mark:<4} {row['got']}")
    diffs = [f"  {r['n']}: {d}" for r in rows for d in r["diffs"]] + notes
    room = PAGE_LINES - len(lines)
    if len(diffs) > room:
        diffs = [*diffs[: room - 1], f"  ... {len(diffs) - room + 1} more (proof.json)"]
    return [" ".join(ln.split("\n"))[:PAGE_WIDTH] for ln in lines + diffs]


def _interrupt(_signum: int, _frame: object) -> None:
    raise KeyboardInterrupt


def prove(
    proof_file: str | Path,
    worktree: str | Path,
    out: str | Path,
    *,
    root: Path,
    pool: Path,
    baseline: str | Path | None = None,
    coverage_pool: str | Path | None = None,
    branch: str | None = None,
    trailer: str | Path | None = None,
    start: str | None = None,
    only: str | None = None,
    hooks: Hooks | None = None,
    say: Callable[[str], object] = print,
) -> int:
    proof = load_proof(proof_file)
    w = Path(worktree).expanduser().resolve()
    o = Path(out).expanduser().resolve()
    chosen = _chosen(start, only)
    if not w.is_dir():
        raise KitError(f"REFUSED: no worktree {w}")
    if o == w or w in o.parents:
        raise KitError(f"REFUSED: the outputs {o} lie inside the worktree")
    if branch and not trailer:
        raise KitError("REFUSED: --commit needs --trailer")
    text = ""
    if trailer:
        text = Path(trailer).expanduser().read_text().strip()
    base_dir = Path(baseline).expanduser().resolve() if baseline else None
    if chosen & {"quick", "coverage"} and not (base_dir and base_dir.is_dir()):
        raise KitError("REFUSED: the quick and coverage steps need --baseline FOLDER")
    run = Prove(
        proof,
        w,
        o,
        root=root,
        pool=pool,
        baseline=base_dir,
        coverage_pool=Path(coverage_pool).expanduser() if coverage_pool else pool,
        branch=branch,
        trailer=text,
        hooks=hooks or Hooks(),
    )
    o.mkdir(parents=True, exist_ok=True)
    (o / "DONE").unlink(missing_ok=True)
    (o / "pid").write_text(f"{os.getpid()}\n")
    rows: list[dict] = []
    code, t0 = OK, time.monotonic()
    old_term = signal.signal(signal.SIGTERM, _interrupt)
    try:
        for n, step in enumerate(STEPS, 1):
            row = {"n": n, "step": step, "ok": None, "expected": "", "got": "",
                   "seconds": 0.0, "diffs": []}  # fmt: skip
            rows.append(row)
            if step not in chosen:
                continue
            began = time.monotonic()
            try:
                r = getattr(run, "step_" + step.replace("-", "_"))()
            except KeyboardInterrupt:
                row.update(ok=False, got="interrupted", diffs=["interrupted"])
                raise
            except (Exception, SystemExit) as exc:  # noqa: BLE001 - a step's crash
                r = Result()
                r.differ(step, "to run", f"{type(exc).__name__}: {str(exc)[:150]}")
                r.got = "crashed"
            (o / f"{n:02d}-{step}.txt").write_text(
                r.text or "\n".join([r.got, *r.diffs]) + "\n"
            )
            row.update(
                ok=r.ok,
                expected=r.expected,
                got=r.got,
                diffs=r.diffs,
                seconds=round(time.monotonic() - began, 1),
            )
            if not r.ok:
                code = DIFFERS
                if step in MUST:
                    code = FAILED
                    break
        if branch and code == OK and chosen == set(STEPS):
            run.amendment()
    except KeyboardInterrupt:
        code = FAILED
        run.notes.append("INTERRUPTED")
    except Exception as exc:  # noqa: BLE001 - reported on the page, W still put back
        code = FAILED
        run.notes.append(f"CRASHED: {type(exc).__name__}: {str(exc)[:150]}")
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        run.put_back()
        signal.signal(signal.SIGTERM, old_term)
        head = (
            f"prove {run.decl.name if run.decl else proof.slice_file.parent.name}: "
            f"exit {code} ({'all as expected' if code == OK else 'a MUST failed' if code == FAILED else 'differs'})"
            f", {time.monotonic() - t0:.0f}s, {w.name}"
        )
        page = _page(head, rows, run.notes)
        (o / "page.txt").write_text("\n".join(page) + "\n")
        (o / "proof.json").write_text(
            json.dumps({"exit": code, "steps": rows, "notes": run.notes}, indent=1)
            + "\n"
        )
        (o / "DONE").write_text(f"{code}\n")
        say("\n".join(page))
    return code
