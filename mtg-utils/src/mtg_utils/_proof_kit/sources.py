"""Where a dump's code comes from, and the baseline of a merged commit.

``Source``: a folder holding ``mtg-utils/src`` (a worktree, an archive copy) as it is,
or a git revision of the kit's repo archived (``git archive``) under ``<root>/tmp`` for
the dump and removed after. ``baseline``: the installed ``baseline.sh``.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from mtg_utils._proof_kit import coverage
from mtg_utils._proof_kit.dump import (
    FAILED,
    REFUSED,
    _err,
    _say,
    dump,
    empty_srchash,
    kithash,
    source_refusal,
    stamp,
)
from mtg_utils._proof_kit.workers._kit_guard import real_cache_refusal

ARCHIVED = ("mtg-utils/src", "tests/fixtures/phase_mirror_schema.json")


def git(repo: Path, *args: str, check: bool = True) -> str:
    out = subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=False
    )
    if check and out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {out.stderr.strip()}")
    return out.stdout.strip() if out.returncode == 0 else ""


def archive(repo: Path, rev: str, into: Path) -> None:
    """``git archive <rev> <ARCHIVED> | tar -x`` into ``into``."""
    into.mkdir(parents=True, exist_ok=True)
    tar = subprocess.Popen(["tar", "-x", "-C", str(into)], stdin=subprocess.PIPE)
    arc = subprocess.run(
        ["git", "-C", str(repo), "archive", rev, *ARCHIVED],
        stdout=tar.stdin,
        check=False,
    )
    assert tar.stdin is not None
    tar.stdin.close()
    if tar.wait() != 0 or arc.returncode != 0:
        raise RuntimeError(f"git archive {rev} failed")


class SourceError(Exception):
    """A source a dump refuses to run: no folder or revision, or no package in it."""


class Source:
    """A dump's source: a folder holding ``mtg-utils/src`` (a worktree, an archive copy)
    as it is, or a git revision of the kit's repo archived under ``<root>/tmp`` for the
    dump and removed after."""

    def __init__(self, spec: str, repo: Path, tmp: Path) -> None:
        self._made: Path | None = None
        p = Path(spec).expanduser()
        if p.is_dir():
            why = source_refusal(p)
            if why:
                raise SourceError(f"REFUSED: {why}")
            self.path = p.resolve()
            return
        sha = git(
            repo, "rev-parse", "--verify", "--quiet", f"{spec}^{{commit}}", check=False
        )
        if not sha:
            raise SourceError(
                f"REFUSED: the source {spec} is neither a folder nor a revision of "
                f"{repo}"
            )
        tmp.mkdir(parents=True, exist_ok=True)
        self._made = Path(tempfile.mkdtemp(prefix=f"src-{sha[:12]}-", dir=tmp))
        archive(repo, sha, self._made)
        self.path = self._made

    def __enter__(self) -> Path:
        return self.path

    def __exit__(self, *exc: object) -> None:
        if self._made is not None:
            shutil.rmtree(self._made, ignore_errors=True)


# ------------------------------------------------------------------ the baseline


def baseline(repo: Path, rev: str, root: Path, cache: Path) -> int:
    """``baseline.sh <commit>``: the full dump of a MERGED commit, kept once under
    ``<root>/baselines/<tree hash of mtg-utils/src>/``. A folder dumped by another kit
    is REFUSED (move it aside); COMMIT is always written once the folder is stamped."""
    why = real_cache_refusal(root, name=f"the work root {root}")
    if why:
        _err(f"REFUSED: {why}")
        return REFUSED
    tree = git(repo, "rev-parse", f"{rev}:mtg-utils/src")
    full = git(repo, "rev-parse", f"{rev}^{{commit}}")
    out = root / "baselines" / tree
    kh = kithash()
    have = stamp(out, "KITHASH")
    if (out / "SRCHASH").exists() and empty_srchash(stamp(out, "SRCHASH")):
        _err(
            f"REFUSED: {out}'s SRCHASH is empty or the hash of no file (a dump of no "
            f"source tree): move it aside (mv {out} {out}-nosource) and run again"
        )
        return REFUSED
    if have is not None and have != kh:
        _err(
            f"REFUSED: {out} was dumped by another kit (KITHASH {have}, this kit's "
            f"{kh}). Re-dump needed: move the old folder aside (mv {out} "
            f"{out}-oldkit) and run "
            f"`proof-kit baseline {rev}` again, or adopt it (`proof-kit adopt`)."
        )
        return REFUSED
    if (out / "DONE").exists() and all(
        (out / f).is_file() and (out / f).stat().st_size
        for f in ("needs.json.gz", "needs-brawl.json.gz")
    ):
        if not (out / "COMMIT").exists():
            (out / "COMMIT").write_text(full + "\n")
        _say(f"baseline exists: {out}")
        if stamp(out, coverage.STAMP) == coverage.coverhash():
            return 0
        # a baseline made before the coverage rows (or by another coverage worker):
        # the rows are added, nothing the verdict compares is touched
        with Source(full, repo, root / "tmp") as src:
            return coverage.add_rows(src, out, cache)
    out.mkdir(parents=True, exist_ok=True)
    rc = FAILED
    try:
        with Source(full, repo, root / "tmp") as src:
            rc = dump(src, out, cache)
            if rc == 0:
                rc = coverage.add_rows(src, out, cache)
    finally:
        if (out / "SRCHASH").exists():
            (out / "COMMIT").write_text(full + "\n")
    if rc == 0:
        _say(f"baseline: {out}")
    else:
        _err(f"baseline FAILED: {out}")
    return rc
