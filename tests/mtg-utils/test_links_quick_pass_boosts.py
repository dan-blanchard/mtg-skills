"""The quick pass's one-turn boosts, batch Q2 (the owner's decisions 79, 13, 74, 75 and
88; G258's offer 5; ADR-0070's amendment "the quick pass: one-turn boosts by rule").

Each reading through its family's PUBLIC entry on real cards and the three real boards,
two-sided around a hand value (``impact/quick-pass/q2/hand.py``, run on batch 1's code
with none of this batch's functions: the uses by rule rebuilt from the base's own
``_gain``, ``arrival_rows`` and ``turn_weights``; a thin cell from the base's reading with
the cell's flag cleared; a trick part alone from ``trick_inputs.json``'s rows by the band
and group tables read by hand, times the mode share and the attackers). The 5% range
excludes each neighbouring wrong reading named beside its case. Then the status, the
row among the part's inputs, the words that stay, the pinned table and the coverage."""

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import own_counts
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._proof_kit import coverage as cv

BOARD_NAMES = ("limited", "brawl", "commander")
# (limited as its kinds are read, no card's own counts: ``test_links_own_uses_boosts``)
KINDS = {**BOARDS, "limited": replace(BOARDS["limited"], own_counts=False)}
BOOST = next(f for f in fm.FAMILIES if f.name == "boost")


def _between(value: float, hand: float) -> bool:
    lo, hi = sorted((hand * 0.95, hand * 1.05))
    return lo < value < hi or value == hand == 0


#: (card, its row) -> the hand value per board (hand.txt), points of win chance
POINTS = {
    # Q2.1, the card's own entering, one use an arrival, on your OTHER creatures (CR
    # 302.6): excludes the reading on every creature, 0.1714 / 0.1217 / 0.1543
    ("Daybreak Charger", ab.ARRIVAL): (
        0.114139,
        0.062712,
        0.091738,
    ),  # the step on the same creature, 2026-12-25
    # Q2.3, a step's trigger, one use an own turn out: excludes the event rate, x 0.5
    ("Kamahl, Heart of Krosa", ab.STEP): (
        3.959572,
        2.308308,
        3.910375,
    ),  # the step on the same creature, 2026-12-25
    # Q2.4, a cast trigger at Board.event_rate: excludes one use a turn, x 2
    ("Balmor, Battlemage Captain", ab.EVENT_RULE): (
        0.563434,
        0.521953,
        0.460225,
    ),  # the step on the same creature, 2026-12-25
    # Q2.4, another creature entering, at its counted rate
    ("Ogre Battledriver", ab.EVENT_RULE): (
        0.272999,
        0.262756,
        0.265034,
    ),  # the step on the same creature, 2026-12-25
    # Q2.5, a thin cell read anyway: T1 (an attack trigger on itself) and A2 (an
    # activation on one creature); excludes 0, the word
    # ... its die's rows each at its faces (CR 706.3a), 2026-12-27: deathtouch alone on
    # .45, +1/+0 on .5, +3/+0 and first strike on .05, no longer all at once
    ("Lightfoot Rogue", ab.THIN_ROW): (0.451747, 0.414437, 0.379895),
    ("Wildheart Invoker", ab.THIN_ROW): (
        0.201948,  # the step on the same creature, 2026-12-25
        0.160959,  # the step on the same creature, 2026-12-25
        0.173234,  # the step on the same creature, 2026-12-25
    ),  # trigger-rates-2
}
#: (card, its row) -> per board the hand's (kills, kept, damage) per seen copy
EVENTS = {
    # Q2.6, the group mode of three alone, at its full number: excludes a mode's share,
    # x 1/3. The count of a pump of all (G751): .2073, .2303, 1.6718
    ("Fatehold Charm", tr.MODAL_ROW): (
        (0.2073, 0.2303, 1.6718),
        (0.1625, 0.1806, 1.3105),
        (0.1813, 0.2015, 1.4622),
    ),
    # Q2.7, a pump-all x max(1, your creatures x attack rate): excludes no floor on
    # limited and Brawl (x 0.882, x 0.806) and the floor on Commander (1.147 -> 1)
    # (Tromp the Domains, +1/+1 for each basic land type: an amount nobody counts reads
    # one creature's row of +X/+X, .0930, .6624 a copy at limited's .658 casts, and as a
    # sorcery keeps what the counted sorceries did, .0546; .433 on Brawl, .567 x 1.147 on
    # Commander)
    ("Tromp the Domains", tr.GROUP_ROW): (
        (0.093017, 0.0546, 0.662425),
        (0.061269, 0.035964, 0.436331),
        (0.091862, 0.053922, 0.654204),
    ),
    # PA.1, every creature of yours +1/+1: the count of a pump of all (G751), on no
    # board times what it reaches: excludes Commander's 1.147
    ("Charge", tr.ALL_SMALL_ROW): (
        (0.2073, 0.0432, 1.6718),
        (0.1722, 0.0359, 1.3884),
        (0.1930, 0.0402, 1.5565),
    ),
    # Q2.6, two pump-all modes of which one cast takes one, whole, the one worth more
    # points (G794, row B6.13): +2/+0 by the count of a pump of all kills .2073, loses
    # .1273 of yours and deals 1.672, .080 x 9.79 a creature + 1.672 x 1.716 a life = 3.65;
    # +0/+2 keeps .2235 of one creature's row and deals nothing (CR 510.1a): 2.19. Brawl's
    # casts are .780 of limited's, a creature 8.96 and a life 1.716 x .8: 2.35 against 1.56.
    # Commander's casts .894 on 1.147 attackers, a creature 10.12, a life 1.716 x .5, and
    # what one of three opponents loses a third of it: -.10 against 2.32
    ("Fortify", tr.MODAL_ROW): (
        (0.2073, -0.1273, 1.6718),
        (0.1617, -0.0993, 1.3040),
        (0.0, 0.2290, 0.0),
    ),
    # Q2.8, the pump alone beside a Role token (R1): +2/+0, and the Role's +0/+1
    ("Monstrous Rage", tr.BESIDE_ROW): (
        (0.093017, 0.125920, 0.662425),
        (0.077247, 0.104572, 0.550117),
        (0.086600, 0.117234, 0.616728),
    ),
}


