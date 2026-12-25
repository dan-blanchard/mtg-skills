"""The life number (ADR-0070's amendment "the life number"): the life a card
moves over a game, per seen copy, in three parts kept apart (yours, your
opponents', everyone's) and the "any target" life apart from them, read on
real cards from the testkit through the public entry ``life_moved``. Nothing
in the tuner reads it yet."""

from __future__ import annotations

import ast
import inspect

import pytest

from mtg_utils._analysis.links import draw_impact, life_impact
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import (
    BOARDS,
    BRAWL,
    _figure,
    arrival_class,
    printed_value,
    stays_as,
)
from mtg_utils._analysis.links.life_impact import (
    CHOICE,
    COMBAT,
    UNSIZED,
    counted_links,
    life_moved,
)
from mtg_utils._analysis.links.mana_impact import count_on
from mtg_utils.testkit import test_card

COMMANDER = BOARDS["commander"]
LIMITED = BOARDS["limited"]
SHARE = float(_figure("delivered_share", "value"))
CONDITION = float(_figure("condition", "value"))


def _moved(name: str, board=COMMANDER) -> life_impact.LifeMoved:
    return life_moved(test_card(name), board)


def _cast(name: str, board=COMMANDER, mana: float | None = None) -> float:
    """The share of seen copies cast (``impact.cast_by``'s rule, assembled
    here from the board's measured arrival and reach), at the card's mana
    value or at ``mana`` where a one-shot use asks more than the card."""
    card = test_card(name)
    mv = printed_value(card) if mana is None else mana
    cls = arrival_class(stays_as(card))
    return sum(
        share * board.reaches[turn]
        for turn, share in board.arrival.turns(mv, board.reaches, cls)
        if turn < len(board.reaches)
    )


@pytest.mark.parametrize(
    ("name", "part", "low", "high"),
    [
        # "Whenever this token attacks, you gain 1 life": made .83 times a seen copy, each
        # out 2.7 of its later turns made on turn 3, 2.2 on turn 4, .42 attacks a turn
        ("Moseo, Vein's New Dean", "yours", 0.6, 0.66),
        ("Send in the Pest", "yours", 0.52, 0.58),
        # "Whenever you cast a noncreature spell, this token deals 1 damage to each
        # opponent": 1.4 a token of turn 3 (.06 to .12 on theirs, .33 to .44 on yours)
        ("Cornered by Black Mages", "theirs", 0.62, 0.7),
    ],
)
def test_a_tokens_own_trigger_goes_off_over_the_tokens_stay(name, part, low, high):
    got = _moved(name, LIMITED)
    assert low < getattr(got, part) < high


# ── the reading rules ─────────────────────────────────────────────────────────


def test_a_drain_is_one_use_counted_on_each_side():
    """Kokusho, the Evening Star: "When Kokusho dies, each opponent loses 5
    life. You gain life equal to the life lost this way." One use: the gain
    is the loss over every opponent it reached, at the loss's own uses."""
    moved = _moved("Kokusho, the Evening Star")
    assert moved.theirs > 0
    assert moved.yours == pytest.approx(moved.theirs)
    assert moved.reach == COMMANDER.opponents


def test_each_opponent_is_added_over_the_opponents():
    """ "each opponent loses 5 life": THEIRS is added over the opponents a
    use reaches, three on the Commander board, one on limited; the same uses
    per opponent on both (Kokusho's dies trigger, once)."""
    commander = _moved("Kokusho, the Evening Star")
    limited = _moved("Kokusho, the Evening Star", LIMITED)
    assert (commander.reach, limited.reach) == (3, 1)
    per_use = {
        name: moved.theirs / (5 * moved.reach)
        for name, moved in (("commander", commander), ("limited", limited))
    }
    assert 0 < per_use["commander"] < 1
    assert 0 < per_use["limited"] < 1


def test_target_player_loss_is_one_opponent():
    """Sovereign's Bite: "Target player loses 3 life and you gain 3 life": a
    player its controller picks, read as one opponent for the loss (the
    owner's ruling G12), on the Commander board too; the drain's halves equal.
    Hand recomputation: 3 life x the share of seen copies cast (the board's
    measured arrival and reach) x the stated delivered share."""
    moved = _moved("Sovereign's Bite")
    assert moved.reach == 1
    assert moved.theirs == pytest.approx(moved.yours)
    hand = 3 * _cast("Sovereign's Bite") * SHARE
    assert hand == pytest.approx(moved.yours, rel=1e-9)
    assert 1.89 < moved.yours < 2.01  # repinned: hold's level (slice H)


