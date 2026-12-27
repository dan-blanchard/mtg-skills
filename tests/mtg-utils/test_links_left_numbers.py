"""What cannot both happen, and who is in the group (ADR-0070's amendment of 2026-12-24
of that name): one test a shape, on the public figures of real cards."""

from mtg_utils._analysis.links.ability_classes import classify
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.families import (
    CARD_FAMILIES,
    FAMILIES,
    card_row,
    figures_of,
)
from mtg_utils._analysis.links.impact import LIMITED, bodies, impact, printed_value
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils.testkit import test_card


def _figure(card: dict, family: str, part: str, unit: str = "") -> float:
    fam = next(f for f in (*FAMILIES, *CARD_FAMILIES) if family in (f.label, f.name))
    found = figures_of(fam, card, LIMITED, None)
    return sum(f.value or 0 for f in found if f.part == part and unit in (f.unit, ""))


# ── two arms of one instruction, in two families ─────────────────────────────────
def test_the_second_arm_comes_where_the_first_found_nothing():
    """ "Put a land card from among the milled cards into your hand. If you can't,
    create a Treasure token": three cards of a deck with 17 lands in 40 hold none .19 of
    the time, of .84 arrivals: .16 Treasures (.59 at the one condition value). A search
    for a Food finds one .69 of the time: .27 Foods of .87 arrivals, .45 of them eaten
    in the Turtles' decks: .34 life."""
    naturalist = test_card("Patient Naturalist")
    assert 0.14 < _figure(naturalist, "mana", "made") < 0.18
    assert 0.6 < _figure(naturalist, "card draw", "yours") < 0.7
    assert 0.28 < _figure(test_card("Courier of Comestibles"), "life", "yours") < 0.41


def test_a_counter_in_place_of_the_card():
    """The counter "if you didn't put a card into your hand this way": five cards seldom
    hold a Spacecraft (.17), so it comes .83 of the time, not a flat .3; and a first arm
    under a condition of its own is no rest of itself: a creature with a counter .40 of
    the time, a card drawn .30 a copy, the counter the other .60 of .754 casts."""
    ace, envoy = test_card("Pulsar Squadron Ace"), test_card("Trade Route Envoy")
    assert 0.62 < _figure(ace, "boosts", "counters placed") < 0.75
    assert 0.27 < _figure(envoy, "card draw", "yours") < 0.34
    assert 0.41 < _figure(envoy, "boosts", "counters placed") < 0.5


def test_the_first_arm_of_another_family():
    """The land on top goes onto the battlefield on .425 of the attacks, a Goblin comes
    on the others: .29 of .50."""
    rulik = test_card("Rulik Mons, Warren Chief")
    assert 0.25 < _figure(rulik, "tokens", "yours") < 0.32


# invariant: a free choice keeps both arms whole (the owner's ruling FREE-DECLINE)
def test_a_card_you_may_cast_is_a_free_choice():
    """ "You may cast it. If you don't, create a Treasure token": a Treasure at every
    such hit, .50, whatever the card number reads of the casts."""
    vaan = test_card("Vaan, Street Thief")
    assert 0.45 < _figure(vaan, "mana", "made") < 0.55


# ── a split card's half is cast for its own cost ──────────────────────────────────
def test_each_half_at_its_own_cost():
    """Three and six mana, never nine (CR 709.3a): a spell of three is cast .76 of the
    copies seen, one of six .66, one of nine .53: 3 x .66 Thopters; the Clue's and the
    milled cards of a half of two mana at .78 of the copies."""
    fuss, flotsam = test_card("Fuss // Bother"), test_card("Flotsam // Jetsam")
    assert printed_value(fuss) == 3
    assert 1.85 < _figure(fuss, "tokens", "yours") < 2.1
    assert 1.05 < _figure(fuss, "boosts", "counters placed") < 1.3
    assert 2.25 < _figure(flotsam, "mill", "yours") < 2.45
    assert 1.85 < _figure(flotsam, "mill", "theirs") < 2.1
    assert mana_made(fuss, LIMITED) == 0
    assert 0.65 < cards_gained(test_card("Cease // Desist"), LIMITED) < 0.8


