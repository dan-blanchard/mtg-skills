"""The protection family's links (ADR-0070's amendment "the protection links", slice
P0): one :class:`ProtectionLink` per keyword or save of a card's own text, with what it
protects, the answers it stops, how long and at what cost, read on real cards from the
testkit. Facts only: nothing is sized (the owner's decision 37)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links.protection import ProtectionLink, card_protection_links
from mtg_utils.testkit import test_card


def _links(name: str) -> tuple[ProtectionLink, ...]:
    return card_protection_links(test_card(name))


def _one(name: str, verb: str) -> ProtectionLink:
    (link,) = [x for x in _links(name) if x.verb == verb]
    return link


def test_an_indestructible_creature_protects_itself_from_destruction():
    """Darksteel Myr: "Indestructible" (CR 702.12b: not destroyed, lethal damage
    included; exile, bounce, sacrifice and -X/-X are not stopped)."""
    link = _one("Darksteel Myr", "indestructible")
    assert (link.protects, link.lasting, link.delivery) == (
        "self",
        "printed",
        "keyword",
    )
    assert link.rule == "CR 702.12b"
    assert set(link.stops) == {
        pr.AIMED_DESTROY,
        pr.AIMED_DAMAGE,
        pr.SWEEP_DESTROY,
        pr.SWEEP_DAMAGE,
        pr.COMBAT,
    }
    assert not {pr.AIMED_EXILE, pr.AIMED_BOUNCE, pr.EDICT} & set(link.stops)
    assert link.aimed_by == ""
    assert pr.link_word(link) == pr.OWN_BODY


def test_a_ward_creature_carries_its_mana_tax():
    """Roaming Throne: "Ward {2}" (CR 702.21a: an opponent's aimed answer, countered
    unless that player pays), the tax the OPPONENT pays, cited from its countering
    link."""
    link = _one("Roaming Throne", "ward")
    assert (link.protects, link.aimed_by) == ("self", "opponents")
    assert (link.tax, link.tax_mana) == ("Mana", 2)
    assert set(link.stops) == set(pr.AIMED)
    assert link.countering == "Roaming Throne|kw:Ward"
    assert link.unit == "Roaming Throne|kw:Ward"


def test_a_ward_with_a_life_tax_and_its_grant_and_cant_be_countered():
    """Hexing Squelcher: "This spell can't be countered. Ward—Pay 2 life. Spells you
    control can't be countered. Other creatures you control have 'Ward—Pay 2
    life.'": its own ward, the granted ward of a group, and two "can't be
    countered" (the card, your other spells)."""
    links = _links("Hexing Squelcher")
    wards = sorted((x.protects, x.tax, x.tax_mana) for x in links if x.verb == "ward")
    assert wards == [("group", "PayLife", None), ("self", "PayLife", None)]
    uncounterable = sorted(
        (x.protects, x.whose) for x in links if x.verb == "cant_be_countered"
    )
    assert uncounterable == [("spell", "yours"), ("spells", "yours")]
    assert {pr.link_word(x) for x in links if x.verb == "cant_be_countered"} == {
        pr.CANT_BE_COUNTERED
    }


def test_a_printed_hexproof_creature_stops_its_opponents_aimed_answers():
    """Sylvan Caryatid: "Defender, hexproof" (CR 702.11b: opponents' spells and
    abilities only)."""
    (link,) = _links("Sylvan Caryatid")
    assert (link.verb, link.protects, link.aimed_by) == (
        "hexproof",
        "self",
        "opponents",
    )
    assert set(link.stops) == set(pr.AIMED)
    assert link.rule == "CR 702.11b"


def test_an_equipment_protects_its_bearer_while_attached():
    """Swiftfoot Boots: "Equipped creature has hexproof and haste": hexproof for the
    bearer (the haste is the boosts family's), lasting, a grant; its equip (CR
    702.6a) carries a mirror of it on the equip's unit (slice P2: ``mirrors``)."""
    link, mirror = _links("Swiftfoot Boots")
    assert (link.verb, link.protects, link.lasting) == (
        "hexproof",
        "attached",
        "static",
    )
    assert link.repeatable
    assert pr.link_word(link) == pr.A_GRANT
    assert (mirror.mirrors, mirror.verb, mirror.delivery) == (
        link.unit,
        "hexproof",
        "activated",
    )


def test_a_group_grant_and_the_card_itself_are_two_links():
    """Avacyn, Angel of Hope: "Flying, vigilance, indestructible. Other permanents you
    control have indestructible.": her own keyword and a lasting grant to yours."""
    got = sorted(
        (x.verb, x.protects, x.whose, x.lasting)
        for x in _links("Avacyn, Angel of Hope")
    )
    assert got == [
        ("indestructible", "group", "yours", "static"),
        ("indestructible", "self", "yours", "printed"),
    ]