def test_any_target_damage_is_aimed_not_theirs():
    """Lightning Helix: "deals 3 damage to any target and you gain 3 life":
    the damage is the alternative of the removal number's reading of the same
    use (a creature it kills), so it is AIMED, never THEIRS."""
    moved = _moved("Lightning Helix")
    assert moved.theirs == 0
    assert moved.aimed == pytest.approx(moved.yours)
    assert moved.aimed > 0


def test_each_player_is_everyones():
    """Sulfuric Vortex: "At the beginning of each player's upkeep, this
    enchantment deals 2 damage to that player": every player, you among
    them, so EVERYONE'S (per player), neither yours nor theirs."""
    moved = _moved("Sulfuric Vortex")
    assert moved.everyone < 0
    assert (moved.yours, moved.theirs, moved.aimed) == (0, 0, 0)


def test_a_payment_is_yours_at_the_abilitys_own_uses():
    """Greed: "{B}, Pay 2 life: Draw a card." The life is the life number's,
    negative, paid in full at each use (a cost, no delivered share), and its
    uses are the card-draw number's own for the same ability: the cap the life
    the board can spare puts on them is read once, by the shared
    ``impact.paced``, never again here."""
    card = test_card("Greed")
    moved = life_moved(card, COMMANDER)
    (draw,) = card_draw_links(card)
    profile = draw_impact.uses(draw, printed_value(card), COMMANDER, stays_as(card))
    draws_uses = sum(count for _turn, count in profile)
    assert moved.yours == pytest.approx(-2 * draws_uses, rel=1e-9)
    assert -2.00 < moved.yours < -1.69  # repinned: hold's level (slice H)


def test_a_chosen_use_whose_life_is_all_it_moves_is_worth_no_less_than_declining():
    """Sewer Rats: "{B}, Pay 1 life: This creature gets +1/+0 until end of
    turn": its controller's choice, and no other family's link sits on the
    ability, so the use is worth no less than declining it
    (``mana_impact.chooses``' rule): 0, where Greed's payment, which buys a
    card the card-draw number counts, stays negative."""
    assert _moved("Sewer Rats").yours == 0
    assert _moved("Greed").yours < 0


def test_a_payment_one_arm_of_a_choice_reads_no_loss():
    """Sylvan Library: "For each of those cards, pay 4 life or put the card
    on top of your library": the payer's choice, read at the arm that loses
    no life, as the card-draw number reads the put-back."""
    moved = _moved("Sylvan Library")
    assert moved.yours == 0
    assert (CHOICE, "PayLife") in moved.left


def test_a_counted_amount_is_read_at_the_boards_count():
    """Corrupt: "deals damage to any target equal to the number of Swamps you
    control. You gain life equal to the damage dealt this way": the Swamps
    are the board's count on the turn of each cast (``mana_impact.count_on``),
    and the gain the damage's. Hand recomputation: for each turn a copy is
    cast (the board's arrival and reach), that turn's Swamps, times the
    stated delivered share."""
    card = test_card("Corrupt")
    moved = life_moved(card, COMMANDER)
    (damage,) = [link for link in counted_links(card) if link.route == "damage"]
    assert damage.board_count.startswith("basic:")
    mv = printed_value(card)
    cls = arrival_class(stays_as(card))
    hand = SHARE * sum(
        share
        * COMMANDER.reaches[turn]
        * count_on(damage.board_count, COMMANDER, turn, card)
        for turn, share in COMMANDER.arrival.turns(mv, COMMANDER.reaches, cls)
        if turn < len(COMMANDER.reaches)
    )
    assert moved.aimed == pytest.approx(hand, rel=1e-9)
    assert moved.yours == pytest.approx(moved.aimed)


def test_an_amount_counted_off_the_board_reads_nothing():
    """The One Ring: "you lose 1 life for each burden counter on The One
    Ring": a count no board carries reads nothing, with its word; that it is a count
    keeps no use back."""
    card = test_card("The One Ring")
    moved = life_moved(card, COMMANDER)
    (link,) = counted_links(card)
    assert life_impact.held_back(link, COMMANDER) == ()
    assert moved.yours == 0
    assert (life_impact.UNREAD_AMOUNT, link.verb) in moved.left


# invariant: lifelink keeps its word; the card whose trigger is read now left the list
@pytest.mark.parametrize("name", ["Vampire Nighthawk"])
def test_life_that_waits_on_combat_damage_is_not_sized(name):
    """Lifelink (CR 702.15b): the life of the damage itself reads 0 with its status (a
    trigger on combat damage is read: ``test_links_combat_life.py``)."""
    moved = _moved(name)
    assert (moved.yours, moved.theirs, moved.everyone, moved.aimed) == (0, 0, 0, 0)
    assert any(status == COMBAT for status, _verb in moved.left)


