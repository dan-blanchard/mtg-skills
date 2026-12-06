"""Record fixes, part five (ADR-0070's amendment "record fixes, part five: whose turn,
whose gain, and six more one-card gaps"): what each fix puts in the terms record, read
on a real card of the row it lets go or narrows, and each mover's number through the
public entry on the real boards, inside a two-sided range around a value worked by hand
from the card's text and the boards' inputs (where a piece is the number's own, the
comment says so).

Fix 2: another player's "may" on an instruction that acts for that player is aligned
with it in the record (``terms.Decider.aligned``), and a gain's view on that player's
share reads it as their own option (``terms.resolved``'s ``gains``): "Whenever this
creature attacks, defending player may draw a card." (Harbor Guardian) is the defending
player's free option on their share, and no gain of the controller's at all. DRAW L25d
went; no number moved.

Fix 3: the "otherwise" of another player's option, where the record holds the outcome,
is that outcome's arm: the numbers weigh it at the rest of the option's value, so the
record's view reads the option there as no decider of it apart (``terms.decided``), as
it reads no condition there (``terms.after_is_condition``). "Then any other player may
pay 2 life. If a player does, put that card into its owner's graveyard. Otherwise, that
player draws a card." (Zur's Weirding): the other players' option read once, at the
rest of the one condition value. DRAW L43b went; no number moved.

Fix 4: a condition on the card itself that asks only for types its printed type line
has is met by the card the numbers count (``reads.met_by_its_printed_type``; the owner's
ruling G60: "Not this: a condition the counted use or event always meets (Kellan,
Planar Trailblazer's printed type; ...), which is none"): the record settles it
``always``, on the clause and on what it grants. DRAW L27b went; no number moved. A type
the card reaches by its own earlier activations stays a condition (G60: Ascendant
Spirit); MANA L27b keeps Orochi Merge-Keeper's quality, an upgrade beside a plain form
the mana number does not weigh across two abilities (G57), held at main's reading.
"""

from __future__ import annotations

import dataclasses

import pytest

from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

# ── fix 2: a gain that is the deciding player's own ───────────────────────────


def _site(name: str, origin: str, path: tuple[str, ...]) -> tm.Site:
    tree = trees_for(test_card(name))[0]
    return tm._site(tree, tm.terms(tree), tm.TermsKey(tree.name, origin, 0, path))


def test_a_gain_that_is_the_deciding_players_own():
    # "Whenever this creature attacks, defending player may draw a card.": the
    # draw acts for the defending player, whose "may" it is (aligned)
    found = _site("Harbor Guardian", "trigger", ("execute", "effect"))
    (decider,) = found.record.decides
    assert (decider.who, decider.how, decider.aligned) == ("another", "may", True)
    gained = tm.resolved(found.record, "another", gains=True)
    view = dataclasses.replace(found, record=gained)
    # on the gaining player's share: their own free option, no one else's
    assert tm.optional(view) is True
    assert tm.decided(view) is False
    # as written, and on another player's share of a loss: another's decision
    assert tm.decided(found) is True
    assert tm.decided(found, share="another") is True
    (draw,) = card_draw_links(test_card("Harbor Guardian"))
    assert (draw.whose, draw.optional, draw.opponent_decides) == ("theirs", True, False)


def test_a_gain_of_yours_another_player_offers_is_not_theirs():
    # "Whenever this creature attacks, defending player may have you draw a
    # card. If they do, untap this creature and remove it from combat." —
    # the draw is yours: the defending player's "may" is not aligned with it
    found = _site("Shakedown Heavy", "trigger", ("execute", "effect"))
    (decider,) = found.record.decides
    assert (decider.who, decider.aligned) == ("another", False)
    (draw,) = card_draw_links(test_card("Shakedown Heavy"))
    assert (draw.whose, draw.opponent_decides) == ("yours", True)


@pytest.mark.parametrize("board", ["limited", "brawl", "commander"])
def test_no_gain_of_the_controllers_moves(board):
    # Harbor Guardian's only card link is the defending player's draw: the
    # card-draw number counts the controller's gains alone, 0 on every board
    assert cards_gained(test_card("Harbor Guardian"), BOARDS[board]) == 0.0


# ── fix 3: an "otherwise" arm reads another player's option once ──────────────


