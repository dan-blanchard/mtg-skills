"""Record fixes, part three (ADR-0070's amendment "record fixes, part three: one owner
per text, and four one-card gaps"): what each fix puts in the terms record, read on a
real card of the row it lets go, and each mover's number through the public entry on
the real boards, inside a two-sided range around a value worked by hand from the card's
text and the boards' inputs.

Fix 1: "If X is N or more" on the instruction's own clause has one owner, the X its
caster pays (``DeathLink.x_needed``, read by the shared ``reads.x_paid_needed``): the
record marks the condition as that fact's (``terms.Condition.read_as``) and a removal
link that carries the fact reads no condition there (``terms.carried``). DEATH L8 went.

Fix 2: a check of the instruction's target on its own clause ("Destroy target permanent
if it's red.") has one owner, what the target has to be (``DeathLink.narrowed``, read by
the shared ``reads.target_check``), marked ``narrowed`` in the record. DEATH L8b went.

Fix 3, held, then built by the coordinator's ruling G91: a static toughness reduction's
check of the creature it applies to ("as long as it's a Vampire. Otherwise, it gets
-2/-2") is a narrowing of what the link takes (``deaths._recipient_narrowing``, by the
shared ``reads.recipient_check``), marked ``narrowed`` in the record. DEATH L32b went;
the five cards move by the narrowing's own reading.

Fix 4: a threshold of the card's own counters that its own step trigger counts up to
("Then if it has eight or more night counters on it") has one owner, the turns before
the first use (``ManaLink.delay``, read by the shared ``reads.own_counter_delay``),
marked ``delay`` in the record. MANA L7c went.

Fix 5: a condition every creature the target can be meets ("if it's a creature or if
{G}{W} was spent to cast this spell") is read per named type: a removal link that names
a creature (``DeathLink.creature``, by the shared ``reads.met_by_a_creature``) reads no
condition for it, the record marking it ``creature``. DEATH L13 went.

Fix 6: a target only some games hold ("target player who controls more lands than they
do", ``reads.target_some_games_hold``) is a condition of the game's on every instruction
of the ability (CR 603.3d: with no legal choice "the ability is simply removed from the
stack"): the record holds it (placed ``target``). MANA L7f went.

Fix 7: an ability an instruction hands out (a made token's) exists only once that
instruction happened, so its instructions wait on what that instruction waits on
(``terms._Builder._carry_granting_waits``), as its conditions are carried. MANA L7 keeps
one card: Canoptek Wraith's "Then search", which the text gives two readings of (held,
a question for the coordinator).

Fix 8: a clause phase parks as what each object's own coin does after a coin flip it
types with no outcome (phase's ``per_object_coin_flip_outcome``) is one side of that
coin, a half (``reads.parked_flip_outcome``; CR 705.1; the owner's ruling G56: "A coin
flip reads one half in every number"): the record holds the outcome and the removal
number weighs it, in place of the one condition value DEATH L16b read. DEATH L16b went.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import legacy
from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BOARDS, impact
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


def test_fix_1_if_x_is_n_or_more_is_the_x_paid():
    """ "Create X 1/1 white Soldier creature tokens. If X is 5 or more, destroy all
    other creatures." (Martial Coup; its ruling: "Martial Coup checks the number you
    chose for X"). The record holds the check on the destruction's own clause, marked
    as the X the caster pays; the removal link waits for an X of 5 and reads no
    condition."""
    assert "L8" not in {dep.flag for dep in legacy.DEATH}
    (tree,) = trees_for(test_card("Martial Coup"))
    rec = tm.terms(tree)[
        tm.TermsKey(tree.name, "ability", 0, ("sub_ability", "effect"))
    ]
    (cond,) = rec.conditions
    assert (cond.leaf, cond.placed, cond.read_as) == (
        "QuantityCheck[CostXPaid]",
        "clause",
        "x_needed",
    )
    (sweep,) = [
        k for k in card_leave_links(test_card("Martial Coup")) if k.verb == "DestroyAll"
    ]
    assert (sweep.x_needed, sweep.conditional, sweep.own_condition) == (5, False, False)


def test_fix_1_a_condition_no_fact_carries_stays_a_condition():
    """The view drops only a condition whose fact the link carries: read for a link
    that carries no such fact, Martial Coup's check is still a condition."""
    (tree,) = trees_for(test_card("Martial Coup"))
    key = tm.TermsKey(tree.name, "ability", 0, ("sub_ability", "effect"))
    found = tm._site(tree, tm.terms(tree), key)
    assert tm.conditional(found)
    assert not tm.conditional(tm.carried(found, {"x_needed"}))


