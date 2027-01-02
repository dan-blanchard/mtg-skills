"""A card's words are never said in other words, and no table holds one card's structure
(the owner, 2026-12-23; docs/adr/0070/2026-12-23-our-parser-reads-the-line-or-nobody-
does.md). Our parser reads the printed words beside phase's parse and writes phase's own
typed form, by a rule for the sentence's pattern, or the line stays unread."""

import ast
import copy
import json
import re
from collections import Counter
from collections.abc import Iterator
from importlib.resources import files
from pathlib import Path
from typing import NamedTuple, TypeGuard

import pytest

import mtg_utils
from mtg_utils._card_ir.open_lines import (
    CASTS,
    FIELDS,
    open_rows,
    reading,
    text_reading,
)
from mtg_utils._card_ir.trees import _committed_schema, corrected_record
from mtg_utils.testkit import snapshot_records, test_card, test_phase_records

_DATA = Path(str(files("mtg_utils").joinpath("data")))
_CARD_IR = Path(mtg_utils.__file__).parent / "_card_ir"

#: The lines read wrongly that no rule reads yet. A rule that reads one takes it out:
#: the list may only shrink.
OPEN_LINES = 88


#: What a count that does not match is told.
HELD_TO_THE_COUNT = (
    "the number is held exactly and may only shrink: whoever takes a row out lowers it "
    "in the same commit"
)


def _nodes(value: object) -> Iterator[dict]:
    if isinstance(value, dict):
        yield value
        for held in value.values():
            yield from _nodes(held)
    elif isinstance(value, list):
        for held in value:
            yield from _nodes(held)


def _typed(node: dict) -> bool:
    """Whether ``node`` is written as phase writes a node of a card: a ``type`` in its
    spelling (``DealDamage``) beside what the node holds."""
    tag = node.get("type")
    return isinstance(tag, str) and tag[:1].isupper() and len(node) > 1


@pytest.mark.parametrize("path", sorted(_DATA.glob("*.json")), ids=lambda p: p.name)
def test_no_data_file_holds_a_cards_structure(path):
    found = [n for n in _nodes(json.loads(path.read_bytes())) if _typed(n)]
    assert not found, (
        f"{path.name} holds typed nodes: a card's structure is written by a rule of our "
        "parser over its printed words, never kept in a table"
    )


def _records(name: str) -> list[dict]:
    """phase's records of each face of the card, none for a card it holds no record of."""
    found = []
    for face in dict.fromkeys((name, *name.split(" // "))):
        try:
            found.extend(test_phase_records(face))
        except KeyError:
            continue
    return found


# invariant: the work list holds only lines phase still reads as it did when they were
# opened; a line read otherwise is looked at again, and its row goes or is keyed anew
@pytest.mark.retirement_canary
@pytest.mark.parametrize("row", open_rows().values(), ids=lambda row: row["card"])
def test_an_open_line_still_stands_in_its_card(row):
    held = {
        reading(ability)
        for record in _records(row["card"])
        for field in (*FIELDS, CASTS)
        for ability in record.get(field) or ()
    }
    held |= {text_reading(test_card(row["card"]).get("oracle_text") or "")}
    held |= {
        text_reading(face.get("oracle_text") or "")
        for face in test_card(row["card"]).get("card_faces") or ()
    }
    assert row["read"] in held, row["card"]


def _rewritten(row: dict) -> bool:
    """Whether our correction layer hands the trees another ability than the one the
    row is keyed on."""
    return any(
        reading(ability) == row["read"]
        and ability not in (corrected_record(record).get(field) or ())
        for record in _records(row["card"])
        for field in (*FIELDS, CASTS)
        for ability in record.get(field) or ()
    )


# invariant: a row keys on phase's raw reading, so a line our own rules rewrite would
# stay open unseen: its row says what they mend and what is still wrong, or it goes
@pytest.mark.parametrize("row", open_rows().values(), ids=lambda row: row["card"])
def test_a_row_our_layer_rewrites_says_what_it_mends(row):
    assert _rewritten(row) == bool(row.get("mended", "").strip()), row["card"]


@pytest.mark.parametrize("row", open_rows().values(), ids=lambda row: row["card"])
def test_an_open_line_is_in_its_cards_own_words(row):
    """The words a row prints are phase's copy of the card's, never ours."""
    said = " ".join(str(row["said"] or "").split())
    if not said:
        return  # an ability phase holds without words: found by its reading
    held = [
        " ".join(words.split())
        for record in _records(row["card"])
        for node in _nodes(record)
        for key in ("description", "oracle_text")
        if isinstance(words := node.get(key), str)
    ]
    held += [
        " ".join((face.get("oracle_text") or "").split())
        for card in (test_card(row["card"]),)
        for face in (card, *(card.get("card_faces") or ()))
    ]
    assert any(said in words for words in held), row["card"]


# invariant: the base's data already held 118 rows; the held number lagged
def test_the_open_lines_only_shrink():
    assert len(open_rows()) == OPEN_LINES, HELD_TO_THE_COUNT


# ── No table of sentences, whatever its names ────────────────────────────────

#: What each data file holds. A new file is entered here by what it is: counted
#: figures and closed lists, never a card's sentence with what to make of it.
HOLDS: dict[str, str] = {
    "counted or measured figures, each with where it comes from": """
        ability_boost_rates aimed_casts answers_by_type arrival back_faces board_counts board_length
        body_presence boost_inputs bounce_away casts_by_set cheaper_casts class_levels coloured_symbols
        combat_targets connive counter_lift countered_share counterspell_inputs
        enduring_story energy_uses evasion event_rates exile_until fit_average_deck
        fit_shape fit_worths flash_ambush general_inputs graveyard_counts
        graveyard_levels graveyard_supply haste_arrival haste_given hasty_tokens kicked_spells
        kinds_beside kinds_by_set
        kinds_held kinds_in_decks kinds_in_play_by_set kinds_of_land kinds_played land_lead land_life land_uses
        life_at_most lock_auras loyalty_in_decks loyalty_uses mana_use_share max_speed
        narrowing_presence noncreature_supply own_cast_rates own_counts
        own_death_leaves own_deck own_fighter power_bound_keep protection_inputs
        protection_saves returns returns_at_the_cast second_casts sneak_and_off_turn
        solved_cases stay
        tapped_land_price trick_inputs turn_counts turn_events
        two_way_hybrid vehicle_crew ward_share ways_given ways_to_cast""",
    "closed lists of kinds, and the reading a kind of effect gets": """
        card_kinds effect_events fit_kinds fit_words five_colours learned_lines
        quick_pass rule_tokens""",
    "lines read wrongly or not at all, by name, until a rule reads them": """
        open_lines""",
}


def test_every_data_file_is_known_by_what_it_holds():
    known = [name for names in HOLDS.values() for name in names.split()]
    assert sorted(known) == sorted(p.stem for p in _DATA.glob("*.json"))


