"""The body of a creature put into play (rows AB.1 to AB.7): each figure against a
hand value worked from the pinned inputs (``impact/arriving-bodies/hand.py`` and
``hand2.py``), through the arrivals family's public read."""

import hashlib
import json
from pathlib import Path

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import arrivals_impact as ar
from mtg_utils._analysis.links import arriving_bodies as arb
from mtg_utils._analysis.links import at_once
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, returns_input

FAMILY = next(f for f in fm.FAMILIES if f.label == "arrivals")
YOURS = "yours creature"
POINTS = "yours, the arrivals' presence"
MANA = "a return's mana"
HAND_CARDS = "cards put from your hand"
FILE = Path(ar.__file__).parents[2] / "data" / "returns.json"
FILE_SHA256 = "96038b7d8e5b5901cdb408d2c2e201870624599bcf68a4492e057ed69d843461"

EXAMPLES = {
    "tunnel": testkit.test_card("Tunnel Rats"),
    "haunt": testkit.test_card("Haunt of the Dead Marshes"),
    "skeleton": testkit.test_card("Reassembling Skeleton"),
    "vessel": testkit.test_card("Infernal Vessel"),
    "hellcat": testkit.test_card("Hellcat, Undying Vigilante"),
    "wolf": testkit.test_card("Young Wolf"),
    "fake": testkit.test_card("Fake Your Own Death"),
    "stamina": testkit.test_card("Supernatural Stamina"),
    "landmark": testkit.test_card("Oteclan Landmark"),
    "patrol": testkit.test_card("Briarbridge Patrol"),
    "company": testkit.test_card("Collected Company"),
    "curiosity": testkit.test_card("Enduring Curiosity"),
    "whip": testkit.test_card("Whip of Erebos"),
    "bears": testkit.test_card("Grizzly Bears"),
    "dead": testkit.test_card("Haunted Dead"),
    "beckoner": testkit.test_card("Perigee Beckoner"),
    "miner": testkit.test_card("Forsaken Miner"),
    "iceberg": testkit.test_card("Inverted Iceberg"),
    "nahiri": testkit.test_card("Nahiri, the Harbinger"),
    "velocity": testkit.test_card("Terminal Velocity"),
    "shadowfax": testkit.test_card("Shadowfax, Lord of Horses"),
    "troll": testkit.test_card("Old-Growth Troll"),
    "lion": testkit.test_card("Bronzehide Lion"),
    "yue": testkit.test_card("Princess Yue"),
    "yedora": testkit.test_card("Yedora, Grave Gardener"),
    "vraska": testkit.test_card("Vraska, the Silencer"),
    "ashcloud": testkit.test_card("Ashcloud Phoenix"),
    "quicksilver": testkit.test_card("Quicksilver, Brash Blur"),
    "kaito": testkit.test_card("Kaito Shizuki"),
    "garruk": testkit.test_card("Garruk, Unleashed"),
    "surprise": testkit.test_card("Smuggler's Surprise"),
    "magda": testkit.test_card("Magda, Brazen Outlaw"),
    "ghostform": testkit.test_card("Kaya's Ghostform"),
    "fortitude": testkit.test_card("Fungal Fortitude"),
    "minion": testkit.test_card("Minion's Return"),
    "forebear": testkit.test_card("Falkenrath Forebear"),
    "troll_king": testkit.test_card("Feasting Troll King"),
    "limit_break": testkit.test_card("Vincent's Limit Break"),
    "akul": testkit.test_card("Akul the Unrepentant"),
}
#: (card, board) -> (returns or puts, points, the returns' mana, cards from hand)
HAND = {
    # the points of the printed bodies: the curve by size, 2026-12-24
    # each at the card's OWN counted returns (left-numbers-2/hand_returns.py): on
    # limited its first returns a game with a cast x the share of copies cast
    # (Haunt .383 x .903, Skeleton .620 x .873), on Brawl its own ratio over the pooled
    ("tunnel", "limited"): (0.256, 1.73, -0.49, 0),
    ("tunnel", "brawl"): (0.202, 1.43, -0.40, 0),
    ("haunt", "limited"): (0.346, 1.90, -0.44, 0),
    ("haunt", "brawl"): (0.328, 1.99, -0.45, 0),
    ("skeleton", "limited"): (0.541, 2.92, -0.45, 0),
    ("skeleton", "brawl"): (0.430, 2.39, -0.36, 0),
    ("hellcat", "limited"): (0.467, 6.14, 0, 0),
    ("hellcat", "brawl"): (0.377, 5.11, 0, 0),
    # 7.71 and 5.28 less the 2/1's rents on the copies that died and still stand
    ("vessel", "limited"): (0.597, 6.50, 0, 0),
    ("vessel", "brawl"): (0.406, 4.45, 0, 0),
    ("fake", "limited"): (0.558, 4.83, 0, 0),
    ("fake", "brawl"): (0.437, 3.82, 0, 0),
    ("stamina", "limited"): (0.557, 4.88, 0, 0),
    ("stamina", "brawl"): (0.462, 4.09, 0, 0),
    # an attached creature's death at the counted share (count_attached.py)
    ("ghostform", "limited"): (0.524, 5.33, 0, 0),
    ("fortitude", "limited"): (0.494, 4.57, 0, 0),
    ("minion", "limited"): (0.480, 4.19, 0, 0),
    # of six cards, .222 creatures of mana value 3 or less: one at .778, a second at
    # .399, so 1.177 a cast for the one that was read (.701 and .497 casts)
    ("company", "limited"): (0.825, 8.33, 0, 0),
    ("company", "brawl"): (0.585, 6.05, 0, 0),
    # craft (CR 702.167a): impact/arriving-bodies/hand_craft2.py, at the artifact's
    # own class (its own share 0.857, wait 2); the file's mana value 1, cost 3
    ("landmark", "limited"): (0.518, 7.41, -0.67, 0),
    ("landmark", "brawl"): (0.497, 7.47, -0.70, 0),
}
BOARDS = {"limited": LIMITED, "brawl": BRAWL}