def test_a_one_shot_protects_your_permanents_from_aimed_answers_and_destruction():
    """Heroic Intervention: "Permanents you control gain hexproof and indestructible
    until end of turn": a one-shot of a group, two kinds of answer stopped."""
    links = _links("Heroic Intervention")
    assert sorted(x.verb for x in links) == ["hexproof", "indestructible"]
    assert {(x.protects, x.whose, x.lasting, x.delivery) for x in links} == {
        ("group", "yours", "one_shot", "spell")
    }
    assert not any(x.repeatable for x in links)
    assert {pr.link_word(x) for x in links} == {pr.ONE_SHOT}


def test_a_spell_that_cant_be_countered_protects_itself_on_the_stack():
    """Supreme Verdict: "This spell can't be countered." (CR 101.2: "can't" wins;
    113.6g: the ability works on the stack); its "Destroy all creatures" protects
    nothing."""
    (link,) = _links("Supreme Verdict")
    assert (link.verb, link.protects, link.stops) == (
        "cant_be_countered",
        "spell",
        (pr.COUNTERED,),
    )
    assert link.rule == "CR 101.2, 113.6g"


def test_protection_from_a_colour_names_its_quality():
    """White Knight: "Protection from black" (CR 702.16b: no target of a black spell
    or a black source's ability; 702.16e: a black source's damage prevented)."""
    (link,) = _links("White Knight")
    assert (link.verb, link.protects, link.quality) == ("protection", "self", "Black")
    assert {pr.AIMED_DESTROY, pr.SWEEP_DAMAGE, pr.COMBAT} <= set(link.stops)
    assert pr.SWEEP_DESTROY not in link.stops
    assert link.aimed_by == "anyone"


def test_a_regenerate_ability_is_a_save_of_the_card_itself_for_mana():
    """Thrun, the Last Troll: "This spell can't be countered. Hexproof. {1}{G}:
    Regenerate Thrun." (CR 701.19a: the next destruction this turn): the self arm
    of the save reads, its activation's mana."""
    link = _one("Thrun, the Last Troll", "regenerate")
    assert (link.protects, link.lasting, link.delivery) == (
        "self",
        "activated",
        "activated",
    )
    assert (link.mana, link.tap, link.once) == (2, False, True)
    assert {x.verb for x in _links("Thrun, the Last Troll")} == {
        "hexproof",
        "regenerate",
        "cant_be_countered",
    }


@pytest.mark.parametrize("name", ["Counterspell", "Standing Troops"])
def test_a_counterspell_and_a_vigilance_creature_protect_nothing(name):
    """Counterspell ("Counter target spell.") stops an opposing spell: a counter,
    never protection; Standing Troops ("Vigilance") has no protection."""
    assert _links(name) == ()


def test_the_template_role_reads_are_unchanged_without_the_self_arm():
    """The board-protection reads (``roles.protects``) take no self arm: Thrun's own
    regeneration and Dragonlord Ojutai's own hexproof are not board protection."""
    from mtg_utils._card_ir.crosswalk import protection as cp
    from mtg_utils._card_ir.trees import trees_for

    for name in ("Thrun, the Last Troll", "Dragonlord Ojutai"):
        (tree,) = trees_for(test_card(name))
        assert list(cp.protective_grant_recipients(tree)) == []
        assert list(cp.protective_saves(tree)) == []
        assert any(x.protects == "self" for x in _links(name))


def test_the_registry_sizes_a_bodys_own_keyword_and_words_the_rest():
    """The protection row (slices P1, P2): Avacyn's own indestructible and her
    grant to the others are both sized (``links.protection_impact``); the mana
    family's unit is the equips' INFO figure's."""
    (fam,) = [f for f in fm.FAMILIES if f.name == "protection"]
    assert fam.read is not None
    # the one-shot saves' events (slice P3a) beside
    assert fam.units[:7] == (
        fm.ANSWERS_STOPPED,
        fm.WIN_POINTS,
        fm.MANA_WITH_A_USE,
        fm.CREATURES_KEPT,
        fm.CREATURES_REMOVED,
        fm.LIFE_POINTS,
        fm.MANA_SAVED,
    )
    rows = fm.link_rows(fam, test_card("Avacyn, Angel of Hope"))
    assert [(r["state"], r["why"]) for _l, r in rows] == [("sized", "")] * 2


def test_a_fog_shields_every_side_from_combat_damage_with_a_part_for_you():
    """Fog: "Prevent all combat damage that would be dealt this turn." (CR 615.1:
    a shield around whatever it affects; it names no object, so every player's
    creatures and every player): a group link, everyone's, stopping combat damage
    only, and a damage-to-you part of its own (parts apart; G209). Never a chosen
    permanent of yours."""
    links = [x for x in _links("Fog") if x.verb == "prevent_damage"]
    assert sorted((x.protects, x.whose, x.stops) for x in links) == [
        ("group", "everyone", (pr.COMBAT,)),
        ("you", "everyone", (pr.COMBAT_TO_YOU,)),
    ]
    assert {x.lasting for x in links} == {"one_shot"}