def test_doubling_your_life_reads_your_life_and_setting_theirs_is_left():
    """Beacon of Immortality: "Double target player's life total": aimed at
    you, you gain your life total on that turn (``Board.your_life``). Sorin
    Markov's "[-3]: Target opponent's life total becomes 10": the board
    carries no opponent's life, so it is left, marked."""
    beacon = _moved("Beacon of Immortality")
    assert beacon.yours > 0
    assert beacon.yours < max(COMMANDER.your_life)
    sorin = _moved("Sorin Markov")
    assert (UNSIZED, "SetLifeTotal") in sorin.left


def test_an_upkeep_gain_repeats_on_your_turns_out():
    """Fountain of Renewal: "At the beginning of your upkeep, you gain 1
    life": each of your upkeeps the artifact is out, from the turn after it
    is cast (the cast turn's upkeep has passed, CR 603.2b). Hand
    recomputation from the board's arrival, reach and stay."""
    card = test_card("Fountain of Renewal")
    moved = life_moved(card, COMMANDER)
    hand = _upkeeps_out(card, COMMANDER) * SHARE
    assert moved.yours == pytest.approx(hand, rel=1e-9)
    assert 3.0 < moved.yours < 3.4


def _upkeeps_out(card: dict, board) -> float:
    """Your upkeeps a permanent is out after the turn it is cast: for each
    turn a copy arrives (``Board.arrival``), each later turn the game reaches
    (``Board.reaches``) times the share of such permanents still out
    (``impact._still_out``, the board's measured stay)."""
    from mtg_utils._analysis.links.impact import _still_out

    mv = printed_value(card)
    stays = stays_as(card)
    total = 0.0
    for cast, share in board.arrival.turns(mv, board.reaches, arrival_class(stays)):
        for turn in range(cast + 1, len(board.reaches)):
            total += (
                share
                * board.reaches[turn]
                * _still_out(board, stays, turn - cast, cast, mv)
            )
    return total


def test_an_either_or_weighs_its_arms():
    """Feed the Clan: "You gain 5 life. Ferocious — You gain 10 life instead
    if you control a creature with power 4 or greater." The arm the
    condition gives at its counted share of the cast's turns, the other at the rest
    (``outcomes.combine``)."""
    moved = _moved("Feed the Clan")
    ferocious = 0.3732  # over a two-drop's casts on Commander
    hand = _cast("Feed the Clan") * SHARE * (10 * ferocious + 5 * (1 - ferocious))
    assert moved.yours == pytest.approx(hand, rel=1e-3)
    assert 4.3 < moved.yours < 4.65  # repinned: hold's level (slice H)


def test_a_drawback_is_taken_as_it_is():
    """Phyrexian Arena: "At the beginning of your upkeep, you draw a card and
    lose 1 life": a mandatory loss keeps its sign over the card's abilities
    (the summing rule with no floor)."""
    assert _moved("Phyrexian Arena").yours < 0


def test_the_code_holds_no_input_number_of_its_own():
    """Every number the life number reads comes from the data file or the
    ``Board``: the module's only numeric literals are 0 and 1."""
    tree = ast.parse(inspect.getsource(life_impact))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


# ── fix round 1 ───────────────────────────────────────────────────────────────


def test_a_payment_that_buys_tokens_is_not_floored():
    """Westvale Abbey: "{5}, {T}, Pay 1 life: Create a 1/1 white and black
    Human Cleric creature token." The use is its controller's choice, but it
    buys a token the token count reads on the same ability (the floor reads
    the token links by their unit's ability key), so the payment keeps its
    sign; the back face's lifelink, left unsized, stands in for nothing.
    Hand recomputation: 1 life at the one use the ability is read at (its
    activation held once), on the turn its five mana are there: the share of
    seen copies cast by the board's arrival at mana value 5 (a one-shot that
    asks more mana than its card keeps the dearer card's arrival)."""
    card = test_card("Westvale Abbey // Ormendahl, Profane Prince")
    assert "Westvale Abbey|tap" in life_impact.body_links_by_ability(card)
    moved = life_moved(card, COMMANDER)
    assert moved.yours == pytest.approx(-_cast(card["name"], mana=5), rel=1e-9)
    assert -0.9 < moved.yours < -0.75


def test_a_chosen_payment_that_buys_only_tokens_is_not_floored():
    """G'raha Tia, Scion Reborn: "Whenever you cast a noncreature spell, you
    may pay X life, where X is that spell's mana value. If you do, create a
    1/1 colorless Hero creature token …". A use its controller may decline,
    whose only other link is the token count's: the floor reads that token
    link by its unit's ability key, so the payment keeps its sign."""
    card = test_card("G'raha Tia, Scion Reborn")
    (pay,) = [link for link in counted_links(card) if link.route == "pay"]
    assert pay.ability in life_impact.body_links_by_ability(card)
    assert life_moved(card, COMMANDER).yours < 0


