"""The proof kit's safety rule, checked by every worker before it imports ``mtg_utils``.

A worker runs a source tree's code over the whole card pool, and that code writes caches
beside the card data it is given (the bulk loader's index, the signals index, the
write-back sidecars, the phase records). So a worker runs only under the kit's OWN
``MTG_SKILLS_CACHE_DIR``, a private cache the card data is linked into. ``refusal`` says
why a cache directory is not such a cache:

- ``MTG_SKILLS_CACHE_DIR`` unset or empty: the code would use the user's real cache;
- the directory, or one of the folders the kit links card data into (``FOLDERS``: the
  bulk's ``mtgjson/``, ``phase/``, ``phase/card-data/``, ``phase/known-tokens/``,
  ``card-ir/``), is a symbolic link; or its resolved path is, holds or lies inside the
  user's real cache root (``~/.cache/mtg-skills``, the repo's
  ``_http.default_cache_root``); or it is the same folder (device and inode) as the real
  cache's folder of that name. The real cache root is found twice, from ``$HOME`` and
  from the password database (``real_cache_roots``), so a changed ``HOME`` does not
  hide it;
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
# The folders under a cache the kit links card data into (``cache.LINKED``'s folders and
# their parents), each checked like the cache directory itself.
FOLDERS = ("mtgjson", "phase", "phase/card-data", "phase/known-tokens", "card-ir")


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


def _same_folder(a: Path, b: Path) -> bool:
    try:
        sa, sb = a.stat(), b.stat()
    except OSError:
        return False
    return (sa.st_dev, sa.st_ino) == (sb.st_dev, sb.st_ino)


def folder_refusal(cache: Path, real: Path | None = None) -> str | None:
    """Why ``cache`` or one of its card-data folders is, or reaches, the real cache
    (``None``: none is). The checks that need neither the marker nor the bulk, so
    ``cache.prepare`` runs them on a cache before it makes or fills it."""
    roots = real_cache_roots(real)
    for rel in ("", *FOLDERS):
        folder = cache / rel if rel else cache
        name = f"the cache's {rel}/" if rel else "the cache"
        if folder.is_symlink():
            return (
                f"{name} {folder} is a symbolic link: the code would write through "
                "it, wherever it points"
            )
        if not folder.exists():
            continue
        resolved = folder.resolve()
        for root in roots:
            r = root.resolve()
            if _within(resolved, r) or _within(r, resolved):
                return f"{name} {resolved} is (or holds, or lies in) the real cache {r}"
            twin = root / rel if rel else root
            if _same_folder(folder, twin):
                return (
                    f"{name} {resolved} is the real cache's {twin} (the same device "
                    "and inode)"
                )
    return None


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
