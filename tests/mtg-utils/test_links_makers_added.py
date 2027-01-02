"""A card's token makers that both come are added (ADR-0070's amendment "token makers
that both happen are added"): the owner's decision of 2026-11-30 on a card's number, the
best link within one ability and the sum over separate abilities, brought to the token
count and to the tokens' worth. The figures are worked by hand from the card's text and
each line's own, on limited's board."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import token_counts
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils._analysis.links.token_body_impact import token_bodies
from mtg_utils._analysis.value_readout import FamilyReadout, card_readout
from mtg_utils.testkit import test_card

LIMITED, BRAWL = im.LIMITED, im.BRAWL


def _near(value: float) -> object:
    return pytest.approx(value, rel=0.03)


@pytest.mark.parametrize(
    ("name", "tokens", "points"),
    [
        # a soldier as it enters, and one for each Human each time it is used: 1.1 of its
        # own (``token_counts.own_tokens``) beside the deck's, a fifth more in LTR than
        # over every set
        ("Horn of Gondor", 0.806 + 0.482 * (1.1 + 1.2), 4.64 + 3.77 * 2.3 / 2.1),
        # "when you cast this spell and when this creature dies": one line, two events
        ("Eldrazi Repurposer", 0.84 + 0.495, 4.77 + 2.03),
        # "when this creature enters and whenever it attacks while saddled"
        ("Autarch Mammoth", 0.605 + 0.188, 5.58 + 1.41),
        # an Egg given up for each 3/3 (1.03 of them, 9.6 points each) comes off the two
        # Eggs made, once
        ("Palani's Hatcher", 1.49 + 1.03 - 1.03, 6.37 * (1 - 1.03 / 1.49) + 9.9),
    ],
)
# invariant: two makers on counted events are still added
def test_makers_that_both_come_are_added(
    name: str, tokens: float, points: float
) -> None:
    card = test_card(name)
    assert im.bodies(card, LIMITED) == _near(tokens)
    assert token_bodies(card, LIMITED).body == _near(points)


# invariant: what one copy or one turn does in one way only was the better one before
@pytest.mark.parametrize(
    "name",
    [
        # as it enters, or as it is turned face up: a copy is cast one way (CR 708.8)
        "Ponyback Brigade",
        # cast, or cycled from the hand
        "Decree of Justice",
        # one loyalty ability a turn (CR 606.3)
        "Garruk, Primal Hunter",
        # the creature it haunts dies: nobody counted how often
        "Seize the Soul",
    ],
)
def test_what_comes_one_way_alone_is_compared(name: str) -> None:
    card = test_card(name)
    each = [im.body_worth(card, link, LIMITED) for link in card_body_links(card)]
    assert len([one for one in each if one > 0]) > 1
    assert im.bodies(card, LIMITED) == pytest.approx(max(each))


# invariant: a card with one maker reads as it did, whatever that maker's shape
@pytest.mark.parametrize(
    "name",
    [
        "Raise the Alarm",
        "Doomed Traveler",
        "Bitterblossom",
        # chapters, the arms of an "instead", several tokens at once, two ends
        "History of Benalia",
        "Scute Swarm",
        "Bestial Menace",
        "Carrot Cake",
        "The Misty Mountains Cold",
    ],
)
def test_one_maker_reads_as_before(name: str) -> None:
    card = test_card(name)
    each = [(im.body_worth(card, one, LIMITED), one) for one in card_body_links(card)]
    read = im.upgrade_worths(
        each,
        lambda one: im.body_worth(card, one, LIMITED),
        lambda one: im.body_readings(card, one, LIMITED),
    )
    before = im.use_value(im.ends_added(read), LIMITED)
    assert before > 0
    assert im.bodies(card, LIMITED) == pytest.approx(before)


def _gains(name: str) -> int:
    """How many abilities the card's gains of life count as."""
    links = card_life_links(test_card(name))
    return len({link.ability for link in links if link.route == "gain"})


# invariant: phase says it since v0.155.0, and the base has that pin
def test_an_uncounted_way_out_is_one_with_the_counted_one() -> None:
    """Syr Vondam: "whenever another creature you control dies or is put into exile":
    no file counts your creatures exiled from the battlefield (where phase says the
    second trigger comes from, since v0.155.0), so the count of the deaths answers
    both; "when Syr Vondam dies or is put into exile" comes once."""
    assert _gains("Syr Vondam, Sunstar Exemplar") == 1
    kills = card_leave_links(test_card("Syr Vondam, Sunstar Exemplar"))
    assert len({link.ability for link in kills}) == 1


def test_two_events_one_row_counts_are_one() -> None:
    """An artifact put into exile has no row: Psychomancer's life, .25 on limited, is
    that of the artifacts that leave, once (.19 more with a stated rate beside)."""
    assert _gains("Psychomancer") == 1
    families = card_readout(test_card("Psychomancer"), LIMITED).families
    (life,) = (family for family in families if family.family == "life")
    assert [one.value for one in life.figures] == [_near(0.254)] * 2


