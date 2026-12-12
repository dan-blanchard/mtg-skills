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

from mtg_utils._proof_kit.dump import FAILED, REFUSED, _err, _say, dump, kithash, stamp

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


class Source:
    """A dump's source: a folder holding ``mtg-utils/src`` (a worktree, an archive copy)
    as it is, or a git revision of the kit's repo archived under ``<root>/tmp`` for the
    dump and removed after."""

    def __init__(self, spec: str, repo: Path, tmp: Path) -> None:
        self._made: Path | None = None
        p = Path(spec).expanduser()
        if p.is_dir():
            if not (p / "mtg-utils" / "src").is_dir():
                raise RuntimeError(f"{p} holds no mtg-utils/src")
            self.path = p.resolve()
            return
        sha = git(repo, "rev-parse", f"{spec}^{{commit}}")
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
    tree = git(repo, "rev-parse", f"{rev}:mtg-utils/src")
    full = git(repo, "rev-parse", f"{rev}^{{commit}}")
    out = root / "baselines" / tree
    kh = kithash()
    have = stamp(out, "KITHASH")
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
        return 0
    out.mkdir(parents=True, exist_ok=True)
    rc = FAILED
    try:
        with Source(full, repo, root / "tmp") as src:
            rc = dump(src, out, cache)
    finally:
        if (out / "SRCHASH").exists():
            (out / "COMMIT").write_text(full + "\n")
    if rc == 0:
        _say(f"baseline: {out}")
    else:
        _err(f"baseline FAILED: {out}")
    return rc
