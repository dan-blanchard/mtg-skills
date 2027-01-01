"""What phase v0.155.0 says itself, where a work-round of ours stood before, and the
reads that learned one of its new shapes (``docs/adr/0070/2027-01-01-phase-v0-155-0.md``)."""

import pytest

from mtg_utils._analysis.links.ability_boost_impact import ANIMATION
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils._analysis.links.mana_use import ABILITIES
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.crosswalk.reads import adds_creature_type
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


def _left(name: str, family: str) -> set[str]:
    readout = card_readout(test_card(name), BOARDS["limited"])
    return {str(word) for f in readout.families if f.family == family for word in f.left}


# invariant: main said it too, when phase wrote one restriction there
@pytest.mark.parametrize("name", ["Steelswarm Operator", "Shang-Chi, Master of Kung Fu"])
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
