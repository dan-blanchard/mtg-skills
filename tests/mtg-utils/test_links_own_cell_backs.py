"""Backs whose turning was counted on the card itself (``back_face.counted``; quick-pass
rows C3E.stays and C3E.again): real cards through the readout, in ranges around figures
worked by hand from the counted cells (``impact/counts3-e/hand.py``, ``table.tsv``)."""

from __future__ import annotations

import json
from importlib.resources import files

import pytest

from mtg_utils._analysis import roles
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.card_reads import whole
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import answers, faces, opened
from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

MANA = "turned over: had a use"
MADE = "turned over: made"


def _figure(name, family, part, board=LIMITED):
    got = vr.card_readout(test_card(name), board)
    assert not got.errors
    return sum(
        f.value
        for x in got.families
        if x.family == family
        for f in x.figures
        if f.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # by hand .4235, on the 1.4615 own turns the land is up
        ("Dowsing Device", "mana", MANA, 0.40, 0.45),
        ("Dowsing Device", "mana", MADE, 1.40, 1.53),
        # two 3/3 tokens at chapter I, by hand on .4362 comings
        ("Huatli, Poet of Unity", "tokens", "turned over: yours", 0.83, 0.92),
        # its last chapter: .1527 comings, .326 of which get to it: by hand .0496
        ("Sheoldred", "removal", "turned over: yours: re-entered", 0.047, 0.052),
        # the land a dead god is, by hand .1357 with its later deaths
        ("Ojer Kaslem, Deepest Growth", "mana", MANA, 0.129, 0.143),
        # the spell cast from a graveyard: "Add {G}{G}" at chapter II, by hand 2 x .3892
        ("Esper Origins", "mana", MADE, 0.74, 0.82),
    ],
)
def test_a_back_counted_on_its_card_reads_the_hand_figure(
    name, family, part, low, high
):
    assert low < _figure(name, family, part) < high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # a 3/3 and a 6/6 lost to a noncreature back (6.53 and 12.03 had it stayed)
        ("Serah Farron", 5.05, 5.90),  # the curve by size, 2026-12-24
        # an artifact until six creatures and it are exiled: its 7/7 body alone
        ("Throne of the Grim Captain", 5.48, 6.39),  # the curve by size, 2026-12-24
        # off its front from each coming, back as its last chapter is reached: by hand
        # 9.860 (hand.py, `four`)
        ("Sheoldred", 9.88, 10.8),  # the curve by size, 2026-12-24
        # a god comes back: more than one stay
        ("Ojer Kaslem, Deepest Growth", 15.7, 17.4),  # the curve by size, 2026-12-24
        # a Saga creature, for the turns before its last chapter's: by hand 6.270
        ("Esper Origins", 5.95, 6.6),
        # a 1/1 home again as it hits, .3857 of them a turn: .807 own turns a seen copy
        # (.980 with a creature's stay), by hand 2.364
        ("Startled Awake", 2.39, 2.65),  # the curve by size, 2026-12-24
        # the front's own stay, whole, 12.792, and .504 own turns of a 5/5 flier that
        # comes out of the graveyard, 4.160: by hand 16.952
        ("Garland, Knight of Cornelia", 16.1, 17.8),
    ],
)
def test_the_body_is_there_on_the_turns_its_face_is_up(name, low, high):
    assert low < _figure(name, "creature body", "yours") < high


def test_the_turns_of_both_faces_are_the_cards_own():
    """A back that stays takes its turns from the front's; a Saga's front is off while
    the Saga is out, and a god that dies and comes back has more than one stay."""
    for name, more in (
        ("Dowsing Device", False),
        ("Ojer Kaslem, Deepest Growth", True),
    ):
        card = test_card(name)
        front, back = faces.reads(card, LIMITED)
        assert (front.name, back.name) == tuple(
            f["name"] for f in card["card_faces"][:2]
        )
        lost = [s for row in front.board.face.turned for s in row]
        assert (min(lost) < 0) is more


