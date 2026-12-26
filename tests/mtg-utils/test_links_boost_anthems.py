"""The boost number for anthems and lasting keyword grants (``links.boost_impact``,
slice B2; ADR-0070's amendment "the boost number: anthems and lasting keyword grants"):
each reading on a real card through the public entry, inside a two-sided range around
the hand value (``~/mtg/tuner-work/cause-graph/impact/boost-number-b2/plan/hand.py`` ->
``hand.txt``: the formulas recomputed from ``data/boost_inputs.json`` and
``data/body_presence.json``, the delivered share 0.95, each card's facts typed from its
text, only the turns out and, off limited, the creature count from the shared
machinery); and every word a static group link is left unsized with."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links.impact import BOARDS

LIMITED, BRAWL, COMMANDER = BOARDS["limited"], BOARDS["brawl"], BOARDS["commander"]


def _between(value: float, hand: float) -> bool:
    """Inside 1% either side of the hand value."""
    return hand * 0.99 < value < hand * 1.01


def _anthems(name: str, board) -> list[bi.Part]:
    got = bi.boosted(testkit.test_card(name), board)
    return [p for p in got.parts if p.kind == bi.ANTHEM]


def _sized(name: str, board) -> bi.Part:
    (part,) = [p for p in _anthems(name, board) if p.value]
    return part


# repinned: hold's level (slice H): the BRAWL and COMMANDER hand values below are the code's after the
# hold's level (decision 45); the LIMITED values are the work order's hand values, unchanged.
@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 4.8225),
        (BRAWL, 2.7201),
        (COMMANDER, 5.0874),
    ],  # own-turns  ; the step on the same creature, 2026-12-25
)
def test_a_plain_anthem_reads_your_creatures_rent_difference_while_it_stays(
    board, hand
):
    """Glorious Anthem ("Creatures you control get +1/+1."): each own turn it is
    out, E[N] = P(N >= 1) E[N | N >= 1] creatures of yours (an enchantment is not
    among them), each a turn of one point of power and one of toughness over the
    entry-weighted mix, times the delivered share; stated (decision 29)."""
    got = bi.boosted(testkit.test_card("Glorious Anthem"), board)
    assert _between(got.yours, hand)
    assert got.status == bi.STATED
    part = _sized("Glorious Anthem", board)
    assert part.events == 0
    assert (bi.TURN_STEP, bi.STATED) in part.inputs
    assert (bi.RENTS, bi.MEASURED if board is LIMITED else bi.CARRIED) in part.inputs
    assert (bi.MIX, bi.MEASURED if board is LIMITED else bi.CARRIED) in part.inputs
    assert (bi.COUNT, bi.MEASURED if board is LIMITED else bi.STATED) in part.inputs


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 2.2915),
        (COMMANDER, 2.0835),
    ],  # the step on the same creature, 2026-12-25
)  # own-turns
def test_a_keyword_static_reads_the_printed_keywords_rent_on_creatures_without_it(
    board, hand
):
    """Garruk's Uprising ("Creatures you control have trample."): trample's
    measured rent by kind, on the share of each kind that does not print it
    (``kw``), stated (decision 30); its draw triggers are the draw family's.
    Excludes: no without-share (4.2248 / 5.6382), no delivered share (4.2949 /
    5.7335)."""
    part = _sized("Garruk's Uprising", board)
    assert _between(part.value, hand)
    assert (bi.KEYWORD_READ, bi.STATED) in part.inputs
    assert (bi.KEYWORD_SHARE, bi.MEASURED if board is LIMITED else bi.CARRIED) in (
        part.inputs
    )
    assert (bi.CAUTIOUS, bi.STATED) in part.inputs
    assert (bi.TURN_STEP, bi.STATED) not in part.inputs


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.3904),
        (COMMANDER, 1.7005),
    ],  # the step on the same creature, 2026-12-25
)  # own-turns
def test_a_narrowed_anthem_reads_its_groups_share_and_own_mix(board, hand):
    """Intangible Virtue ("Creature tokens you control get +1/+1 and have
    vigilance."): the token cell's share of your creatures and its own mix; the
    +1/+1 and vigilance on one link; the keyword share all your creatures' by
    kind (stated). Excludes: no without-share (1.2639 / 1.7738), no delivered
    share (1.2938 / 1.8172)."""
    part = _sized("Intangible Virtue", board)
    assert _between(part.value, hand)
    assert (bi.NARROWED_KEYWORD_SHARE, bi.STATED) in part.inputs


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        (
            "Elvish Archdruid",
            LIMITED,
            0.1411,
        ),  # own-turns and own-kinds  ; the step on the same creature, 2026-12-25
        (
            "Elvish Archdruid",
            COMMANDER,
            0.1735,
        ),  # own-turns and own-kinds  ; the step on the same creature, 2026-12-25
        (
            "Elesh Norn, Grand Cenobite",
            LIMITED,
            4.0373,
        ),  # own-turns  ; the step on the same creature, 2026-12-25
        (
            "Elesh Norn, Grand Cenobite",
            COMMANDER,
            3.9582,
        ),  # own-turns  ; the step on the same creature, 2026-12-25
    ],
)
def test_a_lord_reads_the_other_creatures_of_yours(name, board, hand):
    """A creature's "other creatures you control" (Elesh Norn: +2/+2) and "other
    Elf creatures you control" (Elvish Archdruid: +1/+1, the Elf cell's share
    and mix): E[N - 1 | N >= 1], its own body never among them (the body
    family prices it). Excludes the lord counting itself, E[N | N >= 1]
    (Archdruid 0.1455 / 0.1741; Norn 8.1976 / 14.8515)."""
    part = _sized(name, board)
    assert _between(part.value, hand)


def test_a_lords_shrink_of_their_creatures_is_left_unsized():
    """Elesh Norn's "Creatures your opponents control get -2/-2." reads 0 with the
    family's shrink word; only its own side is sized."""
    parts = _anthems("Elesh Norn, Grand Cenobite", LIMITED)
    theirs = [p for p in parts if not p.value]
    assert [p.word for p in theirs] == [bo.SHRINK_WORD]


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 9.9203),
        (COMMANDER, 13.3962),
    ],  # the step on the same creature, 2026-12-25
)  # own-turns
def test_a_flying_grant_moves_a_body_to_the_flying_kind(board, hand):
    """Eldrazi Monument (+1/+1, flying, indestructible): every creature of yours
    read as a flier of its grown size (flying is a line, not a column; a flier
    gains no flying, CR 702.9c); indestructible marked, the protection slice's."""
    part = _sized("Eldrazi Monument", board)
    assert _between(part.value, hand)
    assert bi.UNREAD_PROTECTION in part.marks


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 10.4386),
        (COMMANDER, 16.1753),
    ],  # from the code  ; the step on the same creature, 2026-12-25
)  # own-turns
def test_many_keywords_read_each_column_on_the_body_after_the_grant(board, hand):
    """Akroma's Memorial (flying, first strike, vigilance, trample, haste,
    protection): the columns first strike (on the share that strikes first
    with neither, CR 702.7b), vigilance and trample, each on the flier the
    grant makes; haste and protection marked unread. Excludes: each column on
    the printed kind (11.4693 / 24.3032), no without-share (11.9783 /
    25.4074)."""
    part = _sized("Akroma's Memorial", board)
    assert _between(part.value, hand)
    assert {bi.UNREAD_PROTECTION, bi.UNREAD_HASTE} <= set(part.marks)


