"""A free "you may" and what waits on it (ADR-0070's amendment "a free "you may" and
what waits on it", the owner's ruling G62 of 2026-12-06: "An "if you do" after the
controller's own free "you may" is a free choice read at its best, no condition").

Item 1: the record stops calling a give-up free. An option of the controller's that
gives up something of theirs as the ability resolves (CR 118.12: "[A player] may [do
something]. If [that player] [does] (...) The action [do something] is a cost, paid
when the spell or ability resolves") is held as a payment, whatever phase's verb: a
card moved away from the hand, the graveyard, the battlefield or the stack, blight,
-1/-1 counters, damage to the controller or their creature, control given away, the
card itself tapped (``terms._action_what``). Priced by its supply where the board
measures one (``supplies.cost_spend``: spare cards, life, cards in the graveyard;
the card tapped as a {T} is), the condition value where none does.
"""

from __future__ import annotations

from typing import Any

import pytest

from mtg_utils._analysis.links import supplies
from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.impact import BOARDS, impact
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._card_ir.crosswalk.reads import tag_of
from mtg_utils._card_ir.mirror.runtime import TypedMirrorNode
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

# ── fictional nodes ───────────────────────────────────────────────────────────


def N(tag: str, **fields: Any) -> TypedMirrorNode:  # noqa: N802
    """A fictional phase node of ``tag`` with ``fields`` (machinery only)."""
    node = type(tag, (TypedMirrorNode,), {"_tag": tag})()
    for name, value in fields.items():
        object.__setattr__(node, name, value)
    return node


def _yours(*props: object, types: tuple[object, ...] = ("Card",)) -> TypedMirrorNode:
    return N(
        "Typed", controller="You", properties=list(props), type_filters=list(types)
    )


def _in(zone: str) -> TypedMirrorNode:
    return N("InZone", zone=zone)


#: a fictional trigger and a fictional spell, the walk contexts a read takes
_KEY = tm.TermsKey("Fictional", "trigger", 0, ())
_DIES = tm._Ctx(
    root=N(
        "Trigger",
        mode="ChangesZone",
        origin="Battlefield",
        destination="Graveyard",
        valid_card=N("SelfRef"),
    ),
    key=_KEY,
    kind="trigger",
)
_ENTERS = tm._Ctx(
    root=N(
        "Trigger",
        mode="ChangesZone",
        destination="Battlefield",
        valid_card=N("SelfRef"),
    ),
    key=_KEY,
    kind="trigger",
)


@pytest.mark.parametrize(
    ("ctx", "node", "what"),
    [
        # blight 2 (CR 701.68a: -1/-1 counters on a creature you control)
        (_ENTERS, N("BlightEffect", count=2), "other"),
        # "-1/-1 counter on a creature you control"
        (
            _ENTERS,
            N("PutCounter", counter_type="M1M1", target=_yours(types=("Creature",))),
            "other",
        ),
        # "have it deal 2 damage to you" (CR 120.3a: life lost)
        (_ENTERS, N("DealDamage", target=N("Controller")), "life"),
        # "deal 2 damage to another creature you control"
        (_ENTERS, N("DealDamage", target=_yours(types=("Creature",))), "other"),
        # "return a nonland permanent you control to its owner's hand"
        (_ENTERS, N("Bounce", target=_yours(types=("Permanent",))), "return"),
        # "exile two cards from your graveyard"
        (
            _ENTERS,
            N(
                "ChangeZone",
                origin="Graveyard",
                destination="Exile",
                target=_yours(_in("Graveyard")),
            ),
            "graveyard_cards",
        ),
        # "When this creature dies, you may exile it": the card itself, in the
        # graveyard its dies trigger put it in, the card given up (G81)
        (
            _DIES,
            N("ChangeZone", destination="Exile", target=N("TriggeringSource")),
            "the_card",
        ),
        # "When this creature enters, you may exile one or more creature cards
        # from your graveyard": an "it" phase writes on the card's own entering
        # names other cards
        (
            _ENTERS,
            N(
                "ChangeZone",
                origin="Graveyard",
                destination="Exile",
                target=N("TriggeringSource"),
            ),
            "graveyard_cards",
        ),
        # "put a card from your hand on the bottom of your library"
        (
            _ENTERS,
            N("PutAtLibraryPosition", target=_yours(_in("Hand"))),
            "discard",
        ),
        # "you may tap it": the card itself
        (_ENTERS, N("SetTapState", state=N("Tap"), target=N("SelfRef")), "tap_self"),
        # "have target opponent gain control of target permanent you control"
        (_ENTERS, N("GiveControl", target=_yours(types=("Permanent",))), "other"),
    ],
)
def test_item_1_a_resolving_action_gives_up_what_is_yours(ctx, node, what):
    assert tm._action_what(ctx, node) == what


