"""An effect nobody answers for, beside one another family counts, is an event of its
own (ADR-0070's amendment "events beside a counted effect"): real cards through the
registry, the coverage row and the learned lines. Hand figures: the share of seen
copies cast (``data/arrival.json``'s row of the card's mana value, summed)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import effect_events_impact as ei
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]

HAND = [
    # one untap a cast, one mana: .7812 / .6484
    ("Shore Up", ("Untap", "yours"), 0.7812, 0.6484),
    # the Ring once a cast, three mana: .7633 / .5950
    ("Dreadful as the Storm", ("RingTemptsYou", "yours"), 0.7633, 0.5950),
]


def _classes(name: str) -> list[ac.Ability]:
    return ac.classify(fm.card_row(test_card(name), LIMITED))


def _silent(name: str) -> set[str]:
    return {s for a in _classes(name) for s in a.silent}


@pytest.mark.parametrize(("name", "part", "lim", "bra"), HAND)
def test_an_event_beside_a_counted_effect_is_counted_at_the_units_uses(
    name, part, lim, bra
):
    for board, want in (("limited", lim), ("brawl", bra)):
        got = dict(ei.events(test_card(name), BOARDS[board]).parts)[part]
        assert want * 0.99 < got < want * 1.01, (name, board, got)


def test_it_answers_for_its_effect_and_is_learned():
    """Shore Up's line stays the boost's and the protection's, learns the untap in its
    kind's own group, and is read."""
    assert _silent("Shore Up") == set()
    (line,) = _classes("Shore Up")
    assert (line.cls, line.kinds, line.worth) == (ac.A, ("Untap",), False)
    (learned,) = learned_lines(test_card("Shore Up"), LIMITED)
    assert (learned.kind, learned.group, learned.side) == ("Untap", "spend", "benefit")
    assert 0.77 < learned.amount < 0.79


def test_the_line_rests_on_a_quick_pass_reading():
    (line,) = _classes("Dreadful as the Storm")
    assert line.input == ac.QUICK
    assert fm.EFFECT_EVENTS in line.families


def test_an_option_carries_its_option():
    links = fm.effect_event_links(test_card("Breeches, Eager Pillager"))
    (rule,) = [lk for lk in links if lk.verb == "GenericEffect/AddStaticMode"]
    assert rule.alongside
    assert rule.option is not None


# invariant: an effect another family's link answers for makes no event
@pytest.mark.parametrize("name", ["Act of Treason", "Celestial Regulator"])
def test_an_answered_effect_makes_no_event(name):
    assert fm.effect_event_links(test_card(name)) == ()


def test_a_rule_its_kind_names_wrong_stays_silent():
    """An extra land play, and "that creature can't attack or block" on the creature
    the card itself brings, are not a limit on the opponent: the link is built, never
    read beside, and the line stays open."""
    for name in ("Escape to the Wilds", "Possession Engine"):
        card = test_card(name)
        assert any(lk.misnamed for lk in fm.ev.card_effect_event_links(card)), name
        assert not any(lk.misnamed for lk in fm.effect_event_links(card)), name
        assert "GenericEffect/AddStaticMode" in _silent(name), name


def test_a_word_beside_a_counted_effect_leaves_the_line_open():
    """An opponent decides Shakedown Heavy's untap: the link says so, and no figure
    answers for the effect."""
    links = fm.effect_event_links(test_card("Shakedown Heavy"))
    assert "Untap" in {lk.verb for lk in links if lk.alongside}
    assert "Untap" in _silent("Shakedown Heavy")


# invariant: with no event beside, the unsized links alone are Z on the base too
def test_an_event_beside_never_counts_a_line_by_itself():
    """The class is the other families': with their links unsized the line is Z,
    whatever the event reads."""
    row = fm.card_row(test_card("Shore Up"), LIMITED)
    for link in row["units"][0]["links"]:
        if not link.get("alongside"):
            link.update(state="unsized", value=0.0, why="unsized: a word")
    (line,) = ac.classify(row)
    assert line.cls == ac.Z


def test_a_pump_beside_an_event_is_read_as_the_run_read_it():
    """The trick run's cards held untaps no family read: the link takes no card out
    of its population."""
    from mtg_utils._analysis.links.trick_impact import other_families

    card = test_card("Aim High")
    assert fm.effect_event_links(card)
    assert fm.EFFECT_EVENTS not in other_families(card, frozenset({"Aim High"}))


def _amounts(name: str) -> dict[str, float]:
    return {line.kind: line.amount for line in learned_lines(test_card(name), LIMITED)}


def test_a_rider_of_an_instead_is_read_at_its_condition():
    """Arrow Storm's "the damage can't be prevented" hangs in the arm raid gives:
    .6744 casts at the one condition value .7."""
    assert 0.465 < _amounts("Arrow Storm")["AddRestriction/prevent"] < 0.48


def test_an_exclusive_outcome_is_learned_at_its_chance():
    """A die's rows and a coin's sides never happen together: Comet's loyalty on one
    or two and on six (1.9544 x 1/2), its extra activations on six (x 1/6); Stitch in
    Time's extra turn on a won flip (.7628 x 1/2)."""
    comet = _amounts("Comet, Stellar Pup")
    assert 0.95 < comet["PutCounter/loyalty"] < 1.0
    assert 0.31 < comet["GrantExtraLoyaltyActivations"] < 0.34
    assert 0.37 < _amounts("Stitch in Time")["ExtraTurn"] < 0.39


def test_your_own_blight_is_a_drawback():
    """ "You may blight 2. If you do, ...": the -1/-1 counters go on a creature of the
    player who blights (CR 701.68a), so the price is no extra effect of yours."""
    lines = learned_lines(test_card("Sourbread Auntie"), LIMITED)
    (blight,) = [line for line in lines if line.kind.startswith("BlightEffect")]
    assert (blight.group, blight.side) == ("drawback", "drawback")
