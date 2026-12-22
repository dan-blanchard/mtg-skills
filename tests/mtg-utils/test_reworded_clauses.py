"""``_card_ir.reworded_clauses``: an ability phase parks a clause of, as phase reads it
once the clause is said in its words. The canary fails for a card phase reads itself."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from importlib.resources import files

import pytest

from mtg_utils._analysis.links.impact import BRAWL, LIMITED, Board
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir import reworded_clauses as rc
from mtg_utils._card_ir.trees import _committed_schema, corrected_record, drifted_faces
from mtg_utils._phase import PHASE_TAG
from mtg_utils.testkit import test_card, test_card_ir, test_phase_records, test_signals


def _held(name: str) -> list[tuple[dict, dict]]:
    """Each ability of ``name`` a row holds, as phase writes it, with its row."""
    return [
        (ability, row)
        for rec in test_phase_records(name)
        for field in rc.FIELDS
        for ability in rec.get(field) or ()
        if (row := rc.reworded_row(field, ability)) is not None
    ]


def _said(node: object) -> Iterator[str]:
    """Every description and mode text in a typed ability."""
    if isinstance(node, dict):
        if isinstance(node.get("description"), str):
            yield node["description"]
        yield from node.get("mode_descriptions") or ()
        for value in node.values():
            yield from _said(value)
    elif isinstance(node, list):
        for value in node:
            yield from _said(value)


def _figure(name: str, board: Board, family: str, part: str) -> float:
    test_card_ir(name)  # the trees, from the snapshot's own records
    return sum(
        f.value
        for fam in card_readout(test_card(name), board).families
        for f in fam.figures
        if fam.family == family and f.part == part
    )


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "count"),
    [
        ("Ballroom Brawlers", 1),
        ("Botanical Brawler", 1),
        ("Conduit of Storms", 2),
        ("Dancing Sword", 1),
        ("Discerning Financier", 1),
        ("Flotsam", 1),
        ("Genku, Future Shaper", 1),
        ("Glimpse the Impossible", 1),
        ("Invasion of New Capenna", 1),
        ("Inventive Wingsmith", 1),
        ("Lord Skitter's Blessing", 1),
        ("Old Man Willow", 1),
        ("Outlaw Stitcher", 1),
        ("Repulsive Mutation", 1),
        ("Requiem Monolith", 1),
        ("Rescue from the Underworld", 1),
        ("Smoky Lounge", 1),
        ("Squee, Dubious Monarch", 1),
        ("The Legend of Yangchen", 1),
        ("Trail of Mystery", 1),
        ("Volshe Tideturner", 1),
        ("Éowyn, Lady of Rohan", 1),
        ("Aether Refinery", 1),
        ("Chandra, Bold Pyromancer", 1),
        ("Chandra, Flame's Fury", 1),
        ("Daxos the Returned", 1),
        ("Emrakul, the World Anew", 1),
        ("Gideon of the Trials", 1),
        ("Monstrous War-Leech", 1),
        ("Pia Nalaar, Chief Mechanic", 1),
        ("Rampaging Aetherhood", 1),
        ("Rise and Shine", 1),
        ("Shaile, Dean of Radiance", 1),
        ("Shatterskull Charger", 1),
        ("Shivan Sand-Mage", 1),
        ("Simian Sling", 1),
        ("Smoldering Stagecoach", 1),
        ("Territorial Aetherkite", 1),
        ("The Lord of Pain", 1),
        ("Tormentor's Helm", 1),
        ("Unstable Experiment", 1),
        ("Urborg Lhurgoyf", 1),
        ("Ursine Monstrosity", 1),
        ("Venerable Warsinger", 1),
    ],
)
def test_reworded_canary(name, count):
    """phase still parks the clause: the key finds the ability as phase writes it."""
    held = _held(name)
    assert len(held) == count, (
        f"reworded_clauses {name}: RETIRE-READY or CHANGED. phase no longer parks "
        "this clause as the row holds it. Where phase reads the card's own words, "
        "delete its entry from say.json; else make the table again "
        "(tools/box/reworded_rows.py)."
    )
    for ability, row in held:
        assert list(rc.parked_clauses(ability)) == row["parked"]
        assert not list(rc.parked_clauses(row["typed"]))


def test_the_table_is_the_pinned_parsers():
    """The typed nodes are one parser's: at a pin bump the table is made again."""
    raw = files("mtg_utils").joinpath("data/reworded_clauses.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "7064390687887eb2f32910a6e512481162c8d023b9637e82a8764452adaffab4"
    )
    assert json.loads(raw)["phase"] == PHASE_TAG, (
        "reworded_clauses.json was written by another phase build: set TAG in "
        "tools/box/reworded_rows.py and run it (docs/phase-pin-bump.md)."
    )


#: The canary's own cards (the snapshot's scan reads them there).
CARDS = next(
    m.args[1] for m in test_reworded_canary.pytestmark if m.name == "parametrize"
)


def test_every_row_has_its_canary():
    held = [row["said"] for name, _ in CARDS for _, row in _held(name)]
    assert sorted(held) == sorted(row["said"] for row in rc.reworded_rows())


@pytest.mark.parametrize(("name", "_count"), CARDS)
def test_the_typed_ability_stands_under_the_printed_words(name, _count):
    """The parked ability is gone, its words stay, ours are nowhere, and the record
    loads against the mirror schema."""
    for rec in test_phase_records(name):
        before = json.dumps(rec)
        after = rc.correct_reworded_clauses(rec)
        assert json.dumps(rec) == before  # the input is untouched
        for field in rc.FIELDS:
            for ability in rec.get(field) or ():
                row = rc.reworded_row(field, ability)
                if row is None:
                    assert ability in after[field]
                    continue
                assert ability not in after[field]
                for node in row["typed"].get(field, ()):
                    assert node in after[field]
                    assert node["description"] == ability["description"]
                printed = json.dumps(ability, ensure_ascii=False)
                assert all(
                    s in ability["description"]
                    or json.dumps(s, ensure_ascii=False) in printed
                    for s in _said(row["typed"])
                )
    assert drifted_faces(test_phase_records(name), _committed_schema()) == ()


