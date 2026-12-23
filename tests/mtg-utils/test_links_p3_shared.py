"""The four shared reads of the leftovers (rulings G706, G717): an ability of all five
colours, the Nth event of its kind, a Siege's back that is no creature, and how often the
land just moved is of the kind asked; with what they were built for.

Each range is a hand figure a tenth to a fifth either way, worked from the pinned files
(the casts by turn, the lands, the counted curve) before the code was read."""

from __future__ import annotations

import hashlib
import json
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import (
    faces,
    families,
    five_colours,
    having,
    nth_event,
    ways,
)
from mtg_utils._analysis.links.ambush_impact import ambush
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, impact
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.made_body_impact import made_bodies
from mtg_utils._analysis.links.opened import open_lines
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card, test_phase_records


def _figure(card: dict, family: str, unit: str, part: str = "") -> float:
    """The card's figure of ``family`` in ``unit``: its parts that name ``part``."""
    fam = next(f for f in families.FAMILIES if f.name == family)
    figures = families.read_by_face(fam, card, LIMITED, None)
    return sum(f.value for f in figures if f.unit == unit and part in f.part)


def test_the_pinned_files() -> None:
    held = {
        "five_colours.json": "53810eb034c4e7a95c5541e39368c22bde67c3fe739716fc94e2e3ea08e7f3ca",
        "back_faces.json": "e60f4ac31e85bec66527b6a3c4c64569d21eb2d6f07d58cb7d26a13bfc551710",
    }
    for name, digest in held.items():
        raw = files("mtg_utils").joinpath(f"data/{name}").read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest, name


def test_an_nth_event_is_a_poisson_count() -> None:
    """The fitted rates of two Plans give their counted completions
    (impact/nth-counter: an error of .02 to .03 against the games)."""
    four = [nth_event.reached(4, lambda _t: 0.91, 0, t) for t in (2, 3, 4, 5)]
    five = [nth_event.reached(5, lambda _t: 0.73, 0, t) for t in (2, 3, 4, 5)]
    assert four == pytest.approx([0.112, 0.293, 0.493, 0.666], abs=0.001)
    assert five == pytest.approx([0.017, 0.071, 0.171, 0.303], abs=0.001)


@pytest.mark.parametrize(
    ("name", "family", "unit", "part", "low", "high"),
    [
        # seven mana, finds a land: .20 uses a seen copy; 3 life a use
        ("Everything Pizza", "life", "life points", "yours", 0.5, 0.72),
        # five mana, spends itself: .782 x .15 of its casts, three cards each
        ("Courier's Briefcase", "draw", "cards", "yours", 0.22, 0.38),
        # eight mana: .14 Dragons; 3 damage at any target, as often as one is made
        ("Dragonbroods' Relic", "life", "life points", "aimed", 0.3, 0.48),
        # the fourth creature after a one-drop: about .21, a card
        ("Political Triumph", "draw", "cards", "Nth", 0.15, 0.27),
        # .11 of the copies come to three counters, three Robots each
        ("Robot Domination", "body", "creature tokens", "Nth", 0.24, 0.43),
        # a Town in four milled cards: .226, 2 life, .83 casts
        ("Town Greeter", "life", "life points", "yours", 0.33, 0.45),
        # a Cave put from the hand: .095, 4 life, .72 casts
        ("Spelunking", "life", "life points", "yours", 0.22, 0.31),
        # each turn after its first it is out, a card in the graveyard each time
        ("Rubble Rouser", "life", "life points", "theirs", 1.1, 1.6),
    ],
)
def test_the_hand_figures(
    name: str, family: str, unit: str, part: str, low: float, high: float
) -> None:
    assert low <= _figure(test_card(name), family, unit, part) <= high


def test_five_colours_are_read_so_on_limited_alone() -> None:
    """A deck of five colours pays it as any price (CR 903.5c); a near miss, a card
    whose ability asks one colour, keeps its use kind."""
    card = test_card("Courier's Briefcase")
    kinds = [
        five_colours.kind(tree, unit, "mana_tap")
        for tree in trees_for(card)
        for unit in tree.units
        if five_colours.asks_all(unit)
    ]
    assert kinds == ["five_colours:any:5:mana_tap"]
    assert five_colours.counted(kinds[0], LIMITED)
    assert not five_colours.counted(kinds[0], BRAWL)
    assert five_colours.plain(kinds[0]) == "mana_tap"
    pizza = test_card("Everything Pizza")
    tree = trees_for(pizza)[0]
    assert five_colours.kind(tree, tree.units[0], "mana").split(":")[1] == "found"


def test_a_sweep_for_five_colours_is_no_sweep_a_turn() -> None:
    """Thanos: .075 uses a seen copy, half the board each; .7 as a timed sweep."""
    got, _link = impact(test_card("Thanos, the Mad Titan"), LIMITED, "theirs")
    assert 0.03 <= got <= 0.08


def test_a_plan_is_there_until_its_last_counter() -> None:
    front, line = faces.reads(test_card("Political Triumph"), LIMITED)
    assert (front.line, line.line) == (None, 1)
    came = sum(share for _t, share in line.board.arrival.turns(1, LIMITED.reaches))
    assert 0 < came < 1
    assert faces.reads(test_card("Serra Angel"), LIMITED) == ()


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("Invasion of Vryn // Overloaded Mage-Ring", "siege_once"),
        ("Invasion of Belenon // Belenon War Anthem", "siege_stays"),
        ("Invasion of Alara // Awaken the Maelstrom", "siege_once"),
    ],
)
def test_a_sieges_back_that_is_no_creature(name: str, kind: str) -> None:
    from mtg_utils._analysis.links import back_face

    card = test_card(name)
    how = back_face.siege_back(card)
    assert how is not None
    assert how.kind == kind
    assert not open_lines(card)
    _front, back = faces.reads(card, LIMITED)
    assert back.back


