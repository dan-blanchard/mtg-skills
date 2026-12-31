"""``slice-kit values``: every family's figures for the whole pool, once per commit, cached.

One parquet row per figure (name, oracle_id, board, family, part, unit, side, value,
status, words, play_weight); a family with no figure gets one row carrying its words.
Cached by the tree hash of ``mtg-utils/src``, the kit's own probe AND the card data under
``<root>/values/`` (a kit whose probe writes other rows is another table, and so is one
made before the card data was renewed); a worktree with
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


def cached_path(root: Path, tree_hash: str, kind: str, pools: str, data: str) -> Path:
    """``pools`` is ``pool.digest``: another pool's weights are another table. ``data``
    is ``isolation.card_data``, the card data the probe reads: renewed data too."""
    probe = hashlib.sha256((isolation.PROBES / "values_probe.py").read_bytes())
    name = f"{tree_hash}-{probe.hexdigest()[:8]}-{pools}-{data[:8]}-{kind}.parquet"
    return root / "values" / name


def build(
    root: Path,
    repo: Path,
    src: str,
    *,
    kind: str = "played",
    out: Path | None = None,
    limit: int | None = None,
    pool_file: Path,
    limited_file: Path | None = None,
    say: Callable[[str], object] = print,
    starting: Callable[[], object] | None = None,
) -> Path:
    """The values parquet of ``src`` (a worktree or a commit); built if not cached,
    ``starting`` called before the build."""
    if gitutil.is_worktree(src) and gitutil.dirty(src, "mtg-utils/src"):
        raise KitError(
            f"{src} has uncommitted edits in mtg-utils/src: commit them first (refused)"
        )
    h = gitutil.src_tree_hash(repo, src)
    d = root / "values"
    d.mkdir(parents=True, exist_ok=True)
    played = pool.weights(pool_file)
    limited = None if limited_file is None else pool.limited_weights(limited_file)
    data = isolation.card_data(root, say)
    default = cached_path(root, h, kind, pool.digest(played, limited), data)
    if out is None:
        out = d / "limit.parquet" if limit else default
    out = out.resolve()
    if default.is_file() and not limit:
        say(f"cached: {default}")
        if out != default:
            shutil.copyfile(default, out)
        return out
    if starting is not None:
        starting()
    t0 = time.monotonic()
    tmp = out.with_name(out.name + ".partial.parquet")
    args = ["--out", str(tmp)]
    if kind == "all":
        args.append("--all")
    if limit:
        args += ["--limit", str(limit)]
    with (
        pool.weights_file(root, played) as w,
        pool.weights_file(root, limited or {}) as lw,
    ):
        more = ["--limited", str(lw)] if limited is not None else []
        r = isolation.run_probe(
            root,
            repo,
            src,
            "values_probe.py",
            [*args, "--weights", str(w), *more],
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
