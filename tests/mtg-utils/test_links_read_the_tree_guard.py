"""Link code reads the tree, never a clause's text (ADR-0070's amendment of that name).

WHY: a clause phase leaves unparsed is read ONCE, by the recovery stage, which puts what it reads into the tree; code that re-reads the clause's text at link time is the pattern the next agent copies.
INSTEAD: write a ``misparsed_shapes`` row (phase's typed form) or a recovery-stage mark on the node (``_card_ir/recovery.py``), and read it by structure.
The links may hold no site; every other module still on the pattern is pinned in :data:`ALLOWED`, whose counts may only SHRINK: lower a count when a site goes, never raise one.

Parsed with ``ast``, never imported. A site is an import from the clause grammar, an import
of a recovery reader that parses text when called (:data:`RECOVERY_TEXT_READERS`), or a
read of a node's parked text (``.raw``, ``.description``, ``getattr(x, "description")``).
Under ``_analysis/links/`` a rule besides (:func:`link_rule_breaks`): no module binds the
``clause_grammar`` or ``recovery`` modules themselves, and what one imports from
``recovery`` is one of :data:`LINKS_RECOVERY_NAMES`, each a constant or a reader of a
node's field.
"""

from __future__ import annotations

import ast
from collections import Counter
from pathlib import Path

_SRC = Path(__file__).resolve().parents[2] / "mtg-utils" / "src" / "mtg_utils"
_LINKS = _SRC / "_analysis" / "links"
#: The family code the guard covers (``_card_ir`` is where the text is read).
_DIRS = (_SRC / "_analysis", _SRC / "_tuner")
_GRAMMAR = "mtg_utils._card_ir.clause_grammar"
_RECOVERY = "mtg_utils._card_ir.recovery"
#: The names ``recovery`` exports that read a clause's text when called (its
#: regexes, ``*_RX``, too).
RECOVERY_TEXT_READERS = frozenset({"read_clause", "residue_body_keywords"})
_TEXT_ATTRS = frozenset({"raw", "description"})

#: What a link module may import from ``recovery``: constants and readers of a mark
#: the stage left on the node, never a reader of text. A new name fails the guard.
LINKS_RECOVERY_NAMES: dict[str, str] = {
    "SAME_NAME_AS_TARGET": "a constant: a mark in a recovered node's ``subject``",
    "TARGET_OBJECT": "a constant: a mark in a recovered node's ``subject``",
    "TARGETED": "a constant: a mark in a recovered node's ``subject``",
    "YOUR_TARGET": "a constant: a mark in a recovered node's ``subject``",
    "UNLESS_BY_ITS_CONTROLLER": "a constant: a word of the node's ``unread`` mark",
    "EscapeRead": "a type: the answers ``escaped_discard`` gives",
    "parked_discard": "reads the recovered node's ``discard_count``",
    "escaped_discard": "reads the recovered node's ``unless_discard``",
    "is_theirs": "reads the recovered node's ``scope`` and ``reading`` (its marks)",
}
_MODULES = ("_card_ir.clause_grammar", "_card_ir.recovery")
_MARK_IT = "put the reading into the tree as a mark and read the mark"

