"""Every rule of our parser, and every older fix of phase's reading, stands in the list
of what may be offered to phase:
``docs/plans/phase-upstream-issues/our-parser-rules.tsv`` (its README says how it is read).

The tests run our parser over the cards of the committed snapshot and no other: a card
outside it that a rule changes is seen by the proof kit's run over every printed card.
``older_fixes`` lists the older fixes out of the code itself; ``NOT_PHASES`` names those
that are no fault of phase's. A failure says what to add.

What of a new older fix is seen:

- a new row of its tables (``ALLOWLIST``, ``SYNTHESIS_ARMS``, ``APPLIED_ABILITY_ARMS``,
  ``_ARMS``, ``BRANCH_MISREADS``, ``BRIDGES``);
- in ``misparsed_shapes`` and ``parked_sentences``, a step the module's own entry calls,
  under any name (in ``misparsed_shapes``, one called before it gathers ``found``);
- in ``overlay_corrections``, ``recovery``, ``dropped_keywords`` and
  ``dropped_conditions``, a function whose name opens with the module's own prefix;
- in ``_card_ir/crosswalk/`` or anywhere else, only a work-round that carries a test
  marked ``retirement_canary``.

What is NOT seen: a step handed over in a tuple or table and never called by name, one
called inside another step, a function under another prefix in the four modules above,
and a new read in ``crosswalk/`` with no canary (a read of phase's tree looks like any
other, so no program here can tell that it works round phase).
"""

from __future__ import annotations

import ast
import copy
import csv
import inspect
import re
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping
from functools import lru_cache
from importlib import import_module
from pathlib import Path
from types import ModuleType

import pytest

import mtg_utils
from mtg_utils._analysis import bridge_ledger
from mtg_utils._analysis.tree_synthesis import _registry as tree_synthesis
from mtg_utils._card_ir import (
    branches,
    dropped_clauses,
    dropped_conditions,
    dropped_keywords,
    field_corrections,
    misparsed_shapes,
    oracle,
    overlay_corrections,
    parked_sentences,
    recovery,
    trees,
)
from mtg_utils.testkit import _snapshot, test_phase_records

