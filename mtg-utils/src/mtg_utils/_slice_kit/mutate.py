"""``slice-kit mutate``: does a test catch this change?

Archives the commit's (a worktree's HEAD) ``mtg-utils/src``, ``tests/mtg-utils``,
``tests/fixtures`` and ``tests/conftest.py`` into a scratch folder, applies the change
(``--patch``: a unified diff with repo-relative paths, ``patch -p1``; ``--sed`` with
``--file``: one sed expression on a repo-relative file), runs the tests under an empty
HOME and cache (real uv cache), and prints each FAILED test (re-run unmutated, to tell
one that fails anyway) or ``SURVIVED`` when none fails. Tests are bare names or paths
under ``tests/mtg-utils``, or ``-k <expression>`` over all of them. The scratch folder is
removed.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

from mtg_utils._slice_kit import gitutil, isolation

SETUP_FAILED = 2


def _run(
    s: Path, home: Path, repo: Path, targets: list[str]
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            *isolation.pytest_cmd(repo),
            *targets,
            "-q",
            "-p",
            "no:cacheprovider",
            "--rootdir",
            str(s),
            "--maxfail=200",
        ],
        cwd=s,
        env=isolation.test_env(home, s),
        text=True,
        capture_output=True,
        check=False,
    )


def _failed(out: str) -> list[str]:
    return [
        ln[len("FAILED ") :].split(" - ")[0]
        for ln in out.splitlines()
        if ln.startswith("FAILED")
    ]


def mutate(
    root: Path,
    repo: Path,
    src: str,
    *,
    tests: str,
    patch: Path | None = None,
    sed: str | None = None,
    file: str | None = None,
    say: Callable[[str], object] = print,
) -> int:
    if not tests or not (patch or (sed and file)):
        say("need --tests and (--patch | --sed with --file)")
        return SETUP_FAILED
    if file is not None and (
        Path(file).is_absolute() or ".." in Path(file).parts or not str(file).strip()
    ):
        say(f"REFUSED: --file {file} must be a path inside the repo (relative, no ..)")
        return SETUP_FAILED
    if gitutil.is_worktree(src) or Path(src).is_dir():
        git_repo, ref = Path(src), "HEAD"
    else:
        git_repo, ref = repo, src
    s = Path(tempfile.mkdtemp(prefix="mut.", dir=isolation.scratch_dir(root)))
    try:
        try:
            isolation.extract(git_repo, ref, isolation.TEST_PATHS, s)
        except Exception as exc:  # noqa: BLE001 - one line, as the script said it
            say(f"cannot archive {src}: {exc}")
            return SETUP_FAILED
        if patch:
            r = subprocess.run(
                ["patch", "-p1", "--no-backup-if-mismatch", "-s"],
                cwd=s,
                input=patch.read_text(),
                text=True,
                capture_output=True,
                check=False,
            )
            if r.returncode:
                say("patch does not apply")
                return SETUP_FAILED
        else:
            target = s / str(file)
            if not target.resolve().is_relative_to(s.resolve()):
                say(f"REFUSED: --file {file} resolves outside the scratch copy")
                return SETUP_FAILED
            if not target.is_file():
                say(f"no {file} in the tree")
                return SETUP_FAILED
            orig = s / "mutated.orig"
            shutil.copyfile(target, orig)
            flag = ["-i", ""] if sys.platform == "darwin" else ["-i"]
            subprocess.run(["sed", *flag, "-e", str(sed), str(target)], check=False)
            if target.read_bytes() == orig.read_bytes():
                say(f"the sed changed nothing in {file}: stop")
                return SETUP_FAILED
        if tests.startswith("-k"):
            targets = ["tests/mtg-utils", "-k", tests[2:].strip()]
        else:
            targets = [
                t if (s / t).exists() else f"tests/mtg-utils/{t}" for t in tests.split()
            ]
        home = Path(tempfile.mkdtemp(prefix="home.", dir=s))
        res = _run(s, home, repo, targets)
        lines = res.stdout.strip().splitlines() or [""]
        say(lines[-1][:160])
        fails = _failed(res.stdout)
        if not fails:
            if " passed" in res.stdout:
                say("SURVIVED: no test failed")
            else:
                say("no test ran or an error:")
                for ln in lines[-5:]:
                    say(ln[:200])
            return 0
        # the same failing tests on the unmutated tree
        if patch:
            subprocess.run(
                ["patch", "-R", "-p1", "-s", "--no-backup-if-mismatch"],
                cwd=s,
                input=patch.read_text(),
                text=True,
                capture_output=True,
                check=False,
            )
        else:
            shutil.copyfile(s / "mutated.orig", s / str(file))
        base = set(_failed(_run(s, home, repo, fails).stdout))
        for f in fails:
            say(f"FAILED (also fails unmutated): {f}" if f in base else f"FAILED: {f}")
        return 0
    finally:
        shutil.rmtree(s, ignore_errors=True)
