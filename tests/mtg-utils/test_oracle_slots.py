"""The slots of our own (``oracle.slots``): each has its texts on the page for phase, the
mirror takes its nodes, and a search tells the day phase says the fact itself."""

import ast
import copy
import csv
import io
import json
import re
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest
from test_oracle_echo import _said
from test_oracle_shapes import phase_alone, without
from test_our_rules_are_listed import snapshot_records

from mtg_utils import _card_ir
from mtg_utils._analysis.commander_need import commander_needs
from mtg_utils._analysis.links import cast_when, draw_impact, holds, how_many
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.noncreature_impact import link_word
from mtg_utils._analysis.links.token_bodies import card_token_body_links
from mtg_utils._analysis.links.wants import card_want_links
from mtg_utils._analysis.signals import extract_signals
from mtg_utils._card_ir import trees
from mtg_utils._card_ir.crosswalk.reads import (
    cast_zone_holds,
    combat_with_one_object,
    iter_typed_nodes,
    partner_kind,
    tag_of,
)
from mtg_utils._card_ir.mirror.build import build_substrate, our_nodes, slots_in
from mtg_utils._card_ir.mirror.infer import infer_schema
from mtg_utils._card_ir.mirror.loader import MirrorDriftError, fits, strict_load_card
from mtg_utils._card_ir.mirror.schema import MirrorSchema
from mtg_utils._card_ir.open_lines import reading
from mtg_utils._card_ir.oracle import assembly, read_own_words
from mtg_utils._card_ir.oracle.context import SELF, TRIGGERING, Named, ParseContext
from mtg_utils._card_ir.oracle.oracle_condition import (
    CastFor,
    condition,
    lower,
    type_unread_conditions,
)
from mtg_utils._card_ir.oracle.slots import SLOTS, Look, Node, Slot
from mtg_utils._card_ir.oracle.walk import Place, links, places
from mtg_utils._card_ir.trees import _committed_schema, corrected_record, drifted_faces
from mtg_utils.testkit import test_card, test_phase_records, test_signals

REPO = Path(__file__).parents[2]
PAGE = REPO / "docs/plans/phase-upstream-issues/our-own-slots.md"
PARTS = ["Says", "Declared", "Without it", "Today", "Looked for"]
#: ``{"slot", "card", "reading"}``: the sum of phase's own node for the card's line.
LINES = json.loads((REPO / "tests/fixtures/slot_lines.json").read_text())
#: What phase's own program writes for the rest of those lines (``program`` names it):
#: ``lines`` with a phrase it knows in the slot's stead, ``statics`` the same of a static
#: ability's condition, ``rules`` for its own way of saying what a rule of ours reads.
RESTS = json.loads((REPO / "tests/fixtures/slot_rests.json").read_text())

#: Cards of a slot whose line no rule reads yet, each with the piece that is missing.
#: A line that is read leaves this list; nothing else does.
STILL_OPEN: dict[str, str] = {
    "Hellkite Hatchling": "a static with a condition, 'if it devoured a creature'",
    "Thromok the Insatiable": "the X of the keyword itself, 'devoured this way'",
    "Sea Troll": "'Activate only if' the card itself fought a blue creature",
    "Avacyn's Judgment": "'instead', X damage divided among 'those permanents'",
    "Welcome to the Fold": "'instead', a control of 'that creature' with a condition",
    "From Under the Floorboards": "'instead create X of those tokens'",
    "Nick Fury, Agent of S.H.I.E.L.D.": "phase drops the condition on the card put",
    "Tetzin, Gnome Champion": "a trigger's event, whose adjective is a subtype",
    "The Golden-Gear Colossus": "phase drops what the target is, and whose",
    "Soul Swindler": "a static with a condition",
    "Promising Stairs": "phase drops the condition on the win",
    "Premature Burial": "'entered since', a property that has no window",
    "Arboria": "a static with a condition, whose player is the one attacked",
}

ZOMBIES = {
    "type": "Typed",
    "type_filters": ["Creature", {"Subtype": "Zombie"}],
    "controller": None,
    "properties": [],
}
ONE = {"type": "Fixed", "value": 1}


@pytest.fixture(scope="module")
def schema() -> MirrorSchema:
    held = _committed_schema()
    assert held is not None
    return held


# ── the table and its page ──────────────────────────────────────────────────────


def _headings() -> dict[str, str]:
    """The page's text by its heading."""
    _, *parts = re.split(r"^## (.+)\n", PAGE.read_text(), flags=re.MULTILINE)
    names = parts[::2]
    assert len({*names}) == len(names), "a heading stands twice"
    return dict(zip(names, parts[1::2], strict=True))


def test_every_slot_has_its_heading_and_every_heading_its_slot():
    assert [*_headings()] == [slot.name for slot in SLOTS]


@pytest.mark.parametrize("slot", SLOTS, ids=lambda s: s.name)
def test_a_heading_holds_its_five_parts(slot):
    text = _headings()[slot.name]
    assert re.findall(r"^- \*\*(.+?)\*\*", text, flags=re.MULTILINE) == PARTS
    [declared] = re.findall(
        r"^```rust\n(.+?)^```", text, flags=re.MULTILINE | re.DOTALL
    )
    assert re.search(r"/// (CR|DD)", declared)
    assert re.split(r"::|\.", slot.name)[-1] in declared


# ── phase says it itself: the searches ──────────────────────────────────────────


def _made_up(slot: Slot, look: Look) -> dict:
    """A record as phase would write it with the slot in it."""
    if slot.nodes and not (look.says and look.at):
        return {"abilities": [{n.at: copy.deepcopy(n.node)} for n in slot.nodes]}
    return {"condition": {"type": look.of, look.at: look.says}}


# invariant: it asks every slot there is, the earlier ones too
@pytest.mark.parametrize("slot", SLOTS, ids=lambda s: s.name)
def test_a_record_of_phases_with_the_slot_sets_every_search_off(slot):
    for look in slot.looks:
        alone = Slot(slot.name, (look,), slot.nodes)
        assert slots_in(_made_up(slot, look), [alone]) == [slot.name], look


def test_no_record_of_phases_says_a_fact_of_ours():
    said = {
        str(rec["name"]): found
        for rec in snapshot_records()
        if (found := slots_in(rec, SLOTS))
    }
    assert not said, "phase's form is written now, and the slot goes"


def _one(name: str, *looks: Look) -> Slot:
    return Slot(name, looks)


#: Rows as the slices to come will write them, for the ways of searching alone.
DEVOURED = _one("DevouredCount", Look(says="DevouredCount"))
ENTERED = _one("window", Look(at="window", of="BattlefieldEntriesThisTurn"))
MADNESS = _one("Madness", Look(says="Madness", at="variant", of="CastVariantPaid"))
SOLVED = _one("SourceIsSolved", Look(says="SourceIsSolved"))
POOL = _one("ChooseFromPool", Look(says="choose_from_pool"))
INCORPORATE = _one("Incorporate", Look(says="Incorporate"))
ADD_TYPE = _one("AddType", Look(says="AddType", at="modifications", of="GrantAbility"))
WARP = _one("NonMana", Look(says="NonMana", at="Warp"))
BASE = _one("power", Look(at="power", of="SetBasePowerToughness", holds_node=True))
SPEND = _one("SpendOnlyManaFrom", Look(says="SpendOnlyManaFrom"))


