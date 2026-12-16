"""The cost-change number (ADR-0070's amendment "the cost-change number"):
``mana_saved(card, board, deck=)``, the mana a card's cost changes are worth to its
controller over a game, per seen copy, by part, each with a status. Read on real cards
from the testkit, against the board's own inputs. Nothing reads it yet."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from mtg_utils._analysis.links import cost_impact
from mtg_utils._analysis.links.cost_changes import card_cost_links
from mtg_utils._analysis.links.cost_impact import (
    ABILITIES_UNREAD,
    CEILING,
    COLOURED_ONLY,
    COUNTED,
    MINIMUM,
    NO_GROUP,
    NO_OPPOSING_CASTS,
    OWN_ARRIVAL_CAST_TURN,
    OWN_ARRIVAL_COMMANDER,
    OWN_ARRIVAL_CURVE_CAP,
    OWN_ARRIVAL_UNPRICED,
    PAYS_INSTEAD_CURVE_CAP,
    RATE_POPULATION,
    group,
    link_status,
    mana_saved,
)
from mtg_utils._analysis.links.impact import (
    BOARDS,
    _figure,
    printed_value,
    stays_as,
    turn_weights,
    use_turns,
)
from mtg_utils.testkit import test_card

COMMANDER = BOARDS["commander"]
BRAWL = BOARDS["brawl"]


def _casts(name: str, which: str, board: object) -> float:
    """Your casts of a group's spells over the card's stay, by hand: the turns it
    is out (W) and the share of games a copy arrives (A); the arrival turn at the
    group's arrival rate, the turns after at its rate per turn out."""
    card = test_card(name)
    rates = _figure("cast_trigger", which)
    per_turn = rates["per_turn_out"]["value"]
    arrival = rates["arrival_round"]["value"]
    out = sum(w for _t, w in turn_weights(printed_value(card), board, stays_as(card)))
    arrived = sum(
        n
        for _t, n in use_turns(
            "triggered:cast_spell",
            printed_value(card),
            board,
            repeatable=True,
            rate=0.0,
            arrival_rate=1.0,
            stays=stays_as(card),
        )
    )
    return arrived * arrival + (out - arrived) * per_turn


@pytest.mark.parametrize("board", [COMMANDER, BRAWL])
def test_a_colour_reducer_saves_its_amount_per_matching_cast(board):
    # "Red spells you cast cost {1} less to cast": a narrow group's casts
    got = mana_saved(test_card("Ruby Medallion"), board).yours
    assert got.value == pytest.approx(_casts("Ruby Medallion", "narrow", board))
    assert got.status == "stated"
    assert CEILING in got.why


def test_a_typed_reducer_reads_the_broad_group():
    (link,) = card_cost_links(test_card("Goblin Electromancer"))
    assert group(link) == "broad"
    got = mana_saved(test_card("Goblin Electromancer"), COMMANDER).yours
    assert got.value == pytest.approx(
        _casts("Goblin Electromancer", "broad", COMMANDER)
    )


def test_a_tribal_reducer_is_narrow():
    reducer = next(
        x for x in card_cost_links(test_card("Goblin Warchief")) if x.what == "spells"
    )
    assert group(reducer) == "narrow"
    got = mana_saved(test_card("Goblin Warchief"), BRAWL).yours
    assert got.value == pytest.approx(_casts("Goblin Warchief", "narrow", BRAWL))


def test_a_symmetric_reducer_keeps_theirs_apart_and_unsized():
    got = mana_saved(test_card("Helm of Awakening"), COMMANDER)
    assert got.yours.value == pytest.approx(
        _casts("Helm of Awakening", "broad", COMMANDER)
    )
    assert got.theirs.status == "unsized"
    assert got.theirs.why == (NO_OPPOSING_CASTS,)


def test_a_one_shot_is_once_a_use():
    # "the next spell you cast this turn costs {1} less", on each attack: at most
    # one matching cast that turn, times its uses and the delivered share
    got = mana_saved(test_card("Hardened Berserker"), COMMANDER).yours
    assert 0 < got.value < 1
    plain = mana_saved(test_card("Ruby Medallion"), COMMANDER).yours.value
    assert got.value < plain


def test_a_tax_on_your_own_spells_is_negative():
    got = mana_saved(test_card("Jade Leech"), COMMANDER).tax_yours
    assert got.value == pytest.approx(-_casts("Jade Leech", "narrow", COMMANDER))
    assert got.value < 0


def test_a_tax_on_opponents_is_unsized():
    got = mana_saved(test_card("Aura of Silence"), COMMANDER)
    assert got.tax_theirs.status == "unsized"
    assert got.tax_theirs.why == (NO_OPPOSING_CASTS,)
    assert got.yours.status == ""
    assert got.tax_yours.status == ""


