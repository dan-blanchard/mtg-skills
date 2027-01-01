"""The board-wipe row's boundaries (ADR-0070's amendment "the board-wipe row: a
planeswalker's ultimate and a rider are no board wipe", and the amendments "a sweep
of the card's own combat is no board wipe" and "a sweep of one other creature's
combat is no board wipe", "a sweep of a creature type the card itself makes is a
cleanup, not a board wipe" and "a kill of one combat's creatures is served as
removal"), on real cards (ADR-0056): the owner's rulings of
2026-12-13 and 2026-12-14."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BOARDS, side_share
from mtg_utils._analysis.links.labels import (
    bounces_en_masse,
    removes_one,
    sweeps,
    sweeps_for_a_row,
    sweeps_for_the_row,
)
from mtg_utils._card_ir.crosswalk.reads import (
    RIDER_ATTACHED,
    RIDER_SAME_NAME,
    combat_with_one_object,
    effect_filter,
    made_creature_types,
    or_arms,
    sweep_rider,
    tag_of,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card, test_signals
from mtg_utils.theme_presets import _sweep_label_concept


def _sweep_links(name: str):
    return [
        link
        for link in card_leave_links(test_card(name), side_share("theirs"))
        if sweeps(link)
    ]


@pytest.mark.parametrize(
    "name",
    [
        "Liliana, Death's Majesty",  # [-7]: Destroy all non-Zombie creatures
        "Elspeth Tirel",  # [-5]: Destroy all other permanents except lands and tokens
    ],
)
def test_a_planeswalkers_ultimate_is_out_of_the_wipe_row(name):
    """The card stays in the label (its ultimate is a sweep), and is out of
    the row on every measured board and out of its search's preset."""
    links = _sweep_links(name)
    assert links
    assert all(link.ultimate for link in links)
    assert not any(sweeps_for_the_row(link) for link in links)
    for board in BOARDS.values():
        assert not sweeps_for_a_row(test_card(name), board)
    assert not _sweep_label_concept(test_card(name))


def test_another_sweep_of_a_planeswalker_still_counts():
    """Liliana, Dreadhorde General's [-4] "Each player sacrifices two creatures
    of their choice" is no ultimate (loyalty 6) and keeps her in the row; her
    [-9] is one."""
    links = _sweep_links("Liliana, Dreadhorde General")
    assert {link.ultimate for link in links} == {True, False}
    assert any(sweeps_for_the_row(link) for link in links)
    for board in BOARDS.values():
        assert sweeps_for_a_row(test_card("Liliana, Dreadhorde General"), board)
    assert _sweep_label_concept(test_card("Liliana, Dreadhorde General"))


def test_a_sweep_that_is_no_ultimate_is_in_the_row():
    for board in BOARDS.values():
        assert sweeps_for_a_row(test_card("Wrath of God"), board)
    assert _sweep_label_concept(test_card("Wrath of God"))


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        # "Destroy target artifact and all other artifacts with the same name
        # as that artifact"
        ("Echoing Ruin", RIDER_SAME_NAME),
        # "Return target nonland permanent and all other permanents with the
        # same name as that permanent to their owners' hands": by the number
        ("Echoing Truth", RIDER_SAME_NAME),
        # "Destroy all Equipment attached to that creature"
        ("Turn to Slag", RIDER_ATTACHED),
        # "{U}{U}, {T}: Destroy all Auras attached to Hakim."
        ("Hakim, Loreweaver", RIDER_ATTACHED),
        # "When this artifact enters, destroy all Curses attached to you."
        ("Witchbane Orb", RIDER_ATTACHED),
    ],
)
def test_a_rider_on_one_object_is_out_of_the_wipe_row(name, kind):
    """A same-name or attached-to-it rider makes no board wipe: the sweep
    link carries the rider, stays in the label, and counts toward no row on
    any measured board nor in the row's search."""
    links = _sweep_links(name)
    assert links
    assert {link.rider for link in links} == {kind}
    assert not any(sweeps_for_the_row(link) for link in links)
    for board in BOARDS.values():
        assert not sweeps_for_a_row(test_card(name), board)
    assert not _sweep_label_concept(test_card(name))


def _mass_destroy_filter(name: str):
    return next(
        getattr(cnode.node, "target", None)
        for tree in trees_for(test_card(name))
        for unit in tree.iter_units()
        for cnode in unit.effects
        if tag_of(cnode.node) == "DestroyAll"
    )


