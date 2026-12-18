"""``slice-kit measure twice <script> --sets A,B [--memory 1500MB]``: the determinism check,
run before the full pass.

Runs the measurement script (which must take the scaffold's flags: ``--sets --out
--memory``) twice on the named sets into two fresh temp folders, then compares every
``<name>.<SET>.parquet`` row for row (``EXCEPT ALL`` both ways: the differing-row counts,
by ``duck/twice_cmp.py``) and the merged outputs (``report.txt``, ``*.json``,
``SHA256SUMS``) byte for byte. ``*.stats.json`` (seconds, memory) are not compared. Exit 1
if anything differs. The temp folders are deleted afterwards.
"""

from __future__ import annotations

import glob
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

from mtg_utils._slice_kit import duckrun


def twice(
    script: str,
    sets: str,
    memory: str,
    scratch: Path,
    say: Callable[[str], object] = print,
) -> int:
    scratch.mkdir(parents=True, exist_ok=True)
    dirs = [tempfile.mkdtemp(prefix="twice-", dir=scratch) for _ in range(2)]
    bad = 0
    try:
        for d in dirs:
            r = subprocess.run(
                [
                    sys.executable,
                    os.path.abspath(script),
                    "--sets",
                    sets,
                    "--memory",
                    memory,
                    "--out",
                    d,
                ],
                check=False,
            )
            if r.returncode:
                say(f"script failed in {d} ({r.returncode})")
                return 2
        names = sorted(os.path.basename(f) for f in glob.glob(f"{dirs[0]}/*.parquet"))
        say(f"parquet files: {len(names)}")
        for n in names:
            f1, f2 = (os.path.join(d, n) for d in dirs)
            if not os.path.exists(f2):
                say(f"{n}: missing in run 2")
                bad += 1
                continue
            r = duckrun.run("twice_cmp.py", [f1, f2], capture=True)
            if r.returncode:
                say(f"{n}: the comparison failed: {r.stderr[-200:]}")
                bad += 1
                continue
            c1, d12, d21, ordd = (int(x) for x in r.stdout.split())
            say(
                f"{n}: {c1} rows; differing rows {d12}+{d21}; position mismatches {ordd}"
            )
            bad += d12 + d21 + max(ordd, 0)
        for n in (
            "report.txt",
            "SHA256SUMS",
            *[
                os.path.basename(f)
                for f in glob.glob(f"{dirs[0]}/*.json")
                if not f.endswith(".stats.json")
            ],
        ):
            p1, p2 = (os.path.join(d, n) for d in dirs)
            if not os.path.exists(p1):
                continue
            same = os.path.exists(p2) and Path(p1).read_bytes() == Path(p2).read_bytes()
            say(f"{n}: {'byte-identical' if same else 'DIFFERS'}")
            bad += 0 if same else 1
    finally:
        for d in dirs:
            shutil.rmtree(d, ignore_errors=True)
    say("DETERMINISTIC" if not bad else f"NOT DETERMINISTIC ({bad})")
    return 1 if bad else 0
