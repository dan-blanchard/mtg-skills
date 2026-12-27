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
import json
from importlib.resources import files

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import plan_value as pv
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils.testkit import test_card

#: Each hand value: a firing's worth from the card's text x (this deck's firings less
#: the average deck's), the counts from the data files (``hpv.py``, reads-event-2).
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


def _part(name, spec, family, board=LIMITED, commanders=(), side=None) -> float:
    """A family's plan part on ``side``; with no side, the sum of the family's parts
    on every side: the slices' single figure before a part carried its side (a check
    that the split only splits, never a reading)."""
    got = pv.plan_value(test_card(name), _deck(spec), board, commanders=commanders)
    return _side(got, family, side)


def _side(got: pv.Planned, family: str, side: str | None) -> float:
    values = [p.value for p in got.parts if p.family == family]
    if side is None:
        assert values
        return sum(values)
    (value,) = [p.value for p in got.parts if p.family == family and p.side == side]
    return value


@pytest.mark.parametrize(
    ("name", "spec", "family", "low", "high"),
    [
        # hand 1.2029 (1.9 life a firing x (1.238 - .605));
        # unnetted 4.60 and the reach read twice are outside
        ("Guttersnipe", SPELLS, "life", 1.1728, 1.2329),
        # hand -1.0020: one instant in the deck, below the average (decision 104)
        ("Guttersnipe", CREATS, "life", -1.0270, -0.9769),
        # hand 0.0718 (.95 cards a firing x (.832 - .756))
        ("Beast Whisperer", CREATS, "draw", 0.0700, 0.0736),
        # hand -0.4840
        ("Beast Whisperer", SPELLS, "draw", -0.4961, -0.4719),
        # hand 0.1470: a supplier, seen 0.42 x 2.8607 life a firing x 0.23938
        ("Lightning Bolt", SPELLS, "life", 0.1433, 0.1507),
        # hand 0.0380
        ("Grizzly Bears", CREATS, "draw", 0.0371, 0.0390),
    ],
)
def test_the_plan_value_against_the_hand_value(name, spec, family, low, high):
    assert low < _part(name, spec, family) < high


def test_another_copy_of_the_payoff_feeds_it():
    """Two Beast Whisperers: each copy's cast sets the other's wait off (CR 113.6
    keeps only a copy's OWN cast from its own trigger). .95 cards a firing x
    (this deck's firings, the other copy's casts among them, less the average's .756)."""
    spec = (
        ("Guttersnipe", 1),
        ("Beast Whisperer", 2),
        ("Lightning Bolt", 1),
        ("Grizzly Bears", 14),
        ("Llanowar Elves", 5),
        ("Forest", 17),
    )
    assert 0.1343 < _part("Beast Whisperer", spec, "draw") < 0.1412


def test_a_supplier_reads_the_same_in_either_deck():
    """A supplier's part is linear in its own casts: Lightning Bolt feeds
    Guttersnipe alike in both decks (hand 0.287634)."""
    assert _part("Lightning Bolt", CREATS, "life") == pytest.approx(
        _part("Lightning Bolt", SPELLS, "life")
    )


def test_a_commander_is_seen_every_game_and_out_on_curve():
    """Guttersnipe the commander: Lightning Bolt's part reads seen 1 and the
    on-curve presence (1.9 life a firing over
    the turns after the one it arrives on); of the 99, seen 0.148738 (hand 0.0447)."""
    commander = _part(
        "Lightning Bolt", BRAWL_99, "life", BRAWL, commanders=("Guttersnipe",)
    )
    assert 0.570 < commander < 0.600
    assert 0.0435 < _part("Lightning Bolt", BRAWL_99, "life", BRAWL) < 0.0458


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Esper Sentinel", pv.THEIRS_CAST),
        # "Whenever enchanted player casts": the player the Aura is attached to
        ("Curse of Silence", pv.CARRIER_CAST),
        ("Aragorn, the Uniter", pv.KIND_UNREAD),  # "a white spell": no own kind row
        ("Baral and Kari Zev", pv.LIMIT_UNREAD),  # "your first ... each turn"
        ("Kozilek's Return", pv.ZONE_UNREAD),  # works from the graveyard
        # an `any` wait with an intervening "if" (CR 603.4): no figure answers it
        ("Roiling Vortex", pv.CONDITION_UNREAD),
        # "a spell they don't own": the owner is a typed fact, no kind of cast is read
        ("Gonti, Night Minister", pv.KIND_UNREAD),
    ],
)
def test_an_unsized_wait_reads_nothing_with_its_word(name, word):
    got = pv.plan_value(test_card(name), _deck(SPELLS), LIMITED)
    assert word in got.left