def test_a_card_out_of_the_graveyard_takes_no_turn_of_its_front():
    """Garland had left before Chaos comes: every copy its stay holds has the front up."""
    front = faces.reads(test_card("Garland, Knight of Cornelia"), LIMITED)[0]
    rows = front.board.face.turned
    assert max(abs(share) for row in rows for share in row) < 1e-9
    assert sum(front.board.face.comes[2]) > 0.5


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER])
@pytest.mark.parametrize(
    "name",
    [
        "Aclazotz, Deepest Betrayal",
        "Ojer Axonil, Deepest Might",
        "Ojer Kaslem, Deepest Growth",
        "Ojer Pakpatiq, Deepest Epoch",
        "Ojer Taq, Deepest Foundation",
    ],
)
def test_one_copy_stands_on_one_face(name, board):
    """The front's share and the land's of one copy, on every own turn after its cast."""
    card = test_card(name)
    how, value = bf.counted(card), card["cmc"]
    looked = 0
    for cast in range(int(value), len(board.reaches)):
        faces_up = bf.stands(how, board, cast, value, "creature")
        for later, front in enumerate(faces_up.front):
            land = sum(
                new * bf.back_stays(how, board, cast + at, later - at)
                for at, new in enumerate(faces_up.come[: later + 1])
            )
            looked += 1
            assert front + land <= 1 + 1e-9
    assert looked > 50


@pytest.mark.parametrize(
    ("board", "low", "high"),
    [
        # of the copies cast on own turn 9 on Brawl .99 stand as the god that turn and
        # .616 a turn later, where .384 have come as the land (.0097 and .3796, less
        # the .5855 of the first gone back); over all turns by hand 9.071, 14.553 and
        # 11.289 (hand.py, `two`)
        (BRAWL, 9.90, 10.76),  # the curve by size, 2026-12-24
        (LIMITED, 15.9, 17.2),  # the curve by size, 2026-12-24
        (COMMANDER, 12.2, 13.1),  # the curve by size, 2026-12-24
    ],
)
def test_a_god_that_comes_as_a_land_is_off_its_front(board, low, high):
    got = _figure("Ojer Kaslem, Deepest Growth", "creature body", "yours", board)
    assert low < got < high


def test_a_saga_behind_is_out_to_its_last_chapter_and_its_body_a_turn_less():
    """Of the Sagas that came on own turn 6, .666 are there for chapter II and .326 for
    III; of the games that reach own turns 7 and 8 (.8864 and .7240 of those that reach
    the sixth), .751 and .450."""
    how = bf.counted(test_card("Sheoldred"))
    assert how.again == bf.Again(chapters=3, returns=True)
    stays = [bf.back_stays(how, LIMITED, 6, later) for later in range(4)]
    assert stays == pytest.approx([1, 0.751, 0.450, 0], abs=0.002)
    assert bf.back_stays(how, LIMITED, 6, 2, body=True) == 0


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # "destroy all other permanents" at III: .0581 comings get there, a sweep takes
        # 1.386 opposing creatures: .0805 (the games .095; .2335 at the board's reach)
        ("Elesh Norn", LIMITED, 0.076, 0.085),
        # .0423 x 1.170 and .0516 x 4.235
        ("Elesh Norn", BRAWL, 0.047, 0.052),
        ("Elesh Norn", COMMANDER, 0.207, 0.230),
        # the fights III hands out: one on every coming (.1680 x .793), where the games
        # have several on the .2757 of them that get to it: .12 (the backlog)
        ("Vorinclex", LIMITED, 0.12, 0.146),
        ("Vorinclex", BRAWL, 0.084, 0.102),
        ("Vorinclex", COMMANDER, 0.113, 0.138),
        # the front's own edict as it enters: a whole answer and no chapter's
        ("Sheoldred", LIMITED, 0.95, 1.05),
        ("Sheoldred", BRAWL, 0.95, 1.05),
        ("Sheoldred", COMMANDER, 1.30, 1.45),
    ],
)
def test_a_chapters_answers_come_as_often_as_the_saga_gets_there(
    name, board, low, high
):
    assert low < roles.removals_a_game(test_card(name), board) < high


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # seven counters at II, 6.375 of them on a creature you have: .1110 comings
        ("Vorinclex", "boosts", "turned over: counters placed", 0.67, 0.75),
        # "discards three cards" at II, 1.769 as the hands go by then: .1009 comings
        ("Sheoldred", "card draw", "turned over: theirs: cards lost", 0.170, 0.187),
        # +1/+1 and double strike for a turn at II: 1.011 points on every coming, .671
        (
            "Elesh Norn",
            "boosts",
            "turned over: yours",
            0.514,
            0.568,
        ),  # the step on the same creature, 2026-12-25
        # three Treasures at II, .0155 comings of a hand full of spells: .0465
        ("Urabrask", "mana", MADE, 0.044, 0.049),
    ],
)
def test_a_line_of_a_later_chapter_is_read_at_its_counted_share(
    name, family, part, low, high
):
    assert low < _figure(name, family, part) < high


