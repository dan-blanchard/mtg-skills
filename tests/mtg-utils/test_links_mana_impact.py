"""The mana number (``_analysis.links.mana_impact``) on real cards (ADR-0056):
the extra mana a card is expected to give its controller over a game, beyond
their land drops. Each test recomputes a card's number from the board's own
inputs, so what is pinned is the arithmetic for each kind and rule, never a
constant a board sets."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.impact import (
    COMMANDER,
    LIMITED,
    cast_by,
    leave_turns,
    once_after,
    turn_weights,
    turns_out,
)
from mtg_utils._analysis.links.impact import on_curve as _on_curve
from mtg_utils._analysis.links.mana import (
    TAPPED_ENTRY,
    card_land_costs,
    card_mana_links,
)
from mtg_utils._analysis.links.mana_impact import (
    EXTRA_LAND_TURNS,
    LAND_DROP,
    SACRIFICE_SHARE,
    TRIBE_SHARE,
    counted_links,
    link_mana,
    mana_impact,
    mana_made,
    uses,
)
from mtg_utils.testkit import test_card

# The mechanics below are read on curve (``impact.ON_CURVE``): when a card comes
# out is the arrival tables' own concern, checked in ``test_links_arrival.py``
# against E29 and E28 (round 16).
LIMITED = _on_curve(LIMITED)
COMMANDER = _on_curve(COMMANDER)


BOARDS = [LIMITED, COMMANDER]


def _made(name: str, board=LIMITED, **kwargs) -> float:
    return mana_made(test_card(name), board, **kwargs)


def _link(name: str):
    """The link the card's number comes from (on limited's board)."""
    _value, link = mana_impact(test_card(name), LIMITED)
    assert link is not None, name
    return link


def _plain(link) -> bool:
    """Every counted link but a land's own tapped entry (``mana.TAPPED_ENTRY``:
    ``test_links_tapped_entry``)."""
    return link.kind != TAPPED_ENTRY


def _only(name: str):
    """The card's one counted link past its tapped entry, whatever it is worth."""
    (link,) = counted_links(test_card(name), accepts=_plain)
    return link


def _from(turn: int, board, stays="land") -> float:
    """Your turns from ``turn`` on, each by the share of games reaching it
    and, for a land, the share of lands still in play (``Board.survives_land``,
    Dan's decision, 2026-11-30: "Each kind's own measured curve")."""
    return sum(weight for _turn, weight in turn_weights(turn, board, stays))


# ── a repeatable source ───────────────────────────────────────────────────────


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
def test_a_rock_adds_its_mana_each_turn_it_is_out(board):
    """Sol Ring: {C}{C} each of your turns from the one it is cast on, for as
    long as an artifact stays (``Board.survives_other``)."""
    assert _made("Sol Ring", board) == pytest.approx(2 * turns_out(1, board, "rock"))
    assert _made("Arcane Signet", board) == pytest.approx(turns_out(2, board, "rock"))
    # the rocks' own measured curve, longer than every other permanent's
    assert turns_out(1, board, "rock") > turns_out(1, board, "other")


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
def test_a_dork_waits_out_summoning_sickness_and_dies_sooner(board):
    """CR 302.6: a creature's {T} ability can't be activated until it has been
    yours since your most recent turn began; a creature also leaves sooner
    than a rock (``Board.survives_creature``)."""
    elves = _made("Llanowar Elves", board)
    assert elves == pytest.approx(turns_out(1, board, "mana_creature", wait=1))
    assert elves < turns_out(1, board, "mana_creature") < turns_out(1, board, "rock")
    # the colours it can make change nothing
    assert _made("Birds of Paradise", board) == pytest.approx(elves)


def test_a_filter_that_adds_no_more_than_it_asks_makes_nothing():
    """Prophetic Prism: {1}, {T}: one mana of any colour, net 0 (Dan's net
    condition is the row's; the number already gives it nothing)."""
    assert _only("Prophetic Prism").net == 0
    assert _made("Prophetic Prism") == 0.0


def test_a_rock_that_does_not_untap_counts_once():
    """Mana Vault: "doesn't untap during your untap step" (CR 502.3 lets an
    effect say so), so its {C}{C}{C} comes once (the conservative rule's card
    test, ``deaths.card_blockers``)."""
    assert not _link("Mana Vault").repeatable
    assert _made("Mana Vault") == pytest.approx(3 * cast_by(1, LIMITED))
    assert _made("Mana Vault") < _made("Sol Ring")


# ── a one-shot ─────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
def test_a_ritual_gives_its_net_mana_once(board):
    """Dark Ritual: {B}{B}{B} for {B}, in the share of games that reach turn
    one."""
    assert _made("Dark Ritual", board) == pytest.approx(2 * cast_by(1, board))


def test_a_source_that_spends_itself_gives_its_mana_once():
    assert _made("Lotus Petal") == pytest.approx(1 * cast_by(1, LIMITED))


# ── a land put onto the battlefield ────────────────────────────────────────────


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
def test_a_land_put_tapped_gives_a_mana_each_turn_from_the_next(board):
    """Rampant Growth (cast on turn two) and Cultivate (turn three) each put
    one basic land onto the battlefield tapped: one mana each of your turns
    from the turn after the cast, the land taken as staying."""
    assert _made("Rampant Growth", board) == pytest.approx(
        turns_out(2, board, "land", wait=1)
    )
    assert _made("Cultivate", board) == pytest.approx(
        turns_out(3, board, "land", wait=1)
    )
    assert _made("Rampant Growth", board) > _made("Cultivate", board)


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
def test_a_land_put_by_a_trigger_or_an_activation(board):
    """Solemn Simulacrum puts one land tapped as it enters on turn four;
    Burnished Hart's {3}, sacrifice puts two, used once at the later of its
    mana value and its own mana (turn three), the {3} paid once."""
    assert _made("Solemn Simulacrum", board) == pytest.approx(
        turns_out(4, board, "land", wait=1)
    )
    hart = _link("Burnished Hart")
    assert (hart.repeatable, hart.amount, hart.mana_in) == (False, 2, 3)
    assert _made("Burnished Hart", board) == pytest.approx(
        2 * turns_out(3, board, "land", wait=1) - 3 * cast_by(3, board)
    )


# ── an extra land play ─────────────────────────────────────────────────────────


# ── a mana token ───────────────────────────────────────────────────────────────


