"""The played pool as play weights: name -> weight (the probes read this JSON)."""

from __future__ import annotations

import contextlib
import csv
import hashlib
import json
import tempfile
from collections.abc import Generator
from pathlib import Path

from mtg_utils._slice_kit import duckrun, isolation
from mtg_utils._slice_kit.roots import KitError


def weights(pool: Path) -> dict[str, float]:
    """A CSV is read here; a parquet through ``duck/pool_weights.py`` (no duckdb here)."""
    if pool.suffix == ".csv":
        with pool.open(newline="") as fh:
            return {r["name"]: float(r["play_weight"]) for r in csv.DictReader(fh)}
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "weights.json"
        r = duckrun.run("pool_weights.py", [pool, out], capture=True)
        if r.returncode or not out.is_file():
            raise KitError(f"cannot read the played pool {pool}: {r.stderr[-200:]}")
        return json.loads(out.read_text())


def limited_weights(pool: Path) -> dict[str, float]:
    """Limited's pool (JSON lines with ``name`` and ``play_weight``): name -> weight."""
    try:
        rows = [json.loads(x) for x in pool.read_text().splitlines() if x.strip()]
        return {r["name"]: float(r["play_weight"]) for r in rows}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise KitError(f"cannot read the limited pool {pool}: {exc!r}") from None


def digest(played: dict[str, float], limited: dict[str, float] | None) -> str:
    """Eight characters of the pools' content (names and weights)."""
    said = json.dumps(
        [sorted(played.items()), None if limited is None else sorted(limited.items())]
    )
    return hashlib.sha256(said.encode()).hexdigest()[:8]


@contextlib.contextmanager
def weights_file(root: Path, weights: dict[str, float]) -> Generator[Path]:
    """A JSON file of the weights under ``<root>/scratch``, removed after."""
    d = Path(tempfile.mkdtemp(prefix="weights.", dir=isolation.scratch_dir(root)))
    try:
        p = d / "weights.json"
        p.write_text(json.dumps(weights))
        yield p
    finally:
        for f in d.iterdir():
            f.unlink()
        d.rmdir()
