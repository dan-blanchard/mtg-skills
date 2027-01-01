"""The mana family of derived links (``_analysis.links.mana``) and its label
(``links.labels.makes_mana``), on real cards (ADR-0056). A link is facts; the
label asks only whether a card's own text can make mana or a land available to
its controller."""

from __future__ import annotations

import re

import pytest

from mtg_utils._analysis.links import mana
from mtg_utils._analysis.links.labels import makes_mana, ramp_links
from mtg_utils._analysis.links.mana import (
    EFFECT_KINDS,
    KEYWORD_MANA,
    KINDS,
    MANA_TOKENS,
    NO_MANA_EFFECTS,
    UNREAD_MANA_EFFECTS,
    WORTH_MANA_EFFECTS,
    ManaLink,
    card_mana_links,
)
from mtg_utils._card_ir.mirror import EFFECT_VARIANTS
from mtg_utils._card_ir.oracle.slots import OUR_EFFECTS
from mtg_utils.testkit import test_card


def _links(name: str) -> tuple[ManaLink, ...]:
    return card_mana_links(test_card(name))


def _one(name: str) -> ManaLink:
    (link,) = _links(name)
    return link


# ── the roster gate ────────────────────────────────────────────────────────────


def test_every_phase_effect_is_classified():
    """phase's ``Effect`` enum is closed: each variant is read as a way to make
    mana or a land, is known to make one by a way not read yet, is worth mana
    but belongs to a later label (a cost reduction, a free cast, an untap), or
    makes neither. A new variant fails here until someone classifies it."""
    tables = [
        set(EFFECT_KINDS),
        set(UNREAD_MANA_EFFECTS),
        set(WORTH_MANA_EFFECTS),
        set(NO_MANA_EFFECTS),
    ]
    for i, one in enumerate(tables):
        for other in tables[i + 1 :]:
            assert not one & other
    assert set().union(*tables) == {*EFFECT_VARIANTS, *OUR_EFFECTS}
    assert set(EFFECT_KINDS.values()) <= set(KINDS)


def test_every_rule_row_cites_its_defining_subrule():
    """A predefined token's row cites its own 111.10 subrule and a keyword's
    its 702 subrule, so a row can be checked against ``rules-lookup``."""
    for row in MANA_TOKENS.values():
        assert re.fullmatch(r"CR 111\.10[a-z]", row.rule)
        assert row.makes in ("mana", "land")
    for rule, delivery, lasts, _colors in KEYWORD_MANA.values():
        assert re.fullmatch(r"CR 702\.\d+[a-z]", rule)
        assert delivery.startswith("triggered:")
        assert lasts in ("step", "combat", "turn")


# ── kind: mana ─────────────────────────────────────────────────────────────────


def test_a_mana_rock_taps_for_its_mana_every_turn():
    link = _one("Sol Ring")
    assert (link.kind, link.whose, link.amount, link.mana_in, link.net) == (
        "mana",
        "yours",
        2,
        0,
        2,
    )
    assert (link.delivery, link.repeatable, link.tap) == ("activated", True, True)
    assert (link.lasts, link.restricted, link.counted) == ("step", "", False)
    assert link.colors == 0  # colorless
    assert makes_mana(link)


def test_a_mana_dork_taps_and_so_waits_out_summoning_sickness():
    link = _one("Llanowar Elves")
    assert link.tap
    assert link.repeatable
    assert (link.amount, link.colors) == (1, 1)


def test_a_filter_adds_no_more_than_it_asks_and_is_in_the_label():
    """Prophetic Prism's "{1}, {T}: Add one mana of any color": net 0. The
    label asks only whether it makes mana; net mana is a row's condition."""
    link = _one("Prophetic Prism")
    assert (link.amount, link.mana_in, link.net, link.colors) == (1, 1, 0, 5)
    assert makes_mana(link)


def test_a_ritual_is_a_spell_whose_mana_in_is_its_own_cost():
    link = _one("Dark Ritual")
    assert (link.delivery, link.repeatable) == ("spell", False)
    assert (link.amount, link.mana_in, link.net) == (3, 1, 2)


