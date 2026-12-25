"""Which attack a counter placed later on your own turn reaches, and which round a
save's trigger reads (the slice own-turns, second part). The figures were worked by hand
(``~/mtg/tuner-work/cause-graph/impact/own-turns-2/hand.py``), limited and Brawl, each
times the delivered share the existing call applies (the hand left it out)."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import save_impact as si
from mtg_utils._analysis.links.boosts import BoostLink, card_boost_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED

SNAPSHOT = Path(__file__).parents[1] / "fixtures" / "card_snapshot.json"
BOARDS = (LIMITED, BRAWL, COMMANDER)


def _counters(name: str) -> list[tuple[BoostLink, dict]]:
    card = testkit.test_card(name)
    return [(lk, card) for lk in card_boost_links(card) if lk.held == "counter"]


def _all_counters() -> list[tuple[BoostLink, dict]]:
    names = json.loads(SNAPSHOT.read_text())["cards"]
    return [pair for name in names for pair in _counters(name)]


def _value(name: str, board) -> float:
    return sum(bi.link_boosted(lk, c, board).value for lk, c in _counters(name))


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Innkeeper's Talent", 8.7361, 6.2315),  # the beginning of combat
        (
            "Ajani, Adversary of Tyrants",
            7.9546,
            3.801,
        ),  # a walker's plus  # from the code
        (
            "Ajani Steadfast",
            5.5366,
            3.355,
        ),  # a walker's, on each creature  # from the code
        (
            "Alesha, Who Laughs at Fate",
            2.5118,
            2.434,
        ),  # your attack, its own body  # from the code
        (
            "Bulwark Ox",
            1.4575,
            1.412,
        ),  # your attack, a target creature  # from the code
    ],
)
def test_a_counter_placed_before_you_attack_counts_that_attack(name, limited, brawl):
    got = [_value(name, board) for board in (LIMITED, BRAWL)]
    assert got == pytest.approx([limited, brawl], abs=0.0015)


@pytest.mark.parametrize(
    "name",
    [
        "Beorn's Hospitality",  # a land of yours entering
        "Guy in the Chair",  # a sorcery-speed activation
        "Orzhov Advokist",  # your upkeep
    ],
)
def test_a_main_phase_or_upkeep_placement_reads_more(name, monkeypatch):
    after = _value(name, LIMITED)
    monkeypatch.setattr(bi, "_before_you_attack", lambda _lk, _b: 0.0)
    assert after > _value(name, LIMITED)


# invariant: after your attack, or at a time no file holds, the next attack is the first
@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Agitator Ant", 9.8955, 9.244),  # your end step  # from the code
        # your end step with two attackers that turn: .326 of 1.28 turns out, .300 of
        # 1.16, each a counter on each other creature (3.96 and 3.32)
        ("Dawnstrike Vanguard", 1.3172, 0.9984),  # from the code
        (
            "Michelangelo, the Heart",
            2.8060,
            2.601,
        ),  # your second main phase  # from the code
        ("Bejeweled Warg", 1.2610, 1.197),  # combat damage dealt  # from the code
        ("Feral Ghoul", 2.7417, 1.595),  # a death  # from the code
    ],
)
def test_a_counter_placed_after_your_attack_reads_as_before(name, limited, brawl):
    got = [_value(name, board) for board in (LIMITED, BRAWL)]
    assert got == pytest.approx([limited, brawl], abs=0.001)


def test_every_players_step_gives_your_turns_share():
    link = _counters("Innkeeper's Talent")[0][0]
    each = replace(link, turns="each")
    for board in BOARDS:
        assert bi._before_you_attack(link, board) == 1
        share = 1 / (board.opponents + 1)
        assert bi._before_you_attack(each, board) == pytest.approx(share)
        theirs = replace(link, turns="opponents")
        assert bi._before_you_attack(theirs, board) == 0


def test_an_attack_that_names_its_target_counts_no_attack_of_this_turn():
    """Slumbering Dragon grows when a creature attacks you."""
    link, _card = _counters("Slumbering Dragon")[0]
    assert bi._before_you_attack(link, LIMITED) == 0


def test_the_source_never_attacks_on_the_turn_it_comes(monkeypatch):
    """Luminarch Aspirant counts itself only on turns after it came."""
    now = _value("Luminarch Aspirant", LIMITED)
    monkeypatch.setattr(bi, "_new_that_turn", lambda *_a, **_k: lambda _t: 0.0)
    assert now < _value("Luminarch Aspirant", LIMITED)


def test_the_share_of_new_arrivals_is_never_above_one():
    """The arrival rows and the turns out are summed apart: Innkeeper's Talent's ratio
    passes 1 by rounding."""
    seen = 0
    for link, card in _all_counters():
        for board in BOARDS:
            new = bi._new_that_turn(link, card, board, once=False)
            for turn in range(1, len(board.reaches)):
                assert 0 <= new(turn) <= 1, (card["name"], turn)
                seen += new(turn) > 0
    assert seen


# invariant: the added attack only ever adds
def test_no_counter_reads_less_for_the_earlier_attack(monkeypatch):
    pairs = _all_counters()
    now = [bi.link_boosted(lk, c, LIMITED).value for lk, c in pairs]
    monkeypatch.setattr(bi, "_before_you_attack", lambda _lk, _b: 0.0)
    for (link, card), value in zip(pairs, now, strict=True):
        assert value >= bi.link_boosted(link, card, LIMITED).value - 1e-9, card["name"]


def _saves(name: str, board) -> list[float]:
    card = testkit.test_card(name)
    got = [
        si.link_save(lk, card, board).points for lk in pr.card_protection_links(card)
    ]
    return [p for p in got if p]


def _save_of(name: str):
    card = testkit.test_card(name)
    (link,) = pr.card_protection_links(card)
    return link, card


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Rampaging Spiketail", [0.3596], [0.193]),  # as it enters  # from the code
        (
            "Rakish Scoundrel",
            [0.4740, 0.3157],
            [0.237, 0.232],
        ),  # entering; face up  # from the code
        ("Song of Freyalise", [1.050], [0.706]),  # a chapter, until end of turn
        (
            "Immard, the Stormcleaver",
            [0.6490],
            [0.5303],
        ),  # on itself: its attacks alone  # from the code
    ],
)
def test_a_save_as_its_source_comes_reads_the_round_before(name, limited, brawl):
    assert _saves(name, LIMITED) == pytest.approx(limited, abs=0.0015)
    assert _saves(name, BRAWL) == pytest.approx(brawl, abs=0.0015)


# invariant: a source that comes at instant speed keeps the round it read
@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("The Wasp, Winsome Avenger", 0.2331, 0.202),
        ("Airtight Alibi", 0.231, 0.133),
    ],  # from the code
)
def test_a_flash_sources_save_is_unmoved(name, limited, brawl):
    assert _saves(name, LIMITED) == pytest.approx([limited], abs=0.001)
    assert _saves(name, BRAWL) == pytest.approx([brawl], abs=0.001)


@pytest.mark.parametrize(
    ("name", "limited"),
    [
        # your turns with a spell (.82 of 2.12) and theirs (.09 of 2.88): 1.44 by hand
        ("Veilstone Amulet", 1.2807),
        # life comes on .147 of your later turns and .017 of the others, in the sets that
        # ask: .079 by hand, times 1.022 for a permanent's counted casts
        ("Spider-Man, Peter Parker", 0.0806),
    ],
)
def test_an_events_save_on_another_creature_reads_the_round_before(name, limited):
    assert _saves(name, LIMITED) == pytest.approx([limited], abs=0.001)


@pytest.mark.parametrize(
    # counted: .681 noncreature casts (worked), .60 turns with one or more
    ("name", "limited"),
    [("The Vision", 1.1130), ("Bark-Knuckle Boxer", 0.7485)],  # from the code
)
def test_an_events_save_on_its_own_body_covers_its_first_round(name, limited):
    assert _saves(name, LIMITED) == pytest.approx([limited], abs=0.001)


@pytest.mark.parametrize("name", ["Abzan Falconer"])
def test_a_creature_that_taps_for_its_own_counter_does_not_attack(name):
    """Outlast (CR 702.107a) asks {T}: tapped, it is no attacker (CR 508.1a)."""
    link = _counters(name)[0][0]
    assert link.sick
    assert link.sorcery_speed
    assert bi._before_you_attack(link, LIMITED) == 0


@pytest.mark.parametrize("name", ["Urborg Scavengers"])
def test_an_enters_or_attacks_counter_lands_before_damage(name):
    link = _counters(name)[0][0]
    assert link.delivery == "triggered:entersorattacks"
    assert bi._before_you_attack(link, LIMITED) == 1


def test_an_attacks_save_on_its_own_body_covers_the_first_attack(monkeypatch):
    """Round ``came`` holds the first attack a new creature can make (CR 302.6)."""
    seen = {}
    stay = si.pi.kept_stay

    def spy(card, board, phi, holds, *rest):
        seen["first"], seen["next"] = holds(3, 3), holds(3, 4)
        return stay(card, board, phi, holds, *rest)

    monkeypatch.setattr(si.pi, "kept_stay", spy)
    assert _saves("Immard, the Stormcleaver", LIMITED)
    assert seen["first"] == seen["next"] > 0


def test_a_save_on_a_counter_the_next_trigger_spends_is_marked_high():
    """Immard puts a charge counter with one trigger and saves by removing it with
    the next: every second save at most."""
    marks = si.link_save(*_save_of("Immard, the Stormcleaver"), LIMITED).marks
    assert si.SPENT_BY_NEXT in marks
    other = si.link_save(*_save_of("Rampaging Spiketail"), LIMITED).marks
    assert si.SPENT_BY_NEXT not in other


@pytest.mark.parametrize(
    ("name", "unit", "delayed", "before"),
    [
        # "At the beginning of the next end step ... put a +1/+1 counter on Phelia"
        ("Phelia, Exuberant Shepherd", "|0", True, 0.0),
        # "Whenever either of those creatures deals combat damage ... this combat"
        ("Love on the Battlefield", "|0", True, 0.0),
        # "When an exiled card enters under your control this way": as she leaves
        ("Lagrella, the Magpie", "|0", True, 0.0),
        # "Whenever a creature attacks this turn, put a +1/+1 counter on it"
        ("Basri, Devoted Paladin", "|1", False, 1.0),
    ],
)
def test_a_delayed_counter_counts_the_attack_only_where_it_comes_before_it(
    name, unit, delayed, before
):
    links = [
        link
        for link in card_boost_links(testkit.test_card(name))
        if link.held == "counter" and link.unit.endswith(unit)
    ]
    assert [link.delayed for link in links] == [delayed]
    assert [bi._before_you_attack(link, LIMITED) for link in links] == [before]
