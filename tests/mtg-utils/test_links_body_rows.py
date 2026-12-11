"""The blocked rows of the token table (ADR-0070's amendment "the blocked rows of the
token table: the record fixes that release them"): each record fix read on a real card
of the row it releases, and each card's numbers through the public entry on the real
boards, inside a two-sided range around the value it read before the fix (no number of
the row's cards moves: the row read the ruled reading already). A number of another
card that moves is worked by hand from the card's text and the boards' inputs; where a
piece is the number's own, the comment says so.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import deaths
from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.impact import BOARDS, bodies
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


def _token_records(name: str) -> list[tm.Terms]:
    """The terms record at each instruction of the card that makes creature
    tokens of yours, on the controller's share."""
    out = []
    for tree in trees_for(test_card(name)):
        for unit in tree.units:
            for _c, node in deaths.instructions(unit.effects):
                if deaths.makes_creature_tokens(tree, unit, node):
                    found = tm.site(tree, node)
                    assert found is not None
                    out.append(tm.resolved(found.record, "you"))
    return out


# ── L1t: a spell's first-clause "unless" gates its own sentence ────────────────


def test_a_first_clause_unless_stops_at_its_sentence():
    name = "Abstruse Interference"
    # "Counter target spell unless its controller pays {1}. You create a 1/1
    # colorless Eldrazi Scion creature token." (the ruling: "You get the
    # Eldrazi Scion even if the controller of the spell pays {1}"): the
    # token's record holds no "unless" (CR 118.12a binds it to its own "[do
    # something]"; WHERE-PUT: a condition gates its own sentence)
    (record,) = _token_records(name)
    assert record.decides == ()
    (link,) = card_body_links(test_card(name))
    assert link.opponent_decides is False


def test_the_counter_keeps_its_unless():
    # the counter itself still waits on the payment
    (tree,) = trees_for(test_card("Abstruse Interference"))
    tt = tm.terms(tree)
    key = tm.TermsKey(tree.name, "ability", 0, ("effect",))
    (decider,) = tt[key].decides
    assert (decider.how, decider.who, decider.carried) == (
        "unless",
        "target_controller",
        False,
    )


@pytest.mark.parametrize(
    ("board", "hand"), [("limited", 0.7628), ("brawl", 0.7915), ("commander", 0.8568)]
)
def test_the_l1t_cards_keep_their_token_count(board, hand):
    name = "Abstruse Interference"
    # one token on the cast (main's reading, the number's own share of games
    # that cast the spell), not 0.70 of it (0.5998 on Commander)
    assert bodies(test_card(name), BOARDS[board]) == pytest.approx(hand, abs=0.002)


# ── L1u: a made token's own "unless" is not the trigger's ──────────────────────


def test_the_tokens_own_unless_is_no_decider_of_its_making():
    # "When this creature enters, create a 1/1 blue Wizard creature token with
    # "{1}, Sacrifice this token: Counter target noncreature spell unless its
    # controller pays {1}."": the token is made every time; the "unless" is
    # the token's own ability's (a misparsed_shapes row moves it off the
    # trigger)
    (record,) = _token_records("Mage's Attendant")
    assert record.decides == ()
    (link,) = card_body_links(test_card("Mage's Attendant"))
    assert link.opponent_decides is False


@pytest.mark.parametrize(
    ("board", "hand"), [("limited", 0.8372), ("brawl", 0.876), ("commander", 0.9013)]
)
def test_mages_attendant_keeps_its_token_count(board, hand):
    # one token as the card enters (main's reading, the number's own share of
    # games it is cast in), not 0.70 of it (0.6309 on Commander)
    card = test_card("Mage's Attendant")
    assert bodies(card, BOARDS[board]) == pytest.approx(hand, abs=0.002)