def test_a_sweep_with_a_rider_beside_it_is_no_rider():
    """End Hostilities' "Destroy all creatures and all permanents attached to
    creatures" sweeps every creature, and what is attached to creatures is
    attached to a population (phase's ``AttachedTo{Host{Typed}}``), not one
    object: no rider, so where its link reaches all (the link-gap slice reads
    it so) the row reads it as a sweep."""
    swept = _mass_destroy_filter("End Hostilities")
    assert sweep_rider(swept) == ""
    # its second arm alone, "all permanents attached to creatures", rides on
    # no one object either
    assert len(or_arms(swept)) == 2
    assert sweep_rider(or_arms(swept)[1]) == ""
    links = card_leave_links(test_card("End Hostilities"), side_share("theirs"))
    assert links
    assert not any(link.rider for link in links)
    assert all(sweeps_for_the_row(replace(link, reach="all")) for link in links)
    # what is attached to the target alone is one ("all Equipment attached to
    # that creature": ``AttachedTo{DeclaredTarget}``)
    assert sweep_rider(_mass_destroy_filter("Turn to Slag")) == RIDER_ATTACHED


def test_a_sweep_of_attachments_on_the_whole_board_is_in_the_row():
    """Simple's "Destroy all Auras and Equipment" takes every Aura and
    Equipment, attached to nothing in particular: a sweep the row counts by
    the label alone."""
    links = _sweep_links("Pure // Simple")
    assert links
    assert not any(link.rider for link in links)
    for board in BOARDS.values():
        assert sweeps_for_a_row(test_card("Pure // Simple"), board)
    assert _sweep_label_concept(test_card("Pure // Simple"))


@pytest.mark.parametrize(
    "name",
    [
        # "Whenever this creature becomes blocked, it deals 1 damage to each
        # creature blocking it." (phase's ``BlockingSource``)
        "Battle-Scarred Goblin",
        # "Whenever this creature becomes blocked, each creature blocking it
        # gets -1/-1 until end of turn."
        "Plague Wight",
        # "When this creature dies, destroy all creatures blocking or blocked
        # by it." (``CombatRelation`` on ``subject: Source``)
        "Abu Ja'far",
        # "Choose target Wall creature. At this turn's next end of combat,
        # destroy all creatures that were blocked by that creature this turn."
        # (``CombatRelation`` on ``subject: AnaphoricTarget``)
        "Glyph of Doom",
        # "Choose target creature. At this turn's next end of combat, destroy
        # all creatures that blocked or were blocked by it this turn."
        "Venomous Breath",
        # "Return all creatures blocking or blocked by target creature to their
        # owner's hand." (``CombatRelation`` on ``subject: ParentTarget``)
        "Trial // Error",
        # "Whenever equipped creature becomes blocked, it deals 2 damage to
        # each creature blocking it." (a clause phase leaves unparsed, the
        # recovery stage's mark "a combat relation")
        "Trailblazer's Torch",
        # "Whenever another Goblin you control becomes blocked, sacrifice it.
        # If you do, it deals 4 damage to each creature blocking it." (the
        # trigger's own object; the same mark)
        "Ib Halfheart, Goblin Tactician",
        # "When this creature dies, you may pay {1}{U}. If you do, for each
        # creature that dealt damage to this creature this turn, destroy that
        # creature unless its controller pays 2 life." (the same mark)
        "Giant Albatross",
    ],
)
def test_a_sweep_of_one_creatures_combat_is_out_of_the_wipe_row(name):
    """The owner's rulings of 2026-12-13 and 2026-12-14 and the coordinator's
    G149 and G156: a sweep of the creatures in combat with one creature (the
    card, a target, the trigger's object, an Equipment's creature) or that
    damaged it stays in the label and is served as no board wipe: on no
    measured board's row nor in the row's search."""
    links = _sweep_links(name)
    assert links
    assert all(link.one_combat for link in links)
    assert not any(sweeps_for_the_row(link) for link in links)
    for board in BOARDS.values():
        assert not sweeps_for_a_row(test_card(name), board)
    assert not _sweep_label_concept(test_card(name))