LIST = (
    Path(__file__).resolve().parents[2]
    / "docs/plans/phase-upstream-issues/our-parser-rules.tsv"
)
COLUMNS = (
    "id",
    "wording",
    "ours",
    "phase",
    "to_add",
    "cards",
    "checked",
    "state",
    "replaced_by",
    "text",
)
STATES = frozenset(
    (
        "held",
        "to write up",
        "checked on phase's newest",
        "shown to the owner",
        "sent",
        "phase reads it",
    )
)
#: what a "form or arm to add" opens with: phase's own type definitions say which
FORMS = ("form stands: ", "form new since v0.148.0: ", "no form: ")
#: how a row is written, for whoever a failure of these tests sends to the list
HOW = (
    f"A row is {len(COLUMNS)} cells with a tab between them, {COLUMNS}; a cell is never "
    f"empty but `-`; `to_add` opens with one of {FORMS}, or is `-` for an older fix "
    f"nobody has looked up. {LIST.parent.name}/README.md says what each cell holds."
)
RULES = "_card_ir/oracle/"
#: a sentence phase misreads and no rule of ours reads: a note, with no cards
NO_RULE = "none"
#: functions a module's entry calls that find nothing wrong themselves
WALKS = frozenset(("_ability_bodies", "_described_bodies", "_heads"))
_CARD_FORM = (
    "fills our own older card form where that comes out short; phase's record holds it"
)
_LANE_WORDS = "finds a lane's words, on cards where phase's record holds the same fact"
_FIRES_ON_NOTHING = "fires on no card legal anywhere, or reads a token and no record"
_OUR_MARK = "a mark for our own reads on what phase typed as it should"
#: The fixes that are no fault of phase's, each with its reason: phase's own record of
#: the cards was read, and it holds the fact. A row of the list may still name one, for
#: the one card on which phase's record lacks it (Exile, Averna, Donna Noble, Sigrid).
NOT_PHASES: Mapping[str, str] = {
    **{
        f"_card_ir/dropped_clauses.py:SYNTHESIS_ARMS[{arm}]": _CARD_FORM
        for arm in (
            "base_power_ref",
            "base_pt_set",
            "cast_from_exile_zone",
            "clone_creature",
            "colorless_subject",
            "cost_reduction",
            "counter_removal",
            "damage_reflect",
            "devotion_operand",
            "dies_return",
            "dropped_gain_life",
            "dynamic_base_pt_set",
            "exile_zone_ref",
            "extra_land_drop",
            "facedown",
            "hand_disruption",
            "historic_subject",
            "keyword_grant_target",
            "land_sacrifice",
            "opponent_cast_lock",
            "opponent_discard",
            "scaling_pump",
        )
    },
    **{
        f"_card_ir/field_corrections.py:APPLIED_ABILITY_ARMS[{arm}]": _CARD_FORM
        for arm in ("cheat_into_play_source", "clone_subjects")
    },
    **{
        f"_card_ir/overlay_corrections.py:{arm}": _CARD_FORM
        for arm in (
            "_arm_edict_scope",
            "_arm_exile_removal",
            "_arm_graveyard_zones",
            "_arm_removal_target_subject",
        )
    },
    **{
        f"_card_ir/overlay_corrections.py:{arm}": _OUR_MARK
        for arm in (
            "_arm_blink_returns_to_unit",
            "_arm_dig_into_play",
            "_arm_player_counter_kind",
        )
    },
    **{
        f"_analysis/tree_synthesis/_registry.py:_ARMS[{arm}]": _LANE_WORDS
        for arm in (
            "arcane_matters",
            "bending_cross",
            "boon_creature_cast_trigger",
            "boon_plus_one_makers",
            "celebration_matters",
            "coin_flip_payoff",
            "color_change",
            "convoke_matters",
            "coven_matters",
            "creature_cast_trigger",
            "creatures_matter_diff_counters",
            "creatures_matter_faceup_grant",
            "crimes_matter",
            "damage_prevention",
            "discover_makers",
            "effect_boost",
            "exalted_lone_attacker",
            "firebending_matters",
            "flash_matters",
            "free_plot",
            "group_hug_draw",
            "keyword_tribe",
            "keyword_tribe_any",
            "kill_engine",
            "lessons_matter",
            "life_payment_insurance",
            "manland",
            "meld_pair",
            "opponent_counter_grant",
            "opponent_exile_matters",
            "outlaw_matters",
            "proliferate_remove_cost",
            "sacrifice_protection",
            "station_matters",
            "tap_down_blockers",
            "timing_control",
            "token_subtype_own_ref",
            "tutor_directed",
            "type_change",
            "villainous_choice",
            "void_warp_matters",
        )
    },
    **{
        f"_analysis/tree_synthesis/_registry.py:_ARMS[{arm}]": _FIRES_ON_NOTHING
        for arm in (
            "base_pt_is_a_type_with",
            "base_pt_mass_where_x",
            "becomes_target_src_opp",
            "cheat_synthetic_destiny_delayed_reveal",
            "convert_adapt_self_counter_grow",
            "known_token_counter_spell",
            "known_token_explore",
            "known_token_impulse_top_play",
            "known_token_lifeloss_contract",
            "known_token_lifeloss_opponents",
            "known_token_ramp",
            "known_token_single_target_neutralize",
            "known_token_topdeck_scry",
            "known_token_ward_grant",
            "miracle_grant",
            "opponent_cast_matters",
            "typed_anthem_multi",
        )
    },
    "_card_ir/recovery.py:mark_sacrificed_its": _OUR_MARK,
    "_card_ir/dropped_keywords.py:restore_role_abilities": (
        "phase's engine gives a Role its abilities from its own table of tokens"
    ),
    "_card_ir/misparsed_shapes.py:_chosen_card_type_filters": (
        "phase types the filter IsChosenCardType; we write the types out"
    ),
    "_card_ir/misparsed_shapes.py:_countered_graveyard_exile": (
        "phase's engine takes the exile for where the countered spell goes"
    ),
    "_card_ir/misparsed_shapes.py:_keyword_pump_bodies": (
        "phase's engine ends a pump with no duration at end of turn"
    ),
    "_card_ir/misparsed_shapes.py:_paid_then_it_bodies": (
        "ParentTarget with no target before it is the source, in phase's engine"
    ),
    "_card_ir/misparsed_shapes.py:_targeted_searchers": (
        "phase types who searches as DeclaredPlayers on the ability"
    ),
    "_card_ir/misparsed_shapes.py:_with_awaken": (
        "phase keeps awaken's count and cost in the keyword, and its engine applies it"
    ),
    "_analysis/bridge_ledger.py:BRIDGES[each_other_player_dragon_flying]": (
        "phase types the token's Flying; our lane does not read it"
    ),
    "_analysis/bridge_ledger.py:BRIDGES[ramp_dropped_add_mana_clause]": (
        "phase types the filter HasManaAbility; the lane it feeds is our own"
    ),
}
#: a ledger row that waits on our own links and not on phase says so
OURS_ALONE = "the links' frontier"

