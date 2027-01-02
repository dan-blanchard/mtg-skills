"""``xmage-kit compare`` and ``draft``: the normal form, the pairing, what two trees read
differently, and the command's exit codes; on a folder of our own making and real cards'
records from the committed snapshot."""

from __future__ import annotations

import copy
import dataclasses
import importlib.util
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

import pytest
from _xmage_folder import LIBRARY_TEXTS, folder, records

from mtg_utils import xmage_kit
from mtg_utils._slice_kit import isolation, prereview
from mtg_utils._xmage import compare, drafts, ours, source
from mtg_utils._xmage.compare import ONCE_A_TURN, UP_TO_ONE
from mtg_utils._xmage.pieces.effects import IF_YOU_DO, INSTEAD, YOU
from mtg_utils._xmage.pieces.targets import (
    OPPONENT,
    PLAYER,
    THAT_PLAYER,
    YOU_AND_THAT_PLAYER,
)
from mtg_utils._xmage.pieces.values import EACH_IN_HAND, HAND
from mtg_utils._xmage.record import ALL_THE_SAME
from mtg_utils.testkit import test_phase_records as phase_records

CARDS = {
    "SacredNectar": """
        // You gain 4 life.
        this.getSpellAbility().addEffect(new GainLifeEffect(4));
    """,
    "Campfire": """
        // {1}, {T}: You gain 2 life.
        Ability ability = new SimpleActivatedAbility(
            new GainLifeEffect(2), new GenericManaCost(1));
        ability.addCost(new TapSourceCost());
        this.addAbility(ability);
        // {2}, {T}, Exile this artifact: Return all commanders.
        this.addAbility(new GlumAbility(new GlumEffect()));
    """,
    "FootNinjas": """
        // Glow
        this.addAbility(GlowAbility.getInstance());
        // When this creature enters, you gain 3 life.
        this.addAbility(new EntersBattlefieldTriggeredAbility(new GainLifeEffect(3)));
    """,
    "GlumLantern": "this.getSpellAbility().addEffect(new GainLifeEffect(1));",
}
NAMES = ("Sacred Nectar", "Campfire", "Foot Ninjas")


@pytest.fixture
def xmage(tmp_path, monkeypatch):
    root = folder(tmp_path / "xmage", CARDS, LIBRARY_TEXTS)
    (root / "LICENSE.txt").write_text("The licence of nobody")
    monkeypatch.setenv(source.ENV, str(root))
    return root


def settled(unit: compare.Unit) -> dict:
    return compare.settled(unit.head, unit.links)


def unit_of(card: str, kind: str) -> compare.Unit:
    face = records(card).face(source.card_key(card), 1)
    return next(unit for unit in compare.units(face) if unit.kind == kind)


# -- the normal form -------------------------------------------------------------------------


def leaves(value, at=()):
    """The path of every value in a record that is neither a list nor a dict."""
    if isinstance(value, dict):
        for key, part in value.items():
            yield from leaves(part, (*at, key))
    elif isinstance(value, list):
        for i, part in enumerate(value):
            yield from leaves(part, (*at, i))
    else:
        yield at


#: What no difference is ever made of, wherever it stands: the list may not grow unseen.
NEVER_COMPARED = {
    "declares_chosen_group",
    "description",
    "instruction_join",
    "mode_descriptions",
    "printed_clause",
    "target_prompt",
    "uses_tracked_set",
}


def test_what_is_never_compared_is_these_fields_each_with_its_reason():
    assert set(compare.NOT_COMPARED) == NEVER_COMPARED
    assert all(len(why.split()) > 2 for why in compare.NOT_COMPARED.values())
    assert compare.RESTING == {
        "damage_kind": "Any",
        "entry_onset": "WithEntry",
        "target_choice_timing": "Stack",
    }


@pytest.mark.parametrize(
    ("card", "kind"),
    [
        ("Campfire", "abilities"),
        ("Goliath Truck", "triggers"),
        ("Beorn the Fierce", "static_abilities"),
        ("Terror", "spell"),
        ("Felidar Savior", "triggers"),
        ("Infuriate", "spell"),
        ("History of Benalia", "replacements"),
    ],
)
def test_a_fault_in_any_leaf_is_seen(card, kind):
    """Every value of our record as it stands changed in turn, the empty ones too."""
    unit = unit_of(card, kind)
    right = settled(unit)
    whole = {"head": unit.head, "links": unit.links}
    seen = 0
    for path in leaves(whole):
        wrong = copy.deepcopy(whole)
        part = wrong
        for step in path[:-1]:
            part = part[step]
        part[path[-1]] = "something else"
        other = compare.settled(wrong["head"], wrong["links"])
        names = NEVER_COMPARED.intersection(path)
        if path[0] == "links" and len(path) == 3:
            names |= {"kind", "sub_link"}.intersection(path)
        assert (other == right) == bool(names), path
        assert bool(list(compare.differences(right, other))) == (not names), path
        seen += not names
    assert seen > 5


def typed(*types, **more) -> dict:
    return {"type": "Typed", "type_filters": list(types), **more}


DWARF, VEHICLE = {"Subtype": "Dwarf"}, {"Subtype": "Vehicle"}
GROWS = [{"type": "AddPower", "value": 1}, {"type": "AddToughness", "value": 1}]
AS_A_CREATURE = {"type": "RecipientMatchesFilter", "filter": typed("Creature")}


def static(who: dict, modifications=GROWS, **more) -> tuple[dict, list]:
    head = {"mode": "Continuous", "affected": who, "modifications": modifications}
    return head | more, []


def effect(**fields) -> tuple[dict, list]:
    return {}, [{"effect": fields}]


def draws(who: dict) -> dict:
    return {"type": "Draw", "count": 1, "target": who}


def loses(who: dict) -> dict:
    return {"effect": {"type": "LoseLife", "amount": 1, "target": who}}


