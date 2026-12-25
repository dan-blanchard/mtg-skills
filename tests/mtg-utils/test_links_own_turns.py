"""On which turn a boost and an attack count (the slice own-turns): the band step is
never below 0, an attack waits out summoning sickness, an own turn's combat is the
second half of the round that began before it, and an Aura's creature may attack on the
turn it is cast. Every figure was worked by hand first
(``~/mtg/tuner-work/cause-graph/impact/own-turns/hand.py``), limited and Brawl."""

from __future__ import annotations

from dataclasses import replace
from itertools import pairwise

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links.arrivals_impact import stock
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.creature_body import CreatureBody
from mtg_utils._analysis.links.impact import BRAWL, LIMITED

SIZES = range(13)


def _worth(name: str, board) -> float:
    card = testkit.test_card(name)
    return bi.boosted(card, board).yours + ab.ability_boosts(card, board).yours


def _reads(name: str, limited: float, brawl: float) -> None:
    got = [_worth(name, board) for board in (LIMITED, BRAWL)]
    assert got == pytest.approx([limited, brawl], abs=0.0005)


@pytest.mark.parametrize("worth", [bi._rent, stock])
@pytest.mark.parametrize("to_kind", ["", "flying"])
def test_a_bigger_boost_is_never_worth_less(worth, to_kind):
    """No boost is worth less than none, nor than a smaller one: on own turns 2 and 3
    the measured rents fall with size (G487 (2))."""
    for turn in range(1, bp.rated_turns() + 1):
        for fly in ("flying", "neither"):
            for size in SIZES:
                steps = [bi.risen(size, g, fly, to_kind, turn, worth) for g in SIZES]
                assert steps[0] >= 0
                assert steps == sorted(steps)


def test_a_boost_that_passes_a_band_keeps_what_that_band_was_worth():
    """Own turn 3: small 3.499, medium 4.951, large 2.483: +4/+4 on a 2/2 is worth the
    1.452 that +2/+1 is, never the 1.016 it would lose."""
    got = [bi.risen(4, g, "neither", "", 3, bi._rent) for g in (3, 8)]
    assert got == pytest.approx([1.452, 1.452], abs=0.001)


def _never_down(value, columns) -> None:
    """``value(gain, column)`` (``column`` ``""``: the size alone) never falls as the
    gain grows, and with a keyword never reads less than without it."""
    plain = [value(g, "") for g in range(9)]
    for column in columns:
        with_it = [value(g, column) for g in range(9)]
        for before, after in pairwise(with_it):
            assert after >= before - 1e-9, (column, with_it)
        for alone, both in zip(plain, with_it, strict=True):
            assert both >= alone - 1e-9, (column, plain, with_it)


_GRANTED = tuple(k for k, c in bp.KEYWORD_COLUMNS.items() if c != "defender")


@pytest.mark.parametrize("stocks", [False, True])
def test_a_keyword_that_comes_with_a_size_takes_neither_away(stocks, monkeypatch):
    """+1/+1 and trample is never worth less than trample alone, nor than +1/+1 alone:
    the best kind on the way is read for the size and the keyword together, on the
    average creature and on each body (G529)."""
    base = card_boost_links(testkit.test_card("Glorious Anthem"))[0]
    anyone = testkit.test_card("Brokers Initiate")
    worth, keyword = (
        (stock, bi._keyword_stock) if stocks else (bi._rent, bi.keyword_rent)
    )

    def link(gain, name):
        keywords = frozenset({name} if name else ())
        return replace(base, power=gain, toughness=0, keywords=keywords)

    columns = tuple(bp.KEYWORD_COLUMNS[k] for k in _GRANTED)
    name_of = {"": "", **{bp.KEYWORD_COLUMNS[k]: k for k in _GRANTED}}
    for turn in range(1, bp.rated_turns() + 1):
        inputs = bi.boost_inputs()

        def average(g, c, turn=turn, inputs=inputs):
            return bi.cell_gain(
                inputs["mix"]["board"][str(turn)],
                turn,
                g,
                worth,
                columns=(c,) if c else (),
                without=inputs["kw"][str(turn)],
                keyword=keyword,
            )

        _never_down(average, columns)
        for flying in (False, True):
            for size in SIZES:
                body = CreatureBody(
                    creature=True, power=size, toughness=0, flying=flying
                )
                monkeypatch.setattr(ab, "card_body", lambda _card, b=body: b)

                def attached(g, c, turn=turn, body=body):
                    lk = link(g, name_of[c])
                    return bi._on_body(lk, body, turn, stocks=stocks)

                def own(g, c, turn=turn, body=body):
                    lk = link(g, name_of[c])
                    return bi._own_step(body, turn, (g, 0), lk, worth, keyword)

                def used(g, c, turn=turn):
                    return ab._self_gain(link(g, name_of[c]), anyone, turn, 1)

                _never_down(attached, columns)
                _never_down(own, columns)
                if not stocks:
                    _never_down(used, columns)