# invariant: the figure stands; its product is the better maker's now
def test_one_legendary_token_by_two_makers_is_worth_the_better_one() -> None:
    """Minsc & Boo, "when Minsc & Boo enters and at the beginning of your upkeep, you may
    create Boo, a legendary 1/1": .58 as they enter, .76 at the upkeeps, each Boo made.
    The second leaves while the first lives (CR 704.5j), so the worth is that of the
    better maker alone: the one they enter with, .58 of a 1/1 with trample and haste,
    6.4 points one. An upkeep's stands until the next makes its own: 2.5 points."""
    card = test_card("Minsc & Boo, Timeless Heroes")
    assert im.bodies(card, BRAWL) == _near(0.579 + 0.761)
    got = token_bodies(card, BRAWL)
    assert got.body == _near(0.579 * 6.43)
    assert token_counts.ONE_AT_A_TIME in got.left
    # invariant: tokens of one name that are not legendary stand side by side
    assert token_counts.ONE_AT_A_TIME not in (
        token_bodies(test_card("Horn of Gondor"), BRAWL).left
    )


@pytest.mark.parametrize(
    ("name", "tokens", "points"),
    [
        # "enters or transforms into Huntmaster of the Fells": it comes back .14 times a
        # copy, which nobody counted, never the stated half turn (.79 more)
        ("Huntmaster of the Fells // Ravager of the Fells", 0.795, 6.44),
        ("Brigid, Clachan's Heart // Brigid, Doun's Mind", 0.84, 5.21),
        # "enters or specializes": once at most, two Soldiers as it enters
        ("Lae'zel, Wrathful Warrior", 1.488, 7.22),
        # "when this enchantment enters and whenever you cast a spell from your
        # graveyard": the Bird as it enters, 5 points one; such casts have a stated rate
        ("Ominous Roost", 0.806, 4.00),
        # a land played or a spell cast from exile, neither counted: the better one alone
        ("Pia Nalaar, Consul of Revival", 1.39, 10.29),
    ],
)
def test_a_maker_on_an_event_nobody_counted_is_no_addend(
    name: str, tokens: float, points: float
) -> None:
    card = test_card(name)
    assert im.bodies(card, LIMITED) == _near(tokens)
    assert token_bodies(card, LIMITED).body == _near(points)
    assert token_counts.NOT_ADDED in token_bodies(card, LIMITED).left


def test_one_line_has_one_key_in_every_family() -> None:
    """Huntmaster's one line makes a Wolf and gains 2 life."""
    card = test_card("Huntmaster of the Fells // Ravager of the Fells")
    gains = [link for link in card_life_links(card) if link.route == "gain"]
    makers = card_body_links(card)
    assert {im.sum_key(link) for link in makers} == {im.sum_key(link) for link in gains}


def _removal(name: str) -> FamilyReadout:
    families = card_readout(test_card(name), LIMITED).families
    (got,) = (family for family in families if family.family == "removal")
    return got


def test_a_token_given_up_for_a_token_is_charged_once() -> None:
    """The Egg Palani's Hatcher gives up is off its Eggs: no loss of a creature beside.
    Skeletal Vampire, "{3}{B}{B}, Sacrifice a Bat: Create two Bats": 1.21 Bats as it
    enters, .247 by .124 uses, each a Bat less; the Bat a regeneration costs is a
    removal's still."""
    egg = _removal("Palani's Hatcher")
    assert egg.figures == ()
    assert egg.left == (token_counts.GIVEN_FOR_A_TOKEN,)
    vampire = test_card("Skeletal Vampire")
    assert im.bodies(vampire, LIMITED) == _near(1.21 + 0.247 - 0.124)
    (bats,) = _removal("Skeletal Vampire").figures
    assert 0.03 < bats.value < 0.07


# invariant: one trigger on the card's two ends, and a copy cast or cycled
@pytest.mark.parametrize(
    ("name", "tokens"),
    [
        ("Mouser Foundry", 0.83 + 0.558),
        ("Decree of Justice", 0.753),
        ("Bant Sojourners", 0.795),
    ],
)
def test_what_a_copy_does_by_the_way_it_goes_is_counted(
    name: str, tokens: float
) -> None:
    card = test_card(name)
    assert im.bodies(card, LIMITED) == _near(tokens)
    assert token_counts.NOT_ADDED not in token_bodies(card, LIMITED).left


# invariant: the back's own turning is counted, a front's return is not
def test_the_turning_to_a_back_is_a_counted_event() -> None:
    """Blightreaper Thallid: .49 Saprolings as it becomes Blightsower Thallid, by the
    card's own counted turning, .24 as that dies; in the logs its line went off .86 times
    a copy."""
    families = card_readout(
        test_card("Blightreaper Thallid // Blightsower Thallid"), LIMITED
    ).families
    (made,) = [
        f for family in families if family.family == "tokens" for f in family.figures
    ]
    assert made.value == _near(0.487 + 0.240)
