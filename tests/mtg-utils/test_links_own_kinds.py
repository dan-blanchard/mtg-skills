"""What stands beside a card of yours that is out (ADR-0070's amendment "what stands
beside it"): another of its kind, a lord's kind, a one-coloured card's own lands. The
hand figures are ``impact/own-kinds/hand.py``'s, from the raw counts."""

import hashlib
from pathlib import Path

import pytest

import mtg_utils
from mtg_utils import testkit
from mtg_utils._analysis import value_readout
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import having, how_many
from mtg_utils._analysis.links.card_kinds import at_home
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED

BESIDE = Path(mtg_utils.__file__).parent / "data/kinds_beside.json"
BESIDE_SHA256 = "a8bfca078c49276adc73ecfd1feb281aed3e3937ab48565ae2e4b8f0cc09b355"
ALLY, RAT = "Subtype:Ally", "Subtype:Rat"


def _another(kind, turn, board=LIMITED, least=1):
    return having.creatures(kind, least, board, turn, out=True, itself=False)


def test_the_beside_file_is_the_scripts():
    assert hashlib.sha256(BESIDE.read_bytes()).hexdigest() == BESIDE_SHA256


def test_another_ally_is_not_the_ally_that_asks():
    """Own turn 2: an Ally is out on 0.403 of the turns, two on 0.026: beside a
    creature card that is out one more stands on 0.062 of them."""
    assert _another(ALLY, 2) == pytest.approx(0.062, abs=0.001)
    assert _another(ALLY, 5) == pytest.approx(0.588, abs=0.001)


def test_a_kind_is_never_likelier_than_another_creature():
    for kind in having.kinds_beside()["beside"]:
        if kind == having.CREATURE:
            continue
        for turn in range(1, 13):
            for least in (1, 2, 3):
                most = LIMITED.untapped_others(least, turn)
                got = _another(kind, turn, least=least)  # none: no kind of creature
                assert got is None or got <= most, (kind, turn)


def test_the_decks_built_round_a_kind_are_not_read():
    """Two Rats of the turns with one (0.362 on own turn 5) are the Rat decks' own:
    the average deck of the sets that play them holds another on 0.118 (decision 77)."""
    held = having.kinds_held()["held"][RAT]["5"]
    assert _another(RAT, 5) == pytest.approx(0.118, abs=0.001)
    assert _another(RAT, 5) < held[1] / held[0] / 2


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
            BRAWL,
            0.1539,
        ),  # own-turns and own-kinds  ; the step on the same creature, 2026-12-25
        (
            "Goblin King",
            LIMITED,
            0.1442,
        ),  # own-turns and own-kinds  ; the step on the same creature, 2026-12-25
        (
            "Goblin King",
            BRAWL,
            0.0835,
        ),  # own-turns and own-kinds  ; the step on the same creature, 2026-12-25
        (
            "Merfolk Mistbinder",
            LIMITED,
            0.1122,
        ),  # own-turns and own-kinds  ; the step on the same creature, 2026-12-25
        (
            "Merfolk Mistbinder",
            BRAWL,
            0.04073,
        ),  # own-turns and own-kinds  ; the step on the same creature, 2026-12-25
    ],
)
def test_a_lord_reads_its_kind_where_it_is_played(name, board, hand):
    card = testkit.test_card(name)
    parts = [bi.link_boosted(lk, card, board) for lk in bo.card_boost_links(card)]
    lord = next(p for p in parts if p.kind == bi.ANTHEM and p.value)
    assert lord.value == pytest.approx(hand, rel=0.005)


def test_a_group_share_by_kind():
    """A creature type its own sets', a token on Brawl (whose file holds cards alone)
    and a colour the pooled share as given."""
    dragon = having.group_share("Subtype:Dragon", 0.0056, 5, LIMITED)
    assert dragon == having.kinds_beside()["share"]["Subtype:Dragon"]["5"] > 0.0056
    assert having.group_share("Subtype:Zombie & Token", 0.01, 5, BRAWL) == 0.01
    assert having.group_share("HasColor:White", 0.3, 5, LIMITED) == 0.3
    # an outlaw (CR 700.12) is a choice of five types, written as one token
    outlaw = "Subtype:Assassin|Mercenary|Pirate|Rogue|Warlock"
    beside = having.kinds_beside()["share"][outlaw]["5"]
    assert having.group_share(outlaw, 0.1, 5, LIMITED) == beside > 0.2
    assert having.group_share(outlaw, 0.1, 5, BRAWL) == 0.08898
    assert having.group_share("Subtype:Dragon", 0.0056, 5, BRAWL) == 0.03434


def test_a_one_coloured_cards_own_lands():
    """Own turn 5: 2.06 lands of its own type beside a one-coloured card, where 0.6 of
    all lands was 2.80; a card of two colours, another type and Brawl read as before."""
    mono = {"color_identity": ["G"]}
    levels = bp.levels_on("basic:Forest", mono, LIMITED, 5)
    assert sum(n * share for n, share in levels) == pytest.approx(2.06, abs=0.01)
    assert sum(share for _n, share in levels) == pytest.approx(1)
    assert having.own_basics("basic:Island", ["G"], 5, LIMITED) == ()
    assert having.own_basics("basic:Forest", ["G", "R"], 5, LIMITED) == ()
    assert having.own_basics("basic:Forest", ["G"], 5, BRAWL) == ()