def test_one_creatures_combat_is_no_mass_bounce():
    """The ``mass_bounce|any|`` key's view (``labels.bounces_en_masse``) reads
    the row's: Trial // Error's return of the creatures in one creature's
    combat is no mass bounce, Evacuation's is."""
    assert not any(bounces_en_masse(link) for link in _sweep_links("Trial // Error"))
    assert "mass_bounce" not in {s.key for s in test_signals("Trial // Error")}
    assert "mass_bounce" in {s.key for s in test_signals("Evacuation")}


def _removal_idents(name: str) -> set[str]:
    return {
        f"{s.key}|{s.scope}|{s.subject}"
        for s in test_signals(name)
        if s.key in {"removal", "mass_removal"}
    }


@pytest.mark.parametrize("name", ["Venomous Breath", "Glyph of Doom", "Abu Ja'far"])
def test_a_kill_of_one_combats_creatures_is_removal(name):
    """ADR-0070's amendment "a kill of one combat's creatures is served as
    removal": the owner's boundary (3) of 2026-12-13 (in the label, no board
    wipe) and his decision of 2026-12-12 (combat-tied kills are in the
    ``removal`` key). The ``removal`` key's view (``labels.removes_one``)
    takes such a sweep whatever its reach; the creatures it removes are no
    targets (CR 115.10a), so no ``target`` subject; no ``mass_removal``."""
    links = _sweep_links(name)
    assert links
    assert any(link.one_combat and removes_one(link) for link in links)
    assert _removal_idents(name) == {"removal|you|"}


@pytest.mark.parametrize(
    "name",
    [
        # "Exile all attacking creatures target player controls."
        "Settle the Wreckage",
        # "Whenever this creature becomes blocked, it deals 2 damage to each
        # attacking creature and each blocking creature.": a damage sweep, the
        # removal key's route, of every attacker and blocker
        "Goblin Swine-Rider",
    ],
)
def test_a_sweep_of_every_attacker_takes_nothing_from_the_one_combat_arm(name):
    """A sweep of every attacking or blocking creature carries no
    ``one_combat``, so the arm gives it no ``removal|you|``, and it keeps
    ``mass_removal``."""
    links = card_leave_links(test_card(name), side_share("theirs"))
    assert not any(link.one_combat or removes_one(link) for link in links)
    idents = _removal_idents(name)
    assert "removal|you|" not in idents
    assert any(i.startswith("mass_removal|") for i in idents)


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Giant Albatross"])
def test_a_recovered_combat_relation_canary(name):
    """Phase leaves these sweeps' clauses unparsed (``Unimplemented``) and
    the recovery stage marks them "a combat relation"
    (``clause_grammar.stated_limits``), which ``DeathLink.one_combat`` reads.
    Fails once phase types the clause: then the typed filter must carry the
    fact (``reads.combat_with_one_object``) and this case goes."""
    marked = [
        cnode
        for tree in trees_for(test_card(name))
        for unit in tree.iter_units()
        for cnode in unit.effects
        if "a combat relation" in cnode.unread
    ]
    retire = (
        f"recovered combat relation: RETIRE-READY — phase types {name}'s clause; "
        "check reads.combat_with_one_object reads its filter and drop the case"
    )
    assert marked, retire
    assert all(tag_of(c.node) == "Unimplemented" for c in marked), retire


@pytest.mark.parametrize(
    "name",
    [
        # "Exile all attacking creatures target player controls.": a spell
        "Settle the Wreckage",
        # "Return all attacking creatures to their owner's hand."
        "Aetherize",
        # "Whenever this creature deals combat damage to a player, it deals
        # that much damage to each creature that player controls.": the
        # card's own combat sets it off, its victims no combatants
        "Balefire Dragon",
        # "Whenever this creature deals combat damage to defending player, it
        # deals damage equal to its power to each blocking creature.": every
        # blocking creature, on an event of its own that is no block
        "Electryte",
        # "Whenever one or more creatures you control become blocked, each
        # blocking creature gets -1/-1 until end of turn.": another object's
        # block
        "Hezrou // Demonic Stench",
        # "Whenever this creature becomes blocked, it deals 2 damage to each
        # attacking creature and each blocking creature.": every attacker and
        # every blocker (CR 508.1k, 509.1g), on its own block trigger
        "Goblin Swine-Rider",
    ],
)
def test_a_sweep_of_all_attackers_or_blockers_stays_a_board_wipe(name):
    """A sweep of every attacking or blocking creature, whoever it fights,
    carries no ``one_combat`` and the row reads it as a sweep."""
    links = _sweep_links(name)
    assert links
    assert not any(link.one_combat for link in links)
    assert all(sweeps_for_the_row(link) for link in links)
    assert _sweep_label_concept(test_card(name))