def _entered(**more: object) -> dict:
    return {
        "type": "BattlefieldEntriesThisTurn",
        "player": {"type": "Controller"},
        "filter": ZOMBIES,
        **more,
    }


def _perpetual(**change: object) -> dict:
    return {"type": "ApplyPerpetual", "target": ZOMBIES, "modification": change}


@pytest.mark.parametrize(
    ("slot", "at", "node"),
    [
        (DEVOURED, "qty", {"type": "DevouredCount", "filter": None, "scope": "Source"}),
        (
            SOLVED,
            "condition",
            {
                "type": "And",
                "conditions": [{"type": "IsMonarch"}, {"type": "SourceIsSolved"}],
            },
        ),
        (
            POOL,
            "effect",
            {
                "type": "ForEachCategory",
                "category": "Color",
                "action": {"type": "choose_from_pool", "up_to": False},
            },
        ),
        (INCORPORATE, "effect", _perpetual(kind="Incorporate", cost=ONE)),
        (
            ADD_TYPE,
            "effect",
            _perpetual(
                kind="GrantAbility",
                modifications=[{"type": "AddType", "core_type": "Artifact"}],
            ),
        ),
        (WARP, "keywords", {"Warp": {"type": "NonMana", "data": ONE}}),
        (BASE, "effect", _perpetual(kind="SetBasePowerToughness", power=ONE)),
        (ENTERED, "qty", _entered(window="LastTurn")),
        (
            SPEND,
            "casting_restrictions",
            {"type": "SpendOnlyManaFrom", "data": {"source": ZOMBIES}},
        ),
    ],
    ids=lambda v: v.name if isinstance(v, Slot) else "",
)
def test_a_form_of_ours_in_a_record_of_phases_stops_the_build(slot, at, node):
    record = {"abilities": [{"kind": "Spell", at: [node]}]}
    assert slots_in(record, [slot]) == [slot.name]


# invariant: the build already stops; this is the test that holds it to it
def test_the_build_stops_on_a_record_that_says_a_slot_itself(tmp_path):
    """The build asks the search: phase's data saying a fact stops it before anything is
    written."""
    node = {"type": "DevouredCount", "filter": None, "scope": "Source"}
    data = tmp_path / "card-data.json"
    data.write_text(json.dumps([{"name": "a card", "abilities": [{"qty": node}]}]))
    with pytest.raises(MirrorDriftError, match="says these facts itself"):
        build_substrate(data, write_fixtures=False)


@pytest.mark.parametrize(
    ("slot", "record"),
    [
        (MADNESS, {"keywords": [{"Madness": {"type": "Cost", "generic": 1}}]}),
        (MADNESS, {"condition": {"type": "CastVariantPaid", "variant": "Prowl"}}),
        (ENTERED, {"qty": {"type": "SpellsCast", "window": "LastTurn"}}),
        (ENTERED, {"qty": _entered()}),
        (
            ADD_TYPE,
            {"static_abilities": [{"modifications": [{"type": "AddType"}]}]},
        ),
        (WARP, {"keywords": [{"Flashback": {"type": "NonMana", "data": ONE}}]}),
        (
            BASE,
            {"effect": _perpetual(kind="SetBasePowerToughness", power=2, toughness=2)},
        ),
        # the Rust name, where phase's records hold `choose_from_pool`
        (POOL, {"action": {"type": "ChooseFromPool", "up_to": False}}),
    ],
    ids=lambda v: v.name if isinstance(v, Slot) else "",
)
def test_a_word_phase_uses_elsewhere_stops_nothing(slot, record):
    assert slots_in(record, [slot]) == []


# ── the mirror takes our nodes, and phase's part of it stays as it is ───────────


@pytest.mark.parametrize("slot", [s for s in SLOTS if s.nodes], ids=lambda s: s.name)
def test_the_mirror_takes_a_slots_nodes_and_phase_alone_has_them_not(slot, schema):
    alone = phase_alone(schema)
    for held in slot.nodes:
        assert fits(held.node, held.at, schema)
        assert not fits(held.node, held.at, alone)


# invariant: an example of ours never lets a record of phase's lose a field
def test_no_example_of_ours_makes_a_field_optional(schema):
    alone = phase_alone(schema)
    both = {**schema.tagged, **schema.structs}
    for key, group in {**alone.tagged, **alone.structs}.items():
        assert both[key].required_fields() == group.required_fields(), key


def test_a_field_needs_an_example_under_every_key_it_is_written_under(schema):
    """The mirror is keyed by the field a node stands under: with the greatest X shown on
    an ability alone, the same field on a trigger's own ability loses the card its tree
    (Shanna, Purifying Blade: "When Shanna ... draw X cards", from an ``execute``)."""
    [rec] = test_phase_records("Shanna, Purifying Blade")
    [trigger] = [t for t in rec["triggers"] if t.get("execute")]
    trigger["execute"]["max_x_value"] = ONE
    alone = phase_alone(schema)
    example = {"kind": "Spell", "effect": {"type": "Learn"}, "max_x_value": ONE}

    def taught(*under: str) -> MirrorSchema:
        out = copy.deepcopy(alone)
        for key in under:
            shown = infer_schema([], ours=[(key, example)])
            for name, spec in shown.structs[key].fields.items():
                out.structs[key].fields.setdefault(name, spec)
            out.tagged = {**shown.tagged, **out.tagged}
        return out

    with pytest.raises(MirrorDriftError, match="max_x_value"):
        strict_load_card(rec, taught("abilities"), build=False)
    strict_load_card(rec, taught("abilities", "execute"), build=False)


# ── who writes a slot, and on which cards ───────────────────────────────────────


def _dicts(source: str) -> Iterator[object]:
    """Every dict a source file writes out, what is not known there left out."""

    def held(node: ast.AST) -> object:
        match node:
            case ast.Dict(keys=keys, values=values):
                named = zip(keys, values, strict=True)
                return {
                    held(k): held(v) for k, v in named if isinstance(k, ast.Constant)
                }
            case ast.List(elts=some) | ast.Tuple(elts=some):
                return [held(v) for v in some]
            case ast.Constant(value=value):
                return value
        return None

    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Dict):
            yield held(node)


# invariant: a slot has one writer, our parser
def test_our_parser_alone_writes_a_slot():
    package = Path(_card_ir.__file__).parents[1]
    writers = {
        path.relative_to(package).as_posix(): found
        for path in package.rglob("*.py")
        if "_card_ir/oracle" not in path.as_posix() and "generated" not in path.parts
        for written in _dicts(path.read_text())
        if (found := slots_in({"": written}, SLOTS))
    }
    assert not writers


# invariant: a row of the file beside the tests names a slot that stands
def test_every_line_is_a_slots():
    names = {slot.name for slot in SLOTS}
    assert {line["slot"] for line in LINES} == names
    assert {*STILL_OPEN} <= {line["card"] for line in LINES}
    assert len({(x["slot"], x["card"]) for x in LINES}) == len(LINES)