def test_fix_2_a_check_of_the_target_is_its_narrowing():
    """ "Choose one — • Counter target spell if it's blue. • Destroy target permanent
    if it's blue." (Pyroblast). The record holds the check on the destruction's own
    clause, marked as what the target has to be; the removal link is narrowed to blue
    and reads no condition."""
    assert "L8b" not in {dep.flag for dep in legacy.DEATH}
    (tree,) = trees_for(test_card("Pyroblast"))
    rec = tm.terms(tree)[tm.TermsKey(tree.name, "ability", 1, ("effect",))]
    (cond,) = rec.conditions
    assert (cond.leaf, cond.placed, cond.read_as) == (
        "TargetMatchesFilter",
        "clause",
        "narrowed",
    )
    (destroy,) = [
        k for k in card_leave_links(test_card("Pyroblast")) if k.verb == "Destroy"
    ]
    assert destroy.narrowed == ("HasColor:Blue",)
    assert (destroy.conditional, destroy.own_condition) == (False, False)


def test_fix_4_a_threshold_of_its_own_counters_is_its_delay():
    """ "At the beginning of your upkeep, put a night counter on this artifact. Then
    if it has eight or more night counters on it, remove all of them and create eight
    colorless snow artifact tokens named Replicated Ring with "{T}: Add one mana of
    any color."" (Replicating Ring). The record holds the threshold on the tokens'
    clause, marked as the turns the upkeep trigger takes to reach it; the tokens'
    mana waits 8 upkeeps and reads no condition."""
    assert "L7c" not in {dep.flag for dep in legacy.MANA}
    (tree,) = trees_for(test_card("Replicating Ring"))
    key = tm.TermsKey(
        tree.name, "trigger", 0, ("execute", "sub_ability", "sub_ability", "effect")
    )
    (cond,) = tm.terms(tree)[key].conditions
    assert (cond.leaf, cond.placed, cond.read_as) == (
        "QuantityCheck[CountersOn]",
        "carried",
        "delay",
    )
    (rings,) = [
        k
        for k in card_mana_links(test_card("Replicating Ring"))
        if k.verb == "Replicated Ring"
    ]
    assert (rings.delay, rings.conditional, rings.own_condition) == (8, False, False)


def test_fix_5_a_condition_every_creature_meets_is_none_for_a_creature():
    """ "Destroy target nonland permanent if it's a creature or if {G}{W} was spent to
    cast this spell." (Mythos of Nethroi; its ruling: "Determine as the spell resolves
    whether the permanent is destroyed, either because it's a creature at that time or
    because {G}{W} was spent to cast the spell."). The record holds the "or" on the
    destruction's clause, marked as met by every creature it targets; the removal
    link, which names a creature, reads no condition. Read for a link that names no
    creature, it is still a condition."""
    assert "L13" not in {dep.flag for dep in legacy.DEATH}
    (tree,) = trees_for(test_card("Mythos of Nethroi"))
    key = tm.TermsKey(tree.name, "ability", 0, ("effect",))
    (cond,) = tm.terms(tree)[key].conditions
    assert (cond.placed, cond.read_as) == ("clause", "creature")
    found = tm._site(tree, tm.terms(tree), key)
    assert tm.conditional(found)
    assert not tm.conditional(tm.carried(found, {"creature"}))
    (destroy,) = card_leave_links(test_card("Mythos of Nethroi"))
    assert destroy.creature
    assert (destroy.conditional, destroy.own_condition) == (False, False)


def test_fix_6_a_target_only_some_games_hold_is_a_condition_of_each_instruction():
    """ "At the beginning of each player's upkeep, that player chooses target player
    who controls more lands than they do and is their opponent. The first player may
    search their library for a basic land card, put that card onto the battlefield,
    then shuffle." (Oath of Lieges; its ruling: "A player can't be targeted by this
    ability unless it's true"). Every instruction of the trigger holds the target as a
    condition of the game's; the search reads it."""
    assert "L7f" not in {dep.flag for dep in legacy.MANA}
    (tree,) = trees_for(test_card("Oath of Lieges"))
    held = [
        rec.conditions
        for key, rec in tm.terms(tree).items()
        if key.origin == "trigger" and rec.role == "instruction"
    ]
    assert held
    target = tm.Condition("target_or_event", "ControlsCount", "game", "target", "open")
    assert all(target in conditions for conditions in held)
    (search,) = card_mana_links(test_card("Oath of Lieges"))
    assert (search.conditional, search.own_condition) == (True, False)