def _rows_of(parts) -> set[str]:
    return {name for p in parts if p.status == qp.QUICK for name, _s in p.inputs}


# invariant: these hold on the base of 2026-12-25 too, by design; the one point the card's
# own tokens moved (History of Benalia, chapter III) stands in test_links_own_tokens.py
@pytest.mark.parametrize("board", range(3))
@pytest.mark.parametrize(("name", "row"), list(POINTS))
def test_a_one_turn_boost_reads_its_uses_by_rule_or_its_thin_cell(name, row, board):
    got = ab.ability_boosts(testkit.test_card(name), KINDS[BOARD_NAMES[board]])
    assert _between(got.yours, POINTS[(name, row)][board])
    assert got.status == qp.QUICK
    assert row in _rows_of(got.parts)


# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize("board", range(3))
@pytest.mark.parametrize(("name", "row"), list(EVENTS))
def test_a_spells_pump_reads_its_part_alone(name, row, board):
    got = tr.tricks(testkit.test_card(name), KINDS[BOARD_NAMES[board]])
    hand = EVENTS[(name, row)][board]
    for value, expected in zip((got.kills, got.kept, got.damage), hand, strict=True):
        assert _between(value, expected)
    assert got.status == qp.QUICK
    assert row in _rows_of(got.parts)


#: a one-turn link no Q2 row reads keeps its word: (card, the word)
LEFT = [
    # "creatures you control get +X/+X where X is ...": the counted amount
    # a sorcery pump-all: alone it is a sorcery, its attack matched away
    ("Sozin's Comet", tr.GROUP_PUMP),
    # cycling's trigger from the hand
    ("Agonasaur Rex", ab.EVENT),
    # a pump-all narrowed to a colour of yours: no attackers' count reads it
    ("Battle Frenzy", tr.GROUP_PUMP),
]


