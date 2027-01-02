"""The boost number for +1/+1 counters (``links.boost_impact``; ADR-0070's amendment
"the boost number: +1/+1 counters"): each kind on a real card through the public
entry, inside a two-sided range around the hand value
(``~/mtg/tuner-work/cause-graph/impact/boost-number-b1/hand.py`` -> ``hand.txt``:
the formulas recomputed from ``data/boost_inputs.json`` and
``data/body_presence.json``, the delivered share 0.95, the uses and turns out from
the shared machinery); and three links left unsized, each with its word."""

from __future__ import annotations

import ast
import inspect
import pathlib
from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links.impact import BOARDS

LIMITED, COMMANDER = BOARDS["limited"], BOARDS["commander"]


def _between(value: float, hand: float) -> bool:
    """Inside 1% either side of the hand value."""
    return hand * 0.99 < value < hand * 1.01


def _sized(name: str, board) -> bi.Part:
    (part,) = [p for p in bi.boosted(testkit.test_card(name), board).parts if p.value]
    return part


@pytest.mark.parametrize(
    ("board", "hand", "events"),
    [
        (LIMITED, 4.932, 2.6323),  # the step on the same creature, 2026-12-25
        (COMMANDER, 4.1439, 2.2725),  # the step on the same creature, 2026-12-25
    ],  # repinned: hold's level (slice H); the combat step before the attack
)
def test_a_counter_on_target_creature_you_control_lands_on_an_average_creature(
    board, hand, events
):
    """Luminarch Aspirant: one counter at each of your combats on a fresh average
    creature of yours (the owner's decision 32): the board-weighted mix's own
    step, times 1 (it can target itself), its uses, the delivered share;
    stated (decision 29); the counters placed beside, INFO."""
    got = bi.boosted(testkit.test_card("Luminarch Aspirant"), board)
    assert _between(got.yours, hand)
    assert _between(got.events, events)
    assert got.status == bi.STATED
    (part,) = got.parts
    assert part.kind == bi.ANOTHER
    assert (bi.STEP, bi.STATED) in part.inputs
    assert (bi.MIX, bi.MEASURED if board is LIMITED else bi.CARRIED) in part.inputs


@pytest.mark.parametrize(
    ("board", "hand", "events"),
    [
        (
            LIMITED,
            1.0832,
            0.5745,
        ),  # own-turns  ; from the code  ; from the code  ; the step on the same creature, 2026-12-25
        (
            COMMANDER,
            0.7225,
            0.3864,
        ),  # own-turns  ; the step on the same creature, 2026-12-25
    ],  # repinned: hold's level (slice H)
)
def test_a_counter_on_another_target_creature_reads_the_chance_there_is_another(
    board, hand, events
):
    """Will Riker, Assuming Command: "When Will Riker enters, put a +1/+1 counter on
    another target creature you control." Its own trigger saying ANOTHER: the
    chance there is one, P(N >= 2 | N >= 1), times the board-weighted mix's
    own step, its one use, the delivered share
    (``impact/boost-number-b1/fix-round/hand2.py``). Read as any creature (n = 1)
    it would be about twice this (the review's mutation M2)."""
    got = bi.boosted(testkit.test_card("Will Riker, Assuming Command"), board)
    (part,) = got.parts
    assert part.kind == bi.ANOTHER
    assert _between(part.value, hand)
    assert _between(part.events, events)


