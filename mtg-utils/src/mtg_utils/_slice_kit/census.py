"""``slice-kit census``: what moved between two trees, or between two proof-kit dumps.

``census A B`` (two worktrees, commits or values parquets): per family and board, cells
compared and differing, cards, median and largest relative change, gained / lost / status /
word changes; with ``--family F`` the top movers by play weight and a seeded random 10.
``census --dumps A B``: the same question over two proof-kit dumps, reading the
``family_values`` table (every family's figures) and the five-family ``cells`` table.
Both run a DuckDB script (``duck/``).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from mtg_utils._slice_kit import duckrun, roots, values
from mtg_utils._slice_kit.roots import KitError


def side(
    root: Path,
    repo: Path,
    x: str,
    kind: str,
    pool_file: Path | None,
    say: Callable[[str], object],
    limited_file: Path | None = None,
) -> Path:
    """A values parquet: ``x`` itself, or the cached/built one of the worktree or commit."""
    if Path(x).is_file():
        return Path(x).resolve()
    if pool_file is None:
        raise KitError(
            "REFUSED: no played pool: give --pool or set $MTG_SKILLS_PLAYED_POOL"
        )
    return values.build(
        root,
        repo,
        x,
        kind=kind,
        pool_file=pool_file,
        limited_file=roots.limited_pool(limited_file),
        say=say,
    )


def values_census(
    pa: Path,
    pb: Path,
    *,
    family: str | None = None,
    board: str | None = None,
    top: int = 15,
    seed: int = 1,
    capture: bool = False,
    names: Path | None = None,
) -> int | tuple[int, str]:
    """The DuckDB census of two values parquets: its exit code (or, captured, with its text)."""
    args: list[str | Path] = [pa, pb]
    if family:
        args += ["--family", family]
    if board:
        args += ["--board", board]
    args += ["--top", str(top), "--seed", str(seed)]
    if names:
        args += ["--names", names]
    r = duckrun.run("census_values.py", args, capture=capture)
    return (r.returncode, r.stdout) if capture else r.returncode


def dumps_census(
    a: str,
    b: str,
    *,
    bases: Path,
    pool_file: Path | None,
    family: str | None,
    board: str | None,
    played: bool,
    top: int,
) -> int:
    args: list[str | Path] = [a, b, "--bases", bases, "--top", str(top)]
    if family:
        args += ["--family", family]
    if board:
        args += ["--board", board]
    if played:
        if pool_file is None:
            raise KitError(
                "REFUSED: --played needs the played pool: --pool / $MTG_SKILLS_PLAYED_POOL"
            )
        args += ["--played", "--pool", pool_file]
    return duckrun.run("census_dumps.py", args).returncode
