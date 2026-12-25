"""Packet p4-effects: clauses phase parks, said in words it types or filed by the ledger,
and a spell of the hand cast for nothing. Each figure is worked by hand from the printed
card and the board's pinned rates (``impact/round-2/figures.md``), a tenth either way."""

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import having
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.takes import card_take_links
from mtg_utils._analysis.links.takes_impact import creatures_taken
from mtg_utils._card_ir import unit_text
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


def _figures(card, family):
    fam = {f.name: f for f in (*fm.FAMILIES, *fm.CARD_FAMILIES)}[family]
    return {f.part: f.value for f in fam.read(card, LIMITED, None)}


def _classes(name):
    row = fm.card_row(test_card(name), LIMITED)
    return {(a.face, a.unit): a for a in ac.classify(row)}


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # .92 turns out, .55 instants and sorceries a turn in SOS, 1.8 saved each
        ("Zaffai and the Tempests", "cost", "yours", 0.83, 1.01),
        # .789 entries x .915 for a target found and not answered; the body gone is an
        # average one of power 2 or less, for the share of its turns the Rangers stay
        # x .83: one of mana value 3 or less is there (shapes-7, br)
        ("Rangers of Ithilien", "taken", "theirs: taken", 0.54, 0.66),
        ("Rangers of Ithilien", "taken", "theirs: the body gone", 4.0, 4.9),
        # deathtouch for itself .387, and for all at the .18 to .25 of enterings that are
        # a turn's second: .189
        ("Venom Connoisseur", "boost", "yours", 0.52, 0.63),
        # .73 entries x .58 with such a card in your graveyard
        ("Shiko, Paragon of the Way", "draw", "yours", 0.38, 0.47),
        # .398 casts on a turn something left (turn_events' as_cast) x .95 x the chance
        # that the turn before left an instant or sorcery of mana value 2 or less (.65
        # of those there by then): .167
        ("Roving Actuator", "draw", "yours", 0.15, 0.185),
    ],
)
def test_the_hand_figures(name, family, part, low, high):
    assert low < _figures(test_card(name), family)[part] < high


@pytest.mark.parametrize(
    "name",
    [
        "Rangers of Ithilien",
        "Archmage's Charm",
        "Cytoplast Manipulator",
        "Venom Connoisseur",
        "Shiko, Paragon of the Way",
        "Roving Actuator",
        "Mizzix's Mastery",
    ],
)
# invariant: the cards left in this list read the same on the base
def test_no_line_of_the_card_is_open(name):
    left = [a for a in _classes(name).values() if a.cls in (ac.D, ac.E) or a.silent]
    assert left == []


def test_a_look_whose_rest_nobody_types_stays_parked():
    """The play beside the look (Case of the Locked Hothouse) or the sentence's other
    look (Lens of Clarity) is in no tree: the line says so."""
    for name in ("Case of the Locked Hothouse", "Lens of Clarity"):
        marks = [
            clause[0]
            for tree in trees_for(test_card(name))
            for unit in tree.units
            for clause in unit_text.parked_clauses(unit)
        ]
        assert marks == [unit_text.LOOK_DROPPED], name


def test_a_take_told_against_the_cards_own_power():
    """ "Less than this creature's power" is one less than its printed power, "lesser
    power" the same; a bound the card does not set is no such take."""
    over = {
        name: [lk.over_own for lk in card_take_links(test_card(name))]
        for name in ("Vodalian Mindsinger", "Rangers of Ithilien", "Mind Flayer")
    }
    assert over == {
        "Vodalian Mindsinger": [-1],
        "Rangers of Ithilien": [-1],
        "Mind Flayer": [None],
    }


def test_a_smaller_creature_taken_is_worth_less():
    """A take each: the body of power 2 or less against the average creature's."""
    small, any_ = (
        creatures_taken(test_card(name), LIMITED)
        for name in ("Rangers of Ithilien", "Mind Flayer")
    )
    assert small.gone / small.events < any_.gone / any_.events


def test_the_attacker_a_spell_arms_is_yours():
    """The player its trigger damages is an opponent: nothing of yours is destroyed.
    An Aura on a creature of either side keeps both."""
    whose = {
        name: {lk.whose for lk in card_leave_links(test_card(name))}
        for name in ("Dreadmaw's Ire", "Inevitable End")
    }
    assert whose["Dreadmaw's Ire"] == {"theirs"}
    assert "either" in whose["Inevitable End"]


def test_the_second_time_in_a_turn_is_counted_for_what_enters_alone():
    """On own turn 5, .8405 creatures enter and .656 turns see one: .22 of them are not
    the first. A third use of an activated ability is counted by no file."""
    assert having.second_share("Creature", 5) == pytest.approx(0.2196, abs=0.001)
    assert having.second_share("Creature", 1) == 0
    second = card_boost_links(test_card("Venom Connoisseur"))
    third = card_boost_links(test_card("Inner-Flame Igniter"))
    assert "Creature" in {lk.second_of for lk in second}
    assert {lk.second_of for lk in third} == {""}


def test_a_copied_card_is_a_card_once():
    """The draw number holds the copy cast for free, and no event line beside it; a copy
    of any player's card, or of several, stays open."""
    row = fm.card_row(test_card("Shiko, Paragon of the Way"), LIMITED)
    families = [lk["family"] for u in row["units"] for lk in u["links"]]
    assert families.count("draw") == 1
    assert "effect_events" not in families
    for name in ("Reenact the Crime", "Baron Helmut Zemo"):
        assert _classes(name)[name, 0].cls == ac.D


def test_a_size_set_that_only_a_word_answers_is_open():
    """Water Wings: the protection number reads the hexproof, the size it sets has the
    boost family's word and no figure (a word is no answer, G745), and the flying
    beside the hexproof is no save for it to hold."""
    silent = {name for a in _classes("Water Wings").values() for name in a.silent}
    assert silent == {
        "GenericEffect/AddKeyword",
        "GenericEffect/SetPower",
        "GenericEffect/SetToughness",
    }
