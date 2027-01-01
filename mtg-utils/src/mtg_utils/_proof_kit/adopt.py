"""Two dumps of one tree compared byte for byte; an older kit's baselines adopted.

``compare`` is the "same bytes" proof: every dump file of two folders equal once
decompressed (``pool.json``, ``poolx.json``, ``linkvals.jsonl.gz``, ``facts.jsonl.gz``,
``values.jsonl.gz``, ``lanes.json``, ``needs.json.gz``, ``needs-brawl.json.gz``,
``scan.json``), ``scan.txt`` but for its two run-specific lines (its first, which names
the ``mtg_utils`` the run imported, and its ``done <N>s`` line), and the two ``SRCHASH``
stamps equal.

A kit's ``KITHASH`` covers its own files, so moving the scripts changed it, and a
verdict refuses two dumps of different kits. Rather than re-dump every kept baseline
(about 20 minutes each), one proof is enough: ``prove`` compares a full dump of the OLD
kit with a full dump of this kit of the same tree and, when they are equal, records the
pair of (``KITHASH``, ``DATA``) stamps in ``<root>/kit-equivalence.json``. ``adopt``
then copies an old kit's finished baseline into ``<root>/baselines/<its tree>/`` with
this kit's stamps, but only when its (``KITHASH``, ``DATA``) is a recorded pair, its
``MADE`` records every dump file with its sha256 and it holds ``DONE`` and no ``QUICK``.
Its ``dump.duckdb`` is not copied (rebuild it). Where the old folder holds ``COMMIT``,
its name must be the tree of that commit's ``mtg-utils/src`` in the checkout (``git
rev-parse <commit>:mtg-utils/src``), or it is refused. The CLI holds the account's dump
lock around it.

What ``adopt`` assumes: an installed baseline's ``DATA`` never named the bulk (the
installed runner's cache held phase's card-data only, so ``DATA`` hashed that alone),
so ``adopt`` takes the old baseline to have been dumped over the bulk the proof's own
new dump read (the new ``DATA`` it writes names that bulk). It cannot tell a baseline
dumped over another bulk; every kept baseline was dumped after the real bulk of
2026-11-17 was downloaded. The workers' statements are the old
kit's, so the same code over the same card data writes the same bytes; a later change to
a worker changes ``KITHASH`` again, and no record names the new one until a new proof is
made.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path

from mtg_utils._proof_kit.dump import FILES, QUICK_MARK, kithash, sha256_file, stamp
from mtg_utils._proof_kit.workers._kit_guard import real_cache_refusal

COMPARED = (
    "pool.json",
    "poolx.json",
    "linkvals.jsonl.gz",
    "facts.jsonl.gz",
    "values.jsonl.gz",
    "lanes.json",
    "needs.json.gz",
    "needs-brawl.json.gz",
    "scan.json",
)
RECORD = "kit-equivalence.json"
# what an adopted baseline carries over besides its dump files and stamps
CARRIED = ("SRCHASH", "MADE", "DONE", "COMMIT")


def _read(p: Path) -> bytes:
    return gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()


def scan_text_core(data: bytes) -> bytes:
    """``scan.txt`` without its first line and its ``done <N>s`` line."""
    lines = data.split(b"\n")
    return b"\n".join(
        line for i, line in enumerate(lines) if i != 0 and not line.startswith(b"done ")
    )


# what a later kit's dump holds beyond an older kit's, and an older kit's baseline
# lacks: the registry's facts (``workers/facts.py``). ``COMPARED`` names the files both
# kits write, the family values among them since 2027-01-01. The older kit's baseline is
# adopted without them: the verdict says "not compared" for a side that lacks them.
LATER_FACT_KEYS = ("boost", "protection")


def facts_without_later_keys(data: bytes) -> bytes:
    """``facts.jsonl.gz`` (decompressed) with the later kit's registry keys taken off
    every line, in the bytes the older kit's worker wrote."""
    out = []
    for line in data.decode().splitlines():
        row = json.loads(line)
        for k in LATER_FACT_KEYS:
            row.pop(k, None)
        out.append(json.dumps(row, sort_keys=True) + "\n")
    return "".join(out).encode()


def compare(old: Path, new: Path, say=print) -> bool:  # noqa: ANN001
    ok = True

    def line(name: str, x: bytes | None, y: bytes | None) -> None:
        nonlocal ok
        if x is None or y is None:
            ok = False
            say(f"{name}: MISSING in {'old' if x is None else 'new'}")
            return
        same = x == y
        ok = ok and same
        say(
            f"{name}: {'IDENTICAL' if same else 'DIFFERS'} ({len(x):,} vs {len(y):,} "
            f"bytes; sha1 {hashlib.sha1(x).hexdigest()[:12]} vs "
            f"{hashlib.sha1(y).hexdigest()[:12]})"
        )

    for f in COMPARED:
        a, b = old / f, new / f
        x = _read(a) if a.exists() else None
        y = _read(b) if b.exists() else None
        if f == "facts.jsonl.gz" and x is not None and y is not None:
            first = x.split(b"\n", 1)[0]
            if not (first and set(json.loads(first)) & set(LATER_FACT_KEYS)):
                y = facts_without_later_keys(y)
        line(f, x, y)
    a, b = old / "scan.txt", new / "scan.txt"
    line(
        "scan.txt (but its first line and its 'done Ns' line)",
        scan_text_core(a.read_bytes()) if a.exists() else None,
        scan_text_core(b.read_bytes()) if b.exists() else None,
    )
    sa, sb = stamp(old, "SRCHASH"), stamp(new, "SRCHASH")
    line(
        "stamp SRCHASH",
        sa.encode() if sa else None,
        sb.encode() if sb else None,
    )
    say(f"PROOF {'PASSED' if ok else 'FAILED'}: {old} against {new}")
    return ok


