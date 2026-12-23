"""``_card_ir.reworded_clauses``: an ability phase parks a clause of, as phase reads it
once the clause is said in its words. The canary fails for a card phase reads itself."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from importlib.resources import files
from types import SimpleNamespace

import pytest

from mtg_utils._analysis.links.families import card_row
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, Board
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir import dropped_conditions as dc
from mtg_utils._card_ir import reworded_clauses as rc
from mtg_utils._card_ir.trees import (
    _committed_schema,
    corrected_record,
    drifted_faces,
    trees_for,
)
from mtg_utils._phase import PHASE_TAG
from mtg_utils.testkit import test_card, test_card_ir, test_phase_records, test_signals


def _held(name: str) -> list[tuple[dict, dict]]:
    """Each ability of ``name`` a row holds, as phase writes it, with its row."""
    return [
        (ability, row)
        for rec in test_phase_records(name)
        for field in rc.FIELDS
        for ability in rec.get(field) or ()
        if (row := rc.reworded_row(field, ability, (rec["name"],))) is not None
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
        ("Oblivious Bookworm", 1),
        ("Smoky Lounge", 1),
        ("Invasion of New Capenna", 1),
        ("Flotsam", 1),
        ("Abstruse Appropriation", 1),
        ("Aegar, the Freezing Flame", 1),
        ("Aether Refinery", 1),
        ("Anzrag's Rampage", 1),
        ("Arwen, Mortal Queen", 1),
        ("Ashiok, Wicked Manipulator", 1),
        ("Ballroom Brawlers", 1),
        ("Botanical Brawler", 1),
        ("Calamity, Galloping Inferno", 1),
        ("Chandra, Bold Pyromancer", 1),
        ("Chandra, Flame's Fury", 1),
        ("Conduit of Storms", 2),
        ("Coram, the Undertaker", 1),
        ("Dancing Sword", 1),
        ("Daxos the Returned", 1),
        ("Delina, Wild Mage", 1),
        ("Discerning Financier", 1),
        ("Emrakul, the World Anew", 1),
        ("Ephara, God of the Polis", 1),
        ("Etched Host Doombringer", 1),
        ("Evolving Door", 1),
        ("Fall of Cair Andros", 1),
        ("Forge Anew", 1),
        ("Genku, Future Shaper", 1),
        ("Gideon of the Trials", 1),
        ("Glimpse the Impossible", 1),
        ("Havengul Lich", 1),
        ("Invasion of Arcavios // Invocation of the Founders", 1),
        ("Invasion of Tarkir // Defiant Thundermaw", 1),
        ("Inventive Wingsmith", 1),
        ("Iron Fist, Living Weapon", 1),
        ("Ivy, Gleeful Spellthief", 1),
        ("Kami of Jealous Thirst", 1),
        ("Kaya, Spirits' Justice", 1),
        ("Lord Skitter's Blessing", 1),
        ("Luxurious Locomotive", 1),
        ("Monstrous War-Leech", 1),
        ("Ms. Marvel, Kamala Khan", 1),
        ("Nadu, Winged Wisdom", 1),
        ("Narset Transcendent", 2),
        ("Nethergoyf", 1),
        ("Ninja Teen", 1),
        ("Nissa's Pilgrimage", 1),
        ("Nita, Forum Conciliator", 1),
        ("Niv-Mizzet Reborn", 1),
        ("Niv-Mizzet, Guildpact", 1),
        ("Ochre Jelly", 1),
        ("Officious Interrogation", 1),
        ("Old Man Willow", 1),
        ("One Ring to Rule Them All", 1),
        ("Outlaw Stitcher", 1),
        ("Outlaws' Merriment", 1),
        ("Pia Nalaar, Chief Mechanic", 1),
        ("Rampaging Aetherhood", 1),
        ("Rampaging Geoderm", 1),
        ("Repulsive Mutation", 1),
        ("Requiem Monolith", 1),
        ("Rescue from the Underworld", 1),
        ("Rise and Shine", 1),
        ("Rogue Class", 1),
        ("Rogues' Gallery", 1),
        ("Sage's Reverie", 1),
        ("Saruman of Many Colors", 1),
        ("Serra Paragon", 1),
        ("Shaile, Dean of Radiance", 1),
        ("Shanna, Purifying Blade", 1),
        ("Shatterskull Charger", 1),
        ("Shivan Sand-Mage", 1),
        ("Simian Sling", 1),
        ("Smoldering Stagecoach", 1),
        ("Sorcerer Class", 1),
        ("Sphinx's Tutelage", 1),
        ("Squee, Dubious Monarch", 1),
        ("Tangled Colony", 1),
        ("Territorial Aetherkite", 1),
        ("The Legend of Yangchen", 1),
        ("The Lord of Pain", 1),
        ("Thran Portal", 1),
        ("Titania, Rugged Rumbler", 1),
        ("Tom, Bert, and William", 1),
        ("Tormentor's Helm", 1),
        ("Trail of Mystery", 1),
        ("Unstable Experiment", 1),
        ("Urborg Lhurgoyf", 1),
        ("Ursine Monstrosity", 1),
        ("Venerable Warsinger", 1),
        ("Volshe Tideturner", 1),
        ("Zero Point Ballad", 1),
        ("Éowyn, Lady of Rohan", 1),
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
        "8e7a58d333cc7af52de91b89684723595cd223a07fce1dd2e6fea8118756b8fe"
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
        after = rc.correct_reworded_clauses(rec, near=True)
        assert json.dumps(rec) == before  # the input is untouched
        for field in rc.FIELDS:
            for ability in rec.get(field) or ():
                row = rc.reworded_row(field, ability, (rec["name"],))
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
    assert rc.reworded_row(field, ability, (row["card"],)) is row
    off = {**ability, "description": ability["description"].replace("greatest", "")}
    assert rc.reworded_row(field, off, ()) is None
    parked = json.loads(json.dumps(ability).replace("greatest", "least"))
    parked["description"] = ability["description"]
    assert rc.reworded_row(field, parked, ()) is None
    assert rc.reworded_row("triggers", ability, ()) is None
    named = {"name": "Fictional Mutation", "abilities": [ability]}
    typed = rc.correct_reworded_clauses(named)["abilities"]
    assert typed == row["typed"]["abilities"]


# invariant: a parked clause no row holds is left as phase writes it
@pytest.mark.parametrize("name", ["Krydle of Baldur's Gate", "Hold for Ransom"])
def test_no_row_no_change(name):
    for rec in test_phase_records(name):
        assert rc.correct_reworded_clauses(rec) is rec


def test_what_the_words_add_elsewhere():
    """Squee's permission is read as escape: a keyword, and no ability is left of the
    line; to the lanes it stays the permission it is (CR 702.138b)."""
    (rec,) = [r for r in test_phase_records("Squee, Dubious Monarch") if r["triggers"]]
    assert len(corrected_record(rec)["abilities"]) == len(rec["abilities"])
    out = corrected_record(rec, near=True)
    (escape,) = [k for k in out["keywords"] if isinstance(k, dict) and "Escape" in k]
    assert '"count": 4' in json.dumps(escape)
    assert len(out["abilities"]) == len(rec["abilities"]) - 1


@pytest.mark.parametrize(
    ("name", "board", "family", "part", "low", "high"),
    [
        # one of three tokens each upkeep: 0.62 cast times about 2.5 upkeeps
        ("Outlaws' Merriment", LIMITED, "tokens", "yours", 1.20, 1.95),
        ("Outlaws' Merriment", BRAWL, "tokens", "yours", 1.05, 1.70),
        # the random Rogue's one damage: one upkeep in three of its 1.57 tokens, .95
        # delivered
        ("Outlaws' Merriment", LIMITED, "life", "aimed", 0.45, 0.55),
        ("Outlaws' Merriment", BRAWL, "life", "aimed", 0.39, 0.48),
        # one use (its own counter is the price): four counters at 0.43 uses
        ("Arwen, Mortal Queen", LIMITED, "boosts", "counters placed", 1.40, 2.10),
        # one card a turn it watches, a conditional trigger's one use
        ("Ms. Marvel, Kamala Khan", LIMITED, "card draw", "yours", 0.13, 0.18),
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
        # a creature given up, as a price, when its -2/-2 kills (.17 a copy seen)
        ("Old Man Willow", LIMITED, "removal", "yours: paid", 0.12, 0.18),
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


def test_a_limit_and_a_condition_are_phases_own():
    """Nadu's trigger works twice a turn, and the Kami's ability is cheaper after three
    draws, each in the type phase gives the words where it reads them."""
    (nadu,) = _held("Nadu, Winged Wisdom")
    assert '"max": 2, "type": "MaxTimesPerTurn"' in json.dumps(
        nadu[1]["typed"], sort_keys=True
    )
    (kami,) = _held("Kami of Jealous Thirst")
    cut = kami[1]["typed"]["abilities"][0]["cost_reduction"]
    assert cut["amount_per"] == 5
    assert cut["condition"]["lhs"]["qty"]["type"] == "CardsDrawnThisTurn"
    assert cut["condition"]["rhs"]["value"] == 3


# invariant: a rewording says what the card says or is not made
def test_a_lock_a_counter_lifts_is_not_said_as_a_full_one():
    """Bewitching Leechcraft's creature untaps for a +1/+1 counter: no row says it
    "doesn't untap", and its line stays parked."""
    assert not _held("Bewitching Leechcraft")
    units = card_row(test_card("Bewitching Leechcraft"), LIMITED)["units"]
    assert any(u["parked"] for u in units)


@pytest.mark.parametrize("name", ["Gríma Wormtongue", "Lethal Throwdown"])
def test_a_condition_a_row_puts_back_is_no_longer_dropped(name):
    """Phase warns that it dropped the "if"; the row holds it again."""
    (rec,) = test_phase_records(name)
    assert rc.mended_words(rec)
    units = card_row(test_card(name), LIMITED)["units"]
    assert not any(u["conditions"] for u in units)


def _dropped(name: str) -> set[int]:
    test_card_ir(name)  # the trees, from the snapshot's own records
    card = test_card(name)
    return {
        index
        for tree in trees_for(card)
        for index in dc.dropped_condition_units(card, tree, ())
    }


@pytest.mark.parametrize("name", ["Gríma Wormtongue", "Lethal Throwdown"])
def test_a_row_held_ability_has_no_dropped_condition(name):
    assert not _dropped(name)


def test_a_row_silences_the_warning_of_its_own_ability_alone(monkeypatch):
    """A made record: one ability a row holds and one none does, a warning on each.
    No card of the pool has a warning beside its held ability."""
    ((held, _),) = _held("Lethal Throwdown")
    other = "Draw a card if the moon is full."
    guards = ("the modified creature was sacrificed", "the moon is full")
    record = {
        "name": "Made Up Card",
        "abilities": [held, {"description": other}],
        "parse_warnings": [
            {"gap": {"kind": "unparsed_condition", "guard": g}} for g in guards
        ],
    }
    monkeypatch.setattr(dc, "phase_records_for", lambda _: [record])
    units = [
        SimpleNamespace(origin="ability", node=SimpleNamespace(description=words))
        for words in (held["description"], other)
    ]
    tree = SimpleNamespace(name="Made Up Card", units=units)
    assert dc.dropped_condition_units({}, tree, ()) == {1}
