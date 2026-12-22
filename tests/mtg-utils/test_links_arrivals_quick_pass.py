"""The quick pass's arrivals rows (batch Q4; ADR-0070's amendment "the quick pass:
the arrivals"): eight of the arrivals number's words read by a row of
``data/quick_pass.json`` (family ``enters``), marked QUICK PASS, through the public
entry ``arrivals(card, board)`` on real cards and the three real boards.

The hand values are ``impact/quick-pass/arrivals/hand.py``'s (``hand.txt``), each
rebuilt on batch 1's code, where no quick reading of the arrivals exists, from the
base's own pieces (the use machinery, slice A1's and A2's readers, the supply's
cells). The range (1%) excludes the reading without its chance (x 1/0.95), a
dropped per-use count and the other side's graveyards.
"""

from __future__ import annotations

import dataclasses

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import arrivals_impact as ar
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BOARDS, COMMANDER, LIMITED
from mtg_utils._analysis.links.life_impact import chance
from mtg_utils._proof_kit import coverage as cv
from mtg_utils.testkit import test_card

BOARD_NAMES = ("limited", "brawl", "commander")
#: each Q4 row's example card, its word and the event part its reading fills
EXAMPLES = {
    "Q4.1": ("Green Sun's Zenith", ar.LIBRARY, "yours_creature"),
    "Q4.2": ("Reassembling Skeleton", ar.ITSELF, "yours_creature"),
    "Q4.3": ("Sneak Attack", ar.HAND, "yours_creature"),
    "Q4.4": ("Luminous Broodmoth", ar.WATCHED, "yours_creature"),
    "Q4.5": ("The Eldest Reborn", ar.NOT_AT_ARRIVAL, "yours_creature"),
    "Q4.6": ("Rise of the Dark Realms", ar.ALL_GRAVEYARDS, "yours_creature"),
    "Q4.7": ("Leyline of Sanctity", ar.BEGINS, "yours_noncreature"),
    "Q4.8": ("Argivian Restoration", ar.NONCREATURE_PUT, "yours_noncreature"),
}
#: (row, board) -> (the event part's hand value, the presence's) from hand.txt
HAND = {
    ("Q4.1", "limited"): (0.701147, 0.0),
    ("Q4.1", "brawl"): (0.497079, 0.0),
    ("Q4.1", "commander"): (0.584546, 0.0),
    ("Q4.2", "limited"): (0.440034, 0.0),
    ("Q4.2", "brawl"): (0.356723, 0.0),
    ("Q4.2", "commander"): (0.513254, 0.0),
    ("Q4.3", "limited"): (0.668421, 0.0),
    ("Q4.3", "brawl"): (0.607519, 0.0),
    ("Q4.3", "commander"): (0.876573, 0.0),
    ("Q4.4", "limited"): (0.631842, 0.0),
    ("Q4.4", "brawl"): (0.286554, 0.0),
    ("Q4.4", "commander"): (0.698908, 0.0),
    ("Q4.5", "limited"): (0.40434, 3.745445),
    ("Q4.5", "brawl"): (0.303097, 2.877081),
    ("Q4.5", "commander"): (0.438784, 4.110149),
    ("Q4.6", "limited"): (2.501171, 22.218165),
    ("Q4.6", "brawl"): (1.941411, 17.709885),
    ("Q4.6", "commander"): (6.012051, 54.118121),
    ("Q4.7", "limited"): (0.395833, 0.0),
    ("Q4.7", "brawl"): (0.451612, 0.0),
    ("Q4.7", "commander"): (0.353723, 0.0),
    ("Q4.8", "limited"): (0.106035, 0.0),
    ("Q4.8", "brawl"): (0.064078, 0.0),
    ("Q4.8", "commander"): (0.095946, 0.0),
}
FORMULAS = {
    ar.USES,
    ar.TIMED_BY_USES,
    ar.EVERY_GRAVEYARD,
    ar.OPENING_HAND,
    ar.NONCREATURE_SUPPLY,
}


