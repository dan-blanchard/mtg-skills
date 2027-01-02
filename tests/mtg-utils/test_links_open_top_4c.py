"""Slice open-top-4c: counters doubled by what is there, a body's state, events and
learned lines (ADR-0070's amendment of the same name). Each range stands round a figure
worked by hand."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links.boost_impact import SOLVED_STATED
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.ways import as_cast
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.trees import trees_for

COUNTED = BOARDS["limited"]
PLACED = "counters placed"


def _figures(name: str, family: str) -> dict[str, float]:
    return {
        one.part: one.value
        for read in card_readout(testkit.test_card(name), COUNTED).families
        if read.family == family
        for one in read.figures
    }


# ── counters doubled (CR 701.10e) ─────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "part", "low", "high"),
    [
        # .40 uses, each doubling the two counters of its own Incubator token
        ("Elvish Vatkeeper", "yours", 0.7, 1.3),
        ("Elvish Vatkeeper", PLACED, 0.65, 0.9),
        # .48 uses x the 1.5 to 2.2 his landfall has laid, beside the 2.98 it lays
        ("Bristly Bill, Spine Sower", "yours", 3.9, 4.5),
        # 1, 2, 4, 8 ... at 1.69 landfalls a copy, on a creature that came with one:
        # 5.5 to 6.5 by hand, with no more than a player's twenty life on it
        ("Mossborn Hydra", PLACED, 5.2, 6.8),
        # one put and doubled, where the same creature has some of the attack before
        ("Sazh Katzroy", PLACED, 1.9, 2.5),
        ("Turtle Van", PLACED, 2.3, 2.9),
        # what the combats before laid is doubled at a later step
        ("Ornery Tumblewagg", PLACED, 3.1, 3.8),
        # put and doubled by one spell: one more, as ever
        ("Fangs of Kalonia", PLACED, 1.7, 2.0),
    ],
)
def test_a_doubling_lays_as_many_as_are_there(name, part, low, high):
    assert low <= _figures(name, "boosts")[part] <= high


@pytest.mark.parametrize("board", [COUNTED, BOARDS["brawl"], BOARDS["commander"]])
def test_a_doubling_ends_at_a_players_life(monkeypatch, board):
    """A body that doubles its own counters each turn was walked through 18,431 of them on
    limited and 262,143 on Commander, each size a step kept: gigabytes for one card. No
    hit takes more than the life a player starts with (CR 104.3b), so no more are
    counted; two uses in one turn may each add what was there before."""
    most = bp.starting_life(board.name)
    walked = []
    step = bi.stock_gain

    def seen(body, turn, before, after, d, **how):
        walked.append(after)
        return step(body, turn, before, after, d, **how)

    monkeypatch.setattr(bi, "stock_gain", seen)
    assert bi.boosted(testkit.test_card("Mossborn Hydra"), board).yours > 0
    assert most / 2 < max(walked) <= most * 2


def test_it_after_a_transformed_target_is_that_target():
    (link,) = card_boost_links(testkit.test_card("Elvish Vatkeeper"))
    assert (link.who, link.side, link.came_with) == ("one", "yours", 2)
    # one that doubles its own counters stays itself
    doubles = card_boost_links(testkit.test_card("Mossborn Hydra"))
    assert {x.who for x in doubles} == {"self"}


def test_a_transformed_target_canary():
    """Fails once phase types the "it" of "Transform target Incubator token you control.
    Double the number of +1/+1 counters on it" as that target: then
    ``boosts._turned_before`` goes."""
    # invariant: phase's own parse at the pin
    (tree,) = trees_for(testkit.test_card("Elvish Vatkeeper"))
    doubled = [
        c.node
        for unit in tree.units
        for c in unit.effects
        if tag_of(c.node) == "MultiplyCounter"
    ]
    assert [tag_of(node.target) for node in doubled] == ["SelfRef"]


# ── a solved Case's line that is no boost (CR 702.169b, 720.3a) ───────────────────


def _learned(name: str) -> dict[str, tuple[float, str]]:
    lines = learned_lines(testkit.test_card(name), COUNTED)
    return {one.kind: (one.amount, one.word) for one in lines}


# invariant: 4c's figure, in a narrower range
def test_a_case_gives_nothing_before_it_is_solved():
    """Case of the Pilfered Proof, three Detectives: solved on .41 of its logged casts,
    turns later: about one turn in force, not .7 of the five it is out. Case of the
    Locked Hothouse, seven lands: counted, .8 of a turn where .7 of its stay said 1.9."""
    amount, word = _learned("Case of the Pilfered Proof")["replacement:CreateToken"]
    assert 0.6 < amount < 1.5
    assert word == SOLVED_STATED
    amount, word = _learned("Case of the Locked Hothouse")["N18"]
    assert 0.6 < amount < 0.95
    assert not word


# ── made bodies ───────────────────────────────────────────────────────────────────
MADE = "bodies made (no token)"


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # 2.01 earthbends, .18 of her set's spells a Lesson: 9.7 with no Lesson, 12.7
        # were every spell one
        ("Toph, Hardheaded Teacher", 9.9, 10.7),
        # 2.53 triggers x .62 with another artifact, sent on .3 of them where any
        # creature attacks on .42: 3.5 at the rate of any creature
        ("Synthesizer Labship", 1.5, 2.6),
    ],
)
def test_a_made_body_is_what_its_own_line_makes_it(name, low, high):
    assert low <= _figures(name, MADE)["yours"] <= high


# ── the card's own body and what it wears ─────────────────────────────────────────


def test_a_body_cast_for_impending_comes_when_its_counters_are_gone():
    """Overlord of the Mistmoors, {5}{W}{W}, impending 4: cast on turn 4 it loses a
    counter at the end steps of turns 4 to 7 (CR 702.176a), so it is a creature from
    the end of turn 7, and its body is worth about 10 to 12, not the 18.4 of a 6/6 on
    turn 4; its enters trigger comes as it did."""
    card = testkit.test_card("Overlord of the Mistmoors")
    board = as_cast(card, COUNTED)
    there, creature = (
        dict(bp.weights(card, board)),
        dict(bp.creature_weights(card, board)),
    )
    assert creature[5] < 0.03 < there[5]
    assert creature[6] < 0.06 < there[6]
    assert 0.15 < creature[7] < there[7]
    assert 9.0 < _figures("Overlord of the Mistmoors", "creature body")["yours"] < 12.5
    assert 2.4 < _figures("Overlord of the Mistmoors", "tokens")["yours"] < 2.8


def test_any_other_creature_is_one_from_its_cast():
    # invariant: only impending is read so
    card = testkit.test_card("Mossborn Hydra")
    board = as_cast(card, COUNTED)
    assert bp.creature_weights(card, board) == bp.weights(card, board)


def test_a_role_ends_at_the_line_that_gives_it_up():
    """Faunsbane Troll's Monster Role, 1.9 points for the whole stay, is sacrificed on
    .80 of .84 casts, a turn after it came. Embereth Veteran and Living Lectern give up
    themselves for the Role they make, which stays."""
    assert 0.4 < _figures("Faunsbane Troll", "boosts")["yours"] < 0.9
    assert 0.35 < _figures("Embereth Veteran", "boosts")["yours"] < 0.5
    assert 0.45 < _figures("Living Lectern", "boosts")["yours"] < 0.6


# ── events and learned lines ──────────────────────────────────────────────────────


def test_a_creature_blanked_for_a_round_is_one_event_with_its_size():
    """Azure Beastbinder: 2.13 logged attacks, one of theirs to name on most of them
    ("up to one target": the log lists it with none), its abilities gone and 2/2."""
    got = _figures("Azure Beastbinder", "effect events")
    assert list(got) == ["GenericEffect/RemoveAllAbilities/a-round: yours"]
    assert 1.5 < got["GenericEffect/RemoveAllAbilities/a-round: yours"] < 2.05


def test_a_restriction_says_what_it_forbids():
    """Kang the Conqueror forbids power-up abilities on his own extra turn, no spell;
    Sandswirl Wanderglyph an attack on you; Xanathar, Guild Kingpin spells."""
    kang = _learned("Kang the Conqueror")
    assert "AddRestriction" not in kang
    assert 0.1 < kang["AddRestriction/activate"][0] < 0.3
    glyph = _learned("Unstable Glyphbridge // Sandswirl Wanderglyph")
    assert "AddRestriction" not in glyph
    assert 0.3 < glyph["AddRestriction/attack"][0] < 0.6
    assert "AddRestriction" in _learned("Xanathar, Guild Kingpin")


def test_a_card_cast_while_its_host_stays():
    """Hama, the Bloodbender: .72 triggers, a noncreature, nonland card to exile on .87
    of them, Hama still there in your next main phase on about .8, and .75 of the cards
    you may cast later are: .54 asked none of the first two."""
    got = _figures("Hama, the Bloodbender", "effect events")["CastFromZone: yours"]
    assert 0.3 < got < 0.44


def test_power_for_toughness_where_nobody_can_block():
    """Aetherling: .86 uses of +1/-1 on attacks it has nearly always made itself
    unblockable for: .8 damage (CR 510.1b), no points. Ingenious Skaab, which can be
    blocked, keeps 0."""
    got = _figures("Aetherling", "boosts")
    assert 0.6 < got["theirs, a trick's damage"] < 0.95
    assert not got.get("yours")
    assert not _figures("Ingenious Skaab", "boosts").get("theirs, a trick's damage")