@pytest.mark.parametrize(
    ("board", "hand", "events"),
    [
        (
            LIMITED,
            0.5678,
            0.2907,
        ),  # own-turns and own-kinds  ; the step on the same creature, 2026-12-25
        (
            COMMANDER,
            0.3843,
            0.21795,
        ),  # own-turns and own-kinds  ; the step on the same creature, 2026-12-25
    ],  # repinned: hold's level (slice H)
)
def test_a_narrowed_group_reads_its_own_cells_share_and_mix(board, hand, events):
    """Thalia's Lieutenant: "When this creature enters, put a +1/+1 counter on each
    other Human you control." A group narrowed to a creature type: E[N - 1 | N >=
    1] (its own ability, "other") times the Human cell's share, each at the Human
    cell's own mix (``hand2.py``). Its second link is a counter on itself."""
    got = bi.boosted(testkit.test_card("Thalia's Lieutenant"), board)
    (part,) = (p for p in got.parts if p.value and p.kind == bi.GROUP)
    assert _between(part.value, hand)
    assert _between(part.events, events)
    # its own counters at each Human that enters: the uncounted event's rate (row R1.3)
    assert bi.REPEATS_UNREAD not in got.words


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 3.3080),
        (COMMANDER, 2.6541),
    ],  # own-turns  ; the step on the same creature, 2026-12-25
)  # repinned: hold's level (slice H)
def test_a_counter_on_each_creature_you_control_reads_the_count_and_the_entry_mix(
    board, hand
):
    """Basri's Solidarity: a sorcery, so P(N >= 1) E[N | N >= 1] creatures, each at
    the entry-weighted mix's own step."""
    part = _sized("Basri's Solidarity", board)
    assert part.kind == bi.GROUP
    assert _between(part.value, hand)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.2672),
        (COMMANDER, 1.0194),
    ],  # own-turns  ; the step on the same creature, 2026-12-25
)  # repinned: hold's level (slice H)
def test_a_creature_entering_with_counters_is_that_much_larger(board, hand):
    """Gruul Spellbreaker: riot read as its counter (G210): a 3/3 entering with a
    +1/+1 counter, both points past size 6, at each arrival turn's stocks; its
    own replacement, no delivered share (``fix-round/hand2.py``)."""
    part = _sized("Gruul Spellbreaker", board)
    assert part.kind == bi.ENTERS
    assert _between(part.value, hand)


@pytest.mark.parametrize("name", ["Triskelion", "Undergrowth Champion"])
def test_a_card_that_spends_its_own_counters_leaves_them_unsized(name):
    """Triskelion ("This creature enters with three +1/+1 counters on it. Remove a
    +1/+1 counter from this creature: It deals 1 damage to any target.": a cost)
    and Undergrowth Champion ("If damage would be dealt to this creature while it
    has a +1/+1 counter on it, prevent that damage and remove a +1/+1 counter from
    this creature. Landfall — Whenever a land you control enters, put a +1/+1
    counter on this creature.": an effect): the counters it puts on itself are
    spent, so their stay is not read (G210): 0 with the word."""
    got = bi.boosted(testkit.test_card(name), LIMITED)
    assert bi.SPENT in got.words
    assert not got.yours


def test_a_card_that_keeps_its_counters_is_sized_as_before():
    """Luminarch Aspirant removes no counter of its own: its link reads as the
    first test's, no word."""
    got = bi.boosted(testkit.test_card("Luminarch Aspirant"), LIMITED)
    assert _between(got.yours, 4.932)  # the step on the same creature, 2026-12-25
    assert not got.words


# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (replace(LIMITED, own_counts=False), 3.3706),
        (COMMANDER, 3.000),
    ],  # the step on the same creature, 2026-12-25
)  # repinned: hold's level (slice H)
def test_a_repeating_self_grower_adds_each_counter(board, hand):
    """Warden of the Grove: a 2/2 with a counter at each of your end steps: the
    first two are worth their two points whole, those past size 6 less, over each
    arrival's placements."""
    part = _sized("Warden of the Grove", board)
    assert part.kind == bi.ITSELF
    assert _between(part.value, hand)


# invariant: the cases the slice re-pinned stand on the stack's base too
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Kalonian Hydra", bi.ITS_BODY),
    ],
)
def test_a_link_the_number_does_not_size_reads_nothing_with_its_word(name, word):
    """A doubling (the counters already there unread); a 0/0 body (the body
    family's unread kind)."""
    got = bi.boosted(testkit.test_card(name), LIMITED)
    assert word in got.words
    assert all(not p.value for p in got.parts if p.word == word)


def test_the_code_holds_no_input_number_of_its_own():
    """Every number the boost number reads comes from the data files or the
    ``Board``: the module's only numeric literals are 0 and 1."""
    tree = ast.parse(inspect.getsource(bi))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


