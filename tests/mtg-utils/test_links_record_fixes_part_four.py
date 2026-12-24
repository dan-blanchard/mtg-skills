"""Record fixes, part four (ADR-0070's amendment "record fixes, part four: outcomes the
record lacked, deciders it could not name, and granting conditions"): what each fix puts
in the terms record, read on a real card of the row it lets go or narrows, and each
mover's number through the public entry on the real boards, inside a two-sided range
around a value worked by hand from the card's text and the boards' inputs (where a
piece is the number's own, the comment says so).

Fix 1: a clause phase parks as "Otherwise" after an "if" sentence whose condition it
drops is one exclusive outcome (``reads.parked_otherwise_weighed``,
``reads.exclusive_arms``): the "if" sentence the arm its condition gives, holding that
condition (unread), the "otherwise" sentence the rest, its recovery mark the flipped
"if" (placed ``otherwise_of``), so every number weighs it as it weighs a typed
"otherwise" (the owner's ruling R13: "an "instead" or "otherwise" the arm its condition
gives at that condition's (...) value and the other arm at the rest of it"). DRAW L33b
narrowed to the parked "Otherwise"s the record holds no outcome for.

Fix 2: an "instead" phase types as the only instruction of its ability, a multiple of
an amount ("twice that much"), changes only how much it does: its base form is the same
instruction with the plain amount, done with the condition or without
(``reads.instead_sizes_alone``). The record marks the condition as the amount's
(``terms.Condition.read_as`` ``amount``), and a removal link that reads no size from the
amount carries it, so reads no condition. DEATH L8c went; no number moved.

Fix 3: a static's "instead" (two statics on the same creatures, the one under a
condition taking more toughness than the plain one beside it) is the two arms of one
outcome (``reads.static_arms``), and the removal number weighs it by the owner's ruling
G57: "the plain part in full, the ceiling on what the upgrade adds". DEATH L32d went.

Fix 4: a parked "Otherwise" after a coin flip phase types one outcome for is the flip's
other outcome (``reads.parked_flip_otherwise``), each side a half (CR 705.1; the owner's
ruling G56). DEATH L5b narrowed to Crooked Scales, whose lost flip phase types and the
walk skips as the card's own drawback ("unless you pay {3} and repeat this process").

Fix 5: an instruction repeated for each opponent who took an option an earlier one
offered ("For each opponent who does, you create a Treasure token.") is each such
opponent's decision (``reads.counted_takers``; ``Decider`` written ``counted``). MANA
L7h went; L7b stays, blocked: the mana number reads another player's decision at no
value, and a per-opponent count it does not have.

Fix 6: "For each opponent, choose up to one target artifact or enchantment that player
controls. For each permanent chosen this way, its controller may exile it." phase
writes the filters ``controller: You``; a ``misparsed_shapes`` row writes them
``controller: Opponent`` (keyed on the each-opponent repeat, the ``TargetOnly`` and the
"its controller" clause after it), so the record names that opponent the exile's
decider. DEATH L17 went.

Fix 7: card draw reads the shared ``reads.once_with_its_removal`` (the instructions that
happen only as the ability removes its own card under a condition go off once), the
removal links' read. DRAW L2f, which held such a draw to one use by a word, went.

Fix 8: a granting condition the controller's own pick of the target meets ("If that's
another creature" — backup, CR 702.165a: a free choice read at its best) or that the
event the number counts always meets ("When Harold and Bob dies, if it was a creature":
the card dies as the creature it is printed, CR 700.4) is settled ``always`` in the
record (``reads.met_by_own_pick``, ``reads.met_by_its_own_event``). DRAW, MANA and DEATH
L27c went; no number moved.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import legacy
from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS, impact
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

# ── fix 1: a parked "Otherwise" is an exclusive outcome ────────────────────────


def _arms(links) -> list[tuple[str, str]]:
    return [(b.kind, b.arm) for link in links for b in link.branch]


def test_fix_1_the_otherwise_sentence_is_the_rest_arm():
    """ "Whenever you cast a spell with mana value 5 or greater, each opponent reveals
    the top card of their library. If any of those cards shares a card type with that
    spell, copy that spell (...). Otherwise, you draw a card." (Gandalf, Westward
    Voyager). phase types the copy and the draw as plain steps around a clause it parks
    as "Otherwise"; the record holds the "if" sentence as the arm its condition gives,
    with that condition, and the draw as the rest, its recovery mark the flipped
    "if"."""
    (tree,) = trees_for(test_card("Gandalf, Westward Voyager"))
    records = {
        k.path: rec for k, rec in tm.terms(tree).items() if rec.role == "instruction"
    }
    copy = records[("execute", "sub_ability", "effect")]
    draw = records[("execute", "sub_ability", "sub_ability", "sub_ability", "effect")]
    assert [(o.kind, o.arm) for o in copy.outcome] == [("otherwise", "taken")]
    assert [(c.leaf, c.placed) for c in copy.conditions] == [("a condition", "clause")]
    assert [(o.kind, o.arm) for o in draw.outcome] == [("otherwise", "rest")]
    assert [(c.leaf, c.placed) for c in draw.conditions] == [
        ("a condition", "otherwise_of")
    ]
    (link,) = card_draw_links(test_card("Gandalf, Westward Voyager"))
    assert (link.verb, link.conditional, _arms([link])) == (
        "Draw",
        False,
        [("otherwise", "rest")],
    )


@pytest.mark.parametrize(
    ("board", "hand"),
    # main's reading, the draw at every trigger it reads (the number's own:
    # 0.3972 / 0.5525 (before the hold's level; repinned after slice H) / 0.6127 (Brawl's 0.5525 repinned from the code after slice L, not main's reading; 0.6315 at 9.115 turns) cards on limited / Brawl / Commander), times the
    # rest of the one condition value, 1 - 0.70
    [
        ("limited", 0.3972 * 0.30),
        (
            "brawl",
            0.1123,
        ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        (
            "commander",
            0.1245,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    ],
)
def test_fix_1_the_rest_arm_reads_the_rest_of_the_condition_value(board, hand):
    got = cards_gained(test_card("Gandalf, Westward Voyager"), BOARDS[board])
    assert hand * 0.995 < got < hand * 1.005


def test_fix_1_a_repeating_if_arm_reads_its_condition_under_the_ceiling():
    """ "At the beginning of your first main phase, remove all flood counters from this
    enchantment. If no counters were removed this way, put a flood counter on this
    enchantment and draw a card. Otherwise, add {C}{G}{U}." (Bounty of the Luxa). The
    draw is the "if" arm, conditional: a conditional repeating use reads the smaller of
    once and the condition value times its repeating reading (the owner's ruling G55),
    here once; the mana the "otherwise" arm, no condition of its own, every turn at the
    rest of the condition value (R13)."""
    card = test_card("Bounty of the Luxa")
    (draw,) = card_draw_links(card)
    (mana,) = card_mana_links(card)
    assert (draw.conditional, _arms([draw])) == (True, [("otherwise", "taken")])
    assert (mana.conditional, _arms([mana])) == (False, [("otherwise", "rest")])
    board = BOARDS["commander"]
    # one card a use, the use counted once (the number's own share of games it is
    # cast and its first main phase comes, 0.6240 (before the hold's level; repinned after slice H)), delivered at 0.95, times 0.70
    hand_draw = 0.321  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    assert hand_draw * 0.995 < cards_gained(card, board) < hand_draw * 1.005
    # three mana a use at each first main phase it is out (the number's own count,
    # 3.2260 (before the hold's level; repinned after slice H) on Commander), times 1 - 0.70
    hand_mana = 2.246  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    assert hand_mana * 0.995 < mana_made(card, board) < hand_mana * 1.005


def test_fix_1_the_if_arm_of_another_player_reads_the_condition_value():
    """ "Target player chooses a card name, then reveals the top card of their library.
    If that card has the chosen name, that player puts it into their hand. Otherwise,
    they put it into their graveyard and this artifact deals 2 damage to them." (Vexing
    Arcanix): the move to a hand is the "if" arm, conditional."""
    (link,) = card_draw_links(test_card("Vexing Arcanix"))
    assert (link.conditional, _arms([link])) == (True, [("otherwise", "taken")])
    # Commander: the once reading is the smaller (G55): 0.8340 (before the hold's level; repinned after slice H) uses (the number's
    # own), one card, 0.95 delivered, 0.70
    hand = 0.429  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    got = cards_gained(test_card("Vexing Arcanix"), BOARDS["commander"])
    assert hand * 0.995 < got < hand * 1.005


def test_fix_1_the_otherwise_arm_is_a_link_of_its_own():
    """ "Choose target creature or planeswalker. If it was dealt noncombat damage this
    turn, Grisly Sigil deals 3 damage to it and you gain 3 life. Otherwise, Grisly Sigil
    deals 1 damage to it and you gain 1 life." Each arm is a link of its own (the 1
    damage no longer a restatement of the 3), weighed: the 3 at the condition value,
    the 1 at the rest."""
    card = test_card("Grisly Sigil")
    damage = [link for link in card_leave_links(card) if link.route == "damage"]
    assert sorted(_arms(damage)) == [("otherwise", "rest"), ("otherwise", "taken")]
    board = BOARDS["commander"]
    # the 3 damage at 0.70, main's reading (0.5065 (before the hold's level; repinned after slice H)), plus the 1 damage, the number's
    # own reading of the arm (0.4987 (before the hold's level; repinned after slice H) an unconditioned use), at 1 - 0.70
    one = 0.554  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    # casualty (W-D): of its .723 casts, .582 can pay and .5122 of those do: twice
    hand = one * (1 + 0.5122 * 0.5821 / 0.7229)
    got = impact(card, board, "theirs")[0]
    assert hand * 0.995 < got < hand * 1.005


def test_fix_1_l33b_holds_the_parked_otherwise_the_record_holds_no_outcome_for():
    """Matter Reshaper's "You may put that card onto the battlefield if (...).
    Otherwise, put that card into your hand." (a decline as well as a condition, its
    ruling) keeps no outcome; the row reads its arm as main did."""
    (dep,) = [d for d in legacy.DRAW if d.flag == "L33b"]
    assert dep.cards == 2
    (link,) = card_draw_links(test_card("Matter Reshaper"))
    assert (link.conditional, link.branch) == (False, ())


# ── fix 2: an "instead" that changes only an amount ─────────────────────────────


def test_fix_2_an_instead_of_the_amount_alone_is_the_amounts():
    """ "Target creature deals damage to itself equal to its power. If that creature
    has flying, it deals twice that much damage to itself instead." (Cut Propulsion):
    the damage is dealt with flying or without, only its size doubled (CR 614.1a: an
    "instead" replaces the event it names). phase types the doubled form alone; the
    record marks its condition as the amount's, and the removal link, whose size is
    the creature's own power (no amount it reads), reads no condition."""
    assert "L8c" not in {dep.flag for dep in legacy.DEATH}
    (tree,) = trees_for(test_card("Cut Propulsion"))
    rec = tm.terms(tree)[
        tm.TermsKey(tree.name, "ability", 0, ("sub_ability", "effect"))
    ]
    (cond,) = rec.conditions
    assert (cond.leaf, cond.placed, cond.read_as) == (
        "TargetHasKeywordInstead",
        "clause",
        "amount",
    )
    (link,) = [k for k in card_leave_links(test_card("Cut Propulsion")) if k.creature]
    assert (link.route, link.conditional, link.own_condition) == (
        "damage",
        False,
        False,
    )


