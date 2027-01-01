"""Batch B3 of the road (ADR-0070's amendment "bodies made, and bodies locked"): an
amass, an incubate, a target player's token and a body made later than the card's
arrival, in points; an Aura's lock priced as THEIR average body. Hand figures:
``impact/bodies-made-locked/hand.py`` (the raw inputs and the boards' own turns)."""

from __future__ import annotations

import hashlib
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import bodies as bl
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import lock_impact as lki
from mtg_utils._analysis.links import locks as lk
from mtg_utils._analysis.links import made_body_impact as mb
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import tap_impact as ta
from mtg_utils._analysis.links.impact import BY_KIND as BOARDS
from mtg_utils._analysis.links.impact import LIMITED, impact

LOCK_AURAS_SHA256 = "e6d7b61b66ddc5c8d79146b4f155f5de47d56a4cbd71a3cf438e72cb6b6d7136"


def _near(value: float, hand: float) -> bool:
    return hand * 0.97 < value < hand * 1.03


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        ("Dunland Crebain", "limited", 7.957487),  # the curve by size, 2026-12-24
        ("Dunland Crebain", "brawl", 6.674077),  # the curve by size, 2026-12-24
        ("Dunland Crebain", "commander", 6.650061),  # the curve by size, 2026-12-24
        ("Atlantis Attacks", "limited", 7.002741),  # the curve by size, 2026-12-24
        ("Atlantis Attacks", "brawl", 6.507508),
        ("Converter Beast", "limited", 10.498367),
        ("Converter Beast", "brawl", 7.920465),
        ("Easterling Vanguard", "limited", 2.548795),  # the curve by size, 2026-12-24
        ("Easterling Vanguard", "brawl", 2.116847),  # the curve by size, 2026-12-24
        ("Ichor Drinker", "limited", 3.183490),  # the curve by size, 2026-12-24
        ("Ichor Drinker", "brawl", 3.296019),  # the curve by size, 2026-12-24
        # repeating: one amass each upkeep, the same Army growing
        (
            "Dreadhorde Invasion",
            "limited",
            7.258430,
        ),  # the step on the same creature, 2026-12-25
        (
            "Dreadhorde Invasion",
            "brawl",
            7.235617,
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_a_made_body_by_hand(name, board, hand):
    got = mb.made_bodies(testkit.test_card(name), BOARDS[board])
    assert _near(got.value, hand), got
    assert got.status == qp.QUICK


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        ("Pacifism", "limited", 6.386950),
        ("Pacifism", "brawl", 5.009835),
        ("Pacifism", "commander", 5.480141),
        ("Petrify", "limited", 6.386950),
        ("Petrify", "brawl", 5.009835),
        ("Enchanted River's Grasp", "limited", 6.313844),
        ("Enchanted River's Grasp", "brawl", 4.885205),
        # its tap of a red creature is unread since v0.155.0 (phase taps the Aura):
        # Pacifism's times the chance of one that is tapped already (.636 and .629),
        # whatever else it blanks
        ("Ray of Frost", "limited", 4.0641),
        ("Ray of Frost", "brawl", 3.1507),
        ("Unable to Scream", "limited", 2.949703),
        ("Unable to Scream", "brawl", 2.351311),  # the curve by size, 2026-12-24
        ("Retro-Mutation", "limited", 3.755550),  # the curve by size, 2026-12-24
        # it exiles too: only the casts the removal number does not take
        ("Cooped Up", "limited", 0.187077),
        ("Cooped Up", "brawl", 0.706044),
        # a 3/3 is above the average body: a kind of body it improves counts 0
        (
            "Kenrith's Transformation",
            "limited",
            0.450001,
        ),  # the curve by size, 2026-12-24
        (
            "Kenrith's Transformation",
            "brawl",
            0.321890,
        ),  # the curve by size, 2026-12-24
        # no lock of its own, a keep-down and a tap of its own
        ("Charmed Sleep", "limited", 6.313844),
        ("Charmed Sleep", "brawl", 4.885205),
    ],
)
# invariant: these locks stay; Imprisoned left the rows (a removal now)
def test_a_locked_body_by_hand(name, board, hand):
    got = lki.creatures_locked(testkit.test_card(name), BOARDS[board])
    assert _near(got.body.value, hand), got.body
    assert got.body.status == qp.QUICK


@pytest.mark.parametrize(
    "name", ["Dunland Crebain", "Atlantis Attacks", "Converter Beast"]
)
def test_one_body_is_in_one_family(name):
    """The token count the tuner reads never counts it, and the made bodies do."""
    card = testkit.test_card(name)
    assert bl.card_body_links(card) == ()
    assert mb.made_bodies(card, BOARDS["limited"]).value > 0