def test_a_treasure_spells_own_cost_is_the_curves():
    """Big Score: two Treasures, each spent once; the spell's {3}{R} buys the
    draw too and is not taken off."""
    assert _made("Big Score") == pytest.approx(2 * cast_by(4, LIMITED))


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
def test_a_powerstone_maker_adds_a_lasting_source_each_turn(board):
    """Karn, Living Legacy's +1 makes a tapped Powerstone each of your turns
    it is out (CR 606.3: one loyalty ability a turn), on a planeswalker's own
    stay (Dan's decision, 2026-11-30); each Powerstone taps for {C} from the
    next turn on (CR 111.10h), its mana restricted, which the number counts
    and the link carries for the row."""
    link = _link("Karn, Living Legacy")
    assert (link.verb, link.loyalty, link.tapped) == ("Powerstone", 1, True)
    assert link.restricted
    each = [
        (
            turn,
            weight
            * sum(w for _, w in turn_weights(turn, board, "other", wait=1))
            / board.reaches[turn],
        )
        for turn, weight in turn_weights(4, board, "planeswalker")
    ]
    assert _made("Karn, Living Legacy", board) == pytest.approx(sum(v for _, v in each))
    assert _made("Karn, Living Legacy", board) > turns_out(5, board, "other")


# ── a counted amount, a land, firebending, whose ───────────────────────────────


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
def test_a_lands_own_mana_counts_what_it_adds_past_its_land_drop(board):
    """Gaea's Cradle adds {G} for each creature you control (the board's
    count) each turn; as a land it is the land drop, so one mana a turn is the
    drop's. Positive, but a land: a row that counts lands elsewhere leaves it
    out by the link's ``land_source``."""
    link = _link("Gaea's Cradle")
    assert link.land_source
    assert link.counts == "creatures"
    assert _made("Gaea's Cradle", board) == pytest.approx(
        (board.your_creatures - LAND_DROP) * _from(1, board)
    )
    assert (
        _made("Gaea's Cradle", board, accepts=lambda link: not link.land_source) == 0.0
    )


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
def test_firebending_adds_its_n_on_the_turns_it_attacks(board):
    """CR 702.189a: "Whenever this creature attacks, add N {R}. Until end of
    combat, you don't lose this mana." Fire Lord Azula's N is 2 (phase's
    keyword parameter); it attacks from the turn after its cast (CR 302.6) on
    the measured share of turns (``Board.attack_rate``). The mana counts here
    and the link says it lasts until end of combat, for the row."""
    link = _link("Fire Lord Azula")
    assert (link.amount, link.lasts) == (2, "combat")
    assert _made("Fire Lord Azula", board) == pytest.approx(
        2 * board.attack_rate * turns_out(4, board, "mana_creature", wait=1)
    )
    assert (
        _made("Fire Lord Azula", board, accepts=lambda link: link.lasts != "combat")
        == 0.0
    )


def test_mana_for_another_player_counts_nothing():
    """A gift's Treasure goes to an opponent (CR 702.174a: "you may choose an
    opponent"; 702.174h: the chosen player creates it): not the
    controller's own. A target player's is the player the controller chooses,
    so it counts as theirs (Dan's decision, 2026-11-30)."""
    assert _made("Blooming Blast") == 0.0
    plunderer = test_card("Generous Plunderer")
    assert all(link.whose == "yours" for link in counted_links(plunderer))
    command = test_card("Prismari Command")
    (link,) = counted_links(command)
    assert (link.whose, link.chosen) == ("either", True)
    assert _made("Prismari Command") == pytest.approx(cast_by(3, LIMITED))


def test_the_number_orders_the_kinds_by_what_they_give():
    """No order is stated anywhere; the arithmetic gives one on Commander's
    board: a two-mana rock out from turn one over a one-mana dork, a land
    from turn three over a ritual's two mana once."""
    assert _made("Sol Ring", COMMANDER) > _made("Llanowar Elves", COMMANDER)
    assert _made("Rampant Growth", COMMANDER) > _made("Dark Ritual", COMMANDER)
    assert _made("Llanowar Elves", COMMANDER) > _made("Prophetic Prism", COMMANDER)


def test_uses_are_once_where_the_rule_holds_a_link_back():
    """A one-shot is one use on one turn, at the share of games that reach
    it; a repeatable link is a use on every turn it can be."""
    card = test_card("Dark Ritual")
    (link,) = counted_links(card)
    assert uses(link, 1, LIMITED) == ((1, cast_by(1, LIMITED)),)
    ring = test_card("Sol Ring")
    (rock,) = counted_links(ring)
    assert len(uses(rock, 1, LIMITED)) == len(LIMITED.reaches) - 1
    assert link_mana(rock, ring, LIMITED, cast_on=3) < link_mana(rock, ring, LIMITED)


# ── the review's faults, each at its mechanism ─────────────────────────────────


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
def test_a_land_sacrificed_as_a_cost_is_taken_off(board):
    """Harrow's additional cost sacrifices a land (CR 601.2h: the cost is
    paid as it is cast, the land tapped for mana first, CR 601.2g): two
    untapped lands from the cast turn, less the one gone from the next."""
    assert _made("Harrow", board) == pytest.approx(
        2 * turns_out(3, board, "land") - turns_out(3, board, "land", wait=1)
    )


@pytest.mark.parametrize(
    "name",
    ["Crop Rotation", "Scapeshift"],
)
def test_a_land_swapped_for_a_land_gives_at_most_a_turn(name):
    """A land for a land (Crop Rotation's cost, Scapeshift's "that many")
    gives no more than the one turn the new land is up before the old one
    would have been."""
    assert _made(name, COMMANDER) <= 1.0 + 1e-9


def test_a_land_that_sacrifices_two_lands_gives_nothing_past_them():
    """Lotus Field: three mana a turn from a land that enters tapped and
    sacrifices two lands as it enters: its own land drop and the two lands
    gone give back what it adds."""
    link = _link_or_zero("Lotus Field")
    assert link.enters_tapped
    assert _made("Lotus Field", COMMANDER) == pytest.approx(0.0, abs=1e-9)
    assert _made("Roiling Regrowth", COMMANDER) == pytest.approx(
        turns_out(3, COMMANDER, "land", wait=1),
        rel=1e-9,
    )


def _link_or_zero(name: str):
    (link,) = counted_links(test_card(name), accepts=_plain)
    return link