def test_the_halves_of_a_split_card_are_never_added():
    """Protect keeps a creature .20 of the time and Serve another .20: one of the two is
    cast, so .20 and not .40 (LOW: fuse may cast both). A Room's doors, which are both
    open one day, still add."""
    kept = _figure(test_card("Protect // Serve"), "boosts", "yours, kept by a trick")
    assert 0.15 < kept < 0.25
    assert printed_value(test_card("Unholy Annex // Ritual Chamber")) == 8


# invariant: the halves' removal already stands one at a time; guards adding them
def test_a_split_cards_removal_is_the_better_halfs_own():
    """Far returns a creature and Away has a player sacrifice one: one of the two is
    cast, so the opponents' creatures it takes are the better half's .79, not 1.16."""
    taken, _link = impact(test_card("Far // Away"), LIMITED, "theirs")
    assert 0.7 < taken < 0.9


# invariant: the base reads it so; guards the tuner's own cut into halves
def test_the_tuner_reads_one_half_of_a_split_card_for_its_bodies():
    """Fuss // Bother, past the sheet: Bother's three Thopters at its own six mana,
    3 x .66."""
    assert 1.85 < bodies(test_card("Fuss // Bother"), LIMITED) < 2.1


# invariant: the base reads it so; guards the sheet keeping the larger half
def test_the_sheet_shows_the_larger_halfs_removal():
    """Far // Away on the sheet: the .79 creatures of theirs that Away takes, never
    Far's .37, the first half's."""
    far = test_card("Far // Away")
    assert 0.7 < _figure(far, "removal", "theirs") < 0.9


# invariant: the trigger's own "if" is asked before either arm; guards a lost gate
def test_a_lines_own_if_is_asked_before_either_arm():
    """ "At the beginning of your upkeep, if there are four or more card types among
    cards in your graveyard, ...": the card drawn waits for delirium, .13 and not the
    .27 it would be were delirium always there."""
    thresher = test_card("Wickerfolk Thresher")
    assert 0.1 < _figure(thresher, "card draw", "yours") < 0.17


# ── a lock and the removal of the same creature ───────────────────────────────────
def test_what_the_card_removes_it_does_not_hold_as_well():
    """One creature a cast. Of the .76 casts that hold one, Cooped Up exiles .737 (.03
    are left, of .83 locks) and Path to Redemption, whose exile asks five mana, .613
    (.19 left)."""
    cooped, path = test_card("Cooped Up"), test_card("Path to Redemption")
    for part in ("theirs: kept from attacking", "theirs: kept from blocking"):
        assert 0.01 < _figure(cooped, "locks", part) < 0.05
        assert 0.13 < _figure(path, "locks", part) < 0.19
    assert 0.35 < _figure(path, "locks", "theirs: turns locked") < 0.55
    assert 0.70 < _figure(cooped, "removal", "theirs") < 0.77


def test_an_untap_step_of_a_creature_already_gone_is_none():
    """Stay Hidden, Stay Silent shuffles the creature it keeps tapped away for six mana,
    .504 of .76 casts: .34 of 2.33 untap steps are left. Sleep Magic removes nothing."""
    hidden, sleep = test_card("Stay Hidden, Stay Silent"), test_card("Sleep Magic")
    assert 0.65 < _figure(hidden, "taps", "theirs: kept down") < 0.92
    assert 2.0 < _figure(sleep, "taps", "theirs: kept down") < 2.5


def test_a_hold_on_a_creature_always_removed_is_an_answer():
    """Dramatic Accusation shuffles the creature away for two mana, on every cast by the
    removal number: its tap and its untap steps are 0, and the lines still count as read
    (class A), not as unread ones."""
    row = card_row(test_card("Dramatic Accusation"), LIMITED)
    lines = [a for a in classify(row) if a.unit >= 0]
    assert [a.cls for a in lines] == ["A", "A", "A"]
    assert [a.number for a in lines[1:]] == [0, 0]


# ── the card is itself one of its group ───────────────────────────────────────────
def test_the_card_is_one_of_the_group_its_line_names():
    """ "When you cast this spell and whenever this creature attacks, put a +1/+1 counter
    on each colorless creature you control": .396 attacks, itself (devoid) whole and
    1.8 others x .21 of them colourless, .58; and .744 casts, when it is on no
    battlefield yet, x .57, .43: 1.01 counters; a third more of them in MH3."""
    vanguard = test_card("Titans' Vanguard")
    assert 1.22 < _figure(vanguard, "boosts", "counters placed") < 1.48