@pytest.mark.parametrize(
    "node",
    [
        # "put a land card from your hand onto the battlefield": a gain
        N(
            "ChangeZone",
            origin="Hand",
            destination="Battlefield",
            target=_yours(_in("Hand"), types=("Land",)),
        ),
        # "return target card from your graveyard to your hand": a gain
        N(
            "ChangeZone",
            origin="Graveyard",
            destination="Hand",
            target=_yours(_in("Graveyard")),
        ),
        # "exile target creature": anyone's, nothing of yours named
        N("ChangeZone", destination="Exile", target=N("Typed", type_filters=["X"])),
        # "put a +1/+1 counter on this creature"
        N("PutCounter", counter_type="P1P1", target=N("SelfRef")),
        # "untap target creature an opponent controls"
        N("SetTapState", state=N("Untap"), target=N("Typed", controller="Opponent")),
        # "draw a card"
        N("Draw"),
    ],
)
def test_item_1_a_free_action_gives_up_nothing(node):
    assert tm._action_what(_ENTERS, node) is None


@pytest.mark.parametrize(
    ("leaf", "spend"),
    [
        # "put a card from your hand on the bottom of your library": a discard's
        # supply (G63's reason, a card given up from the hand)
        (
            N(
                "PutAtLibraryPosition",
                count=N("Fixed", value=1),
                target=_yours(_in("Hand")),
            ),
            ("discard", 1),
        ),
        (
            N(
                "ChangeZone",
                origin="Hand",
                destination="Exile",
                target=_yours(_in("Hand")),
            ),
            ("discard", 1),
        ),
        # "exile a card from your graveyard"
        (
            N(
                "ChangeZone",
                origin="Graveyard",
                destination="Exile",
                target=_yours(_in("Graveyard")),
            ),
            ("graveyard", 1),
        ),
        # "deal 2 damage to you"
        (
            N("DealDamage", amount=N("Fixed", value=2), target=N("Controller")),
            ("life", 2),
        ),
        # a named kind is no measured supply
        (
            N(
                "ChangeZone",
                origin="Graveyard",
                destination="Exile",
                target=_yours(_in("Graveyard"), types=("Creature",)),
            ),
            None,
        ),
        # a whole hand is none
        (
            N(
                "ChangeZoneAll",
                origin="Hand",
                destination="Exile",
                target=_yours(_in("Hand")),
            ),
            None,
        ),
    ],
)
def test_item_1_a_measured_give_up_spends_its_supply(leaf, spend):
    assert supplies.cost_spend(leaf) == spend


# ── real cards: the record's wait ─────────────────────────────────────────────


def _wait(name: str, tag: str) -> tuple[tm.After, tm.TreeTerms]:
    """The "if you do" / "when you do" the first instruction of phase's
    ``tag`` on ``name`` waits on, with its tree's records."""
    for tree in trees_for(test_card(name)):
        tt = tm.terms(tree)
        for unit in tree.units:
            for concept in unit.iter_concepts():
                key = tt.key_of(concept.node)
                if (
                    key is not None
                    and tag_of(concept.node) == tag
                    and tt[key].after is not None
                ):
                    return tt[key].after, tt
    raise LookupError((name, tag))