def test_a_paired_land_sacrifice_is_a_choice_taken_with_its_search():
    """Springbloom Druid: "you may sacrifice a land. If you do, search …
    two basic lands": the land given up is taken with the search it buys, so
    the card is one land up; the land is a cost priced by the lands past
    those kept, no condition (ADR-0070's amendment "costs, part two"; it read
    the one value from the owner's ruling of 2026-12-02 until then), and the
    mana number's own loss of it (``lands_lost``) is its one reading: the
    link spends no supply."""
    link = _only("Springbloom Druid")
    assert (link.conditional, link.lands_lost, link.spends) == (False, 1.0, ())
    assert _made("Springbloom Druid", COMMANDER) == pytest.approx(
        turns_out(3, COMMANDER, "land", wait=1)
    )


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
def test_a_rock_that_enters_tapped_waits_a_turn(board):
    """CR 614.1d: "This artifact enters tapped" (Worn Powerstone, Charcoal
    Diamond) is a replacement effect; its {T} waits for the next untap
    step."""
    assert _only("Worn Powerstone").enters_tapped
    assert _made("Worn Powerstone", board) == pytest.approx(
        2 * turns_out(3, board, "rock", wait=1)
    )
    assert _made("Charcoal Diamond", board) == pytest.approx(
        turns_out(2, board, "rock", wait=1)
    )
    assert _made("Charcoal Diamond", board) < _made("Arcane Signet", board)


@pytest.mark.parametrize(
    "name",
    [
        "Growing Rites of Itlimoc // Itlimoc, Cradle of the Sun",
        "Dowsing Dagger // Lost Vale",
        "Tarrian's Journal // The Tomb of Aclazotz",
    ],
)
def test_a_back_face_reached_by_transforming_counts_once(name):
    """A nonmodal double-faced card is cast with its front face up (CR
    712.8) and transforms to its back (CR 712.2). When it turns is a
    condition the read does not follow, so the back face's mana counts once,
    the turn after the front face's mana value at the earliest, and a land
    back face was never a land drop (stated: Dan's decision, 2026-11-30)."""
    card = test_card(name)
    link = _link(name)
    assert link.back_face
    assert "it transforms first" in link.unpriced
    turn = int(card["cmc"]) + 1
    amount = link.amount if link.amount is not None else COMMANDER.your_creatures
    assert mana_made(card, COMMANDER) == pytest.approx(
        amount * cast_by(turn, COMMANDER)
    )


def test_a_modal_double_faced_lands_face_is_a_land_drop():
    """A modal double-faced card's land face is played as the land drop (CR
    712.9: it is played as a land with a land face up), so its own mana is the
    drop's (its tapped entry apart: ``test_links_tapped_entry``)."""
    card = test_card("Strength of the Harvest // Haven of the Harvest")
    assert not any(link.back_face for link in counted_links(card))
    assert mana_made(card, COMMANDER, accepts=_plain) == 0.0


@pytest.mark.parametrize(
    ("name", "counters"),
    [("Noble's Purse", 3), ("Morselhoarder", 2)],
)
def test_a_cost_paid_in_counters_is_bounded_by_the_counters(name, counters):
    """A cost that removes the card's own counters can be paid as often as
    the counters it enters with allow (``counter_uses``, the death links'
    bound): Noble's Purse's three coin counters, Morselhoarder's two -1/-1
    counters."""
    link = _only(name)
    assert link.counter_uses == counters
    card = test_card(name)
    assert _made(name, COMMANDER) == pytest.approx(
        counters * cast_by(card["cmc"], COMMANDER)
    )


@pytest.mark.parametrize(
    ("name", "mv"), [("Crystalline Crawler", 4), ("Pentad Prism", 2)]
)
def test_counters_by_the_colours_spent_are_at_most_the_mana_value(name, mv):
    """Crystalline Crawler (converge) and Pentad Prism (sunburst) enter with a
    counter for each colour of mana spent to cast them: with no X in the cost,
    no more than the mana value (Pentad Prism: 2)."""
    assert _only(name).counter_uses == -1
    assert _made(name, COMMANDER) == pytest.approx(mv * cast_by(mv, COMMANDER))


def test_a_creatures_combat_treasure_waits_out_summoning_sickness():
    """Ragavan's Treasure comes as it deals combat damage, which it can't do
    the turn it arrives (CR 302.6: a creature can't attack unless it has been
    under your control since your most recent turn began): the card's type
    decides, not the Treasure's."""
    link = _link("Ragavan, Nimble Pilferer")
    assert not link.creature  # the token
    board = COMMANDER
    rate = board.combat_rate(link.combat)
    assert _made("Ragavan, Nimble Pilferer", board) == pytest.approx(
        rate * turns_out(1, board, "creature", wait=1)
    )


def test_a_trigger_on_the_cards_own_death_waits_for_it_to_die():
    """Ancient Adamantoise's ten Treasures come when it dies: on each turn,
    the share of games in which a creature cast then leaves play
    (``impact.leave_turns``, the measured survival curve), never surely; and as a
    creature of six mana or more with a death trigger does, .994 of the others'."""
    link = _link("Ancient Adamantoise")
    assert link.own_death
    left = sum(share for _turn, share in leave_turns(8, COMMANDER, "creature"))
    assert 0 < left < cast_by(8, COMMANDER)
    assert _made("Ancient Adamantoise", COMMANDER) == pytest.approx(
        10 * left * 0.9938, rel=0.001
    )


@pytest.mark.parametrize("name", ["Jared Carthalion"])
def test_a_condition_phase_drops_is_read_from_the_recovery_mark(name):
    """Jared Carthalion's "If that card was all colors, … create two Treasure
    tokens" is typed as a plain step; the recovery stage marks it
    (``ConceptNode.unread``), so the link is conditional and counts once.
    Bounty of the Luxa's "Otherwise, add {C}{G}{U}" was marked so too: our parser
    reads it (``test_links_record_fixes_part_four.py``)."""
    link = _only(name)
    assert link.conditional
    assert "a condition" in link.unpriced


# invariant: a canary on phase's records, less the card our parser reads now
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "tag"),
    # our parser reads Bounty of the Luxa's ("no counters were removed this way")
    [("Jared Carthalion", "Token")],
)
def test_phase_still_types_these_conditions_as_plain_steps(name, tag):
    """Retires the recovery marks above once phase types the condition
    itself (a ``condition`` on the instruction's own wrapper)."""
    from mtg_utils._card_ir.crosswalk.reads import effect_conditional, tag_of
    from mtg_utils._card_ir.trees import trees_for

    card = test_card(name)
    nodes = [
        (unit, c)
        for tree in trees_for(card)
        for unit in tree.units
        for c in unit.effects
        if tag_of(c.node) == tag
    ]
    marked = [(unit, c) for unit, c in nodes if "a condition" in c.unread]
    assert marked
    assert not any(effect_conditional(unit.node, c.node) for unit, c in marked)


# ── Dan's decisions of 2026-11-30 on the six open readings ─────────────────────


