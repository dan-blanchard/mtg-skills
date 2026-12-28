"""What no row of ``open_lines.json`` could reach (slice open-shapes; ADR-0070's amendment
"lines read wrongly that no row could open"): the back of a Siege that is no creature, a
line phase prints without words, a line other cards hold and read rightly."""

import json
from collections import Counter
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import opened as op
from mtg_utils._analysis.links import ways
from mtg_utils._analysis.links.families import CARD_FAMILIES, FAMILIES, figures_of
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, bodies, impact
from mtg_utils._analysis.links.labels import takes_another_permanent
from mtg_utils._analysis.roles import removals_a_game
from mtg_utils._card_ir.open_lines import open_rows, reading
from mtg_utils._card_ir.trees import phase_records_for, trees_for
from mtg_utils.testkit import test_card


def _figures(name: str, family: str, board=LIMITED) -> dict[str, float]:
    fam = next(f for f in (*FAMILIES, *CARD_FAMILIES) if f.name == family)
    got = figures_of(fam, test_card(name), board, None)
    return {f.part: f.value for f in got if f.value}


def _faces_opened(name: str) -> set[tuple[str, str]]:
    card = test_card(name)
    trees = trees_for(card)
    return {
        (trees[ti].name, line.word) for (ti, _), line in op.open_lines(card).items()
    }


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Invasion of Innistrad // Deluge of the Dead", 0.72, 0.97),
        ("Invasion of Kylem // Valor's Reach Tag Team", 0.7, 0.96),
        ("Invasion of Tolvada // The Broken Sky", 0.7, 1.05),
    ],
)
def test_the_tokens_of_a_sieges_back_are_not_made_at_every_cast(name, low, high, board):
    """Two Warriors or two Zombies at each of the Siege's casts were 1.38 of them, as if
    every Siege were defeated (CR 310.12b): by the counted share of casts whose back has
    come (.29 a turn after, .43 two after), in the games that last, .4 x .74 x 2 = .6
    (Kylem by its own casts, .51 and .62: .58 x .74 x 2 = .86), and beside the Zombies
    the one its {2}{B} makes, .28; a Spirit at each end step the back stands, .67 x
    1.3."""
    assert low <= bodies(test_card(name), board) <= high


@pytest.mark.parametrize(
    ("board", "low", "high"), [(LIMITED, 0.55, 0.7), (BRAWL, 0.45, 0.6)]
)
def test_the_front_keeps_its_removal(board, low, high):
    """-13/-13 to an opponent's creature as it enters: the front's own, .63 and .53."""
    assert not _faces_opened("Invasion of Innistrad // Deluge of the Dead")
    assert (
        low
        < impact(
            test_card("Invasion of Innistrad // Deluge of the Dead"), board, "theirs"
        )[0]
        < high
    )


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_a_siege_whose_back_alone_deals_damage_is_little_removal(board):
    """Pyre of the World Tree discards lands to deal 2 damage, on the counted share of
    casts whose Siege has fallen; the front only trades a hand."""
    card = test_card("Invasion of Kaldheim // Pyre of the World Tree")
    assert 0.1 <= impact(card, board, "theirs")[0] <= 0.3


# invariant: a creature's back is read by the counted share, a planeswalker's was open
def test_the_backs_that_do_not_move():
    assert not _faces_opened("Invasion of Amonkhet // Lazotep Convert")
    # a planeswalker behind reads from the turn its Siege falls (R2E.walker.e8)
    assert not _faces_opened("Invasion of New Phyrexia // Teferi Akosa of Zhalfir")
    # two 2/2 Zombies in the words of Innistrad's back, on a card that is cast
    assert not op.open_lines(test_card("Liliana's Mastery"))


# invariant: road-parser took a closed line's case out; the rest holds on the base
@pytest.mark.parametrize(
    ("name", "place", "stands"),
    [
        ("Breya, Etherium Shaper", 0, ("*",)),
        # Wild Slash's row is closed: its ferocious line is typed (road-parser)
        # Crumb and Get It's row is closed: its pump has a figure (packet effects-2)
        # Epic Fight's row is closed: its fight is typed at theirs (missing-numbers-1)
        ("Cityscape Leveler", 0, ("*",)),
    ],
)
def test_a_line_phase_prints_without_words_is_opened_by_its_place(name, place, stands):
    """It fails when a pin bump moves the line or types it otherwise: the row is then
    made again, or goes."""
    got = {at: line.stands for at, line in op.open_lines(test_card(name)).items()}
    assert got == {(0, place): stands}


