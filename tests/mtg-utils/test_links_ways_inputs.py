"""The counted inputs of the ways to cast (``data/ways_to_cast.json``): pinned, and read by one module."""

from __future__ import annotations

import ast
import hashlib
from importlib.resources import files
from pathlib import Path

from mtg_utils._analysis.links import ways_inputs

SRC = Path(ways_inputs.__file__).parents[2]
DIGEST = "1d2f68d9e5d29b5c7bc2af310ec1701c5eb5baeea71034b0a3ae9feaf98fb4a3"


def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils.data").joinpath("ways_to_cast.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == DIGEST


def test_the_input_says_what_it_is():
    data = ways_inputs.table()
    meta = data["meta"]
    assert set(meta["tables"]) == set(data) - {"meta"}
    assert all(t["unit"] and t["population"] for t in meta["tables"].values())
    assert meta["written_by"].startswith("impact/ways-to-cast/inputs.py")
    assert "COUNTS ONLY" in meta["statuses"]
    assert meta["boards"]["limited"] == "measured"
    assert all(len(s["sha256"]) == 64 for s in meta["sources"])


def test_one_module_reads_the_file():
    """The ways to cast, the picks among permanents and the discard "unless you pay", one
    reader each: a second one is a second reading of one count."""
    readers = []
    for path in SRC.rglob("*.py"):
        if path.name == "ways_inputs.py":
            continue
        text = path.read_text(encoding="utf-8")
        if "ways_to_cast.json" in text:
            readers.append(path.name)
        if "ways_inputs" not in text:
            continue
        for node in ast.walk(ast.parse(text)):
            names = []
            if isinstance(node, ast.ImportFrom):
                names = [node.module or "", *(a.name for a in node.names)]
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            if any(n.rsplit(".", 1)[-1] == "ways_inputs" for n in names):
                readers.append(path.name)
    assert set(readers) == {"ways.py", "picks.py", "draw_impact.py"}