def _ids(line: dict) -> str:
    return f"{line['slot'].split('::')[-1]}-{line['card']}"


def _record(card: str) -> dict:
    [rec] = [r for r in test_phase_records(card) if r["name"] == card]
    return rec


@pytest.mark.parametrize("line", LINES, ids=_ids)
def test_a_card_of_a_slot_holds_it_and_loads(line, schema):
    [slot] = [s for s in SLOTS if s.name == line["slot"]]
    rec = corrected_record(_record(line["card"]))
    held = slots_in(rec, [slot]) == [slot.name]
    assert held == (line["card"] not in STILL_OPEN)
    assert drifted_faces(test_phase_records(line["card"]), schema) == ()


# invariant: it asks every slot there is, the earlier ones too
@pytest.mark.parametrize("slot", [s for s in SLOTS if s.nodes], ids=lambda s: s.name)
def test_a_slot_is_what_its_cards_need(slot, schema):
    """An example nobody writes any more goes, and so does its row."""
    others = without([(n.at, n.node) for n in slot.nodes], schema)
    cards = [x["card"] for x in LINES if x["slot"] == slot.name]
    needing = [c for c in cards if drifted_faces(test_phase_records(c), others)]
    assert needing == [c for c in cards if c not in STILL_OPEN]


def test_our_nodes_are_the_shapes_and_the_slots():
    held = our_nodes()
    assert all((n.at, n.node) in held for s in SLOTS for n in s.nodes)
    assert all(isinstance(n, Node) for s in SLOTS for n in s.nodes)


# ── what proves a slot that few cards print ─────────────────────────────────────


# invariant: a canary on phase's own record
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "card",
    [
        "Skullmulcher",
        "Marrow Chomper",
        "Tar Fiend",
        "Voracious Dragon",
        "Hellkite Hatchling",
        "Thromok the Insatiable",
        "Ephara, God of the Polis",
        "You Cannot Pass!",
        "Time to Reflect",
        "Sea Troll",
        "Grave Scrabbler",
        "Avacyn's Judgment",
        "Welcome to the Fold",
        "From Under the Floorboards",
        "Overgrown Pest",
        "Invasion of Pyrulea",
        "Nick Fury, Agent of S.H.I.E.L.D.",
        "Tetzin, Gnome Champion",
        "The Golden-Gear Colossus",
        "Smoke Teller",
        "Aven Soulgazer",
        "Misty Salon",
        "Rampaging Soulrager",
        "Promising Stairs",
        "Black Hole",
        "Storybook Ride",
        "Squirrel Squatters",
        "Soul Swindler",
        "Desolation",
        "Oblivious Bookworm",
        "Marchesa, Resolute Monarch",
        "Concert Kaboomist",
        "Premature Burial",
        "Arboria",
        "Agent Maria Hill",
        "War Historian",
        "Cut Short",
        "Rampaging Geoderm",
        "Case of the Crimson Pulse",
        "Case of the Market Melee",
        "Case of the Ransacked Lab",
        "Case of the Shattered Pact",
        "Case of the Shifting Visage",
        "Case of the Trampled Garden",
        "Botanical Brawler",
        "Titania, Rugged Rumbler",
        "Axebane Ferox",
        "Timeline Culler",
        "Elvish Refueler",
        "Kami of Jealous Thirst",
        "Flying Drone",
    ],
)
def test_phase_reads_the_line_as_before_canary(card):
    """RETIRE-READY when it fails: where phase says the fact now, its form is written and
    the slot goes; else the line's sum in ``slot_lines.json`` is written anew."""
    sums = {reading(node) for node in _nodes(_record(card))}
    lines = [x for x in LINES if x["card"] == card]
    changed = [x["slot"] for x in lines if x["reading"] not in sums]
    assert lines
    assert not changed, f"{changed}: RETIRE-READY — {card}"


# invariant: the canary above names every card of the file beside the tests
def test_the_canary_stands_for_every_line():
    [marked] = [
        mark
        for mark in test_phase_reads_the_line_as_before_canary.pytestmark
        if mark.name == "parametrize"
    ]
    assert marked.args[1] == [*dict.fromkeys(line["card"] for line in LINES)]


def _nodes(value: object) -> Iterator[dict]:
    if isinstance(value, dict):
        yield value
        value = [*value.values()]
    if isinstance(value, list):
        for held in value:
            yield from _nodes(held)


def _place(card: str, starts: str) -> Place:
    """The ability of ``card`` that starts so, with the record phase has for it."""
    found = [p for rec in test_phase_records(card) for p in places(rec)]
    return next(p for p in found if p.words.startswith(starts) and not p.behind)


def _written(place: Place, words: str) -> dict | None:
    """What our grammar writes for ``words`` in that place, ``None`` where it reads
    none: the bodies, and what the trigger itself asks."""
    spoken = replace(place, words=words)
    ctx = assembly._context(spoken, list(links(spoken.head)), 0)
    reads = assembly._reads(spoken, ctx, (0, len(words)))
    made = assembly.chained(reads) if reads else None
    if made is None:
        return None
    asks = reads[0].condition if reads[0].of_the_trigger else None
    return {"does": _said(made), "asks": _said(asks)}


def _phases(place: Place) -> dict:
    """The same of the record phase has for it."""
    asks = (place.trig or {}).get("condition")
    return {"does": _said(place.head), "asks": _said(asks)}


def _put(node: object, old: dict, new: dict) -> object:
    """``node`` with each part that is ``old`` changed into ``new``."""
    if node == old:
        return new
    if isinstance(node, dict):
        return {k: _put(v, old, new) for k, v in node.items()}
    return [_put(v, old, new) for v in node] if isinstance(node, list) else node


def _of(kind: str, whose: str | None = None) -> dict:
    said = {"type": "Typed", "type_filters": [kind]}
    return {**said, "controller": whose} if whose else said


CREATURES = {"type": "ObjectCount", "filter": _of("Creature", "You")}
VAMPIRES = {"type": "ObjectCount", "filter": _of({"Subtype": "Vampire"}, "You")}
ENTRIES = {"type": "BattlefieldEntriesThisTurn", "player": {"type": "Controller"}}
CREATURES_CAME = {**ENTRIES, "filter": _of("Creature")}
ANOTHER_CAME = {
    **ENTRIES,
    "filter": {**_of("Creature"), "properties": [{"type": "Another"}]},
}
DOORS = {"type": "UnlockedDoorCount", "filter": _of({"Subtype": "Room"}, "You")}


def _deed(kind: str, whose: str = "Controller") -> dict:
    who = {"type": whose}
    return {"type": "PlayerActionsThisTurn", "player": who, "action": kind}


