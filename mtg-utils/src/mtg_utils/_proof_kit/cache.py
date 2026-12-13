"""The private cache every worker (and every scoring run) runs under.

``prepare`` links the user's card data and phase data into it, read only, the way the
installed runner (``terms-1/run.sh``) did, plus the MTGJSON bulk and its price file,
which that runner left out (so its workers loaded the REAL bulk and wrote beside it):
every file is a hard link where the filesystem allows one, else a symbolic link; a file
already present is kept; ``phase/version.txt`` is copied. The code under test then
writes its caches (the loader's index, the phase records, the signals index) beside the
LINKED files, in the private cache. ``refuse`` is the workers' own check
(``workers/_kit_guard.py``) run before anything starts.

``prepare`` refuses a cache whose directory or card-data folders are, reach or hold the
real cache, recognised by device and inode whatever the spelling, a changed ``HOME``
included (``_kit_guard.folder_refusal`` and ``real_cache_refusal``), or that holds ANY
symbolic link below it but the ``LINKED`` files' own (``_kit_guard.symlink_refusal``,
every folder walked), all BEFORE it makes a folder, a marker or a link; and writes
``MARKER`` (``PROOF-KIT-PRIVATE-CACHE``) into the cache it made; a worker refuses a
cache without it. It refuses to put the marker into a folder that already holds card
data it did not link itself (a file that is not the real cache's file: somebody's own
download). ``mark`` is the same without linking anything (an existing scoring cache,
used as it is).

``phase_refusal`` is the no-download rule: before any worker starts, the private cache
must hold phase's card-data for the TARGET tree's ``PHASE_TAG`` (read from the target's
``_phase.py`` by parsing, never by importing), and its known-tokens file, or the target
must ship its committed fallback for that file (``mtg_utils/data/
known_tokens_fallback.toml``, which the target's code reads when the file is absent).
The workers also run with the network closed to them (``NO_NETWORK``), so the target's
``ensure_known_tokens`` fails at once and takes that fallback, as every dump so far did.

``data_stamp`` is the dump's ``DATA`` stamp: the identity of the card data the workers
read, links followed: one line ``<size> <mtime ns> <path under the cache>`` per file
(the bulk, its price file, phase's card-data), sorted, hashed (sha1). It is not the
installed kit's ``DATA`` (that one was ``ls -lL`` lines naming the session's scratch
path, and, the bulk being absent from that cache, covered phase's card-data only), so a
dump of the installed kit and one of this kit never share it: ``proof-kit adopt`` maps
one onto the other only where a proof made the pair (``adopt.py``).
"""

from __future__ import annotations

import ast
import errno
import hashlib
import os
import shutil
import time
from pathlib import Path

from mtg_utils._proof_kit.workers._kit_guard import (
    LINKED,
    MARKER,
    folder_refusal,
    real_cache_root,
    refusal,
    symlink_refusal,
)

# LINKED (the guard's table, (folder under the cache, file pattern)): what the workers
# read from the real cache, and the only links a private cache may hold. It and
# NO_NETWORK (below) can change a dump's bytes and are in neither KITHASH nor DATA: a
# change to either needs a new same-bytes proof (docs/proof-kit.md).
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


def _foreign(cache: Path, real: Path) -> list[str]:
    """The card-data files in ``cache`` that are not the real cache's file of that name
    (what ``prepare`` did not link itself)."""
    out = []
    for folder, pattern in LINKED:
        for p in sorted((cache / folder).glob(pattern)):
            src = real / folder / p.name
            if not (p.exists() and src.is_file() and p.samefile(src)):
                out.append(f"{folder}/{p.name}")
    return out


