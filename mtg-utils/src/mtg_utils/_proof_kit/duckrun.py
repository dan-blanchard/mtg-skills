"""The command that runs a ``duck/*.py`` script (PEP 723) by ``uv run --script``:
duckdb is not this package's dependency (ADR-0072)."""

from __future__ import annotations

import contextlib
import hashlib
import shutil
import tempfile
from pathlib import Path

from mtg_utils._http import cache_root

DUCK = Path(__file__).resolve().parent / "duck"
NO_UV = "the DuckDB scripts run with `uv run --script`: uv is not on PATH"


def shared(folder: Path) -> Path:
    """``folder``'s scripts at ONE path for every working copy, named by their
    contents: ``uv`` keeps an environment a script PATH, so scripts run from each
    copy's own folder had made 192 of them, 49 GB (2026-12-22)."""
    files = sorted(folder.glob("*.py"))
    sha = hashlib.sha256()
    for f in files:
        sha.update(f.name.encode() + b"\0" + f.read_bytes())
    home = cache_root() / "duck" / sha.hexdigest()[:16]
    if not home.is_dir():
        home.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=home.parent) as made:
            staged = Path(made) / "duck"
            staged.mkdir()
            for f in files:
                shutil.copy2(f, staged / f.name)
            with contextlib.suppress(OSError):  # another process made it first
                staged.rename(home)
    return home


def command(script: str) -> list[str] | None:
    """``None``: uv is not on PATH."""
    uv = shutil.which("uv")
    return None if uv is None else [uv, "run", "--script", str(shared(DUCK) / script)]
