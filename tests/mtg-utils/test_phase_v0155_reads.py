"""What phase v0.155.0 says itself, where a work-round of ours stood before, and the
reads that learned one of its new shapes (``docs/adr/0070/2027-01-01-phase-v0-155-0.md``)."""

import pytest

from mtg_utils._analysis.commander_need import commander_needs
from mtg_utils._analysis.links.ability_boost_impact import ANIMATION
from mtg_utils._analysis.links.gates import A_CHOSEN_NAME
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils._analysis.links.mana_use import ABILITIES
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.crosswalk.reads import (
    adds_creature_type,
    effect_reaches_permanent,
    tag_of,
)
from mtg_utils._card_ir.trees import _committed_schema, face_tree
from mtg_utils.testkit import test_card, test_phase_records, test_signals


def _trees(name: str) -> list:
    schema = _committed_schema()
    assert schema is not None
    return [face_tree(r, schema, oracle_id="") for r in test_phase_records(name)]


# invariant: a row of the bridge ledger served each until phase typed its clause
@pytest.mark.parametrize(
    ("name", "key", "scope"),
    [
        # the second halves of aftermath cards, of which phase had no record
        ("Appeal // Authority", "team_boost_or_grant", "you"),
        ("Commit // Memory", "card_draw_engine", "each"),
        ("Driven // Despair", "opponent_discard", "opponents"),
        ("Farm // Market", "card_draw_engine", "you"),
        ("Insult // Injury", "direct_damage", "you"),
        ("Insult // Injury", "removal", "you"),
        ("Leave // Chance", "card_draw_engine", "you"),
        ("Mouth // Feed", "card_draw_engine", "you"),
        ("Mouth // Feed", "draw_for_each", "you"),
        ("Onward // Victory", "keyword_grant_target", "you"),
        ("Prepare // Fight", "crime_makers", "you"),
        ("Prepare // Fight", "fight_makers", "you"),
        ("Spring // Mind", "card_draw_engine", "you"),
        ("Start // Finish", "sacrifice_outlets", "you"),
        ("Consign // Oblivion", "opponent_discard", "opponents"),
        # clauses it parked, dropped or misread
        ("Alpha Brawl", "crime_makers", "you"),
        ("Chaos Mutation", "cheat_into_play", "you"),
        ("Dearly Departed", "subtype_ref", "you"),
        ("Furygale Flocking", "keyword_bodies", "you"),
        ("Illusionist's Gambit", "extra_combats", "you"),
        ("Illusionist's Gambit", "pillowfort", "you"),
        ("Lightning Runner", "creatures_matter", "you"),
        ("Lightning Runner", "extra_combats", "you"),
        ("Naban, Dean of Iteration", "subtype_ref", "you"),
        ("Nim Deathmantle", "subtype_ref", "any"),
        ("Thoughtcutter Agent", "hand_disruption", "opponents"),
    ],
)
def test_phase_types_what_a_ledger_row_served(name, key, scope):
    assert (key, scope) in {(s.key, s.scope) for s in test_signals(name)}


# invariant: phase says it since v0.155.0, and the base has that pin
def test_copies_of_cards_are_no_copies_of_spells():
    """Uldaros Theorix: "Copy those cards. You may cast any number of spells ... from
    among the copies": phase's ``CastCopyOfCard`` since v0.155.0, as of Mizzix's
    Mastery. A ledger row read a spell copier off the words."""
    for name in ("Uldaros Theorix", "Mizzix's Mastery"):
        assert "spell_copy_makers" not in {s.key for s in test_signals(name)}


# invariant: phase says it since v0.155.0, and the base has that pin
@pytest.mark.parametrize("name", ["Mutavault", "Tenth District Hero"])
def test_becoming_a_creature_sets_the_card_types(name):
    """ "Becomes a ... creature": ``SetCardTypes`` where phase wrote ``AddType``."""
    statics = [s for t in _trees(name) for u in t.iter_units() for s in u.static_defs()]
    assert any(adds_creature_type(static) for static in statics)


def test_damage_for_each_card_in_that_players_hand():
    """Stormbreath Dragon: "it deals damage to each opponent equal to the number of
    cards in that player's hand": the hand is the ``ScopedPlayer``'s."""
    (link,) = card_life_links(test_card("Stormbreath Dragon"))
    assert (link.whose, link.board_count) == ("theirs", "their_hand")


@pytest.mark.parametrize(
    ("name", "counters"), [("Ancestral Vision", 4), ("Aeon Chronicler", "X")]
)
def test_how_many_time_counters_a_card_is_suspended_with(name, counters):
    """``Fixed{4}`` and ``X`` (CR 702.62a), a bare number before v0.155.0."""
    costs = [c for t in _trees(name) for c in t.card_alt_costs if c.kind == "suspend"]
    assert [c.cost.startswith(f"{counters}—") for c in costs] == [True]


def _left(name: str, family: str, board: str = "limited") -> set[str]:
    readout = card_readout(test_card(name), BOARDS[board])
    return {
        str(word) for f in readout.families if f.family == family for word in f.left
    }