def _read(card: str, board=LIMITED) -> dict[str, float]:
    assert FAMILY.read is not None
    return {f.part: f.value for f in FAMILY.read(EXAMPLES[card], board, None)}


@pytest.mark.parametrize(("card", "board"), sorted(HAND))
def test_a_returned_or_put_creature_reads_its_body(card, board):
    events, points, mana, cards = HAND[card, board]
    got = _read(card, BOARDS[board])
    assert got[YOURS] == pytest.approx(events, abs=0.003)
    assert got[POINTS] == pytest.approx(points, rel=0.03)
    assert got[MANA] == pytest.approx(mana, abs=0.03)
    assert got[HAND_CARDS] == pytest.approx(cards, abs=0.003)


def test_a_card_counted_by_itself_comes_back_as_often_as_it_was_seen_to():
    """Phoenix Chick's return ("Whenever you attack with three or more creatures, you
    may pay {R}{R}"), logged in .088 of the games it was cast in: .079 a seen copy, not
    the .21 of the five priced returns pooled. Wickerfolk Indomitable, which no file
    counts, keeps the pooled share of the returns for mana."""
    chick = testkit.test_card("Phoenix Chick")
    link = next(k for k in ar.card_enter_links(chick) if arb.way(k, chick) == "trigger")
    got = arb.link_arrived(link, chick, LIMITED).events.yours_creature
    assert got == pytest.approx(0.0878 * 0.903, abs=0.002)
    paid = returns_input()["kinds"]["paid"]
    own = {row["name"]: row["share"] for row in paid["by_card"].values()}
    assert own["Haunt of the Dead Marshes"] == 0.8451
    assert arb._share("paid", EXAMPLES["haunt"]) == 0.8451
    assert arb._share("paid", EXAMPLES["bears"]) == paid["share"]


def test_a_cheaper_return_happens_more_and_a_bigger_body_is_worth_more():
    """Reassembling Skeleton (a 1/1, 2 mana) and Tunnel Rats (a 2/2, 5 mana), the same
    stay: a return of the first is likelier, one of the second worth the more by its
    size (5.41 points against 6.77 a return, own turn by own turn)."""
    cheap, dear = _read("skeleton"), _read("tunnel")
    assert cheap[YOURS] > dear[YOURS] > 0
    assert -cheap[MANA] < -dear[MANA]
    assert dear[POINTS] / dear[YOURS] > 1.2 * cheap[POINTS] / cheap[YOURS] > 0