def _q4_rows() -> list[dict]:
    return [
        r
        for r in qp.table()["rows"]
        if r["family"] == ar.ENTERS and r["id"].startswith("Q4.")
    ]


def _within(value: float, hand: float) -> bool:
    lo, hi = sorted((hand * 0.99, hand * 1.01))
    return lo <= value <= hi


@pytest.mark.parametrize("board", BOARD_NAMES)
@pytest.mark.parametrize("row", list(EXAMPLES))
def test_a_rows_example_reads_its_hand_value(row, board):
    """The row's example card through ``arrivals``: its event part and its
    presence at the hand value within 1%, both sides; status QUICK PASS; no
    word left."""
    name, _word, part = EXAMPLES[row]
    events, presence = HAND[(row, board)]
    got = ar.arrivals(test_card(name), BOARDS[board])
    assert _within(getattr(got, part).value, events), (row, board)
    assert _within(got.presence.value, presence), (row, board)
    assert getattr(got, part).status == qp.QUICK
    assert got.left == ()
    assert any(w.startswith(f"quick pass {row}:") for w in getattr(got, part).why)


# invariant: the Q4 rows' own words are unchanged; the AB rows are left out
def test_every_q4_row_names_its_word_formula_and_mark():
    rows = _q4_rows()
    assert [r["id"] for r in rows] == list(EXAMPLES)
    families = {f.name for f in fm.FAMILIES}
    for r in rows:
        name, word, _part = EXAMPLES[r["id"]]
        assert qp.word_of(r) == word
        assert r["example"] == name
        assert r["family"] in families
        assert r["formula"] in FORMULAS
        assert r["status"] == qp.QUICK
        assert r["direction"] in ("high", "low", "either")
        assert r["mark"].startswith(f"quick pass {r['id']}:")


@pytest.mark.parametrize("row", list(EXAMPLES))
def test_a_rows_example_is_covered_by_a_quick_pass_reading(row):
    """Its coverage row: an enter link read with input quick pass, and its
    ability counted (class A) at its worst input, quick pass."""
    got = fm.card_row(test_card(EXAMPLES[row][0]))
    links = [lk for h in [*got["units"], *got["keywords"]] for lk in h["links"]]
    assert any(lk["family"] == "enters" and lk["input"] == qp.QUICK for lk in links)
    assert any(a.cls == cv.A and a.input == qp.QUICK for a in ac.classify(got))


