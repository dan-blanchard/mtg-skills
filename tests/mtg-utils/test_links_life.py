"""The life family's links (ADR-0070's amendment "the life family's links"):
one :class:`LifeLink` per way a card's own text changes a player's life total,
read on real cards from the testkit. Nothing reads them yet."""

from __future__ import annotations

import re

import pytest

from mtg_utils._analysis.links.labels import drains, gains_life
from mtg_utils._analysis.links.life import (
    EFFECT_READS,
    KEYWORD_ROUTES,
    LIFE_TOKENS,
    NO_LIFE_EFFECTS,
    ROUTES,
    UNREAD_LIFE_EFFECTS,
    LifeLink,
    card_life_links,
)
from mtg_utils._card_ir.mirror import EFFECT_VARIANTS
from mtg_utils._card_ir.oracle.slots import OUR_EFFECTS
from mtg_utils.testkit import test_card


def _links(name: str) -> tuple[LifeLink, ...]:
    return card_life_links(test_card(name))


def _one(name: str, route: str) -> LifeLink:
    (link,) = [link for link in _links(name) if link.route == route]
    return link


# ── the roster gate ────────────────────────────────────────────────────────────


def test_every_phase_effect_is_classified():
    """phase's ``Effect`` enum is closed: each variant is read as a route (or
    a predefined token's), is known to change life by a way not read yet, or
    changes no life total. A new variant fails here until classified."""
    tables = [set(EFFECT_READS), set(UNREAD_LIFE_EFFECTS), set(NO_LIFE_EFFECTS)]
    for i, one in enumerate(tables):
        for other in tables[i + 1 :]:
            assert not one & other
    assert set().union(*tables) == {*EFFECT_VARIANTS, *OUR_EFFECTS}
    assert set(EFFECT_READS.values()) <= {*ROUTES, "token"}


def test_an_ability_on_what_you_put_into_play_is_yours():
    """ "Put onto the battlefield under your control all creature cards in your
    opponents' graveyards that were put there ... this turn. They are Food artifacts
    with "{2}, {T}, Sacrifice this artifact: You gain 3 life"" (Supper for Spiders):
    "they" are permanents you control, so the life is yours, not everyone's."""
    (link,) = card_life_links(test_card("Supper for Spiders"))
    assert (link.route, link.whose, link.amount) == ("gain", "yours", 3)


def test_every_rule_row_cites_its_defining_subrule():
    """A token's row cites its 111.10 subrule and a keyword's its 702
    subrule, so each can be checked against ``rules-lookup``."""
    for row in LIFE_TOKENS.values():
        assert re.fullmatch(r"CR 111\.10[a-z]", row.rule)
        assert row.route in ROUTES
    for rule, route in KEYWORD_ROUTES.values():
        assert re.fullmatch(r"CR 702\.\d+[a-z]", rule)
        assert route in ROUTES
    for rule in ROUTES.values():
        assert rule.startswith("CR ")


# ── a drain is a pair ──────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "whose", "per_player"),
    [
        # "target player loses 1 life and you gain 1 life"
        ("Blood Artist", "chosen", False),
        # "each opponent loses 1 life and you gain 1 life"
        ("Zulaport Cutthroat", "theirs", True),
        # "each opponent loses X life ... You gain life equal to the life lost"
        ("Gray Merchant of Asphodel", "theirs", True),
        ("Exsanguinate", "theirs", True),
        ("Kokusho, the Evening Star", "theirs", True),
        # extort (CR 702.101a), typed by phase as the card's own trigger
        ("Syndic of Tithes", "theirs", True),
    ],
)
def test_a_drain_is_a_loss_and_a_gain_that_belong_together(name, whose, per_player):
    loss = _one(name, "lose")
    gain = _one(name, "gain")
    assert (loss.whose, loss.per_player) == (whose, per_player)
    assert gain.whose == "yours"
    assert loss.pair
    assert loss.pair == gain.pair
    assert drains(loss)
    assert gains_life(gain)
    assert not drains(gain)