def _early(turn: int, board, plays: int = 1) -> float:
    """``plays`` lands played early on ``turn``: for the n-th, the measured
    share of turns an n-th spare land is in hand, times one mana for the
    stated two turns, in the games reaching ``turn``."""
    two = turn_weights(turn, board, "land")[:EXTRA_LAND_TURNS]
    share = sum(board.spare_land_on(turn, nth) for nth in range(1, plays + 1))
    return share * sum(w for _, w in two) / board.reaches[turn]


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
@pytest.mark.parametrize(
    ("name", "plays"), [("Exploration", 1), ("Azusa, Lost but Seeking", 2)]
)
def test_an_extra_land_play_is_a_land_early_for_two_turns(board, name, plays):
    """Exploration and Azusa (CR 305.2: "continuous effects may increase this
    number"): each of your turns they are out, a land played early, on the
    measured share of that turn a spare land is in hand (``Board.spare_land``:
    1.00 on turn one, 0.51 on turn four), worth one mana for two turns, the
    time until it would have been played anyway (Dan's decision,
    2026-11-30)."""
    card = test_card(name)
    stays = "creature" if "Creature" in card["type_line"] else "other"
    expected = sum(
        weight * _early(turn, board, plays)
        for turn, weight in turn_weights(card["cmc"], board, stays)
    )
    assert _made(name, board) == pytest.approx(expected)
    assert board.spare_land_on(1) > 0.99
    assert board.spare_land_on(4) < board.spare_land_on(2)
    # a second play needs a second spare land, which a hand holds less often
    assert board.spare_land_on(4, 2) < board.spare_land_on(4)


def test_a_land_put_from_hand_by_an_effect_is_a_land_played_early():
    """PuPu UFO's "{T}: You may put a land card from your hand onto the
    battlefield" follows the extra land play's reading: a spare land on the
    measured share, two turns of mana; its {T} waits out summoning sickness
    (CR 302.6)."""
    board = COMMANDER
    expected = sum(
        weight * _early(turn, board)
        for turn, weight in turn_weights(2, board, "creature", wait=1)
    )
    assert _made("PuPu UFO", board) == pytest.approx(expected)


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
def test_a_trigger_on_an_opponents_draw_goes_off_once_a_round_for_each(board):
    """Smothering Tithe: each opponent draws a card on each of their turns
    (CR 504.1: "the active player draws a card"), so the trigger goes off the
    board's opponents a round; the player declines to pay {2} at the one
    condition value (``Board.conditional``: another player's choice is a
    condition, the owner's rulings of 2026-12-02)."""
    link = _link("Smothering Tithe")
    assert (link.rated_by, link.opponent_pays, link.unpriced) == (
        "draws:opponents",
        True,
        (),
    )
    assert _made("Smothering Tithe", board) == pytest.approx(
        board.conditional * board.opponents * turns_out(4, board, "other")
    )


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
def test_a_count_of_opponents_permanents_reads_the_board(board):
    """Dockside Extortionist's "the number of artifacts and enchantments your
    opponents control" reads each board's measured sum over the opponents at
    the turn it is cast (the second review, 2026-11-30: by turn, the measured
    sum, not one opponent's mean times the seats)."""
    link = _link("Dockside Extortionist")
    assert link.counts == "theirs:Artifact+Enchantment"
    on_two = board.their_permanents(frozenset({"Artifact", "Enchantment"}), 2)
    assert on_two == board.their_artifacts_or_enchantments[2]
    assert _made("Dockside Extortionist", board) == pytest.approx(
        on_two * cast_by(2, board)
    )


@pytest.mark.parametrize(
    ("name", "mv"), [("Elvish Archdruid", 3), ("Priest of Titania", 2)]
)
def test_a_count_of_one_creature_type_is_half_your_creatures(name, mv):
    """ "For each Elf you control" (Elvish Archdruid) or "on the battlefield"
    (Priest of Titania): half your creatures, stated (Dan's decision,
    2026-11-30: a deck that runs the card is built on the type), each turn."""
    link = _link(name)
    assert link.counts == "tribe"
    assert not link.unpriced
    board = COMMANDER
    assert _made(name, board) == pytest.approx(
        TRIBE_SHARE
        * board.your_creatures
        * turns_out(mv, board, "mana_creature", wait=1)
    )


def test_any_other_count_stays_one_at_every_use():
    """Crypt of Agadeem counts the black creature cards in your graveyard,
    which no board carries: one, at every use. (Rofellos, Llanowar Emissary's Forests
    are now your lands times the colour's share: Dan's decision,
    2026-11-30.)"""
    card = test_card("Crypt of Agadeem")
    (link,) = [
        link for link in counted_links(card) if link.counted and link.amount is None
    ]
    assert not link.counts
    assert not link.unpriced
    assert _only("Rofellos, Llanowar Emissary").counts == "basic:Forest"


@pytest.mark.parametrize(
    ("name", "mv", "amount"),
    [("Wild Growth", 1, 1), ("Utopia Sprawl", 1, 1), ("Overgrowth", 3, 2)],
)
def test_an_aura_on_the_land_you_choose_adds_to_you_every_turn_it_stays(
    name, mv, amount
):
    """The Aura's controller chooses the land it enchants, so its mana is
    theirs (Dan's decision, 2026-11-30: "Yours, every turn it stays"): once
    each of your turns, on the measured curve for a noncreature permanent."""
    link = _only(name)
    assert (link.whose, link.chosen, link.rated_by) == ("either", True, "enchanted")
    assert _made(name, COMMANDER) == pytest.approx(
        amount * turns_out(mv, COMMANDER, "other")
    )


@pytest.mark.parametrize(
    ("name", "amount"), [("Ashnod's Altar", 2), ("Phyrexian Altar", 1)]
)
def test_a_sacrifice_for_mana_is_used_as_creatures_arrive(name, amount):
    """A mana ability that sacrifices a creature is used at half the rate
    creatures arrive (``Board.arrivals`` times the stated
    ``SACRIFICE_SHARE``), not the standing board (Dan's decisions, 2026-11-30:
    "Only the creatures that arrive"; "Half the arriving creatures")."""
    assert _made(name, COMMANDER) == pytest.approx(
        amount * COMMANDER.arrivals * SACRIFICE_SHARE * turns_out(3, COMMANDER, "rock")
    )


