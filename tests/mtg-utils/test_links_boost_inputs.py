"""The boost number's inputs file (``data/boost_inputs.json``): written by
``~/mtg/tuner-work/cause-graph/impact/boost-number-b1/boost_inputs.py`` from the
creature-mix run (M-B0, re-derived and equal), each source named with its sha256;
its digest pinned, its re-derived figures read back from the copied cells."""

from __future__ import annotations

import hashlib
import json
from importlib.resources import files

import pytest

_PATH = files("mtg_utils").joinpath("data/boost_inputs.json")


def _data() -> dict:
    return json.loads(_PATH.read_text(encoding="utf-8"))


def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = _PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "2dfe056c4d5fd791f77830b059412fa169b8a8493ee6d4cc749a915d1a7b57a6"
    )


def test_the_input_says_what_it_is():
    meta = _data()["meta"]
    assert meta["boards"] == {
        "limited": "measured",
        "brawl": "carried",
        "commander": "carried",
    }
    names = {s["name"] for s in meta["sources"]}
    assert {"mix", "types", "body", "links", "script"} <= names
    assert all(len(s["sha256"]) == 64 for s in meta["sources"])
    assert any("PRINTED" in c for c in meta["caveats"])


def test_the_re_derived_figures_read_back_from_the_copied_cells():
    data = _data()
    assert all(v["pass"] for v in data["known_answers"].values())
    # MIX_5(P+T = 4, neither), yours: 3,282,382 / 14,899,570
    assert data["mix"]["entry"]["5"]["neither"]["4"] == pytest.approx(
        3_282_382 / 14_899_570, abs=5e-7
    )
    # P(N = 0) at the end of own turn 5: 361,025 / 6,366,236
    assert 1 - data["count"]["5"]["p_at_least_1"] == pytest.approx(
        361_025 / 6_366_236, abs=5e-7
    )


@pytest.mark.parametrize("weight", ["entry", "board"])
def test_every_mix_cell_is_a_whole(weight):
    for turn, cell in _data()["mix"][weight].items():
        total = (
            sum(cell["flying"].values())
            + sum(cell["neither"].values())
            + cell["reach"]
            + cell["unread"]
        )
        assert total == pytest.approx(1, abs=1e-5), turn


def test_a_thin_type_reads_nothing():
    cells = _data()["narrow"]["type"]
    # a type whose own printed creatures are under the floor at every turn
    assert any(all(c is None for c in by_turn.values()) for by_turn in cells.values())
    # and a clearing one carries its share and its own mix
    elf = cells["Elf"]["5"]
    assert 0 < elf["share"] < 1
    assert set(elf["mix"]) == {"flying", "neither", "reach", "unread"}