def test_the_gain_of_a_drain_counts_the_life_lost():
    """ "You gain life equal to the life lost this way" counts the loss."""
    gain = _one("Gray Merchant of Asphodel", "gain")
    assert (gain.amount, gain.counts) == (None, "PreviousEffectAmount")
    loss = _one("Gray Merchant of Asphodel", "lose")
    assert (loss.amount_kind, loss.counts) == ("counted", "Devotion")
    assert _one("Exsanguinate", "lose").amount_kind == "x"


def test_damage_to_any_target_and_a_gain_are_a_pair():
    """Sorin Markov's +2: "deals 2 damage to any target and you gain 2
    life"."""
    damage = _one("Sorin Markov", "damage")
    gain = _one("Sorin Markov", "gain")
    assert damage.pair == gain.pair != ""
    assert damage.any_target
    assert damage.delivery == gain.delivery == "loyalty"


def test_a_loss_and_a_gain_of_two_triggers_are_no_pair():
    """Sheoldred, the Apocalypse's gain and loss are two triggers."""
    gain = _one("Sheoldred, the Apocalypse", "gain")
    loss = _one("Sheoldred, the Apocalypse", "lose")
    assert gain.pair == loss.pair == ""
    assert (gain.whose, gain.amount, gain.delivery) == ("yours", 2, "triggered:drawn")
    assert (loss.whose, loss.amount, loss.delivery) == ("theirs", 2, "triggered:drawn")


# ── damage ─────────────────────────────────────────────────────────────────────


def test_any_target_can_name_a_player():
    """CR 115.4: "any target" can be a player."""
    bolt = _one("Lightning Bolt", "damage")
    assert (bolt.whose, bolt.amount, bolt.any_target) == ("chosen", 3, True)
    assert (bolt.delivery, bolt.repeatable, bolt.cast) == ("spell", False, True)
    assert drains(bolt)
    axe = _one("Lava Axe", "damage")
    assert (axe.whose, axe.amount, axe.any_target) == ("chosen", 5, True)


# invariant: the base parked the second sentence; the rule that types it must add no
# second amount to a player (it did, before `life` asked what the target is)
def test_what_is_done_instead_to_a_permanent_never_reaches_a_player():
    """Light Up the Night: X to any target, "X plus 1 damage instead if that target is a
    creature or planeswalker". A player is always dealt X, no more and no less often."""
    link = _one("Light Up the Night", "damage")
    assert (link.whose, link.amount_kind, link.x_plus) == ("chosen", "x", 0)
    assert link.branch == ()


def test_damage_to_each_player():
    """Heartless Hidetsugu's damage to each player, counted off each life
    total; Pestilence's to each creature and each player."""
    link = _one("Heartless Hidetsugu", "damage")
    assert (link.whose, link.per_player, link.amount) == ("each", True, None)
    assert (link.delivery, link.tap, link.repeatable) == ("activated", True, True)
    pest = _one("Pestilence", "damage")
    assert (pest.whose, pest.amount, pest.mana_in) == ("each", 1, 1)


def test_infect_damage_is_no_life_change():
    """CR 120.3b: damage from a source with infect gives poison counters."""
    assert _links("Glistener Elf") == ()


# ── a cost is pay, never an effect ─────────────────────────────────────────────


def test_a_cost_of_life_is_pay_and_no_effect():
    """Necropotence's "Pay 1 life:" pays life; it makes no player lose life
    by an effect, so it is in neither view."""
    (link,) = _links("Necropotence")
    assert (link.route, link.whose, link.amount, link.surface) == (
        "pay",
        "yours",
        1,
        "activation",
    )
    assert not drains(link)
    assert not gains_life(link)


@pytest.mark.parametrize(
    ("name", "surface", "amount_kind"),
    [
        ("Toxic Deluge", "additional", "x"),
        ("Snuff Out", "alternative", "fixed"),
        ("Bolas's Citadel", "static", "counted"),
        # cumulative upkeep's "unless you pay", counted per age counter
        ("Glacial Chasm", "unless", "counted"),
    ],
)
def test_where_life_is_paid(name, surface, amount_kind):
    link = _one(name, "pay")
    assert (link.surface, link.amount_kind, link.whose) == (
        surface,
        amount_kind,
        "yours",
    )


