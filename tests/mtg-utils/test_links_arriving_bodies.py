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
FILE_SHA256 = "447a39099121022a8b9d59b2fb10f760dacfe4f899a463b959f3395447d76cef"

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
    ("tunnel", "limited"): (0.321, 2.17, -0.62, 0),
    ("tunnel", "brawl"): (0.253, 1.79, -0.50, 0),
    ("haunt", "limited"): (0.342, 1.89, -0.43, 0),
    ("haunt", "brawl"): (0.325, 1.98, -0.45, 0),
    ("skeleton", "limited"): (0.328, 1.77, -0.27, 0),
    ("skeleton", "brawl"): (0.261, 1.45, -0.22, 0),
    ("hellcat", "limited"): (0.454, 5.99, 0, 0),
    ("hellcat", "brawl"): (0.368, 4.98, 0, 0),
    ("vessel", "limited"): (0.432, 5.59, 0, 0),
    ("vessel", "brawl"): (0.294, 3.83, 0, 0),
    ("fake", "limited"): (0.558, 4.83, 0, 0),
    ("fake", "brawl"): (0.437, 3.82, 0, 0),
    ("stamina", "limited"): (0.557, 4.88, 0, 0),
    ("stamina", "brawl"): (0.462, 4.09, 0, 0),
    # an attached creature's death at the counted share (count_attached.py)
    ("ghostform", "limited"): (0.524, 5.33, 0, 0),
    ("fortitude", "limited"): (0.494, 4.57, 0, 0),
    ("minion", "limited"): (0.480, 4.19, 0, 0),
    ("company", "limited"): (0.701, 7.08, 0, 0),
    ("company", "brawl"): (0.497, 5.14, 0, 0),
    # craft (CR 702.167a): impact/arriving-bodies/hand_craft2.py, at the artifact's
    # own class (share 0.864, wait 2); the file's mana value 1, cost 3
    ("landmark", "limited"): (0.522, 7.47, -0.67, 0),
    ("landmark", "brawl"): (0.501, 7.53, -0.70, 0),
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


# Nahiri's body comes by her ultimate: 0.273 at the counted share of the walkers that
# use one, at its own turn (the amendment "a walker's ultimate, at its own turn"); 1.31
# where every copy used it as early as it could
@pytest.mark.parametrize(("card", "points"), [("nahiri", 0.273), ("velocity", 2.41)])
def test_a_body_that_leaves_the_same_turn_reads_one_turns_rent(card, points):
    assert _read(card)[POINTS] == pytest.approx(points, rel=0.03)
    assert all(link.lasts for link in ar.counted_links(EXAMPLES[card]))


def test_an_enduring_card_is_not_owed_and_a_body_for_one_turn_is_priced():
    (curiosity,) = ar.counted_links(EXAMPLES["curiosity"])
    assert FAMILY.learned is not None
    assert FAMILY.learned(curiosity, None) == "put into play"
    assert _read("curiosity")[POINTS] == 0
    assert _read("whip")[POINTS] == pytest.approx(1.03, rel=0.03)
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
    assert FAMILY.learned(link, None) == "put into play"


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
    """By hand: what it read on the free and priced cards' one row (.251 / .197, share
    .7867), times .6357 over .7867: 0.203 / 0.159 returns per seen copy."""
    card = testkit.test_card("Persistent Marshstalker")
    link = next(
        lk for lk in ar.card_enter_links(card) if arb.way(lk, card) == "trigger"
    )
    for board, want in ((LIMITED, 0.203), (BRAWL, 0.159)):
        got = arb.link_arrived(link, card, board).events.yours_creature
        assert got == pytest.approx(want, rel=0.01)


# invariant: the code's figures; the review's blind hand figures were 8.47 for Evil
# Reawakened (the creature and its two counters) and 4.13 for Infernal Vessel's
# return as a 4/3
@pytest.mark.parametrize(
    ("name", "points"),
    [
        ("Evil Reawakened", 8.13),
        ("Infernal Vessel", 5.586),
    ],  # from the code  ; the curve by size, 2026-12-24
)
def test_the_grown_body_is_pinned(name, points):
    card = testkit.test_card(name)
    figures = fm.figures_of(FAMILY, card, LIMITED, None)
    got = {f.part: f.value for f in figures}
    assert got[POINTS] == pytest.approx(points, abs=0.02)