_BY_A_TARGET = "phase's engine finds the object by the target, as its record says"
#: The canaries of a work-around that is no fault of phase's, each with its reason.
#: ``test_shape_compat.py`` is left out whole: ``shape_compat.py`` writes phase's newer
#: forms the way our older reads want them, and blames phase for nothing.
CANARIES_OF_OUR_OWN: Mapping[str, str] = {
    "test_spell_selfref_misbinding_canary": _BY_A_TARGET,
    "test_ogre_battledriver_it_is_still_an_unresolved_parent_target_canary": (
        _BY_A_TARGET
    ),
    "test_phase_leaves_awaken_in_its_keyword": "see `_with_awaken` in NOT_PHASES",
    "test_chosen_card_type_options_canary": (
        "see `_chosen_card_type_filters` in NOT_PHASES"
    ),
    "test_paid_then_it_canary": "see `_paid_then_it_bodies` in NOT_PHASES",
    "test_targeted_searcher_canary": "see `_targeted_searchers` in NOT_PHASES",
    "test_an_open_line_still_stands_in_its_card": (
        "its table names a line nobody reads yet, and works round nothing"
    ),
    "test_mana_spent_exile_is_still_a_residue_canary": (
        "its card, Forger's Foundry, is in the list; a helper names it"
    ),
}

type Row = Mapping[str, str]


# ── what the code says ───────────────────────────────────────────────────────────


def _place(module: ModuleType, name: str, key: str | None = None) -> str:
    package = Path(mtg_utils.__file__).parent
    file = Path(str(module.__file__)).relative_to(package).as_posix()
    return f"{file}:{name}" + (f"[{key}]" if key is not None else "")


def _functions(module: ModuleType, *starts: str) -> Iterator[str]:
    """The module's own functions whose names open with one of ``starts``."""
    for name, value in vars(module).items():
        its_own = inspect.isfunction(value) and value.__module__ == module.__name__
        if its_own and name.startswith(starts):
            yield name


def _shapes_looked_for(finder: Callable, module: ModuleType) -> Iterator[str]:
    """The module's functions ``finder`` calls before it gathers what they ``found``:
    each looks for one misparsed shape."""
    own = set(_functions(module, ""))
    (body,) = ast.parse(inspect.getsource(finder)).body
    assert isinstance(body, ast.FunctionDef)
    for step in body.body:
        if isinstance(step, ast.Assign) and ast.unparse(step.targets[0]) == "found":
            return
        for node in ast.walk(step):
            called = node.func if isinstance(node, ast.Call) else None
            if isinstance(called, ast.Name) and called.id in own - WALKS:
                yield called.id
    raise AssertionError(f"{finder.__name__} gathers no `found`: read it anew")


def _steps_called(finder: Callable, module: ModuleType) -> Iterator[str]:
    """The module's own functions ``finder`` calls by name, but for the walks."""
    own = set(_functions(module, ""))
    for node in ast.walk(ast.parse(inspect.getsource(finder))):
        called = node.func if isinstance(node, ast.Call) else None
        if isinstance(called, ast.Name) and called.id in own - WALKS:
            yield called.id


