"""List (or, with ``delete``, remove) whole-pool dump folders no longer needed, inside
the work root only.

The installed ``dump_cleanup.py`` named the coordinator's slice folders by pattern and
kept a hand-listed set of baselines; those names are one session's conventions, not a
rule, so here the caller names the folders to clean. The rules:

- NEVER OUTSIDE THE WORK ROOT. Every folder given must resolve inside the resolved work
  root, and must not itself be a symbolic link; no option overrides that. A work root
  that is, lies in or holds the real cache (``/``, the home folder, ``~/.cache``) is
  refused (``_kit_guard.real_cache_refusal``).
- A DUMP is a folder holding the kit's own stamps, ``SRCHASH``, ``KITHASH`` and
  ``MADE`` (regular files); it is removed whole. A dump folder holding a file named
  ``KEEP`` is never removed (listed as kept). Nothing else is removed: no loose file,
  whatever its name, and nothing reached through a link.
- The private cache (``<root>/cache``) is never walked; the baselines
  (``<root>/baselines``) are walked only for the trees named one by one
  (``baselines``), each of which must be a dump; there is no "every baseline not kept".
- The dry run is the default: it prints exactly what ``delete`` would remove, with
  sizes. The CLI holds the account's dump lock around it, so it never removes a folder
  a dump is writing.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable, Iterable
from pathlib import Path

from mtg_utils._proof_kit.workers._kit_guard import real_cache_refusal

STAMPS = ("SRCHASH", "KITHASH", "MADE")
KEEP = "KEEP"
KEPT_LIST_MIN = 3_000_000


class CleanupError(Exception):
    """A folder ``cleanup`` refuses to touch."""


def size(p: Path) -> int:
    if p.is_file():
        return p.stat().st_size
    return sum(
        f.stat().st_size for f in p.rglob("*") if f.is_file() and not f.is_symlink()
    )


def is_dump(d: Path) -> bool:
    """A folder holding the kit's own stamps (``STAMPS``, regular files)."""
    return not d.is_symlink() and all(
        (d / s).is_file() and not (d / s).is_symlink() for s in STAMPS
    )


def _inside(root: Path, given: Path) -> Path:
    if given.is_symlink():
        raise CleanupError(f"REFUSED: {given} is a symbolic link")
    p = given.resolve()
    if not (p == root or root in p.parents):
        raise CleanupError(f"REFUSED: {p} is not inside the work root {root}")
    if not p.is_dir():
        raise CleanupError(f"REFUSED: {p} is no folder")
    return p


def targets(
    root: Path, dirs: Iterable[Path], *, baselines: Iterable[str] = ()
) -> tuple[list[Path], list[Path], list[Path]]:
    """(dump folders to remove, dump folders kept by ``KEEP``, large files kept)."""
    root = root.resolve()
    protected = {root / "baselines", root / "cache"}
    out: list[Path] = []
    keep: list[Path] = []
    kept: list[Path] = []

    def take(d: Path) -> None:
        if d not in out and d not in keep:
            (keep if (d / KEEP).exists() else out).append(d)

    for given in dirs:
        stack = [_inside(root, Path(given))]
        while stack:
            d = stack.pop()
            if d in protected or d.is_symlink():
                continue
            if is_dump(d):
                take(d)
                continue
            for p in sorted(d.iterdir()):
                if p.is_symlink():
                    continue
                if p.is_dir():
                    stack.append(p)
                elif p.stat().st_size > KEPT_LIST_MIN:
                    kept.append(p)
    for tree in baselines:
        if not tree or "/" in tree or tree in (".", ".."):
            raise CleanupError(f"REFUSED: {tree!r} is no baseline name")
        d = root / "baselines" / tree
        if d.is_symlink() or not d.is_dir() or not is_dump(d):
            raise CleanupError(f"REFUSED: {d} is no baseline dump of this root")
        take(d)
    return out, keep, kept


def cleanup(
    root: Path,
    dirs: Iterable[Path],
    *,
    baselines: Iterable[str] = (),
    delete: bool = False,
    say: Callable[[str], object] = print,
) -> int:
    """List what ``delete`` removes (the default), or remove it. 2: refused."""
    why = real_cache_refusal(root, name=f"the work root {root}")
    if why:
        say(f"REFUSED: {why}")
        return 2
    root = root.resolve()
    try:
        out, keep, kept = targets(root, [Path(d) for d in dirs], baselines=baselines)
    except CleanupError as exc:
        say(str(exc))
        return 2
    total = sum(size(t) for t in out)
    verb = "to remove" if delete else "that --delete would remove"
    say(f"{len(out)} dump folders {verb}, {total / 1e9:.2f} GB")
    for t in out:
        say(f"  {size(t) / 1e6:.0f}MB {t}")
    say(f"dump folders KEPT (a {KEEP} file): {len(keep)}")
    for t in keep:
        say(f"  keep {size(t) / 1e6:.0f}MB {t}")
    say(
        f"large files KEPT (never removed): {len(kept)}, "
        f"{sum(map(size, kept)) / 1e9:.2f} GB"
    )
    for p in kept:
        say(f"  keep {size(p) / 1e6:.0f}MB {p}")
    if not delete:
        return 0
    for t in out:  # checked again just before each removal
        if (
            t.is_symlink()
            or root not in t.resolve().parents
            or not is_dump(t)
            or (t / KEEP).exists()
        ):
            say(f"REFUSED: {t} changed since it was listed; nothing more removed")
            return 2
        shutil.rmtree(t)
    say("deleted")
    return 0