def test_a_land_has_no_plan_value():
    assert pv.plan_value(test_card("Mountain"), _deck(SPELLS), LIMITED) == pv.Planned()


def test_the_readout_carries_the_fit_and_no_plan_value():
    """The plan column's place is the fit's (the owner's decisions 184 and 187)."""
    deck = _deck(SPELLS)
    names = list(dict.fromkeys(c["name"] for c in deck))
    records = [test_card(name) for name in names]
    block = vr.deck_values(records, "limited", fit_deck=deck)
    assert all("plan" not in c for c in block["cards"])
    assert "| fit |" in block["markdown"]
    plain = vr.deck_values(records, "limited")
    assert all("fit" not in c for c in plain["cards"])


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


def _death_part(name, spec, family, board=LIMITED, commanders=(), side=None) -> float:
    got = pv.plan_value(
        test_card(name),
        _deck(spec),
        board,
        commanders=commanders,
        events=pv.DEATH_EVENTS,
    )
    return _side(got, family, side)


@pytest.mark.parametrize(
    ("name", "spec", "family", "low", "high"),
    [
        # hand 1.797359 (own 1.721029 life / 0.905805 average deaths x (FD 1.851783
        # - 0.905805)); unnetted 3.52 is outside
        ("Zulaport Cutthroat", DEATHS_POS, "life", 1.76, 1.84),
        # hand -0.572556: six creatures, the deaths anyway scaled down (decision 104);
        # unscaled +0.345 is outside
        ("Zulaport Cutthroat", DEATHS_NEG, "life", -0.59, -0.555),
        # hand 0.1315 (.95 cards a firing x (.203 - .065)): its
        # own upkeep sacrifice 1.173062 and the outlet's and the Elder's
        ("Smothering Abomination", DEATHS_POS, "draw", 0.1283, 0.1348),
        # hand -0.0613: its own sacrifice alone, above the stated event rate
        ("Smothering Abomination", DEATHS_NEG, "draw", -0.0628, -0.0598),
        # hand 0.445845: a sacrifice outlet's deaths (1.159716 a seen copy) and its
        # creature cast, at Zulaport's worth a death
        ("Viscera Seer", DEATHS_POS, "life", 0.435, 0.457),
        # hand 0.1038
        ("Viscera Seer", DEATHS_POS, "draw", 0.1012, 0.1064),
        # hand 0.385765: a creature that sacrifices itself (0.87129 a seen copy)
        ("Sakura-Tribe Elder", DEATHS_POS, "life", 0.376, 0.395),
        # hand 0.0890
        ("Sakura-Tribe Elder", DEATHS_POS, "draw", 0.0868, 0.0913),
    ],
)
# invariant: the sum of a family's parts is the single figure slice 2 read (the
# split into sides only splits; the parts are tested by side below)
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
    """The casts family reads no death wait and the deaths family no cast wait:
    no firing is held twice."""
    zulaport = test_card("Zulaport Cutthroat")
    deck = _deck(DEATHS_POS)
    assert pv.plan_value(zulaport, deck, LIMITED, events=pv.CAST_EVENTS).parts == ()
    snipe = pv.plan_value(
        test_card("Guttersnipe"), _deck(SPELLS), LIMITED, events=pv.DEATH_EVENTS
    )
    assert snipe.parts == ()
    parts = pv.plan_value(zulaport, deck, LIMITED, events=pv.DEATH_EVENTS).parts
    # a part carries its side: your life gained and the opponents' lost
    assert sorted(p.side for p in parts) == ["theirs", "yours"]
    assert 1.76 < sum(p.value for p in parts) < 1.84


