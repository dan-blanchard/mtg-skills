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
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, returns_input

FAMILY = next(f for f in fm.FAMILIES if f.label == "arrivals")
YOURS = "yours creature"
POINTS = "yours, the arrivals' presence"
MANA = "a return's mana"
HAND_CARDS = "cards put from your hand"
FILE = Path(ar.__file__).parents[2] / "data" / "returns.json"
FILE_SHA256 = "8dc366c18c7ac40430a9a723d16a8c51b9086756b6a2860d64cdce2fcbb26368"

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
}
#: (card, board) -> (returns or puts, points, the returns' mana, cards from hand)
HAND = {
    ("tunnel", "limited"): (0.321, 1.49, -0.62, 0),
    ("tunnel", "brawl"): (0.253, 1.24, -0.50, 0),
    ("haunt", "limited"): (0.342, 1.79, -0.43, 0),
    ("haunt", "brawl"): (0.325, 1.91, -0.45, 0),
    ("skeleton", "limited"): (0.328, 1.67, -0.27, 0),
    ("skeleton", "brawl"): (0.261, 1.38, -0.22, 0),
    ("hellcat", "limited"): (0.454, 3.23, 0, 0),
    ("hellcat", "brawl"): (0.368, 2.71, 0, 0),
    ("vessel", "limited"): (0.432, 2.76, 0, 0),
    ("vessel", "brawl"): (0.294, 1.90, 0, 0),
    ("fake", "limited"): (0.558, 4.83, 0, 0),
    ("fake", "brawl"): (0.437, 3.82, 0, 0),
    ("stamina", "limited"): (0.557, 4.88, 0, 0),
    ("stamina", "brawl"): (0.462, 4.09, 0, 0),
    ("patrol", "limited"): (0.524, 5.47, 0, -0.524),
    ("patrol", "brawl"): (0.385, 4.16, 0, -0.385),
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


def test_a_cheaper_return_of_the_same_body_is_worth_more():
    """Reassembling Skeleton and Tunnel Rats: the same stay and rent kind, 2 mana
    against 5."""
    cheap, dear = _read("skeleton"), _read("tunnel")
    assert cheap[POINTS] > dear[POINTS] > 0
    assert -cheap[MANA] < -dear[MANA]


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
        "whip": "",
        "nahiri": "",
        "velocity": "",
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


@pytest.mark.parametrize("card", ["nahiri", "velocity"])
def test_a_body_that_leaves_the_same_turn_has_no_body(card):
    assert _read(card)[POINTS] == 0
    assert all(link.lasts for link in ar.counted_links(EXAMPLES[card]))


def test_an_enduring_card_is_not_owed_and_a_body_that_leaves_still_is():
    (curiosity,) = ar.counted_links(EXAMPLES["curiosity"])
    assert FAMILY.learned is not None
    assert FAMILY.learned(curiosity, None) == "put into play"
    assert _read("curiosity")[POINTS] == 0
    assert _read("whip")[POINTS] == 0
    (whip,) = [link for link in ar.counted_links(EXAMPLES["whip"]) if link.from_zone]
    assert FAMILY.learned(whip, None) == ac.MISSING_BODY
    assert FAMILY.worth is not None
    assert not FAMILY.worth(EXAMPLES["whip"], whip, None, LIMITED)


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