def older_fixes() -> set[str]:
    """The place of every older fix of phase's reading the code can list."""
    tables: tuple[tuple[ModuleType, str, Iterable[str]], ...] = (
        (recovery, "ALLOWLIST", recovery.ALLOWLIST),
        (dropped_clauses, "SYNTHESIS_ARMS", dict(dropped_clauses.SYNTHESIS_ARMS)),
        (
            field_corrections,
            "APPLIED_ABILITY_ARMS",
            dict(field_corrections.APPLIED_ABILITY_ARMS),
        ),
        (tree_synthesis, "_ARMS", dict(tree_synthesis._ARMS)),
        (branches, "BRANCH_MISREADS", (r.card for r in branches.BRANCH_MISREADS)),
        (
            bridge_ledger,
            "BRIDGES",
            (
                name
                for name, row in bridge_ledger.BRIDGES.items()
                if not row.todo.startswith(OURS_ALONE)
            ),
        ),
    )
    functions: tuple[tuple[ModuleType, Iterable[str]], ...] = (
        (
            misparsed_shapes,
            _shapes_looked_for(
                misparsed_shapes.correct_misparsed_shapes, misparsed_shapes
            ),
        ),
        (
            parked_sentences,
            _steps_called(parked_sentences.correct_parked_sentences, parked_sentences),
        ),
        (
            overlay_corrections,
            _functions(overlay_corrections, "_arm_"),
        ),
        (recovery, _functions(recovery, "mark_", "_with_body_keywords")),
        (dropped_keywords, _functions(dropped_keywords, "restore_")),
        (dropped_conditions, _functions(dropped_conditions, "dropped_")),
    )
    places = {
        _place(module, table, key) for module, table, keys in tables for key in keys
    }
    places |= {_place(module, name) for module, names in functions for name in names}
    return places - set(NOT_PHASES)


def _stands(place: str) -> bool:
    """Whether ``file:function`` (or ``file:TABLE[key]``) is in the code."""
    file, _, name = place.partition(":")
    name, _, key = name.partition("[")
    path = file.removesuffix(".py").removesuffix("/__init__").replace("/", ".")
    try:
        module = import_module(f"mtg_utils.{path}")
    except ImportError:
        return False
    if not key:
        return hasattr(module, name)
    table = getattr(module, name, ())
    keys = table if isinstance(table, dict) else [_key(row) for row in table]
    return key.removesuffix("]") in keys


def _key(row: object) -> object:
    return row[0] if isinstance(row, tuple) else getattr(row, "card", None)


def snapshot_records() -> list[dict]:
    """Phase's records of the cards the committed snapshot holds: the tests see no card
    outside it (a run over every printed card is the proof kit's, before a merge)."""
    cards = _snapshot()["cards"].values()
    return [record for card in cards for record in card["phase_records"]]


def changed_cards(records: Iterable[dict]) -> set[str]:
    """The cards of ``records`` our parser changes, on the way every card's record
    takes."""
    changed: set[str] = set()
    real = oracle.read_own_words

    def spied(rec: dict) -> dict:
        before = copy.deepcopy(rec)
        after = real(rec)
        if after != before:
            changed.add(card)
        return after

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(oracle, "read_own_words", spied)
        for record in records:
            card = str(record["name"])
            trees.corrected_record(record)
    return changed


def _names_in(node: ast.AST, tables: Mapping[str, ast.AST]) -> Iterator[str]:
    """The strings of ``node``, and of each module table it names."""
    for inner in ast.walk(node):
        if isinstance(inner, ast.Constant) and isinstance(inner.value, str):
            yield inner.value
        elif isinstance(inner, ast.Name) and inner.id in tables:
            yield from _names_in(tables[inner.id], {})


def canaries() -> Iterator[tuple[str, set[str]]]:
    """Each test marked ``retirement_canary``, a work-round of phase's that waits for
    phase, and the strings it names."""
    for path in sorted(Path(__file__).resolve().parents[1].rglob("test_*.py")):
        source = path.read_text(encoding="utf-8")
        if "retirement_canary" not in source or path.name == "test_shape_compat.py":
            continue
        module = ast.parse(source)
        tables = {
            target.id: step.value
            for step in module.body
            if isinstance(step, ast.Assign | ast.AnnAssign) and step.value
            for target in getattr(step, "targets", None) or [step.target]
            if isinstance(target, ast.Name)
        }
        for node in ast.walk(module):
            if isinstance(node, ast.FunctionDef) and any(
                "retirement_canary" in ast.unparse(mark) for mark in node.decorator_list
            ):
                yield node.name, set(_names_in(node, tables))


