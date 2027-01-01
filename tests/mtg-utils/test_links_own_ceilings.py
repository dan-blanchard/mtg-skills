"""A line that asks what else its player has, on limited: read at its own logged uses
times the average deck's share of the thing it asks for over its players' (ADR-0070's
amendment "a line that asks for others is read at the average deck's share"). The figures
of the table were worked by hand from the two counts (what the average deck has, what the
decks that hold the card have) before the code was asked.
"""

from __future__ import annotations

import math

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import gates, paid
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BOARDS, Board
from mtg_utils._analysis.value_readout import card_readout

#: Limited with the cards' own logged uses.
LIMITED = BOARDS["limited"]
#: What of a use is delivered in time.
IN_TIME = 0.95


def figure(name: str, family: str, part: str, board: Board = LIMITED) -> float:
    """One part of a card's figures in the readout, 0 where it has none."""
    return sum(
        one.value
        for one in fm.figures_of(
            fm.by_name(family), testkit.test_card(name), board, None
        )
        if one.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "wanted"),
    [
        # "{T}: Scry 2. Activate only if you control a legendary creature": one is out on
        # .475 of the average deck's turns, on .517 of its players'; two cards looked at
        # are half a card
        ("Rivendell", "draw", "yours", 0.635 * 0.918 * 0.5),
        # "Draw a card. Activate only if you attacked with two or more creatures": .340
        # and .359
        ("Minas Tirith", "draw", "yours", 0.669 * 0.946),
        # "Activate only if you control a creature with power 4 or greater": .399, .449
        ("Bonders' Enclave", "draw", "yours", 0.850 * 0.888),
        # "if mana from a Treasure was spent to cast it": one is out on .194 and .328
        ("Hired Hexblade", "draw", "yours", 0.440 * 0.590),
        # two untapped artifacts or creatures to tap: its players have 2.05 such pairs,
        # anyone 2.02, so the count stands
        ("Sunshot Militia", "life", "theirs", 2.898),
        # another creature or a Treasure given up: 3.35 and 3.46, so the count stands
        ("Skullport Merchant", "draw", "yours", 1.190),
        # another creature or an artifact: 3.54 and 3.26
        ("Stormclaw Rager", "draw", "yours", 1.122),
        # "Activate only if you sacrificed an artifact this turn": .897 of the turns
        ("Detective's Satchel", "body", "yours", 1.821 * 0.897 / IN_TIME),
        # three to tap: 1.33 times so many and 1.21
        ("Warden of the Inner Sky", "boost", "counters placed", 2.130 * 0.909),
    ],
)
def test_a_line_that_asks_for_others_comes_at_the_average_decks_share(
    name, family, part, wanted
):
    assert figure(name, family, part) == pytest.approx(wanted * IN_TIME, rel=0.02)


@pytest.mark.parametrize(
    ("name", "wanted", "why"),
    [
        ("Agency Coroner", 0.314, "ours, .280, is under what its holders did"),
        ("Umbral Collar Zealot", 0.874, "ours, between .860 and .982"),
        ("Sanguine Spy", 0.454, "ours is over .392 x 1.159, the most"),
    ],
)
def test_holders_with_less_than_anyone_give_a_least_and_a_most(name, wanted, why):
    """Decks that give creatures up have fewer than the average one: their count is what
    was done with less, so the line comes no less often; the product is the most, and
    our own figure stands between the two (G806)."""
    card = testkit.test_card(name)
    (link, *_more) = [
        one for one in card_leave_links(card, "you") if paid.is_payment(one)
    ]
    leave = fm.by_name("leave")
    used = fm.times_used(leave, card, link, "yours", LIMITED)
    assert used == pytest.approx(wanted, abs=0.002), why


def test_a_count_that_is_the_least_keeps_its_own_turns():
    """Haunt of the Dead Marshes came back .543 times a copy, in decks that had a
    legendary creature on fewer turns than the average one, and late: on the turns its
    log says."""
    (line,) = _entry("Haunt of the Dead Marshes")["lines"].values()
    came = figure("Haunt of the Dead Marshes", "enters", "yours creature")
    assert came == pytest.approx(math.fsum(line["uses"]), abs=0.001)
    presence = "yours, the arrivals' presence"
    points = figure("Haunt of the Dead Marshes", "enters", presence)
    assert points / came < 5  # 5.6 on the turns our own reading has it


def test_a_price_is_paid_as_often_as_what_it_buys():
    """Skullport Merchant gives a creature or a Treasure up for each card (G793)."""
    name = "Skullport Merchant"
    paid = figure(name, "leave", "yours: paid")
    paid += figure(name, "leave", "yours: paid token")
    assert paid == pytest.approx(1.190, abs=0.005)


