"""Run a DuckDB script (``duck/*.py``, PEP 723) the way ``proof-kit duck-*`` does.

duckdb, polars and pyarrow are not this package's dependencies (ADR-0072): a script that
needs them declares them inline and runs by ``uv run --script``. ``command`` is the one
place the interpreter is chosen; a test with duckdb installed points it at its own
interpreter (``OVERRIDE``).
"""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path

from mtg_utils._proof_kit.duckrun import shared
from mtg_utils._slice_kit.roots import KitError

DUCK = Path(__file__).resolve().parent / "duck"
OVERRIDE: list[str] | None = None  # a test's own interpreter, e.g. [sys.executable]


def command(script: str) -> list[str]:
    if OVERRIDE is not None:
        return [*OVERRIDE, str(DUCK / script)]
    uv = shutil.which("uv")
    if uv is None:
        raise KitError(
            "the DuckDB scripts run with `uv run --script`: uv is not on PATH"
        )
    return [uv, "run", "--script", str(shared(DUCK) / script)]


def run(
    script: str, args: Sequence[str | Path], *, capture: bool = False
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [*command(script), *map(str, args)],
        text=True,
        capture_output=capture,
        check=False,
    )