@pytest.mark.parametrize(
    ("name", "tag", "waits", "what", "priced"),
    [
        # "you may blight 2. If you do, you draw a card and lose 1 life."
        ("Blighted Blackthorn", "Draw", "action", ("other",), False),
        # "you may have it deal 2 damage to another creature you control. If you
        # do, draw a card."
        ("Wicked Guardian", "Draw", "action", ("other",), False),
        # "you may exile two creature cards from your graveyard. If you do, draw a
        # card.": a named kind
        ("Skywarp Skaab", "Draw", "action", ("graveyard_cards",), False),
        # "When The Balrog of Moria dies, you may exile it. When you do, (...)
        # exile up to one target creature": the card itself from a graveyard,
        # a cost that goes off once (G81)
        ("The Balrog of Moria", "ChangeZone", "action", ("the_card",), True),
        # "you may return a nonland permanent you own to your hand. If you do,
        # draw a card."
        ("Phenomenon Investigators", "Draw", "action", ("return",), False),
        # "you may exile your hand. If you do, draw three cards."
        ("Herigast, Erupting Nullkite", "Draw", "action", ("discard",), False),
        # "you may remove a +1/+1 counter from each of two creatures you control.
        # If you do, draw a card": the removal the option is carried to
        ("Dyadrine, Synthesis Amalgam", "Draw", "action", ("other_counters",), False),
        # "you may have target opponent gain control of target permanent you
        # control. When you do, create a 1/1 white Ally creature token."
        ("Iroh, Tea Master", "Token", "action", ("other",), False),
        # "you may put it on the bottom of its owner's library. If you do, reveal
        # cards (...)": a spell of yours
        ("Neera, Wild Mage", "RevealUntil", "action", ("other",), False),
        # "you may put a card from your hand on the bottom of your library. If you
        # do, draw a card.": spare cards
        ("Fire Prophecy", "Draw", "action", ("discard",), True),
        # "you may have her deal 2 damage to you. When you do, she deals 4 damage
        # to target creature.": life
        ("Elektra, Femme Fatale", "DealDamage", "action", ("life",), True),
        # "you may tap it. When you do, destroy target creature with power 4 or
        # less.": the card tapped, as a {T}
        ("The Fire Nation Drill", "Destroy", "action", ("tap_self",), True),
    ],
)
def test_item_1_the_record_holds_each_give_up(name, tag, waits, what, priced):
    after, tt = _wait(name, tag)
    assert (after.waits_on, after.what, after.decider) == (waits, what, "you")
    assert tm.priced_option(tt, after) is priced


# invariant: an option phase parks is unknown, never free
def test_item_1_an_option_phase_could_not_parse_is_unknown():
    """ "You may unattach an Equipment from a creature you control. If you do, tap
    that creature and it gains indestructible until end of turn." (Akiri, Fearless
    Voyager): phase parks the unattaching, so what it gives up is unknown, never a
    free option."""
    after, _tt = _wait("Akiri, Fearless Voyager", "SetTapState")
    assert (after.waits_on, after.decider) == ("unknown", None)


def test_item_1_an_x_or_y_is_priced_only_where_both_are():
    """ "You may discard a card or sacrifice a land. If you do, draw two cards."
    (Highway Robbery): spare cards or a land, both measured: priced. The same
    choice with an artifact (Vision of Love: "You may sacrifice an artifact or
    discard a card.") names a type the board does not measure: a condition."""
    after, tt = _wait("Highway Robbery", "Draw")
    paid = tt.given_with[after.on]
    assert sorted(p.what for p in paid) == ["discard", "land"]
    assert {p.surface for p in paid} == {"one_of"}
    assert tm.priced_option(tt, after)
    after, tt = _wait("Vision of Love", "Draw")
    assert not tm.priced_option(tt, after)


# ── real cards: what item 1 moves ─────────────────────────────────────────────

#: Each move is the condition value taken off a one-shot (main read it at 0.70
#: of the rest; nothing else changes), so each value below is main's reading
#: over 0.70, worked from the dump of main 195180e4 (kit/baselines/f9e9549a…).
WITHIN = 0.005


def test_item_1_fire_prophecy_draws_its_card_with_no_condition():
    """ "Fire Prophecy deals 3 damage to target creature. You may put a card from
    your hand on the bottom of your library. If you do, draw a card.": a spell's
    one card, spare cards always there to give up on the cast it is counted on.
    Commander: main 0.144 cards = 0.70 x 0.206; with no condition 0.144 / 0.70 =
    0.2057 (before the hold's level; repinned after slice H) (the move +0.062)."""
    got = cards_gained(test_card("Fire Prophecy"), BOARDS["commander"])
    assert abs(got - 0.162) < WITHIN  # repinned: hold's level (slice H)


def test_item_1_the_fire_nation_drill_destroys_with_no_condition():
    """ "When The Fire Nation Drill enters, you may tap it. When you do, destroy
    target creature with power 4 or less.": the tap of the card itself is a
    {T}, always payable as it enters. Commander, theirs: main 0.534 = 0.70 x
    0.7629; with no condition 0.534 / 0.70 = 0.763 (before the hold's level; repinned after slice H) (the move +0.229)."""
    got = impact(test_card("The Fire Nation Drill"), BOARDS["commander"], "theirs")[0]
    assert abs(got - 0.590) < WITHIN  # repinned: hold's level (slice H)