def gains_power(whose: str, who: dict | None = None) -> dict:
    power = {"type": "Ref", "qty": {"type": "Power", "scope": {"type": whose}}}
    return {"effect": {"type": "GainLife", "amount": power, "target": who}}


def named(name: str) -> dict:
    return {"type": "Named", "name": name}


CHOOSES_ONE = {"effect": {"type": "TargetOnly", "target": OPPONENT}}
SCOPED, BOTH = {"type": "ScopedPlayer"}, YOU_AND_THAT_PLAYER
MAY_PAY = {"optional": True, "effect": {"type": "PayCost", "cost": 1}}
PUMP = {"type": "PumpAll", "power": 1, "toughness": 1}
SELF = {"type": "SelfRef"}
FLIES = {"type": "AddKeyword", "keyword": "Flying"}
LOSES_ALL = {"type": "RemoveAllAbilities"}
TAPS, PAYS = {"type": "Tap"}, {"type": "PayLife", "amount": 1}
ELVES = typed({"Subtype": "Elf"}, controller="You")
SMALL = typed("Card", properties=[{"type": "Cmc"}])


def asked(comparator: str, number: int) -> dict:
    """How many Elves there are, as a condition."""
    return {
        "type": "QuantityComparison",
        "lhs": {"type": "Ref", "qty": {"type": "ObjectCount", "filter": ELVES}},
        "comparator": comparator,
        "rhs": {"type": "Fixed", "value": number},
    }


def unless(condition: dict) -> dict:
    return {"type": "Not", "condition": condition}


def chosen(**more) -> tuple[dict, list]:
    """One of two modes, or however many ``more`` says."""
    link = {key: more.pop(key) for key in list(more) if key == "multi_target"}
    modal = {"min_choices": 1, "max_choices": 1, "mode_count": 2} | more
    return {}, [{"effect": {"type": "GenericEffect"}, "modal": modal} | link]


def deals(amount: int, who: dict, **more) -> dict:
    return {"effect": {"type": "DealDamage", "amount": amount, "target": who}} | more


AN_ELF = {"type": "ControlsType", "filter": ELVES}
DIES = {"constraint": ONCE_A_TURN, "valid_card": typed("Creature")}
IT, TARGET = {"type": "TriggeringSource"}, {"type": "ParentTarget"}
ENTWINED = {"type": "Mana", "cost": 2}


def holds(aim: dict, who: dict) -> tuple[dict, list]:
    """An instruction that makes ``who`` fly and aims at ``aim``."""
    flies = {"affected": who, "modifications": [FLIES]}
    return effect(type="GenericEffect", static_abilities=[flies], target=aim)