@pytest.mark.parametrize(
    ("board", "low", "high"),
    [
        # {2}{G} for each land that goes back, .2396, .1665 and .2779 a seen copy, at the
        # price of a mana that had a use on that turn: .2319, .1885 and .2012 (hand.py,
        # `eight`); the god comes back as the land for nothing
        (LIMITED, 0.220, 0.244),
        (BRAWL, 0.179, 0.198),
        (COMMANDER, 0.191, 0.211),
    ],
)
def test_the_back_pays_its_own_price_to_turn_again(board, low, high):
    paid = _figure(
        "Ojer Kaslem, Deepest Growth", "creature body", "turning's mana", board
    )
    assert low < -paid < high


def test_a_return_transformed_shows_the_back_and_a_return_the_front():
    """Sheoldred's "exile it, then return it to the battlefield transformed" and its
    Saga's "exile this Saga, then return it": the second alone puts the front up."""
    front, behind = trees_for(whole(test_card("Sheoldred")))
    shows = [
        [bf._shows_its_front(unit) for unit in tree.units if len(unit.effects)]
        for tree in (front, behind)
    ]
    assert not any(shows[0])
    assert sum(shows[1]) == 1
    assert any(bf.turns_over(unit) for unit in front.units)


def test_a_front_that_comes_back_is_no_copy_that_stayed_twice():
    """Jin-Gitaxias cast on own turn 5: of the copies its stay holds, .969 have the front
    up five own turns later and 1.055 on the sixth, as the Sagas that came return it. The
    share that does not turn is whole, and no more: its ward reads it."""
    face = faces.reads(test_card("Jin-Gitaxias"), LIMITED)[0].board.face
    up = [1 - turned for turned in face.turned[5]]
    assert up[5] == pytest.approx(0.969, abs=0.002)
    assert up[6] == pytest.approx(1.055, abs=0.002)
    assert face.still_up(5, 6) == 1
    assert face.still_up(5, 1) == pytest.approx(up[1] / up[0])


@pytest.mark.parametrize(
    ("name", "again"),
    [
        ("Huatli, Poet of Unity", {"chapters": 4}),
        ("Ojer Kaslem, Deepest Growth", {"dies": True, "returns": True, "mana": 3}),
        ("Esper Origins", {"chapters": 3, "creature": True}),
        ("Startled Awake", {"creature": True, "buried": True}),
        ("Garland, Knight of Cornelia", {"creature": True, "buried": True}),
        ("Dowsing Device", None),
    ],
)
def test_the_front_comes_back_or_not_as_the_card_says(name, again):
    got = bf.counted(test_card(name)).again
    assert got == (None if again is None else bf.Again(**again))


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # each cast turn's share of seen copies times the first comings of its cell
        # over the games that reach them: .4330 (the games .34) and .2193 (.216)
        ("Startled Awake", 0.411, 0.455),
        ("Garland, Knight of Cornelia", 0.208, 0.231),
    ],
)
def test_the_counted_comings_are_the_arrivals_and_their_body_is_counted_once(
    name, low, high
):
    """A return from the graveyard as the other face comes as often as counted on its
    card; the creature's points are on the body's line and on no second, and the line
    owes no body."""
    assert low < _figure(name, "arrivals", "yours creature") < high
    assert _figure(name, "arrivals", "yours, the arrivals' presence") == 0
    assert _figure(name, "creature body", "yours") > 2.2
    arrives = [
        one
        for one in ac.classify(fm.card_row(test_card(name)))
        if "enters" in one.families
    ]
    assert [one.owed for one in arrives] == [""]


