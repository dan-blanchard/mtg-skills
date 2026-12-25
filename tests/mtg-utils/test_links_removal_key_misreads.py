"""Link misreads the `removal` key's recount found, fixed at their cause before
the key switches (ADR-0070's amendment "before the removal key switches: the
link misreads its recount found"). Real cards only (``mtg_utils.testkit``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import _recovered_side, card_leave_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    impact,
)
from mtg_utils._analysis.links.labels import (
    card_key_view_links,
    removes_one,
    sweeps,
    sweeps_for_a_row,
)
from mtg_utils._card_ir.clause_grammar import names_your_own_target
from mtg_utils._card_ir.recovery import YOUR_TARGET
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

#: The boards without a card's own counts: these are worked by hand from its kind's.
KINDS = {"limited": LIMITED, "brawl": BRAWL, "commander": COMMANDER}


def _links(name: str):
    return card_leave_links(test_card(name))


def _creature_damage(name: str):
    return [
        link
        for link in _links(name)
        if link.route == "damage" and "Creature" in link.types
    ]


def _no_creature_damage(name: str) -> None:
    assert not _creature_damage(name)
    assert not card_key_view_links(test_card(name), "removal")


# ── Damage to a player read as damage to a creature ───────────────────────────


@pytest.mark.parametrize(
    "name",
    [
        # "it deals 1 damage to target opponent for each creature card in your
        # graveyard": a bare Typed of an opponent, a player (CR 120.1, 120.3a)
        "Lotleth Giant",
        # "deals 5 damage to target opponent unless that player sacrifices a
        # creature of their choice"
        "Demanding Dragon",
    ],
)
def test_damage_to_target_opponent_is_no_creature_link(name):
    _no_creature_damage(name)


@pytest.mark.parametrize(
    "name",
    [
        # "2 damage to target opponent and 2 damage to up to one target creature
        # or planeswalker": the creature half stays
        "Rakdos Firewheeler",
        # "Whenever enchanted creature deals damage, ~ deals that much damage to
        # that creature": its creature
        "Guilty Conscience",
    ],
)
def test_damage_to_a_creature_stays(name):
    assert _creature_damage(name)


def test_damage_to_a_spells_controller_is_no_creature_link():
    """'~ deals that much damage to that creature's or spell's controller'
    (Justice; a misparsed_shapes row)."""
    _no_creature_damage("Justice")


def test_damage_to_the_upkeep_player_is_no_creature_link():
    """'If they don't, ~ deals 2 damage to that player and you tap that
    creature' (Mind Whip; a misparsed_shapes row)."""
    _no_creature_damage("Mind Whip")


def test_damage_to_a_fallback_player_is_no_creature_link():
    """'~ deals 4 damage to the controller of the last red instant or sorcery
    spell that dealt damage to you this turn' (Suffocation; a misparsed_shapes
    row)."""
    _no_creature_damage("Suffocation")
    assert not _links("Suffocation")


# ── Your own creature read as either side ─────────────────────────────────────


def test_a_recovered_target_you_control_is_yours():
    """'~ deals damage to target creature you control equal to the damage
    dealt to you this turn' (Simulacrum): the recovery's ``YourTarget``."""
    (link,) = _creature_damage("Simulacrum")
    assert link.whose == "yours"
    assert not removes_one(link)


# invariant: the older read, on a card that still needs it
def test_the_wider_walk_reads_a_recovered_target_you_control_as_yours():
    """The wider walk's side of a recovered clause (``deaths._recovered_side``,
    read for a destroy of a noncreature permanent and for damage to a
    planeswalker or battle) reads the recovery's ``YourTarget`` as
    :func:`deaths._recovered_link` does: Coiling Stalker's clause ("target creature
    you control that doesn't have a +1/+1 counter on it"), yours. No card of the bulk
    has a link that only this read decides (four carry the mark; Simulacrum's was
    typed by our own parser on 2026-12-24), so the clause itself is read here."""
    (tree,) = trees_for(test_card("Coiling Stalker"))
    sides = [
        _recovered_side(unit, cnode)
        for unit in tree.units
        for cnode in unit.effects
        if YOUR_TARGET in cnode.subject
    ]
    assert sides == ["yours"]


@pytest.mark.parametrize(
    ("name", "route"),
    [
        # "Whenever this Equipment becomes unattached from a permanent, destroy
        # that permanent": the creature it equipped (CR 702.6a, 301.5)
        ("Captain's Hook", "destroy"),
        # "Whenever ~ becomes unattached from a permanent, sacrifice that
        # permanent"
        ("Grafted Wargear", "sacrifice"),
    ],
)
def test_an_unattach_trigger_names_the_equipped_creature(name, route):
    (link,) = _links(name)
    assert link.route == route
    assert link.whose == "yours"
    assert link.types == ("Creature",)