#: Two ways of writing one thing, and the near one that is another thing.
ALIKE = {
    "a creature with a number beside it, as one filter": (
        effect(type="Destroy", target={"type": "And", "filters": [ELVES, SMALL]}),
        effect(type="Destroy", target=ELVES | {"properties": SMALL["properties"]}),
        effect(type="Destroy", target=ELVES),
    ),
    "one or more of them, once each turn": (
        (DIES | {"mode": "ChangesZoneAll", "batched": True}, []),
        (DIES | {"mode": "ChangesZone"}, []),
        (DIES | {"mode": "Attacks"}, []),
    ),
    "a Cave is a land": (
        effect(type="Destroy", target=typed("Land", {"Subtype": "Cave"})),
        effect(type="Destroy", target=typed({"Subtype": "Cave"})),
        effect(type="Destroy", target=typed("Creature", {"Subtype": "Cave"})),
    ),
    "what the event is about, as the target and by its own name": (
        holds(IT, TARGET),
        holds({}, IT),
        holds({}, TARGET),
    ),
    "'its power' of what deals the damage": (
        ({"valid_source": SELF}, [gains_power("Anaphoric")]),
        ({"valid_source": SELF}, [gains_power("Source")]),
        ({"valid_source": SELF}, [gains_power("Target")]),
    ),
    "whom the body targets, beside this spell's cast": (
        (
            {"mode": "SpellCast", "valid_card": SELF, "valid_target": PLAYER},
            [loses(PLAYER)],
        ),
        ({"mode": "SpellCast", "valid_card": SELF}, [loses(PLAYER)]),
        ({"mode": "SpellCast"}, [loses(PLAYER)]),
    ),
    "that there is one": (
        static(SELF, condition=AN_ELF),
        static(SELF, condition=asked("GE", 1)),
        static(SELF, condition=asked("GE", 2)),
    ),
    "that there is none": (
        static(SELF, condition=unless({"type": "IsPresent", "filter": ELVES})),
        static(SELF, condition=asked("EQ", 0)),
        static(SELF, condition=asked("GE", 1)),
    ),
    "not three or more": (
        static(SELF, condition=unless(asked("GE", 3))),
        static(SELF, condition=asked("LE", 2)),
        static(SELF, condition=asked("LE", 3)),
    ),
    "what is given up is yours": (
        effect(type="Sacrifice", target=ELVES),
        effect(type="Sacrifice", target=typed({"Subtype": "Elf"})),
        effect(type="Sacrifice", target=typed("Creature", {"Subtype": "Elf"})),
    ),
    "up to one of several modes": (
        chosen(min_choices=0, multi_target=UP_TO_ONE),
        chosen(min_choices=0),
        chosen(),
    ),
    "every mode for the entwine cost": (
        chosen(max_choices=2, entwine_cost=ENTWINED),
        chosen(),
        chosen(max_choices=2),
    ),
    "'instead' behind an instruction, and 'otherwise'": (
        (
            {},
            [
                deals(2, PLAYER),
                deals(4, TARGET, condition={"type": INSTEAD, "inner": AN_ELF}),
            ],
        ),
        (
            {},
            [
                deals(4, PLAYER, condition=AN_ELF)
                | {"else_ability": deals(2, TARGET, kind="Spell")}
            ],
        ),
        ({}, [deals(2, PLAYER), deals(4, TARGET, condition=AN_ELF)]),
    ),
    "the same condition again on what stands behind it": (
        ({}, [loses(PLAYER) | {"condition": AN_ELF}, loses(YOU)]),
        (
            {},
            [
                loses(PLAYER) | {"condition": AN_ELF},
                loses(YOU) | {"condition": AN_ELF},
            ],
        ),
        (
            {},
            [
                loses(PLAYER) | {"condition": AN_ELF},
                loses(YOU) | {"condition": asked("GE", 2)},
            ],
        ),
    ),
    "the parts of a cost in any order": (
        ({"cost": {"type": "Composite", "costs": [TAPS, PAYS]}}, []),
        ({"cost": {"type": "Composite", "costs": [PAYS, TAPS]}}, []),
        ({"cost": {"type": "Composite", "costs": [PAYS, PAYS]}}, []),
    ),
    "a filter's parts in any order": (
        effect(type="Destroy", target=typed("Creature", {"Non": "Land"})),
        effect(type="Destroy", target=typed({"Non": "Land"}, "Creature")),
        effect(type="Destroy", target=typed({"Non": "Land"}, "Artifact")),
    ),
    "'you may' on the event and again on its body": (
        ({"optional": True}, [{"optional": True, "effect": {"type": "Draw"}}]),
        ({"optional": True}, [{"effect": {"type": "Draw"}}]),
        ({}, [{"effect": {"type": "Draw"}}]),
    ),
    "a static boost of a kind is one of its creatures": (
        static(typed(DWARF)),
        static(typed("Creature", DWARF)),
        static(typed("Creature")),
    ),
    "a Vehicle as long as it is a creature": (
        static(typed("Artifact", VEHICLE), condition=AS_A_CREATURE),
        static(typed("Creature", VEHICLE)),
        static(typed("Creature", VEHICLE), condition={"type": "YourTurn"}),
    ),
    "a land type is a land's alone": (
        effect(type="Destroy", target=typed("Land", {"Subtype": "Forest"})),
        effect(type="Destroy", target=typed({"Subtype": "Forest"})),
        effect(type="Destroy", target=typed("Creature", {"Subtype": "Forest"})),
    ),
    "an Equipment is an artifact": (
        effect(type="Destroy", target=typed("Artifact", {"Subtype": "Equipment"})),
        effect(type="Destroy", target=typed({"Subtype": "Equipment"})),
        effect(type="Destroy", target=typed("Creature", {"Subtype": "Equipment"})),
    ),
    "a Shrine is an enchantment": (
        effect(type="Destroy", target=typed("Enchantment", {"Subtype": "Shrine"})),
        effect(type="Destroy", target=typed({"Subtype": "Shrine"})),
        effect(type="Destroy", target=typed("Creature", {"Subtype": "Shrine"})),
    ),
    "a hyphen in a subtype": (
        effect(type="Destroy", target=typed({"Subtype": "Assembly-Worker"})),
        effect(type="Destroy", target=typed({"Subtype": "Assembly Worker"})),
        effect(type="Destroy", target=typed({"Subtype": "Worker"})),
    ),
    "a token's line in any order": (
        effect(type="Token", types=["Creature", "Assembly-Worker"], name="A-B"),
        effect(type="Token", types=["Assembly Worker", "Creature"], name="A-B"),
        effect(type="Token", types=["Assembly Worker", "Creature"], name="A B"),
    ),
    "what is added in any order, and +0": (
        static(SELF, [GROWS[0], FLIES, {"type": "AddToughness", "value": 0}]),
        static(SELF, [FLIES, GROWS[0]]),
        static(SELF, [FLIES, GROWS[1]]),
    ),
    "what is taken away keeps its place": (
        static(SELF, [LOSES_ALL, FLIES, GROWS[0]]),
        static(SELF, [LOSES_ALL, FLIES, GROWS[0], {"type": "AddPower", "value": 0}]),
        static(SELF, [FLIES, LOSES_ALL, GROWS[0]]),
    ),
    "whom the body targets, beside a card that enters": (
        ({"mode": "ChangesZone", "valid_target": PLAYER}, [loses(PLAYER)]),
        ({"mode": "ChangesZone"}, [loses(PLAYER)]),
        ({"mode": "ChangesZone", "valid_target": SELF}, [loses(PLAYER)]),
    ),
    "whom the body targets, beside an attack": (
        ({"mode": "Attacks", "valid_target": PLAYER}, [loses(PLAYER)]),
        ({"mode": "Attacks"}, [loses(PLAYER)]),
        ({"mode": "Attacks", "valid_target": PLAYER}, [loses(YOU)]),
    ),
    "'its power' of the permanent alone": (
        ({"valid_card": SELF}, [gains_power("Anaphoric")]),
        ({"valid_card": SELF}, [gains_power("Source")]),
        ({"valid_card": SELF}, [gains_power("Target")]),
    ),
    "'you and target opponent each draw'": (
        ({}, [CHOOSES_ONE, {"player_scope": BOTH, "effect": draws(SCOPED)}]),
        ({}, [{"effect": draws(YOU)}, {"effect": draws(OPPONENT)}]),
        ({}, [CHOOSES_ONE, {"effect": draws(YOU)}]),
    ),
    "a player named again": (
        ({}, [loses(PLAYER), loses({"type": "ParentTarget"})]),
        ({}, [loses(PLAYER), loses(THAT_PLAYER)]),
        ({}, [loses(PLAYER), loses(PLAYER)]),
    ),
    "'if you do' behind a 'you may'": (
        ({}, [MAY_PAY, {"effect": {"type": "Draw"}, "condition": IF_YOU_DO}]),
        ({}, [MAY_PAY, {"effect": {"type": "Draw"}}]),
        ({}, [MAY_PAY, {"effect": {"type": "Draw"}, "sub_link": ALL_THE_SAME}]),
    ),
    "the cards in your hand": (
        effect(type="Draw", count={"type": "Ref", "qty": EACH_IN_HAND}),
        effect(type="Draw", count={"type": "Ref", "qty": HAND}),
        effect(type="Draw", count={"type": "Ref", "qty": {**HAND, "player": PLAYER}}),
    ),
    "a name in any case": (
        effect(type="Destroy", target=typed(properties=[named("Aether Burst")])),
        effect(type="Destroy", target=typed(properties=[named("aether burst")])),
        effect(type="Destroy", target=typed(properties=[named("Burst")])),
    ),
    "'card' beside a name": (
        effect(type="Destroy", target=typed("Card", properties=[named("A")])),
        effect(type="Destroy", target=typed(properties=[named("A")])),
        effect(type="Destroy", target=typed("Creature", properties=[named("A")])),
    ),
    "'permanent' beside a permanent's type": (
        effect(type="Destroy", target=typed("Artifact", "Permanent")),
        effect(type="Destroy", target=typed("Artifact")),
        effect(type="Destroy", target=typed("Permanent")),
    ),
    "'permanent' beside a subtype says more": (
        effect(type="Destroy", target=typed(DWARF, "Permanent")),
        effect(type="Destroy", target=typed("Permanent", DWARF)),
        effect(type="Destroy", target=typed(DWARF)),
    ),
    "a resting value": (
        effect(type="Destroy", cant_regenerate=False, target=None),
        effect(type="Destroy"),
        effect(type="Destroy", cant_regenerate=True),
    ),
}