def _finished(d: Path) -> str | None:
    """Why ``d`` is not a finished full dump (``None``: it is)."""
    if not (d / "DONE").exists():
        return f"{d} has no DONE"
    if (d / "QUICK").exists() or (stamp(d, "KITHASH") or "").startswith(QUICK_MARK):
        return f"{d} is a quick dump"
    return None


def _records(root: Path) -> list[dict]:
    p = root / RECORD
    return json.loads(p.read_text()) if p.exists() else []


def prove(root: Path, old: Path, new: Path, say=print) -> int:  # noqa: ANN001
    """Compare ``old`` (another kit's full dump) with ``new`` (this kit's, same tree)
    and record the stamp pair on success."""
    why = real_cache_refusal(root, name=f"the work root {root}")
    if why:
        say(f"REFUSED: {why}")
        return 2
    for d in (old, new):
        why = _finished(d)
        if why:
            say(f"REFUSED: {why}")
            return 2
    if stamp(new, "KITHASH") != kithash():
        say(f"REFUSED: {new} was not dumped by this kit (KITHASH {kithash()})")
        return 2
    if not compare(old, new, say):
        return 1
    rec = {
        "old_kithash": stamp(old, "KITHASH"),
        "old_data": stamp(old, "DATA"),
        "new_kithash": stamp(new, "KITHASH"),
        "new_data": stamp(new, "DATA"),
        "srchash": stamp(new, "SRCHASH"),
        "old": str(old.resolve()),
        "new": str(new.resolve()),
        "proved": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    records = [r for r in _records(root) if r != rec] + [rec]
    root.mkdir(parents=True, exist_ok=True)
    (root / RECORD).write_text(json.dumps(records, indent=1) + "\n")
    say(f"recorded in {root / RECORD}: KITHASH {rec['old_kithash']} -> {kithash()}")
    return 0


def _tree_of(repo: Path, commit: str) -> str | None:
    out = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--verify", "--quiet",
         f"{commit}:mtg-utils/src"],
        capture_output=True, text=True, check=False,
    )  # fmt: skip
    return out.stdout.strip() if out.returncode == 0 else None


def adopt(root: Path, old: Path, say=print, repo: Path | None = None) -> int:  # noqa: ANN001
    """Copy ``old`` (another kit's baseline) into ``<root>/baselines/<its name>`` with
    this kit's stamps, where a proof recorded its stamp pair. ``repo``: the checkout
    whose history names the trees of the old folders' ``COMMIT`` stamps."""
    why = real_cache_refusal(root, name=f"the work root {root}")
    if why:
        say(f"REFUSED: {why}")
        return 2
    old = old.resolve()
    why = _finished(old)
    if why:
        say(f"REFUSED: {why}")
        return 2
    commit = stamp(old, "COMMIT")
    if commit is not None:
        tree = _tree_of(repo, commit) if repo is not None else None
        if tree != old.name:
            say(
                f"REFUSED: {old}'s name is not the mtg-utils/src tree of its COMMIT "
                f"{commit} ({tree or 'unknown to the checkout'})"
            )
            return 2
    kh = kithash()
    pair = (stamp(old, "KITHASH"), stamp(old, "DATA"))
    match = [
        r
        for r in _records(root)
        if (r["old_kithash"], r["old_data"]) == pair and r["new_kithash"] == kh
    ]
    if not match:
        say(
            f"REFUSED: no proof in {root / RECORD} maps {old}'s KITHASH and DATA "
            f"{pair} to this kit ({kh}): run `proof-kit adopt --prove <old dump> "
            "<this kit's dump "
            "of the same tree>` first"
        )
        return 2
    made = (old / "MADE").read_text().splitlines() if (old / "MADE").exists() else []
    for f in FILES:
        if (old / f).exists() and f"{f} {sha256_file(old / f)}" not in made:
            say(f"REFUSED: {old / f} is not recorded in MADE with its sha256")
            return 2
    dest = root / "baselines" / old.name
    if dest.exists():
        say(f"REFUSED: {dest} exists")
        return 2
    tmp = dest.with_name(dest.name + ".adopting")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    for f in (*FILES, *CARRIED):
        if (old / f).exists():
            shutil.copy2(old / f, tmp / f)
    for log in old.glob("*.log"):
        shutil.copy2(log, tmp / log.name)
    (tmp / "KITHASH").write_text(kh + "\n")
    (tmp / "DATA").write_text(match[-1]["new_data"] + "\n")
    (tmp / "ADOPTED").write_text(
        f"adopted from {old} (KITHASH {pair[0]}, DATA {pair[1]}) on "
        f"{time.strftime('%Y-%m-%d %H:%M:%S')}; proof: {match[-1]['old']} equals "
        f"{match[-1]['new']}\n"
    )
    tmp.rename(dest)
    say(f"adopted: {dest}")
    return 0