def test_aetherflux_reservoir():
    """ "Whenever you cast a spell, you gain 1 life for each spell you've cast
    this turn. Pay 50 life: This artifact deals 50 damage to any target." """
    gain = _one("Aetherflux Reservoir", "gain")
    assert (gain.counts, gain.delivery) == ("SpellsCast", "triggered:cast_spell")
    pay = _one("Aetherflux Reservoir", "pay")
    damage = _one("Aetherflux Reservoir", "damage")
    assert (pay.amount, damage.amount, damage.any_target) == (50, 50, True)
    assert pay.ability == damage.ability


# ── the other routes and deliveries ────────────────────────────────────────────


def test_lifelink_is_read_through_its_keyword():
    """CR 702.15b: the card's own lifelink, and one a static grants."""
    for name in ("Vampire Nighthawk", "Serra Ascendant"):
        (link,) = _links(name)
        assert (link.route, link.verb, link.delivery) == ("gain", "Lifelink", "keyword")
        assert gains_life(link)
    (granted,) = _links("Basilisk Collar")
    assert (granted.verb, granted.delivery) == ("Lifelink", "granted:keyword")


def test_soul_warden_and_exquisite_blood_gain():
    warden = _one("Soul Warden", "gain")
    assert (warden.amount, warden.delivery, warden.repeatable) == (
        1,
        "triggered:enters",
        True,
    )
    blood = _one("Exquisite Blood", "gain")
    assert (blood.counts, blood.delivery) == (
        "EventContextAmount",
        "triggered:life_lost",
    )


def test_sanguine_bond_drains_a_target_opponent():
    link = _one("Sanguine Bond", "lose")
    assert (link.whose, link.per_player, link.counts) == (
        "theirs",
        False,
        "EventContextAmount",
    )
    assert drains(link)


def test_tainted_remedy_replaces_a_gain():
    """ "If an opponent would gain life, that player loses that much life
    instead.": a replacement of an opponent's life gain."""
    link = _one("Tainted Remedy", "lose")
    assert (link.whose, link.delivery, link.replaces) == (
        "theirs",
        "replacement",
        "GainLife",
    )


@pytest.mark.parametrize("name", ["Phyrexian Arena", "Dark Confidant"])
def test_a_loss_of_your_own_each_upkeep(name):
    link = _one(name, "lose")
    assert (link.whose, link.delivery, link.step) == (
        "yours",
        "triggered:phase",
        "Upkeep",
    )
    assert not drains(link)


def test_set_and_exchange():
    """Sorin Markov's -3 sets a target opponent's life total (CR 119.5); Soul
    Conduit exchanges two target players' (CR 701.12c)."""
    sets = _one("Sorin Markov", "set")
    assert (sets.whose, sets.amount, sets.loyalty) == ("theirs", 10, -3)
    swap = _one("Soul Conduit", "exchange")
    assert (swap.whose, swap.also) == ("chosen", "chosen")


def test_a_food_token_gains_by_its_rule():
    """CR 111.10b: a Food's "{2}, {T}, Sacrifice this token: You gain 3
    life."."""
    link = _one("Bake into a Pie", "gain")
    assert (link.verb, link.amount, link.mana_in, link.tap) == ("Food", 3, 2, True)
    assert link.rule.startswith("CR 111.10b")


def test_afflict_is_the_defending_players_loss():
    """CR 702.130a: "defending player loses N life"."""
    link = _one("Khenra Eternal", "lose")
    assert (link.whose, link.amount, link.delivery) == (
        "theirs",
        1,
        "triggered:attackerblocked",
    )


def test_bolas_citadel_drains_each_opponent():
    link = _one("Bolas's Citadel", "lose")
    assert (link.whose, link.amount, link.per_player) == ("theirs", 10, True)


def test_a_card_with_no_life_text_has_no_link():
    assert _links("Llanowar Elves") == ()


@pytest.mark.parametrize(
    ("name", "amount"),
    [("Talisman of Hierarchy", 1), ("Mana Vault", 1), ("Lord of the Pit", 7)],
)
def test_damage_to_you_is_a_loss_of_yours(name, amount):
    """ "This artifact deals 1 damage to you" (CR 120.3a): the shared reach
    read leaves self-damage out as incidental; the life family reads it."""
    link = _one(name, "damage")
    assert (link.whose, link.amount) == ("yours", amount)
    assert not drains(link)