def test_fix_7_a_made_tokens_ability_waits_on_what_made_it():
    """ "When you cast this spell, you may pay {C}. If you do, create a 1/1 colorless
    Eldrazi Scion creature token for each nontoken creature that died under your
    control this turn. Those tokens have "Sacrifice this token: Add {C}."" (Vile
    Redeemer). The tokens' mana instruction waits on the {C} paid, the record's own
    wait (no row turns it): the controller's payment of mana on a trigger, a
    condition of their own."""
    (tree,) = trees_for(test_card("Vile Redeemer"))
    key = tm.TermsKey(
        tree.name,
        "trigger",
        0,
        (
            "execute",
            "sub_ability",
            "sub_ability",
            "effect",
            "static_abilities",
            0,
            "modifications",
            0,
            "definition",
            "effect",
        ),
    )
    after = tm.terms(tree)[key].after
    assert after is not None
    assert (after.relation, after.waits_on, after.what, after.decider) == (
        "did",
        "payment",
        ("mana",),
        "you",
    )
    assert after.on == tm.TermsKey(tree.name, "trigger", 0, ("execute", "effect"))
    (scions,) = card_mana_links(test_card("Vile Redeemer"))
    assert (scions.conditional, scions.own_condition) == (True, True)
    # MANA L7, which held Canoptek Wraith, went with record fixes, part five,
    # fix 5: the record carries the wait to the search
    assert "L7" not in {dep.flag for dep in legacy.MANA}


@pytest.mark.parametrize("name", ["Goblin Assassin", "Rakdos, the Showstopper"])
def test_fix_8_a_parked_per_object_flip_is_one_side_of_each_coin(name):
    """ "Whenever this creature or another Goblin enters, each player flips a coin.
    Each player whose coin comes up tails sacrifices a creature of their choice."
    (Goblin Assassin; its ruling: "This coin flip has no winner or loser."); "When
    Rakdos enters, flip a coin for each creature that isn't a Demon, Devil, or Imp.
    Destroy each creature whose coin comes up tails." (Rakdos, the Showstopper). The
    parked clause is one side of each object's coin: the record holds that outcome,
    a half, the other side giving nothing (no outcome missing)."""
    assert "L16b" not in {dep.flag for dep in legacy.DEATH}
    (tree,) = trees_for(test_card(name))
    key = tm.TermsKey(tree.name, "trigger", 0, ("execute", "sub_ability", "effect"))
    (outcome,) = tm.terms(tree)[key].outcome
    assert (outcome.kind, outcome.share, outcome.arms, outcome.missing) == (
        "flip",
        0.5,
        2,
        (),
    )
    (link,) = card_leave_links(test_card(name))
    assert not link.conditional


#: Main's reading (the one condition value, 0.70, on the parked clause) on each board,
#: theirs and yours, from the proof kit's baseline of main 12e6b0d5 (``pool.json``):
#: the number's own values. The hand value is that reading with the flip's half in
#: place of the condition value: x 0.5 / 0.70 (G56), every other piece unchanged.
_MAIN_L16B = {
    ("Goblin Assassin", "limited"): (0.365125, 0.520863),
    ("Goblin Assassin", "brawl"): (
        0.1792,  # repinned: hold's level (slice H)
        0.358,  # repinned: hold's level (slice H)
    ),  # repinned: Brawl length 8.225 (slice L)
    ("Goblin Assassin", "commander"): (
        0.7202,
        0.4077,
    ),  # repinned: hold's level (slice H)
    ("Rakdos, the Showstopper", "limited"): (
        1.189410,
        0.476004,  # repinned: .5352 of .889394, a full sweep's share of yours
    ),
    ("Rakdos, the Showstopper", "brawl"): (
        0.659,  # repinned: hold's level (slice H)
        0.5713,  # repinned: hold's level (slice H)
    ),  # repinned: Brawl length 8.225 (slice L)
    ("Rakdos, the Showstopper", "commander"): (
        3.018,
        0.9953,
    ),  # repinned: hold's level (slice H)
}