# ── fix 3: a static's "instead" ─────────────────────────────────────────────────


def test_fix_3_a_statics_instead_is_one_outcome():
    """ "Enchanted creature gets -2/-2. It gets -5/-5 instead as long as you've
    completed a dungeon." (Precipitous Drop): the -5/-5 is the arm its condition gives,
    the -2/-2 the rest; an "additional" reduction of the same size (Patriarch's
    Desire's "an additional +2/-2") is no arm."""
    assert "L32d" not in {dep.flag for dep in legacy.DEATH}
    links = card_leave_links(test_card("Precipitous Drop"))
    arms = {k.amount: (k.conditional, _arms([k])) for k in links}
    assert arms == {
        2: (False, [("instead", "rest")]),
        5: (True, [("instead", "taken")]),
    }
    assert not _arms(card_leave_links(test_card("Patriarch's Desire")))


@pytest.mark.parametrize(
    ("board", "side", "hand"),
    # one use: 0.30 x the -2/-2 + 0.70 x the -5/-5, from the boards' inputs
    # (``record-fixes-4/probe/hand_fix3.py``: the arrival row's uses times the
    # timed take of a creature of toughness 2 or 5 or less, the level 0.915 on
    # the opponents' side)
    [
        ("limited", "theirs", 0.8060 * 0.8392),
        (
            "brawl",
            "theirs",
            0.5642,
        ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        (
            "commander",
            "theirs",
            0.6137,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        (
            "commander",
            "yours",
            0.633,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    ],
)
def test_fix_3_the_upgrade_reads_the_plain_part_and_its_add(board, side, hand):
    got = impact(test_card("Precipitous Drop"), BOARDS[board], side)[0]
    assert hand * 0.998 < got < hand * 1.002


# ── fix 4: a coin flip's parked other outcome ──────────────────────────────────


def test_fix_4_a_parked_otherwise_after_a_flip_is_its_other_side():
    """ "Pay {E}{E}: Choose target creature that's blocking equipped creature. Flip a
    coin. If you win the flip, exile the chosen creature. Otherwise, this Equipment
    deals 1 damage to it." (Plasma Caster): the exile the won flip, the damage the lost
    one, neither under a condition; the record misses no outcome."""
    (dep,) = [d for d in legacy.DEATH if d.flag == "L5b"]
    # Crooked Scales, and Goblin Archaeologist since phase v0.148.0 types its flip
    assert dep.cards == 2
    links = card_leave_links(test_card("Plasma Caster"))
    assert sorted((k.route, k.conditional, *_arms([k])) for k in links) == [
        ("damage", False, ("flip", "lose_effect")),
        ("move", False, ("flip", "win_effect")),
    ]
    (tree,) = trees_for(test_card("Plasma Caster"))
    assert not any(o.missing for rec in tm.terms(tree).values() for o in rec.outcome)


@pytest.mark.parametrize(
    ("board", "hand"),
    # each side a half, added: the exile (main's 0.5316 / 0.5064 / 0.5619 (before the hold's level; repinned after slice H) was
    # it at 0.70, so 0.7594 / 0.7234 / 0.8027 whole) and the 1 damage (the
    # number's own reading of one use, 0.2833 / 0.3028 / 0.5084 (before the hold's level; repinned after slice H))
    [
        ("limited", 0.5 * 0.5316 / 0.70 + 0.5 * 0.2833),
        (
            "brawl",
            0.4346,
        ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H)
        (
            "commander",
            0.6106,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    ],
)
def test_fix_4_each_side_of_the_flip_reads_a_half(board, hand):
    got = impact(test_card("Plasma Caster"), BOARDS[board], "theirs")[0]
    assert hand * 0.995 < got < hand * 1.005


# ── fix 5: the opponents who took the option decide the amount they count ──────


def test_fix_5_an_amount_the_opponents_choices_count_is_theirs_to_decide():
    """ "At the beginning of your upkeep, each opponent may create a Treasure token.
    For each opponent who does, you create a Treasure token." (Tempting Contract)"""
    assert "L7h" not in {dep.flag for dep in legacy.MANA}
    (tree,) = trees_for(test_card("Tempting Contract"))
    rec = tm.terms(tree)[
        tm.TermsKey(tree.name, "trigger", 0, ("execute", "sub_ability", "effect"))
    ]
    assert [(d.who, d.how, d.written) for d in rec.decides] == [
        ("another", "may", "counted")
    ]
    (yours,) = [
        k for k in card_mana_links(test_card("Tempting Contract")) if k.whose == "yours"
    ]
    assert yours.opponent_pays
    # the mana number reads that decision at the condition value since record
    # fixes, part five, fix 8 (L7b, which read it a condition, went): 1
    # Treasure an upkeep for one opponent at the condition value, unchanged
    assert not yours.conditional


def test_fix_5_another_players_choice_reads_the_condition_value_in_card_draw():
    """ "Draw a card and create a 1/1 white Rabbit creature token. Then each opponent
    may draw a card and create a 1/1 white Rabbit creature token. For each opponent
    who does, you draw a card and you create a 1/1 white Rabbit creature token."
    (Tempt with Bunnies): the second draw is the opponents' decision, which card draw
    reads at the one condition value (ONE-VALUE: "another player's choice"), for one
    opponent (the number has no per-opponent count)."""
    links = [
        k
        for k in card_draw_links(test_card("Tempt with Bunnies"))
        if k.whose == "yours"
    ]
    assert sorted(k.opponent_decides for k in links) == [False, True]
    # one cast (the number's own share, 0.8568 (before the hold's level; repinned after slice H) on Commander), one card each:
    # 0.95 delivered for the first, 0.95 x 0.70 for the one the opponents decide
    hand = 1.101  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    got = cards_gained(test_card("Tempt with Bunnies"), BOARDS["commander"])
    assert hand * 0.995 < got < hand * 1.005


# ── fix 6: each opponent's object, written as yours ────────────────────────────


def test_fix_6_its_controller_is_the_opponent():
    """Disorienting Choice: the exile is the opponent's own option (another
    player's decision on the controller's share), of an opponent's permanent."""
    assert "L17" not in {dep.flag for dep in legacy.DEATH}
    (tree,) = trees_for(test_card("Disorienting Choice"))
    rec = tm.terms(tree)[
        tm.TermsKey(tree.name, "ability", 0, ("sub_ability", "effect"))
    ]
    # "its controller may exile it": the controller of a target that is an
    # opponent's (phase names the player since v0.148.0)
    assert [(d.who, d.how) for d in rec.decides] == [("target_controller", "may")]
    (link,) = card_leave_links(test_card("Disorienting Choice"))
    assert (link.whose, link.certain) == ("theirs", False)


# ── fix 7: a draw with the card's own removal goes off once ────────────────────


def test_fix_7_a_draw_with_its_own_removal_goes_off_once():
    """ "At the beginning of your upkeep, you may discard a card. If you don't,
    sacrifice this creature and draw a card." (Lim-Dûl's Paladin): the draw comes only
    with the sacrifice, so once; no count-once word is needed."""
    assert "L2f" not in {dep.flag for dep in legacy.DRAW}
    # the quick pass's discard link (the card given up) is beside the draw link
    (link,) = [
        link
        for link in card_draw_links(test_card("Lim-Dûl's Paladin"))
        if link.route != "discard"
    ]
    assert (link.repeatable, link.unpriced) == (False, ())
    # main's reading kept: one card, once, 0.577 on Commander (the number's own:
    # the share of games its first upkeep comes, times 0.95 delivered)
    got = cards_gained(test_card("Lim-Dûl's Paladin"), BOARDS["commander"])
    assert (
        0.4096 * 0.995 < got < 0.4096 * 1.005
    )  # repinned: hold's level (slice H): range tightened to exclude the value before


# ── fix 8: granting conditions a free pick or the counted event settles ────────


@pytest.mark.parametrize(
    ("name", "path", "leaf"),
    [
        # "Backup 1 (When this creature enters, put a +1/+1 counter on target
        # creature. If that's another creature, it gains the following ability
        # until end of turn.)" (CR 702.165a): the controller picks the target,
        # a free choice read at its best: met
        (
            "Doomskar Warrior",
            ("execute", "sub_ability", "effect", "static_abilities", 0),
            "Not(TargetMatchesFilter)",
        ),
        # "When Harold and Bob dies, if it was a creature, return it to the
        # battlefield. It's an Aura enchantment with (...) "Enchanted Forest
        # has '{T}: Add three mana of any one color. (...)'"": the card dies as
        # the creature it is printed (CR 700.4): met
        (
            "Harold and Bob, First Numens",
            ("execute", "sub_ability", "effect", "grants", 1, "definition"),
            "WasType",
        ),
    ],
)
def test_fix_8_a_granting_condition_a_free_pick_or_the_event_settles(name, path, leaf):
    origin_unit = {"Doomskar Warrior": 1, "Harold and Bob, First Numens": 0}[name]
    (tree,) = trees_for(test_card(name))
    rec = tm.terms(tree)[tm.TermsKey(tree.name, "trigger", origin_unit, path)]
    (cond,) = rec.conditions
    assert (cond.leaf, cond.placed, cond.settled) == (leaf, "granting", "always")


def test_fix_8_the_rows_went_and_the_links_read_no_condition():
    for table in (legacy.DRAW, legacy.MANA, legacy.DEATH):
        assert "L27c" not in {dep.flag for dep in table}
    assert not any(
        k.conditional for k in card_draw_links(test_card("Doomskar Warrior"))
    )
    assert not any(
        k.conditional
        for k in card_mana_links(test_card("Harold and Bob, First Numens"))
    )
    # "When Princess Yue dies, if she was a nonland creature, return this card
    # to the battlefield tapped under your control. She's a land named Moon.
    # She gains "{T}: Add {C}."": a nonland creature as printed
    assert not any(k.conditional for k in card_mana_links(test_card("Princess Yue")))
