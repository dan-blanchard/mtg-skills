"""Batch B8d: whom a narrowed boost reaches (attackers, a state, a target of a kind) and
conditions answered by a counted chance. The figures are worked by hand from the base's
rents and stocks, the counted shares and the delivered share (the order's table)."""

import pytest

from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts, having
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card


def _parts(name, board=LIMITED):
    c = test_card(name)
    return [
        ab.link_ability_boost(lk, c, board)
        if ab.ability_link(lk, c)
        else bi.link_boosted(lk, c, board)
        for lk in bi.counter_links(c)
    ]


def _row(name, row, board=LIMITED):
    (part,) = [p for p in _parts(name, board) if (row, qp.QUICK) in p.inputs]
    assert part.status == qp.QUICK
    return part


@pytest.mark.parametrize(
    ("name", "row", "limited", "brawl"),
    [
        (
            "Surgical Suite // Hospital Room",
            "B8.7",
            0.9134,
            0.6979,
        ),  # the step on the same creature, 2026-12-25
        (
            "Nyxborn Unicorn",
            "B8.7",
            0.2175,
            0.2025,
        ),  # from the code  ; the step on the same creature, 2026-12-25
        (
            "Stensia Masquerade",
            "B8.5",
            1.4690,
            0.7905,
        ),  # own-turns  ; the step on the same creature, 2026-12-25
        # own-turns, and .57 on the Soldiers she makes herself (shapes-4)
        (
            "Okoye, Dora Milaje Leader",
            "B8.5",
            0.6528,
            0.5336,
        ),  # from the code  ; the step on the same creature, 2026-12-25
        # Fuss at its own three mana, not both halves' nine (CR 709.3a): cast .763 for
        # .526 of the copies seen on limited, .595 for .455 on Brawl, and six turns
        # sooner, so its counters attack in more of the game
        (
            "Fuss // Bother",
            "B8.6",
            2.1433,
            1.6596,
        ),  # the step on the same creature, 2026-12-25
        (
            "Throw from the Saddle",
            "B8.2",
            0.2440,
            0.0172,
        ),  # own-turns  ; the step on the same creature, 2026-12-25
        (
            "Swordsworn Cavalier",
            "B8.1",
            0.0313,
            0.0282,
        ),  # the step on the same creature, 2026-12-25
        (
            "Burning Sun Cavalry",
            "B8.1",
            0.0337,  # the step on the same creature, 2026-12-25
            0.0112,  # the step on the same creature, 2026-12-25
        ),  # own-turns and own-kinds  ; event counted (worked: Bark-Knuckle Boxer, Elrond)  ; event counted (worked: Bark-Knuckle Boxer, Elrond)
    ],
)
def test_a_narrowed_boost_reads_its_hand_figure(name, row, limited, brawl):
    assert _row(name, row).value == pytest.approx(limited, abs=0.0006)
    assert _row(name, row, BRAWL).value == pytest.approx(brawl, abs=0.0006)


def test_a_haste_under_a_counted_condition_reads_its_arrival_turn():
    for board, life in ((LIMITED, 0.2116), (BRAWL, 0.1959)):
        # one attack worth .18 as it comes on turn 1, .04 on turns 2 to 7, at the share
        # of the asking sets' decks that hold an artifact on that turn (.06 .31 .47 .59)
        part = _row("Goblin Tomb Raider", "B8.1", board)
        assert part.life == pytest.approx(life, abs=0.0006)
        assert not part.word


def test_haste_as_long_as_it_entered_this_turn_is_its_own_arrival_attack():
    for board, life in ((LIMITED, 1.2696), (BRAWL, 1.0521)):  # from the code
        part = _row("Keldon Strike Team", "B8.9", board)
        assert part.life == pytest.approx(life, abs=0.0006)
        assert not part.value


def test_one_attacker_or_the_modified_one_against_any_creature():
    (own, pick) = [p for p in _parts("Expanding Ooze") if p.value]
    assert ("B8.8", qp.QUICK) in pick.inputs
    assert 0 < pick.value < own.value


def test_a_goblin_or_orc_is_one_kind():
    part = _row("Snarling Warg", "B8.1")
    link = next(lk for lk in bi.counter_links(test_card("Snarling Warg")) if lk.asks)
    always = bi.link_boosted(bi.answered(link), test_card("Snarling Warg"), LIMITED)
    assert 0 < part.value < always.value
    assert link.asks == ("Either:Subtype:Goblin|Subtype:Orc", 1, False)