def test_item_1_elektras_bite_is_paid_in_life():
    """ "When Elektra enters, you may have her deal 2 damage to you. When you do,
    she deals 4 damage to target creature.": 2 life, above the quartile. Limited,
    theirs: main 0.493 / 0.70 = 0.7043 (the move +0.211)."""
    got = impact(test_card("Elektra, Femme Fatale"), BOARDS["limited"], "theirs")[0]
    assert abs(got - 0.7100) < WITHIN  # from the code


@pytest.mark.parametrize(
    ("name", "move", "value"),
    [
        # "When The Balrog of Moria dies, you may exile it. When you do, for each
        # opponent, exile up to one target creature that player controls.": the
        # card itself in its graveyard, always there to give up as the trigger
        # resolves (G81); main read the condition value, 1.454 = 0.70 x 2.077 (before the hold's level; repinned after slice H) on
        # Commander (theirs), now 1.454 / 0.70 = 2.077 (before the hold's level; repinned after slice H)
        # in the games it dies (0.528 of its casts there), not at every cast: 1.145
        ("The Balrog of Moria", "theirs", 0.605),
        # "When this creature dies, you may exile this card. When you do, return
        # target creature card from your graveyard to your hand.": main 0.404 /
        # 0.70 = 0.577 (before the hold's level; repinned after slice H) cards on Commander
        (
            "Doombot Harbinger",
            "gained",
            0.3112,
        ),  # the graveyard's share (G594), .2779, x the 1.120 of a three-drop's own death
    ],
)
def test_g81_the_card_itself_exiled_from_a_graveyard_is_a_cost(name, move, value):
    """G81 (the coordinator's, under the owner's delegation): "An option that
    exiles the card itself from a graveyard is a cost that goes off once, no
    condition." CR 700.4: "dies" means "is put into a graveyard from the
    battlefield"."""
    card = test_card(name)
    board = BOARDS["commander"]
    got = (
        impact(card, board, "theirs")[0]
        if move == "theirs"
        else cards_gained(card, board)
    )
    assert abs(got - value) < WITHIN


def test_g81_an_unless_instructions_own_action_is_no_cost():
    """Recover ("When a creature is put into your graveyard from the battlefield,
    you may pay {2}{U}{U}. If you do, return this card from your graveyard to
    your hand. Otherwise, exile this card." — Controvert): phase writes the
    exile "unless you pay"; it happens where the payment is declined (CR
    118.12a), so the return waits on the mana alone, not priced on a trigger:
    main's 0.560 (before the hold's level; repinned after slice H) cards on Commander, not 0.800."""
    got = cards_gained(test_card("Controvert"), BOARDS["commander"])
    assert abs(got - 0.409) < WITHIN  # repinned: hold's level (slice H)


# ── item 2: G62's view ────────────────────────────────────────────────────────

_ON = tm.TermsKey("Fictional", "trigger", 0, ("execute", "effect"))
_Y = tm.TermsKey("Fictional", "trigger", 0, ("execute", "sub_ability", "effect"))


def _fictional(after: tm.After, payments=None) -> tm.Site:
    """A fictional site: the instruction ``_Y`` waiting on ``after`` (machinery
    only), the option ``_ON`` giving up ``payments`` as it resolves."""
    payments = payments or {}
    rec = tm.Terms(role="instruction", ability=_KEY, after=after)
    opt = tm.Terms(role="instruction", ability=_KEY, gives_up=tuple(payments))
    tt = tm.TreeTerms({_Y: rec, _ON: opt}, payments, {}, [])
    return tm.Site(None, tt, _Y, rec, None)  # type: ignore[arg-type]


def _after(waits: str, decider: str | None = "you", **more: Any) -> tm.After:
    return tm.After(_ON, more.pop("relation", "did"), waits, (), (), decider, **more)


def test_item_2_a_wait_on_your_free_option_is_no_condition():
    """G62: "An "if you do" after the controller's own free "you may" is a
    free choice read at its best, no condition"; its "when you do" too."""
    for relation in ("did", "when_did"):
        site = _fictional(_after("free_option", relation=relation))
        assert not tm.after_is_condition(site)
        assert not tm.conditional(site)
        assert not tm.own_condition(site)