#: The files of the package that are neither python nor a data file of the list above, by
#: folder, with what they hold. A new kind of file is a new place to keep a table in.
OTHER_FILES: dict[str, str] = {
    "data/card_art/*.txt": "drawings for a proxy, one a card",
    "data/gauntlets/*_cube.json": "decks to play against, as lists of card names",
    "data/twohg/template.html": "an empty page of the Two-Headed Giant guide",
    "data/arena_crosscheck_ignore.toml": "what the crosscheck leaves out, by card",
    "data/digital-rules.txt": "Arena's own keyword rules, as printed",
    "_guards/before-2026-12-23.txt": "the files that stood on main on that day",
    "_guards/githooks/pre-commit": "git's own check at a commit",
    "data/format-staples.txt": "card names by format",
    "data/known_tokens_fallback.toml": "tokens' names and types",
}


# invariant: a list of what stands; a new kind of file is refused
def test_every_other_file_is_of_a_known_kind():
    root = _DATA.parent
    known = {path for kind in OTHER_FILES for path in root.glob(kind)}
    known |= {
        _DATA / f"{name}.json" for held in HOLDS.values() for name in held.split()
    }
    here = {p for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    strange = {str(p.relative_to(root)) for p in here - known if p.suffix != ".py"}
    assert not strange
    texts = [path.read_text() for path in known if path.suffix != ".json"]
    assert not [text[:80] for text in texts if '"type"' in text]


#: Where a printed clause may stand beside other words, and how often. Each says WHICH
#: line is meant and none what it does; the numbers may only shrink.
RECOGNISED = {
    "data/open_lines.json": 79,  # the line, and why its reading is wrong
    "data/effect_events.json": 1,  # an example beside its kind
}


def _plain(words: str) -> str:
    return " ".join(words.split()).rstrip(".").lower()


@pytest.fixture(scope="module")
def printed() -> frozenset[str]:
    """Every line, sentence and clause of the snapshot's cards, of four words or more:
    as printed, and as phase copies them (``~`` for the card)."""
    said: set[str] = set()
    for card in snapshot_records():
        texts = [
            str(node.get(key) or "")
            for node in _nodes([card, *_records(card["name"])])
            for key in ("description", "oracle_text")
        ]
        for line in "\n".join(texts).split("\n"):
            for sentence in (line, *re.split(r"(?<=\.)\s", line)):
                clauses = re.split(r"(?<=[,:])\s", sentence)
                said |= {_plain(" ".join(clauses[i:])) for i in range(len(clauses))}
    return frozenset(words for words in said if len(words.split()) > 3)


@pytest.fixture(scope="module")
def tags() -> frozenset[str]:
    """The names phase gives its nodes (``DealDamage``, ``Typed``)."""
    schema = _committed_schema()
    assert schema is not None
    return frozenset(tag for _under, tag in schema.tagged)


type _Said = Iterator[tuple[str, bool]]


def _strings(node: object, printed: frozenset[str], *, own: bool = True) -> _Said:
    """Every string in ``node``, and whether it stands in ``node`` itself; of a sentence
    kept in pieces the whole as well."""
    held = [*node, *node.values()] if isinstance(node, dict) else node
    for value in held if isinstance(held, list) else ():
        if isinstance(value, str):
            yield value, own
            continue
        if whole := _whole(value, printed):
            yield whole, own
        yield from _strings(value, printed, own=False)


def _whole(value: object, printed: frozenset[str]) -> str | None:
    """The sentence a list of words makes: it is printed, or ends as one does."""
    if not isinstance(value, list) or len(value) < 2:
        return None
    if not all(isinstance(w, str) for w in value):
        return None
    whole = " ".join(value)
    return whole if whole.endswith(".") or _plain(whole) in printed else None


def _containers(value: object) -> Iterator[object]:
    if isinstance(value, dict | list):
        yield value
        for held in value.values() if isinstance(value, dict) else value:
            yield from _containers(held)


def _says_otherwise(
    node: object, printed: frozenset[str], tags: frozenset[str]
) -> bool:
    """Whether ``node`` holds a printed clause beside a second sentence (four words or
    more) or a typed node, whatever its fields are called."""
    said = list(_strings(node, printed))
    clause = next((w for w, own in said if own and _plain(w) in printed), None)
    if clause is None:
        return False
    return any(
        (w != clause and len(w.split()) > 3) or (not own and w in tags)
        for w, own in said
    )


#: Stands in a source file's literal where a typed node does.
NODE = object()


def _literal(node: ast.AST | None) -> object:
    """A literal of a source file as data: a call by its arguments, words put together
    by "+" or in an f-string as the whole (``~`` for what is not known here)."""
    match node:
        case ast.Constant(value=str(words)):
            return words
        case ast.JoinedStr(values=pieces):
            return "".join(_piece(_literal(p)) for p in pieces)
        case ast.FormattedValue(value=held) | ast.Starred(value=held):
            return _literal(held)
        case ast.BinOp(left=left, op=ast.Add(), right=right):
            both = _literal(left), _literal(right)
            if any(isinstance(held, str) for held in both):
                return "".join(map(_piece, both))
            return [*both] if any(both) else None
        case ast.Dict(keys=keys, values=values):
            named = [*zip(map(_literal, keys), values, strict=True)]
            pairs = [held for k, v in named for held in (k, _literal(v))]
            return [*pairs, *_a_node(named)]
        case ast.List(elts=held) | ast.Tuple(elts=held) | ast.Set(elts=held):
            return [_literal(v) for v in held]
        case ast.Call(func=func, args=args, keywords=keys):
            of = [func.value] if isinstance(func, ast.Attribute) else []
            named = [(k.arg, k.value) for k in keys]
            held = [_literal(v) for v in (*of, *args, *(v for _k, v in named))]
            plain = isinstance(func, ast.Name) and func.id == "dict"
            return [*held, *(_a_node(named) if plain else ())]
        case ast.Assign(targets=[ast.Subscript(slice=key)], value=value):
            return [_literal(key), _literal(value)]
    return None


def _piece(held: object) -> str:
    return held if isinstance(held, str) else "~"


def _a_node(named: list[tuple[object, ast.expr]]) -> list[object]:
    """``[NODE]`` where fields so named are a node's (``_typed``)."""
    tag = next((_literal(v) for k, v in named if k == "type"), None)
    typed = isinstance(tag, str) and tag[:1].isupper() and len(named) > 1
    return [NODE] if typed else []


def _holds_a_node(value: object) -> bool:
    held = value if isinstance(value, list) else ()
    return any(v is NODE or _holds_a_node(v) for v in held)


# invariant: no sentence of a card is kept beside other words for it, or its structure
def test_no_printed_clause_stands_beside_what_to_make_of_it(printed, tags):
    """Every container of every data file under ``src/``."""
    root = _DATA.parent
    held = {}
    for path in sorted(root.rglob("*.json")):
        nodes = _containers(json.loads(path.read_bytes()))
        found = sum(_says_otherwise(node, printed, tags) for node in nodes)
        if found:
            held[str(path.relative_to(root))] = found
    assert held == RECOGNISED, (
        "a card's words beside a second sentence or a typed node: write a rule of "
        f"_card_ir/oracle over the sentence's pattern instead ({HELD_TO_THE_COUNT})"
    )


# ── The same in python ───────────────────────────────────────────────────────

#: Where a typed node is written out in python: our parser's rules, and the older
#: corrections by a node's shape, which it takes over.
WRITES_NODES = [
    "_card_ir/dropped_keywords.py",
    "_card_ir/misparsed_shapes.py",
    "_card_ir/paid_costs.py",
    "_card_ir/parked_sentences.py",
    "_card_ir/shape_compat.py",
    "_card_ir/oracle/context.py",
    "_card_ir/oracle/oracle_condition.py",
    "_card_ir/oracle/oracle_cost.py",
    "_card_ir/oracle/oracle_effect/imperative.py",
    "_card_ir/oracle/oracle_effect/subject.py",
    "_card_ir/oracle/oracle_effect/token.py",
    "_card_ir/oracle/oracle_effect/zone_change.py",
    "_card_ir/oracle/oracle_nom.py",
    "_card_ir/oracle/oracle_quantity.py",
    "_card_ir/oracle/oracle_replacement.py",
    "_card_ir/oracle/oracle_static.py",
    "_card_ir/oracle/oracle_target.py",
    "_card_ir/oracle/oracle_trigger.py",
    "_card_ir/oracle/shapes.py",
    "_card_ir/oracle/slots.py",
]
#: Where a developers' tool writes phase's form of another engine's SHARED classes, to
#: compare and to draft (``xmage-kit``, ADR-0076): no record and no number comes from
#: there (``test_xmage_compare.py::test_nothing_in_production_reads_xmage``), and no
#: file of it has a row in ``IN_PYTHON``.
DRAFTS_NODES = [
    "_xmage/pieces/costs.py",
    "_xmage/pieces/effects.py",
    "_xmage/pieces/heads.py",
    "_xmage/pieces/targets.py",
    "_xmage/pieces/values.py",
]

CLAUSE = "a printed clause of four words or more"
OTHERWISE = "a printed clause beside a second sentence or a node's names"
SENTENCE = "a sentence beside a typed node, in one literal, branch or function"
NAME = "a card's name beside a typed node"
PAIR = "two sentences side by side (in _card_ir/)"
ITSELF = "code that reads its own file or its comments (in _card_ir/)"
WRITES = "a typed node outside the files that write them"

#: What stands in python today, by what it is and where. The numbers may only shrink:
#: a new sentence is a rule of ``_card_ir/oracle`` over its pattern.
IN_PYTHON: dict[str, dict[str, int]] = {
    CLAUSE: {
        "_analysis/bridge_ledger.py": 1,  # misread rows' patterns
        "_analysis/signals.py": 1,
        "_analysis/tree_synthesis/mana_ramp_lands.py": 2,
        "_analysis/tree_synthesis/mechanics_misc.py": 3,
        "_card_ir/clause_grammar.py": 2,
        "_card_ir/crosswalk/reads.py": 1,
        "card_classify.py": 1,
    },
    OTHERWISE: {"_analysis/tree_synthesis/mana_ramp_lands.py": 1},
    SENTENCE: {
        "_card_ir/dropped_keywords.py": 1,  # the token whose ability phase dropped
        "_card_ir/oracle/shapes.py": 2,  # where phase's source has the shape
    },
    NAME: {
        "_card_ir/oracle/shapes.py": 4,  # the card each shape of ours was seen on
        "_card_ir/parked_sentences.py": 1,  # a token's own name
    },
    PAIR: {
        "_card_ir/mirror/codegen.py": 3,  # the generated files' own docstrings
        "_card_ir/tree_store.py": 1,  # the store's tables
    },
    ITSELF: {
        "_card_ir/mirror/build.py": 1,
        "_card_ir/mirror/codegen.py": 1,
        "_card_ir/tree_store.py": 1,
        "_card_ir/trees.py": 2,
    },
}


class Known(NamedTuple):
    printed: frozenset[str]
    tags: frozenset[str]
    names: frozenset[str]
    texts: tuple[str, ...]


@pytest.fixture(scope="module")
def known(printed, tags, card_texts) -> Known:
    cards = [card["name"] for card in snapshot_records()]
    faces = {face for name in cards for face in (name, *name.split(" // "))}
    return Known(printed, tags, frozenset(faces), card_texts)


def _as_a_name(words: str) -> bool:
    """Whether ``words`` are written as the name of a card, one we hold or not: two
    words or more, the first and the last with a capital."""
    said = words.split()
    return len(said) > 1 and said[0][:1].isupper() and said[-1][:1].isupper()


def _branch_tells(node: ast.AST, prose: set[int]) -> bool:
    """Whether a function or a branch holds a sentence and a typed node."""
    held = [*ast.walk(node)]
    said = [_literal(n) for n in held if id(n) not in prose]
    long = any(isinstance(w, str) and len(w.split()) > 3 for w in said)
    return long and any(_holds_a_node(w) for w in said)


type _Told = Iterator[str]


def _unescaped(words: str) -> str:
    """``words`` with a regular expression's escapes and its two ends taken off."""
    return re.sub(r"\\([^0-9A-Za-z])", r"\1", words.removeprefix("^").removesuffix("$"))


def _tells(node: ast.AST, prose: set[int], known: Known, *, card_ir: bool) -> _Told:
    """What ``node`` of a source file holds that our code may not."""
    literal = _literal(node)
    if isinstance(literal, str) and id(node) not in prose:
        # a pattern is compared with printed words with its escapes taken off
        said = {_plain(literal), _plain(_unescaped(literal))}
        if said & known.printed:
            yield CLAUSE
    elif isinstance(literal, list):
        said = [*_strings(literal, known.printed)]
        own = [words for words, itself in said if itself]
        if _says_otherwise(literal, known.printed, known.tags):
            yield OTHERWISE
        whole = _plain(_whole(literal, known.printed) or "")
        if whole in known.printed and id(node) not in prose:
            yield CLAUSE
        if _holds_a_node(literal):
            if any(len(words.split()) > 3 for words, _own in said):
                yield SENTENCE
            if any(words in known.names or _as_a_name(words) for words in own):
                yield NAME
        pair = sum(len(words.split()) > 3 for words in own) > 1
        if card_ir and pair and id(node) not in prose:
            yield PAIR
    match node:
        case ast.If() | ast.match_case() | ast.FunctionDef():
            if _branch_tells(node, prose):
                yield SENTENCE
        case ast.Name(id="__file__" | "__doc__") | ast.Attribute(attr="__doc__"):
            if card_ir:
                yield ITSELF
        case ast.Import(names=names) if card_ir:
            if {alias.name for alias in names} & {"inspect", "tokenize"}:
                yield ITSELF


def _of_the_game(words: str, known: Known) -> bool:
    """Whether enough cards print ``words`` for a ``say`` of them to be a pattern of
    the game's (the limit of words, below)."""
    return _cards_printing(tuple(words.split()), known.texts) >= CARDS_THAT_PRINT_IT


def _as_one(tree: ast.AST, known: Known) -> None:
    """Each ``say`` of written pieces whose joined words are a pattern of the game's, as
    the one piece they are: not sentences side by side."""
    for node in ast.walk(tree):
        match node:
            case ast.Call(func=ast.Name(id="say"), args=args) if len(args) > 1:
                pieces = [_literal(arg) for arg in args]
                if not all(isinstance(p, str) for p in pieces):
                    continue
                words = "".join(
                    p if p[:1] in ",.;" or not n else f" {p}"
                    for n, p in enumerate(map(str, pieces))
                )
                if _of_the_game(_plain(words), known):
                    node.args = [ast.Constant(value=words)]


def _said_by_a_rule(nodes: list[ast.AST], known: Known) -> set[int]:
    """The words and the whole of each ``say`` that is a pattern of the game's."""
    out: set[int] = set()
    for node in nodes:
        match node:
            case ast.Call(
                func=ast.Name(id="one_of"), args=[ast.Dict(keys=keys) as table]
            ):
                words = [_literal(key) for key in keys]
                if all(
                    isinstance(w, str)
                    and (len(w.split()) < 4 or _of_the_game(_plain(w), known))
                    for w in words
                ):
                    out |= {id(table), *map(id, keys)}
            case ast.Call(func=ast.Name(id="say" | "lit"), args=args):
                for held in (node, *args):
                    words = _literal(held)
                    if isinstance(words, list):
                        words = _whole(words, known.printed)
                    if isinstance(words, str) and _of_the_game(_plain(words), known):
                        out.add(id(held))
    return out


def _told_of(name: str, source: str, known: Known) -> Counter[str]:
    """How often ``source``, the file ``name``, holds each thing it may not."""
    tree = ast.parse(source)
    if "/oracle/" in name:
        _as_one(tree, known)
    nodes = [*ast.walk(tree)]
    prose = {id(n.value) for n in nodes if isinstance(n, ast.Expr)}
    card_ir = name.startswith("_card_ir/")
    held = prose | (_said_by_a_rule(nodes, known) if "/oracle/" in name else set())
    told = Counter(t for n in nodes for t in _tells(n, held, known, card_ir=card_ir))
    writes = name in WRITES_NODES or name in DRAFTS_NODES
    if not writes and any(_holds_a_node(_literal(n)) for n in nodes):
        told[WRITES] += 1
    return told


def _over(name: str, source: str, known: Known) -> dict[str, int]:
    """Of what ``_told_of`` counts, what goes past the number known of the file."""
    told = _told_of(name, source, known)
    return {w: n for w, n in told.items() if n > IN_PYTHON.get(w, {}).get(name, 0)}


# invariant: what the owner took out of the data files does not come back as code
def test_no_card_is_said_otherwise_in_python(known):
    root = _DATA.parent
    held = {}
    for path in sorted(root.rglob("*.py")):
        name = str(path.relative_to(root))
        for what, count in _told_of(name, path.read_text(), known).items():
            held.setdefault(what, {})[name] = count
    unlike = {
        f"{name}: {what}": (held.get(what, {}).get(name, 0), rows.get(name, 0))
        for what, rows in ({w: {} for w in held} | IN_PYTHON).items()
        for name in {*held.get(what, {}), *rows}
        if held.get(what, {}).get(name, 0) != rows.get(name, 0)
    }
    assert not unlike, f"(found, pinned) {unlike}: {WAY_OUT}; {HELD_TO_THE_COUNT}"


TYPED = '{"type": "Destroy", "target": {"type": "Any"}}'


# invariant: the guard's own teeth, over code made up here
@pytest.mark.parametrize(
    ("name", "source"),
    [
        ("_card_ir/x.py", f'ROWS = {{"Destroy " + "target creature.": {TYPED}}}'),
        ("_card_ir/x.py", f'ROWS = {{f"Destroy {{WHAT}} creature.": {TYPED}}}'),
        (
            "_card_ir/x.py",
            'ROWS = [(["Exile", "the", "whole", "lot."], "Kill all of them now.")]',
        ),
        (
            "_card_ir/x.py",
            'ROWS = [("Shock and awe the lot.", "Deal 2 damage to all.")]',
        ),
        ("_card_ir/x.py", "NOTES = Path(__file__).read_text()"),
        ("_card_ir/misparsed_shapes.py", f'ROWS = {{"Lightning Strike": {TYPED}}}'),
        ("_card_ir/misparsed_shapes.py", f'ROWS = {{"Hatter of Gremlins": {TYPED}}}'),
        ("_card_ir/misparsed_shapes.py", f'ROWS["Exile the lot of them."] = {TYPED}'),
        (
            "_card_ir/misparsed_shapes.py",
            f'def f(w):\n    if w == "Exile the lot of them.":\n        return {TYPED}',
        ),
        ("_card_ir/misparsed_shapes.py", 'SAID = "Counter target noncreature spell."'),
        ("_analysis/links/x.py", f"NODE = {TYPED}"),
        ("_analysis/links/x.py", 'NODE = dict(type="Destroy", target=None)'),
        ("_xmage/record.py", f"NODE = {TYPED}"),
        ("_xmage/pieces/effects.py", f'ROWS = {{"Lightning Strike": {TYPED}}}'),
    ],
    ids=[
        "joined by +",
        "an f-string",
        "words in a list",
        "two sentences, no card of ours",
        "its own comments",
        "a card's name",
        "a name we hold no card of",
        "a row put in",
        "a branch",
        "a clause alone",
        "a node elsewhere",
        "a node by dict()",
        "a node in a tool's walk",
        "a card's name in a tool's piece",
    ],
)
def test_a_way_around_the_table_is_told(name, source, known):
    assert _over(name, source, known)


_DELETED = Path(__file__).parents[1] / "fixtures" / "deleted_misread_rows.json"


@pytest.mark.parametrize("beside", ["both", "words", "structure"])
def test_the_deleted_table_fails_under_any_name(beside, printed, tags):
    """Rows of the table the owner took out (``data/misread_abilities.json`` as of
    48b38d172), under field names of no meaning."""
    rows = json.loads(_DELETED.read_bytes())
    for card, said, ours, typed in rows:
        row = {"a": card, "b": said}
        if beside != "structure":
            row["c"] = ours
        if beside != "words":
            row["d"] = typed
        assert _says_otherwise(row, printed, tags), card
        assert _says_otherwise([*row.values()], printed, tags), card
        assert _says_otherwise({said: [ours, typed]}, printed, tags), card
        assert not _says_otherwise({"a": "a card", "b": said}, printed, tags)


# ── Our parser's own files ───────────────────────────────────────────────────


def _oracle_files() -> list[Path]:
    return sorted((_CARD_IR / "oracle").rglob("*.py"))


#: The only long literals of the parser: closed lists of single words, and what a shape
#: is in phase's source.
LONG_LITERALS = {"_NUMBERS", "_COUNTER_NAMES", "_LAND_TYPES", "phase"}


@pytest.mark.parametrize("path", _oracle_files(), ids=lambda p: p.name)
def test_a_rule_holds_no_sentence_and_no_cards_name(path):
    """A literal of more than four words is a sentence matched whole; a rule that asks
    a record its name is a rule for one card."""
    tree = ast.parse(path.read_text())
    prose = {id(n.value) for n in ast.walk(tree) if isinstance(n, ast.Expr)}
    for node in ast.walk(tree):
        match node:
            case ast.Assign(targets=[ast.Name(id=name)], value=ast.Constant() as held):
                if name in LONG_LITERALS:
                    prose.add(id(held))
            case ast.keyword(arg="phase", value=held) if path.name == "shapes.py":
                prose.add(id(held))
            case ast.Subscript(slice=ast.Constant(value="name"), ctx=ast.Load()):
                pytest.fail(f"{path.name}:{node.lineno} reads a name")
            case ast.Call(
                func=ast.Attribute(attr="get"), args=[ast.Constant(value="name"), *_]
            ):
                pytest.fail(f"{path.name}:{node.lineno} reads a name")
    long = [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in prose
        and len(node.value.split()) > 4
    ]
    assert not long, f"{path.name}: {long}; {WAY_OUT}"


#: What a refused rule is told.
WAY_OUT = (
    "if the cards print it, name three of them in the rule's own tests (their names "
    "enter the snapshot): a sentence five cards of the pool print may stand on fewer "
    "than three of the snapshot. Its words stand in a say(...), four at most to a "
    'piece: say("less than", "or equal to")'
)


#: The most words of one ``say``, however many pieces they come in: "you have <n> or
#: more life", "until ~ leaves the battlefield". A longer run may stand where at least
#: ``CARDS_THAT_PRINT_IT`` cards of the snapshot print it: it is a pattern of the
#: game's, not one card's sentence. A way that leaves words out of one so printed
#: ("prevent all [combat] damage ...") stands with it.
WORDS_OF_ONE_SAY = 5
CARDS_THAT_PRINT_IT = 3


#: The combinators of whose pieces any one will do.
EITHER = {"alt", "one_of", "bag", "separated"}

#: One way to say a piece: its words, ``None`` where a word stands that is not told
#: here (a table, a parser built by a function).
type _Way = tuple[str | None, ...]


def _is_a_row(node: ast.AST) -> TypeGuard[ast.Tuple | ast.List]:
    return isinstance(node, ast.Tuple | ast.List)


#: The combinators a phrase is said by: a function so named is not followed.
SAYS = {"say", "lit", "one_of", "separated", "map_opt", "bag", "words_of", "whole"}


def _one_key(node: ast.Call) -> bool:
    """Whether a table is asked that holds one key: words, and nothing to choose."""
    match node.args:
        case [ast.Dict(keys=[ast.expr()])]:
            return True
    return False


def _words_alone(value: ast.expr) -> bool:
    """Whether a name that holds ``value`` holds words and nothing to choose among."""
    if isinstance(value, ast.Constant):
        return isinstance(value.value, str)
    return isinstance(value, ast.Call) and not any(
        (isinstance(n, ast.Dict) and len(n.keys) != 1)
        or (
            isinstance(n, ast.Call)
            and getattr(n.func, "attr", getattr(n.func, "id", "")) in EITHER
            and not _one_key(n)
        )
        for n in ast.walk(value)
    )


_FUNCTION = ast.FunctionDef | ast.Lambda


def _of_scope(scope: ast.AST) -> Iterator[ast.AST]:
    """The nodes of ``scope`` that stand in no function inside it, those functions too."""
    for node in ast.iter_child_nodes(scope):
        yield node
        if not isinstance(node, _FUNCTION):
            yield from _of_scope(node)


def _named(
    scope: ast.AST, outer: dict[str, ast.expr] | None = None
) -> dict[str, ast.expr]:
    """The names that hold words alone where ``scope`` stands: its own over ``outer``'s,
    a parameter none. A function's names are its own and no other's. A function that
    returns words alone is held as ``name()``: it is followed where it is called."""
    out = dict(outer or {})
    if isinstance(scope, _FUNCTION):
        for arg in ast.walk(scope.args):
            if isinstance(arg, ast.arg):
                out.pop(arg.arg, None)
    for node in _of_scope(scope):
        pairs: list[tuple[str, ast.expr]] = []
        match node:
            case ast.Assign(targets=[ast.Tuple(elts=held)], value=ast.Tuple(elts=vals)):
                pairs = [
                    (n.id, v)
                    for n, v in zip(held, vals, strict=False)
                    if isinstance(n, ast.Name)
                ]
            case ast.Assign(targets=[ast.Name(id=name)], value=value):
                pairs = [(name, value)]
            case ast.AnnAssign(target=ast.Name(id=name), value=ast.expr() as value):
                pairs = [(name, value)]
            case ast.FunctionDef(name=name):
                said = [n.value for n in _of_scope(node) if isinstance(n, ast.Return)]
                if len(said) == 1 and said[0] is not None:
                    pairs = [(f"{name}()", _with_its_own(said[0], _named(node)))]
        for name, value in pairs:
            out.pop(name, None)
            if name not in LONG_LITERALS and _words_alone(value):
                out[name] = value
    return out


def _with_its_own(value: ast.expr, own: dict[str, ast.expr]) -> ast.expr:
    """``value`` with the names its function binds written out."""

    class Out(ast.NodeTransformer):
        def visit_Name(self, node: ast.Name) -> ast.expr:
            rest = {k: v for k, v in own.items() if k != node.id}
            held = own.get(node.id)
            return node if held is None else _with_its_own(held, rest)

    return Out().visit(copy.deepcopy(value))


def _scopes(
    scope: ast.AST, names: dict[str, ast.expr]
) -> Iterator[tuple[ast.AST, dict[str, ast.expr]]]:
    """Each node of ``scope`` with the names that stand where it does."""
    here = _named(scope, names)
    for node in _of_scope(scope):
        yield node, here
        if isinstance(node, _FUNCTION):
            yield from _scopes(node, here)


def _behind_each_other(pieces: list[set[_Way]]) -> set[_Way]:
    out: set[_Way] = {()}
    for ways in pieces:
        out = {a + b for a in out for b in ways}
    return out


def _ways(node: ast.AST, names: dict[str, ast.expr], seen: tuple = ()) -> set[_Way]:
    """Every way to say ``node``, a name that holds words alone followed. Of a line of
    ``assembly.WRITES_OVER`` its ``words``: the rest are the names of phase's forms
    (``test_oracle_write_over.py`` holds each to one word)."""
    match node:
        case ast.Constant(value=str(words)):
            return {tuple(words.split())}
        case ast.Starred(value=held):
            return _ways(held, names, seen)
        case ast.Name(id=name) if name in names and name not in seen:
            return _ways(names[name], names, (*seen, name))
        case ast.Name() | ast.Dict():
            return {(None,)}
        case ast.Tuple(elts=held) | ast.List(elts=held):
            return _behind_each_other([_ways(n, names, seen) for n in held])
        case ast.Set(elts=held):
            return set().union(*(_ways(n, names, seen) for n in held))
        case ast.Call(func=ast.Name(id=name), args=args) if (
            f"{name}()" in names and f"{name}()" not in seen and name not in SAYS
        ):
            made = _ways(names[f"{name}()"], names, (*seen, f"{name}()"))
            return _behind_each_other([made, *(_ways(n, names, seen) for n in args)])
        case ast.Call(func=ast.Name(id="WriteOver"), args=[words, *_names]):
            return _ways(words, names, seen)
        case ast.Call(args=[ast.Dict(keys=[ast.expr() as key])]) if _one_key(node):
            return _ways(key, names, seen)
        case ast.Call(func=func, args=args):
            name = getattr(func, "attr", getattr(func, "id", ""))
            of: list[ast.expr] = []
            if isinstance(func, ast.Attribute):
                held = func.value
                if not isinstance(held, ast.Name) or held.id in names:
                    of = [held]
            pieces = args[1:] if name == "value" else args
            if name in {"map", "map_opt"} and of:
                pieces = []
            if name not in EITHER | {"opt"}:
                return _behind_each_other(
                    [_ways(n, names, seen) for n in (*of, *pieces)]
                )
            each = [h for p in pieces for h in (p.elts if _is_a_row(p) else [p])]
            ways = set().union(*(_ways(h, names, seen) for h in each))
            return ways | {()} if name == "opt" else ways or {()}
        case ast.GeneratorExp() | ast.ListComp() | ast.JoinedStr() | ast.Attribute():
            return {(None,)}
    return {()}


def _count(way: _Way) -> int:
    return sum(word is not None for word in way)


def _words_said(node: ast.AST, names: dict[str, ast.expr] | None = None) -> int:
    """How many words ``node`` asks for one behind the other: of pieces any of which
    will do, the longest's."""
    return max(map(_count, _ways(node, names or {})), default=0)


@pytest.fixture(scope="module")
def card_texts() -> tuple[str, ...]:
    """What each card of the snapshot prints, ``~`` for the card."""
    own = r"this (?:creature|artifact|enchantment|land|permanent|spell|card|token)"
    out = []
    for card in snapshot_records():
        text = "\n".join(
            str(node.get("oracle_text") or "")
            for node in _nodes([card, *_records(card["name"])])
        ).lower()
        for face in card["name"].lower().split(" // "):
            text = text.replace(face, "~")
        out.append(re.sub(own, "~", text))
    return tuple(out)


def _cards_printing(way: _Way, card_texts: tuple[str, ...]) -> int:
    pattern, gap = "", False
    for word in way:
        if word is None:
            gap = True
            continue
        if pattern:
            if gap:
                pattern += r"(?:\s+[^\s.]+){0,8}?"
            pattern += r"\s*" if word[:1] in ",.:" else r"\s+"
        pattern += re.escape(word.lower())
        gap = False
    said = re.compile(rf"(?<![\w~]){pattern}(?![\w~])")
    return sum(said.search(text) is not None for text in card_texts)


def _long_says(
    source: str, card_texts: tuple[str, ...], core: dict[str, ast.expr]
) -> list[str]:
    """The calls of ``source`` that say a sentence matched whole."""
    tree = ast.parse(source)
    told = []
    for node, names in _scopes(tree, core):
        if not isinstance(node, ast.Call):
            continue
        long = [w for w in _ways(node, names) if _count(w) > WORDS_OF_ONE_SAY]
        if not long:
            continue
        printed = [
            w for w in long if _cards_printing(w, card_texts) >= CARDS_THAT_PRINT_IT
        ]
        if not all(any(_left_out_of(w, p) for p in printed) for w in long):
            told.append(ast.unparse(node))
    return told


def _left_out_of(way: _Way, whole: _Way) -> bool:
    """Whether ``way`` is ``whole`` or ``whole`` with words left out."""
    rest = iter(whole)
    return all(word in rest for word in way)


@pytest.fixture(scope="module")
def core_names() -> dict[str, ast.expr]:
    """The names at the top of any file of the parser, for those another file takes
    over."""
    return {
        name: value
        for path in _oracle_files()
        for name, value in _named(ast.parse(path.read_text())).items()
    }


# invariant: no rule matches a sentence whole, in however many pieces
@pytest.mark.parametrize("path", _oracle_files(), ids=lambda p: p.name)
def test_a_rule_says_no_sentence_piece_by_piece(path, card_texts, core_names):
    long = _long_says(path.read_text(), card_texts, core_names)
    assert not long, (
        f"{path.name}: a sentence matched whole, in pieces: {long}; {WAY_OUT}"
    )


# invariant: a long pattern of the game's may stand
@pytest.mark.parametrize(
    "source",
    [
        (
            'FOG = say("prevent all", comb.opt(lit("combat")), "damage that would be",'
            ' "dealt this turn")'
        ),
        'WHILE = say("for as long as", "you control", "~")',
        'EXTRA = say("take an extra turn", "after this one")',
        (
            'MANA = say("add", COUNT, "mana of any",'
            ' comb.alt(lit("one color"), lit("color")))'
        ),
    ],
    ids=["a Fog", "for as long as you control ~", "an extra turn", "any color"],
)
def test_a_long_pattern_the_cards_print_may_stand(
    source, card_texts, core_names, known
):
    assert not _long_says(source, card_texts, core_names)
    name = "_card_ir/oracle/oracle_effect/imperative.py"
    held = (_DATA.parent / name).read_text()
    assert not _over(name, f"{held}\n\n{source}\n", known)


# invariant: the pieces of a pattern of the game's are one pattern
@pytest.mark.parametrize(
    "source",
    [
        'BASIC = say("search your library for", "a basic land card")',
        (
            "def fetch(_ctx):\n"
            '    return say("search your library for", "a basic land card").map(\n'
            '        lambda read: Body({"type": "SearchLibrary", "count": fixed(1)})\n'
            "    )"
        ),
        (
            'GONE = say("if that spell would", "be put into your",'
            ' "graveyard, exile it instead")'
        ),
    ],
    ids=["alone", "in a rule", "three pieces"],
)
def test_long_pieces_the_cards_print_may_stand(source, card_texts, core_names, known):
    name = "_card_ir/oracle/oracle_effect/imperative.py"
    held = (_DATA.parent / name).read_text()
    assert not _over(name, f"{held}\n\n{source}\n", known)
    assert not _long_says(source, card_texts, core_names)


# invariant: two pieces no card prints are two sentences
def test_two_long_pieces_no_card_prints_are_told(known):
    name = "_card_ir/oracle/oracle_effect/imperative.py"
    held = (_DATA.parent / name).read_text()
    added = 'A = say("seven gremlins eat the", "best hat in town")'
    assert _over(name, f"{held}\n\n{added}\n", known)


# invariant: how the test above counts
@pytest.mark.parametrize(
    "source",
    [
        (
            'A = lit("destroy target artifact or")\n'
            'B = lit("enchantment an opponent controls")\n'
            "ZZ = say(A, B)"
        ),
        'A = "seven gremlins eat"\nZZ = say(A, "the best hat")',
        (
            'def f():\n    a = lit("seven gremlins eat")\n'
            '    return say(a, lit("the best hat"))'
        ),
    ],
    ids=["named productions", "a named word", "named inside a function"],
)
def test_a_sentence_cut_into_named_pieces_is_told(source, card_texts, core_names):
    assert _long_says(source, card_texts, core_names)


# invariant: how the test above counts
@pytest.mark.parametrize(
    "source",
    [
        (
            "def may_play(_ctx):\n"
            '    said = comb.alt(lit("that card"), lit("it"))\n'
            '    return say("you may play", said, "this turn")'
        ),
        (
            'def a():\n    many = lit("seven gremlins eat")\n\n\n'
            'def b(many):\n    return say(many, lit("the best hat"))'
        ),
    ],
    ids=["a local name of another file", "a local name of another function"],
)
def test_a_functions_names_count_in_that_function_alone(source, card_texts, core_names):
    assert not _long_says(source, card_texts, core_names)


# invariant: how the test above counts
def test_words_hidden_in_another_files_top_name_are_told(card_texts):
    core = _named(ast.parse('_A = lit("destroy target artifact or")'))
    source = 'def x(_ctx):\n    return say(_A, lit("enchantment an opponent controls"))'
    assert _long_says(source, card_texts, core)


# invariant: how the test above counts
@pytest.mark.parametrize(
    "source",
    [
        (
            'ZZ = comb.phrase({"destroy"}, {"target"}, {"artifact"}, {"or"},'
            ' {"enchantment"}, {"controls"})'
        ),
        (
            'A = one_of({"destroy target artifact or": 1})\n'
            'B = one_of({"enchantment an opponent controls": 2})\n'
            "ZZ = say(A, B)"
        ),
        (
            'ZZ = say(one_of({"destroy target artifact or": 1}),'
            ' one_of({"enchantment an opponent controls": 2}))'
        ),
        (
            'def _a(): return lit("destroy target artifact or")\n\n\n'
            'def _b(_ctx): return lit("enchantment an opponent controls")\n\n\n'
            "def x(ctx): return say(_a(), _b(ctx))"
        ),
        (
            'A: comb.Parser[str] = lit("destroy target artifact or")\n'
            'B: comb.Parser[str] = lit("enchantment an opponent controls")\n'
            "ZZ = say(A, B)"
        ),
        (
            'A, B = lit("destroy target artifact or"),'
            ' lit("enchantment an opponent controls")\n'
            "ZZ = say(A, B)"
        ),
    ],
    ids=[
        "a phrase of sets",
        "tables of one key",
        "tables of one key in place",
        "small functions",
        "constants with their type",
        "two bound in a line",
    ],
)
def test_a_sentence_hidden_another_way_is_told(source, card_texts, core_names):
    assert _long_says(source, card_texts, core_names)


# invariant: how the test above counts
def test_the_forms_a_rule_writes_over_are_no_words(card_texts):
    line = (
        '(WriteOver(("sacrificed",), BODY, "condition", "CostPaidObjectMatchesFilter",'
        ' ("ZoneChangedThisWay", "AdditionalCostPaid", "QuantityCheck")),)'
    )
    assert not _long_says(line, card_texts, {})
    words = '"destroy", "target", "artifact", "or", "enchantment", "zeppelin"'
    said = line.replace('"sacrificed",', words)
    assert _long_says(said, card_texts, {})


# invariant: how the test above counts
def test_a_function_named_and_not_called_is_not_followed(card_texts):
    source = (
        'def body(_read): return lit("seven gremlins eat")\n\n\n'
        'ZZ = map_opt(lit("the best hat"), body)'
    )
    assert not _long_says(source, card_texts, {})


# invariant: how the test above counts
def test_a_sentence_in_pieces_is_counted_whole():
    pieces = (
        'say("destroy target", say("creature an opponent"), lit("controls")).map(f)'
    )
    assert _words_said(ast.parse(pieces, mode="eval").body) == 6
    either = (
        'say(comb.alt(lit("or less"), lit("or fewer")), comb.value("LE", lit("x")))'
    )
    assert _words_said(ast.parse(either, mode="eval").body) == 3


#: All that a file of the parser imports beside the parser's own files; and what makes a
#: number of a card's words, by which one card could be told from all others.
IMPORTS = [
    "__future__",
    "collections.abc",
    "copy",
    "dataclasses",
    "itertools",
    "typing",
    "mtg_utils._card_ir",
    "mtg_utils._card_ir.card_subtypes",
    "mtg_utils._card_ir.creature_types",
]
MARKS_A_CARD = {"hash", "ord", "id", "open", "eval", "exec", "__hash__", "__file__"}


#: What a rule may ask whether a string is in: lists the grammar made and a record.
HELD_LISTS = {"zones", "kinds", "joints", "node"}


def _searched(tree: ast.AST) -> list[str]:
    """Each place ``tree`` looks for words inside a string, or holds a slice of one
    beside other words."""
    said = {
        node.targets[0].id
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    }

    def words(node: ast.expr) -> bool:
        match node:
            case ast.Constant(value=str(held)):
                return len(held) > 1
            case ast.Name(id=name):
                return name in said
        return False

    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Compare):
            continue
        sides = [node.left, *node.comparators]
        looked = (
            isinstance(node.ops[0], ast.In | ast.NotIn)
            and words(node.left)
            and getattr(
                node.comparators[0], "attr", getattr(node.comparators[0], "id", "")
            )
            not in HELD_LISTS
        )
        sliced = any(
            isinstance(side, ast.Subscript) and isinstance(side.slice, ast.Slice)
            for side in sides
        ) and any(map(words, sides))
        if looked or sliced:
            out.append(ast.unparse(node))
    return out