@pytest.mark.parametrize(("name", "board"), sorted(_MAIN_L16B))
def test_fix_8_the_flip_reads_a_half_in_place_of_the_condition_value(name, board):
    """Each side's number is main's x 0.5 / 0.70: Rakdos's sweep on Commander, theirs
    4.7886 x 0.5 / 0.70 = 3.4204; Goblin Assassin's edict, theirs 1.0632 x 0.5 / 0.70
    = 0.7594."""
    theirs, yours = _MAIN_L16B[(name, board)]
    card = test_card(name)
    for side, before in (("theirs", theirs), ("yours", yours)):
        hand = before * 0.5 / 0.70
        got = impact(card, BOARDS[board], side)[0]
        assert hand - 0.002 < got < hand + 0.002, (side, got, hand)


@pytest.mark.parametrize(
    ("name", "token"),
    [
        ("Gift of Fangs", "Non:Vampire"),
        ("Clutch of Undeath", "Non:Zombie"),
        ("Nyx Infusion", "Non:Enchantment"),
        ("Phyrexian Boon", "NotColor:Black"),
        ("Serra's Boon", "NotColor:White"),
    ],
)
def test_g91_a_statics_check_of_its_creature_is_its_narrowing(name, token):
    """ "Enchanted creature gets +2/+2 as long as it's a Vampire. Otherwise, it gets
    -2/-2." (Gift of Fangs; Clutch of Undeath's Zombie, Nyx Infusion's enchantment,
    Phyrexian Boon's black, Serra's Boon's white). The -2/-2's condition is marked as
    what the creature it takes has to be, and the link is narrowed to a creature that
    is not that kind, with no condition (G91: the controller picks what the Aura goes
    on)."""
    assert "L32b" not in {dep.flag for dep in legacy.DEATH}
    (tree,) = trees_for(test_card(name))
    marked = [
        c
        for rec in tm.terms(tree).values()
        for c in rec.conditions
        if c.leaf == "Not(RecipientMatchesFilter)"
    ]
    assert [c.read_as for c in marked] == ["narrowed"]
    (shrink,) = card_leave_links(test_card(name))
    assert shrink.narrowed == (token,)
    assert (shrink.conditional, shrink.own_condition) == (False, False)


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Opposing creatures, by hand: main's reading (no narrowing, no condition;
        # the proof kit's baseline of main 12e6b0d5) times the board's measured share
        # for the kind the narrowing names, a timed kill's basis
        # (``Board.narrowing_basis``): an opposing non-Vampire's presence, 0.9887 on
        # limited; a non-Zombie's measured figure, 0.908; a non-enchantment
        # creature's presence, 0.9892; on Commander the three opponents' boards
        # together, about 1; a non-black creature's figure, 1.0
        ("Gift of Fangs", "limited", 0.5980 * 0.9887),
        ("Gift of Fangs", "commander", 0.6314),  # repinned: hold's level (slice H)
        ("Clutch of Undeath", "limited", 0.5568 * 0.908),
        (
            "Clutch of Undeath",
            "brawl",
            0.380896,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        ("Nyx Infusion", "limited", 0.5471 * 0.9892),
        ("Phyrexian Boon", "commander", 0.5355),  # repinned: hold's level (slice H)
    ],
)
def test_g91_theirs_is_main_times_the_measured_share(name, board, hand):
    got = impact(test_card(name), BOARDS[board], "theirs")[0]
    assert hand - 0.002 < got < hand + 0.002


@pytest.mark.parametrize(
    ("name", "want"),
    [
        ("Gift of Fangs", 0.5656),
        ("Phyrexian Boon", 0.4287),
        ("Serra's Boon", 0.2915),
    ],  # repinned: hold's level (slice H)
)
def test_g91_your_side_reads_the_stated_share(name, want):
    """Your own creatures: the narrowing's stated share of them (``Board.names``:
    0.95 for a creature type, 0.78 for a colour) read through the number's own timed
    take on your side; the values are the number's own (Commander), each below main's
    (Gift of Fangs 0.6118, Phyrexian Boon 0.5971, Serra's Boon 0.4209)."""
    got = impact(test_card(name), BOARDS["commander"], "yours")[0]
    assert want - 0.002 < got < want + 0.002