def test_a_mandatory_drawback_on_an_unrated_trigger_keeps_its_sign():
    """City of Brass: "Whenever this land becomes tapped, it deals 1 damage
    to you." A value below zero is a drawback the card brings, added, never dropped. By
    hand on Commander: 4.27 turns it is there, tapped on .61 of them (the mana spent a
    turn over the lands you have, ``data/turn_events.json``), times the delivered
    share."""
    moved = _moved("City of Brass")
    assert -2.7 < moved.yours < -2.25


def test_a_leave_loss_is_counted_beside_the_gain():
    """Illusions of Grandeur: "When this enchantment enters, you gain 20 life.
    When this enchantment leaves the battlefield, you lose 20 life." The
    leave loss, a trigger with no rate, is added to the gain at the board's
    event share, never weighed against it."""
    card = test_card("Illusions of Grandeur")
    moved = life_moved(card, COMMANDER)
    gain = 20 * _cast("Illusions of Grandeur") * SHARE
    assert 0 < moved.yours < gain - 1


def test_a_payment_is_paid_as_often_as_the_tokens_it_buys():
    """Elenda and Azor: "At the beginning of each end step, you may pay 4
    life. If you do, create a number of 1/1 … tokens … equal to the number
    of cards you've drawn this turn." The token count reads the maker on
    your own turns only (``BodyLink.once_a_round``); the payment is read at
    the same uses, so it is paid once a round, not at every end step."""
    card = test_card("Elenda and Azor")
    (pay,) = [link for link in counted_links(card) if link.route == "pay"]
    assert pay.turns == ""
    moved = life_moved(card, COMMANDER)
    assert -12 < moved.yours < -4


def test_target_player_or_planeswalker_damage_is_theirs():
    """Goblin Bomb: "… It deals 20 damage to target player or
    planeswalker." No creature can be its target, so the removal number reads
    no alternative of the use: THEIRS, one opponent (the coordinator's G175),
    where "any target" damage stays AIMED (Lightning Bolt)."""
    bomb = _moved("Goblin Bomb")
    assert (bomb.aimed, bomb.reach) == (0, 1)
    assert bomb.theirs > 0
    bolt = _moved("Lightning Bolt")
    assert (bolt.theirs, bolt.aimed > 0) == (0, True)


def test_each_players_upkeep_damage_is_once_a_round_per_player():
    """Sulfuric Vortex: "At the beginning of each player's upkeep, this
    enchantment deals 2 damage to that player": each player takes 2 once a
    round, so EVERYONE'S per player is 2 a round over the turns the
    enchantment is out, not 2 times the players."""
    moved = _moved("Sulfuric Vortex")
    assert -4.72 < moved.everyone < -4.47  # repinned: hold's level (slice H)


def test_an_alternative_cost_of_life_is_paid_on_every_cast():
    """Snuff Out: "If you control a Swamp, you may pay 4 life rather than pay
    this spell's mana cost." A cost is paid as the spell is cast (CR 601.2h):
    4 life at the share of seen copies cast, no delivered share."""
    moved = _moved("Snuff Out")
    assert moved.yours == pytest.approx(-4 * _cast("Snuff Out"), rel=1e-9)


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_the_damaged_creatures_controller_is_not_the_card_exiled_before_it(board):
    """CR 109.4: a card in your graveyard has no controller, so "that
    creature's controller" after exiling one is still the creature's."""
    got = life_moved(test_card("Heated Argument"), board)
    assert got.yours == 0
    assert 0.5 < got.theirs < 2


# invariant: the base read them so too; the first mend skipped the card
def test_that_player_whose_graveyard_was_exiled_is_the_opponent():
    from mtg_utils._analysis.links.life import card_life_links

    lk = next(
        x
        for x in card_life_links(test_card("Disciple of Perdition"))
        if x.whose == "controller_of"
    )
    assert lk.target_side == "opponents"


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .583 casts a seen copy x (.3 with no land drop x 1 + .7 x 3): "3 damage to
        # that creature" is no player's (CR 608.2c)
        ("Searing Blaze", 1.2, 1.6),
        # the control: "that player loses 2 life instead", a conditional arm of its own
        ("Vengeance Mission", 1.0, 1.5),
        # the control: "then loses 5 life", the player named three clauses before
        ("Cruel Ultimatum", 0.7, 2.2),
    ],
)
def test_the_damage_to_that_creature_is_no_players(
    name: str, low: float, high: float
) -> None:
    got = life_impact.life_moved(test_card(name), BRAWL)
    assert low <= got.theirs <= high