# ── what the list says ───────────────────────────────────────────────────────────


@lru_cache(maxsize=1)
def rows() -> tuple[Row, ...]:
    with LIST.open(encoding="utf-8", newline="") as file:
        return tuple(csv.DictReader(file, delimiter="\t", quoting=csv.QUOTE_NONE))


def _several(cell: str) -> list[str]:
    return [part for part in cell.split("; ") if part and part != "-"]


def _is_rule(row: Row) -> bool:
    return row["ours"].startswith(RULES)


def cards_no_row_names(listed: Iterable[Row], changed: Iterable[str]) -> list[str]:
    named = {card for row in listed if _is_rule(row) for card in _several(row["cards"])}
    return sorted(set(changed) - named)


def fixes_no_row_names(listed: Iterable[Row], fixes: Iterable[str]) -> list[str]:
    return sorted(set(fixes) - {p for row in listed for p in _several(row["ours"])})


def places_that_are_gone(listed: Iterable[Row]) -> list[tuple[str, str]]:
    """``(row, place)`` for each place a row names that is not in the code."""
    return [
        (row["id"], place)
        for row in listed
        for place in _several(row["ours"])
        if place != NO_RULE and not _stands(place)
    ]


# ── the tests ────────────────────────────────────────────────────────────────────


@pytest.fixture(scope="module")
def changed() -> set[str]:
    return changed_cards(snapshot_records())


def test_every_card_our_parser_changes_stands_in_the_list(changed):
    missing = cards_no_row_names(rows(), changed)
    assert not missing, (
        f"our parser changes {missing}: add to {LIST.name} the row of the sentence's "
        f"pattern, state `held`, or the card to the row that stands. {HOW}"
    )


def test_every_card_of_a_rule_is_one_our_parser_changes(changed):
    known = {str(record["name"]) for record in snapshot_records()}
    named = {card for row in rows() if _is_rule(row) for card in _several(row["cards"])}
    assert not named - known, "build-card-snapshot brings these into the snapshot"
    assert not named - changed, "our parser changes these no more: take them out"


# invariant: the rules read these cards already; naming them here is what keeps their
# records in the snapshot, where the tests above look
@pytest.mark.parametrize(
    "card", ["Harrowing Swarm", "Sarevok, Deathbringer", "The Knight of Land Drops"]
)
def test_a_card_no_other_test_reads_is_seen_too(card):
    assert changed_cards(test_phase_records(card)) == {card}


def test_every_place_a_row_names_is_in_the_code():
    gone = places_that_are_gone(rows())
    assert not gone, f"gone from the code: take these rows out of {LIST.name}: {gone}"
    assert not [place for place in NOT_PHASES if not _stands(place)]


def test_every_older_fix_has_its_row():
    missing = fixes_no_row_names(rows(), older_fixes())
    assert not missing, (
        f"no row in {LIST.name} for {missing}: read phase's own record of the cards. "
        f"Where it lacks the fact, add a row with state `to write up`, the wording it "
        f"reads and its place under `ours`; where it holds the fact, the place goes "
        f"into NOT_PHASES with the reason. {HOW}"
    )


def test_every_canary_has_a_card_in_the_list():
    held = {str(record["name"]) for record in snapshot_records()}
    held |= set(_snapshot()["cards"])
    listed = "\n".join("\t".join(row.values()) for row in rows())
    missing = [
        (name, sorted(said & held))
        for name, said in canaries()
        if name not in CANARIES_OF_OUR_OWN
        and not any(card in listed for card in said & held)
    ]
    assert not missing, (
        f"these canaries wait for phase, and no row of {LIST.name} names a card of "
        f"theirs: {missing}. {HOW}"
    )
    assert set(CANARIES_OF_OUR_OWN) <= {name for name, _ in canaries()}