# invariant: the words the batch leaves hold on batch 1's code too; each must stay,
# and a link a row declines says WHY (G292.5: the land, the narrowing, the zone, the
# untyped card)
@pytest.mark.parametrize(
    ("name", "word", "why"),
    [
        # its own exile's cards: another family's events of mixed kinds
        ("Gisa, Glorious Resurrector", ar.OWN_EXILE, ar.OWN_EXILE),
        # an opponent's library (in no view)
        ("Bribery", ar.NO_VIEW, ar.NO_VIEW),
        # each player puts from their hand, lands among them
        ("Show and Tell", ar.HAND, ar.ZONE_UNREAD),
        # a land a library put can take: the mana family's land put
        ("Zimone's Experiment", ar.LIBRARY, ar.LAND_PUT),
        ("Archdruid's Charm", ar.LIBRARY, ar.LAND_PUT),
        # every graveyard's noncreature cards
        ("Breach the Multiverse", ar.ALL_GRAVEYARDS, ar.NONCREATURE_PUT),
        # every graveyard, repeating: a loyalty ability's "all" (the review's R1)
        ("Liliana Vess", ar.ALL_GRAVEYARDS, ar.ALL_GRAVEYARDS),
        # a narrowing the noncreature supply does not read (a Cave)
        ("Glimpse the Core", ar.NONCREATURE_PUT, ar.NARROWING_UNREAD),
        # a mana value bound by X on named noncreature types: a narrowing too
        ("Dance of the Manse", ar.NONCREATURE_PUT, ar.NARROWING_UNREAD),
        # a one-shot at another moment whose narrowing the supply does not read
        ("Junji, the Midnight Sky", ar.NOT_AT_ARRIVAL, ar.NARROWING_UNREAD),
        # a delayed "when it dies this turn, return it": the watched card, no
        # supply reanimation (G292.4)
        ("Golden Guardian", ar.NOT_AT_ARRIVAL, ar.WATCHED),
        ("Beifong's Bounty Hunters", ar.NOT_AT_ARRIVAL, ar.WATCHED),
        # a land the tree leaves untyped ("if it's a land card"), a permanent card
        ("Risen Reef", ar.LIBRARY, ar.UNTYPED_PUT),
        ("Commander Spock", ar.LIBRARY, ar.UNTYPED_PUT),
        ("Deep Space 9", ar.LIBRARY, ar.UNTYPED_PUT),
        # a name, a creature subtype, an Equipment search: share 1 stands for none
        ("Elvish Clancaller", ar.LIBRARY, ar.NARROWING_UNREAD),
        ("Gishath, Sun's Avatar", ar.LIBRARY, ar.NARROWING_UNREAD),
        ("Stoneforge Mystic", ar.HAND, ar.NARROWING_UNREAD),
    ],
)
def test_a_word_the_batch_leaves_keeps_it(name, word, why):
    card = test_card(name)
    links = [lk for lk in card_enter_links(card) if ar.link_word(lk) == word]
    assert links, (name, word)
    for board in (LIMITED, BOARDS["commander"]):
        got = ar.arrivals(card, board)
        assert any(w.startswith(why) for w, _unit in got.left), (name, why, got.left)
    for link in links:
        assert ar.quick_reading(link, card, LIMITED) is None
        assert ar.left_word(link).startswith(why), (name, ar.left_word(link))


def test_a_count_the_text_names_is_put_each_use():
    """Tooth and Nail ("up to two creature cards from your hand"): two a use at
    hold share 1; a dig's kept cards (Turntimber Symbiosis) one a use, marked."""
    card = test_card("Tooth and Nail")
    (link,) = (lk for lk in card_enter_links(card) if ar.link_word(lk) == ar.HAND)
    plan = ar.use_plan(link, card, LIMITED)
    uses = sum(count for _turn, count in plan.profile)
    want = 2 * uses * chance(ar._as_life(plan.read))
    got = ar.arrivals(card, LIMITED).yours_creature
    assert _within(got.value, want)
    assert ar.ONE_A_USE not in got.why
    dig = ar.arrivals(
        test_card("Turntimber Symbiosis // Turntimber, Serpentine Wood"), LIMITED
    )
    assert ar.ONE_A_USE in dig.yours_creature.why


def test_a_quick_reading_is_the_worst_status():
    """A quick part ranks below stated in the family's own order and its input
    line names the row."""
    assert ar._worst(["stated", qp.QUICK, "measured"]) == qp.QUICK
    card = test_card("Leyline of Sanctity")
    (link,) = card_enter_links(card)
    line = fm._arrivals_inputs(card, link, LIMITED)
    assert line.startswith(f"{qp.QUICK}: ")
    assert "Q4.7" in line


def test_every_graveyard_is_taken_as_independent():
    """Rise of the Dark Realms ("all creature cards from all graveyards"): yours
    and each opponent's own graveyard, taken as independent (stated), more on
    Commander's three opponents than on limited's one."""
    card = test_card("Rise of the Dark Realms")
    limited, commander = ar.arrivals(card, LIMITED), ar.arrivals(card, COMMANDER)
    assert ar.INDEPENDENT in commander.yours_creature.why
    assert commander.yours_creature.value > 2 * limited.yours_creature.value


@pytest.mark.parametrize("name", ["Risen Reef", "Deep Space 9", "Elvish Clancaller"])
def test_an_untyped_or_narrowed_put_holds_no_quick_part(name):
    """G292.1, G292.3: a library put whose card the tree leaves untyped, or
    whose narrowing a share of 1 does not stand for, is read by no quick row."""
    got = ar.arrivals(test_card(name), LIMITED)
    for part in (got.yours_creature, got.yours_noncreature, got.presence):
        assert not part.value
        assert part.status != qp.QUICK


