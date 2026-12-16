"""The use share of extra mana (ADR-0070's amendment "mana that had a use: rocks, mana
creatures and lands put onto the battlefield"; the design
``drafts/design-mana-that-had-a-use.md`` section 6.1): ``data/mana_use_share.json`` is
the output of ``~/mtg/tuner-work/cause-graph/impact/mana-use-share/mana_inputs.py``
over the use-share run's own files, copied unchanged (its digest pinned); its cells
hold together as the script's known answers say. Slice M2's block (``tokens_and_rituals``,
ADR-0070's amendment "mana that had a use: tokens and rituals") is added by
``~/mtg/tuner-work/cause-graph/impact/mana-with-a-use-m2/mana_m2_inputs.py`` from the
same run's files, every key M1 wrote kept byte for byte; the rituals' nets (G202) by
``mana-with-a-use-m2/fix-round/mana_m2_nets.py`` from the run's per-set ritual tables,
every key M2 wrote kept byte for byte."""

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
        "e17c77877ee09c145ea18505a4b3b31a13b48bcf9d448c914b1dd1de08337b3f"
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


def test_the_ritual_shares_are_pooled_to_two_thousand_turns():
    """The owner's decision 21 (2026-12-16, MIDDAY): a ritual reads its measured
    share, pooled over adjacent turns to 2,000 turns, marked "measured, pooled over
    turns"; each cell's share is its window's spent turns over its turns."""
    block = mana_use_input()["tokens_and_rituals"]
    assert all(line.startswith("PASS") for line in block["meta"]["known_answers"])
    assert len(block["meta"]["known_answers"]) == 4
    cells = block["rituals"]["cells"]
    assert set(cells) == set(_TURNS)
    for cell in cells.values():
        assert cell["turns"] >= 2000
        assert cell["status"] == "measured, pooled over turns"
        assert cell["share"] == pytest.approx(cell["spent"] / cell["turns"], abs=1e-6)
        lo, hi = cell["pooled_over"]
        assert lo <= hi
    # own turn 4's 636 turns, pooled with turns 5 to 7 (rituals.csv's k = 0 rows)
    assert cells["4"] == {
        "share": 0.942638,
        "turns": 2214,
        "spent": 2087,
        "own_turns": 636,
        "pooled_over": [4, 7],
        "status": "measured, pooled over turns",
    }


def test_the_ritual_share_was_measured_on_rituals_of_net_two():
    """G202: of the 3,447 k = 0 ritual turns 3,318 are net 2 (net 1: 58, net 3: 34,
    two rituals' net 4: 37): a ritual's net reads the share up to the net with the
    most turns, the rest is unmeasured."""
    rituals = mana_use_input()["tokens_and_rituals"]["rituals"]
    assert rituals["nets"] == {"1": 58, "2": 3318, "3": 34, "4": 37}
    assert rituals["read_to_net"] == 2
    assert len(rituals["nets_sources"]) == 26
    assert all(len(s["sha256"]) == 64 for s in rituals["nets_sources"])