def mark(cache: Path, real: Path | None = None) -> None:
    """Refuse ``cache`` if its folders reach the real cache; else, where it holds no
    marker yet, refuse it if it holds card data the kit did not link, and write the
    marker."""
    why = folder_refusal(cache, real) or symlink_refusal(cache, real, everywhere=True)
    if why:
        raise CacheError(f"REFUSED (proof kit cache safety): {why}")
    if (cache / MARKER).is_file():
        return
    foreign = _foreign(cache, real or real_cache_root())
    if foreign:
        raise CacheError(
            f"REFUSED (proof kit cache safety): {cache} holds card data the kit did "
            f"not link from the real cache ({', '.join(foreign[:4])}): it is no cache "
            f"the kit made, and gets no {MARKER}"
        )
    cache.mkdir(parents=True, exist_ok=True)
    (cache / MARKER).write_text(
        "the proof kit's private cache (mtg_utils._proof_kit.cache.prepare), marked "
        f"{time.strftime('%Y-%m-%d %H:%M:%S')}: never copy this file elsewhere\n"
    )


def prepare(cache: Path, real: Path | None = None) -> tuple[list[str], list[str]]:
    """Link the real card data into ``cache`` and mark it (``mark``'s refusals first).
    Returns the files newly linked, and the files kept that are no longer the real
    cache's current file (a new download: the kit keeps the data it has, which ``DATA``
    names; remove the file to take the new)."""
    mark(cache, real)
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


# The environment every worker runs with: a proxy no connection reaches (the discard
# port of this machine), so nothing a target's code asks of the network is fetched.
# It decides which known-tokens file a worker reads (the fallback), so it can change a
# dump's bytes, and it is in neither KITHASH nor DATA: a change to it needs a new
# same-bytes proof.
NO_NETWORK = {
    **dict.fromkeys(
        ("http_proxy", "https_proxy", "all_proxy", "HTTP_PROXY", "HTTPS_PROXY"),
        "http://127.0.0.1:9",
    ),
    "ALL_PROXY": "http://127.0.0.1:9",
    "no_proxy": "",
    "NO_PROXY": "",
}
KNOWN_TOKENS_FALLBACK = "mtg_utils/data/known_tokens_fallback.toml"


def phase_tag(source: Path) -> str | None:
    """The target tree's ``PHASE_TAG``, read from its ``_phase.py`` by parsing."""
    p = source / "mtg-utils" / "src" / "mtg_utils" / "_phase.py"
    try:
        tree = ast.parse(p.read_text())
    except (OSError, SyntaxError, ValueError):
        return None
    for node in tree.body:
        target = value = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target, value = node.targets[0], node.value
        elif isinstance(node, ast.AnnAssign):
            target, value = node.target, node.value
        if (
            isinstance(target, ast.Name)
            and target.id == "PHASE_TAG"
            and isinstance(value, ast.Constant)
            and isinstance(value.value, str)
        ):
            return value.value
    return None


def phase_refusal(cache: Path, source: Path) -> tuple[str | None, list[str]]:
    """(why a dump of ``source`` would download phase data into ``cache``, notes)."""
    tag = phase_tag(source)
    if tag is None:
        why = (
            f"cannot read PHASE_TAG from {source}/mtg-utils/src/mtg_utils/_phase.py: "
            "the phase data a dump needs is unknown"
        )
        return why, []
    card_data = cache / "phase" / "card-data" / f"card-data-{tag}.json"
    if not card_data.is_file():
        why = (
            f"{card_data} is missing: the target's code would download phase's "
            f"card-data for {tag} (a dump never downloads; fetch it into the real "
            "cache yourself, then run again)"
        )
        return why, []
    tokens = cache / "phase" / "known-tokens" / f"known-tokens-{tag}.toml"
    if tokens.is_file():
        return None, []
    if not (source / "mtg-utils" / "src" / KNOWN_TOKENS_FALLBACK).is_file():
        why = (
            f"{tokens} is missing and the target ships no {KNOWN_TOKENS_FALLBACK}: "
            "its code would download it (a dump never downloads)"
        )
        return why, []
    note = (
        f"NOTE: {tokens} is missing: with the network closed to the workers, the "
        f"target's code reads its committed {KNOWN_TOKENS_FALLBACK} (as every dump "
        "without that file does)"
    )
    return None, [note]
