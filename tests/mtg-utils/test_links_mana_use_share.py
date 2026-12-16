"""The use share of extra mana (ADR-0070's amendment "mana that had a use: rocks, mana
creatures and lands put onto the battlefield"; the design
``drafts/design-mana-that-had-a-use.md`` section 6.1): ``data/mana_use_share.json`` is
the output of ``~/mtg/tuner-work/cause-graph/impact/mana-use-share/mana_inputs.py``
over the use-share run's own files, copied unchanged (its digest pinned); its cells
hold together as the script's known answers say."""

from __future__ import annotations

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links.impact import mana_use_input
from mtg_utils.card_classify import tapped_land_price

_TURNS = [str(t) for t in range(1, 21)]
_KS = ("1", "2", "3+")


def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/mana_use_share.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "575e6874b86ed8616ca265d123e62504762755a4655f4f9fad2f530099d37063"
    )


def test_the_input_says_what_it_is():
    meta = mana_use_input()["meta"]
    assert meta["boards"] == {
        "limited": "measured",
        "brawl": "carried",
        "commander": "carried",
    }
    assert meta["status"] == "re-derived"
    assert meta["rederivation"]["after"] == 0.424836
    assert len(meta["sets"]) == 26
    # every source named with its digest; the out-rule fix's files, never the before's
    assert all(len(s["sha256"]) == 64 for s in meta["sources"])
    assert not any("before" in s["path"] for s in meta["sources"])
    assert set(meta["edges"]) == {
        "turn_1_k_2_or_more",
        "turns_11_20",
        "past_turn_20",
        "j_4_or_more",
    }
    known = mana_use_input()["known_answers"]
    assert len(known) == 5
    assert all(line.startswith("PASS") for line in known)


def test_the_reconciled_figure():
    """Known answer 1: share_1(5, 1), re-derived blind and reconciled exactly."""
    cell = mana_use_input()["share"]["5"]["1"]
    assert cell["shares"] == [0.424836]
    assert cell["turns"] == 1935655


def test_the_seam_meets_the_tapped_land_price():
    """Known answer 4: the two files meet at k = 0 (use(4) 0.612784)."""
    seam = mana_use_input()["info"]["seam"]
    assert seam["use_4"] == 0.612784
    assert tapped_land_price()["price"]["use"]["4"] == pytest.approx(
        seam["use_4"], abs=1e-9
    )


@pytest.mark.parametrize("turn", _TURNS)
def test_every_cell_falls_with_j_and_is_a_share(turn):
    """Known answer 2 (the run's 5): share_0 >= share_1 >= ... >= share_k, in [0, 1];
    turn 1 holds no cell at k of 2 or more."""
    cells = mana_use_input()["share"][turn]
    assert set(cells) == ({"1"} if turn == "1" else set(_KS))
    for k, cell in cells.items():
        chain = [cell["share_0"], *cell["shares"]]
        assert len(cell["shares"]) == (3 if k == "3+" else int(k))
        assert all(0 <= v <= 1 for v in chain)
        assert chain == sorted(chain, reverse=True)