@pytest.mark.parametrize(
    "card", ["tunnel", "haunt", "skeleton", "vessel", "hellcat", "wolf", "dead"]
)
def test_a_return_is_worth_at_most_the_bodys_own(card):
    own = bp.presence(EXAMPLES[card], LIMITED).value
    assert 0 < _read(card)[POINTS] <= own


def test_a_tapped_return_loses_half_its_first_turns_rent():
    body = arb.cb.card_body(EXAMPLES["tunnel"])
    plain = arb.body_worth(body, EXAMPLES["tunnel"], LIMITED, 5)
    tapped = arb.body_worth(body, EXAMPLES["tunnel"], LIMITED, 5, tapped=True)
    rent = sum(p for _s, _c, p in bp.rents_on(body, LIMITED, 5))
    assert plain - tapped == pytest.approx(rent / 2)


def test_the_readings():
    want = {
        "tunnel": arb.PAID,
        "dead": arb.CARDS,
        "miner": arb.TRIGGER,
        "wolf": arb.DIES,
        "landmark": arb.CRAFT,
        "iceberg": arb.CRAFT,
        "fake": arb.GRANTED,
        "beckoner": arb.ARRIVAL,
        "company": arb.AVERAGE,
        "curiosity": "",
        "whip": arb.ONE_TURN_PUT,
        "nahiri": arb.ONE_TURN_PUT,
        "velocity": arb.ONE_TURN_PUT,
    }
    got = {
        card: {
            arb.way(link, EXAMPLES[card]) for link in ar.counted_links(EXAMPLES[card])
        }
        for card in want
    }
    assert got == {card: {kind} for card, kind in want.items()}


def test_a_payment_is_charged_and_a_return_as_no_creature_is_named():
    (miner,) = ar.counted_links(EXAMPLES["miner"])
    (curiosity,) = ar.counted_links(EXAMPLES["curiosity"])
    assert (miner.pays, miner.gives_up) == (1, False)
    assert curiosity.returns_as == "noncreature"
    assert _read("miner")[MANA] < 0


def test_a_craft_says_its_materials_are_not_charged():
    (link,) = ar.counted_links(EXAMPLES["landmark"])
    got = arb.link_arrived(link, EXAMPLES["landmark"], LIMITED)
    assert arb.MATERIALS in got.marks
    assert FAMILY.worth is not None
    assert FAMILY.worth(EXAMPLES["landmark"], link, None, LIMITED)


# half of that turn's rent: the attack its haste makes, for it is gone before it could
# block. Nahiri's body comes by her ultimate: half of 0.273 at the counted share of the
# walkers that use one, at its own turn (the amendment "a walker's ultimate, at its own
# turn"); of 1.31 where every copy used it as early as it could
@pytest.mark.parametrize(
    ("card", "points"), [("nahiri", 0.273 / 2), ("velocity", 2.41 / 2)]
)
def test_a_body_that_leaves_the_same_turn_reads_half_that_turns_rent(card, points):
    assert _read(card)[POINTS] == pytest.approx(points, rel=0.03)
    assert all(link.lasts for link in ar.counted_links(EXAMPLES[card]))


def test_an_enduring_card_is_not_owed_and_a_body_for_one_turn_is_priced():
    (curiosity,) = ar.counted_links(EXAMPLES["curiosity"])
    assert FAMILY.learned is not None
    assert FAMILY.learned(curiosity, None) == "put into play"
    assert _read("curiosity")[POINTS] == 0
    assert _read("whip")[POINTS] == pytest.approx(1.03 / 2, rel=0.03)
    (whip,) = [link for link in ar.counted_links(EXAMPLES["whip"]) if link.from_zone]
    assert FAMILY.learned(whip, None) == ac.MISSING_BODY
    assert FAMILY.worth is not None
    assert FAMILY.worth(EXAMPLES["whip"], whip, None, LIMITED)


