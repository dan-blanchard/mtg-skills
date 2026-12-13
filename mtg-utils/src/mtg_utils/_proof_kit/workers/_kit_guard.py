"""The proof kit's safety rule, checked by every worker before it imports ``mtg_utils``.

A worker runs a source tree's code over the whole card pool, and that code writes caches
beside the card data it is given (the bulk loader's index, the signals index, the
write-back sidecars, the phase records). So a worker runs only under the kit's OWN
``MTG_SKILLS_CACHE_DIR``, a private cache the card data is linked into. ``refusal`` says
why a cache directory is not such a cache:

- ``MTG_SKILLS_CACHE_DIR`` unset or empty: the code would use the user's real cache;
- the directory, or one of the folders the kit links card data into (``FOLDERS``: the
  bulk's ``mtgjson/``, ``phase/``, ``phase/card-data/``, ``phase/known-tokens/``,
  ``card-ir/``), is a symbolic link, or holds one that is not a link ``cache.prepare``
  makes (a ``LINKED`` file pointing at the real cache's file of that name: anything
  else, such as a planted ``AllPrintings.json.idx.pkl.tmp``, is written THROUGH);
- the directory or one of those folders IS, LIES IN or HOLDS the user's real cache
  root (``real_cache_refusal``). The real cache root (``~/.cache/mtg-skills``, the
  repo's ``_http.default_cache_root``) is found twice, from ``$HOME`` and from the
  password database (``real_cache_roots``), so a changed ``HOME`` does not hide it, and
  it is RECOGNISED BY WHAT IT IS, NOT BY HOW ITS PATH IS SPELLED: a path is refused when
  it, or any existing folder on its way up (its spelling and its resolved path both,
  links followed: for a folder not made yet, from its nearest existing ancestor), has the
  device and inode of a real cache root or of one of the root's ``FOLDERS``; so a
  case-variant spelling on a case-insensitive disk, a firmlink, a linked parent and a
  changed ``HOME`` are all caught, BEFORE anything is made. A path HOLDING a real cache
  root (``/``, the home folder, ``~/.cache``) is refused too. A real cache root not made
  yet is matched from its nearest existing folder, the names below it compared without
  case (the safer reading: on a case-sensitive disk this refuses a few more spellings);
- the directory holds no ``MARKER`` file: only ``cache.prepare`` writes one, into a
  cache it made (the real cache never holds one);
- ``<cache>/mtgjson/AllPrintings.json`` missing: ``bulk_loader.default_bulk_path`` would
  then fall back to the real cache's bulk (or ``/tmp``'s) and write beside it;
- that bulk is a regular file with no other link (``st_nlink == 1``, not a symlink): a
  private cache holds the card data only LINKED in, so a sole copy is somebody's own
  card-data download placed in the cache, which a worker must not write beside. (This
  rule never protects the real cache: once any private cache links the real bulk, the
  real file has two links. The folder checks above do.)

This file imports nothing from ``mtg_utils`` (a worker's ``mtg_utils`` is the TARGET
tree's, and the target must not decide whether its own run is safe); the kit's
orchestration imports the same functions, so the rule lives here only.
"""

from __future__ import annotations

import fnmatch
import os
import pwd
import sys
from pathlib import Path

CACHE_ENV = "MTG_SKILLS_CACHE_DIR"
# The source tree a worker must import (its ``mtg-utils/src``), set by the kit's runner.
SOURCE_ENV = "PROOF_KIT_SOURCE"
# The file ``cache.prepare`` writes into a private cache it made; a worker refuses a
# cache without it.
MARKER = "PROOF-KIT-PRIVATE-CACHE"
# The folders under a cache the kit links card data into (``LINKED``'s folders and
# their parents), each checked like the cache directory itself.
FOLDERS = ("mtgjson", "phase", "phase/card-data", "phase/known-tokens", "card-ir")
# (folder under the cache, file pattern): what ``cache.prepare`` links from the real
# cache (``cache.LINKED`` is this table), and the only symbolic links a private cache may
# hold (each to the real cache's file of its name, where a hard link is impossible)
LINKED = (
    ("mtgjson", "AllPrintings.json"),
    ("mtgjson", "AllPricesToday.json"),
    ("phase/card-data", "*.json"),
    ("phase/known-tokens", "*.toml"),
    ("card-ir", "*.json"),
)