def test_every_draft_and_every_filed_issue_is_in_a_row():
    named = {text for row in rows() for text in _several(row["text"])}
    drafts = {path.name for path in LIST.parent.glob("[0-9]*.md")}
    issues = {
        f"#{issue}"
        for path in (LIST.parent / "filed").glob("*.md")
        for issue in re.findall(r"FILED .*?/issues/(\d+)", path.read_text("utf-8"))[:1]
    }
    assert len(issues) == len(list((LIST.parent / "filed").glob("*.md")))
    assert not (drafts | issues) - named, f"name each in the `text` of a row. {HOW}"
    gone = {text for text in named if text.endswith(".md")} - drafts
    assert not gone, "no draft of this name stands in the folder"


def test_every_row_is_whole():
    assert tuple(rows()[0]) == COLUMNS
    assert not [k for k, n in Counter(row["id"] for row in rows()).items() if n > 1]
    for row in rows():
        assert None not in row, row["id"]
        assert None not in row.values(), row["id"]
        assert all(row.values()), f"{row['id']} has an empty cell. {HOW}"
        assert row["state"] in STATES, f"{row['id']}: a state is one of {STATES}"
        looked_up = _is_rule(row) or row["ours"] == NO_RULE or row["to_add"] != "-"
        if looked_up:
            assert row["to_add"].startswith(FORMS), f"{row['id']}: `to_add`. {HOW}"
        if row["state"] == "sent":
            assert row["text"].startswith("#"), f"{row['id']}: `text` is its issue"


def test_the_readme_says_how_many_rows_name_no_form():
    unnamed = sum(r["state"] == "to write up" and r["to_add"] == "-" for r in rows())
    said = re.search(
        r"(\d+) of the rows `to write up` name no form",
        " ".join(LIST.with_name("README.md").read_text("utf-8").split()),
    )
    assert said, "the README says how many rows to write up name no form"
    assert int(said[1]) == unnamed, f"the README must say {unnamed}"


def test_a_rule_nobody_listed_turns_it_red(monkeypatch):
    real = oracle.read_own_words

    def with_a_made_up_rule(rec: dict) -> dict:
        read = real(rec)
        return read | {"made_up": True} if rec["name"] == "Llanowar Elves" else read

    records = [r for r in snapshot_records() if r["name"] == "Llanowar Elves"]
    assert records
    assert not cards_no_row_names(rows(), changed_cards(records))
    monkeypatch.setattr(oracle, "read_own_words", with_a_made_up_rule)
    assert cards_no_row_names(rows(), changed_cards(records)) == ["Llanowar Elves"]


def test_a_fix_nobody_listed_turns_it_red(monkeypatch):
    row = next(iter(bridge_ledger.BRIDGES.values()))
    monkeypatch.setitem(bridge_ledger.BRIDGES, "made_up", row)
    arms = (*tree_synthesis._ARMS, ("made_up", _made_up))
    monkeypatch.setattr(tree_synthesis, "_ARMS", arms)
    monkeypatch.setattr(_made_up, "__module__", parked_sentences.__name__)
    # a step under a name of no known beginning, seen because the entry calls it
    monkeypatch.setattr(parked_sentences, "_mend_made_up", _made_up, raising=False)
    monkeypatch.setattr(parked_sentences, "correct_parked_sentences", _calls_it)
    assert fixes_no_row_names(rows(), older_fixes()) == [
        "_analysis/bridge_ledger.py:BRIDGES[made_up]",
        "_analysis/tree_synthesis/_registry.py:_ARMS[made_up]",
        "_card_ir/parked_sentences.py:_mend_made_up",
    ]


def test_a_row_whose_fix_is_gone_turns_it_red(monkeypatch):
    monkeypatch.delitem(recovery.ALLOWLIST, "scry")
    arms = tuple(arm for arm in tree_synthesis._ARMS if arm[0] != "connive_makers")
    monkeypatch.setattr(tree_synthesis, "_ARMS", arms)
    assert sorted(places_that_are_gone(rows())) == [
        (
            "then-a-creature-connives",
            "_analysis/tree_synthesis/_registry.py:_ARMS[connive_makers]",
        ),
        ("token-scry", "_card_ir/recovery.py:ALLOWLIST[scry]"),
    ]


def _calls_it(rec: dict) -> None:
    """Stands in for the entry of the parked sentences, calling the new step."""
    _mend_made_up(rec)  # noqa: F821


def _made_up() -> None:
    """Stands in for a fix somebody wrote and listed nowhere."""
