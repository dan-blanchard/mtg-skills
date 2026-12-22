"""The command that runs a ``duck/*.py`` script (PEP 723) by ``uv run --script``:
duckdb is not this package's dependency (ADR-0072)."""

from __future__ import annotations

import shutil
from pathlib import Path

DUCK = Path(__file__).resolve().parent / "duck"
NO_UV = "the DuckDB scripts run with `uv run --script`: uv is not on PATH"


def command(script: str) -> list[str] | None:
    """``None``: uv is not on PATH."""
    uv = shutil.which("uv")
    return None if uv is None else [uv, "run", "--script", str(DUCK / script)]