def test_a_handed_out_cost_of_life():
    """Hibernation Sliver: "All Slivers have 'Pay 2 life: Return this
    permanent to its owner's hand.'": every Sliver's controller pays."""
    link = _one("Hibernation Sliver", "pay")
    assert (link.whose, link.amount, link.delivery) == ("each", 2, "granted:activated")


def test_sylvan_library_pays_life_for_a_card_kept():
    """ "choose two cards in your hand drawn this turn. For each of those
    cards, pay 4 life or put the card on top of your library": phase's
    ``life_payment`` for each of the ``count`` cards, up to two payments of 4,
    each its payer's choice against a put-back (a payment on resolution)."""
    link = _one("Sylvan Library", "pay")
    assert (link.whose, link.amount, link.surface) == ("yours", 8, "resolution")
    assert (link.amount_kind, link.optional, link.choice_arm) == ("up_to", True, True)
    assert link.delivery == "triggered:phase"


@pytest.mark.parametrize(("name", "life"), [("Snuff Out", 4), ("Force of Will", 1)])
def test_an_alternative_cost_of_life_asks_no_mana(name, life):
    """CR 118.9: an alternative cost is paid "rather than paying its mana
    cost": the payment asks none of the spell's mana value."""
    link = _one(name, "pay")
    assert (link.surface, link.amount, link.mana_in) == ("alternative", life, 0)


def test_a_repeated_loss_counts_its_repeats():
    """Torment of Hailfire: "Repeat the following process X times. Each
    opponent loses 3 life unless …": the loss is X times one repetition's, the
    card family's read of phase's ``repeat_for``."""
    link = _one("Torment of Hailfire", "lose")
    assert (link.amount, link.amount_kind, link.counts) == (None, "x", "Variable")
    # each repetition's 3 is kept beside the X repeats
    assert link.each == 3
    assert (link.whose, link.per_player, link.opponent_decides) == (
        "theirs",
        True,
        True,
    )


def test_the_player_your_attacker_attacks_is_an_opponent():
    """Hellrider: "Whenever a creature you control attacks, this creature
    deals 1 damage to the player or planeswalker it's attacking": a defending
    player, an opponent (CR 506.2, 508.1b), or their planeswalker."""
    link = _one("Hellrider", "damage")
    assert (link.whose, link.any_target, link.amount) == ("theirs", True, 1)
    assert drains(link)


def test_the_player_your_blocked_creature_attacks_is_an_opponent():
    """Rakdos Roustabout: "Whenever this creature becomes blocked, it deals 1
    damage to the player or planeswalker it's attacking": only an attacking
    creature becomes blocked (CR 509.1h), the card is yours, so the player it
    attacks is a defending player, an opponent (CR 506.2, 508.1b)."""
    link = _one("Rakdos Roustabout", "damage")
    assert (link.whose, link.any_target, link.amount) == ("theirs", True, 1)
    assert drains(link)


def test_a_loss_of_an_opponents_objects_controller_drains():
    """Dong Zhou, the Tyrant: "target creature an opponent controls deals
    damage equal to its power to that player": the object can only be an
    opponent's, so the loss is in ``drains`` (the coordinator's G163)."""
    link = _one("Dong Zhou, the Tyrant", "damage")
    assert (link.whose, link.target_side) == ("controller_of", "opponents")
    assert drains(link)


def test_a_loss_of_any_objects_controller_does_not_drain():
    """Chandra's Outrage: "4 damage to target creature and 2 damage to that
    creature's controller": the creature can be yours, so out of ``drains``."""
    link = _one("Chandra's Outrage", "damage")
    assert (link.whose, link.target_side, link.amount) == ("controller_of", "any", 2)
    assert not drains(link)


@pytest.mark.parametrize(
    ("name", "whose"), [("Geth's Verdict", "chosen"), ("Devour Flesh", "theirs")]
)
def test_whose_life_the_player_an_edict_targets_moves(name: str, whose: str) -> None:
    """ "Target player sacrifices a creature ... and loses 1 life" (CR 608.2c): the
    player chosen may be you. One who gains by it is the opponent it is aimed at."""
    (link,) = card_life_links(test_card(name))
    assert link.whose == whose