# invariant: holds on the base; the new links must keep refusing a token of yours
def test_a_token_of_yours_is_the_token_counts_alone():
    card = testkit.test_card("Uneasy Alliance")
    assert bl.card_body_links(card) != ()
    assert bl.card_made_body_links(card) == ()


def test_a_target_opponents_token_is_no_body_of_yours():
    got = mb.made_bodies(testkit.test_card("Hunted Bonebrute"), BOARDS["limited"])
    # repinned (packet bodies-2): the opponent's side is read, a part of its own
    assert (got.value, got.left) == (0, ())
    assert got.theirs < 0


def test_a_later_amass_grows_the_army_and_makes_no_second_body():
    """Orcish Bowmasters: the amass of a later draw is one counter on the Army, 1.2 to
    2.2 points by the file, never a new 1/1's."""
    card, board = testkit.test_card("Orcish Bowmasters"), BOARDS["limited"]
    enters, drawn = bl.card_made_body_links(card)
    profile, _once = mb.use_profile(card, drawn, board)
    times = sum(q for _turn, q in profile)
    assert mb.link_value(card, enters, board) > 5
    assert 1.0 < mb.link_value(card, drawn, board) / times < 2.2


def test_an_incubators_mana_stands_beside_and_is_never_added():
    (family,) = [f for f in fm.FAMILIES if f.name == "made body"]
    assert family.read is not None
    card = testkit.test_card("Converter Beast")
    body, mana = family.read(card, BOARDS["limited"], None)
    assert (body.unit, mana.unit) == (fm.WIN_POINTS, fm.MANA_WITH_A_USE)
    assert -2 < mana.value < 0
    dunland = family.read(testkit.test_card("Dunland Crebain"), BOARDS["limited"], None)
    assert dunland[1].status is None


def test_the_modes_of_one_choice_are_alternatives():
    card, board = testkit.test_card("Sunder the Gateway"), BOARDS["limited"]
    links = bl.card_made_body_links(card)
    values = [mb.link_value(card, link, board) for link in links]
    assert len(values) == 2
    assert mb.made_bodies(card, board).value == pytest.approx(max(values))


def test_x_that_is_the_cards_own_power_is_its_printed_power():
    (link,) = bl.card_made_body_links(testkit.test_card("Rhovanion Rampager"))
    assert (link.counters, link.own_power) == (None, True)
    assert mb.counters(testkit.test_card("Rhovanion Rampager"), link) == 3


def test_a_lock_is_a_kill_times_the_turns_its_aura_stays():
    """Pacifism against a kill of the same average body (hand figures,
    ``hand.py``): below Murder's, and the kill at its own cost times the share
    of the remaining turns the Aura is still out; a creature removed counts
    nothing."""
    board = BOARDS["limited"]
    murders_kill, kill_at_its_cost = 8.169213, 8.263802
    pacifism = lki.body_locked(testkit.test_card("Pacifism"), board).value
    scream = lki.body_locked(testkit.test_card("Unable to Scream"), board).value
    held = lki.lock_inputs()["held_share"]["value"]
    assert pacifism < murders_kill
    assert _near(pacifism, kill_at_its_cost * held)
    assert 0 < scream < pacifism * 0.6
    assert impact(testkit.test_card("Pacifism"), board, "theirs")[0] == 0


def test_the_lock_counts_are_the_ones_written():
    """``data/lock_auras.json`` (G441): pinned by its digest; the arrival class
    the number reads is the one the counts picked."""
    path = files("mtg_utils").joinpath("data/lock_auras.json")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == LOCK_AURAS_SHA256
    got = lki.lock_inputs()
    # the share over the casts that landed of the Auras that do not remove the
    # creature; the arrival classes over every cast of all of them
    assert got["held_share"]["casts"] == 944067
    assert got["arrival"]["casts"] == 1314313
    sums = got["arrival"]["sum_of_differences"]
    assert got["arrival"]["class"] == "removal_spell"
    assert sums["removal"] < sums["other permanent"]


def test_what_the_removal_number_removes_is_not_locked_too():
    """Cooped Up exiles the creature it locks: at most the share it does not."""
    board = BOARDS["limited"]
    got = lki.body_locked(testkit.test_card("Cooped Up"), board)
    assert impact(testkit.test_card("Cooped Up"), board, "theirs")[0] > 0.7
    assert got.value < 0.5


def test_a_static_beside_a_lock_is_one_event_with_it():
    card, board = testkit.test_card("Petrify"), BOARDS["limited"]
    got, plain = (
        lki.creatures_locked(testkit.test_card(n), board)
        for n in ("Petrify", "Pacifism")
    )
    assert (got.attack, got.block, got.turns) == (
        plain.attack,
        plain.block,
        plain.turns,
    )
    row = ac.classify(fm.card_row(card))
    assert all(a.cls in ("A", "N") for a in row), [(a.cls, a.group) for a in row]


