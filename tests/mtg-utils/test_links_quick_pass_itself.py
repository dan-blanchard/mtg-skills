"""The quick pass's batch Q3: lasting boosts on the card itself, keyword counters and your
arrivals' counters (the owner's decisions 29, 30, 32, 77, 80 and 88; ADR-0070's amendment "the
quick pass: lasting boosts on itself and keywords").

Each reading through the family's PUBLIC entry (``boost_impact.boosted``) on real cards and the
three real boards, two-sided around a hand value (``impact/quick-pass/q3/hand.py``: the base's
inputs and shared helpers only, none of this batch's functions). The 5% range excludes the
neighbouring wrong reading named beside each case. Then the status, the row among the part's
inputs, the words that stay, and the coverage."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import BOARDS

#: Boot Nipper on limited, by hand (its best arm)
BOOT_L = 1.729562
#: (card, board) -> (points, life) by hand (hand.py). Neighbours: Alpharael and Dragon's Rage
#: Channeler without the condition value (x 1/0.7) or with it twice (x 0.7); Fireblade Charger's
#: attack without it; Boot Nipper with the delivered share (x 0.95) or both arms added (x ~2);
#: Abigale without the creatures' keyword shares; Renata without Board.arrivals (x 1/0.56).
HAND = {
    ("Alpharael, Dreaming Acolyte", "limited"): (
        0.776822,
        0.0,
    ),  # the step on the same creature, 2026-12-25
    ("Alpharael, Dreaming Acolyte", "brawl"): (
        0.710075,
        0.0,
    ),  # the step on the same creature, 2026-12-25
    ("Alpharael, Dreaming Acolyte", "commander"): (
        0.671272,
        0.0,
    ),  # the step on the same creature, 2026-12-25
    ("Dragon's Rage Channeler", "limited"): (
        1.969290,
        0.0,
    ),  # the step on the same creature, 2026-12-25
    ("Dragon's Rage Channeler", "brawl"): (
        1.687120,
        0.0,
    ),  # the step on the same creature, 2026-12-25
    ("Dragon's Rage Channeler", "commander"): (
        1.853702,
        0.0,
    ),  # the step on the same creature, 2026-12-25
    ("Grumgully, the Generous", "limited"): (
        1.480954,
        0.0,
    ),  # the step on the same creature, 2026-12-25
    ("Grumgully, the Generous", "brawl"): (
        1.765823,
        0.0,
    ),  # the step on the same creature, 2026-12-25
    ("Grumgully, the Generous", "commander"): (
        2.602211,
        0.0,
    ),  # the step on the same creature, 2026-12-25
    ("Boot Nipper", "limited"): (BOOT_L, 0.0),
    ("Boot Nipper", "brawl"): (1.448394, 0.0),
    ("Boot Nipper", "commander"): (
        1.420076,
        0.0,
    ),  # the step on the same creature, 2026-12-25
    ("Renata, Called to the Hunt", "limited"): (
        1.610864,
        0.0,
    ),  # the step on the same creature, 2026-12-25
    ("Renata, Called to the Hunt", "brawl"): (
        1.879065,
        0.0,
    ),  # the step on the same creature, 2026-12-25
    ("Renata, Called to the Hunt", "commander"): (
        2.944009,
        0.0,
    ),  # the step on the same creature, 2026-12-25
}
ROWS = {
    "Alpharael, Dreaming Acolyte": "B8.1",
    "Dragon's Rage Channeler": "B8.1",
    "Boot Nipper": "Q3.2",
    "Grumgully, the Generous": "Q3.3",
    "Renata, Called to the Hunt": "Q3.3",
}


def _within(got: float, want: float) -> bool:
    if not want:
        return got == 0
    lo, hi = sorted((want * 0.95, want * 1.05))
    return lo < got < hi


@pytest.mark.parametrize("board", ["limited", "brawl", "commander"])
@pytest.mark.parametrize(
    "name",
    [
        "Alpharael, Dreaming Acolyte",
        "Dragon's Rage Channeler",
        "Grumgully, the Generous",
        "Boot Nipper",
        "Renata, Called to the Hunt",
    ],
)
def test_a_q3_reading_equals_the_hand_value(name, board):
    want, want_life = HAND[(name, board)]
    got = bi.boosted(testkit.test_card(name), BOARDS[board])
    assert _within(got.yours, want), (name, board, got.yours, want)
    assert _within(got.life, want_life), (name, board, got.life, want_life)
    assert got.status == qp.QUICK
    rows = {i for p in got.parts if p.value or p.life for i, _s in p.inputs}
    assert ROWS[name] in rows


@pytest.mark.parametrize(
    ("name", "word"),
    [
        # a station tier: its body exists only at N charge counters (CR 722.2a): unread
        ("Extinguisher Battleship", bi.ITS_BODY),
        # G258's offer 3 waits: the arriving bodies' power is in no pinned file
        # riot (CR 702.136a): the counter or haste, the arm taken unread
        ("Rhythm of the Wild", bi.CHOSEN_ARM),
    ],
)
# invariant: a kind left out keeps its word
def test_a_kind_left_out_reads_nothing_and_keeps_its_word(name, word):
    for board in BOARDS.values():
        got = bi.boosted(testkit.test_card(name), board)
        assert got.yours == 0
        assert got.life == 0
        assert word in got.words


def test_an_opponents_state_keeps_the_conditional_self_word():
    """Bloodghast's haste (an opponent's life: G291.2) reads the counted share of life
    totals at 10 or less on limited (G717, row R2B.G3.o3: 1.6 life x about .07) and
    stays OUT with its word where no file counts one (40 and 25 life at the start)."""
    got = bi.boosted(testkit.test_card("Bloodghast"), BOARDS["limited"])
    assert got.yours == 0
    assert 0.08 <= got.life <= 0.15
    away = bi.boosted(testkit.test_card("Bloodghast"), BOARDS["commander"])
    assert away.life == 0
    assert bi.CONDITIONAL_SELF in away.words


@pytest.mark.parametrize("board", ["limited", "brawl", "commander"])
@pytest.mark.parametrize(
    "name", ["Fireblade Charger", "Gastal Thrillseeker", "Rankle, Pitiless Trickster"]
)
def test_a_conditional_haste_on_itself_reads_no_arrival_attack(name, board):
    """G313.4: haste is worth something only on the arrival turn, and the condition
    value is not the chance a condition holds on that one turn."""
    got = bi.boosted(testkit.test_card(name), BOARDS[board])
    assert got.life == 0
    figures = {
        f.part: f
        for f in next(f for f in fm.FAMILIES if f.name == "boost").read(
            testkit.test_card(name), BOARDS[board], None
        )
    }
    assert figures["theirs, its own haste's arrival attack"].value == 0


def test_a_conditional_haste_keeps_the_rest_of_its_static_and_names_the_word():
    """Gastal Thrillseeker's deathtouch part stays read, on the turns max speed is had
    (counted: ``how_many.THEIR_LOSS``); only its haste goes, with the word."""
    got = bi.boosted(testkit.test_card("Gastal Thrillseeker"), BOARDS["limited"])
    assert _within(got.yours, 0.167970)  # the step on the same creature, 2026-12-25
    assert got.status == qp.QUICK
    assert bi.CONDITIONAL_HASTE in got.words
    alone = bi.boosted(testkit.test_card("Fireblade Charger"), BOARDS["limited"])
    assert alone.yours == 0
    assert bi.CONDITIONAL_HASTE in alone.words
    assert alone.status == ""


@pytest.mark.parametrize(
    ("name", "want"),
    [
        # RULE 1 (G450): one trigger, one rule, so the counted event replaces the one
        # counter (3.5778): life gained 1.0 / 1.18 (.262 a game, the sets that ask)
        ("Essence Channeler", 0.9860),  # the step on the same creature, 2026-12-25
        ("Voice of the Blessed", 2.205),  # the step on the same creature, 2026-12-25
        # counted: a crime .3 a turn (worked: .582 of them)
        ("Vadmir, New Blood", 2.143),  # the step on the same creature, 2026-12-25
    ],
)
def test_a_static_on_itself_is_added_beside_an_unrated_counter_trigger(name, want):
    """G313.1: the +1/+1 counter trigger reads its growth figure (row B4.5) and the
    static's quick part (1.3112 or 1.3643) is added to it, never the cap it was."""
    got = bi.boosted(testkit.test_card(name), BOARDS["limited"])
    assert _within(got.yours, want), (name, got.yours)
    assert got.status == qp.QUICK


