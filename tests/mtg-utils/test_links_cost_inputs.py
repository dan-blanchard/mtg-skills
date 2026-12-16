"""The cost-change number's own-cast inputs (ADR-0070's amendment "the cost-change
number reads your own casts as measured"): ``data/own_cast_rates.json`` is the output
of ``~/mtg/tuner-work/cause-graph/impact/own-cast-rates/cost_inputs.py`` over the
own-cast-rates run's own files, copied unchanged (its digest pinned), and holds the
run's re-derived known answer and its identities."""

from __future__ import annotations

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links.cost_impact import own_cast_rates_input

_SIDES = ("yours", "theirs")
_WHOSE = ("own", "other")


def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/own_cast_rates.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "300fcb6a65032323857da31a6790b7b607c126c3fca2980a594df7f5161c4d32"
    )


def test_the_input_says_what_it_is():
    meta = own_cast_rates_input()["meta"]
    assert meta["boards"] == {
        "limited": "measured",
        "brawl": "carried",
        "commander": "carried",
    }
    assert meta["turns"] == [1, 20]
    assert meta["saves"] == [1, 2, 3, 4]
    assert len(meta["sets"]) == 25
    assert "STX" not in meta["sets"]
    assert all(len(s["sha256"]) == 64 for s in meta["sources"])
    assert any("arrival" in line for line in meta["readme"])


def test_the_re_derived_figure_is_held():
    # the re-derivation: equal, 0.597104 = 10,071,839 of 16,867,816
    known = own_cast_rates_input()["meta"]["known_answers"]["figure"]
    assert known["mean"] == pytest.approx(0.597104, abs=5e-7)
    assert (known["casts"], known["turns"]) == (10_071_839, 16_867_816)
    data = own_cast_rates_input()
    creature = data["yours"]["own"]["creature"]
    # the figure's own kind, creature with generic >= 1, is save1 of creature
    assert creature["save"]["1"][4] == pytest.approx(known["mean"], abs=5e-7)


@pytest.mark.parametrize("side", _SIDES)
@pytest.mark.parametrize("whose", _WHOSE)
def test_the_kinds_add_up(side, whose):
    rows = own_cast_rates_input()[side][whose]
    for t in range(20):
        whole = rows["all"]["mean"][t]
        parts = rows["creature"]["mean"][t] + rows["noncreature"]["mean"][t]
        assert parts == pytest.approx(whole, abs=2e-6)
        spells = rows["instant"]["mean"][t] + rows["sorcery"]["mean"][t]
        assert spells == pytest.approx(rows["instant_sorcery"]["mean"][t], abs=2e-6)
        saves = [rows["all"]["save"][str(a)][t] for a in (1, 2, 3, 4)]
        assert saves == sorted(saves)


def test_the_colour_stand_in_is_every_colour():
    colour = own_cast_rates_input()["colour"]
    assert sorted(colour) == sorted("WUBRG")
    assert all(len(series) == 20 for series in colour.values())


def test_the_play_and_draw_splits_pool_to_the_whole():
    """Each split is the USER on the play or the draw; weighted by the user's own
    turns on the play, YOURS' own turns pool back to the file's whole row."""
    data = own_cast_rates_input()
    share = data["meta"]["play_share"]
    rows = data["yours"]["own"]["all"]
    for t in range(20):
        pooled = (
            share[t] * rows["play"]["mean"][t]
            + (1 - share[t]) * rows["draw"]["mean"][t]
        )
        assert pooled == pytest.approx(rows["mean"][t], abs=2e-6)
    # on the draw the opponent's turn 1 comes before the user's first turn: the
    # user casts nothing on it (the turn check)
    assert data["yours"]["other"]["all"]["draw"]["mean"][0] < 1e-5
    assert data["yours"]["other"]["all"]["play"]["mean"][0] > 1e-3