# ── A sweep read as one ───────────────────────────────────────────────────────


@pytest.mark.parametrize("name", ["Divine Reckoning", "Last One Standing"])
def test_destroy_the_rest_is_a_sweep(name):
    (link,) = _links(name)
    assert link.reach == "all"
    assert link.types == ("Creature",)
    assert sweeps(link)
    assert not removes_one(link)


def test_each_players_own_choice_spared_keeps_one_per_player():
    """'Each player chooses a creature they control. Destroy the rest.'
    (Divine Reckoning): each player keeps the creature they chose, the keep
    read off the choice's structure (``reads.kept_by_each_player``), so the
    number reads Cataclysm's ("Each player chooses ... an artifact, a
    creature, an enchantment, and a land, then sacrifices the rest") on every
    board and side, and on Brawl one use is under the wipe line."""
    (link,) = _links("Divine Reckoning")
    assert link.keeps == 1
    reckoning, cataclysm = test_card("Divine Reckoning"), test_card("Cataclysm")
    for board in KINDS.values():
        for side in ("theirs", "yours"):
            assert impact(reckoning, board, side)[0] == pytest.approx(
                impact(cataclysm, board, side)[0]
            )
    assert not sweeps_for_a_row(reckoning, BRAWL)
    assert sweeps_for_a_row(reckoning, COMMANDER)


def test_a_choice_not_each_players_keeps_none_per_player():
    """'Choose a creature at random, then destroy the rest.' (Last One
    Standing): one in all, at random, which no reading of the board places
    (ADR-0070's amendment "each player keeps N, the rest go": stopped on).
    Duneblast's controller-chosen keep is ``test_links_keep_n``'s."""
    (link,) = _links("Last One Standing")
    assert link.keeps == 0
    assert not link.kept_in_all


# ── Land-only destruction read untyped ────────────────────────────────────────


def _land_only(name: str) -> None:
    links = _links(name)
    assert links
    assert all(link.types == ("Land",) for link in links)
    assert not card_key_view_links(test_card(name), "removal")
    assert card_key_view_links(test_card(name), "land_destruction")


def test_an_enchanted_land_destroyed_is_land_destruction():
    """'Enchant nonbasic land / When enchanted land becomes tapped, destroy
    it' (Uncontrolled Infestation; a misparsed_shapes row)."""
    _land_only("Uncontrolled Infestation")


def test_lands_of_each_basic_type_destroyed_are_land_destruction():
    """'choose a land of each basic land type, then destroy those lands'
    (Sundering Titan; a misparsed_shapes row)."""
    _land_only("Sundering Titan")


# ── A target read as yours ────────────────────────────────────────────────────


def test_a_second_target_after_a_moved_card_is_either_side():
    """'… If you do, ~ deals damage equal to that card's power to target
    creature' (Dead Reckoning; a misparsed_shapes row): a target creature,
    either side's."""
    (link,) = _creature_damage("Dead Reckoning")
    assert link.whose == "either"
    assert link.targeted
    assert removes_one(link)


def test_a_where_x_binding_is_no_part_of_the_target():
    """'destroy up to X target artifacts without mana abilities, where X is the
    number of Vampires you control' (Midnight Arsonist): anyone's artifacts."""
    (link,) = _links("Midnight Arsonist")
    assert link.whose == "either"
    (obelisk,) = _links("Obelisk of Undoing")
    assert obelisk.whose == "yours"


@pytest.mark.parametrize(
    ("text", "yours"),
    [
        (
            (
                "When ~ enters, destroy up to X target artifacts without mana "
                "abilities, where X is the number of Vampires you control."
            ),
            False,
        ),
        ("Return target permanent you both own and control to your hand.", True),
    ],
)
def test_names_your_own_target(text, yours):
    assert names_your_own_target(text) is yours


# ── The targeted fact (read by nothing yet) ───────────────────────────────────


def _targeted(name: str) -> list[bool]:
    return [link.targeted for link in _links(name)]


@pytest.mark.parametrize(
    "name",
    [
        # "each other Bird you control deals damage equal to its power to target
        # creature an opponent controls" (ruling: "targets only one creature")
        "Bartz and Boko",
        # "each modified creature you control deals damage equal to its power
        # to target creature you don't control"
        "Signature Slam",
    ],
)
def test_a_shared_damage_recipient_is_a_target(name):
    assert _targeted(name) == [True]


def test_any_target_of_no_damage_is_no_target():
    """'Whenever a creature becomes blocked by a creature with lesser power,
    destroy the blocking creature.' (No Quarter): phase's fallback ``Any``
    for a phrase it could not classify; "any target" is a damage recipient
    (CR 115.4)."""
    assert _targeted("No Quarter") == [False, False]
    assert _targeted("Witch's Vengeance") == [False]
    assert _targeted("Lightning Bolt") == [True, True, True]
    # "Choose target creature. (…) The creature gets -1/-1 until end of turn
    # for each {E} paid this way": phase's Any after the choice is the target
    assert _targeted("Die Young") == [True]