def test_the_comings_of_all_turns_are_the_first_comings_counted():
    """Over the games that reach each own turn, the comings of a copy cast from the hand
    make up its share that ever comes: a share of the copies still out that rises is no
    coming (.770 of an `ever` of .850 before)."""
    cells = json.loads(
        files("mtg_utils").joinpath("data", "back_faces.json").read_text()
    )["cards"]
    # the games that reach each own turn after the cast (count.FIN.json, count.SIR.json)
    reach = {
        "Esper Origins": [1, 0.940, 0.838, 0.716, 0.591, 0.469, 0.348, 0.245, 0.161],
        "Garland, Knight of Cornelia": [
            *(1, 0.939, 0.835, 0.729, 0.612, 0.488, 0.359, 0.242, 0.153),
        ],
        "Startled Awake": [1, 0.704, 0.502, 0.324, 0.200, 0.118, 0.072, 0.037, 0.021],
    }
    for name, on in reach.items():
        cell = next(c for c in cells.values() if c["name"] == name)
        total = sum(a * b for a, b in zip(cell["came"], on, strict=True))
        assert total == pytest.approx(cell["counted"]["ever"], abs=0.011)


def test_a_second_cast_of_a_counted_card_reads_its_front_alone():
    """The cell of Esper Origins counts every coming of its back, the flashback's too."""
    got = vr.card_readout(test_card("Esper Origins"), LIMITED)
    again = {
        f.part for x in got.families if x.family == "second cast" for f in x.figures
    }
    assert again == {
        "second cast (flashback): card draw: yours",
        "second cast (flashback): life: yours",
    }
    assert _figure("Esper Origins", "card draw", "turned over: yours") > 0.3


@pytest.mark.parametrize("name", ["Growing Rites of Itlimoc", "Dowsing Device"])
def test_a_land_behind_is_no_land_drop(name):
    """{T}: Add on a land the card turned over to is mana beyond the land drops."""
    assert _figure(name, "mana", MANA) > 0.4


def test_a_cell_is_read_on_its_one_card():
    cells = json.loads(
        files("mtg_utils").joinpath("data", "back_faces.json").read_text()
    )["cards"]
    assert len(cells) == 30
    assert sum("share" in c for c in cells.values()) == 16
    for cell in cells.values():
        shares = cell.get("share") or cell["came"]
        assert all(0 <= s <= 1 for s in shares)
        assert cell["casts"] > 0
    card = test_card("Dowsing Device")
    assert bf.counted(card).cell == card["oracle_id"]
    assert bf.counted({**card, "oracle_id": "an invented id"}) is None
    assert bf.counted(test_card("Legion's Landing")) is None


@pytest.mark.parametrize(
    ("name", "word"),
    [
        # invariant: a back nobody counted
        ("Legion's Landing", "NO_TURNING"),
        # a Saga's last chapter is a counted kind: what is unread is the land behind it
        ("Welcome to . . .", "SAGA_BEHIND"),
    ],
)
def test_a_card_with_no_cell_keeps_its_word(name, word):
    card = test_card(name)
    words = {one.word for one in opened.open_lines(card).values()}
    assert words == {getattr(opened, word)}


# invariant: day and night turn it, a counted kind, and it is owed by name
def test_a_creature_behind_a_curse_is_owed_and_not_uncounted():
    card = test_card("Curse of Leeches")
    assert opened.open_lines(card) == {}
    rows = ac.classify(fm.card_row(card))
    assert ac.MISSING_BACK in {one.owed for one in rows}