@pytest.mark.parametrize("card", ["troll", "lion", "yue", "yedora", "vraska"])
def test_a_return_as_no_creature_has_no_body_and_is_not_owed(card):
    """An Aura (CR 205.1a), a land and a Treasure, each typed in the tree."""
    links = [x for x in ar.counted_links(EXAMPLES[card]) if x.returns_as]
    assert links
    assert {x.returns_as for x in links} == {"noncreature"}
    assert _read(card)[POINTS] == 0
    assert FAMILY.learned is not None
    assert {FAMILY.learned(x, None) for x in links} == {"put into play"}


def test_a_face_down_return_is_a_two_two_until_it_turns():
    links = [x for x in ar.counted_links(EXAMPLES["ashcloud"]) if x.returns_as]
    assert {x.returns_as for x in links} == {"face down"}
    # returns x (a 2/2's rent, the printed body's where the morph cost fits), by turn
    assert 3.28 < _read("ashcloud")[POINTS] < 5.46  # by hand 4.37; the band is 25%
    assert FAMILY.learned is not None
    assert {FAMILY.learned(x, None) for x in links} == {ac.MISSING_BODY}


def test_a_card_that_begins_in_play_is_priced_once():
    (link,) = ar.counted_links(EXAMPLES["quicksilver"])
    assert link.delivery == "begin_game"
    assert _read("quicksilver")[POINTS] == 0
    assert FAMILY.learned is not None
    assert FAMILY.learned(link, None) == "begins in play"


@pytest.mark.parametrize("card", ["kaito", "garruk"])
def test_an_emblems_put_has_no_body_and_is_learned(card):
    links = [x for x in ar.counted_links(EXAMPLES[card]) if x.delivery == "emblem"]
    assert links
    assert all(arb.way(x, EXAMPLES[card]) == "" for x in links)
    assert all(
        arb.link_arrived(x, EXAMPLES[card], LIMITED).events.presence == 0 for x in links
    )
    assert FAMILY.learned is not None
    assert {FAMILY.learned(x, None) for x in links} == {"put into play"}


@pytest.mark.parametrize(
    ("card", "why"),
    [
        ("patrol", arb.NOBODY_COUNTS),
        ("surprise", arb.MODE_WAITS),
    ],
)
def test_a_put_nobody_counted_reads_no_points_and_is_learned(card, why):
    (link,) = ar.counted_links(EXAMPLES[card])
    got = arb.link_arrived(link, EXAMPLES[card], LIMITED)
    assert got.events.yours_creature > 0
    assert got.events.presence == 0
    assert why in got.marks
    assert FAMILY.learned is not None
    # a number nobody knows how to make is the games' to teach (G611 (a)); a mode
    # that waits is not such a put
    learned = ac.MISSING_BODY if card == "surprise" else "put into play"
    assert FAMILY.learned(link, None) == learned


def test_a_put_priced_by_the_cards_own_treasures_reads_nothing():
    """Magda, Brazen Outlaw: "Sacrifice five Treasures" is paid by the Treasures her
    own ability makes, whose supply is unread (use-costs, ruling (A))."""
    (link,) = ar.counted_links(EXAMPLES["magda"])
    got = arb.link_arrived(link, EXAMPLES["magda"], LIMITED)
    assert (got.events.yours_creature, got.events.presence) == (0, 0)
    assert at_once.unread(link, LIMITED) == at_once.OWN_MAKING


@pytest.mark.parametrize("card", ["forebear", "troll_king", "limit_break", "akul"])
def test_an_own_return_and_a_tiered_mode_keep_their_bodies(card):
    """The card's own return for tokens has a counted share, tiered is not spree, and
    a cost of three creatures is not the ruling's count of one subtype."""
    assert _read(card)[POINTS] > 0


def test_a_priced_put_no_longer_says_its_worth_is_unread():
    (link,) = ar.counted_links(EXAMPLES["company"])
    got = arb.link_arrived(link, EXAMPLES["company"], LIMITED)
    assert got.events.presence > 0
    assert ar.EVENTS_ONLY not in got.marks


def test_a_put_from_hand_names_the_card_given_up():
    got = _read("shadowfax")
    assert got[POINTS] > 0
    assert got[HAND_CARDS] == pytest.approx(-got[YOURS])


def test_the_returns_line_is_priced():
    assert FAMILY.worth is not None
    (rats,) = ar.counted_links(EXAMPLES["tunnel"])
    assert FAMILY.worth(EXAMPLES["tunnel"], rats, None, LIMITED)


