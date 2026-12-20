"""Plan value, the casts (``links/plan_value.py``; ADR-0073's amendment "the payoff
waits: casts", the owner's decisions 103 to 106): a payoff's plan value is the deck's
casts that set its wait off less the average deck's, at its own number's worth a
firing (netted: negative in a deck with fewer matching spells, decision 104); a
supplier's is what its cast adds to the deck's waits. Real cards, the public entry,
real boards, each figure inside a two-sided range around the hand value of the work
order (``impact/wait-casts/hand_values.py``)."""

from __future__ import annotations

import ast
import inspect

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import plan_value as pv
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card

#: A 40-card limited deck of sixteen instants (the hand values' SPELLS).
SPELLS = (
    ("Guttersnipe", 1),
    ("Beast Whisperer", 1),
    ("Lightning Bolt", 7),
    ("Opt", 6),
    ("Shock", 3),
    ("Grizzly Bears", 5),
    ("Mountain", 17),
)
#: A 40-card limited deck of twenty-one creature spells and one instant (CREATS).
CREATS = (
    ("Guttersnipe", 1),
    ("Beast Whisperer", 1),
    ("Lightning Bolt", 1),
    ("Grizzly Bears", 15),
    ("Llanowar Elves", 5),
    ("Forest", 17),
)
#: A Brawl deck: Guttersnipe and 99 others, four of them spells.
BRAWL_99 = (
    ("Guttersnipe", 1),
    ("Lightning Bolt", 1),
    ("Opt", 1),
    ("Shock", 1),
    ("Grizzly Bears", 1),
    ("Mountain", 95),
)


def _deck(spec: tuple[tuple[str, int], ...]) -> list[dict]:
    return [test_card(name) for name, copies in spec for _ in range(copies)]


def _part(name, spec, family, board=LIMITED, commanders=()) -> float:
    got = pv.plan_value(test_card(name), _deck(spec), board, commanders=commanders)
    (value,) = [p.value for p in got.parts if p.family == family]
    return value


@pytest.mark.parametrize(
    ("name", "spec", "family", "low", "high"),
    [
        # hand 3.011403 (own 1.5907 life / 0.55606 average firings x (1.60873 - 0.55606));
        # unnetted 4.60 and the reach read twice are outside
        ("Guttersnipe", SPELLS, "life", 2.95, 3.07),
        # hand -1.303103: one instant in the deck, below the average (decision 104)
        ("Guttersnipe", CREATS, "life", -1.33, -1.28),
        # hand 0.068708 (own 0.48188 cards / 1.21463 x (1.38781 - 1.21463))
        ("Beast Whisperer", CREATS, "draw", 0.066, 0.071),
        # hand -0.317791
        ("Beast Whisperer", SPELLS, "draw", -0.325, -0.311),
        # hand 0.287634: a supplier, seen 0.42 x 2.8607 life a firing x 0.23938
        ("Lightning Bolt", SPELLS, "life", 0.282, 0.293),
        # hand 0.026529
        ("Grizzly Bears", CREATS, "draw", 0.0260, 0.0271),
    ],
)
def test_the_plan_value_against_the_hand_value(name, spec, family, low, high):
    assert low < _part(name, spec, family) < high


def test_another_copy_of_the_payoff_feeds_it():
    """Two Beast Whisperers: each copy's cast sets the other's wait off (CR 113.6
    keeps only a copy's OWN cast from its own trigger). Hand 0.120552 a copy
    (impact/wait-casts/hand_values_two_copies.py: own 0.481881 cards / 1.214625 x
    [(FD - 1.214625) + seen x the other copy's weighted casts]); counting no other
    copy, the old reading, gives 0.042179."""
    spec = (
        ("Guttersnipe", 1),
        ("Beast Whisperer", 2),
        ("Lightning Bolt", 1),
        ("Grizzly Bears", 14),
        ("Llanowar Elves", 5),
        ("Forest", 17),
    )
    assert 0.1195 < _part("Beast Whisperer", spec, "draw") < 0.1216


def test_a_supplier_reads_the_same_in_either_deck():
    """A supplier's part is linear in its own casts: Lightning Bolt feeds
    Guttersnipe alike in both decks (hand 0.287634)."""
    assert _part("Lightning Bolt", CREATS, "life") == pytest.approx(
        _part("Lightning Bolt", SPELLS, "life")
    )