def test_a_target_among_every_attacker_is_no_one_combat():
    """Elite Javelineer's "Whenever this creature blocks, it deals 1 damage to
    target attacking creature": any attacking creature, not only the one it
    blocks."""
    links = card_leave_links(test_card("Elite Javelineer"), side_share("theirs"))
    assert links
    assert not any(link.one_combat for link in links)


def _mass_filter(name: str):
    """The filter of the card's one mass instruction (a ``*All`` effect)."""
    (filt,) = [
        effect_filter(cnode.node)
        for tree in trees_for(test_card(name))
        for unit in tree.iter_units()
        for cnode in unit.effects
        if (tag_of(cnode.node) or "").endswith("All")
    ]
    return filt


@pytest.mark.parametrize(
    ("name", "with_one_object"),
    [
        # "each creature blocking it": ``BlockingSource``
        ("Battle-Scarred Goblin", True),
        # "all creatures blocking or blocked by it": ``CombatRelation`` on
        # ``subject: Source``
        ("Abu Ja'far", True),
        # "all creatures blocking or blocked by target creature": the target's
        # combat (``subject: ParentTarget``)
        ("Trial // Error", True),
        # "all creatures that were blocked by that creature this turn", the
        # target creature with defender (``subject: AnaphoricTarget``)
        ("Glyph of Doom", True),
        # "all creatures that blocked or were blocked by it this turn", the
        # earlier instruction's target (``subject: AnaphoricTarget``)
        ("Venomous Breath", True),
        # "each attacking creature and each blocking creature": every one
        ("Goblin Swine-Rider", False),
        ("Settle the Wreckage", False),
        # "each creature that player controls"
        ("Balefire Dragon", False),
    ],
)
def test_the_combat_filter(name, with_one_object):
    """The shared read ``one_combat`` is, on the real filters."""
    assert combat_with_one_object(_mass_filter(name)) is with_one_object


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        # "create three 0/1 black Serf creature tokens" / "exile all Serf
        # tokens"
        ("Sengir Autocrat", "Serf"),
        # "That creature is black and is a Nightmare in addition to its other
        # creature types" / "exile all Nightmares": a type it hands an object
        ("Chainer, Dementia Master", "Nightmare"),
        # "destroy all Reflections. Then that player creates an X/X white
        # Reflection creature token": a token another player may create
        ("Pure Reflection", "Reflection"),
        # "Create a 1/1 black Skeleton creature token" / "destroy all Skeleton
        # tokens"
        ("Drudge Spell", "Skeleton"),
    ],
)
def test_a_sweep_of_the_cards_own_kind_is_a_cleanup(name, kind):
    """A sweep of a creature type the card's own text makes carries
    ``own_kind`` (the owner's decision of 2026-12-14, "Cleanup, not a board
    wipe"): the label keeps it, the board-wipe row, its search and the
    ``mass_removal`` keys do not."""
    assert kind in {
        made
        for tree in trees_for(test_card(name))
        for made in made_creature_types(tree)
    }
    links = _sweep_links(name)
    assert links
    assert all(link.own_kind for link in links)
    assert not any(sweeps_for_the_row(link) for link in links)
    for board in BOARDS.values():
        assert not sweeps_for_a_row(test_card(name), board)
    assert not _sweep_label_concept(test_card(name))
    assert "mass_removal" not in {s.key for s in test_signals(name)}


@pytest.mark.parametrize(
    "name",
    [
        # "Destroy all Goblins.": makes no Goblin
        "Tivadar's Crusade",
        # "When this creature enters, Goblin creatures get +3/+0 until end of
        # turn. At the beginning of the end step, destroy all Goblins.": makes
        # none
        "Goblin Pyromancer",
    ],
)
def test_a_sweep_of_a_kind_the_card_does_not_make_stays_a_board_wipe(name):
    """A one-type sweep of a type the card does not make carries no
    ``own_kind`` and keeps its ``mass_removal`` key (the owner's ruling of
    2026-12-13, "one-type sweeps in")."""
    links = _sweep_links(name)
    assert links
    assert not any(link.own_kind for link in links)
    assert all(sweeps_for_the_row(link) for link in links)
    assert "mass_removal" in {s.key for s in test_signals(name)}