def test_its_power_is_the_targets_where_there_is_one():
    """ "Destroy target creature. You gain life equal to its power" is no life for the
    power of the permanent that says so."""
    aims = {"effect": {"type": "Destroy", "target": typed("Creature")}}
    its, own = (
        compare.settled({"valid_card": SELF}, [aims, gains_power(whose)])
        for whose in ("Anaphoric", "Source")
    )
    assert its != own


@pytest.mark.parametrize("what", ALIKE)
def test_two_ways_of_writing_one_thing(what):
    one, other, another = (compare.settled(*form) for form in ALIKE[what])
    assert one == other
    assert list(compare.differences(one, another))


@pytest.mark.parametrize(
    ("whole", "each"),
    [
        (  # Sylvan Advocate: "this creature and land creatures you control"
            {"affected": {"type": "Or", "filters": [SELF, ELVES]}},
            [{"affected": SELF}, {"affected": ELVES}],
        ),
        (  # Grakk the Pacifist
            {"mode": "CantAttackOrBlock", "affected": SELF},
            [
                {"mode": "CantAttack", "affected": SELF},
                {"mode": "CantBlock", "affected": SELF},
            ],
        ),
        (  # two kinds are one rule
            {"affected": {"type": "Or", "filters": [ELVES, typed(DWARF)]}},
            [{"affected": {"type": "Or", "filters": [ELVES, typed(DWARF)]}}],
        ),
    ],
)
def test_a_rule_for_this_and_for_others_is_two(whole, each):
    face = {"name": "Glum Lantern", "static_abilities": [whole]}
    assert [unit.head for unit in compare.units(face)] == each


def test_a_choice_among_a_spells_modes_is_one_ability():
    modes = [{"kind": "Spell", "effect": draws(who)} for who in (YOU, OPPONENT)]
    modal = {"min_choices": 1, "max_choices": 1, "mode_count": 2}
    face = {"name": "Glum Lantern", "abilities": modes, "modal": modal}
    (unit,) = compare.units(face)
    (link,) = unit.links
    assert (link["modal"], link["mode_abilities"]) == (modal, modes)


def test_a_keyword_with_a_cost_is_an_ability_and_a_bare_one_is_none():
    face = {"name": "Glum Lantern", "keywords": ["Flying", {"Entwine": ENTWINED}]}
    (unit,) = compare.units(face)
    assert (unit.kind, unit.head) == ("keywords", {"Entwine": ENTWINED})


def test_only_a_boost_loses_its_creature():
    """ "Destroy target Angel" is no "destroy target Angel creature"."""
    angel, creature = (
        typed({"Subtype": "Angel"}),
        typed("Creature", {"Subtype": "Angel"}),
    )
    forms = [
        compare.settled(*effect(type="Destroy", target=t)) for t in (angel, creature)
    ]
    assert forms[0] != forms[1]
    gains = [*GROWS, {"type": "AddKeyword", "keyword": "Flying"}]
    forms = [compare.settled(*static(t, gains)) for t in (angel, creature)]
    assert forms[0] != forms[1]


def test_a_boost_made_on_resolution_keeps_its_creature_apart():
    """A land that becomes a Dwarf creature later was among the Dwarves, and not among
    the Dwarf creatures (CR 611.2c)."""
    dwarves, creatures, things = (
        compare.settled(*effect(**PUMP, target=typed(*kinds)))
        for kinds in ((DWARF,), ("Creature", DWARF), ("Artifact", DWARF))
    )
    assert dwarves != creatures
    assert compare.but_creature(dwarves) == compare.but_creature(creatures)
    assert compare.but_creature(dwarves) != compare.but_creature(things)


def except_by(kind: dict) -> tuple[dict, list]:
    return {"mode": {"CantBeBlockedExceptBy": {"kind": kind}}}, []


def test_a_kind_inside_an_ability_is_compared():
    """ "Except by black creatures" is no "except by three or more"."""
    black, three = (
        compare.settled(*except_by(kind))
        for kind in ({"Quality": typed("Creature")}, {"MinBlockers": {"min": 3}})
    )
    assert black != three
    counter = {"type": "GivePlayerCounter", "count": 1}
    poison, experience = (
        compare.settled(*effect(**counter, kind=kind)) for kind in ("Poison", "Xp")
    )
    assert poison != experience


def test_an_ability_in_an_instruction_is_compared_as_its_instructions():
    def delayed(**more) -> dict:
        inner = {"kind": "Spell", "effect": {"type": "Draw"}, **more}
        return compare.settled(*effect(type="CreateDelayedTrigger", effect=inner))

    behind = {"kind": "Spell", "effect": {"type": "GainLife"}}
    assert delayed() == delayed(description="Draw.", sub_ability=None)
    assert delayed() != delayed(sub_ability=behind)
    assert delayed(sub_ability=behind) == delayed(
        sub_ability={**behind, "sub_link": "SequentialSibling"}
    )
    assert delayed() == delayed(kind="Activated")  # inside an activated ability
    assert delayed() != delayed(kind="Activated", cost={"type": "Tap"})


