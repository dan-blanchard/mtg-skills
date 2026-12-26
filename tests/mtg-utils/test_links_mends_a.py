"""mends-a: the shared reads: mana beside a card's own arrival, a named price, a card's own
end said once, a Class's stay, a Saga's last act, a chosen colour, the pumped creature's
death. Each range is a hand figure a tenth either way (``impact/mends-a/notes.md``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import gates, tap_impact
from mtg_utils._analysis.links.families import by_name
from mtg_utils._analysis.links.impact import (
    LIMITED,
    bodies,
    cast_by,
    impact,
    printed_value,
    stays_as,
)
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card


def _figure(card: dict, family: str, part: str) -> float:
    read = card_readout(card, LIMITED)
    return sum(
        got.value
        for one in read.families
        if one.family == family
        for got in one.figures
        if got.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # .902 cast; two mana beside a one-drop: turn 3 or later, .59 of its casts
        ("Snaremaster Sprite", "taps", "theirs: tapped", 0.48, 0.58),
        # "you may pay {2}. If you do", .875 cast, on turn 4 or later: 3.58 x .56
        (
            "Unassuming Sage",
            "boosts",
            "yours",
            0.734,
            0.897,
        ),  # the step on the same creature, 2026-12-25
        # its {1} is there but on turn 3
        (
            "Merry Bards",
            "boosts",
            "yours",
            0.795,
            0.973,
        ),  # the step on the same creature, 2026-12-25
        # .057 uses of TWO Saprolings each
        (
            "Nemata, Primeval Warden",
            "removal",
            "yours: paid",
            0.380,
            0.475,
        ),  # the step on the same creature, 2026-12-25
        # .12 uses of four Spiders, .95 of them delivered
        ("Izoni, Center of the Web", "removal", "yours: paid", 0.38, 0.50),
        # one token a card drawn: .725 uses x .95
        ("Fountainport", "removal", "yours: paid", 0.60, 0.76),
        # .871 x .95 of a death counted on .206 of such casts
        ("Felonious Rage", "tokens", "yours", 0.145, 0.18),
        ("Turn Inside Out", "mill", "yours", 0.145, 0.18),
        # an attack's trigger: your own turn alone, .080
        ("Grim Javelineer", "card draw", "yours", 0.014, 0.018),
        # one Dragon at most: the best chapter's .56, never the four's sum
        ("The Misty Mountains Cold", "tokens", "yours", 0.46, 0.62),
        # a gift each combat, counted 1.68 a copy: 2.27 combats x .7
        ("Iroh, Tea Master", "tokens", "yours", 1.43, 1.75),
    ],
)
def test_the_figures(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= _figure(test_card(name), family, part) <= high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Divine Smite", 0.27, 0.33),
        ("Ray of Enfeeblement", 0.44, 0.54),
        ("Burning Hands", 0.55, 0.67),
        # attacking or blocking: below a plain kill (seven such spells counted at about
        # three quarters of one), and so is "attacking" alone (Kill Shot)
        ("Focus Fire", 0.49, 0.61),
        ("Kill Shot", 0.52, 0.58),  # .76 of the .72 (ruling G728)
    ],
)
def test_creatures_removed(name: str, low: float, high: float) -> None:
    assert low <= impact(test_card(name), LIMITED, "theirs")[0] <= high


@pytest.mark.parametrize(
    "name",
    [
        "Dragon Whelp",
        "Stingerback Terror",
        "Geralf's Masterpiece",
        "Tellah, Great Sage",
        "Mardu Blazebringer",
    ],
)
def test_a_body_s_own_end_is_said_once(name: str) -> None:
    assert _figure(test_card(name), "removal", "yours") == 0
    assert _figure(test_card(name), "creature body", "yours") > 0


def test_a_bounce_no_body_reads_stays_with_removal() -> None:
    # home at your end step but for another colourless creature: a condition the body
    # does not read (Fleeting Effigy, with none, is the body's: R2T.S2.b6)
    assert _figure(test_card("Dust Stalker"), "removal", "yours") > 0.7
    assert _figure(test_card("Fleeting Effigy"), "removal", "yours") == 0


def test_a_price_beside_the_cast_is_one_gate() -> None:
    card = test_card("Snaremaster Sprite")
    (link,) = tap_impact.card_tap_links(card)
    gate = gates.beside_the_cast(link, card)
    assert gate == gates.Gate(gates.BESIDE, mana=2)
    # turn 2 has two mana for a card of one: one is left; turn 4 has both
    assert gates.beside_share(gate, 1, LIMITED, 2) < 0.2
    assert gates.beside_share(gate, 1, LIMITED, 4) == 1
    # a price payable another way ("discard a card or pay {2}") is none
    room = test_card("Anthropede")
    fam = by_name("leave")
    assert not any(one.pays_beside for one in fam.built(room, "theirs"))


def test_a_class_stays_as_counted() -> None:
    card = test_card("Warlock Class")
    assert stays_as(card) == "class"
    assert stays_as(test_card("Pacifism")) == "other"
    assert [round(gates.class_stay(k), 2) for k in range(7)] == [
        1.0, 0.96, 0.94, 0.91, 0.89, 0.86, 0.84,
    ]  # fmt: skip
    gate, value = gates.level_gate(card, 2), printed_value(card)
    came = sum(n for _t, n in gates.gained(gate, value, LIMITED, "class"))
    # level 2 is reached on .82 of the casts counted (verify-mends-3)
    assert 0.72 <= came / cast_by(value, LIMITED, "class") <= 0.88


def test_other_sagas_still_add() -> None:
    assert bodies(test_card("The Hunger Tide Rises"), LIMITED) > 1.8


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .688 hits, its own and the others' Goblins and Orcs; either of two options,
        # .61 ("when you do" at .7 among them)
        ("Gorbag of Minas Morgul", 0.55, 0.67),
        # forage: a Food or three cards of your graveyard, never a creature
        ("Thornvault Forager", 0.0, 0.0),
        # "another creature or a Treasure": the creature stays
        ("Skullport Merchant", 0.44, 0.54),
        # a suspected creature for -5/-5: as often as it kills (.168)
        ("Rune-Brand Juggler", 0.15, 0.19),
        # its exile ends with it: it takes one .269 times a copy (.182 / .678 of the turns),
        # .020 of the price an artifact token; .352 times by LTR's own tokens
        ("Shire Shirriff", 0.293, 0.36),
        # a spell's price is paid with every cast
        ("Bone Splinters", 0.65, 0.79),
    ],
)
def test_a_price_is_paid_as_often_as_what_it_buys(
    name: str, low: float, high: float
) -> None:
    # invariant: what an ability gives up counts as often as the effect it buys
    assert low <= _figure(test_card(name), "removal", "yours: paid") <= high


def test_damage_at_any_target_pays_for_both_its_aims() -> None:
    # what is aimed at a player and what kills share the uses: .84 Treasures, not .50
    paid = _figure(
        test_card("Jolene, Plundering Pugilist"), "removal", "yours: paid token"
    )
    assert 0.75 <= paid <= 0.92
