"""The removal numbers read a card's own counts in limited (ADR-0070's amendment "a
counted kill had its target"): creatures and noncreature permanents removed, what is
given up for them, creatures taken, spells countered. Real cards against the file
(``data/own_counts.json``); each range is worked by hand from the card's uses a copy
there: a kill keeps .915 of itself by the turn it comes (``Board.kill_level``), a
counterspell .866 (the share of a hard counter's casts that stops a spell)."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links.impact import BOARDS, LIMITED

COUNTED = BOARDS["limited"]
REMOVAL = "removal"


def _parts(name, board=COUNTED, family=REMOVAL):
    """part -> value of one family of a card's readout, a part's units added."""
    out = {}
    for read in value_readout.card_readout(testkit.test_card(name), board).families:
        for one in read.figures if read.family == family else ():
            out[one.part] = out.get(one.part, 0) + one.value
    return out


def _use(name, unit):
    card = testkit.test_card(name)
    return oc.use(card, f"{name}|{unit}")


# ── a counted use had its target ─────────────────────────────────────────────


def test_a_kill_with_a_target_is_worth_its_level_and_no_wait():
    """Elektra, "When Elektra enters, destroy target creature an opponent controls with
    power 3 or less": put on the stack only with such a creature (CR 603.3d), .887 a
    copy."""
    name = "Elektra, Daughter of the Hand"
    assert _parts(name)["theirs"] == pytest.approx(0.887 * 0.915, abs=0.003)
    assert _parts(name, LIMITED)["theirs"] < 0.75


def test_a_trigger_that_names_its_creature_kills_each_time():
    """East-Mark Cavalier destroys the Goblin or Orc it dealt damage to: .142 a copy,
    each on a creature that is there."""
    assert _parts("East-Mark Cavalier")["theirs"] == pytest.approx(0.142, abs=0.002)


def test_damage_keeps_the_share_of_creatures_it_kills():
    """Blazing Bomb's own size as damage, .329 a copy: the creature given up each time,
    the target killed less often than that."""
    parts = _parts("Blazing Bomb")
    assert parts["yours: paid"] == pytest.approx(0.329, abs=0.002)
    assert 0.12 < parts["theirs"] < 0.16


def test_the_kinds_of_one_use_add_to_one_permanent():
    """Cathar Commando, "{1}, Sacrifice this creature: Destroy target artifact or
    enchantment": .197 a copy, what is given up and what is destroyed alike."""
    parts = _parts("Cathar Commando")
    assert parts["yours: paid"] == pytest.approx(0.197, abs=0.002)
    theirs = sum(v for part, v in parts.items() if part.startswith("theirs"))
    assert theirs == pytest.approx(0.197, abs=0.003)
    assert _parts("Cathar Commando", LIMITED)["yours: paid"] > 0.4


def test_an_offer_taken_pays_and_kills_at_one_number():
    """Ruthless Lawbringer, "you may sacrifice another creature. When you do, destroy
    target nonland permanent": .857 a copy, .679 of them taken."""
    parts = _parts("Ruthless Lawbringer")
    assert parts["yours: paid"] == pytest.approx(0.857 * 0.679, abs=0.003)
    assert parts["theirs"] == pytest.approx(0.857 * 0.679 * 0.915, abs=0.003)


# ── a price goes with what it buys ───────────────────────────────────────────


def test_a_land_given_up_for_a_card_moves_with_the_card():
    """Haunted Fengraf, "{3}, {T}, Sacrifice this land: Return a creature card at random
    from your graveyard to your hand": .433 a copy, each paid for (CR 602.2b)."""
    assert _parts("Haunted Fengraf")["yours: paid land"] == pytest.approx(
        0.433, abs=0.002
    )
    assert _parts("Haunted Fengraf", LIMITED)["yours: paid land"] < 0.25


def test_an_aura_that_exiles_what_it_holds_does_so_as_often_as_it_was_paid():
    """Path to Redemption, "{5}, Sacrifice this Aura: Exile enchanted creature": .259 a
    copy; until then its creature is locked."""
    assert _parts("Path to Redemption")["theirs"] == pytest.approx(
        0.259 * 0.915, abs=0.003
    )
    locks = _parts("Path to Redemption", family="locks")
    before = _parts("Path to Redemption", LIMITED, "locks")
    assert (
        locks["theirs: kept from attacking"] > 3 * before["theirs: kept from attacking"]
    )


# ── what the log cannot say stays asked ──────────────────────────────────────


def test_any_target_may_have_been_a_player():
    """Everything Pizza, "3 damage to any target" (CR 115.4), .526 a copy: fewer
    creatures than uses times the share three damage kills, .921, by the chance that
    none is there, about a tenth."""
    got = _parts("Everything Pizza")["theirs"]
    assert 0.42 < got < 0.526 * 0.921 - 0.02


# invariant: our reading, 1.11 creatures given up, is under the ceiling, 2.67 uses a copy
def test_a_ceiling_brings_no_price_up():
    name = "Goblin Bombardment"
    use = _use(name, 0)
    assert use.mark == oc.CEILING
    paid = _parts(name)["yours: paid"]
    assert paid == pytest.approx(1.108, abs=0.005)
    assert paid < sum(use.uses)


# invariant: a board without the counts reads none of them
@pytest.mark.parametrize("name", ["Cathar Commando", "Elektra, Daughter of the Hand"])
def test_no_other_board_moves(name):
    assert LIMITED.own_counts is False
    assert _parts(name, LIMITED) != _parts(name)