# invariant: main said it too, when phase wrote one restriction there
@pytest.mark.parametrize(
    "name", ["Steelswarm Operator", "Shang-Chi, Master of Kung Fu"]
)
def test_mana_for_abilities_of_a_type_is_for_abilities(name):
    """ "Spend this mana only to activate abilities of artifact (creature) sources":
    phase writes ``ActivateOnly`` beside ``SpellTypeOrAbilityActivation``, and what
    both allow is an ability (CR 106.6)."""
    assert ABILITIES in _left(name, "mana")


# invariant: main said it too, when phase wrote no ``SetCardTypes`` there
def test_becoming_a_dragon_creature_is_an_animation():
    """Sarkhan, the Dragonspeaker's +1: "becomes a legendary 4/4 red Dragon creature"
    (CR 205.1a), not a save of a creature there already."""
    words = _left("Sarkhan, the Dragonspeaker", "boosts")
    assert words == {ANIMATION}


@pytest.mark.parametrize(
    ("name", "family"),
    [
        ("Silverquill Silencer", "card draw"),
        ("Silverquill Silencer", "life"),
        ("Kai Winn, Faithless Leader", "life"),
        ("Curse of Silence", "card draw"),
        ("Double Stroke", "effect events"),
    ],
)
def test_a_chosen_name_is_counted_by_nobody(name, family):
    """ "Casts a spell with the chosen name" (phase's ``HasChosenName``): no file counts
    how often that name comes up, so the line is unsized and never covered, where it
    read as any spell."""
    readout = card_readout(test_card(name), BOARDS["brawl"])
    assert A_CHOSEN_NAME in _left(name, family, "brawl")
    assert readout.coverage != "covered"


def _figures(name: str, family: str, board: str = "brawl") -> dict[str, float]:
    readout = card_readout(test_card(name), BOARDS[board])
    return {
        g.part: g.value
        for f in readout.families
        if f.family == family
        for g in f.figures
    }


# invariant: main read them as yours, when phase named the graveyard on the move
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # it moves a card at most once a turn it is out, on the turns you discard a
        # nonland card: more than a fifth of a card a copy, not two
        ("Conspiracy Theorist", 0.2, 1.5),
        # it must come through an attack with its control token first: seldom
        ("Goramou the Coral-Taken", 0.01, 0.3),
    ],
)
def test_the_card_chosen_from_your_graveyard_is_yours(name, low, high):
    """The card is chosen from YOUR graveyard and then exiled ("it"): no player's
    graveyard the ability aims at."""
    figures = _figures(name, "graveyard")
    assert set(figures) == {"yours"}
    assert low < figures["yours"] < high


# invariant: main had the need, when phase wrote the mana value on ``affected``
def test_the_spells_a_commander_asks_for_by_mana_value():
    """Thryx, the Sudden Storm: "Spells you cast with mana value 5 or greater cost
    {1} less to cast and can't be countered"."""
    labels = [
        need.label for need in commander_needs([test_card("Thryx, the Sudden Storm")])
    ]
    assert "spells at 5+ mana" in labels


# invariant: main held the three below too; each was a guard no test held
def test_one_of_two_chosen_creatures_is_not_taken_for_the_one_hit():
    """Beastie Beatdown: "choose target creature you control and target creature an
    opponent controls": of two targets the shared reach read takes neither."""
    (tree,) = _trees("Beastie Beatdown")
    hits = [
        (clause.node, unit.node)
        for unit in tree.iter_units()
        for clause in unit.effects
        if tag_of(clause.node) == "DealDamage"
    ]
    assert hits
    assert not any(effect_reaches_permanent(node, root) for node, root in hits)


# invariant: as above
@pytest.mark.parametrize(
    "name",
    [
        "Hela, Mistress of Darkness // Dark Tutor",
        "Kefka, Court Mage // Kefka, Ruler of Ruin",
    ],
)
def test_life_lost_on_your_turn_is_no_need_of_their_turns(name):
    """ "Whenever a player (an opponent) loses life during your turn"."""
    labels = {need.label for need in commander_needs([test_card(name)])}
    assert "life loss on opponents' turns" not in labels
    assert "life_lost makers" in labels


# invariant: as above
@pytest.mark.parametrize("name", ["Dream Trawler", "Icehide Troll"])
@pytest.mark.parametrize("board", ["limited", "brawl"])
def test_tap_it_after_a_save_of_its_own_taps_itself(name, board):
    """ "This creature gains hexproof (indestructible) until end of turn. Tap it.":
    the card itself, once for each use of the save, which is bought when the creature
    is threatened: more than one time in five a copy, not once."""
    assert (
        0.2 < _figures(name, "effect events", board)["SetTapState/itself: yours"] < 1.0
    )


# invariant: main said it too, when phase wrote no ``SetCardTypes`` there
def test_creatures_that_become_other_creatures_are_no_animation():
    """Polymorphist's Jest: "each creature target player controls ... becomes a blue
    Frog with base power and toughness 1/1": creatures already."""
    assert ANIMATION not in _left("Polymorphist's Jest", "boosts")