# ── a plan part carries its side (ADR-0073's amendment "a plan part carries its
# side"; the hand values: impact/wait-sides/hand_values.py) ─────────────────────────
#: Crypt Ghast's extort ("Whenever you cast a spell, you may pay {W/B}. If you do,
#: each opponent loses 1 life and you gain that much life") in a deck of 33 spells,
#: and in one of 7.
GHAST_POS = (
    ("Crypt Ghast", 1),
    ("Grizzly Bears", 20),
    ("Lightning Bolt", 7),
    ("Opt", 6),
    ("Swamp", 6),
)
GHAST_NEG = (("Crypt Ghast", 1), ("Grizzly Bears", 4), ("Opt", 2), ("Swamp", 33))
#: Blood Artist ("Whenever this creature or another creature dies, target player
#: loses 1 life and you gain 1 life") in slice 2's decks, in Zulaport's place; and in
#: a 100-card deck on Commander (three opponents).
BLOOD_POS = (("Blood Artist", 1), *DEATHS_POS[1:])
BLOOD_NEG = (("Blood Artist", 1), *DEATHS_NEG[1:])
BLOOD_100 = (("Blood Artist", 1), *DEATHS_BRAWL[1:])
#: Niv-Mizzet, Parun ("Whenever a player casts an instant or sorcery spell, you draw
#: a card") with sixteen instants, with one, and in a 100-card deck on Commander.
NIV_POS = (
    ("Niv-Mizzet, Parun", 1),
    ("Lightning Bolt", 7),
    ("Opt", 6),
    ("Shock", 3),
    ("Grizzly Bears", 6),
    ("Island", 17),
)
NIV_NEG = (("Niv-Mizzet, Parun", 1), ("Opt", 1), ("Grizzly Bears", 21), ("Island", 17))
NIV_100 = (
    ("Niv-Mizzet, Parun", 1),
    ("Lightning Bolt", 1),
    ("Opt", 1),
    ("Shock", 1),
    ("Grizzly Bears", 1),
    ("Island", 95),
)


def _sided(name, spec, events, board, family, side) -> float:
    got = pv.plan_value(test_card(name), _deck(spec), board, events=events)
    return _side(got, family, side)


@pytest.mark.parametrize(
    ("name", "spec", "events", "family", "side", "low", "high"),
    [
        # hand 0.898679 each: 1.797359 split by the own number's two equal sides
        # (0.860515 each); one part of 1.797 is outside
        (
            "Zulaport Cutthroat",
            DEATHS_POS,
            pv.DEATH_EVENTS,
            "life",
            "yours",
            0.88,
            0.92,
        ),
        (
            "Zulaport Cutthroat",
            DEATHS_POS,
            pv.DEATH_EVENTS,
            "life",
            "theirs",
            0.88,
            0.92,
        ),
        # hand -0.286278 each
        (
            "Zulaport Cutthroat",
            DEATHS_NEG,
            pv.DEATH_EVENTS,
            "life",
            "yours",
            -0.295,
            -0.278,
        ),
        # hand .102 each: .96 a game, one mana paid at .7 of 1.98 spells cast beside it
        # (.52 when it was held to one payment), / 1.980872 x (2.48812 - 1.980872), at
        # the share the other parts take
        ("Crypt Ghast", GHAST_POS, pv.CAST_EVENTS, "life", "yours", 0.0975, 0.1075),
        ("Crypt Ghast", GHAST_POS, pv.CAST_EVENTS, "life", "theirs", 0.0975, 0.1075),
        # hand -0.4209 each: seven spells, below the average deck (decision 104)
        ("Crypt Ghast", GHAST_NEG, pv.CAST_EVENTS, "life", "theirs", -0.81, -0.74),
    ],
)
def test_a_plan_part_carries_its_side(name, spec, events, family, side, low, high):
    assert low < _sided(name, spec, events, LIMITED, family, side) < high