def test_a_turn_bound_self_grant_with_animation_is_a_conditional_link():
    """Kaito, Bane of Nightmares: "During your turn, as long as Kaito has one or
    more loyalty counters on him, he's a 3/4 Ninja creature and has hexproof."
    The keyword comes with animating the card ITSELF: a self link marked
    conditional with its condition's words (G209), never left out as an
    animation of another permanent."""
    link = _one("Kaito, Bane of Nightmares", "hexproof")
    assert (link.protects, link.lasting, link.aimed_by) == (
        "self",
        "static",
        "opponents",
    )
    assert link.conditional
    assert "DuringYourTurn" in link.condition


def test_a_delayed_triggers_it_is_the_object_it_watches():
    """The Last Ronin's chapter III: "Whenever a creature you control attacks alone
    this turn, put three +1/+1 counters on it. It gains trample, lifelink, and
    indestructible until end of turn." (a delayed trigger, CR 603.7): the "it" is
    the creature of yours that trigger watches."""
    link = _one("The Last Ronin", "indestructible")
    assert (link.protects, link.whose, link.lasting) == (
        "chosen",
        "yours",
        "triggered",
    )


def test_a_granted_counter_on_target_reaches_the_creatures_its_text_names():
    """Kira, Great Glass-Spinner, as the card pool prints it today: "Creatures you
    control have 'Whenever this creature becomes the target of a spell or ability
    for the first time each turn, counter that spell or ability.'" A group of
    YOUR creatures, against anyone's aimed answer. (The review read the older
    "Creatures have ...": the fix round found the pool's text names yours.)"""
    link = _one("Kira, Great Glass-Spinner", "counter_on_target")
    assert (link.protects, link.whose, link.aimed_by) == ("group", "yours", "anyone")


def test_ward_is_passed_by_an_answer_that_cant_be_countered():
    """Tolarian Terror: "Ward {2}" is a trigger that counters (CR 702.21a); an
    answer that can't be countered passes it (CR 101.2: the "can't" wins), a fact
    on the link a number can read."""
    link = _one("Tolarian Terror", "ward")
    assert link.passes == (pr.UNCOUNTERABLE,)
    assert link.rule == "CR 702.21a, 101.2"
    assert set(link.stops) == set(pr.AIMED)


def test_a_static_regeneration_acts_each_time_and_never_beats_cant_be_regenerated():
    """Mossbridge Troll: "If Mossbridge Troll would be destroyed, regenerate it."
    A static ability's regeneration replaces each destruction (CR 701.19b), so it
    is not used up; "can't be regenerated" still passes it (701.19c). Thrun, the
    Last Troll's activated shield is used once (701.19a)."""
    link = _one("Mossbridge Troll", "regenerate")
    assert (link.protects, link.once) == ("self", False)
    assert link.rule == "CR 701.19b, 701.19c"
    assert link.passes == (pr.UNREGENERABLE,)
    assert _one("Thrun, the Last Troll", "regenerate").once


def test_the_exports_self_columns_tell_hexproof_from_from_plain_and_a_back_face():
    """The stay-ends export reads an unconditional self hexproof only with an empty
    ``quality``: Thrun, Breaker of Silence's "can't be the target of nongreen
    spells your opponents control ..." is a hexproof FROM nongreen, never plain
    hexproof. A printed ward on a back face says so (Brutal Cathar // Moonrage
    Brute: "Ward—Pay 3 life"), set at the public entry for every link."""
    thrun = _one("Thrun, Breaker of Silence", "hexproof")
    assert (thrun.protects, thrun.quality, thrun.conditional) == (
        "self",
        "nongreen",
        False,
    )
    ward = _one("Brutal Cathar // Moonrage Brute", "ward")
    assert (ward.back_face, ward.tax, ward.lasting) == (True, "PayLife", "printed")


def test_an_aura_tokens_ward_reaches_the_creature_it_enchants():
    """Royal Treatment: "Target creature you control gains hexproof until end of
    turn. Create a Royal Role token attached to that creature." The Royal Role
    ("Enchanted creature gets +1/+1 and has ward {1}") is an Aura token: its ward
    protects the creature it enchants, with its tax."""
    link = _one("Royal Treatment", "ward")
    assert (link.protects, link.tax, link.tax_mana) == ("attached", "Mana", 1)


def test_you_and_your_permanents_gain_hexproof_is_two_links():
    """Lazotep Plating: "Amass Zombies 1. You and permanents you control gain
    hexproof until end of turn." A group link of yours and a you link apart (CR
    702.11b / c)."""
    links = [x for x in _links("Lazotep Plating") if x.verb == "hexproof"]
    assert {(x.protects, x.whose) for x in links} >= {
        ("group", "yours"),
        ("you", "yours"),
    }
    (you,) = [x for x in links if x.protects == "you"]
    assert (you.stops, you.rule) == ((pr.AIMED_AT_YOU,), "CR 702.11c")
