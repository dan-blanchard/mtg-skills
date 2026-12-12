"""List (or, with ``delete``, remove) whole-pool dump data that is no longer needed.

The installed ``dump_cleanup.py`` named the coordinator's slice folders by pattern and
kept a hand-listed set of baselines; those names are one session's conventions, not a
rule, so here the caller names them: the folders to clean, and which baselines to keep.

Only: stamped dump folders (a folder holding ``SRCHASH``) under the folders given, loose
dump files by name (``DUMP``, over 1 MB, not links) beside them, and, with
``baselines=True``, every folder of ``<root>/baselines/`` not named in ``keep``. Never:
the work root's private cache or baselines through a folder given, anything outside the
folders named, a link, or a file of another kind (each such file over 3 MB is listed as
kept, so nothing large is missed silently).
"""

from __future__ import annotations

import re
import shutil
from collections.abc import Callable, Iterable
from pathlib import Path

DUMP = re.compile(
    r"^(v?pool|poolx|linkvals|lanes|lanesall|needs|linkfacts|links|facts|corr|iso|guard|"
    r"rtuner|identity|tun|labels|fix4)([-.].*)?\.(json|json\.gz|jsonl|jsonl\.gz)$"
)
LOOSE_MIN = 1_000_000
KEPT_LIST_MIN = 3_000_000


def size(p: Path) -> int:
    if p.is_file():
        return p.stat().st_size
    return sum(
        f.stat().st_size for f in p.rglob("*") if f.is_file() and not f.is_symlink()
    )


def targets(
    root: Path, dirs: Iterable[Path], *, baselines: bool, keep: Iterable[str]
) -> tuple[list[Path], list[Path]]:
    """(what would be removed, large files kept)."""
    protected = {(root / "baselines").resolve(), (root / "cache").resolve()}
    out: list[Path] = []
    kept: list[Path] = []
    for given in dirs:
        stack = [given.resolve()]
        while stack:
            d = stack.pop()
            if d in protected or d.is_symlink():
                continue
            if (d / "SRCHASH").exists():
                out.append(d)
                continue
            for p in sorted(d.iterdir()):
                if p.is_symlink():
                    continue
                if p.is_dir():
                    stack.append(p)
                elif DUMP.match(p.name) and p.stat().st_size > LOOSE_MIN:
                    out.append(p)
                elif p.stat().st_size > KEPT_LIST_MIN:
                    kept.append(p)
    if baselines:
        keep = set(keep)
        b = root / "baselines"
        if b.is_dir():
            out += [p for p in sorted(b.iterdir()) if p.is_dir() and p.name not in keep]
    return out, kept


def cleanup(
    root: Path,
    dirs: Iterable[Path],
    *,
    baselines: bool = False,
    keep: Iterable[str] = (),
    delete: bool = False,
    say: Callable[[str], object] = print,
) -> int:
    dirs = [Path(d) for d in dirs]
    out, kept = targets(root, dirs, baselines=baselines, keep=keep)
    total = sum(size(t) for t in out)
    say(f"{len(out)} targets, {total / 1e9:.2f} GB")
    for t in out:
        say(f"  {size(t) / 1e6:.0f}MB {t}")
    say(f"large files KEPT: {len(kept)}, {sum(map(size, kept)) / 1e9:.2f} GB")
    for p in kept:
        say(f"  keep {size(p) / 1e6:.0f}MB {p}")
    if delete:
        allowed = [d.resolve() for d in dirs] + [(root / "baselines").resolve()]
        for t in out:
            if not any(t == a or a in t.parents for a in allowed):
                raise AssertionError(f"{t} is outside the folders given")
            if t.is_dir():
                shutil.rmtree(t)
            else:
                t.unlink()
        say("deleted")
    return 0