def test_an_anthem_is_floored_turn_by_turn():
    """Glorious Anthem ("Creatures you control get +1/+1."): 7.144 to 7.191 a delivered
    copy, x 0.95; with the turn it comes (G518 (c)) 7.4751."""
    _reads("Glorious Anthem", 7.4767, 4.2717)  # from the code


def test_a_granted_keyword_takes_nothing_away():
    """Deathtouch's measured rent is below 0 on own turns 1 and 2, defender's on most."""
    rent = bi.keyword_rent
    assert rent("deathtouch", "neither small", 1) < 0
    assert bi.keyword_step(rent, {}, "deathtouch", "neither small", 1) == 0
    assert bi.keyword_step(rent, {}, "defender", "neither small", 2) < 0


def test_an_own_attack_waits_out_the_turn_it_arrives():
    """Foot Elite ("Whenever this creature attacks, another target creature you control
    gets +1/+0 ..."): no attack on the turn it arrives (CR 302.6): 0.267 to 0.217."""
    _reads("Foot Elite", 0.2180, 0.1611)  # from the code


def test_its_own_body_cannot_fight_on_the_turn_it_arrives():
    """Brokers Initiate ("{4}{G/U}: This creature has base power and toughness 5/5 until
    end of turn."): the uses of round ``u`` at that round's rents, none on arrival."""
    _reads("Brokers Initiate", 0.8755, 0.7636)  # from the code


def test_an_entering_boost_goes_on_a_creature_that_was_there_before():
    """Daybreak Charger ("When this creature enters, target creature gets +2/+0 until end
    of turn."): the second half of the round before, on the creatures you had then."""
    _reads("Daybreak Charger", 0.2024, 0.1091)


def test_an_event_of_your_own_turn_is_the_round_befores():
    """Akoum Hellhound (landfall, +2/+2: the counted land drops, .8 of them on 1.94
    later turns, half a round of 1.3 points: .98 by hand) and Balmor, Battlemage
    Captain (an instant or sorcery you cast, on either turn: the counted casts)."""
    _reads("Akoum Hellhound", 0.9618, 0.8400)  # from the code
    _reads("Balmor, Battlemage Captain", 0.9882, 0.8735)  # from the code


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Rancor", 2.858, 1.8452),  # 2.470 / 1.622 without the turn it is cast
        ("Bonesplitter", 2.3206, 1.8460),  # {1} and equip {1}: from two mana
        ("Vulshok Morningstar", 5.7442, 3.9922),  # {2} and equip {2}: from four
    ],
)
def test_an_attached_boost_counts_the_attack_of_the_turn_it_comes(name, limited, brawl):
    """The creature it goes on was there before it and may attack (CR 302.6): half a
    round's rents in the round before; an Equipment where the mana pays both."""
    _reads(name, limited, brawl)


def test_a_bestowed_creature_attacks_at_once():
    """Mogis's Warhound (+2/+2, bestow {2}{R}): 0.289 to 0.723 above its creature
    casting."""
    _reads("Mogis's Warhound", 0.7221, 0.3969)  # from the code