# invariant: how the test below tells a search
@pytest.mark.parametrize(
    "source",
    [
        'def f(words):\n    return "greatest power" in words',
        'def f(words):\n    return "greatest power" not in words[3:]',
        'def f(words):\n    return words[:14] == "greatest power"',
        'def f(words):\n    return "greatest power" != words[-14:]',
        'HELD = "greatest power"\n\ndef f(words):\n    return words[:14] == HELD',
    ],
    ids=["in", "not in a slice", "a slice", "a slice the other way", "by a name"],
)
def test_a_search_in_a_string_is_told(source):
    assert _searched(ast.parse(source))


# invariant: a rule is made of the grammar's pieces, as phase's are of nom's
@pytest.mark.parametrize("path", _oracle_files(), ids=lambda p: p.name)
def test_a_rule_reads_words_by_the_grammar_alone(path):
    tree = ast.parse(path.read_text())
    imported = {
        name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import | ast.ImportFrom)
        for name in (
            [node.module or ""]
            if isinstance(node, ast.ImportFrom)
            else [alias.name for alias in node.names]
        )
    }
    own = {name for name in imported if name.startswith("mtg_utils._card_ir.oracle")}
    assert imported - own <= {*IMPORTS}, (
        f"{path.name}: words are read by the grammar alone, never by a regular "
        "expression, a hash or a file"
    )
    named = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    named |= {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not named & MARKS_A_CARD, f"{path.name}: {named & MARKS_A_CARD}"
    lengths = [
        ast.unparse(node)
        for node in ast.walk(tree)
        if isinstance(node, ast.Compare) and "len(" in ast.unparse(node)
        for side in (node.left, *node.comparators)
        if isinstance(side, ast.Constant) and side.value not in (0, 1)
    ]
    assert not lengths, f"{path.name}: a sentence told by its length: {lengths}"
    assert not _searched(tree), (
        f"{path.name}: words are read by a production, never by a search: "
        f"{_searched(tree)}"
    )
    asked = {
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }
    assert not asked & {
        "scan",
        "bounded_scan",
        "take_until",
        "take_until_clause",
        "regex_word",
        "startswith",
        "endswith",
        "find",
        "index",
        "split",
        "partition",
        "count",
        "replace",
        "rfind",
        "rindex",
        "rsplit",
        "rpartition",
        "splitlines",
        "translate",
    }, f"{path.name}: words are read by a production, never by a search in a string"


#: The regular expressions that still read a parked clause outside the grammar
#: (``clause_grammar``, from "Sentences phase parks whole"). They move into productions
#: with the parser's slices; the number may only shrink.
PARKED_EXPRESSIONS = 9


def test_the_parked_expressions_only_shrink():
    source = (_CARD_IR / "clause_grammar.py").read_text()
    _, _, parked = source.partition("Sentences phase parks whole")
    assert parked, "the section's name changed: name it here again"
    assert len(re.findall(r"\bre\.compile\(", parked)) == PARKED_EXPRESSIONS, (
        HELD_TO_THE_COUNT
    )


#: The regular expressions of each file of ``_card_ir/``. A file not named here holds
#: none, and each number may only shrink: words are read by the grammar.
EXPRESSIONS = {
    "_combinators.py": 4,
    "clause_grammar.py": 90,
    "crosswalk/boosts.py": 1,
    "crosswalk/core.py": 1,
    "crosswalk/cost_text.py": 3,
    "crosswalk/reads.py": 3,
    "field_corrections.py": 6,
    "load.py": 1,
    "mirror/codegen.py": 4,
    "misparsed_shapes.py": 5,
    "overlay_corrections.py": 22,
    "parked_sentences.py": 1,
    "recovery.py": 62,
    "supplement.py": 40,
    "text_idioms.py": 27,
}
#: Every call of ``re`` that takes a pattern, written in place or given by a name.
_TAKES_A_PATTERN = {
    "compile",
    "match",
    "search",
    "fullmatch",
    "sub",
    "subn",
    "split",
    "findall",
    "finditer",
}


def _expressions(source: str) -> int:
    """How many regular expressions ``source`` holds, however ``re`` is named."""
    nodes = [*ast.walk(ast.parse(source))]
    modules = {
        alias.asname or alias.name
        for node in nodes
        if isinstance(node, ast.Import)
        for alias in node.names
        if alias.name == "re"
    }
    functions = {
        alias.asname or alias.name: alias.name
        for node in nodes
        if isinstance(node, ast.ImportFrom) and node.module == "re"
        for alias in node.names
    }
    held = 0
    for node in nodes:
        match node:
            case ast.Call(
                func=ast.Attribute(value=ast.Name(id=module), attr=name), args=args
            ) if module in modules:
                pass
            case ast.Call(func=ast.Name(id=bound), args=args) if bound in functions:
                name = functions[bound]
            case _:
                continue
        held += name in _TAKES_A_PATTERN and bool(args)
    return held


def _too_many_expressions(name: str, source: str) -> bool:
    return _expressions(source) > EXPRESSIONS.get(name, 0)


def test_the_expressions_of_each_file_only_shrink():
    held = {
        str(path.relative_to(_CARD_IR)): count
        for path in sorted(_CARD_IR.rglob("*.py"))
        if (count := _expressions(path.read_text()))
    }
    assert held == EXPRESSIONS, (
        f"a sentence is read by a rule of _card_ir/oracle; {HELD_TO_THE_COUNT}"
    )


_GAPPED = (
    r'_RX = re.compile(r"exile the top (\w+) cards? of your library\. '
    r'you may play (?:it|them) this turn")'
)


# invariant: the guard's own teeth, over code made up here
@pytest.mark.parametrize(
    ("name", "added"),
    [
        ("zz.py", f"import re\n\n{_GAPPED}"),
        ("clause_grammar.py", _GAPPED),
        ("recovery.py", _GAPPED),
        ("parked_sentences.py", _GAPPED),
        ("zz.py", 'from re import compile as rx\n\n_RX = rx("exile it")'),
        ("zz.py", 'import re as regex\n\n_A = regex.search("exile it", words)'),
        ("supplement.py", 'import re\n\n_A = re.findall(r"exile (\\w+)", words)'),
        ("supplement.py", 'import re\n\n_A = [*re.finditer(r"exile (\\w+)", words)]'),
        ("supplement.py", 'import re\n\n_A = re.split(r"; ", words)'),
        (
            "text_idioms.py",
            'import re\n\n_S = r"exile (\\w+)"\n_A = re.search(_S, words)',
        ),
    ],
    ids=[
        "a new file",
        "clause_grammar above its pinned part",
        "recovery",
        "parked_sentences",
        "compile by another name",
        "re by another name",
        "findall",
        "finditer",
        "split",
        "a pattern given by name",
    ],
)
def test_a_new_expression_is_told(name, added):
    path = _CARD_IR / name
    before = path.read_text() if path.exists() else ""
    assert _too_many_expressions(name, f"{before}\n\n{added}\n")


# invariant: the guard's own teeth, over code made up here
@pytest.mark.parametrize(
    "pattern",
    [
        r"Destroy target artifact or enchantment\.",
        r"^Destroy target artifact or enchantment\.$",
    ],
    ids=["escaped", "with its ends"],
)
def test_a_cards_sentence_as_a_pattern_is_told(pattern, known):
    assert _over("_card_ir/x.py", f'_RX = re.compile(r"{pattern}")', known)
