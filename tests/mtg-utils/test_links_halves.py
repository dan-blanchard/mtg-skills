"""A card with an Adventure or an Omen (ADR-0070's amendment "both halves of an Adventure
or an Omen are counted"): its permanent and its spell each come out as often as such
halves were counted to (``data/arrival.json``'s ``halves``), and the two add."""

import json
from importlib.resources import files

import pytest

from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.families import CARD_FAMILIES, FAMILIES, figures_of
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    as_permanent,
    as_spell_half,
    bodies,
    impact,
)
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils.testkit import test_card

_DATA = json.loads(files("mtg_utils").joinpath("data/arrival.json").read_text())
_HALVES = _DATA["halves"]


def _seen(board, value: float, cls: str) -> float:
    """The share of seen copies that come out, over the board's turns (the file's rows
    hold the few later ones too: a thousandth)."""
    turns = board.arrival.turns(value, board.reaches, cls)
    return sum(share * board.reaches[turn] for turn, share in turns)


def _figure(name: str, family: str, part: str) -> float:
    fam = next(f for f in (*FAMILIES, *CARD_FAMILIES) if f.label == family)
    found = figures_of(fam, test_card(name), LIMITED, None)
    return sum(fig.value or 0 for fig in found if fig.part == part)


# ── the two halves add ────────────────────────────────────────────────────────────
def test_the_halves_add_in_removal():
    """Stonehide Ancient's own sweep and Warning Tremor's kill, Omen: .47 (.26 on the
    average board, and the board a six-mana sweep waits for holds 1.8 times as many) and
    .21 a copy seen; the larger one alone threw the other away."""
    assert (
        0.62
        < impact(test_card("Stonehide Ancient // Warning Tremor"), LIMITED, "theirs")[0]
        < 0.74
    )


def test_the_halves_add_in_draws():
    """Cunning Azurescale's cards and Divining Dive's, Omen: .585 and .443 (.467 casts
    of a copy seen x .95 resolved)."""
    assert (
        1.0
        < cards_gained(test_card("Cunning Azurescale // Divining Dive"), LIMITED)
        < 1.06
    )


def test_the_halves_add_in_tokens():
    """Brightcap Badger's Saprolings as it stays, and Fungus Frolic's two at .531 of
    the copies seen: 1.51 and 1.06."""
    assert 2.45 < bodies(test_card("Brightcap Badger // Fungus Frolic"), LIMITED) < 2.7


def test_the_registry_reads_the_same_sums():
    """The figures the coverage meter and the readout take, a part of both halves one
    figure: the sums above."""
    assert (
        0.62
        < _figure("Stonehide Ancient // Warning Tremor", "removal", "theirs")
        < 0.74
    )
    assert (
        1.0
        < _figure("Cunning Azurescale // Divining Dive", "card draw", "yours")
        < 1.06
    )
    assert 2.45 < _figure("Brightcap Badger // Fungus Frolic", "tokens", "yours") < 2.7


def test_a_halfs_mana_is_the_halfs_own_casts():
    """Claim Territory finds a land onto the battlefield; its creature, {3}{G}{G}, makes
    no mana: the Omen's .310 casts of a copy seen, and never the creature's."""
    assert (
        1.1
        < mana_made(test_card("Bloomvine Regent // Claim Territory"), LIMITED)
        < 1.35
    )


# ── the spell half ────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "value", "seen"),
    [
        # nine Omens of two mana: .467; the other Adventures of two, 37 of them: .594
        ("Dirgur Island Dragon // Skimming Strike", 2, 0.4669),
        ("Shrouded Shepherd // Cleave Shadows", 2, 0.5940),
        # a cell of one card is that card's
        ("Sagu Wildling // Roost Seek", 1, 0.4328),
        ("Marang River Regent // Coil and Catch", 4, 0.1709),
        # the spell of a land: .347, whatever it costs
        ("Midgar, City of Mako // Reactor Raid", 3, 0.3473),
    ],
)
def test_a_spell_half_is_cast_as_its_kind_was_counted(name, value, seen):
    board = as_spell_half(test_card(name), LIMITED)
    for cls in ("instant or sorcery", "removal", "sweep"):
        assert _seen(board, value, cls) == pytest.approx(seen, abs=1.2e-3)


def test_another_omen_of_one_mana_reads_no_other_cards_cell():
    """Roost Seek's cell (.433) is Sagu Wildling's; another Omen of one mana reads the
    Omens' pooled share by turn over a plain spell's (.400), never an Adventure's."""
    board = as_spell_half(test_card("Dirgur Island Dragon // Skimming Strike"), LIMITED)
    assert _seen(board, 1, "instant or sorcery") == pytest.approx(0.4001, abs=1.2e-3)