# invariant: the base's figure lies within the tolerance too, the pin follows the code
@pytest.mark.parametrize(
    ("name", "spec", "events", "board", "family", "low", "high"),
    [
        # hand 1.0571 (1.316128 / (0.905805 x 2) x (1.851783 - 0.905805)): your
        # side's deaths, a firing worth the own number over both sides' deaths; the
        # opponents' left out of the worth, 1.3745, is outside
        ("Blood Artist", BLOOD_POS, pv.DEATH_EVENTS, LIMITED, "life", 0.9, 1.02),
        # hand -0.29: only the deaths that come anyway, .77 of the creatures that go
        ("Blood Artist", BLOOD_NEG, pv.DEATH_EVENTS, LIMITED, "life", -0.31, -0.265),
        # hand -0.573 (.77 of 0.7443): three opponents; one opponent's -0.34 is outside
        (
            "Blood Artist",
            BLOOD_100,
            pv.DEATH_EVENTS,
            COMMANDER,
            "life",
            -0.61,
            -0.55,
        ),
        # hand 0.2793 (0.563986 / 0.677652 x (0.922604 - 0.343346)); the
        # opponents' casts left out of the worth, 0.9515, is outside
        (
            "Niv-Mizzet, Parun",
            NIV_POS,
            pv.CAST_EVENTS,
            LIMITED,
            "draw",
            0.2791,
            0.2935,
        ),  # from the code
        # hand -0.2741
        (
            "Niv-Mizzet, Parun",
            NIV_NEG,
            pv.CAST_EVENTS,
            LIMITED,
            "draw",
            -0.2809,
            -0.2672,
        ),
        # hand -0.3241: three opponents' casts (F_A' 1.485148)
        (
            "Niv-Mizzet, Parun",
            NIV_100,
            pv.CAST_EVENTS,
            COMMANDER,
            "draw",
            -0.3322,
            -0.3160,
        ),
    ],
)
def test_an_any_wait_is_read_on_your_side(name, spec, events, board, family, low, high):
    got = pv.plan_value(test_card(name), _deck(spec), board, events=events)
    assert low < _side(got, family, "yours") < high
    # the opponents' side: unread, with its word
    word = pv.ANY_CAST if events == pv.CAST_EVENTS else pv.ANY_DEATH
    assert word in got.left


def test_every_sized_link_s_parts_hold_its_value():
    """Each sized link's parts (``families.Family.parts``) are the parts its value
    is the largest of, in the family's own units: the life number's sides (Zulaport
    Cutthroat), a discard's two (Liliana of the Veil's "Each player discards a
    card"), a mill (Glimpse the Unthinkable), a graveyard's (Tormod's Crypt), a cost
    change's (Thalia, Guardian of Thraben), an effect event's by side (Teferi, Hero
    of Dominaria; Rogue's Passage); a family with none, one part."""
    units = {fam.name: fam.units for fam in fm.FAMILIES}
    seen: dict[str, set[str]] = {}
    for name in (
        "Zulaport Cutthroat",
        "Liliana of the Veil",
        "Glimpse the Unthinkable",
        "Tormod's Crypt",
        "Thalia, Guardian of Thraben",
        "Murder",
        "Teferi, Hero of Dominaria",
        "Rogue's Passage",
    ):
        row = fm.card_row(test_card(name), LIMITED, parts=True)
        links = [lk for u in row["units"] for lk in u["links"]]
        for lk in links:
            if lk["state"] != "sized":
                assert "parts" not in lk
                continue
            assert max(abs(v) for _p, _u, v in lk["parts"]) == pytest.approx(
                lk["value"]
            )
            assert all(u in units[lk["family"]] for _p, u, _v in lk["parts"])
            seen.setdefault(lk["family"], set()).update(p for p, _u, _v in lk["parts"])
    assert seen["life"] == {"yours", "theirs"}
    assert seen["draw"] >= {"theirs: cards lost", "yours: cards given up"}
    assert "theirs" in seen["mill"]
    assert "theirs" in seen["graveyard"]
    assert seen["cost"] >= {"tax_theirs", "tax_yours"}
    assert seen["leave"] >= {"theirs"}
    assert any(p.endswith((": yours", ": theirs")) for p in seen[fm.EFFECT_EVENTS])
    # the rows a dump writes hold no parts
    plain = fm.card_row(test_card("Zulaport Cutthroat"), LIMITED)
    assert all("parts" not in lk for u in plain["units"] for lk in u["links"])


def test_the_opponents_casts_are_their_own_turns_row():
    """``cost_impact.their_casts``: one opponent's casts of a kind on their own turn,
    the own-cast file's ``theirs/own`` row (measured on limited), never yours."""
    rates = json.loads(
        files("mtg_utils").joinpath("data/own_cast_rates.json").read_text()
    )
    theirs = rates["theirs"]["own"]["instant_sorcery"]["mean"]
    yours = rates["yours"]["own"]["instant_sorcery"]["mean"]
    assert ci.their_casts("instant_sorcery", 5) == theirs[4]
    assert theirs[4] != yours[4]
    # past the file's last turn, its last
    assert ci.their_casts("instant_sorcery", len(theirs) + 3) == theirs[-1]


def test_a_mill_read_names_its_sides_by_the_shared_constants():
    """One definition of the sides: ``_mill_read`` writes ``YOURS`` / ``THEIRS``, as
    ``_mill_parts`` binds them, not the literals."""
    tree = ast.parse(inspect.getsource(fm._mill_read))
    literals = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }
    assert not literals & {fm.YOURS, fm.THEIRS}