def test_combat_damage_is_not_any_damage():
    any_damage, combat = (
        unit_of(card, "triggers").head["damage_kind"]
        for card in ("Abyssal Specter", "Banshee of the Dread Choir")
    )
    unit = unit_of("Abyssal Specter", "triggers")
    assert (any_damage, combat) == ("Any", "CombatOnly")
    assert settled(unit) == compare.settled(
        {k: part for k, part in unit.head.items() if k != "damage_kind"}, unit.links
    )
    assert settled(unit) != compare.settled(
        unit.head | {"damage_kind": combat}, unit.links
    )


def test_what_is_chosen_on_resolution_is_no_target():
    """Agitator Ant: each player MAY put counters on a creature they control."""
    unit = unit_of("Agitator Ant", "triggers")
    assert unit.links[0]["target_choice_timing"] == "Resolution"
    aimed = [{**unit.links[0], "target_choice_timing": "Stack"}, *unit.links[1:]]
    silent = [{**unit.links[0], "target_choice_timing": None}, *unit.links[1:]]
    assert compare.settled(unit.head, aimed) == compare.settled(unit.head, silent)
    assert compare.settled(unit.head, aimed) != settled(unit)


def joined(*links: tuple[str, str | None, dict]) -> dict:
    """Instructions by name, how each is joined to the one before, and its fields."""
    return compare.settled(
        {},
        [
            {"kind": "Spell", "effect": {"type": name}, "sub_link": how, **more}
            for name, how, more in links
        ],
    )


NEXT = "SequentialSibling"
MAY = {"optional": True}
DONE = {"condition": {"type": "EffectOutcome", "signal": "OptionalEffectPerformed"}}
NOT_DONE = {"condition": {"type": "Not", "condition": DONE["condition"]}}


def test_whether_an_instruction_happens_all_the_same_is_compared_behind_a_may():
    """ "You may shuffle. Draw a card." draws whether or not; "you may shuffle and draw a
    card" does not. Without a "may" the two are one."""
    draw = ("Draw", NEXT, {})
    with_it = ("Draw", None, {})
    assert joined(("Shuffle", None, MAY), draw) != joined(
        ("Shuffle", None, MAY), with_it
    )
    assert joined(("Shuffle", None, {}), draw) == joined(("Shuffle", None, {}), with_it)
    # under the same "may", further down
    chain = (("Shuffle", None, MAY), ("Scry", None, {}))
    assert joined(*chain, draw) != joined(*chain, with_it)
    # what happens all the same is behind no "may" any more
    free = (("Shuffle", None, MAY), draw)
    assert joined(*free, ("Scry", NEXT, {})) == joined(*free, ("Scry", None, {}))


@pytest.mark.parametrize("said", [DONE, NOT_DONE, {"condition": {"type": "WhenYouDo"}}])
def test_if_you_do_says_it_by_itself(said):
    """However it is joined; and what comes behind it is under the same question."""
    first = ("Shuffle", None, MAY)
    assert joined(first, ("Draw", NEXT, said)) == joined(first, ("Draw", None, said))
    chain = (first, ("Draw", None, said))
    assert joined(*chain, ("Scry", NEXT, {})) != joined(*chain, ("Scry", None, {}))


# -- the pairing and the count -----------------------------------------------------------------


def result(xmage, ours_of=None) -> compare.Result:
    wholes = compare.whole_abilities(xmage).wholes
    return compare.compare(wholes, ours_of or records(*NAMES))


def test_the_abilities_both_read_are_counted(xmage):
    mapped = compare.whole_abilities(xmage)
    assert mapped.missing == Counter({"GlumAbility": 1, "GlowAbility": 1})
    found = compare.compare(mapped.wholes, records(*NAMES))
    assert {row.card: row.verdict for row in found.rows} == dict.fromkeys(NAMES, "same")
    assert found.without_record == 1  # the invented card
    lines = list(compare.counted(found, mapped))
    assert lines[0].startswith("compared 3 abilities: 3 the same, 0 different, 0 we")
    assert "2 abilities with a piece not mapped: GlumAbility 1" in lines[3]


def changed(card: str, old: str, new: str) -> ours.Records:
    """The records with one card's text of JSON changed."""
    blobs = []
    for name in NAMES:
        text = json.dumps(records(name).face(source.card_key(name), 1))
        if name == card:
            assert old in text
            text = text.replace(old, new)
        blobs.append(f"[{text}]".encode())
    return ours.Records(blobs, correct=lambda record: record)


@pytest.mark.parametrize("where", ["GainLifeEffect", "translate", "read", "judge"])
def test_a_fault_of_our_own_ends_no_other_card(xmage, monkeypatch, where):
    """The card is named and refused; the others are compared."""

    def breaks(given, *rest, **more):
        told = str(getattr(given, "text", given))
        if where == "GainLifeEffect" or "3 life" in told or "FootNinjas" in told:
            raise IndexError("no such thing")
        return right(given, *rest, **more)

    owner, name = {
        "translate": (compare.record, "translate"),
        "read": (compare, "read_file"),
        "judge": (compare, "judge"),
    }.get(where, (None, ""))
    if owner is None:
        monkeypatch.setitem(compare.record.pieces.PIECES, where, breaks)
    else:
        right = getattr(owner, name)
        monkeypatch.setattr(owner, name, breaks)
    mapped = compare.whole_abilities(xmage)
    found = compare.compare(mapped.wholes, records(*NAMES))
    others = set() if owner is None else {"Sacred Nectar", "Campfire"}
    assert {row.card for row in found.rows} == others
    (line,) = [x for x in compare.counted(found, mapped) if x.startswith("REFUSED")]
    assert "footninjas: BROKEN IndexError: no such thing" in line


