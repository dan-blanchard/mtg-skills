"""Small git helpers shared by the subcommands (a repo is a path, passed in)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from mtg_utils._slice_kit.roots import KitError


def run(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=False
    )


def out(repo: Path, *args: str) -> str:
    r = run(repo, *args)
    if r.returncode:
        raise KitError(f"git {' '.join(args)}: {r.stderr.strip()[:200]}")
    return r.stdout


def show(repo: Path, rev: str, path: str) -> bytes | None:
    r = subprocess.run(
        ["git", "-C", str(repo), "show", f"{rev}:{path}"],
        capture_output=True,
        check=False,
    )
    return r.stdout if r.returncode == 0 else None


def toplevel(start: Path) -> Path:
    r = run(start, "rev-parse", "--show-toplevel")
    if r.returncode:
        raise KitError(f"{start} is not inside a git checkout")
    return Path(r.stdout.strip())


def checkout() -> Path:
    """The checkout this package's code comes from."""
    return toplevel(Path(__file__).resolve().parent)


def is_worktree(src: str | Path) -> bool:
    return (Path(src) / "mtg-utils" / "src").is_dir()


def src_tree_hash(repo: Path, src: str) -> str:
    """The tree hash of ``mtg-utils/src`` of a worktree's HEAD or of a commit."""
    if is_worktree(src):
        return out(Path(src), "rev-parse", "HEAD:mtg-utils/src").strip()
    return out(repo, "rev-parse", f"{src}:mtg-utils/src").strip()


def dirty(src: str | Path, *paths: str) -> bool:
    return bool(out(Path(src), "status", "--porcelain", "--", *paths).strip())