VISITS = _deed("VisitAttraction")
TAPPERS = {
    "type": "PlayerAttribute",
    "relation": {"type": "All"},
    "attr": _deed("TapLandForMana", "ScopedPlayer"),
    "comparator": "GE",
    "value": ONE,
}
NONCREATURE_CAST = {
    "type": "SpellsCast",
    "scope": "Controller",
    "filter": _of({"Non": "Creature"}),
}
YOUR_SPELLS = {"type": "SpellsCast", "scope": "Controller"}
YOUR_DAMAGE = {
    "type": "DamageDealtThisTurn",
    "source": {"type": "Any"},
    "target": {
        "type": "And",
        "filters": [{"type": "Player"}, {"type": "Typed", "controller": "You"}],
    },
}
#: Lines phase reads that count what happened this turn, and each of our windows there.
OF_THIS_TURN = [
    ("Noise Marine", "When ~ enters", YOUR_SPELLS),
    ("Volcanic Torrent", "~ deals X damage", YOUR_SPELLS),
    ("Boarded Window", "At the beginning of each end step", YOUR_DAMAGE),
]
OUR_WINDOWS = {
    "since your last turn": "SinceYourLastTurnEnded",
    "since the beginning of your last turn": "SinceYourLastTurnBegan",
}
DEVOURED_ALL = {"type": "DevouredCount"}
DEVOURED_VAMPIRES = {**DEVOURED_ALL, "filter": _of({"Subtype": "Vampire"})}


def _in_a_block_with(partner: object, direction: str = "Either") -> dict:
    pairing = {"direction": direction, "scope": "ThisTurn"}
    relation = {"BlockPairing": pairing}
    return {"type": "CombatRelation", "relation": relation, "subject": partner}


A_WALL = {"AnyMatching": _of({"Subtype": "Wall"})}
FOUGHT_A_WALL = "that blocked or was blocked by a Wall this turn"


def _with_a_counter(kind: str) -> dict:
    counters = {"type": "OfType", "data": kind}
    return {"type": "Counters", "counters": counters, "comparator": "GE", "count": ONE}


def _cast_for(variant: str) -> dict:
    return {"type": "CastVariantPaid", "variant": variant}


BOUNTY, WITHERED = _with_a_counter("bounty"), _with_a_counter("M1M1")


#: Lines our grammar is not laid beside phase's on, each with its reason: phase reads
#: every one of them all the same.
READ_APART = {
    "Overgrown Pest": "three sentences of one look, which `take_of_a_look` lays together",
    "Storybook Ride": "the sentences behind the first are phase's own",
    "Invasion of Pyrulea": "the sentence in front of it is phase's own",
    "Desolation": "the sentence behind the first is phase's own",
    "Oblivious Bookworm": "phase lets go of the 'if you do' in front of an 'unless'",
    "Concert Kaboomist": "v0.133.0 writes 'Card' beside what is no creature",
}


def _said_by(line: dict) -> str:
    return line["card"]


def _is_whole(said: dict) -> bool:
    """Whether phase left nothing of it as words, and says no slot of ours."""
    kinds = {n.get("type") for n in _nodes(said)}
    parked = kinds & {"Unimplemented", "Unrecognized"}
    return not parked and slots_in({"": said}, SLOTS) == []


# invariant: what phase's own parser said, recorded; the lines are the slice's before
@pytest.mark.parametrize("line", RESTS["lines"], ids=_said_by)
def test_phases_own_parser_reads_the_rest_of_a_line(line):
    """With a phrase it knows in the slot's stead, PHASE ITSELF reads the whole line: the
    answer is its own program's, recorded beside the tests. Three lines pass with a second
    phrase exchanged, which a rule of ours reads: the rule is named with the line and has
    its own row in the list for phase."""
    place, said = _place(line["card"], line["starts"]), line["reads"]
    assert _is_whole(said)
    exchanged = [line["exchanged"]]
    ruled = line.get("and_by_a_rule")
    assert (ruled is not None) == (line["card"] in RULED)
    if ruled is not None:
        assert ruled["rule"] == RULED[line["card"]]
        assert line["card"] in _row_of(ruled["rule"])["cards"].split("; ")
        exchanged.append(ruled["exchanged"])
    words = place.words
    for was, now in exchanged:
        assert was in words
        words = words.replace(was, now)
    same = _written(place, words) == said
    assert same == (line["card"] not in READ_APART)


#: The lines whose rest a rule of ours reads, by the rule's row in the list for phase.
RULED = {
    "Oblivious Bookworm": "entered-face-down",
    "Marchesa, Resolute Monarch": "who-was-dealt-damage",
    "Cut Short": "two-phrases-joined-by-or",
}


def _row_of(rule: str) -> dict:
    rows = (REPO / "docs/plans/phase-upstream-issues/our-parser-rules.tsv").read_text()
    [row] = [
        r for r in csv.DictReader(io.StringIO(rows), delimiter="\t") if r["id"] == rule
    ]
    return row


@pytest.mark.parametrize("line", RESTS["statics"], ids=_said_by)
def test_phases_own_parser_reads_the_rest_of_a_static(line):
    """The same of a static ability, whose condition phase left as text: with words it
    knows in their stead ours is what phase's own program writes."""
    was, now = line["exchanged"]
    rec = _record(line["card"])
    [static] = [
        n
        for n in rec["static_abilities"]
        if n["description"].startswith(line["starts"])
    ]
    assert static["condition"] == {"type": "Unrecognized", "text": was}
    static["condition"]["text"] = now
    static["description"] = static["description"].replace(was, now)
    assert type_unread_conditions(rec)
    assert _is_whole(line["reads"])
    assert _said(static["condition"]) == line["reads"]


#: The slot that stands beside a whole trigger of phase's: nothing of the line is ours but
#: the condition, so its rest is phase's own record of the very card.
BESIDE = "TriggerCondition::SourceIsSolved"
SOLVED_CASES = [line["card"] for line in LINES if line["slot"] == BESIDE]


@pytest.mark.parametrize("card", SOLVED_CASES)
def test_a_solved_case_asks_beside_phases_own_trigger(card):
    rec = _record(card)
    ours = read_own_words(rec)["triggers"]
    changed = [
        (was, now) for was, now in zip(rec["triggers"], ours, strict=True) if was != now
    ]
    [(was, now)] = changed
    assert now == {**was, "condition": {"type": "SourceIsSolved"}}
    assert _is_whole(was)


#: The rest of these lines is held to phase's own records in ``test_oracle_open_top.py``:
#: a cost to the same words behind another keyword, a condition to one phase has.
REST_ELSEWHERE = {
    "Titania, Rugged Rumbler",
    "Axebane Ferox",
    "Timeline Culler",
    "Elvish Refueler",
    "Kami of Jealous Thirst",
    "Flying Drone",
}


# invariant: it asks the two fixtures, not the code, whether each names the same cards
def test_every_line_that_is_read_has_its_rest():
    read = {line["card"] for line in LINES if line["card"] not in STILL_OPEN}
    rests = {line["card"] for line in [*RESTS["lines"], *RESTS["statics"]]}
    assert rests | {*SOLVED_CASES} | REST_ELSEWHERE == read