@pytest.mark.parametrize("name", ["Green Sun's Zenith", "Tooth and Nail"])
def test_a_typed_search_narrowed_by_a_colour_or_a_value_stays_quick(name):
    """G292.3: a card type, a colour or a mana value bound stay IN at share 1."""
    got = ar.arrivals(test_card(name), LIMITED)
    assert got.yours_creature.value
    assert got.yours_creature.status == qp.QUICK


@pytest.mark.parametrize(
    ("name", "word"),
    [("Urza's Saga", ar.LIBRARY), ("Kinnan, Bonder Prodigy", ar.LIBRARY)],
)
def test_a_mana_cost_bound_and_a_negated_subtype_are_read_kinds(name, word):
    """G299.2: a mana-cost bound (Urza's Saga) and a negated subtype ("non-Human":
    Kinnan) barely narrow, as a mana value bound: read at find share 1."""
    card = test_card(name)
    links = [lk for lk in card_enter_links(card) if ar.link_word(lk) == word]
    assert links, (name, word)
    assert any(ar.quick_reading(lk, card, LIMITED) is not None for lk in links)
    assert not any(ar.left_word(lk).startswith(ar.NARROWING_UNREAD) for lk in links)


def test_an_unrecognised_narrowing_token_fails_closed():
    """A hand-built link carrying a token no kind names stays unread."""
    card = test_card("Green Sun's Zenith")
    (link,) = (lk for lk in card_enter_links(card) if ar.link_word(lk) == ar.LIBRARY)
    assert ar.quick_reading(link, card, LIMITED) is not None
    odd = dataclasses.replace(link, narrowed=(*link.narrowed, "Zorp:Blat"))
    assert ar.quick_reading(odd, card, LIMITED) is None
    assert ar.left_word(odd) == f"{ar.NARROWING_UNREAD}: Zorp:Blat"


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Tergrid, God of Fright // Tergrid's Lantern", ar.WATCHED),
        ("The Restoration of Eiganjo // Architect of Restoration", ar.NOT_AT_ARRIVAL),
    ],
)
def test_an_untyped_put_from_any_zone_holds_no_quick_part(name, word):
    """G299.3: a put whose card is untyped on the link ("permanent card") is no
    creature in any row, the graveyard rows too."""
    card = test_card(name)
    links = [lk for lk in card_enter_links(card) if ar.link_word(lk) == word]
    assert links, (name, word)
    for link in links:
        if link.types:
            continue
        assert ar.quick_reading(link, card, LIMITED) is None
        assert ar.left_word(link) == ar.UNTYPED_PUT
    got = ar.arrivals(card, LIMITED)
    assert not got.yours_creature.value
    assert got.yours_creature.status != qp.QUICK


def test_a_typed_graveyard_reanimation_stays_read():
    """G299.3: a typed one-shot reanimation (The Eldest Reborn, Q4.5) stays."""
    got = ar.arrivals(test_card("The Eldest Reborn"), LIMITED)
    assert got.yours_creature.value
    assert got.yours_creature.status == qp.QUICK


def test_the_battlefield_arm_of_a_return_to_hand_holds_its_word():
    """G302: Doctor Jane Foster's "instead" arm is no put from the hand: its word,
    no quick part on three boards; Sneak Attack's chosen hand put stays read."""
    card = test_card("Doctor Jane Foster")
    links = [lk for lk in card_enter_links(card) if ar.link_word(lk) == ar.HAND]
    assert links
    for link in links:
        assert ar.left_word(link) == ar.BATTLEFIELD_ARM
    for board in (LIMITED, BOARDS["brawl"], COMMANDER):
        got = ar.arrivals(card, board)
        assert not got.yours_creature.value
        assert got.yours_creature.status != qp.QUICK
        assert any(w == ar.BATTLEFIELD_ARM for w, _u in got.left)
    assert ar.arrivals(test_card("Sneak Attack"), LIMITED).yours_creature.value