def test_a_sacrifice_of_a_type_the_board_counts_no_arrivals_for_counts_once():
    """Krark-Clan Ironworks sacrifices an artifact; the board counts no
    artifact arrivals, so it counts once."""
    assert _made("Krark-Clan Ironworks", COMMANDER) == pytest.approx(
        2 * cast_by(4, COMMANDER)
    )


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("Sol Ring", "rock"),
        ("Llanowar Elves", "mana_creature"),
        ("Gaea's Cradle", "land"),
        ("Wild Growth", "other"),
        ("Chandra, Flameshaper", "planeswalker"),
        ("Smothering Tithe", "other"),
    ],
)
def test_each_kind_stays_on_its_own_measured_curve(name, kind):
    """Dan's decision, 2026-11-30: "Each kind's own measured curve". A mana
    rock, a mana creature and a land each stay on their own measured curve
    (``Board.survives_rock`` / ``survives_mana_creature`` / ``survives_land``);
    an Aura that adds mana to a land and a Treasure maker on the general
    noncreature curve; a planeswalker (no rock) on its own (Dan's decision of
    the same day, ``Board.survives_planeswalker``)."""
    from mtg_utils._analysis.links.mana_impact import _stays

    card = test_card(name)
    link = _link(name)
    assert _stays(card, link) == kind
    assert COMMANDER.survives_rock == LIMITED.survives_rock


# ── the second review's faults (2026-11-30), each at its mechanism ─────────────


@pytest.mark.parametrize("name", ["Fastbond", "Nissa, Worldwaker"])
def test_an_open_count_names_no_amount(name):
    """Phase writes "any number" as a count no card prints (Fastbond's 255
    extra land plays, Nissa, Worldwaker's search of up to u32's largest value):
    it names no amount. An open number of extra land plays is one spare land
    a turn at the measured share, as Exploration's one play is."""
    link = next(
        link
        for link in counted_links(test_card(name))
        if link.kind in ("land", "land_play")
    )
    assert link.open_count
    assert link.amount is None
    assert _made(name, COMMANDER) < 20
    if name == "Fastbond":
        assert _made(name, COMMANDER) == pytest.approx(_made("Exploration", COMMANDER))


def test_three_extra_land_plays_need_three_spare_lands():
    """Summer Bloom's three extra plays this turn: the first, second and
    third spare land each at its own measured share, less each time."""
    expected = cast_by(2, COMMANDER) * _early(2, COMMANDER, 3)
    assert _made("Summer Bloom", COMMANDER) == pytest.approx(expected)
    assert _made("Summer Bloom", COMMANDER) < 3 * cast_by(2, COMMANDER) * _early(
        2, COMMANDER
    )


@pytest.mark.parametrize("name", ["Alpine Guide", "Molten Man, Inferno Incarnate"])
def test_a_land_lost_when_the_card_leaves_is_lost_then(name):
    """ "When this creature leaves the battlefield, sacrifice a Mountain"
    (Alpine Guide; Molten Man's "a land"): what it fetched counts over the
    turns it stays, the land lost in the share of games it leaves each turn."""
    from mtg_utils._analysis.links.mana import card_land_costs

    costs = card_land_costs(test_card(name))
    assert [(c.when, c.lands) for c in costs] == [("leaves", 1.0)]
    gain = turns_out(3, COMMANDER, "land", wait=1)
    assert 0 < _made(name, COMMANDER) < gain


@pytest.mark.parametrize(
    "name", ["Sutina, Speaker of the Tajuru", "Murasa Rootgrazer", "Edge of Autumn"]
)
def test_a_land_lost_by_another_way_to_use_the_card_is_not_this_uses(name):
    """Sutina's optional attack trigger, Murasa Rootgrazer's separate "{T}:
    Return a basic land", Edge of Autumn's cycling cost: none is paid by the
    use that gives the land."""
    from mtg_utils._analysis.links.mana import card_land_costs

    card = test_card(name)
    assert not card_land_costs(card)
    assert all(link.lands_lost == 0 for link in counted_links(card))
    assert _made(name, COMMANDER) > 0


@pytest.mark.parametrize(
    ("name", "lost"), [("Dreamscape Artist", 1.0), ("Gaea's Balance", 5.0)]
)
def test_a_land_cost_of_the_same_use_is_taken_in_full(name, lost):
    """Dreamscape Artist's "Sacrifice a land" and Gaea's Balance's additional
    cost, "sacrifice five lands", are paid by the use that gives the lands."""
    assert _link(name).lands_lost == lost


@pytest.mark.parametrize(
    ("name", "lands"),
    [("Lotus Vale", 2.0), ("Scorched Ruins", 2.0), ("Coral Atoll", 1.0)],
)
def test_a_lands_own_entering_cost_is_read(name, lands):
    """ "Sacrifice two untapped lands instead" (Lotus Vale, Scorched Ruins: a
    replacement with a cost) and "sacrifice it unless you return an untapped
    Island" (Coral Atoll: an unless cost, paid to keep it) take lands as the
    card enters, as Simic Growth Chamber's "return a land" does."""
    from mtg_utils._analysis.links.mana import card_land_costs

    costs = card_land_costs(test_card(name))
    assert [(c.when, c.lands) for c in costs] == [("enters", lands)]
    assert card_land_costs(test_card("Simic Growth Chamber"))[0].when == "enters"
    assert _made("Coral Atoll", COMMANDER) == pytest.approx(
        _made("Simic Growth Chamber", COMMANDER), abs=1.0
    )


def test_an_upkeep_land_cost_is_paid_each_turn():
    """The Gitrog Monster: "sacrifice The Gitrog Monster unless you sacrifice
    a land" at your upkeep: a land each of your turns it is out."""
    from mtg_utils._analysis.links.mana import card_land_costs

    costs = card_land_costs(test_card("The Gitrog Monster"))
    assert [(c.when, c.lands) for c in costs] == [("turn", 1.0)]


def test_lands_sacrificed_at_the_next_end_step_are_there_one_turn():
    """Will Riker, First in the Field puts two lands onto the battlefield and
    sacrifices them at the next end step: two mana that turn, each turn."""
    link = _link("Will Riker, First in the Field")
    assert link.temporary
    assert _made("Will Riker, First in the Field", COMMANDER) < 10


@pytest.mark.parametrize(
    "name",
    [
        "Gleaming Splendor",
        "Rom and Leeta, Unlikely Pair",
        "On the Trail",
        "Emrakul's Messenger",
    ],
)
def test_a_trigger_on_the_second_card_drawn_reads_the_turns_with_one(name):
    """ "Whenever an opponent draws their second card each turn" has no rate
    the draw step gives (CR 504.1 gives one card a turn): the counted turns do."""
    link = _link(name)
    assert link.rated_by == ""
    assert "the event drawn" not in link.unpriced
    assert 0 < _made(name, LIMITED) < 1.6


