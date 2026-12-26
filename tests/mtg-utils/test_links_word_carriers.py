"""Who carries a word (ADR-0070's amendment "who carries whom"): the closed list of
which family's figure stands for another family's word. Everything outside it is open.
Real cards through the public entry: the card's row and its classes."""

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import answers, arrivals_impact, boost_impact
from mtg_utils._analysis.links.families import card_row
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils.testkit import test_card


def _words(card: dict) -> dict[str, str]:
    """Each silent effect of ``card`` and the word it has in place of a figure."""
    row = card_row(card, BOARDS["limited"])
    assert not row["errors"]
    return {
        name: word
        for a in ac.classify(row)
        for name, word in zip(a.silent, a.silent_words, strict=True)
    }


@pytest.mark.parametrize(
    ("card", "silent"),
    [
        # the rest of a look, milled
        (test_card("Shadow Prophecy"), "Dig"),
        (test_card("Stirring Honormancer"), "Dig"),
        (test_card("Stargaze"), "Dig"),
        (test_card("Genesis Wave"), "Dig"),
        # a Royal Role's ward, and a Role or a Treasure beside a sized effect
        (test_card("Redtooth Genealogist"), "Token"),
        (test_card("Charmed Clothier"), "Token"),
        (test_card("Besotted Knight"), "Token"),
        (test_card("Twisted Sewer-Witch"), "Token"),
        (test_card("Redrock Sentinel"), "Token"),
        # an attach beside a card put into play
        (test_card("Cori-Steel Cutter"), "Attach"),
        (test_card("Winter Soldier, Icy Assassin"), "Attach"),
        (test_card("Gilgamesh, Master-at-Arms"), "Attach"),
        (test_card("One Last Job"), "Attach"),
        (test_card("Tony Stark"), "Attach"),
        (test_card("Magnetic Snuffler"), "Attach"),
        # a keyword or cards nobody reads
        (test_card("Mysterious Limousine"), "ChangeZone/Battlefield"),
        (test_card("Worlds Within Worlds"), "ChangeZone/Battlefield"),
        (test_card("Valkyrie's Call"), "GenericEffect/AddKeyword"),
        (test_card("Bloodfeather Phoenix"), "GenericEffect/AddKeyword"),
        (test_card("Traitorous Blood"), "GenericEffect/AddKeyword"),
        (test_card("Zidane, Tantalus Thief"), "GenericEffect/AddKeyword"),
        (test_card("Doors of Durin"), "GenericEffect/AddKeyword"),
        # an events link with a word alone
        (test_card("Eliminate the Impossible"), "Unsuspect"),
        (test_card("Malcolm, Alluring Scoundrel"), "CastFromZone"),
        (test_card("Mechanized Production"), "WinTheGame"),
    ],
    ids=lambda v: v.get("name") if isinstance(v, dict) else "",
)
def test_a_figure_that_holds_something_else_carries_nothing(card, silent):
    assert silent in _words(card)


@pytest.mark.parametrize(
    ("card", "silent"),
    [
        # a raise beside the removal's shrink
        (test_card("Skulduggery"), "Pump"),
        # a keyword beside the protection number's that is no save
        (test_card("Lotusguard Disciple"), "GenericEffect/AddKeyword"),
        # its Spawns' mana, and not the card it lets you play
        (test_card("Glimpse the Impossible"), "Mana"),
    ],
    ids=lambda v: v.get("name") if isinstance(v, dict) else "",
)
def test_a_carried_row_leaves_what_it_does_not_hold(card, silent):
    assert set(_words(card)) == {silent}


@pytest.mark.parametrize(
    "card",
    [
        # a shrink alone, of a printed or a counted size, and a hexproof alone:
        # carried as before
        test_card("Disfigure"),
        test_card("Cloud of Darkness"),
        test_card("Snakeskin Veil"),
    ],
    ids=lambda v: v["name"],
)
def test_a_row_still_carries_its_own_sentence(card):  # invariant: read before
    assert _words(card) == {}


@pytest.mark.parametrize(
    "card",
    [
        # the lock carries the size it sets
        test_card("Stasis Field"),
        # a Curse put on a player: its attach boosts nobody, its drain is read
        test_card("Accursed Witch // Infectious Curse"),
    ],
    ids=lambda v: v["name"],
)
def test_a_line_with_nothing_unread_is_read(card):
    assert _words(card) == {}


def test_sizzling_soloist_events_figure_is_the_answer():
    """Its second effect waits for the second creature of a turn: a count since then."""
    assert not _words(test_card("Sizzling Soloist"))


def test_a_token_body_carries_no_blinks_word():
    """A blink whose other half is read by nobody (Unyielding Gatekeeper): the token
    the line makes beside it says nothing of the return. On made-up links: that card
    stays out of the snapshot for a fault of its options (the backlog)."""
    word = "unsized: an opponent's permanent blinked: tempo, no number (G122)"
    links = [
        {"family": "leave", "verb": "ChangeZone", "state": "unsized", "why": word},
        {"family": "made body", "verb": "", "state": "sized", "why": ""},
    ]
    out = answers.unanswered(
        ["ChangeZone/Battlefield"], links, standing=answers.Standing()
    )
    assert out == ("ChangeZone/Battlefield",)


@pytest.mark.parametrize(
    "card",
    [
        # arrivals whose own row counts the haste or the size
        test_card("Molten Gatekeeper"),
        test_card("Push // Pull"),
        test_card("Brilliance Unleashed"),
        test_card("Vincent's Limit Break"),
        # a step of an earthbend, and a blink that brings back no new card
        test_card("Rebellious Captives"),
        test_card("Long River Lurker"),
    ],
    ids=lambda v: v["name"],
)
def test_a_carrier_on_the_list_answers(card):  # invariant: read before
    assert _words(card) == {}


def test_a_half_the_second_cast_counts_is_read():
    """Moment of Glory's counters on each other creature, from the graveyard alone:
    its flashback figure reads them."""
    assert _words(test_card("Moment of Glory")) == {}
    row = card_row(test_card("Moment of Glory"), BOARDS["limited"])
    assert row.pop("figured")
    open_ = {w for a in ac.classify(row) for w in a.silent_words}
    assert open_ == {boost_impact.CONDITIONAL}


# invariant: open before and after: nothing may carry it
def test_a_half_its_second_cast_has_no_figure_for_stays_open():
    """Recursive Recruitment's counters from the graveyard count its cards, which
    nobody counts: the flashback gives no boost figure."""
    assert set(_words(test_card("Recursive Recruitment"))) == {"PutCounter/size"}


# invariant: holds the mend of the slice before against its old condition
def test_a_token_of_unread_size_opens_beside_a_sized_one():
    assert answers.NO_SIZE in _words(test_card("Ghalta and Mavren"))


#: The list, by carrier and carried family: it may only shrink.
CARRIERS = {
    ("leave", "boost"),
    ("taken", "boost"),
    ("protection", "boost"),
    ("enters", "boost"),
    ("made body", "enters"),
    ("leave", "enters"),
    ("draw", "leave"),
    ("draw", "enters"),
    ("mana", "enters"),
    ("body", "boost"),
    ("locks", "boost"),
}


def test_the_carriers_only_shrink():
    assert {(row[0], row[3]) for row in answers.CARRIES} <= CARRIERS
    assert len(answers.CARRIES) <= 13
    assert all(row[-1] for row in answers.CARRIES)
    shown = {one for row in answers.CARRIES for one in (*row[5], *row[6])}
    assert shown <= set(answers.SHOWS)
    assert arrivals_impact.LAND_PUT  # the words are read from their own modules
