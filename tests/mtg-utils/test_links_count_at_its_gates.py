"""What a line asks only as it resolves ("if the sacrificed creature was legendary", CR
608.2c) is in none of its logged uses: a number that takes the line's own count asks it
of the count exactly once (``own_counts.at_its_gates``), or reads the logged share of the
uses on which it held (``own_counts.met``) and asks nothing. Each range is worked by hand:
a copy's uses in the logs, the share of them, the size of one."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import animated, gates, own_counts, waking
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.value_readout import card_readout

#: Limited as the sheet reads it: with the cards' own counts.
LIMITED = BOARDS["limited"]


def figure(name: str, family: str, part: str) -> float:
    """One part of a card's figures in the readout, 0 where it has none."""
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), LIMITED).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # .578 logged uses, .27 to .35 of them for a legendary creature, an Army of 2/2
        # at some 6.3 points x .95 delivered: .93 to 1.21 (every use: 3.6)
        ("Gríma Wormtongue", "bodies made (no token)", "yours", 0.8, 1.35),
        # .489 logged uses, one Blood each but where an Angel was given up (.005 of
        # them); .38 Bloods used a use, a discard and a draw half a card: .092 (.28 by
        # the toughness at every use)
        ("Shilgengar, Sire of Famine", "card draw", "yours", 0.06, 0.13),
        # .393 logged uses, an outlaw given up on .67 of them, .63 of the Treasures with
        # a use: .166 (.25 with no question asked)
        ("Boneyard Desecrator", "mana", "had a use", 0.13, 0.2),
        # 1.215 logged uses x .95 that resolve, a counter each, crewed or not
        ("Voyager Glidecar", "boosts", "counters placed", 1.05, 1.25),
        # that counter for good on the turns it is crewed (.94 by the middle turns), some
        # 1.4 points each; its flight is its body's own number
        ("Voyager Glidecar", "boosts", "yours", 1.2, 1.75),
        # .678 logged uses x .95 that resolve: a counter is laid with a crew or without
        ("Dreadmobile", "boosts", "counters placed", 0.62, 0.67),
        # .644 counters x 1.41 points a counter x crewed .94
        ("Dreadmobile", "boosts", "yours", 0.75, 0.95),
    ],
)
def test_a_line_asks_its_question_of_its_own_count(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low < figure(name, family, part) < high


def _asked_beside_their_count(name: str) -> list[tuple[fm.Family, str, object]]:
    """The links of ``name`` with a gate still on them beside the count read."""
    card = testkit.test_card(name)
    return [
        (family, side, link)
        for family in fm.FAMILIES
        if family.counted is not None and family.value is not None
        for side in family.sides
        for link in family.counted(card, side)
        for read in [own_counts.where_read(card, gates.on(link, card), LIMITED)]
        if getattr(read, "own_use", None) is not None and getattr(read, "waits_for", ())
    ]


@pytest.mark.parametrize(
    ("name", "families"),
    [
        ("Gríma Wormtongue", {"made body"}),
        ("Shilgengar, Sire of Famine", {"draw"}),
        ("Inga Rune-Eyes", {"draw"}),
        ("Courier of Comestibles", {"life"}),
        ("Instrument of the Bards", {"mana"}),
    ],
)
def test_half_the_chance_is_half_the_number(
    monkeypatch: pytest.MonkeyPatch, name: str, families: set[str]
) -> None:
    """THE RULE for every number: what is left on a link beside its line's own count is
    asked once, so half the chance is half the number: not all of it (never asked), nor
    a quarter (asked twice)."""
    # the board's own chance is asked where no log counts the share
    monkeypatch.setattr(own_counts, "met", lambda *_args: None)
    card, found = testkit.test_card(name), _asked_beside_their_count(name)

    def values() -> list[float]:
        return [
            family.value(card, link, side, LIMITED, lambda _note: None)
            for family, side, link in found
        ]

    whole, when = values(), gates.when

    def halved(*args, **kwargs):
        chance = when(*args, **kwargs)
        return None if chance is None else lambda turn: chance(turn) / 2

    monkeypatch.setattr(gates, "when", halved)
    read = {
        family.name: (half, one)
        for (family, _side, _link), half, one in zip(
            found, values(), whole, strict=True
        )
        if one
    }
    assert families <= set(read)
    for half, one in read.values():
        assert half == pytest.approx(one / 2, rel=0.02)


def test_what_did_not_come_is_the_rest_of_the_uses() -> None:
    """ "Create a Blood token. If you sacrificed an Angel this way, create that many
    instead": the logged share is the Angel's, the rest the one Blood's."""
    card = testkit.test_card("Shilgengar, Sire of Famine")
    draw = next(f for f in fm.FAMILIES if f.name == "draw")
    assert draw.counted is not None
    shares = [
        own_counts.met(card, link, LIMITED)
        for side in draw.sides
        for link in draw.counted(card, side)
    ]
    assert None not in shares
    assert sum(shares) == pytest.approx(1)
    assert max(shares) > 0.98


def test_the_flight_of_a_woken_vehicle_is_read_once() -> None:
    """Voyager Glidecar's "becomes an artifact creature and gains flying": the body it is
    then holds the flight, and Phantom Train, which no crew ever moves, its counters."""
    card = testkit.test_card("Voyager Glidecar")
    how = animated.becomes(card)
    assert how is not None
    assert how.kind == animated.GROWN
    parts = {
        one.part: one.value
        for read in card_readout(card, LIMITED).families
        if read.family == "boosts"
        for one in read.figures
    }
    assert set(parts) == {"yours", "counters placed"}
    assert figure("Phantom Train", "boosts", "counters placed") == 0


def test_the_crewed_body_beside_a_waking_has_the_same_counters() -> None:
    """What a waking brings is the woken body over the crewed one, each with every counter
    laid by then: the counter's own worth is the boost number's."""
    card = testkit.test_card("Voyager Glidecar")
    how, tree = animated.becomes(card), animated._front_tree(card)
    assert how is not None
    assert how.counters == 1
    asked: list[tuple[int, int]] = []

    def crewed(turn: int, counters: int) -> float:
        asked.append((turn, counters))
        return 0.0

    turns = [(turn, 1.0) for turn in range(4, 12)]
    unit, used = tree.units[how.units[0]], dict(turns)
    waking.brought(how.body, unit, used, turns, crewed, how.counters, LIMITED)
    # one use a turn, where three creatures are there to tap
    laid = [counters for _turn, counters in asked]
    assert laid == sorted(laid)
    assert 1 <= laid[-1] <= len(turns)


def test_our_own_uses_are_brought_down_by_the_logged_share_too() -> None:
    """A count that only bounds ours holds the uses on which the Angel came, so ours are
    those as well before the two are laid side by side: .53 uses, between the count and
    the most it is read at, stay .53 times the share, and are not cut to the most."""
    card = testkit.test_card("Shilgengar, Sire of Famine")
    draw = next(f for f in fm.FAMILIES if f.name == "draw")
    assert draw.counted is not None
    for side in draw.sides:
        for link in draw.counted(card, side):
            read = own_counts.on(card, link, LIMITED)
            use = read.own_use
            assert use.bounds
            assert use.met < 1
            logged = sum(use.uses) / use.met
            ours = logged * (1 + use.ceiling_times) / 2
            ((_turn, uses),) = own_counts.level(read, ((6, ours),))
            assert uses == pytest.approx(ours * use.met)


def test_a_sheet_says_on_how_many_of_its_uses_a_line_did_it() -> None:
    """The count is the line's, the share what was read of it: no arm of Shilgengar's
    "instead" is LOW for the uses on which the other one came."""
    (read,) = [
        one
        for one in card_readout(
            testkit.test_card("Shilgengar, Sire of Famine"), LIMITED
        ).families
        if one.family == "card draw"
    ]
    said = " ".join(str(one) for one in read.figures)
    assert "counted: 0.49 a copy" in said
    assert "what is read on 0.99 of them" in said
    assert "in the decks that hold it" not in said