# invariant: another card for the one whose row is closed (Epic Fight)
def test_a_row_by_place_opens_no_other_line(monkeypatch):
    """The typed shape the row expects is not the line's: nothing is opened."""
    rows = {read: {**row, "holds": ["Draw"]} for read, row in open_rows().items()}
    assert op.open_lines(test_card("Cityscape Leveler"))
    monkeypatch.setattr(op, "open_rows", lambda: rows)
    assert not op.open_lines(test_card("Cityscape Leveler"))


# invariant: the rows this read (Wild Slash, Coerced to Kill) are closed, and one made
# up for the test stands for them
def test_a_row_for_one_card_leaves_its_sisters_figures(monkeypatch):
    taker, sister = "Coerced to Kill", "Control Magic"
    assert _figures(taker, "taken")
    (record,) = phase_records_for(test_card(taker)["oracle_id"])
    # Control Magic prints the same "You control enchanted creature"
    row = {"word": "made up", "only": taker}
    lines = record["static_abilities"]
    monkeypatch.setattr(op, "open_rows", lambda: {reading(line): row for line in lines})
    assert not _figures(taker, "taken")
    assert _figures(sister, "taken")
    assert not op.open_lines(test_card(sister))


def test_a_line_is_open_on_every_way_to_cast_its_card(monkeypatch):
    """A way settles the words and the shape of a line, so the row was found on the card
    as printed alone, and Burst Lightning kept the .6 creatures of a line taken out."""
    # (Expel the Unworthy, the one real card with a row and two ways, is read since
    # p2-effects-1: a made-up row stands for it)
    bolt = test_card("Burst Lightning")
    assert len(ways.card_ways(bolt, LIMITED)) == 2
    assert 0.4 < impact(bolt, LIMITED, "theirs")[0] < 0.8
    (record,) = phase_records_for(bolt["oracle_id"])
    row = {"word": "made up", "holds": ["DealDamage"]}
    monkeypatch.setattr(op, "open_rows", lambda: {reading(record["abilities"][0]): row})
    assert impact(bolt, LIMITED, "theirs")[0] == 0


# invariant: the back of a modal card is cast on its own, so it reads
def test_the_planeswalker_behind_a_modal_card_is_not_opened():
    assert not op.open_lines(test_card("Valki, God of Lies // Tibalt, Cosmic Impostor"))


# invariant: what a row by place leans on, whatever list the line stands in
@pytest.mark.parametrize(
    "name", ["Elvish Visionary", "Thalia, Guardian of Thraben", "Rest in Peace"]
)
def test_a_line_stands_at_its_place_in_phases_list(name):
    card = test_card(name)
    (record,), (tree,) = phase_records_for(card["oracle_id"]), trees_for(card)
    printed = {
        (op._ORIGINS[field], place)
        for field in op.FIELDS
        for place in range(len(record.get(field) or ()))
    }
    assert printed
    assert printed <= {(unit.origin, unit.index) for unit in tree.units}


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
@pytest.mark.parametrize(
    ("name", "most"),
    [
        # its back at the counted share its Siege falls, .43 of the casts
        ("Invasion of Alara // Awaken the Maelstrom", 0.45),
        ("Invasion of New Phyrexia // Teferi Akosa of Zhalfir", 0.5),
    ],
)
def test_the_removal_rows_count_leaves_an_opened_line_out(name, most, board):
    """Each took one permanent a game there, on a back nobody counted turned; the label
    still finds the card."""
    card = test_card(name)
    assert removals_a_game(card, board) <= most
    assert takes_another_permanent(card, None, board.opponents)


# invariant: road-parser took a closed line's case out; the rest holds on the base
def test_the_rows_say_what_they_lean_on():
    raw = files("mtg_utils").joinpath("data/open_lines.json").read_text()
    rows = json.loads(raw)["rows"]
    assert max(Counter(row["read"] for row in rows).values()) == 1
    # slices close rows as they read their lines: one of each kind is enough here
    assert sum("holds" in row for row in rows) >= 1
    assert sum("only" in row for row in rows) >= 1
    for row in rows:
        # (a row with neither names a line phase gives no text of its own: its
        # digest and its word alone)
        assert not (row["said"] and row.get("holds")), row["card"]
        assert row["said"] or row.get("holds") or row["word"], row["card"]
        assert row.get("only", row["card"]) == row["card"].split(" // ")[0] or (
            "only" not in row
        )