def test_an_otherwise_arm_is_no_decision_of_its_own():
    # Zur's Weirding's "Otherwise, that player draws a card": the arm the rest
    # of the other players' option, which the record holds as an outcome
    found = _site(
        "Zur's Weirding",
        "replacement",
        ("execute", "sub_ability", "sub_ability", "else_ability", "effect"),
    )
    a = found.record.after
    assert a is not None
    assert (a.relation, a.decider) == ("otherwise_of", "another")
    assert tm.weighed_otherwise(found)
    assert tm.decided(found) is False
    assert tm.conditional(found) is False
    # the arm the option gives ("If a player does") is that player's decision
    taken = _site(
        "Zur's Weirding",
        "replacement",
        ("execute", "sub_ability", "sub_ability", "effect"),
    )
    assert tm.decided(taken) is True
    (draw,) = card_draw_links(test_card("Zur's Weirding"))
    assert [(b.kind, b.arm) for b in draw.branch] == [("otherwise", "rest")]
    assert draw.opponent_decides is False


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # the draw at the rest of the one condition value, once: uses (the
        # number's own replacement reading, an intermediate: 0.6888, 0.7828,
        # 0.8340) x the delivered share 0.95 x (1 - 0.70); read twice it would
        # be x 0.70 more (0.1374, 0.1562, 0.1664)
        ("limited", 0.6888 * 0.95 * 0.30),
        ("brawl", 0.7828 * 0.95 * 0.30),
        ("commander", 0.8340 * 0.95 * 0.30),
    ],
)
def test_zurs_weirding_reads_the_option_once(board, hand):
    assert cards_gained(test_card("Zur's Weirding"), BOARDS[board]) == pytest.approx(
        hand, abs=0.002
    )


# ── fix 4: a type the card prints is met by the card counted ───────────────────


def _settled(name: str, origin: str, unit: int, path: tuple) -> list[str]:
    tree = trees_for(test_card(name))[0]
    rec = tm.terms(tree)[tm.TermsKey(tree.name, origin, unit, path)]
    return [c.settled for c in rec.conditions if c.leaf == "SourceMatchesFilter"]


_GRANTED_PLAY = (
    "effect",
    "static_abilities",
    0,
    "modifications",
    4,
    "trigger",
    "execute",
    "sub_ability",
    "effect",
)


def test_a_type_the_card_prints_is_met():
    # "{1}{R}: If Kellan is a Scout, it becomes a Human Faerie Detective and
    # gains "Whenever Kellan deals combat damage to a player, exile the top
    # card of your library. You may play that card this turn."" on a Human
    # Faerie Scout: met, on the clause and on the play it grants
    assert _settled("Kellan, Planar Trailblazer", "ability", 0, ("effect",)) == [
        "always"
    ]
    assert _settled("Kellan, Planar Trailblazer", "ability", 0, _GRANTED_PLAY) == [
        "always"
    ]
    # "{2}{R}: If Kellan is a Detective, ...": a type it reaches only by its
    # own first ability, a condition (G60)
    assert _settled("Kellan, Planar Trailblazer", "ability", 1, ("effect",)) == ["open"]
    (play,) = card_draw_links(test_card("Kellan, Planar Trailblazer"))
    assert play.conditional is False


def test_a_type_reached_by_its_own_activations_stays_a_condition():
    # Ascendant Spirit, a Snow Creature — Spirit: "{S}{S}{S}{S}: If this
    # creature is an Angel, put two +1/+1 counters on it and it gains
    # "Whenever this creature deals combat damage to a player, draw a card."":
    # Angel is reached by its own earlier activations ("{S}{S}{S}: If this
    # creature is a Warrior, (...) it becomes a Spirit Warrior Angel"), a
    # condition (G60)
    (draw,) = card_draw_links(test_card("Ascendant Spirit"))
    assert draw.conditional is True


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # Orochi Merge-Keeper ("{T}: Add {G}. As long as this creature is
        # modified, it has "{T}: Add {G}{G}.""), held behind MANA L27b at main's
        # reading: the {G}{G} each turn it is out (the number's own figures)
        ("limited", 5.1969),
        ("brawl", 5.6712),
        ("commander", 6.4651),
    ],
)
def test_orochi_merge_keeper_is_held(board, hand):
    assert mana_made(test_card("Orochi Merge-Keeper"), BOARDS[board]) == pytest.approx(
        hand, abs=0.002
    )
