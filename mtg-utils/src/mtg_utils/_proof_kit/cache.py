"""The private cache every worker (and every scoring run) runs under.

``prepare`` links the user's card data and phase data into it, read only, the way the
installed runner (``terms-1/run.sh``) did, plus the MTGJSON bulk and its price file,
which that runner left out (so its workers loaded the REAL bulk and wrote beside it):
every file is a hard link where the filesystem allows one, else a symbolic link; a file
already present is kept; ``phase/version.txt`` is copied. The code under test then
writes its caches (the loader's index, the phase records, the signals index) beside the
LINKED files, in the private cache. ``refuse`` is the workers' own check
(``workers/_kit_guard.py``) run before anything starts.

``data_stamp`` is the dump's ``DATA`` stamp: the identity of the card data the workers
read, links followed: one line ``<size> <mtime ns> <path under the cache>`` per file
(the bulk, its price file, phase's card-data), sorted, hashed (sha1). It is not the
installed kit's ``DATA`` (that one was ``ls -lL`` lines naming the session's scratch
path, and, the bulk being absent from that cache, covered phase's card-data only), so a
dump of the installed kit and one of this kit never share it: ``proof-kit adopt`` maps
one onto the other only where a proof made the pair (``adopt.py``).
"""

from __future__ import annotations

import errno
import hashlib
import os
import shutil
from pathlib import Path

from mtg_utils._proof_kit.workers._kit_guard import real_cache_root, refusal

# (folder under the cache, file pattern): what the workers read from the real cache
LINKED = (
    ("mtgjson", "AllPrintings.json"),
    ("mtgjson", "AllPricesToday.json"),
    ("phase/card-data", "*.json"),
    ("phase/known-tokens", "*.toml"),
    ("card-ir", "*.json"),
)
DATA_FILES = (
    ("mtgjson", "AllPrintings.json"),
    ("mtgjson", "AllPricesToday.json"),
    ("phase/card-data", "*.json"),
)


class CacheError(Exception):
    """A cache the kit refuses to run under."""


def _link(src: Path, dst: Path) -> None:
    try:
        os.link(src, dst)
    except OSError as exc:
        if exc.errno not in (errno.EXDEV, errno.EPERM, errno.EMLINK):
            raise
        dst.symlink_to(src)


def prepare(cache: Path, real: Path | None = None) -> tuple[list[str], list[str]]:
    """Link the real card data into ``cache``. Returns the files newly linked, and the
    files kept that are no longer the real cache's current file (a new download: the kit
    keeps the data it has, which ``DATA`` names; remove the file to take the new)."""
    real = real or real_cache_root()
    made, stale = [], []
    for folder, pattern in LINKED:
        (cache / folder).mkdir(parents=True, exist_ok=True)
        for src in sorted((real / folder).glob(pattern)):
            dst = cache / folder / src.name
            if not src.is_file():
                continue
            if dst.exists() or dst.is_symlink():
                if dst.exists() and not dst.samefile(src):
                    stale.append(f"{folder}/{src.name}")
                continue
            _link(src, dst)
            made.append(f"{folder}/{src.name}")
    version = real / "phase" / "version.txt"
    if version.is_file() and not (cache / "phase" / "version.txt").exists():
        shutil.copy(version, cache / "phase" / "version.txt")
    return made, stale


def refuse(cache: Path, real: Path | None = None) -> None:
    why = refusal(str(cache), real)
    if why:
        raise CacheError(f"REFUSED (proof kit cache safety): {why}")


def data_stamp(cache: Path) -> str:
    lines = []
    for folder, pattern in DATA_FILES:
        for p in sorted((cache / folder).glob(pattern)):
            st = p.stat()  # links followed
            lines.append(f"{st.st_size} {st.st_mtime_ns} {folder}/{p.name}\n")
    return hashlib.sha1("".join(lines).encode()).hexdigest()
