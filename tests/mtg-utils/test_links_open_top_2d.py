"""The heaviest open rows of limited, the counts (open-top-2d): each test a real card, the
figure worked by hand beside it."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import own_casts, own_counts
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS

LIMITED = BOARDS["limited"]


def _of(name: str, family: str, part: str, board=LIMITED) -> float:
    """The value of one figure of the real card ``name``; 0 where it has none."""
    read = vr.card_readout(testkit.test_card(name), board)
    assert not read.errors
    return sum(
        f.value
        for one in read.families
        for f in one.figures
        if (one.family, f.part) == (family, part)
    )


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # its own plays by own turn, each times the share whose mana has a use less the
        # share that paid 2 life: .061 on turn 1, .026, .030, .019, .015, ...
        ("Breeding Pool", 0.17, 0.2),
        ("Watery Grave", 0.16, 0.19),
        # 3 life, paid oftener; every land drop's turns
        ("Fell the Profane // Fell Mire", 0.145, 0.18),
    ],
)
def test_a_land_whose_life_is_not_paid_loses_its_mana(name, least, most):
    """The owner's decision 279, limited alone: the life as often as counted, the mana
    on the plays that had a use for it and did not pay."""
    assert -most < _of(name, "mana", "tapped entry") < -least
    # his decision 2 stands on the others: the life whenever the mana has a use
    for board in ("brawl", "commander"):
        assert _of(name, "mana", "tapped entry", BOARDS[board]) == 0
        assert _of(name, "life", "yours", BOARDS[board]) < -0.9


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # 2.26 hits, a card each; the discard on .73 of them: .65 counted, its graveyard
        # of seven rarer in the average deck
        ("Shoreline Looter", 0.89, 1.05),
        # 2.08 spells; .516, let off by the mana of the spell itself: no factor
        ("Muse Seeker", 0.6, 0.73),
        # 3.16 end steps, .87 of the offers taken, the discard on .78 of the cards drawn
        ("Oblivious Bookworm", 1.0, 1.2),
        # .90 arrivals; .22 counted, let off by a small creature its holders have oftener
        ("Splitskin Doll", 0.65, 0.73),
        # let off by its own attack: its player's own timing, the count as it stands
        ("Chart a Course", 1.44, 1.58),
    ],
)
def test_a_discard_is_made_as_often_as_counted(name, least, most):
    assert least < _of(name, "card draw", "yours") < most


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # .545 casts, 2.24 cards each, four "up to one" lines together
        ("Rise from the Wreck", 1.05, 1.25),
        # .638 casts, 1.52 each: the kicked card is in the count, not beside it
        ("Urborg Repossession", 0.85, 1.0),
        # .55 casts, 1.84 each, less the card discarded
        ("Macabre Waltz", 0.52, 0.63),
        # .562 casts, .90 each: bargained, the other goes to the battlefield
        ("Back for Seconds", 0.44, 0.55),
    ],
)
def test_a_return_brings_back_as_many_as_counted(name, least, most):
    assert least < _of(name, "card draw", "yours") < most


# invariant: the size of a line that counts its cards stands where no cast was counted
def test_a_return_whose_line_was_sized_before_keeps_its_size():
    """Wisdom of Ages: "return all instant and sorcery cards"."""
    assert 2.3 < _of("Wisdom of Ages", "card draw", "yours") < 2.7


def test_only_a_return_made_at_every_cast_reads_the_count():
    """Urborg Repossession, as printed: its kicked return is under a condition."""
    card = testkit.test_card("Urborg Repossession")
    board = own_casts.on(card, LIMITED, 1)
    sizes = {
        link.conditional: own_counts.size_of_a_use(card, link, board, own_counts.CARDS)
        for link in card_draw_links(card)
    }
    assert sizes == {False: pytest.approx(1.5153), True: None}


def test_a_life_total_above_its_start_is_the_cards_own_turns():
    """Elenda, Saint of Dusk: her lifelink lifts it. Above 20 on .35 of her turns out
    (+1/+1 and menace, 1.97 points while it holds), by ten on .07 (+5/+5, 4.9)."""
    assert 0.85 < _of("Elenda, Saint of Dusk", "boosts", "yours") < 1.2


@pytest.mark.parametrize(
    ("family", "part", "least", "most"),
    [
        # 1.32 hits: .42 of them took the card, .30 the two counters, the rest the copy
        ("card draw", "yours", 0.46, 0.58),
        ("boosts", "counters placed", 0.65, 0.9),
        ("effect events", "BecomeCopy: yours", 0.3, 0.45),
    ],
)
def test_modes_taken_one_after_another_share_the_uses(family, part, least, most):
    """Silent Hallcreeper: "choose one that hasn't been chosen"."""
    assert least < _of("Silent Hallcreeper", family, part) < most


def test_a_payment_the_log_does_not_list_is_seen_by_its_damage():
    """Thriving Skyclaw: .53 of its cast copies attack, and .81 of the first attacks
    pay (4 damage alone and unblocked, not 3): .43 a cast copy, .32 a copy seen."""
    assert 0.26 < _of("Thriving Skyclaw", "boosts", "counters placed") < 0.38
