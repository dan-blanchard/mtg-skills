"""The cast waits (``links/waits.py``; ADR-0073's amendment "the payoff waits: casts",
the owner's decisions 103 to 106): what a card's cast trigger waits for, as facts read
from the typed tree, and which card's cast feeds it; on real cards."""

from __future__ import annotations

import ast
import inspect

import pytest

from mtg_utils._analysis.links import deaths as dt
from mtg_utils._analysis.links import waits as wt
from mtg_utils.testkit import test_card


def _wait(name: str) -> wt.WaitLink:
    (wait,) = wt.card_wait_links(test_card(name))
    return wait


def _supply(name: str) -> wt.CastSupply:
    supply = wt.card_cast_supply(test_card(name))
    assert supply is not None
    return supply


@pytest.mark.parametrize(
    ("name", "unit", "whose", "types", "narrowed", "limit"),
    [
        # "Whenever you cast an instant or sorcery spell, ..."
        ("Guttersnipe", "Guttersnipe|0", "yours", ("Instant", "Sorcery"), (), ""),
        (
            "Young Pyromancer",
            "Young Pyromancer|0",
            "yours",
            ("Instant", "Sorcery"),
            (),
            "",
        ),
        # "Whenever you cast a creature spell, draw a card."
        ("Beast Whisperer", "Beast Whisperer|0", "yours", ("Creature",), (), ""),
        # prowess (CR 702.108a): "Whenever you cast a noncreature spell, ..."
        (
            "Monastery Swiftspear",
            "Monastery Swiftspear|kw:Prowess",
            "yours",
            (),
            ("Non:Creature",),
            "",
        ),
        # "Whenever an opponent casts their first noncreature spell each turn, ..."
        (
            "Esper Sentinel",
            "Esper Sentinel|0",
            "theirs",
            (),
            ("Non:Creature",),
            "NthSpellThisTurn",
        ),
    ],
)
def test_a_cast_wait_is_read_from_the_tree(name, unit, whose, types, narrowed, limit):
    wait = _wait(name)
    assert (wait.unit, wait.event, wait.whose) == (unit, wt.CAST, whose)
    assert (wait.types, wait.narrowed, wait.limit) == (types, narrowed, limit)
    assert wait.zones == (wt.BATTLEFIELD,)


def test_no_wait_on_a_card_with_no_cast_trigger():
    assert wt.card_wait_links(test_card("Grizzly Bears")) == ()
    assert wt.card_wait_links(test_card("Lightning Bolt")) == ()


def test_a_land_supplies_no_cast():
    """Playing a land is a special action, not a cast (CR 116.2a)."""
    assert wt.card_cast_supply(test_card("Mountain")) is None
    assert _supply("Lightning Bolt").types == ("Instant",)
    assert _supply("Grizzly Bears").types == ("Creature",)


def test_the_front_face_supplies_the_cast():
    """CR 712.8: the front face, not the first tree (phase's trees run back face
    first for these cards)."""
    # a modal double-faced card, spell front, land back: the spell is cast
    assert _supply("Fell the Profane // Fell Mire").card == "Fell the Profane"
    # a prepared card: the creature front, not the prepare spell's tree
    prepared = _supply("Pyre Rhymer // Molten Tide")
    assert prepared.card == "Pyre Rhymer"
    assert "Creature" in prepared.types
    assert "Instant" not in prepared.types


# invariant: an adventurer's tree order already put the creature first on the base
def test_an_adventurer_supplies_its_creature():
    supply = _supply("Bonecrusher Giant // Stomp")
    assert supply.card == "Bonecrusher Giant"
    assert supply.types == ("Creature",)
    assert supply.mana_value == 3.0


@pytest.mark.parametrize(
    ("supplier", "payoff", "fed"),
    [
        ("Lightning Bolt", "Young Pyromancer", True),
        ("Opt", "Guttersnipe", True),
        ("Lightning Bolt", "Monastery Swiftspear", True),
        ("Grizzly Bears", "Young Pyromancer", False),  # types read
        ("Lightning Bolt", "Beast Whisperer", False),
        ("Llanowar Elves", "Beast Whisperer", True),
        ("Grizzly Bears", "Monastery Swiftspear", False),  # "noncreature" read
        ("Lightning Bolt", "Esper Sentinel", False),  # the opponents cast it
        # another copy's cast is a cast (CR 113.6 skips only the payoff's own, in plan_value)
        ("Beast Whisperer", "Beast Whisperer", True),
        ("Guttersnipe", "Beast Whisperer", True),
    ],
)
def test_which_cast_feeds_which_wait(supplier, payoff, fed):
    assert wt.feeds_cast(_supply(supplier), _wait(payoff)) is fed