@pytest.mark.parametrize(
    "said", RESTS["rules"], ids=lambda s: f"{s['rule']}-{s['card']}-{s['ours']}"
)
def test_a_rule_beside_a_slot_writes_what_phase_writes(said):
    """Sentences without a slot in them: ours for our way of saying it, phase's own
    program for its own way of saying the same."""
    assert _is_whole(said["reads"])
    place = _place(said["card"], said["starts"])
    assert said["stands"] in place.words
    words = place.words.replace(said["stands"], said["ours"])
    assert _written(place, words) == said["reads"]
    assert _row_of(said["rule"])["state"] == "held"


@pytest.mark.parametrize(
    ("card", "starts", "was", "now", "phases", "ours"),
    [
        (
            "Craterhoof Behemoth",
            "When ~ enters",
            "is the number of creatures you control",
            "is the number of creatures ~ devoured",
            CREATURES,
            DEVOURED_ALL,
        ),
        (
            "Gruesome Scourger",
            "When ~ enters",
            "creatures you control",
            "creatures it devoured",
            CREATURES,
            DEVOURED_ALL,
        ),
        (
            "Tishana, Voice of Thunder",
            "When ~ enters",
            "creature you control",
            "creature it devoured",
            CREATURES,
            DEVOURED_ALL,
        ),
        (
            "Bishop of the Bloodstained",
            "When ~ enters",
            "Vampire you control",
            "Vampire it devoured",
            VAMPIRES,
            DEVOURED_VAMPIRES,
        ),
        (
            "Angel of Renewal",
            "When ~ enters",
            "creature you control",
            "unlocked door among Rooms you control",
            CREATURES,
            DOORS,
        ),
        (
            "Ajani, Wise Counselor",
            "[+2]",
            "creature you control",
            "unlocked door among Rooms you control",
            CREATURES,
            DOORS,
        ),
        (
            "Craterhoof Behemoth",
            "When ~ enters",
            "is the number of creatures you control",
            "is the number of unlocked doors among Rooms you control",
            CREATURES,
            DOORS,
        ),
        (
            "Angel of Renewal",
            "When ~ enters",
            "creature you control",
            "Attraction you've visited this turn",
            CREATURES,
            VISITS,
        ),
        (
            "Ajani, Wise Counselor",
            "[+2]",
            "creature you control",
            "Attraction you've visited this turn",
            CREATURES,
            VISITS,
        ),
        (
            "Craterhoof Behemoth",
            "When ~ enters",
            "is the number of creatures you control",
            "is the number of Attractions you've visited this turn",
            CREATURES,
            VISITS,
        ),
        (
            "Abyssal Gatekeeper",
            "When ~ dies",
            "each player",
            "each player who tapped a land for mana this turn",
            {"type": "All"},
            TAPPERS,
        ),
        (
            "Akki Blizzard-Herder",
            "When ~ dies",
            "each player",
            "each player who tapped a land for mana this turn",
            {"type": "All"},
            TAPPERS,
        ),
        (
            "Barter in Blood",
            "Each player",
            "Each player",
            "Each player who tapped a land for mana this turn",
            {"type": "All"},
            TAPPERS,
        ),
        (
            "Alicia Masters, Skilled Sculptor",
            "At the beginning of combat",
            "you've cast a noncreature spell",
            "you turned a permanent face up",
            NONCREATURE_CAST,
            _deed("TurnFaceUp"),
        ),
        (
            "H.E.R.B.I.E., Lovable Robot",
            "At the beginning of combat",
            "you've cast a noncreature spell",
            "you turned a permanent face up",
            NONCREATURE_CAST,
            _deed("TurnFaceUp"),
        ),
        (
            "Human Torch",
            "At the beginning of combat",
            "you've cast a noncreature spell",
            "you turned a permanent face up",
            NONCREATURE_CAST,
            _deed("TurnFaceUp"),
        ),
        *(
            (card, starts, "this turn", said, counts, {**counts, "window": window})
            for card, starts, counts in OF_THIS_TURN
            for said, window in OUR_WINDOWS.items()
        ),
        (
            "Wary Farmer",
            "At the beginning of your end step",
            "this turn",
            "last turn",
            ANOTHER_CAME,
            {**ANOTHER_CAME, "window": "LastTurn"},
        ),
        (
            "Waterspout Warden",
            "Whenever ~ attacks",
            "under your control this turn",
            "under your control last turn",
            ANOTHER_CAME,
            {**ANOTHER_CAME, "window": "LastTurn"},
        ),
        # "if you had two or more creatures enter the battlefield under your control"
        (
            "Park Heights Pegasus",
            "Whenever ~ deals combat damage",
            "this turn",
            "last turn",
            CREATURES_CAME,
            {**CREATURES_CAME, "window": "LastTurn"},
        ),
        (
            "Aerial Predation",
            "Destroy",
            "with flying",
            FOUGHT_A_WALL,
            {"type": "WithKeyword", "value": "Flying"},
            _in_a_block_with(A_WALL),
        ),
        (
            "Bounty Hunter",
            "{T}: Destroy",
            "with a bounty counter on it",
            FOUGHT_A_WALL,
            BOUNTY,
            _in_a_block_with(A_WALL),
        ),
        (
            "Crumbling Ashes",
            "At the beginning of your upkeep",
            "with a -1/-1 counter on it",
            FOUGHT_A_WALL,
            WITHERED,
            _in_a_block_with(A_WALL),
        ),
        (
            "Latchkey Faerie",
            "When ~ enters",
            "its prowl cost",
            "its madness cost",
            _cast_for("Prowl"),
            _cast_for("Madness"),
        ),
        (
            "Tyrant of Valakut",
            "When ~ enters",
            "its surge cost",
            "its madness cost",
            _cast_for("Surge"),
            _cast_for("Madness"),
        ),
        (
            "Rafter Demon",
            "When ~ enters",
            "its spectacle cost",
            "its madness cost",
            _cast_for("Spectacle"),
            _cast_for("Madness"),
        ),
    ],
)
def test_the_phrase_in_a_line_phase_reads_changes_its_one_part(
    card, starts, was, now, phases, ours
):
    place = _place(card, starts)
    read = _phases(place)
    assert _written(place, place.words) == read
    changed = _put(read, phases, ours)
    assert changed != read
    assert _written(place, place.words.replace(was, now)) == changed


def test_the_partner_alone_changes_in_a_block_phase_reads():
    """Joven's Ferrets, whose second sentence no rule of ours reads."""
    [first] = [n for n in _nodes(_record("Joven's Ferrets")) if _tapped(n)]
    itself = _in_a_block_with("Source", "CandidateIsBlocker")
    assert itself in [*_nodes(first)]
    phases = {k: v for k, v in first.items() if k != "sub_ability"}
    place = _place("Joven's Ferrets", "At end of combat")
    words = "At end of combat, tap all creatures that blocked ~ this turn."
    assert place.words.startswith(words)
    assert _written(place, words)["does"] == _said(phases)
    a_wall = _in_a_block_with(A_WALL, "CandidateIsBlocker")
    ours = _written(place, words.replace("~", "a Wall"))
    assert ours["does"] == _said(_put(phases, itself, a_wall))