def test_delirium_raises_it_on_its_counted_turns():
    """Territorial Witchstalker: +1/+0 where there is delirium, a point of power."""
    parts = _parts("Territorial Witchstalker")
    assert not {p.word for p in parts} & {bi.CONDITIONAL, bi.NO_GAIN}
    assert 0 < sum(p.value for p in parts) < 0.5


def test_the_counted_chances_of_this_turn_and_of_the_attackers():
    data = having.turn_counts()
    row = data["enters"]["Subtype:Knight"]
    knight = having.this_turn("enters:Subtype:Knight", 4)
    assert knight == (row["own"]["share"][3] + row["after"]["share"][3]) / 2
    assert having.this_turn("enters:Subtype:Unheard", 4) is None
    four = data["attackers"]["4"]
    assert having.attackers(4) == pytest.approx(sum(four) / four[0])
    two = four[1] / four[0]
    small = having.beside("Power:LE:1", 4)
    assert 0 < small < two
    assert having.beside("Creature", 4) == pytest.approx(two)


# invariant: no file counts face-down creatures, and each player's stay unread; yours
# read a step of the ladder (row R2B.step.o4: Secret Plans)
@pytest.mark.parametrize("name", ["Ixidor, Reality Sculptor"])
def test_a_narrowing_no_file_answers_keeps_its_word(name):
    assert bi.NO_CELL in {p.word for p in _parts(name)}


def test_an_attack_asks_this_turn_on_your_own_turn_alone():
    """Waterspout Warden, "whenever this attacks, if another creature entered this
    turn": your own turn's counted share (0.66), never its mean with the opponent's
    turn's (0.35), which a static reads (Swordsworn Cavalier)."""
    card = test_card("Waterspout Warden")
    (link,) = boosts.card_boost_links(card)
    got = ab.link_ability_boost(link, card, LIMITED).value
    assert 0.229 < got < 0.269  # own-turns


def test_energy_asked_for_each_use_is_unsized():
    """Guide of Souls pays three energy an attack: how often it has them no file says
    (G498); Inti's discard, no energy, keeps its figure."""
    card = test_card("Guide of Souls")
    for link in boosts.card_boost_links(card):
        part = bi.link_boosted(link, card, LIMITED)
        assert not part.value
        assert part.word == bi.ENERGY_ASKED
    card = test_card("Inti, Seneschal of the Sun")
    assert bi.link_boosted(boosts.card_boost_links(card)[0], card, LIMITED).value > 1


def test_it_is_no_pick_of_the_kind():
    """Emiel the Blessed's "if it's a Unicorn" asks it of the creature that entered:
    nobody picks a Unicorn (Elder Cathar's target is picked)."""
    card = test_card("Emiel the Blessed")
    for link in boosts.card_boost_links(card):
        assert bi.aimed_at(link) is None


def test_another_attacker_is_one_that_attacks_beside_it():
    """Goliath Truck, "another target attacking creature": never more than the turns
    on which a second creature attacks, counted (0.31 to 0.46 of the turns any does)."""
    card = test_card("Goliath Truck")
    (link,) = boosts.card_boost_links(card)
    _easy, there, _row = bi.loose_pick(link, card, LIMITED)
    assert there(5) == pytest.approx(0.416, abs=0.001)


def test_a_pick_off_the_attack_waits_for_one():
    """An ability used at any time on "target attacking Rat" (Totentanz) finds an
    attacker on the board's attack share."""
    card = test_card("Totentanz, Swarm Piper")
    (link,) = [k for k in boosts.card_boost_links(card) if "Attacking" in k.narrowed]
    _easy, there, _row = bi.loose_pick(link, card, LIMITED)
    assert there(5) == LIMITED.attack_rate


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Deadly Complication", bi.SUSPECTED_WORD),
        ("Overclocked Electromancer", bi.ENERGY_ASKED),
    ],
)
def test_a_state_nobody_counts_is_unsized(name, word):
    """A Case's solved ability (phase's tree drops "Solved"), a suspected creature
    no average deck has, and energy paid for each use (G502): each unsized."""
    card = test_card(name)
    parts = [
        bi.link_boosted(link, card, LIMITED) for link in boosts.card_boost_links(card)
    ]
    assert any(p.word == word for p in parts)
    assert not any(p.value for p in parts if p.word == word)