def test_mana_each_player_adds_is_everyones():
    """Mana Flare: "Whenever a player taps a land for mana, that player
    adds …" — every player, you among them."""
    link = _one("Mana Flare")
    assert link.whose == "each"
    assert link.delivery == "triggered:tapsformana"
    assert link.colors is None  # the type the land produced
    assert makes_mana(link)


def test_an_aura_on_a_land_adds_for_that_lands_controller():
    link = _one("Wild Growth")
    assert link.whose == "either"  # "Enchant land": anyone's
    assert link.delivery == "triggered:tapsformana"
    assert makes_mana(link)


def test_firebending_mana_lasts_until_end_of_combat():
    """CR 702.189a: "Whenever this creature attacks, add N {R}. Until end of
    combat, you don't lose this mana"; the N is phase's keyword parameter
    (Fire Lord Azula's firebending 2)."""
    (link,) = [link for link in _links("Fire Lord Azula") if link.verb == "Firebending"]
    assert (link.rule, link.lasts, link.delivery) == (
        "CR 702.189a",
        "combat",
        "triggered:attacks",
    )
    assert (link.amount, link.net, link.counted) == (2, 2, False)
    assert link.repeatable
    assert makes_mana(link)


def test_mana_that_stays_until_end_of_turn_is_restricted_and_counted():
    link = _one("Klauth, Unrivaled Ancient")
    assert (link.lasts, link.restricted, link.counted) == ("turn", "SpellOnly", True)
    assert link.amount is None
    assert link.net is None


def test_restricted_mana_says_phases_restriction():
    restricted = {link.restricted for link in _links("Delighted Halfling")}
    assert restricted == {"", "SpellType"}


def test_a_gated_mana_ability_is_conditional():
    assert _one("Mox Opal").conditional  # "Activate only if …", CR 602.1b


def test_a_source_that_spends_itself_does_not_repeat():
    for name in ("Lotus Petal", "Simian Spirit Guide"):
        link = _one(name)
        assert link.spends_itself
        assert not link.repeatable


def test_a_lands_own_mana_says_it_comes_from_a_land():
    link = _one("Gaea's Cradle")
    assert link.land_source
    assert link.counted


def test_a_mana_ability_handed_to_your_permanents_is_yours():
    link = _one("Cryptolith Rite")
    assert (link.delivery, link.whose, link.tap) == ("granted:activated", "yours", True)


def test_a_delayed_trigger_repeats_only_on_an_event_of_the_turn():
    """High Tide's goes off each time an Island is tapped this turn; Mana Drain's
    waits for one step (CR 603.7b: once, unless it has a stated duration)."""
    tide, drain = _one("High Tide"), _one("Mana Drain")
    assert (tide.delivery, tide.repeatable, tide.whose) == ("delayed", True, "each")
    assert (drain.delivery, drain.repeatable, drain.whose) == (
        "delayed",
        False,
        "yours",
    )


def test_a_multiplier_names_no_amount():
    replacement = _one("Nyxbloom Ancient")
    assert (replacement.delivery, replacement.counted) == ("replacement", True)
    cube = _one("Doubling Cube")
    assert (cube.verb, cube.mana_in, cube.amount) == ("Double", 3, None)


# ── kind: token ────────────────────────────────────────────────────────────────


def test_a_treasure_maker_makes_one_mana_a_token():
    """Big Score: two Treasures for a four-mana spell. ``mana_in`` means the
    same for every kind, so a token's counts what making it asks."""
    link = _one("Big Score")
    assert (link.mana_in, link.net) == (4, -2)
    assert (link.kind, link.verb, link.rule) == (
        "token",
        "Treasure",
        "CR 111.10a + 111.2",
    )
    assert (link.amount, link.tap, link.spends_itself, link.colors) == (
        2,
        True,
        True,
        5,
    )
    assert makes_mana(link)


def test_a_counted_treasure_maker_names_no_amount():
    link = _one("Dockside Extortionist")
    assert link.counted
    assert link.amount is None