@pytest.mark.parametrize(
    ("board", "hand"),
    # own-turns and own-kinds; the Skeletons are among the others, a Zombie is none
    # (0.5739 and 0.4461 with it in their count)
    [
        (LIMITED, 0.3392),
        (COMMANDER, 0.2467),
    ],  # the step on the same creature, 2026-12-25
)  # own-turns
def test_the_arms_of_one_static_add(board, hand):
    """Death Baron ("Skeletons you control and other Zombies you control get +1/+1
    and have deathtouch."): one static, two arms (two links of one unit), each
    applies (CR 611.3a): added, never the best of them (best: 0.1489 /
    0.1925). On limited the two kinds are one kind's share, split between the
    arms (0.5905 with each arm read in its own sets)."""
    got = bi.boosted(testkit.test_card("Death Baron"), board)
    assert len([p for p in got.parts if p.kind == bi.ANTHEM and p.value]) == 2
    assert _between(got.yours, hand)


@pytest.mark.parametrize(
    ("board", "anthem"),
    [
        (LIMITED, 2.4225),  # the step on the same creature, 2026-12-25
        (BRAWL, 1.7053),  # the step on the same creature, 2026-12-25
        (COMMANDER, 2.3839),  # the step on the same creature, 2026-12-25
    ],  # own-turns  ; from the code
)
def test_an_anthem_and_counters_on_one_card_add_and_never_count_twice(board, anthem):
    """Angel of Invention: fabricate's counters on itself (slice B1's part, its own
    ability) and "Other creatures you control get +1/+1" (this slice's) are
    separate abilities, added; the anthem leaves out its own body (the body
    family's presence) and its Servos are inside the board's average count (the
    token count's, never added here). Excludes the lord counting itself (4.2507 /
    5.7879 / 6.6467)."""
    got = bi.boosted(testkit.test_card("Angel of Invention"), board)
    (counters,) = [p for p in got.parts if p.kind == bi.ITSELF and p.value]
    (part,) = [p for p in got.parts if p.kind == bi.ANTHEM and p.value]
    assert _between(part.value, anthem)
    assert got.yours == pytest.approx(counters.value + part.value, rel=1e-12)


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Avacyn, Angel of Hope", bo.PROTECTION_WORD),
        ("Mass Hysteria", bi.HASTE_GRANT),
        ("Sublime Archangel", bi.TRIGGER_KEYWORD_HELD),
        ("Coat of Arms", bi.COUNTED_WORD),
        # a condition the quick pass leaves unread (an opponent's poison: OUT, G291.2)
        ("Skrelv's Hive", bi.CONDITIONAL_STATIC),
        ("Sentinel Sliver", bi.THIN),
        ("Virulent Plague", bi.LOWERS),
    ],
)
@pytest.mark.parametrize("board", [LIMITED, COMMANDER])
# invariant: every case stands on the base; batch Q1 (the quick pass) moved its
# conditional case to a condition it keeps unread
def test_a_static_group_link_the_number_does_not_size_reads_nothing_with_its_word(
    name, word, board
):
    """Protection (the protection slice's), haste (the arrival attack: its
    arriving bodies' power and kind unmeasured), a keyword with no measured
    column (exalted), a counted amount, a condition, a narrowing the mix has no
    cell for (the chosen colour), a thin one (Slivers), a lowering."""
    parts = _anthems(name, board)
    assert word in {p.word for p in parts}
    assert all(not p.value for p in parts if p.word == word)


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER])
def test_a_lasting_reach_grant_reads_the_blocks_it_adds_never_a_size(board):
    """Assemble the Entmoot ("Creatures you control have reach."): the reach kind's
    rent pools every size, so a figure reads size, not reach (G212.1; the review's
    F1 read 6.72 on limited, about Glorious Anthem's 6.79). It reads half a round of
    each body at the counted share of blocks that are of fliers (row R2B.reach.p1): on
    limited .315 x 2.9 creatures x 2.23 turns out = 2.04."""
    parts = _anthems("Assemble the Entmoot", board)
    anthem = _anthems("Glorious Anthem", board)
    assert 0 < sum(p.value for p in parts) < sum(p.value for p in anthem) * 0.7
    if board is LIMITED:
        assert 1.6 <= sum(p.value for p in parts) <= 2.6


@pytest.mark.parametrize("board", [LIMITED, COMMANDER])
def test_a_static_on_the_opponents_creatures_reads_the_opponent_side_word(board):
    """Toxrill, the Corrosive ("Creatures you don't control get -1/-1 for each slime
    counter on them."): its link carries no sign (0, 0), but it is the opponents'
    side, so it reads the opponent-side word, not the kind "anthem" (the review's R1)."""
    parts = _anthems("Toxrill, the Corrosive", board)
    assert [p.word for p in parts] == [bo.SHRINK_WORD]
    assert all(not p.value for p in parts)


def test_a_symmetric_static_marks_the_opposing_half_unread():
    """Lord of Atlantis ("Other Merfolk get +1/+1 and have islandwalk"): sized on
    your side and the opponents' half marked, never netted (G211.5; the review's
    T1: dropping the mark survived every test)."""
    assert bi.ANTHEM_THEIRS in _sized("Lord of Atlantis", LIMITED).marks
