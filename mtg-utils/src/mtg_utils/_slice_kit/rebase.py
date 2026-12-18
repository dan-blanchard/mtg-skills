"""``slice-kit rebase`` and ``slice-kit keep-both``: replay a slice on main.

``rebase <worktree> [pattern]`` replays the slice's branch on ``main``. A conflict in
``docs/plans/backlog.md`` ALONE is resolved by keeping both sides' entries (each printed:
READ them; if one side REPLACED an entry the other kept, delete the stale one by hand);
any other conflict stops with the list (exit 3). Then: is the branch on main's tip (exit
4 if not); the neighbouring tests (the coverage, readout and guard tests, plus the test
files whose names contain ``pattern``) under an empty HOME and cache; lint, format and
types. ``--no-checks`` stops after the rebase.
``keep-both <file>`` resolves every conflict block of a file by keeping both sides.
"""

from __future__ import annotations

import re
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path

from mtg_utils._slice_kit import gitutil, isolation

BACKLOG = "docs/plans/backlog.md"
DEFAULT_TESTS = (
    "test_proof_kit_coverage.py",
    "test_value_readout.py",
    "test_links_read_the_tree_guard.py",
)
CONFLICT = re.compile(r"^(UU|AA|DU|UD) ", re.MULTILINE)


def keep_both(text: str) -> tuple[str, int]:
    """The text with every conflict block replaced by both its sides, ours then theirs."""
    n = 0
    while "<<<<<<< " in text:
        a = text.index("<<<<<<< ")
        m = text.index("\n=======\n", a)
        e = text.index("\n>>>>>>> ", m)
        e_end = text.index("\n", e + 1) + 1
        ours = text[text.index("\n", a) + 1 : m + 1]
        theirs = text[m + len("\n=======\n") : e + 1]
        text = text[:a] + ours + theirs + text[e_end:]
        n += 1
    return text, n


def keep_both_file(path: str | Path) -> int:
    p = Path(path)
    text, n = keep_both(p.read_text())
    p.write_text(text)
    print("resolved", n, "block(s) keeping both sides")
    return 0


def _git(w: Path, *args: str) -> str:
    r = gitutil.run(w, *args)
    return r.stdout + r.stderr


def _tail(text: str, n: int = 1, width: int = 160) -> list[str]:
    keep = [
        ln
        for ln in text.splitlines()
        if ln and not ln.startswith(("Rebasing", "hint:"))
    ]
    return [ln[:width] for ln in keep[-n:]]


def rebase(
    worktree: str,
    pattern: str = "",
    *,
    checks: bool = True,
    say: Callable[[str], object] = print,
) -> int:
    w = Path(worktree)
    status = gitutil.out(w, "status", "--short")
    if any(ln for ln in status.splitlines() if not ln.startswith("??")):
        say("worktree not clean: stop")
        return 2
    for ln in _tail(_git(w, "rebase", "main"), 2):
        say(ln)
    for _ in range(30):
        conflicted = [
            ln
            for ln in gitutil.out(w, "status", "--short").splitlines()
            if CONFLICT.match(ln)
        ]
        if not conflicted:
            break
        if any(not ln.endswith(BACKLOG) for ln in conflicted):
            say("--- conflicts beyond the backlog: resolve by hand, then rerun:")
            for ln in conflicted:
                say(ln)
            return 3
        say("--- backlog conflict (kept both; check for a replaced entry):")
        inside = False
        for ln in (w / BACKLOG).read_text().splitlines():
            inside = inside or ln.startswith("<<<<<<< ")
            if inside and ln.startswith(("- **", "<<<<<<<", "=======", ">>>>>>>")):
                say(ln[:110])
            inside = inside and not ln.startswith(">>>>>>> ")
        keep_both_file(w / BACKLOG)
        _git(w, "add", BACKLOG)
        r = subprocess.run(
            ["git", "-C", str(w), "-c", "core.editor=true", "rebase", "--continue"],
            capture_output=True,
            text=True,
            check=False,
        )
        for ln in _tail(r.stdout + r.stderr, 1, 150):
            say(ln)
    mb = gitutil.out(w, "merge-base", "HEAD", "main").strip()
    tip = gitutil.out(w, "rev-parse", "main").strip()
    if mb != tip:
        say("NOT on main's tip")
        return 4
    say(f"on main's tip: {gitutil.out(w, 'log', '--oneline', '-1').strip()[:70]}")
    if not checks:
        return 0
    files = [f"../tests/mtg-utils/{n}" for n in DEFAULT_TESTS]
    if pattern:
        tests = sorted((w / "tests" / "mtg-utils").iterdir())
        files += [
            f"../tests/mtg-utils/{t.name}"
            for t in tests
            if pattern.lower() in t.name.lower()
        ]
    mu = w / "mtg-utils"
    with tempfile.TemporaryDirectory(prefix="rebase-home-") as td:
        home = Path(td)
        r = subprocess.run(
            ["uv", "run", "pytest", *files, "-q", "-p", "no:cacheprovider"],
            cwd=mu,
            env=isolation.env(home, home / "cache"),
            capture_output=True,
            text=True,
            check=False,
        )
    for ln in _tail(r.stdout, 2, 200):
        say(ln)
    for cmd in (
        ["uv", "run", "ruff", "check", "src/", "../tests/mtg-utils/"],
        ["uv", "run", "ruff", "format", "--check", "src/", "../tests/mtg-utils/"],
        ["uvx", "ty", "check", "src/"],
    ):
        r = subprocess.run(cmd, cwd=mu, capture_output=True, text=True, check=False)
        for ln in _tail(r.stdout + r.stderr, 1, 200):
            say(ln)
    return 0
