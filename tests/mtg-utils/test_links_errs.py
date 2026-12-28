"""The readout says which way a counted reading errs (``links/errs.py``; the table's rows
``R2E.*.j2``): each row on its own example, and what it leaves alone."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import errs, gates, holds
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import quick_pass as qp

ROWS = {str(r["id"]): r for r in qp.table()["rows"] if "asks" in r}
SAYS = {"high": "HIGH", "low": "LOW", "either": "STATED"}
#: A literal name a row, so the snapshot holds each example.
EXAMPLES = {
    "R2E.void_cast.j2": testkit.test_card("Plasma Bolt"),
    "R2E.void_out.j2": testkit.test_card("Interceptor Mechan"),
    "R2E.lands.j2": testkit.test_card("Sunstar Expansionist"),
    "R2E.pack.j2": testkit.test_card("Gnoll Hunter"),
    "R2E.looked_at.j2": testkit.test_card("Omnath, Locus of All"),
    "R2E.buried.j2": testkit.test_card("Council of Echoes"),
    "R2E.lost.j2": testkit.test_card("Lunar Convocation"),
    "R2E.speed.j2": testkit.test_card("Gastal Raider"),
    "R2E.raid.j2": testkit.test_card("Dawnstrike Vanguard"),
    "R2E.tapped.j2": testkit.test_card("Acrobatic Cheerleader"),
    "R2E.small_target.j2": testkit.test_card("Consuming Ashes"),
    "R2E.target.j2": testkit.test_card("Tribute to the World Tree"),
    "R2E.discarded.j2": testkit.test_card("Bard's Company"),
    "R2E.revealed.j2": testkit.test_card("Bruse Tarl, Roving Rancher"),
    "R2E.kind.j2": testkit.test_card("Dwarfhold Champion"),
    "R2E.kind_cast.j2": testkit.test_card("Runescale Stormbrood // Chilling Screech"),
    "R2E.two_arms.j2": testkit.test_card("HYDRA Assault Robot"),
    "R2E.mirrored.j2": testkit.test_card("Entropic Battlecruiser"),
    "R2E.grows.j2": testkit.test_card("The One Ring"),
    "R2E.narrowed.j2": testkit.test_card("Anim Pakal, Thousandth Moon"),
    "R2E.nonbasic.j2": testkit.test_card("Omega, Heartless Evolution"),
    "R2E.large_creature.j2": testkit.test_card("Baxter Building"),
    "R2E.small_creature.j2": testkit.test_card("Splitskin Doll"),
    "R2E.colorless_creature.j2": testkit.test_card("Ghostfire Blade"),
    "R2E.doors.j2": testkit.test_card("Rampaging Soulrager"),
}


def _words(card: dict, board: im.Board = im.LIMITED) -> set[str]:
    read = vr.card_readout(card, board)
    assert not read.errors
    return {w for fam in read.families for f in fam.figures for w in f.words}


def test_every_row_has_its_example_here():
    assert set(EXAMPLES) == set(ROWS)
    assert all(ROWS[k]["example"] == card["name"] for k, card in EXAMPLES.items())


# invariant: every row's example says its direction, on the base too (Ent's Fury left as
# R2E.target.j2's example: it asks about your own pick, no longer about a target)
@pytest.mark.parametrize("row", sorted(ROWS))
def test_the_readout_says_the_rows_direction(row):
    said = f"{SAYS[ROWS[row]['direction']]} ({row}): "
    # counted on limited's own decks: its word is for the formats it is carried to
    carried = row == "R2E.speed.j2"
    board = im.BOARDS["brawl"] if carried else im.LIMITED
    assert any(w.startswith(said) for w in _words(EXAMPLES[row], board))
    assert not carried or not any(row in w for w in _words(EXAMPLES[row]))


def test_a_negated_condition_errs_the_other_way():
    asked = gates.Gate(f"{holds.EVENT}buried", 7, when=gates.BOTH)
    turned = gates.Gate(f"{holds.NOT}{holds.EVENT}buried", 7, when=gates.BOTH)
    assert [e.way for e in errs.of_gate(asked)] == ["low"]
    assert [e.way for e in errs.of_gate(turned)] == ["high"]


@pytest.mark.parametrize(
    ("name", "said", "like"),
    [
        # .37 of its 41,916 casts have no other creature of its player's
        ("Enduring Bondwarden", "HIGH (CR 702.165a): ", "Murder"),
        # X is 2.02 on the mean of its 15,047 arrivals, a body as large as one counter
        ("Warden of the Grove", "LOW (CR 701.63a): ", "Dusyut Earthcarver"),
        # a counter of the card's own on their creature, never a promised gift
        ("Sunset Saboteur", "STATED (CR 122.1a): in events", "Dawn's Truce"),
        # what shares a type with a nonland permanent is no land; Braids's may be left
        ("Fatal Grudge", "LOW (CR 701.21a): ", "Braids, Arisen Nightmare"),
        ("Martyr's Bond", "LOW (CR 701.21a): ", "Spirit-Sister's Call"),
        # X is 6 or more; a sweep or a token is read at the casts that pay its X
        ("Zero Point Ballad", "HIGH (CR 107.3a): ", "Martial Coup"),
        ("Shatterskull Smashing", "HIGH (CR 107.3a): ", "Blue Sun's Twilight"),
        # "if X is 3 or less" is no large X
        ("Variable Solutions", "HIGH (CR 107.3a): ", "Silver Scrutiny"),
        # solved by four spells in a turn, by fifteen cards in the graveyard; the other
        # two by what a row names, and by what is counted
        (
            "Case of the Ransacked Lab",
            "HIGH (CR 702.169a): ",
            "Case of the Trampled Garden",
        ),
        (
            "Case of the Shifting Visage",
            "HIGH (CR 702.169a): ",
            "Case of the Gateway Express",
        ),
    ],
)
def test_what_a_number_reads_flat_says_which_way_it_errs(name, said, like):
    assert any(w.startswith(said) for w in _words(testkit.test_card(name)))
    assert not any(w.startswith(said) for w in _words(testkit.test_card(like)))


# invariant: the row limited's board leaves out (max speed) was never on such a card
def test_a_card_that_waits_for_nothing_says_nothing():
    assert not [w for w in _words(testkit.test_card("Murder")) if ".j2)" in w]


def test_the_decks_table_shows_the_direction_beside_the_figure():
    card = testkit.test_card("Dwarfhold Champion")
    block = vr.deck_values([card], "limited")
    row = next(
        line
        for line in block["markdown"].splitlines()
        if line.startswith("| Dwarfhold Champion")
    )
    assert "q LOW" in row


# invariant: red once every ``.j2`` row is left out on limited, not max speed's alone
def test_a_counted_part_says_its_word_beside_a_part_nobody_counts():
    """Glimmer Seeker, "if this creature is tapped, ... if you control a Glimmer": the
    tapped part is counted and says LOW, though who controls a Glimmer is not."""
    said = _words(testkit.test_card("Glimmer Seeker"))
    assert any(w.startswith("LOW (R2E.tapped.j2): ") for w in said)


@pytest.mark.parametrize(
    ("name", "family", "said"),
    [
        (
            "Invasion of Pyrulea // Gargantuan Slabhorn",
            "card draw",
            "LOW (CR 701.22a): ",
        ),
        ("Glimpse the Impossible", "tokens", "LOW (TK.5): "),
    ],
)
def test_a_figure_read_low_by_its_own_lines_shape_says_so(name, family, said):
    read = vr.card_readout(testkit.test_card(name), im.LIMITED)
    words = [
        w
        for fam in read.families
        if family in fam.family
        for f in fam.figures
        for w in f.words
    ]
    assert any(w.startswith(said) for w in words), words


def test_as_much_done_in_either_arm_is_not_too_much():
    """Finale of Revelation draws X cards, "if X is 10 or more, instead" shuffles the
    graveyard in and draws X cards: the shuffle alone is read too often."""
    read = vr.card_readout(testkit.test_card("Finale of Revelation"), im.LIMITED)
    said = {
        fam.family: any("(CR 107.3a)" in w for f in fam.figures for w in f.words)
        for fam in read.families
        if fam.figures
    }
    assert said["card draw"] is False
    assert said["graveyard"] is True


def test_a_case_whose_uses_are_counted_is_not_said_to_be_read_too_often():
    """Case of the Crimson Pulse: .65 uses a copy, 14,938 copies on limited, more than
    our reading without the count: no board calls that reading HIGH."""
    card = testkit.test_card("Case of the Crimson Pulse")
    lab = testkit.test_card("Case of the Ransacked Lab")
    for board in (im.LIMITED, *im.BOARDS.values()):
        assert any("(CR 702.169a)" in w for w in _words(lab, board))
        assert not any("(CR 702.169a)" in w for w in _words(card, board))