# invariant: on the base these read 0 too (each with the word before its own); the
# test fails when a word is read past (the mutation M16)
@pytest.mark.parametrize(("name", "word"), LEFT)
def test_a_one_turn_link_no_row_reads_keeps_its_word(name, word):
    card = testkit.test_card(name)
    board = KINDS["limited"]
    links = [lk for lk in bo.card_boost_links(card) if tr.one_turn(lk)]
    words = [BOOST.why(card, lk, board) for lk in links]
    assert word in words
    assert ab.ability_boosts(card, board).yours == 0.0
    trick = tr.tricks(card, board)
    assert (trick.kills, trick.kept, trick.damage) == (0.0, 0.0, 0.0)


# invariant: Gwaihir reads 0 on the base (its conditional step trigger's word); the
# test fails when an end step's "until end of turn" boost is read (the mutation M5)
def test_an_end_steps_one_turn_boost_meets_no_combat():
    """Gwaihir's end-step trigger (its link the token's granted attack trigger, read
    on the step: the backlog's fault) under an intervening if: lifted by row Q1.3, the
    step's "until end of turn" boost meets no combat (CR 500.1, 514.2), so the lifted
    reading is unsized and the condition's word stays."""
    card = testkit.test_card("Gwaihir, Greatest of the Eagles")
    link = next(lk for lk in bo.card_boost_links(card) if lk.step)
    assert ab.ability_word(link, card, lifted=True) == ab.END_STEP
    got = ab.link_ability_boost(link, card, KINDS["limited"])
    assert got.value == 0.0
    assert got.word == ab.CONDITIONAL


def test_every_q2_row_is_read_by_its_number_and_never_reread():
    rows = [r for r in qp.table()["rows"] if r["id"].startswith("Q2.")]
    ids = [r["id"] for r in rows]
    assert ids == [
        ab.ARRIVAL,
        ab.CHAPTER,
        ab.STEP,
        ab.EVENT_RULE,
        ab.THIN_ROW,
        tr.MODAL_ROW,
        tr.GROUP_ROW,
        tr.BESIDE_ROW,
    ]
    for r in rows:
        assert r["formula"] != qp.LIFTED
        assert qp.word_of(r)
        assert r["family"] == qp.BOOST
        assert r["status"] == qp.QUICK
        # never reread: a row its word alone finds (no other row of the family
        # shares it) has no ``lift``, and ``reread`` stops
        # before it lifts the link (an ``object()`` cannot be lifted)
        assert qp.reread(qp.BOOST, qp.word_of(r), object(), lambda link: link) is None


@pytest.mark.parametrize(
    "name", ["Daybreak Charger", "Kamahl, Heart of Krosa", "Charge", "Lightfoot Rogue"]
)
def test_a_q2_reading_is_covered_apart(name):
    """Its coverage row: a boost link read with input quick pass, its ability counted
    (class A) at its worst input, quick pass."""
    got = fm.card_row(testkit.test_card(name))
    links = [lk for h in [*got["units"], *got["keywords"]] for lk in h["links"]]
    assert any(lk["family"] == "boost" and lk["input"] == qp.QUICK for lk in links)
    assert any(a.cls == cv.A and a.input == qp.QUICK for a in ac.classify(got))


# invariant: the kinds' reading, no card's own counts
def test_a_thin_abilitys_mana_takes_its_status():
    """Wildheart Invoker's {8} is spent at a thin cell's rate: the abilities' mana
    figure is quick pass with the points, never stated."""
    figures = BOOST.read(testkit.test_card("Wildheart Invoker"), KINDS["limited"], None)
    mana = next(f for f in figures if f.part == "abilities' mana")
    assert mana.value < 0
    assert mana.status == qp.QUICK


# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize(
    "name",
    ["Elspeth, Storm Slayer", "Garruk, Wrath of the Wilds", "The Wandering Emperor"],
)
def test_a_loyalty_abilitys_uses_are_read_by_the_rules_of_its_cost(name):
    """G297 left it unsized until its loyalty cost was on the link; it is now: a plus or
    a zero each turn out, a minus once (CR 606.3, 606.4), quick pass on every board."""
    card = testkit.test_card(name)
    link = next(
        lk
        for lk in bo.card_boost_links(card)
        if lk.loyalty is not None and lk.held != "counter"
    )
    assert link.loyalty is not None
    assert not ab.ability_word(link, card)
    for board in KINDS.values():
        got = ab.link_ability_boost(link, card, board)
        assert got.value > 0
        assert (ab.LOYALTY_RULE, qp.QUICK) in got.inputs
        assert got.uses < 1 if link.loyalty < 0 else got.uses > 1