@pytest.mark.parametrize(
    ("board", "steps", "low", "high"),
    [
        # its first three own end steps while it is out: 1.816, 1.538 and 1.709 a seen
        # copy (hand.py, `five`), one card or one Human each. Then +1/+1 on the 1.064,
        # .916 and 1.429 own turns after them: 2.76, 1.59 and 3.57 points at Glorious
        # Anthem's mean turn (7.475 on 2.880), and later turns hold more creatures
        (LIMITED, 1.816, 1.85, 2.38),  # the step on the same creature, 2026-12-25
        (BRAWL, 1.538, 1.04, 1.37),  # the step on the same creature, 2026-12-25
        (COMMANDER, 1.709, 2.47, 3.29),  # the step on the same creature, 2026-12-25
    ],
)
def test_a_turning_the_card_fixes_is_read_by_rule(board, steps, low, high):
    """An invitation counter at each of your end steps, and at the third it turns: of the
    copies still out none, none, then all, and the back counts from the turn after."""
    name = "Wedding Announcement"
    front = faces.reads(test_card(name), board)[0]
    assert front.board.face.turned[3][:5] == (0, 0, 0, 1, 1)
    lines = _figure(name, "card draw", "yours", board)
    lines += _figure(name, "tokens", "yours", board)
    assert lines == pytest.approx(steps, rel=0.03)
    assert low < _figure(name, "boosts", "turned over: yours", board) < high
    assert opened.open_lines(test_card(name)) == {}


@pytest.mark.parametrize(
    "name",
    ["Dowsing Device", "Huatli, Poet of Unity", "Ojer Kaslem, Deepest Growth"],
)
def test_no_line_of_a_counted_card_stays_open(name):
    card = test_card(name)
    assert opened.open_lines(card) == {}
    assert ac.card_class(ac.classify(fm.card_row(card))) == "covered"


@pytest.mark.parametrize(
    ("board", "low", "high"),
    [
        # "Sacrifice three other creatures" for each of its .2617, .1910 and .2330
        # comings a seen copy: .785, .573 and .699 (hand.py, `three`)
        (LIMITED, 0.746, 0.824),
        (BRAWL, 0.545, 0.601),
        (COMMANDER, 0.665, 0.733),
    ],
)
def test_the_price_of_a_counted_turning_is_paid_as_often_as_it_turns(board, low, high):
    assert low < _figure("Elesh Norn", "removal", "yours: paid", board) < high


def test_a_cards_own_return_answers_for_no_other_card_of_its_line():
    """ "Put all creature cards from all graveyards onto the battlefield under your
    control. Exile this Saga, then return it": two returns on one line, and the figure
    of the Saga's own reads nothing of the graveyards (which have no number): their
    word leaves the line open. The Saga's own exile and return are the event the line
    is learned by (``re-entered``)."""
    card = test_card("Sheoldred")
    rows = ac.classify(fm.card_row(card))
    assert [one.silent for one in rows if one.silent] == [(answers.BESIDE_ITS_OWN,)]
    assert ac.card_class(rows) == "partly"
    # one return alone is answered by its own figure (Vorinclex's chapter waits for
    # the count of its fights' own dead, and for that alone)
    for name, waits in (("Elesh Norn", []), ("Vorinclex", [("Fight",)])):
        rows = ac.classify(fm.card_row(test_card(name)))
        assert [one.silent for one in rows if one.silent] == waits


@pytest.mark.parametrize("board", [BRAWL, COMMANDER])
def test_the_other_boards_carry_the_counted_shares(board):
    assert 0.35 < _figure("Dowsing Device", "mana", MANA, board) < 0.55


def test_an_answer_behind_counts_as_often_as_it_comes():
    """The tuner's removal count: "each opponent sacrifices a nonland permanent" on a
    7/7 that is up in few games is no whole answer a game."""
    got = roles.removals_a_game(test_card("Throne of the Grim Captain"), LIMITED)
    assert 0 < got < 0.1