def test_the_code_holds_no_number_of_its_own():
    tree = ast.parse(inspect.getsource(wt))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


# ── the death and leave waits (ADR-0073's amendment "the payoff waits: deaths") ────
def test_a_death_wait_wraps_the_death_family_s_wait():
    """Zulaport Cutthroat ("this creature or another creature you control dies"):
    the wrapped ``DeathWait`` is the death family's own, unchanged, and its facts are
    the wait's; Smothering Abomination's "Whenever you sacrifice a creature"."""
    (wait,) = wt.card_wait_links(test_card("Zulaport Cutthroat"))
    assert (wait.event, wait.whose, wait.types) == ("dies", "yours", ("Creature",))
    assert wait.unit == "Zulaport Cutthroat|0"
    # the death family reads "or another" as another; the card itself is the self arm
    assert wait.death is not None
    assert wait.death.another
    assert not wait.carrier
    (sac,) = [
        w for w in wt.card_wait_links(test_card("Smothering Abomination")) if w.death
    ]
    assert (sac.event, sac.whose) == ("sacrificed", "yours")
    (clamp,) = wt.card_wait_links(test_card("Skullclamp"))
    assert clamp.carrier


@pytest.mark.parametrize(
    ("supplier", "payoff", "fed"),
    [
        ("Viscera Seer", "Zulaport Cutthroat", True),  # sacrifice a creature
        ("Viscera Seer", "Smothering Abomination", True),
        ("Sakura-Tribe Elder", "Zulaport Cutthroat", True),  # it sacrifices itself
        ("Murder", "Zulaport Cutthroat", False),  # a target picked: aimed at theirs
        ("Murder", "Smothering Abomination", False),  # a destroy is no sacrifice
        # "Target player sacrifices": the caster picks the player (CR 115.1), read as
        # the opponent, never as a death of yours it supplies
        ("Diabolic Edict", "Zulaport Cutthroat", False),
        ("Diabolic Edict", "Smothering Abomination", False),
        # "Each player sacrifices": yours among them, still fed
        ("Fleshbag Marauder", "Zulaport Cutthroat", True),
        ("Fleshbag Marauder", "Smothering Abomination", True),
    ],
)
def test_which_link_feeds_which_death_wait(supplier, payoff, fed):
    (wait,) = [w for w in wt.card_wait_links(test_card(payoff)) if w.death]
    links = dt.card_leave_links(test_card(supplier))
    assert any(wt.feeds_death(link, wait) for link in links) is fed
    assert wt.FEEDS[wait.event] is wt.feeds_death


def test_a_one_or_more_wait_is_batched_and_a_plain_one_is_not():
    """Scavenger's Talent ("Whenever one or more creatures you control die": phase's
    typed ``batched`` flag, one firing for the group, CR 603.2c) against Zulaport
    Cutthroat's per-creature trigger."""
    talent = {
        w.event: w
        for w in wt.card_wait_links(test_card("Scavenger's Talent"))
        if w.death
    }
    assert talent["dies"].batched
    assert not talent["sacrificed"].batched  # its level-2 "Whenever you sacrifice"
    (zulaport,) = wt.card_wait_links(test_card("Zulaport Cutthroat"))
    assert not zulaport.batched


def test_a_cast_wait_on_the_enchanted_player_is_carried_and_a_players_is_any():
    """Curse of Silence ("Whenever enchanted player casts a spell with the chosen
    name"): the player the Aura is attached to (CR 303.4), phase's ``valid_target``
    ``AttachedTo``, no caster scope of its own; Niv-Mizzet, Parun ("Whenever a
    player casts an instant or sorcery spell"): any player's, carried by none."""
    (curse,) = wt.card_wait_links(test_card("Curse of Silence"))
    assert (curse.event, curse.carrier) == (wt.CAST, True)
    (niv,) = [
        w
        for w in wt.card_wait_links(test_card("Niv-Mizzet, Parun"))
        if w.event == wt.CAST
    ]
    assert (niv.whose, niv.carrier) == ("any", False)


def test_a_wait_carries_its_condition_and_the_owner_its_spell_names():
    """Roiling Vortex ("if no mana was spent to cast that spell": an intervening
    "if", CR 603.4, ``deaths._condition_blockers``) and Gonti, Night Minister ("a
    spell they don't own": phase's ``Owned`` property, CR 108.3) against Niv-Mizzet,
    Parun, which has neither."""

    def cast(name):
        return next(
            w for w in wt.card_wait_links(test_card(name)) if w.event == wt.CAST
        )

    assert cast("Roiling Vortex").conditional
    assert not cast("Roiling Vortex").owner
    assert cast("Gonti, Night Minister").owner == "Opponent"
    niv = cast("Niv-Mizzet, Parun")
    assert (niv.conditional, niv.owner) == (False, "")