# ── the fix round (G309): a kind taken OUT of the Q2 rows, each with its word ─────────


def _first(name: str):
    card = testkit.test_card(name)
    return card, next(lk for lk in bo.card_boost_links(card) if tr.one_turn(lk))


def _unsized(name: str, word: str) -> None:
    """The card's one-turn ability is unsized on every board with ``word``."""
    card, link = _first(name)
    assert ab.ability_word(link, card) == word
    for board in BOARDS.values():
        got = ab.link_ability_boost(link, card, board)
        assert got.value == 0.0
        assert got.word == word


# invariant: Pia Nalaar left the list (her pick is read, batch B8), the rest holds
@pytest.mark.parametrize("name", ["Angelic Page"])
def test_a_thin_cell_reads_the_reach_word_first(name):
    """F1: a narrowed pick the mix has no cell for ("attacking or blocking", "artifact
    creature") is not read as any creature by the thin cell."""
    _unsized(name, bi.NARROWED_PICK)


def test_a_back_face_link_takes_no_quick_reading():
    """F2: The Argent Etchings is reached only by transforming (CR 712.6): no arrival
    of the front card reads its chapters."""
    card = testkit.test_card("Elesh Norn // The Argent Etchings")
    link = next(
        lk for lk in bo.card_boost_links(card) if lk.chapter and tr.one_turn(lk)
    )
    assert link.back_face
    assert ab.ability_word(link, card) == ab.BACK_FACE
    for board in BOARDS.values():
        assert ab.ability_boosts(card, board).yours == 0.0


def test_a_choice_among_keywords_is_read_as_one_of_them():
    """F3: Steel Seraph's "your choice of flying, vigilance, or lifelink" is one of
    three, never all (phase's ChooseOneOf beside three keyword grants); Rattleback
    Apothecary's "menace or lifelink" and Silverquill Pledgemage's "flying or
    lifelink" are a choice of two, never both: the best alone (row R8.4)."""
    for name in (
        "Steel Seraph",
        "Rattleback Apothecary",
        "Silverquill Pledgemage",
    ):
        card = testkit.test_card(name)
        links = [
            lk for lk in bo.card_boost_links(card) if "ChooseOneOf" in lk.unit_effects
        ]
        assert len(links) > 1
        for board in BOARDS.values():
            read = [ab.link_ability_boost(lk, card, board) for lk in links]
            assert len({(p.value, p.drained) for p in read}) == 1, name
            # the lifelink alone, as life (ruling G808 (3)), or the best of the others
            assert (read[0].value == 0) != (read[0].drained == 0), name
            others = [
                ab.link_ability_boost(
                    replace(lk, picked=word, lifelink_as=ab.AS_LIFE), card, board
                ).value
                for lk in links
                for word in lk.keywords
            ]
            assert ab._in_points(read[0], board) >= max(others) > 0, name


# invariant: `_between` alone changed, and only for a hand of 0
def test_a_progress_toward_a_count_on_its_own_card_is_out():
    """F4a: Earthbender Ascension's reflexive "if it has four or more quest counters"
    is on its trample grant (the tree's condition, carried by the link) and its count
    of counters on its own card is an OUT kind, never read as met from the first
    landfall; Akoum Hellhound's landfall with no such count stays read."""
    card, link = _first("Earthbender Ascension")
    assert link.conditional
    assert ("own_counter_count", 4) in link.condition_reads
    assert not qp.admits(link)
    # the counter it places carries the same condition (G316): out, no figure
    counter = next(
        lk
        for lk in bo.card_boost_links(card)
        if lk.held == "counter" and lk.conditional
    )
    assert ("own_counter_count", 4) in counter.condition_reads
    assert not qp.admits(counter)
    for board in BOARDS.values():
        # ... but as often as its own landfalls have brought the four (2026-12-26):
        # under half of what each landfall would give, both by the logged lands on limited
        placed = bi.boosted(card, board).yours
        free = own_counts.on(card, replace(counter, conditional=False), board)
        each = bi.link_boosted(free, card, board)
        assert 0 < placed < each.value / 2
    for board in BOARDS.values():
        got = ab.link_ability_boost(link, card, board)
        if own_counts.on(card, link, board).own_use is not None:
            # 1.91 landfalls a copy past its third in the log (4.47 in all)
            assert 1.6 < got.uses < 2.1
            continue
        free = ab.link_ability_boost(link, card, board, lifted=True)
        assert 0 < got.value < free.value / 2
    near = ab.ability_boosts(testkit.test_card("Akoum Hellhound"), KINDS["limited"])
    assert _between(
        near.yours, 0.70
    )  # .98 by hand (test_links_own_turns)  ; the step on the same creature, 2026-12-25
    assert ab.EVENT_RULE in _rows_of(near.parts)


