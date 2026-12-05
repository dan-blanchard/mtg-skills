"""Record fixes, part two (ADR-0070's amendment "record fixes, part two: eight one-card
gaps in the record"): what each fix puts in the terms record, read on a real card of
the row it lets go, and each mover's number through the public entry on the real
boards, inside a two-sided range around a value worked by hand from the card's text
and the boards' inputs.

Fix 1: the choice of a Ring-bearer is made as the Ring tempts (CR 701.54a: "Each time
the Ring tempts you, choose a creature you control."), not as the permanent entered: an
intervening "if" on it is a condition (CR 603.4), and "Whenever you choose a creature as
your Ring-bearer" is its trigger's event. DRAW L12b went.

Fix 2: a label another player chooses in the ability itself ("target opponent chooses
self or others") is that player's decision (``terms.Decider`` ``chooses``), not a mode
the controller chose as the permanent entered. DEATH L12c went.

Fix 3: how another player guessed ("If they guessed wrong", "If they guessed right") is
a condition of theirs, not a condition the record cannot place. DRAW L28 and DEATH L28
went. The two outcomes of one guess exclude each other; the record holds no outcome for
them, so no number weighs them as one (the weighing of exclusive outcomes is another
slice's).

Fix 4: an ability's own condition the record cannot place (a prevention effect's
"while it's equipped", CR 615.1a, which phase writes as a replacement under
``OnlyIfStatic``) is held as a condition it does not read (asks ``unread``) and
carried to the ability's instructions, as a condition it places is. DEATH L28b went;
DEATH L28c holds a static toughness reduction under such a condition at no condition
(Tahngarth's Rage). A granting condition the record cannot place now reads the one
condition value (the owner's rulings "one value for every condition" and G60): Kosei,
Penitent Warlord's card draw and Honored Hierarch's mana move.

Fix 5: a clause phase left unparsed that reaches each of the permanents an opponent
picked earlier in the ability is that opponent's decision (``reads.
picked_by_an_opponent``, which the removal links read too). DEATH L16d went.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import legacy
from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    "name", ["Galadriel of Lothlórien", "Gandalf, Friend of the Shire"]
)
def test_fix_1_a_ring_bearer_chosen_is_a_condition_not_a_mode(name):
    """ "Whenever the Ring tempts you, if you chose a creature other than Galadriel
    as your Ring-bearer, scry 3." (Galadriel of Lothlórien; Gandalf, Friend of the
    Shire's "..., draw a card."). The intervening "if" is a condition of the game's
    on the choice the tempting made, not a mode chosen as the permanent entered; the
    instruction holds it."""
    tree = next(t for t in trees_for(test_card(name)) if t.name == name)
    rec = tm.terms(tree)[tm.TermsKey(tree.name, "trigger", 0, ("execute", "effect"))]
    assert rec.conditions == (
        tm.Condition(
            "target_or_event", "ChoseOtherRingBearer", "game", "intervening", "open"
        ),
    )
    assert not any(c.kind == "mode_as_entered" for c in rec.choice)


def test_fix_1_choosing_a_ring_bearer_is_the_trigger_s_event():
    """ "Whenever you choose a creature as your Ring-bearer, you may pay 2 life. If
    you do, draw a card." (Call of the Ring). The choice is the event the trigger
    watches, no intervening "if": the record holds no condition for it, and the
    event's qualifier keeps the condition value by DRAW L48 (the owner's ruling
    G48), as it did by L12b."""
    tree = trees_for(test_card("Call of the Ring"))[0]
    rec = tm.terms(tree)[tm.TermsKey(tree.name, "trigger", 1, ())]
    assert rec.conditions == ()
    assert not rec.choice
    (draw,) = card_draw_links(test_card("Call of the Ring"))
    assert (draw.conditional, draw.own_condition) == (True, False)
    assert "L12b" not in {dep.flag for dep in legacy.DRAW}


def test_fix_2_a_label_another_player_chooses_is_their_decision():
    """ "When you set this scheme in motion, target opponent chooses self or others.
    If that player chooses self, the player sacrifices two creatures of their
    choice. If the player chooses others, each of your other opponents sacrifices a
    creature of their choice." (Feed the Machine). Each sacrifice is gated by the
    target opponent's label: their decision, no condition; a Siege's label, chosen
    by its controller as it enters ("As this enchantment enters, choose Khans or
    Dragons." — Outpost Siege), stays a free choice."""
    (tree,) = trees_for(test_card("Feed the Machine"))
    for path in (
        ("execute", "sub_ability", "effect"),
        ("execute", "sub_ability", "sub_ability", "effect"),
    ):
        rec = tm.terms(tree)[tm.TermsKey(tree.name, "trigger", 0, path)]
        assert rec.choice == (tm.Choice("label", "another"),)
        assert rec.decides == (
            tm.Decider("another", "chooses", "taken", carried=False, written="label"),
        )
        assert rec.conditions == ()
    (siege,) = trees_for(test_card("Outpost Siege"))
    rec = tm.terms(siege)[tm.TermsKey(siege.name, "trigger", 0, ("execute", "effect"))]
    assert rec.choice == (tm.Choice("mode_as_entered", "you"),)
    assert rec.decides == ()


def test_fix_3_a_guessed_outcome_is_the_guessers_condition():
    """ "At the beginning of your upkeep, secretly choose a number between 1 and 5
    that hasn't been chosen. If you do, an opponent guesses which number you chose,
    then you reveal the number you chose. If they guessed wrong, they lose life
    equal to the number they guessed and you draw a card. If they guessed right,
    sacrifice this enchantment." (The Toymaker's Trap). The draw and the sacrifice
    each hold the outcome of the opponent's guess as a condition of another
    player's, placed, and no outcome a number would weigh."""
    (tree,) = trees_for(test_card("The Toymaker's Trap"))
    sub = ("execute",) + ("sub_ability",) * 5
    for path in ((*sub, "effect"), (*sub, "sub_ability", "effect")):
        rec = tm.terms(tree)[tm.TermsKey(tree.name, "trigger", 0, path)]
        # the draw also holds the guess carried from "they lose life (...) and
        # you draw a card", its own sentence's first clause
        assert rec.conditions
        assert {(c.asks, c.whose, c.settled) for c in rec.conditions} == {
            ("random_or_revealed", "another", "open")
        }
        assert "clause" in {c.placed for c in rec.conditions}
        assert all(c.leaf.startswith("EffectOutcome[") for c in rec.conditions)
        assert rec.unplaced == ()
        assert rec.outcome == ()


def test_fix_4_an_unplaced_condition_of_the_ability_is_carried():
    """ "If damage would be dealt to Outfitted Jouster while it's equipped, prevent
    that damage. When damage is prevented this way, sacrifice an Equipment
    attached to Outfitted Jouster." The replacement's own condition, which phase
    names only by its text, is held on the ability and carried to its
    instruction (kept in the ability's ``unplaced`` too: what it asks is not
    read), so the sacrifice is conditional."""
    tree = next(
        t
        for t in trees_for(test_card("Outfitted Jouster"))
        if t.name == "Outfitted Jouster"
    )
    held = tm.Condition("unread", "OnlyIfStatic", "game", "replacement", "open")
    ability = tm.terms(tree)[tm.TermsKey(tree.name, "replacement", 0, ())]
    assert ability.conditions == (held,)
    assert any("OnlyIfStatic" in u for u in ability.unplaced)
    rec = tm.terms(tree)[
        tm.TermsKey(tree.name, "replacement", 0, ("execute", "effect"))
    ]
    assert rec.conditions == (held,)
    (sacrifice,) = [
        k
        for k in card_leave_links(test_card("Outfitted Jouster"))
        if k.verb == "Sacrifice"
    ]
    assert sacrifice.conditional


#: Narrower than every move below.
WITHIN = 0.005


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # "As long as Kosei is enchanted, equipped, and has a counter on it, Kosei
        # has 'Whenever Kosei deals combat damage to an opponent, you draw that
        # many cards (...)'": a condition on the card's own state (the owner's
        # ruling G60), the one condition value 0.70 times the reading before
        # (the number's own: 0.7954, 0.8322, 0.8562 on the three boards)
        ("limited", 0.7954 * 0.70),
        ("brawl", 0.8322 * 0.70),
        ("commander", 0.8562 * 0.70),
    ],
)
def test_fix_4_kosei_s_draw_reads_its_granting_condition(board, hand):
    got = cards_gained(test_card("Kosei, Penitent Warlord"), BOARDS[board])
    assert hand - WITHIN < got < hand + WITHIN


