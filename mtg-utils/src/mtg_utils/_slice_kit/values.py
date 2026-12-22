"""``slice-kit values``: every family's figures for the whole pool, once per commit, cached.

One parquet row per figure (name, oracle_id, board, family, part, unit, side, value,
status, words, play_weight); a family with no figure gets one row carrying its words.
Cached by the tree hash of ``mtg-utils/src`` AND the kit's own probe under
``<root>/values/`` (a kit whose probe writes other rows is another table); a worktree with
uncommitted edits in ``mtg-utils/src`` is refused. The probe runs the TARGET tree's code
in the kit's isolation (``isolation.run_probe``); packing to parquet is a DuckDB script.
"""

from __future__ import annotations

import hashlib
import re
import shutil
import time
from collections.abc import Callable
from pathlib import Path

from mtg_utils._slice_kit import duckrun, gitutil, isolation, pool
from mtg_utils._slice_kit.roots import KitError

PROGRESS = re.compile(r"^  [0-9]*/")


def cached_path(root: Path, tree_hash: str, kind: str) -> Path:
    probe = hashlib.sha256((isolation.PROBES / "values_probe.py").read_bytes())
    return root / "values" / f"{tree_hash}-{probe.hexdigest()[:8]}-{kind}.parquet"


def build(
    root: Path,
    repo: Path,
    src: str,
    *,
    kind: str = "played",
    out: Path | None = None,
    limit: int | None = None,
    pool_file: Path,
    say: Callable[[str], object] = print,
) -> Path:
    """The values parquet of ``src`` (a worktree or a commit); built if not cached."""
    if gitutil.is_worktree(src) and gitutil.dirty(src, "mtg-utils/src"):
        raise KitError(
            f"{src} has uncommitted edits in mtg-utils/src: commit them first (refused)"
        )
    h = gitutil.src_tree_hash(repo, src)
    d = root / "values"
    d.mkdir(parents=True, exist_ok=True)
    default = cached_path(root, h, kind)
    if out is None:
        out = d / "limit.parquet" if limit else default
    out = out.resolve()
    if default.is_file() and not limit:
        say(f"cached: {default}")
        if out != default:
            shutil.copyfile(default, out)
        return out
    t0 = time.monotonic()
    tmp = out.with_name(out.name + ".partial.parquet")
    args = ["--out", str(tmp)]
    if kind == "all":
        args.append("--all")
    if limit:
        args += ["--limit", str(limit)]
    with pool.weights_file(root, pool_file) as w:
        r = isolation.run_probe(
            root,
            repo,
            src,
            "values_probe.py",
            [*args, "--weights", str(w)],
            capture=True,
        )
    for line in (r.stdout + r.stderr).splitlines():
        if not PROGRESS.match(line):
            say(line)
    tsv = tmp.with_suffix(".tsv.gz")
    if not tsv.is_file():
        raise KitError("failed")
    packed = duckrun.run("values_pack.py", [tsv, out])
    if packed.returncode:
        raise KitError("failed")
    tsv.unlink()
    errors = tmp.with_suffix(".errors.txt")
    if errors.is_file():
        shutil.move(errors, out.with_suffix(".errors.txt"))
    say(f"wrote {out} in {int(time.monotonic() - t0)}s")
    return out