def test_a_powerstone_is_restricted_and_made_tapped():
    link = _one("Karn, Living Legacy")
    assert (link.verb, link.restricted, link.tapped, link.delivery) == (
        "Powerstone",
        "SpellTypeOrAbilityActivation",
        True,
        "loyalty",
    )


def test_a_token_with_its_own_mana_ability_is_a_mana_token():
    link = _one("Kozilek's Predator")  # two Eldrazi Spawn: "Sacrifice this token"
    assert (link.verb, link.amount, link.spends_itself, link.tap) == (
        "Eldrazi Spawn",
        2,
        True,
        False,
    )


def test_a_lander_puts_a_basic_land_for_two_mana():
    link = _one("Horizon Explorer")
    assert (link.verb, link.mana_in, link.net, link.basic) == ("Lander", 2, None, True)


def test_a_treasure_a_made_token_makes_repeats_with_its_trigger():
    (link,) = [
        link
        for link in _links("Fable of the Mirror-Breaker")
        if link.verb == "Treasure"
    ]
    assert (link.delivery, link.repeatable, link.whose) == (
        "granted:token",
        True,
        "yours",
    )


def test_a_treasure_for_an_opponent_is_not_in_the_label():
    whose = sorted(link.whose for link in _links("Generous Plunderer"))
    assert whose == ["theirs", "yours"]
    assert [link.whose for link in ramp_links(test_card("Generous Plunderer"))] == [
        "yours"
    ]


def test_a_gift_of_a_treasure_goes_to_an_opponent():
    """CR 702.174h: "The chosen player creates a Treasure token"; the chosen
    player is an opponent (702.174a), whom the controller may choose "As an
    additional cost to cast this spell": the controller's own option, no
    condition (record fixes, part one, fix 2)."""
    link = _one("Blooming Blast")
    assert (link.whose, link.verb) == ("theirs", "GiftDelivery")
    assert (link.conditional, link.optional) == (False, True)
    assert not ramp_links(test_card("Blooming Blast"))


def test_a_target_players_treasure_can_be_yours():
    link = _one("Prismari Command")
    assert link.whose == "either"
    assert makes_mana(link)


# ── kind: land ─────────────────────────────────────────────────────────────────


def test_a_land_search_puts_one_land_tapped():
    """Cultivate: one basic land onto the battlefield tapped, the other to
    your hand."""
    link = _one("Cultivate")
    assert (link.kind, link.amount, link.tapped, link.basic, link.from_zone) == (
        "land",
        1,
        True,
        True,
        "Library",
    )
    assert (link.delivery, link.rule) == ("spell", "CR 701.23a + 305.4")
    assert makes_mana(link)


def test_a_search_says_how_many_lands():
    assert _one("Harrow").amount == 2


def test_a_search_on_entering_does_not_repeat():
    link = _one("Wood Elves")
    assert (link.delivery, link.repeatable, link.colors) == (
        "triggered:enters",
        False,
        1,
    )


def test_an_activated_search_asks_mana():
    link = _one("Wayfarer's Bauble")
    assert (link.mana_in, link.spends_itself, link.repeatable) == (2, True, False)


def test_a_land_put_from_hand_or_graveyard_says_the_zone():
    hand = _one("Burgeoning")
    assert (hand.from_zone, hand.amount, hand.repeatable) == ("Hand", 1, True)
    graveyard = _one("Splendid Reclamation")
    assert (graveyard.from_zone, graveyard.counted, graveyard.tapped) == (
        "Graveyard",
        True,
        True,
    )


# ── kind: land_play ────────────────────────────────────────────────────────────


def test_an_extra_land_play_lasts_while_the_card_stays():
    link = _one("Exploration")
    assert (link.kind, link.amount, link.delivery, link.repeatable) == (
        "land_play",
        1,
        "static",
        True,
    )
    assert makes_mana(link)


def test_two_extra_land_plays_are_counted():
    assert _one("Azusa, Lost but Seeking").amount == 2


def test_a_one_turn_extra_land_play_is_a_spells():
    link = _one("Explore")
    assert (link.kind, link.delivery, link.repeatable) == ("land_play", "spell", False)