def test_a_symmetric_tax_costs_you_too():
    # "Noncreature spells cost {1} more to cast": every player's, so your own
    # noncreature casts pay it as a tax on you (the coordinator's G188); the
    # opponents' share stays unsized
    got = mana_saved(test_card("Thalia, Guardian of Thraben"), COMMANDER)
    mine = -_casts("Thalia, Guardian of Thraben", "broad", COMMANDER)
    assert got.tax_yours.value == pytest.approx(mine)
    assert got.tax_yours.value < 0
    assert CEILING not in got.tax_yours.why
    assert RATE_POPULATION in got.tax_yours.why
    assert got.tax_theirs.why == (NO_OPPOSING_CASTS,)
    # a floor ("costs at least three mana") needs the spells' own costs
    floor = mana_saved(test_card("Trinisphere"), COMMANDER).tax_yours
    assert floor.status == "unsized"
    assert floor.why == (MINIMUM,)


def test_an_ability_reducer_is_unsized_and_counts_the_decks_abilities():
    alone = mana_saved(test_card("Training Grounds"), COMMANDER).abilities
    assert alone.status == "unsized"
    assert alone.why == (ABILITIES_UNREAD,)
    deck = [test_card(n) for n in ("Mother of Runes", "Grizzly Bears")]
    held = mana_saved(test_card("Training Grounds"), COMMANDER, deck=deck).abilities
    assert held.value == 0
    assert "deck cards holding a touched ability: 1" in held.why


@pytest.mark.parametrize(
    ("name", "why"),
    [
        ("Blasphemous Act", OWN_ARRIVAL_CAST_TURN),
        ("Ghalta, Primal Hunger", OWN_ARRIVAL_COMMANDER),
        ("Frogmite", OWN_ARRIVAL_CURVE_CAP),
        ("Stoke the Flames", PAYS_INSTEAD_CURVE_CAP),
        ("Treasure Cruise", PAYS_INSTEAD_CURVE_CAP),
        ("Patron of the Kitsune", OWN_ARRIVAL_UNPRICED),
    ],
)
def test_a_cards_own_discount_is_its_arrival(name, why):
    got = mana_saved(test_card(name), COMMANDER)
    assert got.own_arrival.value == 0
    assert got.own_arrival.why == (why,)
    assert got.yours.status == ""


def test_a_condition_reads_the_one_condition_value():
    # "During turns other than yours, spells you cast cost {1} less to cast"
    got = mana_saved(test_card("Geyser Drake"), COMMANDER).yours
    plain = _casts("Geyser Drake", "broad", COMMANDER)
    assert got.value == pytest.approx(plain * _figure("condition", "value"))


def test_a_counted_amount_and_an_unplaced_narrowing_are_unsized():
    got = mana_saved(test_card("Animar, Soul of Elements"), COMMANDER).yours
    assert got.status == "unsized"
    assert got.why == (COUNTED,)
    (tax,) = card_cost_links(test_card("Terror of the Peaks"))
    assert group(tax) == ""
    assert NO_GROUP.startswith("unsized")


def test_the_module_holds_no_number_but_zero_and_one():
    tree = ast.parse(Path(cost_impact.__file__).read_text())
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, int | float)
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Ruby Medallion", ""),
        ("Blasphemous Act", OWN_ARRIVAL_CAST_TURN),
        ("Ghalta, Primal Hunger", OWN_ARRIVAL_COMMANDER),
        ("Frogmite", OWN_ARRIVAL_CURVE_CAP),
        ("Training Grounds", ABILITIES_UNREAD),
        ("Aura of Silence", NO_OPPOSING_CASTS),
        ("Thalia, Guardian of Thraben", ""),
        ("Animar, Soul of Elements", COUNTED),
    ],
)
def test_a_links_status_word_is_read_off_its_facts(name, word):
    # the word the coverage rows give a link the number leaves at 0
    first = next(
        x for x in card_cost_links(test_card(name)) if x.verb != "AbilityCostReduction"
    )
    assert link_status(first) == word


def test_a_keyword_link_names_its_keyword():
    (link,) = card_cost_links(test_card("Frogmite"))
    assert link.ability == "Frogmite|kw:Affinity"


@pytest.mark.parametrize(
    ("name", "group_of"),
    [("Highspire Bell-Ringer", "narrow"), ("Melek, Reforged Researcher", "narrow")],
)
def test_the_nth_spell_each_turn_is_a_narrowing_not_a_condition(name, group_of):
    # "The second spell you cast each turn costs {1} less": which spell it
    # touches, the narrow group as for a cast trigger (reads.cast_trigger_breadth),
    # no condition value
    (link,) = card_cost_links(test_card(name))
    assert "NthSpellThisTurn" in link.narrowed
    assert not link.conditional
    assert group(link) == group_of
    got = mana_saved(test_card(name), COMMANDER).yours
    amount = link.amount or 0
    assert got.value == pytest.approx(amount * _casts(name, group_of, COMMANDER))


def test_a_reduction_of_coloured_mana_alone_is_unsized():
    # "Spells of the chosen type you cast cost {W}{U}{B}{R}{G} less to cast.
    # This effect reduces only the amount of colored mana you pay": it saves at
    # most each spell's coloured mana, which no input holds
    (link,) = card_cost_links(test_card("Morophon, the Boundless"))
    assert link.coloured_only
    got = mana_saved(test_card("Morophon, the Boundless"), COMMANDER).yours
    assert got.status == "unsized"
    assert got.why == (COLOURED_ONLY,)
