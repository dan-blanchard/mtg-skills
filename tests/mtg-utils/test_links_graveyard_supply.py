"""The arrivals number's inputs file (ADR-0070's amendment "the arrivals number:
the graveyard supply and one-shot reanimation"; the design
``drafts/design-counter-and-arrivals-numbers.md`` B3):
``data/graveyard_supply.json`` is the output of
``~/mtg/tuner-work/cause-graph/impact/graveyard-supply/arrivals_inputs.py`` over
the graveyard-supply run's own files, copied unchanged (its digest pinned): every
value is supply.csv's own column, and three cells read against the run json (its
values rounded to six places, as the run wrote them)."""

from __future__ import annotations

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links.impact import graveyard_supply_input

_SIDES = ("yours", "theirs")
_MOMENTS = ("start", "end")
_TURNS = [str(t) for t in range(1, 21)]
_KINDS = (
    "neither small",
    "neither medium",
    "neither large",
    "flying small",
    "flying medium",
    "flying large",
    "reach",
    "unread",
)


def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/graveyard_supply.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "ec1b992b8afeb982e5618fc74c3e416a4eab814e7ad71e3e9fb9f141938f5ed5"
    )


def test_the_input_says_what_it_is():
    data = graveyard_supply_input()
    meta = data["meta"]
    assert meta["boards"] == {
        "limited": "measured",
        "brawl": "carried",
        "commander": "carried",
    }
    assert meta["statuses"]["share"] == "CARRIED"
    assert meta["statuses"]["avg"] == "STATED, read low"
    assert meta["statuses"]["best"].startswith("INFO, NOT READ")
    assert any(
        "NEITHER A FLOOR NOR A CEILING" in line
        for line in meta["neither_a_floor_nor_a_ceiling"]
    )
    assert meta["fix"]["before"] == 0.468941
    assert meta["fix"]["after"] == 0.468863
    assert meta["fix"]["status"] == "re-derived"
    assert meta["opening_hand"]["value"] == 7
    assert meta["library_size_default"]["commander"] == 99
    assert len(meta["sets"]) == 24
    # every source named with its digest; the csv the design named
    digests = {s["path"].rsplit("/", 1)[-1]: s["sha256"] for s in meta["sources"]}
    assert digests["supply.csv"] == (
        "14d2c12b70ec1a84aaee600c85260453bfcb662f02a67dbc6b021cd4bd7f75ed"
    )
    assert all(len(d) == 64 for d in digests.values())
    # every known answer of the script passed
    assert data["known_answers"]
    assert all(line.startswith("PASS") for line in data["known_answers"])


@pytest.mark.parametrize("side", _SIDES)
@pytest.mark.parametrize("moment", _MOMENTS)
def test_every_cell_holds_what_the_number_reads(side, moment):
    cells = graveyard_supply_input()["supply"][side][moment]
    assert list(cells) == _TURNS
    for cell in cells.values():
        assert 0 <= cell["share"] <= 1
        # the bounded shares never above the share, and never falling
        bounded = [cell["share_le"][str(b)] for b in range(2, 7)]
        assert bounded == sorted(bounded)
        assert bounded[-1] <= cell["share"] + 1e-12
        assert sum(cell["count_dist"]) == pytest.approx(1, abs=1e-9)
        assert 1 - cell["count_dist"][0] == pytest.approx(cell["share"], abs=1e-12)
        assert list(cell["avg"]["kind"]) == list(_KINDS)
        assert cell["nonland_permanent"]["share"] >= cell["share"] - 1e-12


def test_three_cells_against_the_run_json():
    """Three cells of the run's graveyard-supply.json (rounded to six places
    there), read against the file: the re-deriver's figure, an opponent's END
    share, a bound's share and a kind's weight."""
    supply = graveyard_supply_input()["supply"]
    assert round(supply["yours"]["start"]["5"]["share"], 6) == 0.468863
    assert supply["yours"]["start"]["5"]["states"] == 6_492_857
    assert round(supply["theirs"]["end"]["7"]["share"], 6) == 0.848174
    assert round(supply["theirs"]["start"]["10"]["share_le"]["3"], 6) == 0.879328
    neither_medium = supply["yours"]["start"]["5"]["avg"]["kind"]["neither medium"]
    assert round(neither_medium, 6) == 0.242545
    assert round(supply["yours"]["end"]["8"]["refill"]["creature"], 6) == 0.5259