def _tapped(node: dict) -> bool:
    return (node.get("effect") or {}).get("type") == "SetTapState"


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("Destroy target creature that blocked or was blocked by a Wall this turn.", 1),
        ("Destroy target creature that was blocked by a Wall this combat.", 1),
        # when it was is not said, or is another turn
        ("Destroy target creature that blocked or was blocked by a Wall.", 0),
        ("Destroy target creature that was blocked by a Wall last turn.", 0),
        # how many, or one that is itself a target
        ("Destroy target creature that was blocked by two Walls this turn.", 0),
        ("Destroy target creature that was blocked by target Wall this turn.", 0),
        # no partner at all
        ("Destroy target creature that blocked this turn.", 0),
        ("Destroy target creature that blocked or was blocked this turn.", 0),
        # a creature the partner never met
        ("Destroy target creature that was attacked by a Wall this turn.", 0),
        ("Destroy target creature that blocked or attacked a Wall this turn.", 0),
    ],
)
def test_other_words_beside_the_block_are_not_read(words, read):
    assert (_written(_place("You Cannot Pass!", "Destroy"), words) is not None) == read


@pytest.mark.parametrize(
    ("asked", "read"),
    [
        ("its madness cost was paid", True),
        ("~'s madness cost was paid", True),
        # denied, or only in that turn
        ("its madness cost wasn't paid", False),
        ("its madness cost was paid this turn", False),
        # another object's, or nobody's
        ("its owner's madness cost was paid", False),
        ("a madness cost was paid", False),
        # no way of casting it at all, or phase's own node of another kind
        ("its mana cost was paid", False),
        ("its kicker cost was paid", False),
    ],
)
def test_other_words_beside_its_madness_cost_are_not_read(asked, read):
    place = _place("Grave Scrabbler", "When ~ enters")
    words = place.words.replace("its madness cost was paid", asked)
    assert (_written(place, words) is not None) == read


@pytest.mark.parametrize(
    "card", ["Avacyn's Judgment", "Welcome to the Fold", "From Under the Floorboards"]
)
def test_what_madness_does_instead_is_not_read(card):
    held = json.dumps(corrected_record(_record(card)))
    assert '"variant": "Madness"' not in held


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("Return target creature card from a graveyard to its owner's hand.", True),
        ("Return target creature card from your graveyard to your hand.", True),
        # a card, and no word where it lies
        ("Return target creature card to its owner's hand.", False),
        # nobody's hand but its owner's takes it
        ("Return target creature to your hand.", False),
        ("Return target creature card from a graveyard to an opponent's hand.", False),
        (
            "Return two target creature cards from a graveyard to its owner's hand.",
            False,
        ),
    ],
)
def test_a_card_goes_home_from_a_graveyard(words, read):
    assert (_written(_place("Disturbing Plot", "Return"), words) is not None) == read


@pytest.mark.parametrize("card", ["Disturbing Plot", "Pulse of Murasa"])
def test_a_card_out_of_any_graveyard_is_phases_own_node(card):
    place = _place(card, "Return")
    assert _written(place, place.words) == _phases(place)


@pytest.mark.parametrize(
    "card",
    [
        # "destroy each creature that blocked or was blocked this turn"
        "Heat Stroke",
        # "Each creature that blocked this turn gets -1/-1"
        "Demonic Stench",
        # "4 damage to target creature that blocked this turn"
        "Sizzling Barrage",
    ],
)
def test_a_block_with_no_partner_said_is_no_relation(card):
    held = {n.get("type") for n in _nodes(corrected_record(_record(card)))}
    assert "CombatRelation" not in held


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("When ~ enters, draw a card for each creature it devoured.", True),
        ("When ~ enters, draw a card for each creature that devoured it.", False),
        ("When ~ enters, draw a card for each creature card it devoured.", False),
        ("When ~ enters, draw a card for each creature it devoured this turn.", False),
        ("When ~ enters, draw a card for each creature you devoured.", False),
        ("When ~ enters, draw a card for each creature it sacrificed.", False),
    ],
)
def test_other_words_beside_it_devoured_are_not_read(words, read):
    assert (
        _written(_place("Skullmulcher", "When ~ enters"), words) is not None
    ) == read


@pytest.mark.parametrize(
    ("asked", "read"),
    [
        ("you had a creature enter the battlefield under your control last turn", True),
        ("a creature entered the battlefield under your control last turn", True),
        # whose is not said, and phase counts them a player
        ("you had a creature enter the battlefield last turn", False),
        ("a creature entered the battlefield last turn", False),
        # nothing says how many died last turn
        ("a creature died under your control last turn", False),
        ("a creature died last turn", False),
        ("a creature died this turn", True),
        ("three cards were put into exile last turn", False),
        (
            "you had a creature enter the battlefield under your control last turns",
            False,
        ),
    ],
)
def test_other_words_beside_last_turn_are_not_read(asked, read):
    place = _place("Ephara, God of the Polis", "At the beginning")
    words = f"At the beginning of each upkeep, if {asked}, draw a card."
    assert (_written(place, words) is not None) == read


# invariant: the nearest forms were read before, and must be after
@pytest.mark.parametrize(
    ("card", "nearest"),
    [
        # "the number of creatures that convoked this creature"
        ("Knight-Errant of Eos", "ConvokedCreatureCount"),
        # "for each creature you control"
        ("Tishana, Voice of Thunder", "ObjectCount"),
        # "if you lost life last turn": phase's own window
        ("First Response", "LifeLost"),
        # "if you were dealt 4 or more damage this turn"
        ("Boarded Window", "DamageDealtThisTurn"),
        # "the number of spells you've cast this turn"
        ("Volcanic Torrent", "SpellsCast"),
        # "if another creature entered the battlefield under your control this turn"
        ("Wary Farmer", "BattlefieldEntriesThisTurn"),
        # "tap all creatures that blocked this creature this turn"
        ("Joven's Ferrets", "CombatRelation"),
        # "if its prowl cost was paid"
        ("Latchkey Faerie", "CastVariantPaid"),
        # "a creature spell that has an Adventure"
        ("Edgewall Innkeeper", "HasAdventure"),
        # "for each dilemma you've faced this turn"
        ("Captain Benjamin Sisko", "PlayerActionsThisTurn"),
        # "you may reveal that card and put it into your hand"
        ("Amareth, the Lustrous", "Reveal"),
    ],
)
def test_the_nearest_forms_own_line_still_gives_that_form(card, nearest):
    rec = corrected_record(_record(card))
    assert {nearest} <= {n.get("type") for n in _nodes(rec)}
    assert slots_in(rec, SLOTS) == []


def _figures(name: str, family: str) -> list[fm.Figure]:
    fam = next(f for f in fm.FAMILIES if f.name == family)
    return [*fm.read_by_face(fam, test_card(name), LIMITED, None)]


