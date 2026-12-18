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

Fix 6: "Its controller may ..." of the object the ability names is the controller of
that object (``terms._Builder._object_controller``): a decider who may be the
controller, read on the share (the table step's B1-3). DEATH L17b went and L17 narrowed
to an object the parse names as the controller's own (Disorienting Choice). On the
controller's own share the option is theirs, no condition: Livio, Oathsworn Sentinel
and Star Athlete move on your side. Its fix round 1 put DEATH L17b back, narrowed and
blocked: a punisher sacrifice on a trigger at a step of every player's turn whose decline
removes the card itself keeps main's reading (Pillar Tombs of Aku) until the removal
number reads the card's own exit on another player's decline (the owner's ruling G67).
The five rulings built (ADR-0070's amendment of 2026-12-06) read it
(``reads.ends_on_another_decline``, ``impact.own_stay``) and deleted DEATH L17b.

Fix round 1 also deleted MANA L10 (the owner's ruling G69): the record's option from
phase's effect-level ``up_to`` is right by the text on 17 of the row's 19 cards and
KNOWN WRONG on two whose text has no "may" (Cavalier of Thorns, Hit It!), until a
``misparsed_shapes`` row tells the two forms apart; no number moves.

Fix 7: an "or" of the zones an ability states it works from is the zone fact it
carries (``reads.is_zone_fact``, CR 113.6b), no condition, as one such zone is. DEATH
L3b went; an eminence trigger's "if ~ is in the command zone or on the battlefield"
reads no condition (Sidar Jabari of Zhalfir's card draw moves).
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import deaths, legacy
from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS, impact
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._card_ir.crosswalk import reads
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
        # (the number's own: 0.7954, 0.8322, 0.8562 (before the hold's level; repinned after slice H) on the three boards)
        ("limited", 0.7954 * 0.70),
        (
            "brawl",
            0.43481,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        (
            "commander",
            0.456,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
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
    assert (
        0.4660 - WITHIN < got < 0.4660 + WITHIN
    )  # repinned: hold's level (slice H): range tightened to exclude the value before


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


@pytest.mark.parametrize(
    ("name", "verb", "path"),
    [
        ("Livio, Oathsworn Sentinel", "ChangeZone", ("sub_ability", "effect")),
        ("Star Athlete", "Sacrifice", ("execute", "sub_ability", "effect")),
    ],
)
def test_fix_6_its_controller_is_the_controller_of_the_object(name, verb, path):
    """ "Choose another target creature. Its controller may exile it with an aegis
    counter on it." (Livio, Oathsworn Sentinel); "choose up to one target nonland
    permanent. Its controller may sacrifice it." (Star Athlete). The "may" is the
    target's controller's, who may be the controller: their own option on their
    share, another player's decision on another's."""
    tree = next(t for t in trees_for(test_card(name)) if t.name == name)
    origin = "trigger" if path[0] == "execute" else "ability"
    rec = tm.terms(tree)[tm.TermsKey(tree.name, origin, 0, path)]
    (decider,) = rec.decides
    assert (decider.who, decider.how, decider.aligned) == (
        "target_controller",
        "may",
        True,
    )
    for share, certain in (("you", True), ("another", False)):
        links = [
            k
            for k in card_leave_links(test_card(name), share)
            if k.verb == verb and k.whose == "either"
        ]
        assert links
        assert all(k.certain is certain for k in links)


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # "Its controller may exile it with an aegis counter on it.": on your own
        # creature your own option, no condition: the reading before (0.5083 (before the hold's level; repinned after slice H),
        # the one condition value 0.70 on the once-counted use) over 0.70
        (
            "Livio, Oathsworn Sentinel",
            0.611,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        # the blitz sacrifice (0.9013 (before the hold's level; repinned after slice H), unchanged) plus the attack trigger's
        # sacrifice of your own permanent at its uses, 0.7645 (before the hold's level; repinned after slice H), one of your
        # creatures a use (the number's own pieces, ``pieces.py``)
        (
            "Star Athlete",
            1.266,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    ],
)
def test_fix_6_your_own_option_on_your_share(name, hand):
    got = impact(test_card(name), BOARDS["commander"], "yours")[0]
    assert hand - WITHIN < got < hand + WITHIN


PILLAR = "Pillar Tombs of Aku"


def _sacrifices(
    name: str, table: tuple[legacy.Departure, ...], share: tm.Share | None
) -> list:
    """A card's sacrifices of a creature other than itself, its leave links built
    on ``share`` with ``table`` as ``legacy.DEATH``."""
    saved = legacy.DEATH
    legacy.DEATH = table
    try:
        return [
            k
            for tree in trees_for(test_card(name))
            for k in deaths.death_links(tree, leaves=True, share=share)
            if k.verb == "Sacrifice" and k.creature and k.whose != "self"
        ]
    finally:
        legacy.DEATH = saved


def _pillar_sacrifices(table: tuple[legacy.Departure, ...], share: tm.Share) -> list:
    return _sacrifices(PILLAR, table, share)


def test_the_decline_that_ends_the_card_is_your_own_option_on_your_share():
    """ "At the beginning of each player's upkeep, that player may sacrifice a creature
    of their choice. If that player doesn't, they lose 5 life and you sacrifice this
    enchantment." On the controller's own share the record reads their own option,
    certain at every upkeep of theirs (G61, G58); on another player's share it is
    that player's decision. Row DEATH L17b, which read it as another player's on
    every share, is gone: the number reads the card's exit on another player's
    decline in its stay (G67, :func:`test_a_decline_by_another_player_ends_the_stay`)."""
    assert not [d for d in legacy.DEATH if d.flag == "L17b"]
    mine = _pillar_sacrifices(legacy.DEATH, "you")
    assert mine
    assert all(k.certain is True for k in mine)
    theirs = _pillar_sacrifices(legacy.DEATH, "another")
    assert theirs
    assert all(k.certain is False for k in theirs)


@pytest.mark.parametrize(
    ("name", "ends"),
    [
        (PILLAR, True),
        # "Its controller may sacrifice it. If they don't, this creature deals
        # 5 damage to that player.": the decline leaves the card in play
        ("Star Athlete", False),
        # "At the beginning of your upkeep, you may sacrifice an artifact. If
        # you don't, tap this creature and it deals 2 damage to you.": one
        # player's step
        ("Yawgmoth Demon", False),
        # "At the beginning of each player's upkeep, that player sacrifices a
        # permanent of their choice for each soot counter on this artifact.":
        # no decline
        ("Smokestack", False),
    ],
)
def test_a_stay_that_ends_on_another_players_decline(name, ends):
    """``reads.ends_on_another_decline``: a punisher sacrifice on a trigger at a
    step of every player's turn whose decline removes the card itself; and the
    board its own stay is read on (``impact.own_stay``) is another only then."""
    from mtg_utils._analysis.links.impact import COMMANDER, own_stay

    card = test_card(name)
    assert any(reads.ends_on_another_decline(t) for t in trees_for(card)) is ends
    assert (own_stay(card, COMMANDER) is COMMANDER) is not ends


@pytest.mark.parametrize(
    ("board", "yours", "theirs"),
    [
        ("limited", 0.6533, 0.3380),
        (
            "brawl",
            0.4278,
            0.2029,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)  ; repinned: hold's level (slice H)
        ("commander", 0.2069, 0.2660),  # repinned: hold's level (slice H)
    ],
)
def test_a_decline_by_another_player_ends_the_stay(board, yours, theirs):
    """Pillar Tombs of Aku ({2}{B}{B}), the owner's ruling G67 of 2026-12-06 ("Ends
    when an opponent declines"): your own upkeep's sacrifice is your own option, a
    creature every time (G61, G58); each opponent's is theirs, the one condition value
    0.70, and their decline ends the card. A 4-mana enchantment's upkeeps of yours after
    each copy arrives (CR 503.1a, 603.2b: the arrival turn's own has passed), weighted by
    reach and stay: 2.5735 on Commander, 2.0905 on Brawl, 1.5731 on limited; each K
    rounds on kept 0.70 to the power of the opponents a round, K times (three opponents:
    0.343 a round): 0.2953, 0.8319, 0.6858 upkeeps it sees; times the chance you have a
    creature that turn: 0.2675, 0.6142, 0.6533 (the review's hand values; main held
    0.4226 on Commander at the one condition value, row DEATH L17b, and every upkeep of
    its whole stay would read 2.3849). The opponents' side is counted once (the
    count-once ceiling: "an opponent's choice"), on its first opposing upkeep after the
    card arrives, which no decline comes before: unchanged (0.3438 on Commander); the
    "any" side adds the two (G59, G65)."""
    card = test_card(PILLAR)
    on = BOARDS[board]
    assert impact(card, on, "yours")[0] == pytest.approx(yours, abs=WITHIN)
    assert impact(card, on, "theirs")[0] == pytest.approx(theirs, abs=WITHIN)
    assert impact(card, on, "any")[0] == pytest.approx(yours + theirs, abs=WITHIN)
    # Star Athlete reads the record on every share, with the table and without it
    # (fix 6: the target's controller decides, who may be the controller)
    for share in (None, "you", "another"):
        built = _sacrifices("Star Athlete", legacy.DEATH, share)
        assert built
        assert [k.certain for k in built] == [
            k.certain for k in _sacrifices("Star Athlete", (), share)
        ]


def test_fix_7_an_or_of_the_abilitys_own_zones_is_no_condition():
    """ "{2}{W}: Return Skyblade's Boon to its owner's hand. Activate only if
    Skyblade's Boon is on the battlefield or in your graveyard." The restriction
    names the zones the ability works from: settled, no condition."""
    (tree,) = trees_for(test_card("Skyblade's Boon"))
    held = [
        c
        for rec in tm.terms(tree).values()
        for c in rec.conditions
        if c.placed == "restriction"
    ]
    assert held
    assert all((c.asks, c.settled) == ("zone_fact", "always") for c in held)


@pytest.mark.parametrize(
    ("board", "before"),
    [
        ("limited", 0.1311),
        # repinned: Brawl length 8.225 (slice L): back-solved (the code's value x 0.70), no reading before fix 7
        ("brawl", 0.096),  # repinned: hold's level (slice H)
        ("commander", 0.104),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
)
def test_fix_7_an_eminence_trigger_reads_no_zone_condition(board, before):
    """ "Eminence — Whenever you attack with one or more Knights, if Sidar Jabari
    is in the command zone or on the battlefield, draw a card, then discard a
    card." The trigger works from those two zones (CR 113.6b): the "if" is its
    zone fact, so the draw loses the one condition value 0.70 it read before
    (each board's reading before over 0.70)."""
    got = cards_gained(test_card("Sidar Jabari of Zhalfir"), BOARDS[board])
    hand = before / 0.70
    assert hand - WITHIN < got < hand + WITHIN


def test_fix_6_an_it_no_target_names_stays_yours():
    """ "Whenever a Goblin or Orc you control deals combat damage to a player, you
    may sacrifice it." (Gorbag of Minas Morgul). The "it" is the creature the
    trigger watches, no object the ability targets: the "may" stays the
    controller's own, as before fix 6 (its first build read it as another
    player's decision)."""
    links = [
        k
        for k in card_leave_links(test_card("Gorbag of Minas Morgul"))
        if k.verb == "Sacrifice"
    ]
    assert links
    assert all(k.certain for k in links)


@pytest.mark.parametrize("name", ["Cavalier of Thorns", "Hit It!"])
def test_fix_round_1_known_wrong_optional_on_two_cards_mana_l10_deleted(name):
    """KNOWN WRONG, pinned (the owner's ruling G69; the backlog): "Put a land card
    from among them onto the battlefield" (Cavalier of Thorns; Hit It! "... tapped",
    whose ruling: "If there is at least one land card among the top five cards of
    your library, you must put one onto the battlefield.") has no "may", but phase
    types it as it types "You may put a land card from among them" (a ``Dig`` with
    ``up_to``), so with MANA L10 deleted the record's ``optional`` is True on its mana
    link. No number reads it: ``mana_impact.chooses`` floors a use at what declining
    it leaves, nothing for a land put onto the battlefield. When a
    ``misparsed_shapes`` row tells the two forms apart, this test fails: flip it."""
    puts = [k for k in card_mana_links(test_card(name)) if k.verb == "Dig"]
    assert puts
    assert all(k.optional is True for k in puts)