def test_what_turns_a_card_over_is_paid_as_often_as_it_turned():
    """Westvale Abbey gives five creatures up to be its back, .228 times a copy, and five
    are there as often in every deck: ours were .055 beside a back that stood by it."""
    name = "Westvale Abbey // Ormendahl, Profane Prince"
    assert figure(name, "leave", "yours: paid") == pytest.approx(5 * 0.228, abs=0.005)


def test_a_share_that_is_as_large_in_every_deck_leaves_the_count():
    """The file's mark is ``own`` where the holders have no more of the thing than anyone
    (within a twentieth), and keeps who sets the line off; every other share stands
    beside its count, and only there does the reading take it."""
    lines = [
        line for one in oc.table()["cards"].values() for line in one["lines"].values()
    ]
    shares = [line["average"] for line in lines if "average" in line]
    assert len(shares) > 200
    assert not [n for n in shares if not n or 0.95 <= n <= 1.05]
    assert {line["mark"] for line in lines if "average" in line} == {oc.CEILING}
    same = [line for line in lines if (line["mark"], line.get("set_off")) == SAME]
    assert len(same) > 100


#: The mark of a count that stands though the line asks what else its player has.
SAME = (oc.OWN, oc.CEILING)


def _entry(name: str) -> dict:
    return oc.table()["cards"][testkit.test_card(name)["oracle_id"]]


def test_the_uses_a_reading_takes_hold_the_share():
    use = oc.use(testkit.test_card("Rivendell"), "Rivendell|1")
    (line,) = _entry("Rivendell")["lines"].values()
    assert use is not None
    assert (use.mark, use.set_off, use.average) == (oc.OWN, oc.CEILING, 0.918)
    assert use.uses == pytest.approx([n * 0.918 for n in line["uses"]])


def test_a_sheet_says_the_count_and_the_share():
    said = str(card_readout(testkit.test_card("Rivendell"), LIMITED))
    assert "counted: 0.63 a copy, read at 0.92 of it" in said
    said = str(card_readout(testkit.test_card("Agency Coroner"), LIMITED))
    assert "counted: 0.31 a copy, the least it is read at, 1.19 of it the most" in said


# invariant: these three stand; Lord Skitter's Blessing stood here too, and its own Role
# now answers what it waits for
@pytest.mark.parametrize(
    "name",
    [
        "Essence Anchor",  # a token, "if a card left your graveyard this turn"
        "Scurry of Gremlins",  # a boost, four energy
        "Roil Cartographer",  # cards, six energy
    ],
)
def test_a_count_nobody_could_scale_is_said_beside_a_low_reading(name):
    assert "LOW: counted " in str(card_readout(testkit.test_card(name), LIMITED))


# invariant: the word of a cap on tokens is not said of what other cards set off
def test_the_tokens_of_a_line_other_cards_set_off_say_no_such_word():
    """Akroan Crusader's Soldiers, "whenever you cast a spell that targets ~": .99 a
    copy counted, .17 read. The sheet does not say so of tokens yet (the backlog)."""
    said = str(card_readout(testkit.test_card("Akroan Crusader"), LIMITED))
    assert "LOW: counted " not in said


def _readings(card: dict) -> dict[str, tuple[float, float, str]]:
    """Of each counted line of ``card`` that asks what else its player has: the most uses
    a number of its reads, those its count allows, the word of its sheet."""
    from mtg_utils._analysis import value_readout as vr

    out: dict[str, tuple[float, float, str]] = {}
    for fam in (one for one in fm.FAMILIES if one.counted is not None):
        for side in fam.sides:
            for link in fam.counted(card, side):
                own = getattr(oc.where_read(card, link, LIMITED), "own_use", None)
                if own is None or own.set_off != oc.CEILING or own.mark == oc.AT_LEAST:
                    continue
                used = fm.times_used(fam, card, link, side, LIMITED)
                if used is None or (at := gates.unit_of(card, link)) is None:
                    continue
                line = f"{at[0].name}|{at[1]}"
                most, _allowed, said = out.get(line, (0.0, 0.0, ""))
                allowed = math.fsum(own.uses) * own.taken
                word = vr._read_low(fam, card, link, side, LIMITED)
                out[line] = (max(most, used), allowed, said or word)
    return out


def test_no_line_stands_under_half_of_its_scaled_count_without_a_word():
    """Every card of the snapshot whose line asks for others: a number reads it at half
    of the uses the average deck would have of it at the least, or its sheet says LOW."""
    seen, silent = 0, []
    for card in testkit.snapshot_records():
        if oc.of(card) is None:
            continue
        for line, (used, allowed, said) in _readings(card).items():
            seen += 1
            if used < allowed / 2 and not said:
                silent.append((line, round(used, 3), round(allowed, 3)))
    assert seen > 100
    assert not silent