def test_the_key_is_equality():
    """One word off in the ability, or another clause parked in it, and no row holds
    it; the card's name is no part of the key."""
    (ability, row), *_ = _held("Repulsive Mutation")
    field = row["field"]
    assert rc.reworded_row(field, ability) is row
    off = {**ability, "description": ability["description"].replace("greatest", "")}
    assert rc.reworded_row(field, off) is None
    parked = json.loads(json.dumps(ability).replace("greatest", "least"))
    parked["description"] = ability["description"]
    assert rc.reworded_row(field, parked) is None
    assert rc.reworded_row("triggers", ability) is None
    named = {"name": "Fictional Mutation", "abilities": [ability]}
    typed = rc.correct_reworded_clauses(named)["abilities"]
    assert typed == row["typed"]["abilities"]


# invariant: a parked clause no row holds is left as phase writes it
@pytest.mark.parametrize("name", ["Krydle of Baldur's Gate", "Hold for Ransom"])
def test_no_row_no_change(name):
    for rec in test_phase_records(name):
        assert rc.correct_reworded_clauses(rec) is rec


def test_what_the_words_add_elsewhere():
    """Squee's permission is escape: a keyword, and no ability is left of the line."""
    (rec,) = [r for r in test_phase_records("Squee, Dubious Monarch") if r["triggers"]]
    out = corrected_record(rec)
    (escape,) = [k for k in out["keywords"] if isinstance(k, dict) and "Escape" in k]
    assert '"count": 4' in json.dumps(escape)
    assert len(out["abilities"]) == len(rec["abilities"]) - 1


@pytest.mark.parametrize(
    ("name", "board", "family", "part", "low", "high"),
    [
        # words the shared patterns added: a sweep of one player's creatures
        # her -7 is an ultimate, seldom used (the reading is mostly her -3)
        ("Chandra, Bold Pyromancer", LIMITED, "removal", "theirs", 0.45, 0.60),
        # one card drawn by a target player, then a creature connives
        ("Unstable Experiment", LIMITED, "card draw", "yours", 0.80, 1.05),
        # an equipped attacker's own damage to the defending player, once a block
        ("Simian Sling", LIMITED, "life", "theirs", 0.22, 0.35),
        # a counterspell at its board's own rate: Spell Rupture reads 0.492 and 0.476
        ("Repulsive Mutation", LIMITED, "counterspells", "measured", 0.44, 0.53),
        ("Repulsive Mutation", BRAWL, "counterspells", "measured", 0.42, 0.52),
        # one Spawn a cast of a three-mana sorcery (cast 0.76 times a copy seen)
        ("Glimpse the Impossible", LIMITED, "tokens", "yours", 0.68, 0.85),
        ("Glimpse the Impossible", BRAWL, "tokens", "yours", 0.52, 0.67),
        # a conditional trigger reads one use (Colossal Majesty 0.40); the card's own
        # condition would give about 1.5, so LOW
        ("Lord Skitter's Blessing", LIMITED, "card draw", "yours", 0.33, 0.50),
        ("Lord Skitter's Blessing", BRAWL, "card draw", "yours", 0.30, 0.47),
        # a creature given up, as a price, on about half the copies seen
        ("Old Man Willow", LIMITED, "removal", "yours: paid", 0.39, 0.60),
        # one damage drawn for in the artifact's life
        ("Requiem Monolith", LIMITED, "card draw", "yours", 0.60, 0.95),
        # Vodalian Arcanist's restricted mana reads 0.19; the free one 0.81
        ("Volshe Tideturner", LIMITED, "mana", "had a use", 0.05, 0.25),
    ],
)
def test_the_families_read_the_typed_ability(name, board, family, part, low, high):
    assert low < _figure(name, board, family, part) < high


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("Repulsive Mutation", "counter_control"),
        ("Requiem Monolith", "card_draw_engine"),
        ("Glimpse the Impossible", "mass_token_makers"),
    ],
)
def test_the_lanes_read_the_typed_ability(name, key):
    assert key in {s.key for s in test_signals(name)}


@pytest.mark.parametrize(
    "name", ["Chandra, Bold Pyromancer", "Chandra, Flame's Fury", "The Fall of Kroog"]
)
def test_a_one_player_sweep_takes_nothing_of_yours(name):
    """One player's creatures: theirs, and yours only if aimed at your own."""
    assert _figure(name, LIMITED, "removal", "yours") == 0.0
    assert _figure(name, LIMITED, "removal", "theirs") > 0.0


# invariant: the words that would type it lose "If X is 1", so it stays parked
def test_a_wording_that_loses_its_condition_has_no_row():
    assert not _held("Multiple Choice")


def test_a_return_only_the_unkicked_cast_makes_is_unsized():
    name = "Shatterskull Charger"
    (_, row), *_ = _held(name)
    (trigger,) = row["typed"]["triggers"]
    assert trigger["execute"]["effect"]["target"] == {"type": "SelfRef"}
    assert _figure(name, LIMITED, "removal", "yours") == 0.0
    words = [
        word
        for fam in card_readout(test_card(name), LIMITED).families
        for word in fam.left
    ]
    assert any("how often it is kicked is not read" in word for word in words)
