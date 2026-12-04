"""The table step, B1: who decides, as the record names it
(``_analysis.links.terms``; ADR-0070's amendment "the table step, B1: a
decider who may be the controller").

B1-0: the record names the decider the text names. Each test reads a real
card's record (``mtg_utils.testkit``) and states its deciders literally,
worked from the card's oracle text.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import terms as tm
from mtg_utils._card_ir.crosswalk.reads import tag_of
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


def _records(name: str, tag: str) -> list[tm.Terms]:
    """The instruction records of ``name``'s instructions of phase's ``tag``,
    in tree order."""
    out: list[tm.Terms] = []
    for tree in trees_for(test_card(name)):
        tt = tm.terms(tree)
        seen: set[tm.TermsKey] = set()
        for unit in tree.units:
            for concept in unit.iter_concepts():
                key = tt.key_of(concept.node)
                if (
                    key is not None
                    and key not in seen
                    and tag_of(concept.node) == tag
                    and tt[key].role == "instruction"
                ):
                    seen.add(key)
                    out.append(tt[key])
    return out


def _whos(name: str, tag: str) -> list[tuple[tuple[str, str, str], ...]]:
    """Each such record's deciders as (who, how, written)."""
    return [
        tuple((d.who, d.how, d.written) for d in rec.decides)
        for rec in _records(name, tag)
    ]


def test_unless_any_player_pays_is_any_players():
    """ "Unless any player pays {2}, search your library for a card, put that
    card into your hand, then shuffle." (Rhystic Tutor) and "Return two
    target creature cards from your graveyard to your hand unless any player
    pays {X}." (Soul Strings): one payment by any player stops it (CR
    118.12a: "[Do something] unless [a player does something else]" means
    "[A player may do something else]. If [that player doesn't], [do
    something]"), so the payer is any player, not each player in turn."""
    assert _whos("Rhystic Tutor", "SearchLibrary") == [
        (("any_player", "unless", "unless_instruction"),)
    ]
    assert _whos("Soul Strings", "ChangeZone") == [
        (("any_player", "unless", "unless_instruction"),)
    ]
    # "For each land, destroy that land unless any player pays 1 life."
    assert _whos("Cleansing", "Destroy") == [
        (("any_player", "unless", "unless_instruction"),)
    ]


def test_target_opponent_may_is_another_players():
    """ "Target opponent may draw a card." (Phelddagrif's third ability) and
    "At the beginning of your end step, target opponent may draw four cards."
    (Kuroki, Thief of Talents): the player who may is the target opponent,
    another player, where phase names the "may" by the player the clause
    declares (``DeclaredPlayer``). "Choose target player. They may discard up
    to X cards." (Mishra's Command) stays a player the controller picks."""
    assert _whos("Phelddagrif", "Draw") == [(("another", "may", "named_player"),)]
    assert _whos("Kuroki, Thief of Talents", "Draw") == [
        (("another", "may", "named_player"),)
    ]
    assert ("chosen_player", "may", "named_player") in {
        d for rec in _whos("Mishra's Command", "Discard") for d in rec
    }


def test_that_player_may_pay_at_each_players_upkeep_is_each_players():
    """ "At the beginning of each player's upkeep, that player may pay {2}. If
    they do, they put a rope counter on a creature they control." (Fraying
    Line): the payment is offered to the player whose upkeep it is (CR
    102.1: "The active player is the player whose turn it is"), each player
    on their own turn, as the record writes "that player may draw" at each
    player's draw step (Academy Loremaster). "At the beginning of combat on
    each player's turn, you may tap two untapped creatures you control."
    (Kitt Kanto, Mayhem Diva) stays the controller's."""
    assert _whos("Fraying Line", "PayCost") == [
        (("each_player", "may", "instruction"),)
    ]
    assert _whos("Academy Loremaster", "Draw") == [
        (("each_player", "may", "named_player"),)
    ]
    assert _whos("Kitt Kanto, Mayhem Diva", "PayCost") == [
        (("you", "may", "instruction"),)
    ]


@pytest.mark.retirement_canary
def test_step_players_payment_canary():
    """phase writes Fraying Line's "that player may pay {2}" with the payer
    ``Controller``, which the record reads as the step's player
    (``terms._step_players_payment``). Once phase names that player, this
    fails and the departure can go."""
    from mtg_utils._card_ir.crosswalk.reads import iter_typed_nodes

    tree = trees_for(test_card("Fraying Line"))[0]
    payers = {
        tag_of(getattr(n, "payer", None))
        for unit in tree.units
        for n in iter_typed_nodes(unit.node)
        if tag_of(n) == "PayCost"
    }
    assert payers == {"Controller"}, (
        "terms._step_players_payment: RETIRE-READY — phase names the player "
        "whose upkeep it is as Fraying Line's payer. Delete the departure and "
        "this canary."
    )


def test_that_permanents_controller_may_sacrifice_is_its_controllers():
    """ "Return target nonland permanent to its owner's hand. Then that
    permanent's controller may sacrifice a land of their choice." (Chain of
    Vapor) and "That creature's controller may sacrifice a land of their
    choice." (Chain of Silence): one reading for one wording, the controller
    of the object the spell names, who may be the spell's controller (CR
    701.21a: "A player can't sacrifice ... a permanent they don't
    control")."""
    for name in ("Chain of Vapor", "Chain of Silence"):
        assert _whos(name, "Sacrifice") == [
            (("target_controller", "may", "instruction"),)
        ], name
