"""The count of noncreature removals' inputs file (ADR-0070's amendment "the
count of noncreature removals"; the design
``drafts/design-removal-leftovers-and-tapped-lands.md`` PART A, slice A1):
``data/noncreature_supply.json`` is the output of
``~/mtg/tuner-work/cause-graph/impact/noncreature-supply/noncreature_inputs.py``
over the supply run's own files (re-derived), copied unchanged (its digest
pinned); its cells hold together as the script's known answers say."""

from __future__ import annotations

import hashlib
import json
from importlib.resources import files

import pytest

_TURNS = [str(t) for t in range(1, 21)]
_READ = ("art", "art_cre", "art_incl_cre", "ench", "ench_cre", "ae", "pw", "battle")
_LANDS = ("land", "land_nonbasic")


def _data() -> dict:
    raw = files("mtg_utils").joinpath("data/noncreature_supply.json").read_text()
    return json.loads(raw)


def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/noncreature_supply.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "457afb08bf83ef48a028adb80a848bdd554f6868fae75342785bcc1e246fa8c5"
    )


def test_the_input_says_what_it_is():
    meta = _data()["meta"]
    assert meta["boards"] == {
        "limited": "measured",
        "brawl": "carried",
        "commander": "carried",
    }
    assert set(meta["carry"]) == {"share", "mean", "battle"}
    assert meta["status"] == "re-derived"
    assert "0.319009" in meta["rederived"]
    assert len(meta["sets"]) == 24
    assert meta["turns"] == [1, 20]
    # every source named with its digest: the 24 sets' states, token names
    # and held reading, the run's json and report, the two re-derivations'
    # answers
    assert len(meta["sources"]) == 3 * 24 + 4
    assert all(len(s["sha256"]) == 64 for s in meta["sources"])
    assert not any(line.startswith("MISS") for line in _data()["known_answers"])


def test_the_re_derived_figure():
    """Known answer 1: theirs, at the start of own turn 5, the share with at
    least one nontoken noncreature artifact or enchantment."""
    cell = _data()["supply"]["theirs"]["start"]["5"]
    assert cell["states"] == 16_625_212
    assert cell["share"]["ae"] == pytest.approx(5_303_599 / 16_625_212, abs=1e-12)


@pytest.mark.parametrize("side", ["theirs", "yours"])
@pytest.mark.parametrize("moment", ["start", "end"])
def test_every_turn_holds_every_kind_read(side, moment):
    turns = _data()["supply"][side][moment]
    assert list(turns) == _TURNS
    for cell in turns.values():
        for kind in (*_READ, *_LANDS):
            share = cell["share"][kind]
            assert 0 <= share <= 1
            # at least one is never more than the mean count
            assert share <= cell["mean"][kind] + 1e-12
        # the floor has a share and no count
        assert "floor" in cell["share"]
        assert "floor" not in cell["mean"]
        # tokens apart
        assert "tok_treasure" in cell["tokens"]["share"]
        assert "tok_treasure" not in cell["share"]


def test_the_unions_and_the_aura_split():
    for moments in _data()["supply"].values():
        for turns in moments.values():
            for cell in turns.values():
                share, mean = cell["share"], cell["mean"]
                assert (
                    max(share["art"], share["art_cre"]) - 1e-12
                    <= share["art_incl_cre"]
                    <= share["art"] + share["art_cre"] + 1e-12
                )
                assert mean["art_incl_cre"] == pytest.approx(
                    mean["art"] + mean["art_cre"], abs=1e-12
                )
                assert mean["ench"] == pytest.approx(
                    mean["ench_nt"] + mean["saga"] + mean["aura"], abs=1e-12
                )
                assert mean["aura"] == pytest.approx(
                    mean["aura_rm"] + mean["aura_other"], abs=1e-12
                )


def test_the_held_figure_and_its_single_turn():
    """Known answer 5: theirs, an artifact or enchantment, the start of own
    turn: of the games reaching own turn 3, one exists on SOME own turn from 3
    on in 9,562,075 of 17,005,722; at turn 3 itself in 0.152167."""
    cell = _data()["held"]["cells"]["theirs"]["ae"]["start"]["3"]
    assert cell["games"] == 17_005_722
    assert cell["held"] == pytest.approx(9_562_075 / 17_005_722, abs=1e-12)
    assert cell["first_at"]["3"] == pytest.approx(0.152167, abs=5e-7)


@pytest.mark.parametrize("side", ["theirs", "yours"])
def test_the_held_cells_hold_together(side):
    """Every (kind, moment, c): held is the sum of its first-turn shares, at
    least the single-turn share, and held plus the never shares is one; the
    instant window sees at least the start of turn."""
    kinds = _data()["held"]["cells"][side]
    assert set(kinds) == {"art", "ench", "ae", "pw", "nonbasic", "nlnc", "floor"}
    for moments in kinds.values():
        assert set(moments) == {"start", "instant", "end"}
        for moment, starts in moments.items():
            assert list(starts) == [str(c) for c in range(1, 9)]
            for c, cell in starts.items():
                assert cell["held"] == pytest.approx(sum(cell["first_at"].values()))
                assert cell["held"] >= cell["first_at"][c]
                total = (
                    cell["held"] + cell["never_game_ended"] + cell["never_by_turn_20"]
                )
                assert total == pytest.approx(1.0, abs=1e-9)
                if moment == "instant":
                    assert cell["held"] >= moments["start"][c]["held"] - 1e-12