@pytest.mark.parametrize(
    ("name", "extra"),
    [
        ("Abundant Growth", 0.0),
        ("Gift of Paradise", 1.0),
        ("Spara's Adjudicators", 0.0),
    ],
)
def test_a_mana_ability_handed_to_a_land_counts_what_it_adds_past_the_lands_own(
    name, extra
):
    """A land taps for one mana of its own: an Aura's "Enchanted land has '{T}:
    Add one mana of any color'" (Abundant Growth) or Spara's Adjudicators'
    "Target land gains '{T}: Add {G}, {W}, or {U}'" changes its colour, no
    extra mana; Gift of Paradise's two mana are one extra."""
    card = test_card(name)
    if extra:
        link = _only(name)
        assert (link.on_land, link.chosen) == (True, True)
        assert _made(name, COMMANDER) == pytest.approx(
            extra * turns_out(card["cmc"], COMMANDER, "other")
        )
    else:
        assert _made(name, COMMANDER) == 0.0


@pytest.mark.parametrize(
    "name",
    ["Imprisoned in the Moon", "Utopia Vow", "Lithoform Blight", "Minimus Containment"],
)
def test_an_aura_that_answers_what_it_enchants_gives_you_no_mana(name):
    """An Aura that takes the enchanted permanent's abilities or types away, or
    keeps it from attacking or blocking, goes on an opponent's permanent: the
    mana it hands that permanent is not its controller's (the lane's own
    reading of Dan's chosen-benefit ruling: a benefit is yours only on an
    object you would choose among your own)."""
    card = test_card(name)
    assert all(not link.chosen for link in card_mana_links(card))
    assert _made(name, COMMANDER) == 0.0


def test_a_tokens_own_death_trigger_waits_for_it_to_die():
    """There and Back Again's Smaug token: "When Smaug dies, create fourteen
    Treasure tokens" goes off only in the share of games it dies."""
    card = test_card("There and Back Again")
    (link,) = [link for link in counted_links(card) if link.own_death]
    # the Treasures alone (the card's number adds its chapter II land, a
    # separate ability: Dan's decision, 2026-11-30)
    assert link_mana(link, card, COMMANDER) < 14 * cast_by(3, COMMANDER)


def test_crew_does_not_hold_back_a_vehicles_own_mana_ability():
    """Cultivator's Caravan's "{T}: Add one mana of any color" works without
    crewing it (crew makes it a creature to attack, CR 702.122a)."""
    assert _link("Cultivator's Caravan").repeatable
    mv = test_card("Cultivator's Caravan")["cmc"]
    assert _made("Cultivator's Caravan", COMMANDER) == pytest.approx(
        turns_out(mv, COMMANDER, "rock")
    )


def test_a_counter_threshold_waits_the_turns_the_counters_take():
    """Replicating Ring puts a night counter on itself each upkeep and makes
    its eight rings once it has eight: once, eight turns after the cast."""
    link = next(
        link
        for link in counted_links(test_card("Replicating Ring"))
        if link.kind == "token"
    )
    assert (link.delay, link.repeatable, link.conditional) == (8, False, False)


@pytest.mark.parametrize(
    ("name", "reason"),
    [
        ("Oath of Lieges", "a condition"),
        ("Undergrowth Recon", "a land card in your graveyard"),
        ("Hithlain Rope", "control passes on"),
    ],
)
def test_a_limit_the_number_cannot_price_counts_once(name, reason):
    """Oath of Lieges' target "who controls more lands than they do", the
    land card Undergrowth Recon needs in your graveyard, Hithlain Rope passing
    to the player on your right: each counts once."""
    assert reason in _link(name).unpriced


def test_an_opponents_choice_of_cards_to_discard_is_taken_off_the_search():
    """Elemental Teachings searches for four lands and an opponent chooses two
    to go to the graveyard: two lands arrive."""
    assert _link("Elemental Teachings").amount == 2


def test_a_cost_needing_a_second_copy_is_paid_as_often_as_one_is_seen():
    """Korlash's grandeur discards another card named Korlash, which a
    Commander deck cannot hold (CR 903.5b), and which a limited game sees
    in the board's share of games."""
    link = next(
        link for link in counted_links(test_card("Korlash, Heir to Blackblade"))
    )
    assert link.needs_copy
    assert _made("Korlash, Heir to Blackblade", COMMANDER) == 0.0
    always = replace(LIMITED, second_copy_seen=1.0)
    assert _made("Korlash, Heir to Blackblade", LIMITED) == pytest.approx(
        LIMITED.second_copy_seen * _made("Korlash, Heir to Blackblade", always)
    )


def test_a_land_that_returns_itself_to_hand_stands_in_for_its_land_drop():
    """Thawing Glaciers fetches a basic land each turn and returns itself to
    your hand: replayed as the land drop, the land it fetched stands in for
    it, so it gives no land past the drop."""
    link = _only("Thawing Glaciers")
    assert link.lands_lost == 1.0
    # its tapped entry apart (``test_links_tapped_entry``)
    assert _made("Thawing Glaciers", COMMANDER, accepts=_plain) == 0.0


def test_an_opponents_choice_to_give_you_tokens_is_their_choice():
    """Terrapact Intimidator: "target opponent may have you create two Lander
    tokens": another player's choice, at the board's one condition value: the
    mana number reads ``opponent_pays`` so since record fixes, part five, fix
    8 (MANA L7b, which read it as a condition, went)."""
    link = _link("Terrapact Intimidator")
    assert (link.conditional, link.opponent_pays) == (False, True)


def test_a_creature_given_for_mana_by_an_instruction_is_a_sacrifice_for_mana():
    """Thomil, the Destroyer's [0]: "You may sacrifice a creature. If you do,
    add {B}{B}{B}": fed at half the creatures that arrive, as an altar is."""
    assert _link("Thomil, the Destroyer").sacrifices == 1


# ── the third pass (2026-11-30) ────────────────────────────────────────────────