def test_a_card_its_own_line_does_not_name_is_beside_the_group():
    """ "Mounts and Vehicles you control have hexproof": Miriam is a Human, so she is none
    of them. Of the 2.5 creatures out beside her on turn 6, .18 are Mounts in her own
    set, and its decks have .02 Vehicles, crewed .42 of the time (all sets' have .21)."""
    miriam = test_card("Miriam, Herd Whisperer")
    assert 0.07 < _figure(miriam, "protection", "yours") < 0.10


def test_a_goblin_that_gives_goblins_haste_has_it():
    """ "Goblins you control have haste": Goblin Warchief is one, so it attacks as it
    comes, .83 cast x .68 x .88 unblocked x 2 power = .99, beside .06 of later ones. A
    haste for the turn "if a creature you control has haste" gives the asker none as it
    comes (Odric, .86 of the others' alone; 1.63 with its own)."""
    warchief, odric = test_card("Goblin Warchief"), test_card("Odric, Lunarch Marshal")
    part = "theirs, attacks of your creatures it gives haste"
    assert 0.8 < _figure(warchief, "boosts", part) < 1.15
    assert _figure(odric, "boosts", part) < 1


# invariant: the base reads it so; guards the card counted among its own group
def test_a_card_exiled_as_the_price_is_not_one_of_its_group():
    """ "Exile this card from your graveyard: Put a +1/+1 counter on each Soldier you
    control": the card is exiled to pay (CR 602.2b), so the Soldiers are the others, about
    1.2 to 1.5 creatures out x .136 Soldiers on the turns it is used: .15 counters, not
    the .55 with itself among them."""
    veteran = test_card("Valiant Veteran")
    assert 0.12 < _figure(veteran, "boosts", "counters placed") < 0.19


# ── counters a creature enters with when another card puts it there ───────────────
_PRESENCE = "yours, the arrivals' presence"


def test_a_creature_that_comes_back_smaller_is_read_smaller():
    """ "Return target nonlegendary creature card from your graveyard to the battlefield
    with a -1/-1 counter on it": .622 creatures worth 6.20 points, less .622 x 2.0 to 2.2
    a counter: 4.9. It had no figure at all."""
    persist = test_card("Persist")
    assert 0.55 < _figure(persist, "arrivals", "yours creature") < 0.68
    assert 4.5 < _figure(persist, "arrivals", _PRESENCE) < 5.2


# invariant: the counters are in the arriving body's points, and no boost beside them
def test_the_counters_it_comes_with_are_in_its_size():
    """Evil Reawakened is Rise Again ({4}{B}) with two +1/+1 counters: the same .581
    creatures, 1.7 points more, 1.5 a counter; read once more as a boost they would be
    counted twice."""
    evil, plain = test_card("Evil Reawakened"), test_card("Rise Again")
    more = _figure(evil, "arrivals", _PRESENCE) - _figure(plain, "arrivals", _PRESENCE)
    assert 1.47 < more < 1.94  # the step on the same creature, 2026-12-25
    assert _figure(evil, "boosts", "yours") == 0


# ── the spell half of an Adventure at its own cast rate ───────────────────────────
# invariant: each half is read on its own counted casts; guards a reader that would not
def test_an_adventures_spell_is_cast_as_often_as_such_halves_are():
    """Four cards milled by a two-mana spell half: .594 of the copies seen, counted, not
    the .87 and .90 of a two- and a one-mana creature: 2.38. The card taken from them is
    there .55 of the time for two kinds (.33) and .39 for one (.23)."""
    prankster = test_card("Picklock Prankster // Free the Fae")
    bird = test_card("Most Decrepit Old Bird // Speak Secrets")
    assert 2.25 < _figure(prankster, "mill", "yours") < 2.5
    assert 2.25 < _figure(bird, "mill", "yours") < 2.5
    assert 0.3 < _figure(prankster, "card draw", "yours") < 0.36
    assert 0.2 < _figure(bird, "card draw", "yours") < 0.26
