"""The arrival-turn attack's inputs file (ADR-0070's amendment "haste reads its
measured arrival rates"; body slice 4b): ``data/haste_arrival.json`` is the
output of ``~/mtg/tuner-work/cause-graph/impact/haste-arrival-attack/
haste_inputs.py`` over that run's own files, copied unchanged (its digest
pinned); every cell the number reads is its own measured cell or, where the run
calls it thin, its kind's row pooled over the bands; the known answers hold."""

from __future__ import annotations

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links.body_presence import (
    arrival_band,
    arrival_cell,
    haste_arrival_input,
)

_KINDS = (
    "neither small",
    "neither medium",
    "neither large",
    "flying small",
    "flying medium",
    "flying large",
    "reach",
)
_MEASURED = "measured"


def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/haste_arrival.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "c2c03064d3c08a59a10ffb00d61e570025c11441ecb8db557c0ae2a8cfdfc057"
    )


def test_the_input_says_what_it_is():
    data = haste_arrival_input()
    assert data["boards"] == {
        "limited": "measured",
        "brawl": "carried",
        "commander": "carried",
    }
    assert set(_KINDS) <= set(data["arrival"])
    assert list(data["bands"]) == ["1-3", "10+", "4-6", "7-9"]
    assert all(len(digest) == 64 for digest in data["sources"].values())
    assert any("selection" in line for line in data["README"])


def test_the_re_derived_figure_is_its_cell():
    """The blind re-derivation (impact/rederive-haste-arrival/answer.txt):
    945,592 of 1,112,046 neither-small casts on own turns 1 to 3, 0.850317."""
    known = haste_arrival_input()["known_answers"]["rederived"]
    cell = arrival_cell("neither small", 2)
    assert (cell["n_attacked"], cell["n_exact"]) == (945592, 1112046)
    assert (known["attacked"], known["exact"]) == (945592, 1112046)
    assert 0.8503165 < cell["attack"] < 0.8503175
    assert cell["read"]["attack"] == cell["attack"]


def test_the_pooled_arrival_row_is_the_reports():
    """The report's pooled arrival row: A 0.6806, B 0.1507 over 5,022,831 casts."""
    pooled = haste_arrival_input()["known_answers"]["pooled_arrival"]
    assert 0.68055 < pooled["attack"] < 0.68065
    assert 0.15065 < pooled["blocked"] < 0.15075
    assert pooled["n_exact"] == 5022831


@pytest.mark.parametrize(
    ("turn", "band"),
    [(1, "1-3"), (3, "1-3"), (4, "4-6"), (9, "7-9"), (10, "10+"), (19, "10+")],
)
def test_a_turn_reads_its_band(turn, band):
    assert arrival_band(turn) == band


def test_a_cell_reads_its_own_measured_value_or_its_kind_pooled():
    """A cell the run measured reads itself; one it calls thin (or bias-marked)
    reads its kind's row pooled over the bands: flying medium and reach on
    turns 1 to 3."""
    data = haste_arrival_input()
    pooled = []
    for kind in _KINDS:
        for band, cell in data["arrival"][kind].items():
            read = cell["read"]
            for part, word, status in (
                ("attack", "from_A", cell["status_A"]),
                ("blocked", "from_B", cell["status_B"]),
            ):
                own = status == _MEASURED and not cell["bias_marked"]
                source = cell if own else data["kind_pooled"][kind]
                assert read[word] == ("own" if own else f"kind pooled: {kind}")
                assert read[part] == source[part]
                if not own:
                    pooled.append((kind, band, part))
    assert sorted(pooled) == [
        ("flying medium", "1-3", "attack"),
        ("reach", "1-3", "attack"),
        ("reach", "1-3", "blocked"),
    ]