@pytest.mark.parametrize(
    "name",
    [
        "Crystal Vein",
        "Dwarven Ruins",
        "Sulfur Vent",
        "Obscura Storefront",
        "Riveteers Overlook",
    ],
)
def test_a_land_that_spends_itself_takes_its_own_mana_with_it(name):
    """A land's own mana counts past the one mana its land drop gives, and a
    land that leaves by its own use ("{T}, Sacrifice this land: Add {C}{C}";
    "When this land enters, sacrifice it. When you do, search … a basic") takes
    its later turns with it: no extra mana, as Evolving Wilds."""
    card = test_card(name)
    sacrificing = [link for link in counted_links(card) if link.lands_lost]
    assert sacrificing
    assert all(link.lands_lost == 1.0 for link in sacrificing)
    # its tapped entry apart (``test_links_tapped_entry``)
    assert _made(name, COMMANDER, accepts=_plain) == 0.0
    assert _made("Evolving Wilds", COMMANDER, accepts=_plain) == 0.0


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
def test_an_upkeep_trigger_first_goes_off_the_turn_after_the_cast(board):
    """Thran Turbine ("At the beginning of your upkeep, you may add {C}{C}"):
    the cast turn's upkeep has passed, so its first mana is the next turn's;
    Karolina Dean's first main phase likewise (a permanent is taken as cast
    in the first main phase)."""
    assert _link("Thran Turbine").step == "Upkeep"
    assert _made("Thran Turbine", board) == pytest.approx(
        2 * turns_out(1, board, "rock", wait=1)
    )
    assert _link("Karolina Dean, Runaway").step == "PreCombatMain"


def test_a_one_shot_tap_ability_of_a_creature_waits_a_turn():
    """Troop of Ponies' "{2}, {T}, Sacrifice this creature: …" can't be
    activated the turn it arrives (CR 302.6)."""
    link = _link("Troop of Ponies")
    profile = uses(link, 1, COMMANDER, "creature")
    assert [turn for turn, _count in profile] == [2]


def test_a_sacrifice_to_fetch_a_land_is_fed_by_half_the_arriving_creatures():
    """Wight of the Reliquary's "{T}, Sacrifice another creature: Search your
    library for a land card": used at half the creatures that arrive, as a
    sacrifice for mana is (Dan's decision, 2026-11-30)."""
    link = _link("Wight of the Reliquary")
    assert link.sacrifices == 1
    rate = COMMANDER.arrivals * SACRIFICE_SHARE
    profile = uses(link, 4, COMMANDER, "creature")
    whole = sum(w for _, w in turn_weights(4, COMMANDER, "creature", wait=1))
    assert sum(c for _, c in profile) == pytest.approx(rate * whole)


def test_mana_on_an_opponents_turn_is_a_timing_not_a_chance():
    """Lavinia, Foil to Conspiracy's "{T}: Add {C}{C}. Activate only during an
    opponent's turn": no main-phase mana of yours (``lasts``), counted once,
    not halved as a condition: the turn after its cast, since its {T} waits
    out summoning sickness (CR 302.6; ``impact.once_after``)."""
    link = _link("Lavinia, Foil to Conspiracy")
    assert (link.lasts, link.conditional) == ("opponent_turn", False)
    assert "mana on an opponent's turn" in link.unpriced
    assert _made("Lavinia, Foil to Conspiracy", COMMANDER) == pytest.approx(
        2
        * sum(
            w
            for _t, w in once_after(
                test_card("Lavinia, Foil to Conspiracy")["cmc"],
                COMMANDER,
                "mana_creature",
                1,
            )
        )
    )


# ── the verification of the third pass (2026-11-30) ────────────────────────────


@pytest.mark.parametrize(
    "name",
    ["Windswept Heath", "Prismatic Vista", "Flood Plain", "Evolving Wilds"],
)
def test_a_fetch_land_spent_by_its_own_tap_is_gone_that_turn(name):
    """A fetch land's own {T} pays for the search, so it gives no mana the turn
    it is used: the land it fetches stands in for it from that turn, no extra
    mana (an untapped fetch) or less (Evolving Wilds' tapped basic)."""
    link = _only(name)
    assert (link.kind, link.tap, link.spends_itself, link.lands_lost) == (
        "land",
        True,
        True,
        1.0,
    )
    # its tapped entry apart (``test_links_tapped_entry``)
    assert _made(name, COMMANDER, accepts=_plain) == 0.0


def test_a_cost_two_abilities_share_is_still_each_ones_own():
    """Escape Tunnel's two abilities both cost "{T}, Sacrifice this land": the
    search still takes the land itself."""
    link = next(
        ln for ln in counted_links(test_card("Escape Tunnel")) if ln.kind == "land"
    )
    assert link.lands_lost == 1.0
    # the found land's tapped entry apart ("lands as played")
    assert _made("Escape Tunnel", COMMANDER, accepts=_plain) == 0.0


@pytest.mark.parametrize(
    "name", ["Lotus Vale", "Balduvian Trading Post", "Soldevi Excavations"]
)
def test_untapped_lands_given_to_enter_are_gone_that_turn(name):
    """ "If this land would enter, sacrifice two untapped lands instead": the
    lands given up must be untapped, so they give no mana that turn; the land's
    extra mana never pays them back."""
    assert all(cost.untapped for cost in card_land_costs(test_card(name)))
    assert _made(name, COMMANDER) == 0.0


def test_scorched_ruins_keeps_one_extra_mana_a_turn():
    """Scorched Ruins ({T}: Add {C}{C}{C}{C}, past its land drop three, less
    the two untapped lands it took): one extra mana each turn it stays."""
    card = test_card("Scorched Ruins")
    link = _link("Scorched Ruins")
    assert link.amount == 4
    # three past the land drop a turn, two of them the lands it took
    assert mana_made(card, COMMANDER) == pytest.approx(
        link_mana(link, card, COMMANDER) / 3, rel=0.02
    )


def test_a_back_face_of_a_land_is_the_same_land():
    """Havengul Laboratory's back face's mana is the same land's, past the
    same land drop: no extra mana."""
    links = [
        ln
        for ln in card_mana_links(test_card("Havengul Laboratory // Havengul Mystery"))
        if ln.back_face
    ]
    assert links
    assert _made("Havengul Laboratory // Havengul Mystery", COMMANDER) == 0.0


def test_an_upkeep_count_waits_once():
    """Replicating Ring's eighth night counter comes on the eighth upkeep after
    the cast: the delay already starts the turn after, so the step adds no
    wait."""
    link = next(
        ln for ln in counted_links(test_card("Replicating Ring")) if ln.kind == "token"
    )
    assert (link.step, link.delay) == ("Upkeep", 8)
    profile = uses(link, 3, COMMANDER)
    assert [turn for turn, _count in profile] == [11]


def test_any_players_attack_needs_no_summoning_sickness_wait():
    """Avatar Roku, Firebender's "Whenever a player attacks" needs no attack
    of its own (CR 302.6 binds only the creature's own {T} abilities and its
    own attacks); Zhentarim Bandit's "Whenever this creature attacks" waits a
    turn, and Captain Lannery Storm's does not: it has haste (CR 702.10b)."""
    assert not _link("Avatar Roku, Firebender").sick
    assert _link("Zhentarim Bandit").sick
    assert not _link("Captain Lannery Storm").sick