def test_the_battlefield_said_and_not_said_is_one():
    """A card that names no zone means the battlefield (CR 109.2); another is another."""
    plain = {"type": "Typed", "type_filters": ["Creature"]}

    def normal(zone: str) -> object:
        return compare.normal(
            plain | {"properties": [{"type": "InZone", "zone": zone}]}
        )

    assert normal("Battlefield") == compare.normal(plain)
    assert normal("Graveyard") != compare.normal(plain)


def test_the_cards_a_row_of_the_tests_can_name(xmage):
    """A card that the snapshot only mentions is none of its own."""
    found = result(xmage)
    found.rows.append(dataclasses.replace(found.rows[0], card="Mishra's Foundry"))
    told = compare.provable(found, Path(__file__).parents[2])
    assert told.endswith("snapshot: Campfire; Foot Ninjas; Sacred Nectar")
    assert compare.provable(found, xmage).endswith(": none")


def test_a_piece_is_proved_by_asking_for_it(xmage, monkeypatch):
    """One no card proves is left out, but where the command names it; and then only
    what it stands in is counted."""
    monkeypatch.setattr(compare.record.pieces, "UNPROVEN", {"GainLifeEffect"})
    assert compare.whole_abilities(xmage).wholes == []
    asked = compare.whole_abilities(xmage, piece="GainLifeEffect")
    assert len(asked.wholes) == 4
    assert +asked.missing == Counter()
    assert +compare.whole_abilities(xmage, piece="GlumEffect").missing == Counter(
        {"GlumAbility": 1}
    )


def test_a_difference_is_named_by_its_place(xmage):
    found = result(xmage, changed("Foot Ninjas", '"value": 3', '"value": 5'))
    (row,) = [row for row in found.rows if row.verdict == "differs"]
    assert row.differences == [("links[0].effect.amount.value", "5", "3")]
    assert row.beside == []  # a bare keyword's record is never taken for another's
    lines = list(compare.told([row]))
    assert lines[0] == "DIFFERENT:"
    assert "When this creature enters, you gain 3 life." in lines[1]


def test_a_difference_beside_an_ability_not_mapped_comes_apart(xmage):
    found = result(xmage, changed("Campfire", '"value": 2', '"value": 5'))
    (row,) = [row for row in found.rows if row.verdict == "differs"]
    assert row.beside == ["GlumAbility"]
    lines = list(compare.told([row]))
    assert lines[0] == "DIFFERENT, or another ability's that is not mapped:"
    assert "(beside GlumAbility)" in lines[1]


def test_ours_left_unread_is_no_difference(xmage):
    unread = changed("Sacred Nectar", '"type": "GainLife"', '"type": "Unimplemented"')
    found = result(xmage, unread)
    assert found.count("unread") == 1
    told = list(compare.counted(found, compare.whole_abilities(xmage)))
    assert "left unread by us: Sacred Nectar" in told


def with_parked(card: str, clause: str, *gone: str) -> ours.Records:
    """A card's record with ``clause`` left unread where phase puts one on a permanent:
    among a spell's instructions. ``gone``: the lists of abilities it has lost."""
    face = copy.deepcopy(records(card).face(source.card_key(card), 1))
    face |= {name: [] for name in gone}
    said = f"Static pattern matched but line failed static parser: {clause}"
    effect = {"type": "Unimplemented", "name": "glum", "description": said}
    face["abilities"] = [
        *face["abilities"],
        {"kind": "Spell", "effect": effect, "description": clause},
    ]
    return ours.Records([json.dumps([face]).encode()], correct=lambda record: record)


THREE_LIFE = "When ~ enters, you gain 3 life."


def test_a_clause_parked_elsewhere_makes_the_ability_unread_and_not_different(xmage):
    parked = with_parked("Foot Ninjas", THREE_LIFE, "triggers")
    (row,) = [row for row in result(xmage, parked).rows if row.card == "Foot Ninjas"]
    assert (row.verdict, row.differences) == ("unread", [])
    other = with_parked("Foot Ninjas", "Sneak {2}{W}", "triggers")
    (row,) = [row for row in result(xmage, other).rows if row.card == "Foot Ninjas"]
    assert row.verdict == "differs"


def test_no_ability_of_that_kind_in_ours_is_a_difference(xmage):
    gone = changed("Foot Ninjas", '"triggers"', '"other"')
    (row,) = [row for row in result(xmage, gone).rows if row.verdict == "differs"]
    assert row.differences == [("triggers", "none of this kind", "one")]


def test_a_boost_that_is_the_same_but_for_creature_is_counted_apart(tmp_path):
    statements = """
        // {1}{R}: Dragons you control get +1/+0 until end of turn.
        this.addAbility(new SimpleActivatedAbility(
            new BoostControlledEffect(1, 0, Duration.EndOfTurn,
                new FilterCreaturePermanent(SubType.DRAGON)),
            new ManaCostsImpl<>("{1}{R}")));
    """
    cards = {"LathlissDragonQueen": statements}
    mapped = compare.whole_abilities(folder(tmp_path, cards, LIBRARY_TEXTS))
    found = compare.compare(mapped.wholes, records("Lathliss, Dragon Queen"))
    assert [row.verdict for row in found.rows] == [compare.BUT_CREATURE]
    lines = list(compare.counted(found, mapped))
    assert "0 the same, 0 different" in lines[0]
    assert lines[2].endswith(": 1 (Lathliss, Dragon Queen)")