@pytest.mark.parametrize(
    ("card", "family", "part", "low", "high"),
    [
        # a five-mana creature enters by .707, with a creature of yours to devour by
        # .95 as it is cast: one, at that chance
        ("Skullmulcher", "draw", "yours", 0.65, 0.69),
        # the same mana, 2 life each: twice that
        ("Marrow Chomper", "life", "yours", 1.30, 1.38),
        # six mana, .59 or so; an opponent's hand holds a card by .97
        ("Tar Fiend", "draw", "theirs", 0.52, 0.66),
    ],
)
def test_a_creature_devoured_counts_as_one_where_one_is_there(
    card, family, part, low, high
):
    [figure] = [f for f in _figures(card, family) if part in f.part and f.value]
    assert low <= figure.value <= high


@pytest.mark.parametrize(
    ("family", "word"),
    [
        ("leave", how_many.UNREAD_KIND),
        ("life", "unsized: an amount of life the card counts, which no file holds"),
    ],
)
def test_the_goblins_devoured_have_no_size(family, word):
    """Voracious Dragon may well have devoured none."""
    figures = _figures("Voracious Dragon", family)
    assert not [f for f in figures if f.value and "aimed" not in f.part]
    lines = fm.card_row(test_card("Voracious Dragon"), LIMITED)
    assert word in json.dumps(lines, default=str)


def test_a_dragon_that_counts_goblins_names_them():
    """The ledger's row for it went with the reading."""
    keys = {(s.key, s.scope, s.subject) for s in test_signals("Voracious Dragon")}
    assert ("subtype_ref", "you", "Goblin") in keys


# ── last turn's entries are never this turn's ───────────────────────────────────


def _in_another_turn(node: object, window: str, count: str) -> object:
    """``node`` with each ``count`` of this turn made one of ``window``."""
    if isinstance(node, dict):
        node = {k: _in_another_turn(v, window, count) for k, v in node.items()}
        return {**node, "window": window} if node.get("type") == count else node
    if isinstance(node, list):
        return [_in_another_turn(v, window, count) for v in node]
    return node


def _twin(
    card: str, window: str = "LastTurn", count: str = "BattlefieldEntriesThisTurn"
) -> dict:
    """A made-up card: ``card``, but it asks ``count`` of another turn."""
    recs = [_in_another_turn(rec, window, count) for rec in test_phase_records(card)]
    return _made_of(card, window, recs)


def _made_of(card: str, name: str, recs: list) -> dict:
    """``card``, but its records are ``recs``."""
    twin = {**test_card(card), "oracle_id": f"{name}-{test_card(card)['oracle_id']}"}
    trees.seed_records(twin["oracle_id"], recs)
    trees.seed_trees(twin["oracle_id"], trees.build_trees(twin["oracle_id"], recs))
    assert trees.has_memoized_trees(twin["oracle_id"])
    return twin


# invariant: the base holds it too; the maker of the twins took more windows
@pytest.mark.parametrize(
    ("card", "family"),
    [
        # a kind that entered, as what a condition asks (``holds``)
        ("Akal Pakal, First Among Equals", "draw"),
        # two nonland permanents (``holds``' celebration)
        ("Ash, Party Crasher", "boost"),
        # a number of Goblins (``how_many``)
        ("Hobgoblin Bandit Lord", "life"),
        # what a body is made for (``bodies``)
        ("Gargoyle Flock", "body"),
        # the land that came (``boosts``)
        ("Groundswell", "boost"),
    ],
)
def test_a_twin_that_asks_last_turn_gets_no_figure_of_this_turn(card, family):
    fam = next(f for f in fm.FAMILIES if f.name == family)

    def values(record: dict) -> list[float]:
        read = fm.read_by_face(fam, record, LIMITED, None)
        return [round(f.value, 6) for f in read]

    real, twin = values(test_card(card)), values(_twin(card))
    assert any(real)
    assert real != twin


# invariant: the base holds it too; the maker of the twins took more windows
def test_a_twin_that_asks_last_turn_is_no_attacker_that_just_entered():
    keys = {s.key for s in test_signals("Iron Man, Master of Machines")}
    twins = {s.key for s in extract_signals(_twin("Iron Man, Master of Machines"))}
    assert keys - twins == {"entered_attacker"}


# invariant: three mutations of the review lived for want of these
def test_the_doors_of_anybodys_rooms_are_not_yours():
    """Misty Salon, but "among Rooms" and no more: whose else are unlocked is unread."""
    name = "Smoky Lounge // Misty Salon"
    recs = [copy.deepcopy(corrected_record(rec)) for rec in test_phase_records(name)]
    counts = [n for n in _nodes(recs) if n.get("type") == DOORS["type"]]
    for node in counts:
        node["filter"]["controller"] = None
    assert counts
    [real] = card_token_body_links(test_card(name))
    [twin] = card_token_body_links(_made_of(name, "anybodys", recs))
    assert (real.sized_by, twin.sized_by) == (how_many.DOORS, "")


# invariant: ... a window of one turn is no "since your last turn"
@pytest.mark.parametrize("window", ["LastTurn", "OwnLastTurn"])
def test_a_condition_of_one_turn_keeps_its_figure(window):
    """Marchesa, but "if you weren't dealt combat damage last turn": the one condition
    value, where her own condition is over more turns than any figure of ours."""
    name = "Marchesa, Resolute Monarch"
    asked = [corrected_record(rec) for rec in test_phase_records(name)]
    recs = [_in_another_turn(rec, window, "DamageDealtThisTurn") for rec in asked]
    assert draw_impact.cards_gained(_made_of(name, window, recs), LIMITED) > 0
    assert draw_impact.cards_gained(test_card(name), LIMITED) == 0


# invariant: ... "cast this spell only if you've cast another spell" is of this turn
@pytest.mark.parametrize("window", ["LastTurn", "SinceYourLastTurnBegan"])
def test_another_spell_of_another_turn_is_no_spell_beside_it(window):
    real, twin = (
        test_card("Illusory Angel"),
        _twin("Illusory Angel", window, "SpellsCast"),
    )
    assert cast_when.row_of(real) == cast_when.BESIDE_ROW
    assert cast_when.row_of(twin) == ""


# invariant: a new reader of the count asks its window by the shared read
def test_the_shared_read_alone_names_the_count_of_entries():
    package = Path(_card_ir.__file__).parents[1]
    named = {
        path.relative_to(package).as_posix()
        for path in package.rglob("*.py")
        if '"BattlefieldEntriesThisTurn"' in path.read_text()
        and "generated" not in path.parts
        and "_card_ir/oracle" not in path.as_posix()
    }
    assert named == {
        "_card_ir/crosswalk/reads.py",
        # what kind of thing a condition asks, for either turn
        "_analysis/links/terms.py",
    }


def test_what_entered_last_turn_is_asked_at_each_upkeep():
    """Each upkeep looks at the turn before it, so a round's turns are each looked at
    once: by hand some .65 of your own turns bring a creature and .04 of theirs, .35 a
    turn, of the 3.0 cards Ephara would draw with nothing asked."""
    [figure] = [
        f for f in _figures("Ephara, God of the Polis", "draw") if f.part == "yours"
    ]
    assert 0.9 <= figure.value <= 1.2


# ── the kind a creature fought is never the creature itself ─────────────────────


def _target(card: str) -> object:
    [tree] = trees.trees_for(test_card(card), bulk=test_card(card))
    return next(c.node.target for u in tree.units for c in u.effects)