def test_a_commander_is_seen_every_game_and_out_on_curve():
    """Guttersnipe the commander: Lightning Bolt's part reads seen 1 and the
    on-curve presence (hand 0.871357); of the 99, seen 0.148738 (hand 0.073226)."""
    commander = _part(
        "Lightning Bolt", BRAWL_99, "life", BRAWL, commanders=("Guttersnipe",)
    )
    assert 0.854 < commander < 0.889
    assert 0.0717 < _part("Lightning Bolt", BRAWL_99, "life", BRAWL) < 0.0747


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Esper Sentinel", pv.THEIRS_CAST),
        ("Aether Barrier", pv.ANY_CAST),
        ("Aragorn, the Uniter", pv.KIND_UNREAD),  # "a white spell": no own kind row
        ("Baral and Kari Zev", pv.LIMIT_UNREAD),  # "your first ... each turn"
        ("Kozilek's Return", pv.ZONE_UNREAD),  # works from the graveyard
    ],
)
def test_an_unsized_wait_reads_nothing_with_its_word(name, word):
    got = pv.plan_value(test_card(name), _deck(SPELLS), LIMITED)
    assert word in got.left


def test_a_land_has_no_plan_value():
    assert pv.plan_value(test_card("Mountain"), _deck(SPELLS), LIMITED) == pv.Planned()


def test_the_readout_carries_the_plan_value():
    """``deck_values`` with the deck's copies: Guttersnipe's plan part beside its
    unit (hand 3.011403); without them, no plan is read."""
    deck = _deck(SPELLS)
    names = list(dict.fromkeys(c["name"] for c in deck))
    records = [test_card(name) for name in names]
    block = vr.deck_values(records, "limited", plan_deck=deck)
    (snipe,) = [c for c in block["cards"] if c["name"] == "Guttersnipe"]
    (life,) = [p for p in snipe["plan"]["casts"]["parts"] if p["family"] == "life"]
    assert 2.95 < life["value"] < 3.07
    assert life["unit"] == "life points"
    assert "| plan |" in block["markdown"]
    plain = vr.deck_values(records, "limited")
    assert all("plan" not in c for c in plain["cards"])


def test_the_code_holds_no_number_of_its_own():
    tree = ast.parse(inspect.getsource(pv))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


# ── the deaths (ADR-0073's amendment "the payoff waits: deaths") ──────────────────
#: A 40-card limited deck of nineteen creatures, a sacrifice outlet and a creature
#: that sacrifices itself among them (the hand values' POS).
DEATHS_POS = (
    ("Zulaport Cutthroat", 1),
    ("Smothering Abomination", 1),
    ("Viscera Seer", 1),
    ("Sakura-Tribe Elder", 1),
    ("Grizzly Bears", 15),
    ("Murder", 4),
    ("Swamp", 17),
)
#: A 40-card limited deck of six creatures and seventeen instants (NEG).
DEATHS_NEG = (
    ("Zulaport Cutthroat", 1),
    ("Smothering Abomination", 1),
    ("Grizzly Bears", 4),
    ("Murder", 6),
    ("Opt", 6),
    ("Lightning Bolt", 5),
    ("Swamp", 17),
)
#: A Brawl deck: Zulaport Cutthroat, a sacrifice outlet, two creatures, 96 Swamps.
DEATHS_BRAWL = (
    ("Zulaport Cutthroat", 1),
    ("Viscera Seer", 1),
    ("Sakura-Tribe Elder", 1),
    ("Grizzly Bears", 1),
    ("Swamp", 96),
)


def _death_part(name, spec, family, board=LIMITED, commanders=()) -> float:
    got = pv.plan_value(
        test_card(name),
        _deck(spec),
        board,
        commanders=commanders,
        events=pv.DEATH_EVENTS,
    )
    (value,) = [p.value for p in got.parts if p.family == family]
    return value