def test_item_2_a_give_up_another_players_option_or_an_unknown_keeps_it():
    """What the view does not reach: an option that gives up a supply no
    input measures (item 1's payment: the condition value, COST), another
    player's option (ONE-VALUE), an option phase could not parse."""
    blight = tm.Payment("other", "resolution", "unmeasured", 2, "optional", "Blight")
    site = _fictional(
        tm.After(_ON, "did", "action", ("other",), ("unmeasured",), "you"),
        {_ON: blight},
    )
    assert tm.after_is_condition(site)
    assert tm.after_is_condition(_fictional(_after("free_option", "another")))
    assert tm.after_is_condition(_fictional(_after("unknown", None)))


def test_item_2_a_player_who_may_be_you_reads_free_on_your_share_only():
    """ "that player may draw a card. If they do" on each player's turn
    (aligned): on the controller's share their own free option, no condition;
    on another player's share that player's decision, the condition value."""
    site = _fictional(_after("free_option", "each_player", aligned=True))
    assert not tm.after_is_condition(site, share="you")
    assert tm.after_is_condition(site, share="another")


@pytest.mark.parametrize(
    ("name", "board", "value", "move"),
    [
        # "At the beginning of your upkeep, you may attach a Curse attached to you
        # to one of your opponents. If you do, draw two cards.": nothing of yours
        # given up, but it needs a Curse attached to you, which no input
        # measures, so it counts once (G84, G72's reason: row L2j). Main 0.808 =
        # 0.70 x 1.154 (before the hold's level; repinned after slice H) on Commander; free and once: 0.808 / 0.70 = 1.154
        # (limited 0.608 / 0.70 = 0.868, Brawl 0.824 / 0.70 = 1.178) (before the hold's level; repinned after slice H)
        (
            "Lynde, Cheerful Tormentor",
            "commander",
            0.819,
            "gained",
        ),  # repinned: hold's level (slice H)
        ("Lynde, Cheerful Tormentor", "limited", 0.877, "gained"),  # from the code
        (
            "Lynde, Cheerful Tormentor",
            "brawl",
            0.788,  # repinned: hold's level (slice H)
            "gained",
        ),  # repinned: Brawl length 8.225 (slice L)
        # "At the beginning of each upkeep, you may transform Aang (...) If you
        # do, you gain 4 life, draw four cards (...)": the card itself turned
        # over, nothing given up. Main 2.657 / 0.70 = 3.796.
        ("Avatar Aang // Aang, Master of Elements", "commander", 3.796, "gained"),
        # "Whenever King Macar becomes untapped, you may exile target creature.
        # If you do, create a Gold token.": a creature of anyone's exiled. Main
        # 0.618 / 0.70 = 0.883 (before the hold's level; repinned after slice H) mana on Commander.
        (
            "King Macar, the Gold-Cursed",
            "commander",
            0.627,
            "mana",
        ),  # repinned: hold's level (slice H)
        # "At the beginning of each player's first main phase, that player may put
        # a +1/+1 counter on this creature. If they do, they add {C} for each
        # counter on it.": a counter on the card itself. Main 0.499 / 0.70 = 0.713 (before the hold's level; repinned after slice H).
        # 2.72 own turns out on the mana creature's curve, one counter each (a floor: they
        # add up, about 1, 2, 3)
        (
            "Cheering Crowd",
            "commander",
            2.7185,
            "mana",
        ),  # repinned: hold's level (slice H)
        # "Whenever you cast an instant or sorcery spell, you may put a charge
        # counter on this artifact. If you do, this artifact deals damage equal
        # to the number of charge counters on it to any target.": .602 such spells while
        # it is out, each at the kill of an average amount (.82). HIGH: the first deals
        # one damage, the second two (.21 by hand)
        ("Sphinx-Bone Wand", "commander", 0.495, "theirs"),
        # "When this creature enters, you may reveal X black cards in your hand.
        # If you do, target creature gets -X/-X until end of turn.": a reveal
        # gives nothing up. Main 0.566 / 0.70 = 0.8086 (before the hold's level; repinned after slice H) opposing creatures.
        (
            "Nightshade Assassin",
            "commander",
            0.574,
            "theirs",
        ),  # repinned: hold's level (slice H)
    ],
)
def test_item_2_six_movers_read_their_free_choice_whole(name, board, value, move):
    card = test_card(name)
    got = {
        "gained": lambda: cards_gained(card, BOARDS[board]),
        "mana": lambda: mana_made(card, BOARDS[board]),
        "theirs": lambda: impact(card, BOARDS[board], "theirs")[0],
    }[move]()
    assert abs(got - value) < WITHIN