# ── a land given up named by its land type (2026-11-30) ────────────────────────


def test_a_land_type_given_up_is_a_land_spent():
    """Knight of the Reliquary's "{T}, Sacrifice a Forest or Plains: Search
    your library for a land card, put it onto the battlefield": a land type
    names a land (CR 205.3i: "Lands have their own unique set of subtypes;
    these subtypes are called land types"), so the cost spends a land and the
    use takes one; the death whitelist keeps its narrower read. The Forest
    can be tapped for mana before the ability is activated (CR 605.3a: a mana
    ability "whenever they have priority"), so each use still nets the one
    mana of the untapped land it fetches that turn."""
    from mtg_utils._analysis.links.deaths import ability_blockers
    from mtg_utils._card_ir.trees import trees_for

    card = test_card("Knight of the Reliquary")
    link = _only("Knight of the Reliquary")
    assert (link.kind, link.spends, link.lands_lost) == ("land", (("lands", 1),), 1.0)
    assert "a sacrifice that names a type or quality" not in link.unpriced
    assert link.repeatable
    (tree,) = trees_for(card)
    unit = next(u for u in tree.units if u.kind == "Activated")
    assert "a sacrifice that names a type or quality" in ability_blockers(tree, unit)
    # one mana on each turn of use, never more: well under the 7.45 it scored
    # when the Forest was not read as a land
    assert 0 < mana_made(card, COMMANDER) < 2.5


@pytest.mark.parametrize(
    ("name", "when"), [("Alpine Guide", "leaves"), ("Larval Scoutlander", None)]
)
def test_a_land_named_with_a_type_or_beside_another_kind_is_one_land(name, when):
    """Alpine Guide's "When this creature leaves the battlefield, sacrifice a
    Mountain" takes a land as it leaves; Larval Scoutlander's "sacrifice a
    land or a Lander" is still the one land given (stated)."""
    card = test_card(name)
    if when:
        assert [(c.when, c.lands) for c in card_land_costs(card)] == [(when, 1.0)]
    else:
        assert _only(name).lands_lost == 1.0


def test_landfall_mana_comes_at_the_land_drop_rate():
    """Lotus Cobra's "Whenever a land you control enters, add one mana of any
    color": each of your turns it is out, at the share of turns you play a
    land (Dan's decision, 2026-11-30; ``impact/land_drop.py``), from the turn
    after the cast: cast on curve, the cast turn's land paid for it."""
    link = _only("Lotus Cobra")
    assert (link.landfall, link.repeatable, link.unpriced) == (True, True, ())
    expected = sum(
        weight * COMMANDER.land_drop_on(turn)
        for turn, weight in turn_weights(2, COMMANDER, "mana_creature", wait=1)
    )
    assert _made("Lotus Cobra", COMMANDER) == pytest.approx(expected)


def test_raid_mana_reads_the_counted_share_of_its_casts():
    """Mardu Warshrieker's "Raid — When this creature enters, if you attacked
    this turn, add {R}{W}{B}": its player casts it on a turn with an attack, .37 of the
    casts on turn 2 and .86 on turn 4 (``turn_events``): 3 x .669 by hand."""
    link = _link("Mardu Warshrieker")
    assert link.conditional
    assert link.own_condition
    got = mana_made(test_card("Mardu Warshrieker"), im.LIMITED)
    assert got == pytest.approx(2.025, abs=0.01)  # from the code


@pytest.mark.parametrize(
    ("name", "counts"),
    [
        ("Jeska's Will", "their_hand"),
        ("Selvala, Heart of the Wilds", "power:yours"),
        ("Cabal Coffers", "basic:Swamp"),
        ("Nykthos, Shrine to Nyx", "devotion"),
        ("Bloom Tender", "colours:out"),
    ],
)
def test_a_count_the_board_carries_by_turn_is_read(name, counts):
    """Dan's decision, 2026-11-30: counts the board did not carry (an
    opponent's hand, your lands, the greatest power) are read by turn; a
    count of one basic land type is your lands times the colour's share (one
    over the card's colours, with no deck in hand); devotion and the colours
    among your permanents by a stated proxy. None reads "one, once" now."""
    from mtg_utils._analysis.links.mana_impact import (
        BASIC_LAND_SHARE,
        _amount,
        colour_share,
    )

    card = test_card(name)
    (link,) = [link for link in counted_links(card) if link.counts == counts]
    assert not any("counted off the board" in word for word in link.unpriced)
    turn = 6
    expected = {
        "their_hand": COMMANDER.on_turn(COMMANDER.their_hand, turn),
        # Selvala is a creature: there is always one of yours while she is out
        "power:yours": COMMANDER.on_turn(COMMANDER.your_greatest_power, turn),
        "basic:Swamp": COMMANDER.on_turn(COMMANDER.your_lands, turn)
        * BASIC_LAND_SHARE
        * colour_share(card),
        "devotion": COMMANDER.devotion_per_land
        * COMMANDER.on_turn(COMMANDER.your_lands, turn)
        * colour_share(card),
        "colours:out": float(max(1, len(card.get("color_identity") or ()))),
    }[counts]
    assert _amount(link, COMMANDER, turn, card) == pytest.approx(expected)
    assert _made(name, COMMANDER) > 0


def test_a_raid_treasure_is_its_controllers_own_condition():
    """Heartless Pillage's raid Treasure: the mana link reads whose the
    condition is as the removal link does."""
    link = _only("Heartless Pillage")
    assert link.conditional
    assert link.own_condition


def test_a_basic_land_count_reads_the_deck_where_one_is_known():
    """Cabal Coffers' Swamps: the deck's share of lands that are Swamps where
    the deck is known (``ManaDeck``), else the stated 0.6 of a deck's lands
    times the card's colour share."""
    from mtg_utils._analysis.links.mana_impact import (
        BASIC_LAND_SHARE,
        ManaDeck,
        _amount,
    )

    card = test_card("Cabal Coffers")
    (link,) = [link for link in counted_links(card) if link.counts == "basic:Swamp"]
    lands = COMMANDER.on_turn(COMMANDER.your_lands, 6)
    assert _amount(link, COMMANDER, 6, card) == pytest.approx(lands * BASIC_LAND_SHARE)
    deck = ManaDeck(basic_shares={"Swamp": 0.9}, colours=1)
    assert _amount(link, COMMANDER, 6, card, deck) == pytest.approx(lands * 0.9)
    assert mana_made(card, COMMANDER, deck=deck) > mana_made(card, COMMANDER)
