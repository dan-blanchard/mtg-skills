"""The mana number (``_analysis.links.mana_impact``) on real cards (ADR-0056):
the extra mana a card is expected to give its controller over a game, beyond
their land drops. Each test recomputes a card's number from the board's own
inputs, so what is pinned is the arithmetic for each kind and rule, never a
constant a board sets."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._analysis.links.impact import (
    COMMANDER,
    LIMITED,
    cast_by,
    leave_turns,
    turn_weights,
    turns_out,
)
from mtg_utils._analysis.links.mana_impact import (
    EXTRA_LAND_TURNS,
    LAND_DROP,
    SACRIFICE_SHARE,
    TRIBE_SHARE,
    UNCOUNTED,
    counted_links,
    link_mana,
    mana_impact,
    mana_made,
    uses,
)
from mtg_utils.testkit import test_card

BOARDS = [LIMITED, COMMANDER]


def _made(name: str, board=LIMITED, **kwargs) -> float:
    return mana_made(test_card(name), board, **kwargs)


def _link(name: str):
    """The link the card's number comes from (on limited's board)."""
    _value, link = mana_impact(test_card(name), LIMITED)
    assert link is not None, name
    return link


def _only(name: str):
    """The card's one counted link, whatever it is worth."""
    (link,) = counted_links(test_card(name))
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
    it is out (CR 606.3: one loyalty ability a turn); each Powerstone taps for
    {C} from the next turn on (CR 111.10h), its mana restricted, which the
    number counts and the link carries for the row."""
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
        for turn, weight in turn_weights(4, board, "other")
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
    """A gift's Treasure goes to an opponent (CR 702.174h): not the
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
    (link,) = counted_links(test_card(name))
    return link


def test_a_paired_land_sacrifice_happens_as_often_as_its_search():
    """Springbloom Druid: "you may sacrifice a land. If you do, search …
    two basic lands": the sacrifice comes with the search, at its stated
    chance, so the card is one land up when it is used."""
    assert _made("Springbloom Druid", COMMANDER) == pytest.approx(
        COMMANDER.conditional * turns_out(3, COMMANDER, "land", wait=1)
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
    ],
)
def test_a_back_face_reached_by_transforming_counts_nothing(name):
    """CR 712.8: a transforming card's faces each have their own
    characteristics, and it enters front face up. When it turns is a
    condition the read does not follow, so the conservative rule counts its
    back face's mana not at all."""
    card = test_card(name)
    assert any(link.back_face for link in counted_links(card))
    assert mana_made(card, COMMANDER) == 0.0


def test_a_modal_double_faced_lands_face_is_a_land_drop():
    """A modal double-faced card's land face is played as the land drop (CR
    712.8; either face can be played), so its own mana is the drop's."""
    card = test_card("Strength of the Harvest // Haven of the Harvest")
    assert not any(link.back_face for link in counted_links(card))
    assert mana_made(card, COMMANDER) == 0.0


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


def test_a_cost_paid_in_counters_it_enters_with_x_of_is_bounded_by_x():
    """Crystalline Crawler enters with a +1/+1 counter for each colour spent
    to cast it: a count read as ``costs.X_COST_VALUE`` uses."""
    assert _only("Crystalline Crawler").counter_uses == -1
    assert _made("Crystalline Crawler", COMMANDER) == pytest.approx(
        X_COST_VALUE * cast_by(4, COMMANDER)
    )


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
    (``impact.leave_turns``, the measured survival curve), never surely."""
    link = _link("Ancient Adamantoise")
    assert link.own_death
    left = sum(share for _turn, share in leave_turns(8, COMMANDER, "creature"))
    assert 0 < left < cast_by(8, COMMANDER)
    assert _made("Ancient Adamantoise", COMMANDER) == pytest.approx(10 * left)


@pytest.mark.parametrize(
    "name",
    ["Bounty of the Luxa", "Jared Carthalion"],
)
def test_a_condition_phase_drops_is_read_from_the_recovery_mark(name):
    """Bounty of the Luxa's "Otherwise, add {C}{G}{U}" and Jared Carthalion's
    "If that card was all colors, … create two Treasure tokens" are typed as
    plain steps; the recovery stage marks them (``ConceptNode.unread``), so
    the link is conditional and counts once."""
    link = _only(name)
    assert link.conditional
    assert "a condition" in link.unpriced


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "tag"),
    [("Bounty of the Luxa", "Mana"), ("Jared Carthalion", "Token")],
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


def _early(turn: int, board) -> float:
    """A land played early on ``turn``: the measured spare-land share times
    one mana for the stated two turns, in the games reaching ``turn``."""
    two = turn_weights(turn, board, "land")[:EXTRA_LAND_TURNS]
    return board.spare_land_on(turn) * sum(w for _, w in two) / board.reaches[turn]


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
        weight * plays * _early(turn, board)
        for turn, weight in turn_weights(card["cmc"], board, stays)
    )
    assert _made(name, board) == pytest.approx(expected)
    assert board.spare_land_on(1) == 1.0
    assert board.spare_land_on(4) < board.spare_land_on(2)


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
    board's opponents a round; the player declines to pay {2} at the board's
    stated share for another player's choice (``Board.conditional``; Dan's
    decision, 2026-11-30: "Each opponent draws once a turn; half pay")."""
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
    opponents control" reads each board's measured count (one opponent's
    artifacts or enchantments, times the opponents)."""
    link = _link("Dockside Extortionist")
    assert link.counts == "theirs:Artifact+Enchantment"
    assert _made("Dockside Extortionist", board) == pytest.approx(
        board.opponents * board.their_artifacts_or_enchantments * cast_by(2, board)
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


def test_any_other_count_stays_one_once():
    """Rofellos counts the Forests you control, which no board carries: one,
    once."""
    link = _only("Rofellos, Llanowar Emissary")
    assert not link.counts
    assert _made("Rofellos, Llanowar Emissary", COMMANDER) == pytest.approx(
        UNCOUNTED * cast_by(2, COMMANDER)
    )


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
        ("Chandra, Flameshaper", "other"),
        ("Smothering Tithe", "other"),
    ],
)
def test_each_kind_stays_on_its_own_measured_curve(name, kind):
    """Dan's decision, 2026-11-30: "Each kind's own measured curve". A mana
    rock, a mana creature and a land each stay on their own measured curve
    (``Board.survives_rock`` / ``survives_mana_creature`` / ``survives_land``);
    an Aura that adds mana to a land, a planeswalker (no rock) and a Treasure
    maker on the general noncreature curve. The removal number's curves are
    untouched."""
    from mtg_utils._analysis.links.mana_impact import _stays

    card = test_card(name)
    link = _link(name)
    assert _stays(card, link) == kind
    assert COMMANDER.survives_rock == LIMITED.survives_rock
