"""The cost-change family (ADR-0070's amendment "the cost-change family's links"): one
:class:`CostLink` per way a card's own text changes what a spell or an ability costs,
read on real cards from the testkit. Facts only; nothing reads them yet."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mtg_utils import commander_cost
from mtg_utils._analysis.links.cost_changes import (
    EFFECT_READS,
    KEYWORD_READS,
    NO_COST_EFFECTS,
    NO_COST_KEYWORDS,
    NO_COST_STATIC_MODES,
    OTHER_COSTS,
    STATIC_READS,
    UNREAD_COST_EFFECTS,
    UNREAD_COST_KEYWORDS,
    UNREAD_COST_STATIC_MODES,
    CostLink,
    card_cost_links,
)
from mtg_utils._analysis.links.labels import (
    discounts_itself,
    pays_instead,
    reduces_everyones_costs,
    reduces_your_costs,
    taxes_opponents,
    taxes_you,
)
from mtg_utils._card_ir.mirror import EFFECT_VARIANTS
from mtg_utils._card_ir.oracle.slots import OUR_EFFECTS
from mtg_utils.testkit import test_card

_FIXTURES = Path(__file__).parents[1] / "fixtures"
_SCHEMA = _FIXTURES / "phase_mirror_schema.json"


def _links(name: str) -> tuple[CostLink, ...]:
    return card_cost_links(test_card(name))


def _one(name: str) -> CostLink:
    (link,) = _links(name)
    return link


def test_every_phase_effect_is_classified():
    read, unread, none = EFFECT_READS, set(UNREAD_COST_EFFECTS), NO_COST_EFFECTS
    assert not read & unread
    assert not read & none
    assert not unread & none
    assert read | unread | none == {*EFFECT_VARIANTS, *OUR_EFFECTS}


def test_every_data_carrying_static_mode_is_classified():
    modes = set(json.loads(_SCHEMA.read_text())["variants"]["mode"])
    read, unread = STATIC_READS, set(UNREAD_COST_STATIC_MODES)
    assert not read & unread
    assert not read & NO_COST_STATIC_MODES
    assert not unread & NO_COST_STATIC_MODES
    assert read | unread | NO_COST_STATIC_MODES == modes


def test_a_medallion_reduces_your_spells_of_one_colour():
    link = _one("Ruby Medallion")
    assert (link.what, link.whose, link.direction) == ("spells", "yours", "reduce")
    assert (link.amount, link.amount_kind) == (1, "fixed")
    assert link.narrowed == ("HasColor:Red",)
    assert link.delivery == "static"
    assert reduces_your_costs(link)
    assert not discounts_itself(link)
    assert not reduces_everyones_costs(link)


def test_a_typed_reducer_names_its_spell_types():
    link = _one("Goblin Electromancer")
    assert link.types == ("Instant", "Sorcery")
    assert reduces_your_costs(link)


def test_a_symmetric_reducer_is_a_view_of_its_own():
    # "Spells cost {1} less to cast": every player's alike, not a reduction of
    # your own as a player reads it (the coordinator's G184)
    link = _one("Helm of Awakening")
    assert link.whose == "each"
    assert link.symmetric
    assert reduces_everyones_costs(link)
    assert not reduces_your_costs(link)
    assert not taxes_opponents(link)


def test_a_for_each_self_discount_is_the_shared_read():
    # "This spell costs {1} less to cast for each creature on the battlefield":
    # the card's own spell, counted, priced by the read commander_cost and
    # cast_turn take (commander_cost.discount_from_node)
    card = test_card("Blasphemous Act")
    link = _one("Blasphemous Act")
    assert (link.what, link.lasts) == ("itself", "its_cast")
    assert link.amount_kind == "counted"
    assert link.counts == "ObjectCount:any:Creature"
    assert discounts_itself(link)
    assert not reduces_your_costs(link)
    read = commander_cost.read_self_discount(card)
    assert isinstance(read, commander_cost.SelfDiscount)
    assert link.self_read == "count:Creature"
    assert link.amount == read.per_unit


def test_affinity_is_a_counted_reduction_of_its_own_spell():
    link = _one("Frogmite")
    assert (link.verb, link.rule) == ("Affinity", "702.41a")
    assert (link.what, link.direction, link.amount_kind) == (
        "itself",
        "reduce",
        "counted",
    )
    assert link.counts == "ObjectCount:You:Artifact"
    assert discounts_itself(link)


@pytest.mark.parametrize(
    ("name", "spends"),
    [("Stoke the Flames", "untapped_creature"), ("Treasure Cruise", "graveyard_card")],
)
def test_a_pay_instead_keyword_says_what_it_spends(name, spends):
    link = _one(name)
    assert link.direction == "pay_instead"
    assert link.spends == spends
    assert pays_instead(link)
    assert not discounts_itself(link)


def test_a_tax_on_every_players_spells():
    link = _one("Thalia, Guardian of Thraben")
    assert (link.whose, link.direction, link.amount) == ("each", "raise", 1)
    assert link.narrowed == ("Non:Creature",)
    assert taxes_opponents(link)
    assert not reduces_your_costs(link)


def test_a_one_shot_reduction_of_the_next_spell():
    link = _one("Hardened Berserker")
    assert (link.verb, link.lasts) == ("ReduceNextSpellCost", "next_spell")
    assert link.delivery == "triggered:attacks"
    assert link.repeatable
    assert reduces_your_costs(link)


def test_an_ability_cost_reducer_with_a_floor():
    # "Activated abilities of creatures you control cost {2} less to activate.
    # This effect can't reduce the mana in that cost to less than one mana."
    link = _one("Training Grounds")
    assert (link.what, link.amount, link.floor) == ("abilities", 2, 1)
    assert link.types == ("Creature",)
    assert reduces_your_costs(link)


def test_a_named_ability_and_an_abilitys_own_discount():
    # "Cycling abilities you activate cost {2} less": the activator is you
    cycling = _one("Fluctuator")
    assert (cycling.what, cycling.whose) == ("ability:cycling", "yours")
    own = _one("Boseiju, Who Endures")
    assert (own.what, own.amount_kind) == ("its_ability", "counted")
    assert own.counts.endswith("HasSupertype:Legendary")
    assert discounts_itself(own)


def test_without_paying_its_mana_cost_saves_the_whole_of_it():
    # an alternative cost (CR 118.9), not a reduction: a link of its own rule and verb,
    # read at the greatest measured cut (row R2C.free.e9)
    link = _one("Omniscience")
    assert (link.rule, link.verb) == ("118.9", "CastFromHandFree")
    assert (link.what, link.whose, link.direction) == ("spells", "yours", "reduce")


def test_a_discount_handed_to_other_cards_is_not_the_cards_own():
    # "each card you own with {X} in its mana cost perpetually gains 'This spell
    # costs {1} less to cast'": those cards' spells, not this card's
    link = _one("Scalar Scholar")
    assert (link.what, link.whose, link.lasts) == ("spells", "yours", "granted")
    assert "Granted" in link.narrowed
    assert not discounts_itself(link)


def test_the_zone_a_spell_is_cast_from_narrows_it():
    # "Spells you cast from your graveyard cost {1} less to cast"
    link = next(x for x in _links("Gravebreaker Lamia") if x.what == "spells")
    assert "From:Graveyard" in link.narrowed


def test_every_keyword_is_classified():
    # the keyword roster is a gate: every keyword phase's schema names and every
    # keyword on a snapshot card's phase record is read, unread with a reason,
    # or no cost change, so a new cost keyword fails until it is classified
    read, unread = {*KEYWORD_READS, *OTHER_COSTS}, set(UNREAD_COST_KEYWORDS)
    assert not read & unread
    assert not read & NO_COST_KEYWORDS
    assert not unread & NO_COST_KEYWORDS
    schema = json.loads(_SCHEMA.read_text())["variants"]
    named = set(schema["keywords"]) | set(schema["keyword"])
    cards = json.loads((_FIXTURES / "card_snapshot.json").read_text())["cards"]
    for entry in cards.values():
        for record in entry.get("phase_records") or ():
            for keyword in record.get("keywords") or ():
                named.add(next(iter(keyword)) if isinstance(keyword, dict) else keyword)
    assert named <= read | unread | NO_COST_KEYWORDS


@pytest.mark.parametrize(
    ("name", "verb", "spends"),
    [
        ("Patron of the Kitsune", "Offering", "sacrifice:Fox"),
        ("Elder Deep-Fiend", "Emerge", "sacrifice:Creature"),
    ],
)
def test_a_sacrifice_reduces_the_total_cost(name, verb, spends):
    # offering (CR 702.48a) and emerge (CR 702.119a): the total cost reduced by
    # the sacrificed permanent's mana value (the coordinator's G184)
    link = _one(name)
    assert (link.verb, link.what, link.direction) == (verb, "itself", "reduce")
    assert (link.amount_kind, link.counts) == ("sacrificed", "SacrificedManaValue")
    assert link.spends == spends
    assert discounts_itself(link)


def test_strive_raises_its_own_cost_per_extra_target():
    link = _one("Ajani's Presence")
    assert (link.verb, link.what, link.direction) == ("Strive", "itself", "raise")
    assert (link.amount, link.shards) == (2, ("White",))
    assert link.counts == "TargetsBeyondFirst"
    assert not discounts_itself(link)


def test_an_auras_reduction_is_the_attached_objects_alone():
    # "Enchanted artifact's activated abilities cost {2} less": the one artifact
    # it enchants, not every artifact
    link = _one("Power Artifact")
    assert link.whose == "attached"
    assert "Attached" in link.narrowed
    assert not reduces_your_costs(link)


def test_phases_catch_all_static_modes_are_unread():
    # a cost change can hide in a static phase does not type
    assert {"Other", "Unknown"} <= set(UNREAD_COST_STATIC_MODES)
    assert not {"Other", "Unknown"} & NO_COST_STATIC_MODES


def test_a_symmetric_tax_stays_a_tax_on_opponents():
    link = _one("Thalia, Guardian of Thraben")
    assert link.symmetric
    assert taxes_opponents(link)


def test_a_raise_on_your_own_spells_is_a_tax_on_you():
    link = _one("Jade Leech")
    assert (link.whose, link.direction) == ("yours", "raise")
    assert taxes_you(link)
    assert not taxes_opponents(link)


def test_a_permitted_raise_on_an_opponents_card_taxes_them():
    # "its owner may play it. A spell cast this way costs {2} more": the card
    # came from target opponent's hand
    link = _one("Elite Spellbinder")
    assert (link.whose, link.permitted_side) == ("permitted", "theirs")
    assert taxes_opponents(link)
    own = _one("Urianger Augurelt")
    assert own.permitted_side == ""
    assert not taxes_opponents(own)


@pytest.mark.parametrize("name", ["Ghostly Prison", "Smothering Tithe"])
def test_a_cost_to_attack_and_a_punisher_are_no_cost_change(name):
    # a cost to attack (CR 508.1h) and "that player may pay {2}. If the player
    # doesn't, …" (CR 118.12) change no spell's or ability's cost
    assert _links(name) == ()


@pytest.mark.parametrize(
    ("name", "turns"),
    [
        ("Geyser Drake", "other"),
        ("Tithe Taker", "own"),
        ("Helm of Awakening", ""),
    ],
)
def test_a_window_of_whose_turn_is_a_fact_not_a_condition(name, turns):
    # "During turns other than yours" (phase's Not DuringYourTurn) and "during
    # your turn" (DuringYourTurn): which turns the change holds on, by structure
    link = next(x for x in card_cost_links(test_card(name)) if x.what == "spells")
    assert link.turns == turns
    assert not link.conditional


@pytest.mark.parametrize(
    ("name", "names", "player"),
    [
        ("Disruptor Flute", True, False),
        ("Curse of Silence", True, True),
        ("Thalia, Guardian of Thraben", False, False),
    ],
)
def test_a_card_name_choice_and_an_aura_on_a_player_are_link_facts(name, names, player):
    # phase's Choose of a CardName anywhere on the card; an enchant filter that
    # is a player (CR 702.5d)
    link = next(x for x in card_cost_links(test_card(name)) if x.what == "spells")
    assert link.names_a_card is names
    assert link.on_a_player is player


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize(
    ("name", "spell"),
    [("Sparks Ablaze", True), ("Ruby Medallion", False)],
)
def test_a_line_of_an_instant_or_sorcery_says_so(name, spell):
    # an instant's or sorcery's abilities usually function only while it is on
    # the stack (CR 113.6): the face's own card types
    link = next(x for x in card_cost_links(test_card(name)) if x.what == "spells")
    assert link.on_a_spell is spell