def test_an_equipment_that_brings_its_first_creature_has_no_attack_that_turn():
    """Flayer Husk's Germ arrives with it (CR 702.92a, 302.6): the turn it comes adds
    nothing, so its attached boost carries no such input."""
    parts = bi.boosted(testkit.test_card("Flayer Husk"), LIMITED).parts
    named = {n for p in parts for n, _s in p.inputs}
    assert bi.FIRST_BEARER in named
    assert bi.CAME_TURN not in named


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # "Sacrifice another creature: ... indestructible": no mana, no {T}
        (
            "Yahenni, Undying Partisan",
            1.2618,
            0.8814,
        ),  # the curve by size, 2026-12-24
        # "{1}, Sacrifice a Food: Target creature gains indestructible": asks mana
        ("Gyome, Master Chef", 0.4527, 0.3646),  # 0.786 before  # from the code
    ],
)
def test_a_free_save_alone_covers_the_round_its_creature_arrives(name, limited, brawl):
    """A save that asks no mana and no {T} may be used in the round its source
    arrives (G508 B); one that asks mana may not, for itself or for others."""
    card = testkit.test_card(name)
    got = [pi.protected(card, b).yours for b in (LIMITED, BRAWL)]
    assert got == pytest.approx([limited, brawl], abs=0.0005)


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # "Creatures you control get +1/+1.": 6.831 / 3.947 without its own turn
        ("Glorious Anthem", 7.4767, 4.2717),  # from the code
        # "Put a +1/+1 counter on each creature you control.": 3.799 / 2.199
        ("Basri's Solidarity", 4.4631, 2.5648),
    ],
)
def test_an_anthem_and_a_counter_count_the_turn_they_come(name, limited, brawl):
    """The creatures there before an anthem or a counter comes may attack on the turn
    it does (CR 302.6, G518 (c)): half a round's rents in the round before, on a
    group as a spell's link reaches it. ``hand_c.py`` beside ``hand.py``."""
    _reads(name, limited, brawl)


def test_an_anthem_and_a_counter_say_the_turn_they_come():
    for name in ("Glorious Anthem", "Basri's Solidarity"):
        parts = bi.boosted(testkit.test_card(name), LIMITED).parts
        assert bi.CAME_TURN in {n for p in parts for n, _s in p.inputs}


def test_a_role_token_counts_the_attack_of_the_turn_it_comes():
    """Curse of the Werefox ("Create a Monster Role token attached to target creature
    you control ..."): a Role is an attached boost like any other (G504 R1)."""
    _reads("Curse of the Werefox", 2.9276, 1.7047)


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # its back face's "Wizards you control get +2/+1 and have flying.", on the others
        # alone: an Eldrazi Insect is no Wizard (.5496, .3579 with it in the count)
        ("Docent of Perfection // Final Iteration", 0.3535, 0.2300),
        # its back face's "Other Vampire creatures you control get +2/+2."
        ("Bloodline Keeper // Lord of Lineage", 0.1684, 0.1406),
        # the Class's level 2: "Creatures you control get +1/+1." (4.1107, 3.2639); with
        # its level 3's pump, a count of attackers now read (packet-boosts-1); each at
        # the counted share that stands at its level (wave1-mends): 4.375 + .446
        ("Paladin Class", 8.1362, 5.2289),
        # an anthem that asks counters on its own card (station)
        ("Lumen-Class Frigate", 4.7494, 3.1803),
    ],
)
def test_an_anthem_that_cannot_be_on_as_its_card_comes_counts_no_attack(
    name, limited, brawl
):
    _reads(name, limited, brawl)


# invariant: the base gives no counter the turn it comes; guards the slice's new read
def test_a_counter_put_when_its_card_dies_counts_no_attack_of_the_turn_it_comes():
    """Venerable Knight ("When this creature dies, put a +1/+1 counter on target Knight
    you control."): the card's own coming puts no counter. The Knight that gets it is one
    of those that stood beside this one."""
    _reads("Venerable Knight", 0.1747, 0.0593)