def test_the_static_that_shares_an_ability_stays_a_best_of():
    """Dion's self and group links of one static are one ability's best-of, never added."""
    got = bi.boosted(
        testkit.test_card("Dion, Bahamut's Dominant // Bahamut, Warden of Light"),
        BOARDS["limited"],
    )
    sized = [p.value for p in got.parts if p.value]
    assert len(sized) >= 2
    assert got.yours < sum(sized)


def test_a_keyword_counter_beside_a_loss_of_all_abilities_reads_nothing():
    """G313.5: Abigale takes every ability away from its target; what that takes is
    unread, and the target is often an opponent's creature."""
    card = testkit.test_card("Abigale, Eloquent First-Year")
    links = [lk for lk in bo.card_boost_links(card) if lk.keywords]
    assert links
    assert all(lk.loses_abilities for lk in links)
    got = bi.boosted(card, BOARDS["limited"])
    assert got.yours == 0
    assert bi.LOSES_ABILITIES in got.words
    # near: a keyword counter with no such loss still reads (Boot Nipper) and the fact is off
    nipper = testkit.test_card("Boot Nipper")
    assert not any(lk.loses_abilities for lk in bo.card_boost_links(nipper))
    assert bi.boosted(nipper, BOARDS["limited"]).yours > 0


# invariant: the kinds taken out still read nothing (Gatebreaker Ram, read now, left the list)
@pytest.mark.parametrize("board", ["limited", "brawl", "commander"])
@pytest.mark.parametrize(
    ("name", "word"),
    [
        # G313.2: an opponent's state
        ("Rankle, Pitiless Trickster", bi.CONDITIONAL_SELF),
        ("Knight of Grace", bi.CONDITIONAL_SELF),
        # G313.3: the city's blessing is a high bar; a completed dungeon is read since
        # packet-boosts-1 (row R2B.G3, four rooms)
        ("Snubhorn Sentry", qp.HIGH_THRESHOLD),
        # G317: batch 1's anthems under the same conditions, one rule a condition
        ("Tendershoot Dryad", qp.HIGH_THRESHOLD),
    ],
)
def test_the_kinds_taken_out_by_g313_and_g317_read_nothing(name, word, board):
    got = bi.boosted(testkit.test_card(name), BOARDS[board])
    assert got.yours == 0
    assert got.life == 0
    assert got.status == ""
    assert word in got.words or any(word in w for w in got.words), (name, got.words)


