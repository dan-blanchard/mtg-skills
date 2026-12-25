"""The slots of our own (``oracle.slots``): each has its texts on the page for phase, the
mirror takes its nodes, and a search tells the day phase says the fact itself."""

import ast
import copy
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
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import how_many
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._card_ir.mirror.build import our_nodes, slots_in
from mtg_utils._card_ir.mirror.infer import infer_schema
from mtg_utils._card_ir.mirror.loader import MirrorDriftError, fits, strict_load_card
from mtg_utils._card_ir.mirror.schema import MirrorSchema
from mtg_utils._card_ir.open_lines import reading
from mtg_utils._card_ir.oracle import assembly
from mtg_utils._card_ir.oracle.slots import SLOTS, Look, Node, Slot
from mtg_utils._card_ir.oracle.walk import Place, links, places
from mtg_utils._card_ir.trees import _committed_schema, corrected_record, drifted_faces
from mtg_utils.testkit import test_card, test_phase_records, test_signals

REPO = Path(__file__).parents[2]
PAGE = REPO / "docs/plans/phase-upstream-issues/our-own-slots.md"
PARTS = ["Says", "Declared", "Without it", "Today", "Looked for"]
#: ``{"slot", "card", "reading"}``: the sum of phase's own node for the card's line.
LINES = json.loads((REPO / "tests/fixtures/slot_lines.json").read_text())

#: Cards of a slot whose line no rule reads yet, each with the piece that is missing.
#: A line that is read leaves this list; nothing else does.
STILL_OPEN: dict[str, str] = {
    "Hellkite Hatchling": "a static with a condition, 'if it devoured a creature'",
    "Thromok the Insatiable": "the X of the keyword itself, 'devoured this way'",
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
    if slot.nodes:
        return {"abilities": [{n.at: copy.deepcopy(n.node)} for n in slot.nodes]}
    return {"condition": {"type": look.of, look.at: look.says}}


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
    ],
)
def test_phase_reads_the_line_as_before_canary(card):
    """RETIRE-READY when it fails: where phase says the fact now, its form is written and
    the slot goes; else the line's sum in ``slot_lines.json`` is written anew."""
    sums = {reading(node) for node in _nodes(_record(card))}
    [line] = [x for x in LINES if x["card"] == card]
    assert line["reading"] in sums, f"{line['slot']}: RETIRE-READY — {card}"


# invariant: the canary above names every card of the file beside the tests
def test_the_canary_stands_for_every_line():
    [marked] = [
        mark
        for mark in test_phase_reads_the_line_as_before_canary.pytestmark
        if mark.name == "parametrize"
    ]
    assert marked.args[1] == [line["card"] for line in LINES]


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
    none."""
    spoken = replace(place, words=words)
    ctx = assembly._context(spoken, list(links(spoken.head)), 0)
    reads = assembly._reads(spoken, ctx, (0, len(words)))
    made = assembly.chained(reads) if reads else None
    return None if made is None else _said(made)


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
DEVOURED_ALL = {"type": "DevouredCount"}
DEVOURED_VAMPIRES = {**DEVOURED_ALL, "filter": _of({"Subtype": "Vampire"})}


@pytest.mark.parametrize(
    ("card", "starts", "phrase", "nearest"),
    [
        ("Skullmulcher", "When ~ enters", "it devoured", "you control"),
        ("Marrow Chomper", "When ~ enters", "it devoured", "you control"),
        ("Tar Fiend", "When ~ enters", "it devoured", "you control"),
        ("Voracious Dragon", "When ~ enters", "it devoured", "you control"),
    ],
)
def test_the_rest_of_the_line_is_read(card, starts, phrase, nearest):
    """With the words of the nearest form in the phrase's stead the line is read whole."""
    place = _place(card, starts)
    assert phrase in place.words
    said = _written(place, place.words.replace(phrase, nearest))
    assert said is not None
    assert "ObjectCount" in json.dumps(said)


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
    ],
)
def test_the_phrase_in_a_line_phase_reads_changes_its_one_part(
    card, starts, was, now, phases, ours
):
    place = _place(card, starts)
    read = _said(place.head)
    assert _written(place, place.words) == read
    changed = _put(read, phases, ours)
    assert changed != read
    assert _written(place, place.words.replace(was, now)) == changed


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
def test_other_words_beside_the_phrase_are_not_read(words, read):
    assert (
        _written(_place("Skullmulcher", "When ~ enters"), words) is not None
    ) == read


@pytest.mark.parametrize(
    ("card", "nearest"),
    [
        # "the number of creatures that convoked this creature"
        ("Knight-Errant of Eos", "ConvokedCreatureCount"),
        # "for each creature you control"
        ("Tishana, Voice of Thunder", "ObjectCount"),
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
        # a five-mana creature enters by .707: one creature devoured, a floor
        ("Skullmulcher", "draw", "yours", 0.65, 0.80),
        # the same mana, 2 life each: twice that
        ("Marrow Chomper", "life", "yours", 1.35, 1.60),
        # six mana, .59 or so; an opponent's hand holds a card by .97
        ("Tar Fiend", "draw", "theirs", 0.52, 0.66),
    ],
)
def test_a_creature_devoured_counts_as_one(card, family, part, low, high):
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