# invariant: the kinds' reading, no card's own counts
def test_a_narrowed_trick_pick_is_out_of_the_trick_rows():
    """F4b: "Target Klingon" and "target attacking creature" on a modal pump are a
    narrowed pick the trick rows have no column for; Go Forth's plain pick stays."""
    for name in ("Test of Identity", "Raze the Effigy"):
        got = tr.tricks(testkit.test_card(name), KINDS["limited"])
        assert (got.kills, got.kept, got.damage) == (0.0, 0.0, 0.0)
        assert bi.NARROWED_PICK in got.words
    near = tr.tricks(testkit.test_card("Go Forth"), KINDS["limited"])
    assert _between(near.kills, 0.087841)
    assert tr.MODAL_ROW in _rows_of(near.parts)


# invariant: the kinds' reading, no card's own counts
def test_a_trigger_on_the_cards_own_event_off_the_battlefield_is_one_use():
    """F5: "When this card becomes plotted" fires once, from the hand, and no turn out
    reads it: one use at the counted share of casts plotted (row R2B.G10.p2)."""
    aloe = ab.ability_boosts(testkit.test_card("Aloe Alchemist"), KINDS["limited"])
    assert 0.174 < aloe.yours < 0.245  # the step on the same creature, 2026-12-25
    assert aloe.parts[0].status == qp.QUICK


# invariant: the kinds' reading, no card's own counts
def test_a_creature_subtype_event_is_the_counted_kind():
    """K1 (G291.6's kind): "another Human you control enters" reads the counted Humans
    entering (slice `boost-narrowings`), never the flat event rate. Ogre Battledriver's "another
    creature" stays read (also in POINTS)."""
    king = ab.ability_boosts(
        testkit.test_card("Théoden, King of Rohan"), KINDS["limited"]
    )
    assert 0.55 < king.yours < 0.85
    assert king.parts[0].status == qp.QUICK
    ogre = ab.ability_boosts(testkit.test_card("Ogre Battledriver"), KINDS["limited"])
    assert ogre.yours > 0.0
    assert ogre.status == qp.QUICK
    assert ab.EVENT_RULE in _rows_of(ogre.parts)


def test_a_creature_with_no_printed_body_goes_through_the_entry():
    """A 0/0 printed body (Spike Soldier) crashed the first build's rent lookup; the
    one-turn boost entry now returns, unread, with no error."""
    card = testkit.test_card("Spike Soldier")
    for board in BOARDS.values():
        got = ab.ability_boosts(card, board)
        assert got.yours >= 0.0
        assert bi.boosted(card, board).yours >= 0.0


# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize(
    ("name", "others"), [("Goblin Bushwhacker", False), ("Daybreak Charger", True)]
)
def test_a_unit_that_grants_haste_reads_the_card_itself_too(name, others):
    """F6: a creature that gives haste on its own arrival can attack that turn (CR
    702.10): Goblin Bushwhacker's unit is read on every creature, itself included,
    Daybreak Charger's (no haste) on its other creatures only (CR 302.6)."""
    card = testkit.test_card(name)
    parts = ab.ability_boosts(card, KINDS["limited"]).parts
    marks = {m for p in parts if p.status == qp.QUICK for m in p.marks}
    assert (ab.ARRIVAL_OTHERS in marks) is others