def test_a_source_attacking_static_is_a_combat_step_taken_out():
    """G313.6: Adanto Vanguard's "as long as it's attacking" is read OUT in admits."""
    links = [
        lk
        for lk in bo.card_boost_links(testkit.test_card("Adanto Vanguard"))
        if lk.conditional and lk.held == "static"
    ]
    assert links
    assert not any(qp.admits(lk) for lk in links)


def test_timber_paladin_arms_are_left_as_they_were():
    """G313.3's exclusive arms: the tree marks none (two links, each a threshold). Since
    G336 F5 each arm's condition (enchanted by Auras) is a type match on a subtype
    of the deck's other cards, so neither is admitted; the backlog line stands."""
    links = [
        lk
        for lk in bo.card_boost_links(testkit.test_card("Timber Paladin"))
        if lk.conditional
    ]
    assert len(links) == 2
    assert not any(qp.admits(lk) for lk in links)
    assert all("other_subtype" in dict(lk.condition_reads) for lk in links)
    assert not any("exclusive_arm" in dict(lk.condition_reads) for lk in links)


@pytest.mark.parametrize("board", ["limited", "brawl", "commander"])
def test_a_repeated_keyword_counter_on_itself_keeps_its_word(board):
    """Super-Adaptoid puts a keyword counter on itself again and again (Evolved
    Sleeper's steps are read once each: test_links_p3_effects): a second one adds nothing (CR 702.9c for flying), the first one's turn is unread."""
    got = bi.boosted(testkit.test_card("Super-Adaptoid"), BOARDS[board])
    assert bi.REPEATED_KEYWORD in got.words