def test_a_mage_ring_copies_once_where_its_siege_fell() -> None:
    """Cast .74, defeated by the end of the games' turns in .44 of those, a target .7."""
    ring = test_card("Invasion of Vryn // Overloaded Mage-Ring")
    assert 0.17 <= _figure(ring, "effect_events", "events", "CopySpell") <= 0.29


def test_a_town_is_a_seventh_of_the_lands() -> None:
    assert 0.13 <= having.of_your_lands("Town", 5) <= 0.17
    assert 0.2 <= having.moved_is("Town", 4, 5) <= 0.25
    assert not having.land_kind("Forest")


def test_its_own_flash_at_the_counted_share() -> None:
    """Dragon Grip: a creature of power 4 or more, .07 .23 .35 on turns 3, 5, 7."""
    (line,) = learned_lines(test_card("Dragon Grip"), LIMITED)
    assert line.kind == "flash"
    assert 0.2 <= line.amount <= 0.32


def test_burn_away_takes_the_whole_graveyard() -> None:
    """.62 creatures dead, about three cards of their graveyard each time."""
    card = test_card("Burn Away")
    assert 1.2 <= _figure(card, "graveyard", "cards moved from a graveyard") <= 2.1


def test_every_row_has_its_reading() -> None:
    raw = files("mtg_utils").joinpath("data/quick_pass.json").read_text("utf-8")
    ids = [row["id"] for row in json.loads(raw)["rows"]]
    for one in ("R2E.nth.s3", "R2E.siege.s3", "R2M.five.s3", "R2L.kind.s3"):
        assert ids.count(one) == 1


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # paid on .24 of its seen copies' casts (five lands or more x .73): a 3/3 of
        # some 9 to 12 points where an earthbent 2/2 is 7
        ("Clutch of Currents", 2.0, 3.1),
        # seven mana, .11 of them, a 4/4
        ("Ruinous Path", 1.0, 1.7),
    ],
)
def test_an_awakened_land_is_a_body_on_the_casts_that_pay(
    name: str, low: float, high: float
) -> None:
    card = test_card(name)
    fam = next(f for f in families.FAMILIES if f.name == "made body")
    got = sum(
        f.value
        for f in families.figures_of(fam, card, LIMITED, None)
        if f.unit == "points of win chance"
    )
    assert low <= got <= high
    plain, _paid = ways.card_ways(card, LIMITED)
    assert not made_bodies(*plain).value


@pytest.mark.retirement_canary
def test_phase_leaves_awaken_in_its_keyword() -> None:
    """Fails once phase types awaken's own ability: ``misparsed_shapes._with_awaken``
    then has nothing to write and goes."""
    (record,) = test_phase_records("Clutch of Currents")
    assert len(record["abilities"]) == 1
    assert "AdditionalCostPaid" not in json.dumps(record["abilities"])


@pytest.mark.parametrize(
    ("name", "asks", "at", "low", "high"),
    [
        # thirteen creatures on both sides together: hardly before the tenth turn
        ("Blasphemous Edict", ("every creature", 13), 10, 0.005, 0.03),
        # two Treasures in play, .009 on turn 5 of the average deck
        ("Security Rhox", ("n:permanent:Subtype:Treasure", 2), 5, 0.007, 0.011),
        # an opponent searched this turn: the ladder's lowest step
        ("Archive Trap", ("seldom", 1), 5, 0.1, 0.1),
    ],
)
def test_another_cost_takes_the_casts_it_can_pay(
    name: str, asks: tuple[str, int], at: int, low: float, high: float
) -> None:
    card = test_card(name)
    price = ways.alternative_price(card)
    assert price is not None
    assert (price.asks, price.gives) == (asks, False)
    (_, plain), (_, paid) = ways.card_ways(card, LIMITED)
    share = dict(enumerate(paid.arrival.share))[at]
    assert low <= share <= high * 1.9  # cast sooner, so on more of those turns
    assert paid.arrival.share[at] + plain.arrival.share[at] == pytest.approx(1)


def test_a_creature_for_the_mana_is_handed_out_beside() -> None:
    """A Flare is read as cast for its mana, the creature given up a policy beside it;
    a card of the hand exiled for it (Force of Will) is counted by nobody."""
    card = test_card("Flare of Malice")
    price = ways.alternative_price(card)
    assert price is not None
    assert (price.beside, price.gives, price.cut) == (True, True, 4)
    assert ways.other_payment(card) is None
    assert ways.given_ways(card, LIMITED) is not None
    assert ways.alternative_price(test_card("Force of Will")) is None


def test_another_cost_with_a_part_dropped_is_no_way_to_cast() -> None:
    """Security Rhox: "You may pay {R}{G} rather than pay this spell's mana cost. Spend
    only mana produced by Treasures to cast it this way": phase drops the second
    sentence, so the cheaper cast would read at any mana: the row is open, and the card
    is one of its printed cost."""
    assert ways.alternative_price(test_card("Security Rhox")) is None


def test_a_flash_that_asks_for_a_human() -> None:
    """Half the casts of a four-drop have a Human there (.38 to .53): .5 of what a
    creature of its size with flash kills, .11."""
    got = ambush(test_card("Bard's Company"), LIMITED)
    assert 0.045 <= got.kills <= 0.068
    assert got.status == "quick pass"
    assert not ambush(test_card("Serra Angel"), LIMITED).face