def test_of_two_trees_only_what_is_new_is_told(xmage):
    right = result(xmage)
    wrong = result(xmage, changed("Foot Ninjas", '"value": 3', '"value": 5'))
    unread = result(xmage, changed("Foot Ninjas", '"GainLife"', '"Unimplemented"'))
    for base, head, new, gained in (
        (right, right, [], 0),
        (wrong, wrong, [], 0),
        (right, wrong, ["Foot Ninjas"], 0),
        (unread, wrong, ["Foot Ninjas"], 0),
        (right, unread, ["Foot Ninjas"], 0),
        (wrong, unread, [], 0),
        (unread, right, [], 1),
        (wrong, right, [], 1),
    ):
        rows, more = compare.news(base, head)
        assert ([row.card for row in rows], more) == (new, gained)
    assert "now unread" in "\n".join(compare.told(compare.news(right, unread)[0]))


# -- the probe and the command -------------------------------------------------------------------


def probe():
    spec = importlib.util.spec_from_file_location(
        "xmage_records_probe", isolation.PROBES / "xmage_records_probe.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_probe_prints_the_records_of_the_cards_named(monkeypatch, tmp_path, capsys):
    module = probe()
    cards = [*NAMES, "Trial // Error", "Juzám Djinn"]
    for name in cards:
        for face in name.split(" // "):
            assert module.card_key(face) == source.card_key(face)
    blobs = {name: json.dumps(phase_records(name)).encode() for name in cards}
    monkeypatch.setattr(module.trees, "_record_blobs", lambda _path: blobs)
    wanted = tmp_path / "names.json"
    wanted.write_text(json.dumps(["campfire", "trialerror"]))
    monkeypatch.setattr("sys.argv", ["probe", str(wanted)])
    module.main()
    printed = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert sorted(face["name"] for card in printed for face in card) == [
        "Campfire",
        "Error",
        "Trial",
    ]
    right = records("Campfire").face("campfire", 1)
    assert next(c for c in printed if c[0]["name"] == "Campfire") == [right]


@pytest.fixture
def probed(monkeypatch, tmp_path):
    """Stand in for the probe: each tree's answer, by its name."""
    answers: dict[str, list[str]] = {}

    def run_probe(_root, _repo, src, name, args, *, capture):
        assert (name, capture) == ("xmage_records_probe.py", True)
        assert json.loads(Path(args[0]).read_text())
        lines = answers.get(str(src))
        code = 0 if lines is not None else 1
        out = "\n".join(lines or [])
        return subprocess.CompletedProcess([], code, out, "no such tree")

    monkeypatch.setattr(isolation, "run_probe", run_probe)
    monkeypatch.setenv("MTG_SKILLS_SLICE_KIT_DIR", str(tmp_path / "kit"))
    face = records("Foot Ninjas").face("footninjas", 1)
    answers["right"] = [json.dumps([face])]
    answers["wrong"] = [json.dumps([face]).replace('"value": 3', '"value": 5')]
    answers["another"] = [json.dumps(phase_records("Terror"))]
    answers["empty"] = []
    return answers


def ended(*argv: str) -> int:
    with pytest.raises(SystemExit) as end:
        xmage_kit.main(list(argv))
    return end.value.code


@pytest.mark.parametrize(
    ("argv", "code", "says"),
    [
        (("right",), 0, "compared 1 abilities: 1 the same"),
        (("wrong",), 3, "links[0].effect.amount.value"),
        (("right", "wrong"), 3, "1 new differences, 0 newly the same"),
        (("wrong", "right"), 0, "0 new differences, 1 newly the same"),
        (("wrong", "wrong"), 0, "0 new differences, 0 newly the same"),
        (("right", "--piece", "GainLifeEffect"), 0, "compared 1 abilities"),
        (("right", "--piece", "GlumEffect"), 2, "missing: GlumAbility 1"),
        (("right", "--piece", "WanEffect"), 2, "no ability with WanEffect is mapped"),
        (("empty",), 2, "NOTHING was compared"),
        (("another",), 2, "NOTHING was compared"),
        (("gone",), 2, "no such tree, NOTHING was compared"),
    ],
)
@pytest.mark.usefixtures("xmage", "probed")
def test_how_compare_ends(capsys, argv, code, says):
    assert ended("compare", *argv) == code
    told = capsys.readouterr()
    assert says in told.out + told.err


def test_compare_without_xmages_folder_ends_2(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv(source.ENV, str(tmp_path / "no"))
    monkeypatch.setenv("MTG_SKILLS_SLICE_KIT_DIR", str(tmp_path / "kit"))
    assert ended("compare", "right") == 2
    assert "no XMage text" in capsys.readouterr().err


# invariant: asked more strictly than before, and as true as it was
def test_nothing_in_production_reads_xmage():
    """It compares and drafts; no number and no card read may come to depend on it."""
    package = Path(compare.__file__).parent.parent
    users = {
        path.relative_to(package).as_posix()
        for path in package.rglob("*.py")
        if not path.is_relative_to(package / "_xmage")
        and re.search(r"_xmage|xmage[-_]kit", path.read_text())
    }
    assert users == {
        "xmage_kit.py",
        "_slice_kit/prereview.py",
        "_slice_kit/probes/xmage_records_probe.py",
    }


# -- its section of the pre-review -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("trees", "verdict", "says"),
    [
        (("right", "wrong"), "LOOK", "1 abilities newly read otherwise"),
        (("wrong", "right"), "PASS", ""),
        (("right", "gone"), "NOT CHECKED", "no such tree"),
    ],
)
@pytest.mark.usefixtures("xmage", "probed")
def test_the_pre_review_shows_it_and_sends_nothing_back(
    tmp_path, monkeypatch, trees, verdict, says
):
    monkeypatch.setattr(prereview, "HARD", [])
    monkeypatch.setattr(prereview, "BROKEN", [])
    monkeypatch.setattr(prereview, "NOT_CHECKED", [])
    lines, how, said = prereview.sec15(*trees, tmp_path / "kit")
    assert (how, says in said) == (verdict, True)
    assert lines[0].startswith("## 15.")
    assert (prereview.HARD, prereview.BROKEN) == ([], [])
    assert bool(prereview.NOT_CHECKED) == (verdict == "NOT CHECKED")


# -- draft -----------------------------------------------------------------------------------------


def test_a_draft_is_headed_and_every_hole_helped(xmage):
    unread = changed("Campfire", '"type": "ChangeZoneAll"', '"type": "Unimplemented"')
    lines = list(drafts.drafts(xmage, unread, "Campfire", every=False, as_json=False))
    assert lines[0].startswith("DRAFT, checked by nobody: Campfire")
    text = "\n".join(lines)
    assert "why: GlumAbility" in text
    assert "draft of unknown" in text
    assert "You gain 2 life" not in text.partition("XMage")[0]  # that one we read
    assert lines[-1] == "The licence of nobody"


def test_a_draft_of_every_ability_in_phases_own_form(xmage):
    lines = list(
        drafts.drafts(xmage, records(*NAMES), "Foot Ninjas", every=True, as_json=True)
    )
    (drafted,) = [json.loads(x) for x in lines if x.startswith("{") and "mode" in x]
    face = records("Foot Ninjas").face("footninjas", 1)
    (theirs,) = compare.units({"triggers": [drafted]})
    (mine,) = compare.units({"triggers": face["triggers"]})
    assert settled(theirs) == settled(mine)
    assert drafted["description"] == "When this creature enters, you gain 3 life."


def test_a_draft_names_a_piece_no_card_proves(xmage, monkeypatch):
    monkeypatch.setattr(compare.record.pieces, "UNPROVEN", {"GainLifeEffect"})
    how = {"every": True, "as_json": False}
    lines = list(drafts.drafts(xmage, records(*NAMES), "Sacred Nectar", **how))
    assert [x.split(":")[0] for x in lines if "GainLifeEffect is mapped" in x] == [
        "  UNPROVEN"
    ]


def draft_of(xmage, ours_of: ours.Records, card: str) -> list[str]:
    return list(drafts.drafts(xmage, ours_of, card, every=False, as_json=False))


def test_a_clause_parked_elsewhere_is_drafted_beside_its_record(xmage):
    lines = draft_of(
        xmage, with_parked("Foot Ninjas", THREE_LIFE, "triggers"), "Foot Ninjas"
    )
    at = lines.index("When this creature enters, you gain 3 life.")
    assert "Unimplemented" in lines[at + 2]
    assert "draft of triggers" in lines[at + 3]


def test_an_unread_clause_no_ability_is_for_is_named(xmage):
    clause = "Fold this card into the shape of a boat."
    lines = draft_of(xmage, with_parked("Foot Ninjas", clause), "Foot Ninjas")
    said = f"UNREAD BY US, and no ability of XMage's was found for it: {clause}"
    assert lines.count(said) == 1


def test_an_ability_of_no_paragraph_found_is_under_a_heading_of_its_own(xmage):
    """Whether it is read is not known. A keyword our record has is, by its name."""
    statements = """
        // Something else altogether, by our own hand
        this.addAbility(new EntersBattlefieldTriggeredAbility(new GainLifeEffect(3)));
        // Something else altogether
        this.addAbility(new SneakAbility(this, "{2}{W}"));
    """
    folder(xmage, {"FootNinjas": statements}, {})
    lines = draft_of(xmage, records("Foot Ninjas"), "Foot Ninjas")
    (at,) = [i for i, line in enumerate(lines) if line.startswith("WHETHER WE READ")]
    (found,) = [i for i, line in enumerate(lines) if line.startswith("NO PARAGRAPH")]
    assert at < found
    assert "EntersBattlefieldTriggeredAbility" in lines[found + 1]


def test_a_card_we_read_needs_no_draft(xmage):
    lines = list(
        drafts.drafts(
            xmage, records(*NAMES), "Sacred Nectar", every=False, as_json=False
        )
    )
    assert lines[-1].startswith("no clause of it is marked unread; that is no proof")
    with pytest.raises(source.NothingReadError, match="no file for 'Glum'"):
        list(drafts.drafts(xmage, records(), "Glum", every=False, as_json=False))


def test_a_hole_shows_how_the_piece_is_made_and_our_forms(xmage, monkeypatch):
    """A piece with a file and other cards: its constructor and our records there."""
    monkeypatch.delitem(compare.record.pieces.PIECES, "GainLifeEffect")
    where = xmage / source.LIBRARY / "abilities" / "GainLifeEffect.java"
    where.parent.mkdir(parents=True)
    where.write_text("class GainLifeEffect { public GainLifeEffect(int life) { } }")
    lines = list(
        drafts.drafts(
            xmage, records(*NAMES), "Sacred Nectar", every=True, as_json=False
        )
    )
    text = "\n".join(lines)
    assert "GainLifeEffect(int life)" in text
    assert "3 cards use it" in text
    assert "GainLife{amount=Fixed{value=#}}" in text


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (  # Spectacle Mage: the number asked beside the two kinds, or of each
            {
                "spell_filter": {
                    "type": "And",
                    "filters": [
                        {
                            "type": "Or",
                            "filters": [
                                {"type": "Typed", "type_filters": ["Instant"]},
                                {"type": "Typed", "type_filters": ["Sorcery"]},
                            ],
                        },
                        {
                            "type": "Typed",
                            "type_filters": ["Card"],
                            "properties": [{"type": "Cmc"}],
                        },
                    ],
                }
            },
            {
                "spell_filter": {
                    "type": "Or",
                    "filters": [
                        {
                            "type": "Typed",
                            "type_filters": [kind],
                            "properties": [{"type": "Cmc"}],
                        }
                        for kind in ("Instant", "Sorcery")
                    ],
                }
            },
        ),
        (  # The Aetherspark: "up to one target"
            {"multi_target": {"min": 0, "max": {"type": "Fixed", "value": 1}}},
            {"optional_targeting": True},
        ),
        (  # Ambition's Cost: you lose life, said with its player and without
            {"type": "LoseLife", "target": {"type": "Controller"}},
            {"type": "LoseLife"},
        ),
    ],
)
def test_what_phase_says_two_ways_is_one(one, other):
    assert compare.normal(one) == compare.normal(other)