@pytest.mark.parametrize("card", ["You Cannot Pass!", "Time to Reflect"])
def test_a_partner_of_a_kind_is_no_one_object(card):
    """What the card itself fights is one creature of one combat; what a kind fought
    may be many."""
    [relation] = [
        n for n in iter_typed_nodes(_target(card)) if tag_of(n) == "CombatRelation"
    ]
    assert tag_of(partner_kind(relation)) == "Typed"
    assert not combat_with_one_object(_target(card))


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # by hand: a turn has an attack by .61 (.42 / .69), .21 of a side block, .095
        # of creatures are legendary (.05 of one type): .0122 (.0064) a creature; with
        # some 3.5 to 4.5 creatures on the two sides a turn holds such a fight by .047
        # (.025); over the game's turns, each by the share of games that reach it,
        # .32 (.19) of the plain kill's .72
        ("You Cannot Pass!", 0.20, 0.27),
        ("Time to Reflect", 0.11, 0.16),
    ],
)
def test_a_removal_of_what_a_kind_fought_waits_for_the_fight(card, low, high):
    [figure] = [f for f in _figures(card, "leave") if f.part == "theirs" and f.value]
    assert low <= figure.value <= high
    assert figure.status == "stated"
    assert figure.words == (fm.PARTNER_WAIT,)


def test_a_legendary_partner_is_not_what_is_destroyed():
    keys = {(s.key, s.scope, s.subject) for s in test_signals("You Cannot Pass!")}
    assert {("removal", "you", "target"), ("legends_matter", "you", "")} <= keys
    assert ("destroy_legendary", "any", "") not in keys


def test_the_zombie_and_the_exile_are_read_without_the_ledger():
    keys = {(s.key, s.scope, s.subject) for s in test_signals("Time to Reflect")}
    assert {("exile_removal", "you", ""), ("subtype_ref", "any", "Zombie")} <= keys


# ── the madness cost ────────────────────────────────────────────────────────────


def test_a_card_back_for_madness_is_a_payload_without_the_ledger():
    keys = {(s.key, s.scope, s.subject) for s in test_signals("Grave Scrabbler")}
    assert ("self_etb_payload", "you", "") in keys
    assert ("creature_recursion", "you", "hand") in keys


def test_a_card_back_for_madness_comes_as_often_as_the_cost_is_paid():
    """A card cast for madness goes from the hand to exile and is cast from there in the
    same discard (CR 702.35a), so it is among the casts counted (ruling G787): by hand
    .41 of them (50,610 of 145,379) times the .76 of Grave Scrabbler's return with no
    condition."""
    [back] = [f for f in _figures("Grave Scrabbler", "draw") if f.part == "yours"]
    assert 0.29 <= back.value <= 0.33


@pytest.mark.parametrize(
    ("card", "family", "part", "low", "high"),
    [
        # by hand: spectacle .515 of the .76 it loses with no condition; surge .773
        ("Rafter Demon", "draw", "theirs: cards lost", 0.37, 0.41),
        ("Tyrant of Valakut", "leave", "theirs", 0.37, 0.42),
    ],
)
def test_a_cost_the_file_counts_is_paid_at_its_share(card, family, part, low, high):
    [figure] = [f for f in _figures(card, family) if f.part == part]
    assert low <= figure.value <= high


# invariant: mayhem read so before; reading the other costs' shares must not take it
def test_mayhem_is_still_never_paid():
    """Mayhem casts from a graveyard (CR 702.187b), a cast the numbers never count (the
    owner's ruling G70): Sandman's Quicksand takes your creatures on every cast."""
    [tree] = trees.trees_for(
        test_card("Sandman's Quicksand"), bulk=test_card("Sandman's Quicksand")
    )
    [mayhem] = [
        n
        for unit in tree.units
        for n in iter_typed_nodes(unit.node)
        if getattr(n, "variant", "") == "Mayhem"
    ]
    assert cast_zone_holds(mayhem) is False
    assert holds.turn_asks(mayhem) is None
    [yours] = [f for f in _figures("Sandman's Quicksand", "leave") if f.part == "yours"]
    assert 0.72 <= yours.value <= 0.8


# ── what a mutation of the four slots left unnoticed ────────────────────────────


# invariant: the grammar is the base's; a mutation of it went unnoticed
@pytest.mark.parametrize(
    ("words", "direction"),
    [
        ("that blocked a Zombie this turn", "CandidateIsBlocker"),
        ("that was blocked by a Zombie this turn", "SubjectIsBlocker"),
        ("that blocked or was blocked by a Zombie this turn", "Either"),
    ],
)
def test_who_blocked_is_told_by_the_words(words, direction):
    place = _place("You Cannot Pass!", "Destroy")
    said = _written(place, f"Destroy target creature {words}.")
    assert f'"direction": "{direction}"' in json.dumps(said)


# invariant: the grammar is the base's; a mutation of it went unnoticed
def test_this_combat_is_no_longer_than_the_combat():
    place = _place("You Cannot Pass!", "Destroy")
    said = _written(place, "Destroy target creature that blocked a Zombie this combat.")
    assert '"ThisCombat"' in json.dumps(said)


# invariant: the grammar is the base's; a mutation of it went unnoticed
def test_another_objects_madness_cost_is_not_read():
    """ "Its" is the card only where the sentence speaks of the card."""
    other = ParseContext(last=Named(TRIGGERING))
    assert condition(other).run("its madness cost was paid") is None
    own = ParseContext(last=Named(SELF))
    assert condition(own).run("its madness cost was paid") is not None


# invariant: the layer is the base's; a mutation of it went unnoticed
def test_a_static_ability_has_no_condition_on_a_cost():
    read = CastFor(Named(SELF), "Madness")
    assert lower(read, "static", ParseContext()) is None
    assert lower(read, "instruction", ParseContext()) is not None


# invariant: the search is the base's; a mutation of it went unnoticed
def test_an_instead_on_the_madness_cost_is_searched_for():
    madness = next(s for s in SLOTS if s.name == "CastVariantPaid::Madness")
    record = {"condition": {"type": "CastVariantPaidInstead", "variant": "Madness"}}
    assert slots_in(record, [madness]) == [madness.name]


# invariant: the reads are the base's; a mutation of them went unnoticed
def test_last_turns_entries_are_still_wanted_and_named():
    """Ephara wants creatures to enter, and her need says which turn it asks about."""
    ephara = test_card("Ephara, God of the Polis")
    wanted = {(link.event, link.thing) for link in card_want_links(ephara)}
    assert ("enters", "Creature") in wanted
    assert "Creature entering last turn" in {n.label for n in commander_needs([ephara])}


# invariant: the read is the base's; a mutation of it went unnoticed
def test_a_planeswalker_has_no_size_from_the_goblins_devoured():
    """Damage of a size nobody knows, and no nought."""
    [link] = [
        k
        for k in card_leave_links(test_card("Voracious Dragon"))
        if k.route == "loyalty"
    ]
    assert link_word(link).startswith("unsized")
