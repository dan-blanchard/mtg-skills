"""The removal labels' facts and views (ADR-0070, "the removal labels: two facts
and a view per key"): ``DeathLink.targeted`` (``reads.effect_targets_object``),
``DeathLink.ultimate`` (``reads.is_ultimate``) and one view per key the label
replaces (``labels.KEY_VIEWS``), on real cards (``mtg_utils.testkit``). Nothing
reads them yet: no lane, reader or number is tested here."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import labels
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import snapshot_records, test_card


def _targeted(name: str, route: str) -> set[bool]:
    return {
        link.targeted
        for link in card_leave_links(test_card(name))
        if link.route == route and link.role == "effect"
    }


@pytest.mark.parametrize(
    ("name", "route", "targeted"),
    [
        # "Destroy target creature."
        ("Murder", "destroy", True),
        # "Lightning Bolt deals 3 damage to any target." (CR 115.4): the
        # creature, the planeswalker and the battle alike
        ("Lightning Bolt", "damage", True),
        ("Lightning Bolt", "loyalty", True),
        ("Lightning Bolt", "defense", True),
        # "Target creature gets +1/-1 and gains haste until end of turn." — a
        # toughness change the effect hands out
        ("Flowstone Strike", "shrink", True),
        # "Choose any target, then choose another target for each time this
        # spell was kicked. Comet Storm deals X damage to each of them." — a
        # mass verb over the targets chosen before it
        ("Comet Storm", "damage", True),
        # "… to each of two target creatures. Hellbent — Destroy those
        # creatures instead": the objects the earlier clause targeted
        ("Twinstrike", "destroy", True),
        # "All Slivers have '… deals 2 damage to any target.'" — a granted
        # ability's target, the planeswalker as the creature
        ("Acidic Sliver", "damage", True),
        ("Acidic Sliver", "loyalty", True),
        # "Whenever this creature deals combat damage to a creature, destroy
        # that creature at end of combat." — the object its event happened to
        ("Ohran Viper", "destroy", False),
        # "Whenever a creature enters, this enchantment deals 2 damage to it."
        ("Aether Flash", "damage", False),
        # "When enchanted land becomes tapped, destroy it." (CR 115.1b: an
        # Aura permanent doesn't target anything)
        ("Kudzu", "destroy", False),
        # "… deals 1 damage to the player or planeswalker it's attacking."
        ("Hellrider", "loyalty", False),
        # "For each land, destroy that land unless any player pays 1 life."
        ("Cleansing", "destroy", False),
        # "target player or planeswalker and each creature that player …
        # controls": the creatures are no targets
        ("Bonfire of the Damned", "damage", False),
    ],
)
def test_whether_the_permanent_is_a_target(name, route, targeted):
    assert _targeted(name, route) == {targeted}


def test_an_overloaded_spell_targets_nothing():
    # "Return target nonland permanent you don't control to its owner's hand.
    # Overload {6}{U}" (CR 702.96a: "each" for "target")
    links = [
        link
        for link in card_leave_links(test_card("Cyclonic Rift"))
        if link.to == "hand"
    ]
    assert {(link.verb, link.targeted) for link in links} == {
        ("Bounce", True),
        ("Overload", False),
    }


def test_targeted_is_not_the_target_count():
    # ``targets`` is a count the number reads, 1 where the wrapper states none
    (link,) = [
        link
        for link in card_leave_links(test_card("Ohran Viper"))
        if link.route == "destroy"
    ]
    assert link.targets == 1
    assert not link.targeted


@pytest.mark.parametrize(
    ("name", "ultimate"),
    [
        # loyalty 3; "[-6]: Destroy up to three target creatures and/or other
        # planeswalkers."
        ("Sorin, Lord of Innistrad", True),
        # loyalty 5; "[-7]: Destroy all non-Zombie creatures."
        ("Liliana, Death's Majesty", True),
        # loyalty 6; "[-3]: Exile target permanent." is paid as it arrives
        ("Karn Liberated", False),
        ("Murder", False),
    ],
)
def test_a_planeswalkers_ultimate(name, ultimate):
    assert {link.ultimate for link in card_leave_links(test_card(name))} == {ultimate}


def _views(name: str) -> set[str]:
    card = test_card(name)
    return {key for key in labels.KEY_VIEWS if labels.card_key_view_links(card, key)}


@pytest.mark.parametrize(
    ("name", "views"),
    [
        ("Murder", {"removal"}),
        ("Lightning Bolt", {"removal"}),
        # an untargeted kill tied to combat is in (the owner's decision of
        # 2026-12-12)
        ("Ohran Viper", {"removal"}),
        # a tuck: "Put target attacking creature on the bottom of its owner's
        # library."
        ("Condemn", {"removal"}),
        # "+3/-3" handed out by the effect is the key's; "-2/-2" the preset's
        ("Nameless Inversion", {"removal"}),
        ("Disfigure", {"toughness_debuff"}),
        # damage that can only remove a planeswalker is out (the owner's
        # decision of 2026-12-12), though it is removal
        ("Lava Axe", set()),
        ("Hellrider", set()),
        # a planeswalker's ultimate is out (G118), though it is removal
        ("Sorin, Lord of Innistrad", set()),
        ("Swords to Plowshares", {"exile_removal"}),
        ("Oblivion Ring", {"exile_removal", "exile_until_leaves"}),
        ("Unsummon", {"bounce_tempo"}),
        # mass bounces stay in the key (G118, Q6), and are the board-wipe
        # family's mass bounce too
        ("Evacuation", {"bounce_tempo", "mass_bounce"}),
        ("Prey Upon", {"fight_makers"}),
        ("Stone Rain", {"land_destruction"}),
        ("Kudzu", {"land_destruction"}),
    ],
)
def test_the_key_views(name, views):
    assert _views(name) == views


@pytest.mark.parametrize(
    ("name", "kinds"),
    [
        ("Stone Rain", {"destroy"}),
        # "Exile target nonbasic land."
        ("Crumble to Dust", {"exile"}),
        # "When this creature enters, return target land to its owner's hand."
        ("Aven Fogbringer", {"bounce"}),
        # "Put two target lands on top of their owners' libraries."
        ("Plow Under", {"tuck"}),
        ("Murder", set()),
    ],
)
def test_the_land_destruction_subjects(name, kinds):
    links = card_leave_links(test_card(name))
    assert labels.land_removal_kinds(links) == kinds


@pytest.mark.parametrize(("name", "removes"), [("Hellrider", True), ("Lava Axe", True)])
def test_planeswalker_only_damage_is_removal_out_of_the_key(name, removes):
    links = card_leave_links(test_card(name))
    assert any(map(labels.removes, links)) is removes
    assert not any(map(labels.removes_one, links))


def test_every_view_is_removal():
    for card in snapshot_records():
        links = card_leave_links(card)
        for key, view in labels.KEY_VIEWS.items():
            assert all(map(labels.removes, filter(view, links))), (card["name"], key)


@pytest.mark.parametrize("name", ["Oblivion Ring", "Lightning Bolt", "Kudzu"])
def test_the_tree_form_is_the_card_form(name):
    card = test_card(name)
    for key in labels.KEY_VIEWS:
        per_tree = [
            link
            for tree in trees_for(dict(card))
            for link in labels.key_view_links(tree, key)
        ]
        per_card = labels.card_key_view_links(card, key)
        assert [(link.route, link.to) for link in per_tree] == [
            (link.route, link.to) for link in per_card
        ]