def test_a_card_with_no_link_has_no_figure():  # invariant: no link, no number
    assert not ar.counted_links(EXAMPLES["bears"])
    assert _read("bears")[POINTS] == 0


def test_the_file_is_pinned_and_its_ratios_come_from_their_own_cells():
    assert hashlib.sha256(FILE.read_bytes()).hexdigest() == FILE_SHA256
    assert returns_input() == json.loads(FILE.read_text())
    for kind, name in (
        ("dies", "Young Wolf"),
        ("paid", "Tunnel Rats"),
        ("craft", "Oteclan Landmark"),
    ):
        cell = returns_input()["kinds"][kind]["cards"][name]
        assert cell["ratio"] == pytest.approx(cell["counted"] / cell["model"], rel=0.01)


# ── a return that asks a price (trigger-rates-2, G547) ─────────────────────────────
@pytest.mark.parametrize(
    ("name", "priced"),
    [
        ("Forsaken Miner", True),
        ("Persistent Marshstalker", True),
        ("Bloodghast", False),
    ],
)
def test_a_priced_return_trigger_reads_its_own_row(name, priced):
    """ "You may pay ... If you do, return this card" reads the file's
    ``trigger_paid`` share; a free one reads the ``trigger`` row, the free cards'
    ratio held at 1."""
    card = testkit.test_card(name)
    link = next(
        lk for lk in ar.card_enter_links(card) if arb.way(lk, card) == "trigger"
    )
    assert arb._share_row("trigger", link) == ("trigger_paid" if priced else "trigger")
    marks = " ".join(arb.link_arrived(link, card, LIMITED).marks)
    assert (arb.PRICED_RETURN in marks) is priced


def test_the_free_return_row_is_the_free_cards_ratio_held_at_one():
    row = returns_input()["kinds"]["trigger"]
    assert row["free_cards"] == ["Sneaky Snacker", "Bloodghast"]
    assert row["share"] == 1.0
    # the number read before the split, kept as information
    assert row["share_all_cards"] == 0.7867


def test_the_priced_return_row_is_an_upper_end_under_the_activated_one():
    """The five priced cards' own ids, logged paid or not (G578): their plain mean,
    under an activated return's share, with a trigger's wait."""
    kinds = returns_input()["kinds"]
    row = kinds["trigger_paid"]
    ratios = [c["ratio"] for c in row["cards"].values()]
    assert row["share"] == pytest.approx(sum(ratios) / len(ratios), abs=1e-4)
    assert row["share"] < kinds["paid"]["share"]
    assert row["wait"] == kinds["trigger"]["wait"]


def test_persistent_marshstalkers_priced_return_in_events():
    """By hand: its own upper end, a logged use in .209 of its games with a cast x .873
    of its copies cast: 0.183; on Brawl what it read at .7867 (.197), at its own .5711:
    0.143 returns per seen copy."""
    card = testkit.test_card("Persistent Marshstalker")
    link = next(
        lk for lk in ar.card_enter_links(card) if arb.way(lk, card) == "trigger"
    )
    for board, want in ((LIMITED, 0.183), (BRAWL, 0.143)):
        got = arb.link_arrived(link, card, board).events.yours_creature
        assert got == pytest.approx(want, rel=0.01)


# invariant: the code's figures; the review's blind hand figures were 8.47 for Evil
# Reawakened (the creature and its two counters) and 4.13 for Infernal Vessel's
# return as a 4/3, at the pooled share: its own count is 1.353 for .981 (7.71), less
# the 2/1's rents on the copies that died and the body number holds in play (1.21)
@pytest.mark.parametrize(
    ("name", "points"),
    [
        ("Evil Reawakened", 7.276),  # the step on the same creature, 2026-12-25
        ("Infernal Vessel", 6.50),
    ],  # from the code  ; the curve by size, 2026-12-24
)
def test_the_grown_body_is_pinned(name, points):
    card = testkit.test_card(name)
    figures = fm.figures_of(FAMILY, card, LIMITED, None)
    got = {f.part: f.value for f in figures}
    assert got[POINTS] == pytest.approx(points, abs=0.02)