# invariant: the kinds' reading (a card's own count is ``test_links_own_door.py``'s)
def test_an_aura_that_taps_nothing_holds_a_creature_already_tapped():
    """Watery Grasp: the chance its player finds a tapped creature; Cryogen Relic's stun
    counter the same; an Equipment that keeps its bearer tapped is on your own."""
    board = LIMITED
    grasp = ta.permanents_tapped(testkit.test_card("Watery Grasp"), board)
    river = ta.permanents_tapped(testkit.test_card("Enchanted River's Grasp"), board)
    assert 0 < grasp.kept < river.kept
    relic = ta.permanents_tapped(testkit.test_card("Cryogen Relic"), board)
    assert 0.4 < relic.kept < 0.64
    assert relic.tapped == 0


# invariant: a field nothing reads any more is gone from the assertion, no more
def test_the_exiled_cards_owners_body_is_not_yours():
    (link,) = bl.card_made_body_links(testkit.test_card("Unidentified Hovership"))
    # repinned (packet bodies-2): the tree says whose, the exiled card's owner
    assert link.theirs


#: ``impact/bodies-made-locked/counts/lock_cards.txt``: the played lock Auras.
@pytest.mark.parametrize(
    "name",
    [
        "Uneasy Alliance",
        "Enchanted River's Grasp",
        "Flood the Engine",
        "Frozen in Ice",
        "Bound by Moonsilver",
        "Unable to Scream",
        "Petrify",
        "Path to Redemption",
        "Stuck in Summoner's Sanctum",
        "Witness Protection",
        "Cooped Up",
        "Retro-Mutation",
        "Realmbreaker's Grasp",
        "Imprisoned in the Moon",
        "Utter Insignificance",
        "Charmed Sleep",
        "Stay Hidden, Stay Silent",
        "Sleep with the Fishes",
        "Sleep Magic",
        "Stasis Field",
        "Stop Cold",
        "Fog on the Barrow-Downs",
        "Bitter Chill",
        "Singing Bell Strike",
        "Eaten by Piranhas",
        "Ray of Frost",
        "Ringing Strike Mastery",
        "Amphibian Downpour",
        "Honest Work",
    ],
)
def test_locked_points_have_a_link_that_shows_them(name):
    """Points no family builds are points nobody sees."""
    card = testkit.test_card(name)
    if lki.body_locked(card, BOARDS["limited"]).value > 0:
        assert lk.card_lock_links(card)


def test_a_keep_down_alone_reads_the_locked_body():
    card, board = testkit.test_card("Charmed Sleep"), BOARDS["limited"]
    (locks,) = [
        fr for fr in vr.card_readout(card, board).families if fr.family == "locks"
    ]
    figures = {f.part: f.value for f in locks.figures}
    assert _near(figures["theirs: the body locked"], 6.313844)
    # no event of its own: the taps family has it
    assert set(figures) == {"theirs: the body locked"}


def test_an_aura_on_a_noncreature_is_not_sized_as_a_creatures_lock():
    card, board = testkit.test_card("Inertia Bubble"), BOARDS["limited"]
    got = ta.permanents_tapped(card, board)
    assert got.kept == 0
    assert (ta.UNTAPPED_UNREAD, "keeps_down") in got.left
    assert lki.body_locked(card, board).value == 0
    assert lk.card_lock_links(card) == ()


@pytest.mark.parametrize("name", ["Trapped in the Tower", "Runner's Bane"])
def test_an_enchant_line_that_narrows_the_creature_reads_no_points(name):
    got = lki.body_locked(testkit.test_card(name), BOARDS["limited"])
    assert (got.value, got.word) == (0.0, lki.NARROWING_UNREAD)


# invariant: a canary on phase's records, the same on the base
@pytest.mark.retirement_canary
def test_enchant_unread_canary():
    """Phase gives "Enchant creature with power 3 or less" no ``Enchant`` keyword;
    once it does, ``ConceptTree.card_enchant_unread`` goes."""
    records = testkit.test_phase_records("Runner's Bane")
    assert not any("Enchant" in str(r.get("keywords")) for r in records)


def test_incubating_twice_is_two_bodies():
    card, board = testkit.test_card("Glissa, Herald of Predation"), BOARDS["limited"]
    (link,) = bl.card_made_body_links(card)
    assert link.count == 2
    assert _near(
        mb.made_bodies(card, board).value, 17.444
    )  # the curve by size, 2026-12-24


def test_incubating_x_times_is_a_counted_number():
    card = testkit.test_card("Progenitor Exarch")
    got = mb.made_bodies(card, BOARDS["limited"])
    # packet bodies-1: X incubators of 3 by the mana that turn (1.4 to 2.6), a 3/3 a
    # turn later each: 12.98 by hand, the shared X reading a quarter above it (HIGH)
    assert got.left == ()
    assert 14.5 < got.value < 17.8