def test_boot_nippers_two_arms_are_the_best_of_one_ability():
    got = bi.boosted(testkit.test_card("Boot Nipper"), BOARDS["limited"])
    sized = [p.value for p in got.parts if p.value]
    assert len(sized) == 2
    assert got.yours == pytest.approx(max(sized))
    assert got.yours == pytest.approx(BOOT_L, rel=0.05)


def test_the_rows_are_appended_with_their_own_formulas():
    rows = {r["id"]: r for r in qp.table()["rows"]}
    assert rows["Q3.1"]["lift"]
    assert rows["Q3.1"]["formula"] != qp.LIFTED
    assert qp.factor(rows["Q3.2"]) == 1
    assert qp.factor(rows["Q3.3"]) == 1
    assert not rows["Q3.2"]["lift"]
    assert not rows["Q3.3"]["lift"]


def test_a_haste_alone_on_itself_is_no_longer_a_sized_link_of_the_coverage_row():
    """Fireblade Charger's unit: its haste is OUT now (G313.4), its boost link unsized."""
    row = fm.card_row(testkit.test_card("Fireblade Charger"))
    states = [
        lk["state"]
        for unit in row["units"]
        for lk in unit["links"]
        if lk["family"] == "boost"
    ]
    assert states
    assert "sized" not in states


def _conditional_statics(name):
    return [
        lk
        for lk in bo.card_boost_links(testkit.test_card(name))
        if lk.conditional and lk.held == "static"
    ]


def test_a_negated_combat_step_is_no_combat_step_condition():
    """G324 F1: Tromokratis's "unless it's attacking or blocking" is a negation, read as
    before (admitted), where "as long as it's attacking" is taken out."""
    links = _conditional_statics("Tromokratis")
    assert links
    assert all(qp.admits(lk) for lk in links)


def test_an_attached_objects_state_is_no_opponents_state():
    """G324 F2: Goblin Caves's "as long as enchanted land is a basic Mountain" reads
    the bearer its controller picked, not an opponent's board: admitted."""
    links = _conditional_statics("Goblin Caves")
    assert links
    assert all(qp.admits(lk) for lk in links)


@pytest.mark.parametrize(
    ("board", "want"),
    [
        ("limited", 0.978443),
        ("brawl", 0.847652),
        ("commander", 0.764545),
    ],  # the step on the same creature, 2026-12-25
)
def test_a_presence_of_your_own_permanent_still_reads(board, want):
    """G324 F3: Inventor's Apprentice's "as long as you control an artifact" is YOUR
    state, so it must keep its number: its reading as if it held (4.289 on limited,
    no turn below nothing) at each own turn's counted chance of an artifact in the
    sets that ask (2.8610 x 0.95 by hand), not at the one condition value."""
    got = bi.boosted(testkit.test_card("Inventor's Apprentice"), BOARDS[board])
    assert _within(got.yours, want), (board, got.yours, want)


def test_an_either_or_condition_is_read_by_its_easiest_arm_for_the_other_subtype_mark():
    """Fix round 2 (G341): Doctor Doom's indestructible holds "as long as you control
    an artifact creature or a Plan": its own Doombots fill the first arm, so the Or
    carries no other-subtype mark and its protection figure reads as at 271f4cfcd
    (1.499 on limited). Tom Bombadil (Sagas, no either-or) stays refused."""
    from mtg_utils._analysis.links import protection as pr
    from mtg_utils._analysis.links.impact import LIMITED
    from mtg_utils._analysis.links.protection_impact import protected

    doom = testkit.test_card("Doctor Doom")
    links = [x for x in pr.card_protection_links(doom) if x.conditional]
    assert links
    assert not any("other_subtype" in dict(x.condition_reads) for x in links)
    assert (
        1.76 < protected(doom, LIMITED).yours < 1.78
    )  # from the code  ; the curve by size, 2026-12-24

    bombadil = testkit.test_card("Tom Bombadil")
    mark = [x for x in pr.card_protection_links(bombadil) if x.conditional]
    assert mark
    assert all("other_subtype" in dict(x.condition_reads) for x in mark)