def real_cache_root() -> Path:
    """The user's real cache root as the repo's code finds it, from ``$HOME``
    (``mtg_utils._http.default_cache_root``)."""
    return Path.home() / ".cache" / "mtg-skills"


def account_cache_root() -> Path:
    """The user's real cache root from the password database, whatever ``$HOME`` says."""
    return Path(pwd.getpwuid(os.getuid()).pw_dir) / ".cache" / "mtg-skills"


def real_cache_roots(real: Path | None = None) -> list[Path]:
    """Every place the real cache root is found: ``$HOME``'s, the account's, and
    ``real`` where given; unresolved, duplicates dropped."""
    out: list[Path] = []
    for p in (real_cache_root(), account_cache_root(), *([real] if real else [])):
        if p not in out:
            out.append(p)
    return out


def _within(a: Path, b: Path) -> bool:
    return a == b or b in a.parents


def _id(p: Path) -> tuple[int, int] | None:
    """The device and inode of ``p``, links followed (``None``: nothing there)."""
    try:
        st = os.stat(p)
    except (OSError, ValueError):
        return None
    return st.st_dev, st.st_ino


def _way_up(p: Path) -> list[tuple[tuple[int, int], tuple[str, ...]]]:
    """Each existing folder on ``p``'s way up, its spelling and its resolved path both,
    as (device and inode, the names below it down to ``p``)."""
    out = []
    for spelled in (Path(os.path.abspath(p)), Path(os.path.realpath(p))):
        for q in (spelled, *spelled.parents):
            i = _id(q)
            if i is not None:
                out.append((i, spelled.relative_to(q).parts))
    return out


def _marks(real: Path | None) -> list[tuple[tuple[int, int], tuple[str, ...], Path]]:
    """What a real cache root is recognised by: (device and inode, the names below it
    to the root, the root). An existing root by itself and its ``FOLDERS``; a root not
    made yet by its nearest existing folder and the names still to come."""
    out = []
    for root in real_cache_roots(real):
        r = Path(os.path.realpath(root))
        for q in (r, *r.parents):
            i = _id(q)
            if i is not None:
                out.append((i, r.relative_to(q).parts, root))
                break
        if _id(root) is not None:
            for rel in FOLDERS:
                j = _id(root / rel)
                if j is not None:
                    out.append((j, (), root))
    return out


def real_cache_refusal(
    path: Path, real: Path | None = None, name: str | None = None
) -> str | None:
    """Why ``path`` (made or not) IS, LIES IN or HOLDS a real cache root (``None``: it
    does not): by device and inode, whatever its spelling; checked before anything is
    made at ``path``."""
    name = name or str(path)
    path = Path(path)
    marks = _marks(real)
    for i, below in _way_up(path):
        for mark, tail, root in marks:
            if i == mark and [s.casefold() for s in below[: len(tail)]] == [
                s.casefold() for s in tail
            ]:
                return (
                    f"{name} is (or lies in) the real cache {root} (the same device "
                    "and inode on its way up)"
                )
    here = _id(path)
    resolved = Path(os.path.realpath(path))
    for root in real_cache_roots(real):
        r = Path(os.path.realpath(root))
        if (here is not None and any(i == here for i, _ in _way_up(root))) or _within(
            r, resolved
        ):
            return f"{name} holds the real cache {root}"
        if _within(resolved, r):
            return f"{name} is (or lies in) the real cache {root}"
    return None