def test_fix_4_honored_hierarch_s_mana_reads_its_granting_condition():
    """ "As long as this creature is renowned, it has vigilance and '{T}: Add one
    mana of any color.'": renown is the card's own state (G60), a condition on a
    repeating mana ability, which the count-once ceiling (G55) reads as the
    smaller of once and the condition value times every turn: once, at the
    condition value, 0.70 x 0.7306 (the number's own one use on Commander) =
    0.5114, where it read 3.500 every turn before."""
    got = mana_made(test_card("Honored Hierarch"), BOARDS["commander"])
    assert 0.5114 - WITHIN < got < 0.5114 + WITHIN


def test_fix_5_an_opponents_pick_decides_the_parked_clause():
    """ "{T}: Target opponent chooses any number of creatures they control. During
    that player's next turn, the chosen creatures attack if able, and other
    creatures can't attack. At the beginning of that turn's end step, destroy
    each of the chosen creatures that didn't attack this turn." (Oracle en-Vec).
    The parked destruction reaches only what the opponent picked, none among
    them: their decision."""
    (tree,) = trees_for(test_card("Oracle en-Vec"))
    key = tm.TermsKey(tree.name, "ability", 0, ("sub_ability", "sub_ability", "effect"))
    assert tm.terms(tree)[key].decides == (
        tm.Decider("another", "chooses", "taken", carried=False, written="picked"),
    )
    (link,) = [k for k in card_leave_links(test_card("Oracle en-Vec")) if k.creature]
    assert link.certain is False
