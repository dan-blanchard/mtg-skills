"""The tuner's fixing pass (ADR-0071): a deck past the colour-screw line gets
fixing land swaps on its own; under the line it is left alone. Real cards via
the testkit (ADR-0056); prices are per-printing facts, overlaid."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.colour_screw import FIXING_LINE
from mtg_utils._tuner import TuneParams, mana_base, tune
from mtg_utils.hydrated_deck import HydratedDeck

_SPELLS = (
    "Counterspell",
    "Doom Blade",
    "Swords to Plowshares",
    "Gray Merchant of Asphodel",
    "Wrath of God",
    "Esper Charm",
    "Opt",
    "Divination",
    "Duress",
    "Day of Judgment",
    "Mortify",
    "Cryptic Command",
)
for _n in (
    "Raffine, Scheming Seer",
    "Plains",
    "Island",
    "Swamp",
    "Watery Grave",
    "Hallowed Fountain",
    "Godless Shrine",
    "Counterspell",
    "Doom Blade",
    "Swords to Plowshares",
    "Gray Merchant of Asphodel",
    "Wrath of God",
    "Esper Charm",
    "Opt",
    "Divination",
    "Duress",
    "Day of Judgment",
    "Mortify",
    "Cryptic Command",
):
    testkit.test_card_ir(_n)
_NAMES = (
    "Raffine, Scheming Seer",
    "Plains",
    "Island",
    "Swamp",
    "Watery Grave",
    "Hallowed Fountain",
    "Godless Shrine",
    *_SPELLS,
)
_INDEX = {n: testkit.test_card(n) for n in _NAMES}


def _priced(name: str, usd: str) -> dict:
    return {**testkit.test_card(name), "prices": {"usd": usd}}


_DUALS = [
    _priced("Watery Grave", "1.00"),
    _priced("Hallowed Fountain", "1.00"),
    _priced("Godless Shrine", "1.00"),
]
_BASICS = [testkit.test_card(n) for n in ("Plains", "Island", "Swamp")]


def _search(lands):
    def search(**kw):
        return list(lands) if kw.get("card_type") == "Land" else []

    return search


def _esper(basics: int, extra: tuple[tuple[str, int], ...] = ()) -> HydratedDeck:
    """Raffine's deck on basics alone: ``basics`` of each of its three colours
    and twelve spells (under-sized: the measure reads the cards it has)."""
    cards = [
        *({"name": b, "quantity": basics} for b in ("Plains", "Island", "Swamp")),
        *({"name": s, "quantity": 1} for s in _SPELLS),
        *({"name": n, "quantity": q} for n, q in extra),
    ]
    deck = {
        "format": "commander",
        "deck_size": 100,
        "commanders": [{"name": "Raffine, Scheming Seer", "quantity": 1}],
        "cards": cards,
    }
    return HydratedDeck.from_parsed(deck, by_name=_INDEX)


def _fixing(out: dict) -> list[dict]:
    return [s for s in out["swaps"] if s["issue"] == "fixing"]


def test_a_deck_past_the_line_gets_fixing_swaps_without_the_flag():
    out = tune(
        _esper(8),
        search_fn=_search([*_DUALS, *_BASICS]),
        params=TuneParams(max_swaps=30, budget=100.0),
    )
    screw = out["colour_screw"]
    assert screw["past_line"] is True
    assert screw["deck"] > FIXING_LINE
    report = screw["fixing"]
    swaps = _fixing(out)
    assert swaps
    assert report["swaps"] == len(swaps)
    assert report["after"] < report["before"]
    # it stops at the line, or because the purse, the share or the step ran out
    assert report["after"] <= FIXING_LINE or report["stop"] != "under the line"
    if report["after"] <= FIXING_LINE:
        assert report["stop"] == "under the line"
    # the swaps are lands for lands, said in the measure's own figures
    assert all(
        s["add"]["name"] in {*(d["name"] for d in _DUALS), "Island"} for s in swaps
    )
    assert swaps[0]["reason"].startswith("fixing: the deck could not pay its blue")
    assert "colour screw" in swaps[0]["reason"]
    assert any(i["kind"] == "fixing" for i in out["scorecard"]["top_issues"])


def test_a_deck_under_the_line_gets_none_without_the_flag():
    out = tune(
        _esper(12),
        search_fn=_search([*_DUALS, *_BASICS]),
        params=TuneParams(max_swaps=30, budget=100.0),
    )
    assert out["colour_screw"]["past_line"] is False
    assert out["colour_screw"]["fixing"] is None
    assert not _fixing(out)


def test_past_the_line_with_no_affordable_dual_adds_only_basics():
    # $1 over 30 swaps: at most $0.07 a land, so no dual; a basic of a short
    # colour is free and always scored.
    out = tune(
        _esper(8),
        search_fn=_search(_DUALS),
        params=TuneParams(max_swaps=30, budget=1.0),
    )
    report = out["colour_screw"]["fixing"]
    assert {s["add"]["name"] for s in _fixing(out)} <= {"Plains", "Island", "Swamp"}
    assert report["swaps"] == len(_fixing(out))
    assert report["after"] > FIXING_LINE
    assert report["stop"] != "under the line"


def test_the_fixing_share_of_the_swaps_is_respected():
    out = tune(
        _esper(8),
        search_fn=_search([*_DUALS, *_BASICS]),
        params=TuneParams(max_swaps=5, budget=100.0),
    )
    cap = max(1, int(mana_base.FIXING_SWAP_SHARE * 5))
    assert len(_fixing(out)) <= cap
    report = out["colour_screw"]["fixing"]
    if report["after"] > FIXING_LINE:
        assert "share of the swaps" in report["stop"]


def test_no_swaps_asked_means_no_fixing_pass():
    out = tune(
        _esper(8),
        search_fn=_search([*_DUALS, *_BASICS]),
        params=TuneParams(max_swaps=0),
    )
    assert out["colour_screw"]["past_line"] is True
    assert out["colour_screw"]["fixing"] is None


def test_a_limited_deck_adds_only_from_its_pool():
    # A sealed deck past the line: its pool holds a Watery Grave, not the other
    # duals the search would offer; a basic is always there to add.
    spells = {
        "Counterspell": 3,
        "Doom Blade": 3,
        "Swords to Plowshares": 3,
        "Gray Merchant of Asphodel": 3,
        "Wrath of God": 2,
        "Esper Charm": 3,
        "Opt": 3,
        "Divination": 3,
    }
    cards = {"Plains": 5, "Island": 6, "Swamp": 6, **spells}
    pool = {**spells, "Watery Grave": 1}
    deck = {
        "format": "sealed",
        "commanders": [],
        "cards": [{"name": n, "quantity": q} for n, q in cards.items()],
        "pool": [{"name": n, "quantity": q} for n, q in pool.items()],
    }
    hd = HydratedDeck.from_parsed(deck, by_name=_INDEX)
    out = tune(
        hd,
        search_fn=_search([*_DUALS, *_BASICS]),
        params=TuneParams(max_swaps=10, budget=100.0),
        pool=pool,
    )
    assert out["colour_screw"]["past_line"] is True
    adds = {s["add"]["name"] for s in _fixing(out)}
    assert adds
    assert adds <= {"Watery Grave", "Plains", "Island", "Swamp"}


@pytest.mark.parametrize("basics", [8])
def test_the_pass_alone_stops_under_the_line_or_says_why(basics):
    hd = _esper(basics)
    setup = mana_base.FixingSetup(
        cards=tuple((dict(r), q) for r, q in hd.deck_quantities(zones=("cards",))),
        commanders=(testkit.test_card("Raffine, Scheming Seer"),),
        multiplayer=True,
        identity=frozenset("WUB"),
        keep=lambda _r: False,
    )
    taken = []
    report = mana_base.fixing_pass(
        setup,
        land_pool=[*_DUALS, *_BASICS],
        exclude=set(),
        cap=6,
        room=lambda: 30,
        cut_ok=lambda _r: True,
        cost=lambda _c: 1.0,
        take=lambda cut, add, _cost, _reason, _why: taken.append(
            (cut["name"], add["name"])
        ),
    )
    assert report["swaps"] == len(taken)
    assert report["after"] <= FIXING_LINE or report["stop"] != "under the line"
    # a nonbasic land is added once
    added = [a for _c, a in taken if a not in ("Plains", "Island", "Swamp")]
    assert len(added) == len(set(added))


def test_the_tunes_rejected_adds_are_never_added_by_either_land_pass():
    rejected = frozenset({"Watery Grave", "Hallowed Fountain"})
    out = tune(
        _esper(8),
        search_fn=_search([*_DUALS, *_BASICS]),
        params=TuneParams(
            max_swaps=30, budget=100.0, exclude=rejected, land_swaps=True
        ),
    )
    land_adds = {
        s["add"]["name"] for s in out["swaps"] if s["issue"] in ("fixing", "mana_base")
    }
    assert _fixing(out)
    assert not land_adds & rejected
    assert land_adds <= {"Godless Shrine", "Plains", "Island", "Swamp"}