#: (file under ``mtg_utils``, site kind) -> sites. May only shrink.
ALLOWED: dict[tuple[str, str], int] = {
    ("_analysis/bridge_ledger.py", ".description"): 8,
    ("_analysis/bridge_ledger.py", ".raw"): 4,
    ("_analysis/commander_need.py", ".description"): 1,
    ("_analysis/ident_provenance.py", ".description"): 1,
    ("_analysis/lanes/_shared.py", ".description"): 3,
    ("_analysis/lanes/_shared.py", ".raw"): 1,
    ("_analysis/lanes/animate_land_types.py", ".description"): 1,
    ("_analysis/lanes/board_and_ramp.py", ".raw"): 10,
    ("_analysis/lanes/boosts.py", ".raw"): 1,
    ("_analysis/lanes/card_advantage.py", ".description"): 8,
    ("_analysis/lanes/card_advantage.py", ".raw"): 28,
    ("_analysis/lanes/core_makers.py", ".description"): 1,
    ("_analysis/lanes/core_makers.py", ".raw"): 18,
    ("_analysis/lanes/counters_voltron.py", ".description"): 7,
    ("_analysis/lanes/counters_voltron.py", ".raw"): 23,
    ("_analysis/lanes/graveyard_lifeloss.py", ".description"): 12,
    ("_analysis/lanes/graveyard_lifeloss.py", ".raw"): 30,
    ("_analysis/lanes/keyword_mechanics.py", ".description"): 5,
    ("_analysis/lanes/keyword_mechanics.py", ".raw"): 31,
    ("_analysis/lanes/mana_and_wipes.py", ".description"): 1,
    ("_analysis/lanes/mana_and_wipes.py", ".raw"): 24,
    ("_analysis/lanes/protection_and_sweep.py", ".description"): 3,
    ("_analysis/lanes/protection_and_sweep.py", ".raw"): 9,
    ("_analysis/lanes/removal_tutors.py", ".description"): 1,
    ("_analysis/lanes/removal_tutors.py", ".raw"): 1,
    ("_analysis/lanes/stax_and_tempo.py", ".description"): 4,
    ("_analysis/lanes/stax_and_tempo.py", ".raw"): 27,
    ("_analysis/lanes/triggers_damage.py", ".description"): 9,
    ("_analysis/lanes/triggers_damage.py", ".raw"): 31,
    ("_analysis/lanes/triggers_damage.py", "recovery.OWN_POWER_RX"): 1,
    ("_analysis/lanes/triggers_damage.py", "recovery.POWER_TO_CREATURE_RX"): 1,
    ("_analysis/ranking.py", ".description"): 2,
    ("_analysis/ranking.py", ".raw"): 4,
    ("_analysis/tree_synthesis/combat.py", ".description"): 2,
    ("_analysis/tree_synthesis/combat.py", ".raw"): 3,
    ("_analysis/tree_synthesis/control_stax.py", ".description"): 6,
    ("_analysis/tree_synthesis/control_stax.py", ".raw"): 4,
    ("_analysis/tree_synthesis/counters_tokens.py", ".raw"): 1,
    ("_analysis/tree_synthesis/mana_ramp_lands.py", ".description"): 3,
    ("_analysis/tree_synthesis/mechanics_misc.py", ".raw"): 1,
    ("_analysis/tree_synthesis/spells_casting.py", ".description"): 11,
    ("_analysis/tree_synthesis/spells_casting.py", ".raw"): 6,
    ("_analysis/tree_synthesis/types_tribal.py", ".description"): 2,
    ("_analysis/tree_synthesis/types_tribal.py", ".raw"): 1,
    ("_analysis/tree_synthesis/value_engines.py", ".description"): 2,
    ("_analysis/tree_synthesis/value_engines.py", ".raw"): 4,
    ("_tuner/ability_quality.py", ".raw"): 1,
}


def sites(source: str) -> Counter[str]:
    """Each kind of site in ``source`` (a module's text) and how many."""
    found: Counter[str] = Counter()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom):
            module = node.module or ""
            names = [a.name for a in node.names]
            if module == _GRAMMAR or (
                module == "mtg_utils._card_ir" and "clause_grammar" in names
            ):
                found["clause_grammar"] += 1
            elif module == _RECOVERY:
                found.update(
                    f"recovery.{n}"
                    for n in names
                    if n in RECOVERY_TEXT_READERS or n.endswith("_RX")
                )
        elif isinstance(node, ast.Import):
            found.update("clause_grammar" for a in node.names if a.name == _GRAMMAR)
        elif isinstance(node, ast.Attribute) and node.attr in _TEXT_ATTRS:
            found[f".{node.attr}"] += 1
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "getattr"
            and len(node.args) >= 2
            and isinstance(node.args[1], ast.Constant)
            and node.args[1].value in _TEXT_ATTRS
        ):
            found[f".{node.args[1].value}"] += 1
    return found