# ── nothing to read ────────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", ["Lightning Bolt", "Counterspell", "Grizzly Bears"])
def test_a_card_that_makes_no_mana_has_no_links(name):
    assert _links(name) == ()
    assert ramp_links(test_card(name)) == ()


def test_the_links_are_memoized_per_tree():
    from mtg_utils._card_ir.trees import trees_for

    (tree,) = trees_for(test_card("Sol Ring"))
    assert mana.mana_links(tree) is mana.mana_links(tree)


# ── fixes from review ──────────────────────────────────────────────────────────


def test_tokens_made_by_an_activation_ask_its_cost_and_come_once():
    """Treasure Map makes three Treasures as it transforms ({1}, {T}): the
    activation's {1} is asked, and once the card is turned over (CR 701.27a)
    that ability is gone."""
    (link,) = [link for link in _links("Treasure Map") if link.verb == "Treasure"]
    assert (link.mana_in, link.net, link.amount) == (1, 2, 3)
    assert not link.repeatable
    assert link.conditional


def test_a_counted_number_of_tokens_that_ask_nothing_ask_nothing():
    assert _one("Dockside Extortionist").mana_in == 0


def test_a_land_revealed_from_the_top_is_put_onto_the_battlefield():
    link = _one("Clifftop Lookout")
    assert (link.kind, link.verb, link.from_zone, link.tapped) == (
        "land",
        "RevealUntil",
        "Library",
        True,
    )


def test_a_search_each_player_makes_is_everyones():
    link = _one("Veteran Explorer")
    assert (link.kind, link.whose, link.amount, link.basic) == (
        "land",
        "each",
        2,
        True,
    )
    assert makes_mana(link)


# invariant: asked as phase v0.155.0 says it, and the base has that pin
def test_a_land_put_from_a_die_rolls_result_is_read():
    """Journey to the Lost City's 1-9 row: "put a land card from among those
    cards onto the battlefield" — among the cards it exiled."""
    (link,) = [
        link for link in _links("Journey to the Lost City") if link.kind == "land"
    ]
    assert link.verb == "ChangeZone"


@pytest.mark.parametrize("name", ["Skirge Familiar", "Bog Witch"])
def test_discarding_another_card_does_not_spend_the_source(name):
    link = _one(name)
    assert not link.spends_itself
    assert link.repeatable


@pytest.mark.parametrize("name", ["Scapeshift", "Boundless Realms"])
def test_a_search_for_that_many_lands_is_counted(name):
    link = _one(name)
    assert link.counted
    assert link.amount is None


@pytest.mark.parametrize("name", ["Solemn Simulacrum", "Exploration"])
def test_a_trigger_or_static_asks_no_mana(name):
    assert _one(name).mana_in == 0


def test_cumulative_upkeeps_mana_is_one_upkeep_link():
    """Braid of Fire: "Cumulative upkeep—Add {R}" (CR 702.24a), one link."""
    link = _one("Braid of Fire")
    assert (link.delivery, link.repeatable) == ("triggered:paycumulativeupkeep", True)


def test_a_mana_ability_a_copy_is_given_is_a_granted_one():
    deliveries = sorted(link.delivery for link in _links("Machine God's Effigy"))
    assert deliveries == ["activated", "granted:activated"]


@pytest.mark.parametrize("name", ["Firemind Vessel", "Component Pouch"])
def test_a_choice_of_two_mana_combinations_adds_two(name):
    """A choice among fixed combinations is one combination's size
    (``reads.produced_amount``; the ramp job read reads it too)."""
    assert _one(name).amount == 2


def test_every_copy_effect_is_one_unread_gap():
    copies = {"CopyTokenOf", "CopyTokenBlockingAttacker", "Encore", "Myriad"}
    assert len({UNREAD_MANA_EFFECTS[tag] for tag in copies}) == 1


def test_only_a_sagas_chapter_gives_its_mana_a_number():
    """A link says which chapter it goes off at (CR 715.2b), 0 for any other
    ability. phase marks an absent field with a truthy MISSING, which stood on
    the mana of every trigger that is no chapter."""
    assert 2 in {link.chapter for link in _links("There and Back Again")}
    assert {link.chapter for link in _links("Embermouth Sentinel")} == {0}