def test_nothing_reads_the_number():
    """Read by nothing on the swap loop's path: the families registry reads it for
    the proof kit's coverage rows and the value readout (``deck-tune --values``)."""
    root = pathlib.Path(inspect.getfile(bi)).parents[2]
    readers = sorted(
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if path.name != "boost_impact.py"
        and ("boost_impact" in path.read_text(encoding="utf-8"))
    )
    # the one-turn ability number (slice B5) reads its reaches and rents (itself
    # read by nothing on that path)
    # the coverage classes read this module's WORDS, never a figure (the quick pass's Q0)
    # the trick number reads its narrowed-pick word (the quick pass's Q2 fix round)
    # a made token's body and own boost (rows TK.1 to TK.3)
    assert readers == [
        "_analysis/links/ability_boost_impact.py",
        "_analysis/links/ability_classes.py",
        # a copy reads the board's mix of creatures (row BF.3)
        "_analysis/links/animated.py",
        # names the word of no use on the closed list (G745): no figure
        "_analysis/links/answers.py",
        # the step of the counters a creature arrives with
        "_analysis/links/arriving_bodies.py",
        # what a sneaked creature's own statics give it as it comes: no worth
        "_analysis/links/body_presence.py",
        # a cut held for a second spell reads the event rates: no number of the file
        "_analysis/links/cost_impact.py",
        # flying's share of the creatures that enter ("unless you discard a creature
        # card with flying")
        "_analysis/links/draw_impact.py",
        # the counted chance of what an event's condition asks (``holding``)
        "_analysis/links/effect_events_impact.py",
        # which rule sizes a boost, for the word the sheet says of its event: no figure
        "_analysis/links/errs.py",
        # how often a prepared spell's second-of-an-event line goes off (row PS.1)
        "_analysis/links/faces.py",
        "_analysis/links/families.py",
        "_analysis/links/fed.py",
        # who is of a kind, and how often an event comes: no number of the file
        "_analysis/links/gates.py",
        # the chance of a kind reads its input file (batch B8)
        "_analysis/links/grown.py",
        "_analysis/links/having.py",
        # the amount a life link counts: its levels, the graveyard's mean card
        "_analysis/links/how_many.py",
        "_analysis/links/how_often.py",
        # how long a made token stays (``token_stay``): its own trigger's turns
        "_analysis/links/impact.py",
        # the turns a Case is solved on, for a line of it that is no boost: no figure
        "_analysis/links/learned.py",
        # the locked body is read on the same mix of a board's creatures (batch B3)
        # an enduring story counted for a line learned by its turns
        "_analysis/links/lock_impact.py",
        "_analysis/links/made_body_impact.py",
        # reads the one-turn module's price WORD: what an uncounted price gives up
        # p3-boosts-1: a body's other shape for good and its stock (new_shape)
        "_analysis/links/new_shape.py",
        # the rate of the event an Nth counter waits for
        "_analysis/links/nth_event.py",
        "_analysis/links/paid.py",
        # whether a line's boost gains life beside its points: no price is held under them
        "_analysis/links/prices.py",
        "_analysis/links/protection.py",
        "_analysis/links/protection_impact.py",
        # whom an ability's save reaches (batch B9)
        "_analysis/links/save_impact.py",
        "_analysis/links/takes_impact.py",
        "_analysis/links/token_body_impact.py",
        # who is of a kind, what a card states, the event rates: no number of the file
        "_analysis/links/token_counts.py",
        "_analysis/links/trick_impact.py",
        # the uses of a counter other cards set off, for the word LOW beside its count
        "_analysis/value_readout.py",
    ]


# invariant: what stays unread, or takes no event count, is so on the base too
def test_a_repeating_trigger_with_no_rate_reads_an_uncounted_event():
    """A creature type no file counts is read at the board's stated rate of any other
    event (row R1.3), no longer left with the repeats' word."""
    caller = bi.boosted(testkit.test_card("Valley Mightcaller"), LIMITED)
    assert not [p for p in caller.parts if p.word == bi.REPEATS_UNREAD]
    assert [p.status for p in caller.parts if p.value] == ["quick pass"]