def link_rule_breaks(source: str) -> list[str]:
    """Each break of the links' rule in ``source``: a binding of the
    ``clause_grammar`` or ``recovery`` module itself (an ``import``, an ``import
    ... as``, a ``from mtg_utils._card_ir import``, the module's name as a string),
    an import from the clause grammar, or a name imported from ``recovery`` that is
    not in :data:`LINKS_RECOVERY_NAMES`."""
    out: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            out.extend(
                f"binds {a.name}"
                for a in node.names
                if any(a.name.endswith(m) for m in _MODULES)
            )
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            names = [a.name for a in node.names]
            if module.endswith("_card_ir") or (not module and node.level):
                out.extend(
                    f"binds {n}" for n in names if n in ("clause_grammar", "recovery")
                )
            elif module.endswith(_MODULES[0]):
                out.append(f"imports {names} from the clause grammar")
            elif module.endswith(_MODULES[1]):
                out.extend(
                    f"imports {n} from recovery"
                    for n in names
                    if n not in LINKS_RECOVERY_NAMES
                )
        elif (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and node.value.endswith(_MODULES)
        ):
            out.append(f"names the module {node.value}")
    return out


def _found() -> dict[tuple[str, str], int]:
    out: dict[tuple[str, str], int] = {}
    for d in _DIRS:
        for path in sorted(d.rglob("*.py")):
            rel = path.relative_to(_SRC).as_posix()
            for kind, n in sites(path.read_text()).items():
                out[rel, kind] = n
    return out


def test_the_directories_exist():
    assert _LINKS.is_dir()
    assert all(d.is_dir() for d in _DIRS)


def test_the_links_read_no_clause_text():
    found = {k: n for k, n in _found().items() if k[0].startswith("_analysis/links/")}
    assert not found, (
        "link code reads a clause's text; read a mark the recovery stage sets "
        f"on the node instead: {found}"
    )


def test_the_links_keep_the_rule():
    breaks = {
        path.name: found
        for path in sorted(_LINKS.rglob("*.py"))
        if (found := link_rule_breaks(path.read_text()))
    }
    assert not breaks, f"{_MARK_IT}: {breaks}"


def test_the_rule_closes_the_side_doors():
    cases = {
        # the reviewer's case: the module bound, a reader called off it
        "from mtg_utils._card_ir import recovery\nrecovery.read_clause(x)\n": [
            "binds recovery"
        ],
        "import mtg_utils._card_ir.clause_grammar as cg\n": [
            "binds mtg_utils._card_ir.clause_grammar"
        ],
        "import mtg_utils._card_ir.recovery\n": ["binds mtg_utils._card_ir.recovery"],
        "from mtg_utils._card_ir.recovery import read_clause, TARGETED\n": [
            "imports read_clause from recovery"
        ],
        "from mtg_utils._card_ir.clause_grammar import stated_damage\n": [
            "imports ['stated_damage'] from the clause grammar"
        ],
        "importlib.import_module('mtg_utils._card_ir.clause_grammar')\n": [
            "names the module mtg_utils._card_ir.clause_grammar"
        ],
        "from mtg_utils._card_ir.recovery import parked_discard\n": [],
    }
    for source, expected in cases.items():
        assert link_rule_breaks(source) == expected, source


def test_the_rest_only_shrinks():
    found = {
        k: n for k, n in _found().items() if not k[0].startswith("_analysis/links/")
    }
    new = {k: n for k, n in found.items() if n > ALLOWED.get(k, 0)}
    gone = {k: (n, found.get(k, 0)) for k, n in ALLOWED.items() if found.get(k, 0) < n}
    assert not new, (
        "new sites reading a clause's text (read the tree instead; never raise "
        f"ALLOWED): {new}"
    )
    assert not gone, f"sites gone: lower ALLOWED to the count found: {gone}"


def test_the_guard_sees_each_kind_of_site():
    source = (
        "from mtg_utils._card_ir.clause_grammar import stated_damage\n"
        "from mtg_utils._card_ir import clause_grammar\n"
        "from mtg_utils._card_ir.recovery import SELF, read_clause, OWN_POWER_RX\n"
        "x = cnode.raw\n"
        "y = getattr(leaf, 'description', None)\n"
        "z = unit.node.description\n"
    )
    assert sites(source) == {
        "clause_grammar": 2,
        "recovery.read_clause": 1,
        "recovery.OWN_POWER_RX": 1,
        ".raw": 1,
        ".description": 2,
    }
