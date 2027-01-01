"""The long tail, first sweep (ADR-0070's amendment of that name): each small class of
unread line on a real card, by the public entries (the coverage row's class, the
learned lines' amounts), and the lines that must stay open."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import effect_events_impact as ei
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import learned, mana, mana_use
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils.testkit import test_card

# (``LIMITED``: the kinds' reading; a card's own count is
# ``test_links_own_door.py``'s)


def _line(name: str, unit: int, *, keyword: str = "") -> ac.Ability:
    (got,) = [
        a
        for a in ac.classify(fm.card_row(test_card(name), LIMITED))
        if a.unit == unit and (not keyword or a.keyword == keyword)
    ]
    return got


def _amounts(name: str) -> dict[str, float]:
    return {x.kind: x.amount for x in learned.learned_lines(test_card(name), LIMITED)}


@pytest.mark.parametrize(
    ("name", "unit"),
    [("Spara's Adjudicators", 0), ("Glamorous Outlaw", 0), ("Halo Scarab", 0)],
)
def test_mana_that_nets_nothing_is_a_zero_answer(name, unit):
    got = _line(name, unit)
    assert got.cls == ac.A
    assert got.sub.startswith(ac.ZERO)


@pytest.mark.parametrize(
    ("name", "unit", "key"),
    [
        ("Reaper's Talisman", 0, "N19"),
        ("Corpseberry Cultivator", 0, "N20"),
        ("Surveillance Monitor", 0, "N20"),
    ],
)
def test_a_line_another_line_carries_names_it(name, unit, key):
    got = _line(name, unit)
    assert (got.cls, got.key, got.worth) == (ac.N, key, True)
    assert ac.COUNTED_ELSEWHERE[key].carrier


def test_an_enchantment_that_turns_into_an_equipment_boosts_on_its_back():
    """ "Transform this enchantment, then attach it to a creature you control": its back
    gives +2/+0 and double strike, and that is where the boost is read."""
    row = fm.card_row(test_card("Sidequest: Play Blitzball"), LIMITED)
    got = {(a.face, a.unit): (a.cls, a.key) for a in ac.classify(row)}
    assert got["Sidequest: Play Blitzball", 1] == (ac.N, "N28")
    assert got["World Champion, Celestial Weapon", 1][0] == ac.A


@pytest.mark.parametrize(
    ("name", "kind", "low", "high"),
    [
        # turns out: a two-drop's to a four-drop's
        ("The One Ring", "protected-stay", 1.0, 3.5),
        ("Training Grounds", "static:AlternativeKeywordCost", 2.0, 4.0),
        ("Skyseer's Chariot", "abilities-taxed", 2.0, 4.0),
        ("Bound by Moonsilver", "moves-equipment", 0.6, 1.0),
        ("Spelunking", "replacement:SetTapState/untapped", 2.0, 3.5),
        # events: a cast's once, a trigger's at its rate, an ability's uses
        ("Lyev Skyknight", "Detain", 0.6, 1.0),
        # its Adventure's spell on the counted casts of such spells (.59 x .95)
        ("Bonecrusher Giant", "AddRestriction/prevent", 0.5, 0.65),
        # his own hits (.61) and a tenth of the others' (deathtouch), two counters
        # each: 2 x .68
        ("Fynn, the Fangbearer", "GivePlayerCounter", 1.26, 1.44),
        ("Thermo-Alchemist", "Untap", 0.6, 1.0),
        # past the two its own energy pays (p2-effects-2)
        ("Electrozoa", "SetTapState/Tap", 0.55, 0.69),
        # its attacks (about 1.1) on the turns an Equipment of yours is out
        ("Raubahn, Bull of Ala Mhigo", "moves-equipment", 0.2, 0.5),
        ("Frog Butler", "turn-reach", 0.4, 1.0),
        ("Emissary of Soulfire", "GenericEffect/GrantTrigger", 0.5, 1.2),
        ("Frenzied Goblin", "GenericEffect/AddStaticMode", 0.5, 1.2),
        # one a card, and flash at its condition's one chance
        ("Terrarion", "replacement:SetTapState/tapped", 1.0, 1.0),
        ("Molten Exhale", "flash", 0.7, 0.7),
        ("Take for a Ride", "flash", 0.7, 0.7),
    ],
)
def test_a_line_no_number_holds_is_learned(name, kind, low, high):
    assert low <= _amounts(name)[kind] <= high


def test_an_optional_payment_is_read_and_says_so():
    got = ei.events(test_card("Frenzied Goblin"), LIMITED)
    assert got.parts
    assert ei.PAID_EACH_TIME in got.words


# invariant: these stay open, each for what it waits on
@pytest.mark.parametrize(
    ("name", "unit"),
    [
        ("Mirrorwing Dragon", 0),  # any player casts: whose copies are unread
    ],
)
def test_what_the_sweep_leaves_open(name, unit):
    assert _line(name, unit).cls in (ac.E, ac.Z)


@pytest.mark.parametrize(
    "name",
    [
        "Propagator Drone",
        "Cayth, Famed Mechanist",
        "Narset, Enlightened Exile",
        "Bria, Riptide Rogue",
        "Zarda, the Power Princess",
        "Tyranid Prime",
        "Sublime Archangel",
        "Order of Sacred Dusk",
        "Wizard's Staff",
    ],
)
def test_a_triggered_ability_held_by_a_static_is_read_in_turns(name):
    lines = learned.learned_lines(test_card(name), LIMITED)
    gifts = [x for x in lines if x.kind.endswith("GrantTrigger")]
    assert [(x.kind, x.measure) for x in gifts] == [
        ("static:Continuous/GrantTrigger", "turns")
    ]


def _keys(name: str) -> set[str]:
    return {a.key for a in ac.classify(fm.card_row(test_card(name), LIMITED))}


# invariant: a line whose carrier is unread stays open
@pytest.mark.parametrize(
    "name",
    [
        "+2 Mace",
        "Sting, the Glinting Dagger",
        "Aettir and Priwen",
    ],
)
def test_an_attach_beside_an_unread_boost_is_not_carried(name):
    assert "N19" not in _keys(name)


# invariant: an attach onto a player is no moved Equipment
def test_an_attach_to_a_player_moves_no_equipment():
    assert "moves-equipment" not in _keys("Curse of Leeches // Leeching Lurker")


# invariant: a spell's grant is no permanent's protected stay
def test_a_spells_grant_to_your_lands_is_no_protected_stay():
    assert "protected-stay" not in _keys("Sylvan Awakening")


def test_a_mana_token_that_stays_is_no_zero_answer():
    assert _line("Svella, Ice Shaper", 0).cls == ac.Z
    (planet,) = mana.card_mana_links(test_card("Saurian Explorer"))
    assert mana_use.net_word(planet) == mana_use.STAYS_TOKEN


# invariant: a land's tapped entry is the mana number's
@pytest.mark.parametrize("name", ["Vesuva", "Echoing Deeps"])
def test_a_lands_tapped_entry_is_no_drawback(name):
    assert "replacement:SetTapState/tapped" not in _amounts(name)


@pytest.mark.parametrize(
    ("name", "tax"),
    [("Thalia, Guardian of Thraben", 0.927), ("Paladin Class", 0.314)],
)
def test_a_tax_on_the_opponents_limits_them(name, tax):
    (got,) = [
        x
        for x in learned.learned_lines(test_card(name), LIMITED)
        if x.kind == "opponents-taxed"
    ]
    assert (got.group, got.side) == ("limits", "benefit")
    assert got.amount == pytest.approx(tax, abs=0.02)


def test_going_back_into_your_library_is_your_graveyards():
    (got,) = [
        x
        for x in learned.learned_lines(
            test_card("Fell Horseman // Deathly Ride"), LIMITED
        )
        if x.kind == "N1t"
    ]
    assert got.group == "graveyard"


@pytest.mark.parametrize(
    ("name", "mana_asked"),
    [
        ("Frenzied Goblin", 0.375),
        ("Krydle of Baldur's Gate", 0.804),
        # 0.190 x about .27, your instants and sorceries a turn (it copies the next)
        ("Najal, the Storm Runner", 0.052),
        ("Ty Lee, Artful Acrobat", 0.180),
        # 0.347 x .7, a creature with haste the board does not always hold
        # counted: .989 noncreature casts, x .7 with haste (worked)
        ("Speed, Young Avenger", 0.217),
        # counted: .496 artifact casts in the sets that ask (.206 over every set), at max
        # speed .33 of the turns: .43 -> .14 copies, .39 of the {1} of each had a use
        ("Mendicant Core, Guidelight", 0.054),
        # counted: .411 Eldrazi entering, two mana each (worked)
        ("Ulalek, Fused Atrocity", 0.2017),
        ("Balthier and Fran", 0.924),
        # paid on the arrivals with the mana of both (gates.BESIDE)
        ("Venomous Brutalizer", 0.259),
        ("Ezuri, Stalker of Spheres", 0.179),
        ("Chandra's Regulator", 0.310),
    ],
)
def test_the_payments_mana_is_charged(name, mana_asked):
    got = ei.events(test_card(name), LIMITED)
    assert got.asked == pytest.approx(mana_asked, abs=0.02)
    (family,) = [f for f in fm.FAMILIES if f.label == "effect events"]
    assert any(
        f.part == "payments' mana" and f.value == -got.asked
        for f in family.read(test_card(name), LIMITED, None)
    )


@pytest.mark.parametrize(
    "name",
    ["Tidal Terror", "Aziza, Mage Tower Captain", "Tester of the Tangential"],
)
def test_a_payment_that_is_no_fixed_mana_charges_none(name):
    assert ei.events(test_card(name), LIMITED).asked == 0


def test_a_payment_of_tapped_creatures_is_one_you_may_decline():
    # .714 spells x the .52 of their turns with two untapped creatures beside her (she
    # may be one of the three), and no "if you do" on top of that: .370
    (part,) = ei.events(test_card("Aziza, Mage Tower Captain"), LIMITED).parts
    assert 0.34 <= part[1] <= 0.40