@pytest.mark.parametrize("name", ["Malamet Battle Glyph", "Longstalk Brawl"])
def test_those_creatures_after_a_clause_on_one_target_are_the_targets(name):
    """'Choose target creature you control and target creature you don't
    control. (…) put a +1/+1 counter on it. Then those creatures fight each
    other.'"""
    assert _targeted(name) == [True]


@pytest.mark.parametrize("name", ["Imperial Edict", "Wei Assassins"])
def test_a_creature_a_target_opponent_chooses_is_no_target(name):
    """'Target opponent chooses a creature they control. Destroy that
    creature.' (CR 115.10a: the opponent is the target)."""
    assert _targeted(name) == [False]


# ── The targets_player fact (read by nothing yet) ─────────────────────────────


@pytest.mark.parametrize(
    "name",
    [
        # "Target opponent exiles a creature they control and their graveyard."
        "Strategic Betrayal",
        "Doomfall",
        "Debt to the Kami",
        "Blot Out",
        "End of the Hunt",
        "Azula, Cunning Usurper",
        # "Lava Axe deals 5 damage to target player or planeswalker."
        "Lava Axe",
        # "Target player sacrifices a creature."
        "Diabolic Edict",
        # "Target opponent chooses a creature they control. Destroy that
        # creature."
        "Imperial Edict",
    ],
)
def test_an_ability_targeting_a_player_says_so(name):
    links = _links(name)
    assert links
    assert all(link.targets_player for link in links)


@pytest.mark.parametrize(
    "name",
    [
        # any target: the permanent is the target (``targeted``)
        "Lightning Bolt",
        # "that creature's controller": no targeted player
        "Chandra's Outrage",
        "Murder",
    ],
)
def test_an_ability_targeting_no_player_says_so(name):
    assert not any(link.targets_player for link in _links(name))


@pytest.mark.parametrize(
    "name",
    [
        # "for each opponent, exile up to one target nonland permanent that
        # player controls": the permanent is the target, "that player" the
        # opponent the body is on
        "Grasp of Fate",
        # "Choose any target. (…) to that permanent or player": "any target"
        "Blast of Genius",
        "Erratic Explosion",
        # "any opponent may have it deal 4 damage to them": the player who
        # takes the option
        "Vexing Devil",
        # "Any player may have ~ deal 6 damage to them."
        "Breaking Point",
        # "If the {1}{B} cost was paid, an opponent draws a card.": a player
        # chosen, not targeted
        "Baleful Mastery",
        # "Whenever an instant or sorcery spell you control deals damage to an
        # opponent, ~ deals that much damage to target creature that player
        # controls": the player the damage was dealt to
        "Satyr Firedancer",
    ],
)
def test_a_player_named_but_not_targeted_is_no_targeted_player(name):
    """CR 115.10a: a player is a target only where "target" identifies it;
    phase's bare ``Typed`` or ``TargetPlayer`` names a player, the
    instruction's own structure says whether it is targeted."""
    links = _links(name)
    assert links
    assert not any(link.targets_player for link in links)


@pytest.mark.parametrize(
    "name",
    [
        # "Target creature's controller sacrifices it, then creates X 1/1 …"
        "Mercy Killing",
        # "Target permanent's controller sacrifices it."
        "Reweave",
        # "{T}: Target artifact creature's controller sacrifices it."
        "Arcum Dagsson",
        # "choose target creature that player controls. The player sacrifices
        # that creature."
        "Ashling, the Extinguisher",
    ],
)
def test_a_target_its_controller_sacrifices_is_targeted(name):
    """CR 115.10a: the permanent "target" identifies is a target, though its
    controller is the one who sacrifices it (CR 701.21a)."""
    (link, *_) = [link for link in _links(name) if link.route == "sacrifice"]
    assert link.targeted


@pytest.mark.parametrize(
    "name",
    [
        # "Target player sacrifices a creature.": the player's own pick
        "Diabolic Edict",
        # "Return target creature card from a graveyard onto the battlefield
        # … sacrifice it": the card targeted in a graveyard is a new object
        # (CR 400.7)
        "Necromancy",
        # "choose target Elemental creature card in your graveyard … Return
        # that card to the battlefield tapped and attacking. Sacrifice it at
        # the beginning of the next end step.": the same, its card a new
        # object on the battlefield
        "Thunderkin Awakener",
        # "Target Dwarf creature gets +2/+0 … When that creature leaves the
        # battlefield this turn, sacrifice this creature.": the card itself
        "Heart Wolf",
    ],
)
def test_a_sacrifice_of_no_target_stays_untargeted(name):
    assert not any(link.targeted for link in _links(name) if link.route == "sacrifice")