def test_a_creature_with_a_counter_is_one_of_yours_at_the_boards_share():
    """ "With a +1/+1 counter on it": each creature 0.2, never the condition's 0.7."""
    card = testkit.test_card("Expanding Ooze")
    link = next(lk for lk in bo.card_boost_links(card) if lk.narrowed == ("Modified",))
    assert bi.loose_pick(link, card, LIMITED)[1:] == (None, bi.STATE_ROW)
    asks = bi.replace(link, narrowed=("Counters:GE:1:P1P1",))
    easy, there, row = bi.loose_pick(asks, card, LIMITED)
    assert (easy.narrowed, row) == ((), bi.HAS_COUNTER_ROW)
    want = 1 - sum(q * 0.8**n for n, q in LIMITED.spread("yours", 5, out=True))
    assert there(5) == pytest.approx(want)
    assert there(5) < 0.7


def test_a_haste_to_a_kind_reads_the_kinds_own_share():
    """Goblin Warchief: the arrival turn's attack of later Goblins by hand 0.063 of an
    opponent's life (0.0263 at the 24 sets' share, times 2.39 as Goblin King's 0.2039 /
    0.0852), beside its own as it comes, a Goblin too (``own_haste``: 0.891)."""
    warchief = testkit.test_card("Goblin Warchief")
    (haste,) = (lk for lk in bi.card_boost_links(warchief) if lk.keywords)
    later, _uses = bi.given_haste(haste, warchief, LIMITED)
    assert later == pytest.approx(0.063, rel=0.01)
    own, _status = bi.own_haste(haste, warchief, LIMITED)
    assert bi.boosted(warchief, LIMITED).life == pytest.approx(later + own)


def test_an_arriving_creatures_counters_read_the_kinds_own_share():
    """Giada, Font of Hope: your Angels' share in the sets that play them (the code's
    figure, not by hand; 0.046 at the 24 sets' share)."""
    giada = bi.boosted(testkit.test_card("Giada, Font of Hope"), LIMITED)
    assert giada.yours == pytest.approx(
        0.1332, rel=0.01
    )  # the step on the same creature, 2026-12-25


def test_a_line_of_several_kinds_is_one_kind():
    """Spider-Ham: his eighteen kinds are read as one (0.387 of your creatures on own
    turn 5) and split as their own shares stand; no line, kind or turn is above 1, and
    a board of one composition adds its kinds as they are."""
    shares = having.kinds_beside()["share"]
    assert all(0 <= v <= 1 for row in shares.values() for v in row.values())
    lines = [
        k for k in shares if k.startswith("Either:Subtype:") and having.names_a_type(k)
    ]
    ham = next(k for k in lines if "Boar" in k)
    for line in lines:
        arms = [a for a in line.removeprefix("Either:").split("|") if a in shares]
        for turn in (int(t) for t in shares[line]):
            parts = [having.line_part(a, line, 0.0, turn, LIMITED) for a in arms]
            assert sum(parts) <= 1
            assert sum(parts) == pytest.approx(
                having.group_share(line, 0.0, turn, LIMITED)
            )
    spider = "Subtype:Spider"
    assert having.line_part(spider, ham, 0.0, 5, BRAWL) == having.group_share(
        spider, 0.0, 5, BRAWL
    )
    card = testkit.test_card("Spider-Ham, Peter Porker")
    assert bi.boosted(card, LIMITED).yours == pytest.approx(
        1.012,
        rel=0.01,  # the step on the same creature, 2026-12-25
    )  # own-turns and own-kinds


def test_a_colourless_card_reads_the_counted_lands_of_its_type():
    """Nightmare Lash: the Swamps of a deck that plays them (2.06 on own turn 5),
    not 0.6 of all lands."""
    assert having.own_basics("basic:Swamp", [], 5, LIMITED)
    assert not having.own_basics("basic:Swamp", ["W"], 5, LIMITED)
    assert not having.own_basics("basic:Swamp", [], 5, BRAWL)
    lash = bi.boosted(testkit.test_card("Nightmare Lash"), LIMITED)
    assert lash.yours == pytest.approx(
        2.829, rel=0.01
    )  # the step on the same creature, 2026-12-25


def test_a_count_of_outlaws_is_the_five_types_as_one_kind():
    """Laughing Jasper Flint, an outlaw himself, exiles a card for each outlaw you
    control: he and about .9 more beside him in his set's decks, never one card alone
    (.405 cards at one)."""
    flint = testkit.test_card("Laughing Jasper Flint")
    (link,) = card_draw_links(flint)
    assert link.amount_at == (
        f"{having.YOURS}Subtype:Assassin|Mercenary|Pirate|Rogue|Warlock",
        1,
    )
    here = at_home(flint, LIMITED)
    named = how_many.one_use(link.amount_at, link, flint, here, 6)
    assert 1.6 <= named <= 2.1
    assert 0.6 <= cards_gained(flint, here) <= 0.8


def test_a_size_of_two_kinds_counts_its_own_card():
    """The Mycotyrant, a Fungus, is as big as your Fungi and Saprolings: himself, one
    at least (7.484 points), and the few beside him in his set's decks (.03 to .04 of
    your creatures)."""
    card = testkit.test_card("The Mycotyrant")
    (body,) = (
        figure.value
        for family in value_readout.card_readout(card, LIMITED).families
        if family.family == "creature body"
        for figure in family.figures
    )
    assert 7.55 <= body <= 8.0