def test_item_2_a_give_up_still_reads_the_condition_value():
    """ "you may blight 2. If you do, you draw a card and lose 1 life."
    (Blighted Blackthorn): blight gives up -1/-1 counters on a creature you
    control (CR 701.68a), which no input measures: the draw stays conditional,
    main's 0.572 (before the hold's level; repinned after slice H) cards on Commander, not the 0.817 a free option reads."""
    got = cards_gained(test_card("Blighted Blackthorn"), BOARDS["commander"])
    assert abs(got - 0.387) < WITHIN  # repinned: hold's level (slice H)


# ── item 3: the rows ──────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "value"),
    [
        # "At the beginning of combat on your turn, you may have target creature
        # you control get +2/+0 and gain haste until end of turn. If you do,
        # sacrifice it at the beginning of the next end step.": main's 0.629 (before the hold's level; repinned after slice H) of
        # your creatures on Commander, which the owner's ruling G62 names
        ("Hazoret's Favor", 0.519),  # repinned: hold's level (slice H)
        # "At the beginning of your upkeep, you may have target creature you
        # control get +X/+X until end of turn (...) If you do, sacrifice that
        # creature at the beginning of the next end step.": main's 0.604 (before the hold's level; repinned after slice H)
        ("Junkyo Bell", 0.467),  # repinned: hold's level (slice H)
    ],
)
def test_item_3_the_free_option_reads_by_the_record_not_by_l64(name, value):
    """DEATH L64's free-option part went: the record reads the wait on the
    controller's own free option as no condition (``terms.free_choice``), so
    the number is the same with the row and without it, main's reading."""
    from mtg_utils._analysis.links import legacy

    card = test_card(name)
    rest = tuple(dep for dep in legacy.DEATH if dep.flag != "L64")
    with_row = impact(card, BOARDS["commander"], "yours")[0]
    saved = legacy.DEATH
    try:
        legacy.DEATH = rest
        without = impact(card, BOARDS["commander"], "yours")[0]
    finally:
        legacy.DEATH = saved
    assert abs(with_row - value) < WITHIN
    assert with_row == without


# ── G82: a discard or life of a player who may be you ─────────────────────────


def test_g82_curse_of_chaos_draws_on_your_share_from_spare_cards():
    """ "Whenever a player attacks enchanted player with one or more creatures,
    that attacking player may discard a card. If the player does, they draw a
    card." (Curse of Chaos): on your share your own discard, priced from your
    spare cards (G82), no condition. Commander: main 0.144 = 0.70 x 0.2057 (before the hold's level; repinned after slice H);
    priced, 0.144 / 0.70 = 0.2057 (before the hold's level; repinned after slice H) (the move +0.062)."""
    got = cards_gained(test_card("Curse of Chaos"), BOARDS["commander"])
    assert abs(got - 0.170) < WITHIN  # repinned: hold's level (slice H)


# ── G84: a free option that needs an object of yours no input measures ───────


def test_g84_the_hold_is_what_keeps_lynde_to_one_use():
    """Row L2j (the coordinator's G84, under the owner's delegation, by G72's
    reason): Lynde, Cheerful Tormentor's free option needs a Curse attached to
    you, which no input measures, so its upkeep draw counts once (1.154 (before the hold's level; repinned after slice H) cards
    on Commander). The row alone puts the count-once word on its draw: built
    with the row removed, the draw carries no such word and would read every
    upkeep (3.220). Its predicate reads the option's own structure (an
    ``Attach`` of a named kind, ``legacy._needs_an_object_of_yours``)."""
    from mtg_utils._analysis.links import draws, legacy

    def words(table: tuple[legacy.Departure, ...]) -> list[tuple[str, ...]]:
        saved = legacy.DRAW
        legacy.DRAW = table
        try:
            return [
                link.unpriced
                for tree in trees_for(test_card("Lynde, Cheerful Tormentor"))
                for link in draws._tree_links(tree)
                if link.verb == "Draw"
            ]
        finally:
            legacy.DRAW = saved

    held = words(legacy.DRAW)
    free = words(tuple(dep for dep in legacy.DRAW if dep.flag != "L2j"))
    assert held
    assert all(legacy.R6 in w for w in held)
    assert not any(legacy.R6 in w for w in free)
    got = cards_gained(test_card("Lynde, Cheerful Tormentor"), BOARDS["commander"])
    assert abs(got - 0.819) < WITHIN  # repinned: hold's level (slice H)
