"""A move a player must make of their own permanent is an edict, whatever the
verb (ADR-0070's amendment "a move a player must make of their own permanent
is an edict, whatever the verb", 2026-12-05): real cards through the public
entry on the real boards, each value worked by hand from the card's text and
the board's inputs (``~/mtg/tuner-work/cause-graph/impact/edict-moves/``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import impact
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils.testkit import test_card

BOARDS = (impact.BOARDS["limited"], impact.BRAWL, impact.COMMANDER)


#: Item 2, the side. A creature an opponent must move is that opponent's:
#: "Each opponent exiles a creature with the greatest power among creatures
#: that player controls." (Olórin's Searing Light; its ruling: "If a player
#: controls two or more creatures tied for the greatest power among creatures
#: they control, that player chooses one of them to exile."), and "Target
#: opponent exiles a creature they control ..." (Strategic Betrayal; Blot Out
#: and End of the Hunt "a creature or planeswalker they control with the
#: greatest mana value ..."; Debt to the Kami's and Doomfall's first mode;
#: Azula, Cunning Usurper's enters trigger, "a nontoken creature they
#: control"). By the text no creature of yours leaves: "yours" reads 0 (each
#: read either side before: Commander 0.6388, 0.8650, 0.6554, 0.6569, 0.8631,
#: 0.8631, 0.7610). "Theirs" is unchanged on limited / Brawl / Commander (the
#: value main read).
@pytest.mark.parametrize(
    ("name", "theirs"),
    [
        ("Olórin's Searing Light", (0.6692, 0.6824, 0.7697)),
        ("Strategic Betrayal", (0.7220, 0.7351, 0.7915)),
        ("Blot Out", (0.7247, 0.7291, 0.7897)),
        ("End of the Hunt", (0.7220, 0.7351, 0.7915)),
        ("Debt to the Kami", (0.7247, 0.7291, 0.7897)),
        ("Doomfall", (0.7247, 0.7291, 0.7897)),
        ("Azula, Cunning Usurper", (0.6451, 0.7070, 0.7867)),
    ],
)
def test_a_creature_an_opponent_must_move_is_theirs(name, theirs):
    """Item 2: the move's link is the opponents' (``whose`` ``theirs``), so
    "yours" reads nothing and "theirs" what it read."""
    card = test_card(name)
    moves = [
        link
        for link in card_leave_links(card)
        if link.route == "move" and link.creature and link.to == "exile"
    ]
    assert moves
    assert {link.whose for link in moves} == {"theirs"}, name
    for board, them in zip(BOARDS, theirs, strict=True):
        assert impact.impact(card, board, "yours")[0] == 0.0, (name, board.name)
        assert impact.impact(card, board, "theirs")[0] == pytest.approx(
            them, abs=5e-4
        ), (name, board.name)


def test_your_own_target_creature_stays_either():
    """Early Winter's creature mode is "Exile target creature.": you pick the
    target, which can be yours, so the link reads either side; its other
    mode ("Target opponent exiles an enchantment they control.") names no
    creature."""
    card = test_card("Early Winter")
    (link,) = [
        link for link in card_leave_links(card) if link.creature and link.to == "exile"
    ]
    assert link.whose == "either"
    assert impact.impact(card, impact.COMMANDER, "yours")[0] > 0.5