def test_an_omens_draw_and_removal_by_hand():
    """Skimming Strike's card: .467 casts x .95 resolved, .443; it read .535 on the
    row Adventures and Omens shared. Charring Bite: .495 x .467 / .563, .411."""
    assert (
        0.43
        < cards_gained(test_card("Dirgur Island Dragon // Skimming Strike"), LIMITED)
        < 0.455
    )
    twinmaw = impact(
        test_card("Twinmaw Stormbrood // Charring Bite"), LIMITED, "theirs"
    )[0]
    assert 0.395 < twinmaw < 0.425


def test_an_adventure_land_by_hand():
    """Reactor Raid's two cards: .683 x .347 / .514, .462."""
    assert (
        0.445
        < cards_gained(test_card("Midgar, City of Mako // Reactor Raid"), LIMITED)
        < 0.478
    )


# ── the permanent ─────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # by hand off the counted turns, the stay by copy and the rent of each turn:
        # 6.729, where a plain creature of its cost read 8.85
        (
            "Shrouded Shepherd // Cleave Shadows",
            8.92,
            9.27,
        ),  # the curve by size, 2026-12-24
        (
            "Smaug, the Great Calamity // Spew Flame",
            5.71,  # the curve by size, 2026-12-24
            5.97,  # the curve by size, 2026-12-24
        ),  # 5.421, was 11.14: its own cell
        (
            "Dirgur Island Dragon // Skimming Strike",
            5.06,
            5.27,
        ),  # 5.508, was 10.84  ; the curve by size, 2026-12-24
        # a PLAIN creature, on a row without adventurers and Omens: 8.120 x 1.0209
        ("Meria's Outrider", 10.15, 10.27),  # the curve by size, 2026-12-24
    ],
)
def test_a_body_by_hand(name: str, low: float, high: float) -> None:
    assert low < _figure(name, "creature body", "yours") < high


def test_a_noncreature_adventurer_reads_its_own_kind():
    """Virtue of Loyalty (an enchantment of five): four such cards came out on .569 of
    the copies seen, a plain noncreature permanent of five on .670; its counters are
    fewer by the turns it comes later too: 5.18 x .84."""
    card = test_card("Virtue of Loyalty // Ardenvale Fealty")
    board = as_permanent(card, LIMITED)
    assert _seen(board, 5, "other permanent") == pytest.approx(0.5694, abs=1.2e-3)
    assert _seen(LIMITED, 5, "other permanent") == pytest.approx(0.6704, abs=1.2e-3)
    placed = _figure(
        "Virtue of Loyalty // Ardenvale Fealty", "boosts", "counters placed"
    )
    assert 4.2 < placed < 4.5


def test_any_other_card_keeps_the_boards_own_arrival():
    # invariant: a card of one face has no halves
    for name in ("Meria's Outrider", "Serra Angel", "Divination"):
        assert as_permanent(test_card(name), LIMITED) is LIMITED


# ── the file ──────────────────────────────────────────────────────────────────────
def test_every_counted_cell_is_what_the_rows_hold():
    rows = _HALVES["rows"]["limited"]
    checked = 0
    for key, cell in _HALVES["counted"].items():
        if key == "adventure of a land":
            continue
        own = [k for k in rows if k.startswith(f"{key}|")] if cell["cards"] == 1 else []
        held = rows.get(own[0] if own else key, _DATA["arrival"]["limited"].get(key))
        assert sum(held) == pytest.approx(cell["share"], abs=1e-3), key
        assert cell["second_count"] == pytest.approx(cell["share"], abs=0.01), key
        checked += 1
    assert checked == 24


@pytest.mark.parametrize("board", [BRAWL, COMMANDER])
@pytest.mark.parametrize(
    ("kind", "plain", "value"),
    [
        ("adventurer", "creature", 3),
        ("adventurer class O", "other permanent", 5),
        ("omen", "creature", 6),
        ("omen spell", "instant or sorcery", 2),
    ],
)
def test_the_other_boards_carry_limiteds_share_turn_by_turn(board, kind, plain, value):
    """The board's own timing, limited's share of the plain row on each own turn."""
    here = _HALVES["rows"][board.name][f"{kind}|{value}"]
    home = _HALVES["rows"]["limited"][f"{kind}|{value}"]
    own = _DATA["arrival"][board.name][f"{plain}|{value}"]
    base = _DATA["arrival"]["limited"][f"{plain}|{value}"]
    read = 0
    for turn, share in enumerate(base):
        if share > 0.01:
            expected = own[turn] * home[turn] / share
            assert here[turn] == pytest.approx(expected, abs=2e-5)
            read += 1
    assert read > 8