def _kit_link(cache: Path, link: Path, real: Path | None) -> bool:
    """``link`` is a link ``cache.prepare`` makes: a ``LINKED`` file in its folder,
    pointing at a real cache root's file of that name."""
    try:
        rel = link.parent.relative_to(cache).as_posix()
    except ValueError:
        return False
    if not any(
        rel == folder and fnmatch.fnmatchcase(link.name, pattern)
        for folder, pattern in LINKED
    ):
        return False
    if not link.is_file():
        return False
    for root in real_cache_roots(real):
        src = root / rel / link.name
        try:
            if src.is_file() and link.samefile(src):
                return True
        except OSError:
            continue
    return False


def symlink_refusal(
    cache: Path, real: Path | None = None, *, everywhere: bool = False
) -> str | None:
    """Why a symbolic link below ``cache`` is not one ``cache.prepare`` makes (``None``:
    none is): in the cache directory and its ``FOLDERS``, or (``everywhere``) in every
    folder below it. Code writing beside the card data would write THROUGH such a
    link."""
    if everywhere:
        found = []
        for d, dirs, files in os.walk(cache):  # links not followed
            found += [Path(d) / n for n in (*dirs, *files)]
    else:
        found = []
        for rel in ("", *FOLDERS):
            folder = cache / rel if rel else cache
            if folder.is_dir() and not folder.is_symlink():
                found += list(folder.iterdir())
    for p in sorted(found):
        if p.is_symlink() and not _kit_link(cache, p, real):
            return (
                f"{p} is a symbolic link the kit did not make: the code would write "
                "through it, wherever it points"
            )
    return None


def folder_refusal(cache: Path, real: Path | None = None) -> str | None:
    """Why ``cache`` or one of its card-data folders is, reaches or holds the real
    cache, or holds a link the kit did not make (``None``: none does). The checks that
    need neither the marker nor the bulk, so ``cache.prepare`` runs them on a cache
    before it makes or fills it."""
    for rel in ("", *FOLDERS):
        folder = cache / rel if rel else cache
        name = f"the cache's {rel}/ {folder}" if rel else f"the cache {folder}"
        if folder.is_symlink():
            return (
                f"{name} is a symbolic link: the code would write through it, "
                "wherever it points"
            )
        why = real_cache_refusal(folder, real, name)
        if why:
            return why
    return symlink_refusal(cache, real)


def refusal(cache_dir: str | None, real: Path | None = None) -> str | None:
    """Why ``cache_dir`` may not be a worker's cache (``None``: it may)."""
    if not cache_dir:
        return f"{CACHE_ENV} is not set: the code would write beside the real card data"
    cache = Path(cache_dir)
    why = folder_refusal(cache, real)
    if why:
        return why
    if not (cache / MARKER).is_file():
        return (
            f"{cache.resolve()} holds no {MARKER} file: only the proof kit's own "
            "private cache (made by cache.prepare) has one"
        )
    bulk = cache.resolve() / "mtgjson" / "AllPrintings.json"
    if not bulk.is_file():
        return (
            f"{bulk} is missing: the bulk loader would fall back to the real cache's "
            "bulk and write beside it"
        )
    if not bulk.is_symlink() and bulk.stat().st_nlink < 2:
        return (
            f"{bulk} is a regular file with no other link: a private cache holds the "
            "card data linked in, so this is somebody's own download placed in it"
        )
    return None


def check() -> None:
    """Exit 2 before any import of ``mtg_utils`` when this worker's cache is unsafe."""
    why = refusal(os.environ.get(CACHE_ENV))
    if why:
        sys.exit(f"REFUSED (proof kit cache safety): {why}")


def check_target(module: object) -> None:
    """Exit 2 when the ``mtg_utils`` imported is not the target tree's."""
    want = os.environ.get(SOURCE_ENV)
    got = Path(str(getattr(module, "__file__", ""))).resolve()
    if not want or not _within(got, Path(want).resolve()):
        sys.exit(f"REFUSED: imported {got}, not the target tree's mtg_utils ({want})")
