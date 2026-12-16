"""The counterspell number's inputs file (ADR-0070's amendment "the counterspell
number: its inputs and the limited read"; the design
``drafts/design-counter-and-arrivals-numbers.md`` A3): ``data/counterspell_inputs.json``
is the output of
``~/mtg/tuner-work/cause-graph/impact/counterspell-inputs/counter_inputs.py`` over
the counterspell run's own files (after its faces fix), copied unchanged (its
digest pinned); its curves hold together as the script's known answers say."""

from __future__ import annotations

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links.impact import counter_input

_GROUPS = ("HARD", "NARROWED", "SOFT", "MODAL", "PERMANENT")
_TURNS = [str(t) for t in range(1, 22)]


def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/counterspell_inputs.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "051b8752d1945541077e3db7560711e27fa698cfb9280250d74ee49b81142a61"
    )


def test_the_input_says_what_it_is():
    data = counter_input()
    meta = data["meta"]
    assert meta["boards"] == {
        "limited": "measured",
        "brawl": "lifted (stated)",
        "commander": "lifted (stated)",
    }
    assert set(meta["terms"]) == {"measured", "inferred", "stated"}
    assert meta["status"] == "re-derived"
    assert meta["own_floor"]["status"] == "STATED"
    # the review of C1, F: +-0.022 at 95% at the floor, a share of one half
    assert 0.0219 < meta["own_floor"]["sampling_error_95"] < 0.0220
    assert meta["cell_support"]["status"] == "STATED"
    assert len(meta["sets"]) == 24
    # every source named with its digest, the faces-fixed files only
    assert all(len(s["sha256"]) == 64 for s in meta["sources"])
    assert not any("before-faces" in s["path"] for s in meta["sources"])
    assert data["faces_fix"]["status"] == "re-derived"
    assert data["flawed"] == []
    assert not any(line.startswith("MISS") for line in data["known_answers"])


@pytest.mark.parametrize("group", _GROUPS)
def test_each_group_holds_its_two_terms_and_its_curves(group):
    g = counter_input()["groups"][group]
    share = g["stop_share_per_cast"]
    assert set(share["opp_turn"]) == {"measured", "inferred"}
    assert "inferred" in share["own_turn"]
    for curve in (g["pooled"], *g["by_mv"].values(), *g["by_card"].values()):
        assert list(curve["opp_casts"]) == _TURNS
        assert list(curve["own_casts"]) == _TURNS
        # a share of seen copies: never above one in all
        assert sum(curve["opp_casts"].values()) + sum(curve["own_casts"].values()) <= 1


def test_the_run_headline_is_the_pooled_curve_times_the_shares():
    """Known answer 1 of the script, as the number would read it: HARD's
    pooled curve times its two per-cast terms gives the run's headline."""
    g = counter_input()["groups"]["HARD"]
    opp = sum(g["pooled"]["opp_casts"].values())
    own = sum(g["pooled"]["own_casts"].values())
    share = g["stop_share_per_cast"]
    assert opp * share["opp_turn"]["measured"] == pytest.approx(
        g["stops_per_seen_copy"]["measured"], abs=1e-9
    )
    assert opp * share["opp_turn"]["inferred"] + own * share["own_turn"][
        "inferred"
    ] == pytest.approx(g["stops_per_seen_copy"]["inferred"], abs=1e-9)


def test_the_cells_supported_today():
    """The design's A2.1 table, with the faces fix's move of Runescale
    Stormbrood // Chilling Screech's copies from mana value 4 to 2."""
    groups = counter_input()["groups"]
    supported = {
        (g, int(mv))
        for g, entry in groups.items()
        for mv, cell in entry["by_mv"].items()
        if cell["supported"]
    }
    assert supported == {
        ("HARD", 3),
        ("MODAL", 2),
        ("MODAL", 3),
        ("NARROWED", 2),
        ("SOFT", 1),
        ("SOFT", 2),
    }


def test_the_permanent_pool_is_its_flash_trigger_cards():
    """A2.5: the PERMANENT group's measured delivery is a flash permanent whose
    counter goes off as it is cast or enters; its pooled curve is theirs."""
    g = counter_input()["groups"]["PERMANENT"]
    kinds = {name: card["delivery_kind"] for name, card in g["by_card"].items()}
    assert set(kinds.values()) == {"flash_trigger", "later"}
    later = {name for name, kind in kinds.items() if kind == "later"}
    # every card of a later delivery is left out of the pool
    assert later <= set(g["pooled"]["left_out"])
    assert not {n for n, k in kinds.items() if k == "flash_trigger"} & set(
        g["pooled"]["left_out"]
    )
    assert g["stop_share_per_cast"]["own_turn"]["inferred"] == 0
