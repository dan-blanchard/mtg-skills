"""A permanent that leaves and comes back, and who reads the exile and the return; the
creature a card makes fight as it arrives; a creature returned for one turn (ADR-0070,
"an X at a planeswalker, a permanent that leaves and comes back, small carriers, and
creatures that fight as they arrive")."""

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import blink_impact as bk
from mtg_utils._analysis.links.families import card_row
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils.testkit import test_card


def _lines(card):
    return ac.classify(card_row(card, LIMITED))


def _silent(card):
    return {name for line in _lines(card) for name in line.silent}


# ── a permanent that leaves and comes back ────────────────────────────────────


@pytest.mark.parametrize(
    "card",
    [
        test_card("Don & Leo, Problem Solvers"),
        test_card("The Mighty Thor, Jane Foster"),
        test_card("Conciliator's Duelist"),
        test_card("Twining Twins // Swift Spiral"),
        test_card("Explosive Getaway"),
    ],
    ids=lambda c: c["name"],
)
def test_the_learned_event_names_the_exile_and_the_return(card):
    lines = [line for line in _lines(card) if "re-entered" in line.kinds]
    assert len(lines) == 1
    assert not lines[0].silent
    # the events the kind learns by are the count's own, as before
    got = bk.permanents_reentered(card, LIMITED)
    assert got.yours + got.aimed > 0


def test_another_cards_return_on_the_same_line_stays_silent():
    # "Put all creature cards from all graveyards onto the battlefield under your
    # control. Exile this Saga, then return it to the battlefield": its own return is
    # the learned event, the graveyards' are arrivals nobody sizes
    lines = _lines(test_card("Sheoldred // The True Scriptures"))
    (last,) = [line for line in lines if "re-entered" in line.kinds and line.silent]
    assert last.silent == ("ChangeZone/Battlefield/others",)


# invariant: the kind answers on its own line alone; these have no such line
@pytest.mark.parametrize("name", ["Emperor of Bones", "Come Back Wrong"])
def test_a_card_from_a_graveyard_is_no_permanent_that_comes_back(name):
    assert all("re-entered" not in line.kinds for line in _lines(test_card(name)))
