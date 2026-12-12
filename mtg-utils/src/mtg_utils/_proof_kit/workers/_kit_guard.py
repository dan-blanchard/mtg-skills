"""The proof kit's safety rule, checked by every worker before it imports ``mtg_utils``.

A worker runs a source tree's code over the whole card pool, and that code writes caches
beside the card data it is given (the bulk loader's index, the signals index, the
write-back sidecars, the phase records). So a worker runs only under the kit's OWN
``MTG_SKILLS_CACHE_DIR``, a private cache the card data is linked into. ``refusal`` says
why a cache directory is not such a cache:

- ``MTG_SKILLS_CACHE_DIR`` unset or empty: the code would use the user's real cache;
- the directory IS the real cache root (``~/.cache/mtg-skills``, the repo's
  ``_http.default_cache_root``; links followed), or lies inside it, or holds it;
- ``<cache>/mtgjson/AllPrintings.json`` missing: ``bulk_loader.default_bulk_path`` would
  then fall back to the real cache's bulk (or ``/tmp``'s) and write beside it;
- that bulk is a regular file with no other link (``st_nlink == 1``, not a symlink): a
  private cache holds the card data only LINKED in, so a sole copy means the directory
  is somebody's own card-data download, which a worker must not write beside.

This file imports nothing from ``mtg_utils`` (a worker's ``mtg_utils`` is the TARGET
tree's, and the target must not decide whether its own run is safe); the kit's
orchestration imports the same functions, so the rule lives here only.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

CACHE_ENV = "MTG_SKILLS_CACHE_DIR"
# The source tree a worker must import (its ``mtg-utils/src``), set by the kit's runner.
SOURCE_ENV = "PROOF_KIT_SOURCE"


def real_cache_root() -> Path:
    """The user's real cache root (``mtg_utils._http.default_cache_root``)."""
    return Path.home() / ".cache" / "mtg-skills"


def _within(a: Path, b: Path) -> bool:
    return a == b or b in a.parents


def refusal(cache_dir: str | None, real: Path | None = None) -> str | None:
    """Why ``cache_dir`` may not be a worker's cache (``None``: it may)."""
    if not cache_dir:
        return f"{CACHE_ENV} is not set: the code would write beside the real card data"
    real = (real or real_cache_root()).resolve()
    cache = Path(cache_dir).resolve()
    if _within(cache, real) or _within(real, cache):
        return f"the cache {cache} is (or holds, or lies in) the real cache {real}"
    bulk = cache / "mtgjson" / "AllPrintings.json"
    if not bulk.is_file():
        return (
            f"{bulk} is missing: the bulk loader would fall back to the real cache's "
            "bulk and write beside it"
        )
    if not bulk.is_symlink() and bulk.stat().st_nlink < 2:
        return (
            f"{bulk} is a regular file with no other link: a private cache holds the "
            "card data linked in, so this is somebody's own card data"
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