@pytest.mark.parametrize(
    ("name", "spec", "family", "low", "high"),
    [
        # hand 1.797359 (own 1.721029 life / 0.905805 average deaths x (FD 1.851783
        # - 0.905805)); unnetted 3.52 is outside
        ("Zulaport Cutthroat", DEATHS_POS, "life", 1.76, 1.84),
        # hand -0.572556: six creatures, the deaths anyway scaled down (decision 104);
        # unscaled +0.345 is outside
        ("Zulaport Cutthroat", DEATHS_NEG, "life", -0.59, -0.555),
        # hand 0.321744 (own 0.749113 cards / 0.962613 x (1.376056 - 0.962613)): its
        # own upkeep sacrifice 1.173062 and the outlet's and the Elder's
        ("Smothering Abomination", DEATHS_POS, "draw", 0.314, 0.329),
        # hand 0.163773: its own sacrifice alone, above the stated event rate
        ("Smothering Abomination", DEATHS_NEG, "draw", 0.159, 0.168),
        # hand 0.445845: a sacrifice outlet's deaths (1.159716 a seen copy) and its
        # creature cast, at Zulaport's worth a death
        ("Viscera Seer", DEATHS_POS, "life", 0.435, 0.457),
        # hand 0.085034
        ("Viscera Seer", DEATHS_POS, "draw", 0.083, 0.087),
        # hand 0.385765: a creature that sacrifices itself (0.87129 a seen copy)
        ("Sakura-Tribe Elder", DEATHS_POS, "life", 0.376, 0.395),
        # hand 0.072938
        ("Sakura-Tribe Elder", DEATHS_POS, "draw", 0.071, 0.075),
    ],
)
def test_the_deaths_plan_value_against_the_hand_value(name, spec, family, low, high):
    assert low < _death_part(name, spec, family) < high


def test_a_kill_spell_aimed_at_your_own_supplies_no_death():
    """Murder can destroy a creature of yours, but its target is picked: it is read
    as aimed at the opponents' (``waits.feeds_death``), so it adds nothing to
    Zulaport Cutthroat's wait (counted, it would add 0.79 deaths a copy)."""
    got = pv.plan_value(
        test_card("Murder"), _deck(DEATHS_POS), LIMITED, events=pv.DEATH_EVENTS
    )
    assert got.parts == ()


def test_a_death_payoff_as_commander_is_seen_every_game_and_out_on_curve():
    """Zulaport Cutthroat the commander: Viscera Seer's life part reads it seen 1 and
    on curve (hand 1.552644); with no commander, all 100 seen alike (hand 0.135914)."""
    commander = _death_part(
        "Viscera Seer",
        DEATHS_BRAWL,
        "life",
        BRAWL,
        commanders=("Zulaport Cutthroat",),
    )
    assert 1.52 < commander < 1.59
    assert 0.133 < _death_part("Viscera Seer", DEATHS_BRAWL, "life", BRAWL) < 0.139


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Doomed Traveler", pv.OWN_DEATH),  # "When this creature dies"
        ("Yahenni, Undying Partisan", pv.THEIRS_DEATH),  # "an opponent controls"
        ("Blood Artist", pv.ANY_DEATH),  # "this or another creature dies"
        ("Savra, Queen of the Golgari", pv.DYING_UNREAD),  # "a black creature"
        ("Skullclamp", pv.CARRIER_DEATH),  # "equipped creature dies"
        # an Aura's "When enchanted creature dies": the carrier word, not the
        # any-player word the whose check used to give it first
        ("Casting of Bones", pv.CARRIER_DEATH),
        # "Whenever one or more creatures you control die": one firing a group
        ("Scavenger's Talent", pv.BATCHED_DEATH),
        # "Whenever a player sacrifices a permanent": permanents, not creatures
        ("Mayhem Devil", pv.ANY_SACRIFICE),
    ],
)
def test_an_unsized_death_wait_reads_nothing_with_its_word(name, word):
    got = pv.plan_value(
        test_card(name), _deck(DEATHS_POS), LIMITED, events=pv.DEATH_EVENTS
    )
    assert word in got.left


def test_each_wait_family_reads_its_own_events():
    """The casts family reads no death wait and the deaths family no cast wait: the
    readout's two columns never hold one firing twice."""
    zulaport = test_card("Zulaport Cutthroat")
    deck = _deck(DEATHS_POS)
    assert pv.plan_value(zulaport, deck, LIMITED, events=pv.CAST_EVENTS).parts == ()
    snipe = pv.plan_value(
        test_card("Guttersnipe"), _deck(SPELLS), LIMITED, events=pv.DEATH_EVENTS
    )
    assert snipe.parts == ()
    names = list(dict.fromkeys(c["name"] for c in deck))
    block = vr.deck_values(
        [test_card(name) for name in names], "limited", plan_deck=deck
    )
    (row,) = [c for c in block["cards"] if c["name"] == "Zulaport Cutthroat"]
    (life,) = row["plan"]["deaths"]["parts"]
    assert 1.76 < life["value"] < 1.84
    assert not row["plan"]["casts"]["parts"]
