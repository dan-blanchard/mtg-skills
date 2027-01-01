"""The impact number (``_analysis.links.impact``) on real cards (ADR-0056).
The tests pin what the arithmetic orders, never a number a constant sets."""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from mtg_utils._analysis.links.cast_turn import sweep_cast_turn
from mtg_utils._analysis.links.deaths import (
    card_death_links,
    card_death_waits,
    card_leave_links,
    feeds,
)
from mtg_utils._analysis.links.impact import (
    BOARDS,
    BRAWL,
    COMMANDER,
    LIMITED,
    board_under,
    card_link_impact,
    cast_by,
    cast_value,
    counted_links,
    impact,
    inputs,
    kept_away,
    link_impact,
    per_use,
    timed,
    turn_weights,
    turns_out,
    uses,
)
from mtg_utils._analysis.links.impact import on_curve as _on_curve
from mtg_utils.testkit import test_card

# The mechanics below are read on curve (``impact.ON_CURVE``): when a card comes
# out is the arrival tables' own concern, checked in ``test_links_arrival.py``
# against E29 and E28 (round 16).
LIMITED = _on_curve(LIMITED)
BRAWL = _on_curve(BRAWL)
COMMANDER = _on_curve(COMMANDER)


def _theirs(name: str, *, dies: bool = True) -> float:
    return impact(test_card(name), COMMANDER, "theirs", dies=dies)[0]


def _yours(name: str) -> float:
    return impact(test_card(name), COMMANDER, "yours", dies=True)[0]


@pytest.mark.parametrize(
    ("more", "less"),
    [
        # every creature against one
        ("Wrath of God", "Doom Blade"),
        # one side's creatures small enough against one creature
        ("Massacre Wurm", "Doom Blade"),
        # each opponent against one opponent
        ("Fleshbag Marauder", "Cruel Edict"),
        # 13 damage against 2 to each creature
        ("Blasphemous Act", "Pyroclasm"),
    ],
)
def test_more_creatures_dying_is_more_impact(more, less):
    assert _theirs(more) > _theirs(less) > 0


def test_a_one_sided_sweep_kills_none_of_yours():
    assert _yours("Massacre Wurm") == 0
    assert _yours("Wrath of God") > 0


def test_an_exile_is_no_death_and_is_a_leave():
    assert _theirs("Swords to Plowshares") == 0
    assert _theirs("Swords to Plowshares", dies=False) > 0


def test_your_own_outlet_kills_yours_and_none_of_theirs():
    """Viscera Seer sacrifices your creatures each turn, and no more of them
    than you ever have."""
    assert _theirs("Viscera Seer") == 0
    out = turns_out(1, COMMANDER, "creature")
    ever = COMMANDER.your_creatures + COMMANDER.arrivals * out
    # on its measured share of the turns it is out (E28: an ability with
    # another cost, ``Board.use_rate``), and a creature is out fewer turns
    # than the game has
    rate = COMMANDER.use_rate("other_cost")
    assert out * rate / 2 < _yours("Viscera Seer") <= min(out, ever)
    assert out < turns_out(1, COMMANDER)


def test_each_side_is_the_count_measured_at_the_end_of_its_own_turn():
    """Your side holds the creatures you have at the end of your turn, each
    opponent's side what one opponent has then (Dan's decision, 2026-11-29:
    "Keep 2.7 yours, 1.6 theirs"): your own wrath finds more of yours than of
    any one opponent's."""
    # limited's measured with the phantom last turn dropped (2.04 with it)
    assert (LIMITED.your_creatures, BRAWL.your_creatures) == (2.1, 1.92)
    assert COMMANDER.your_creatures == 2.73
    for board in (LIMITED, BRAWL, COMMANDER):
        assert board.creatures_on("yours") == board.your_creatures
        assert board.creatures_on("theirs") == board.opponents * board.creatures
    (wrath,) = card_leave_links(test_card("Wrath of God"))
    assert per_use(wrath, COMMANDER, "yours") == pytest.approx(COMMANDER.your_creatures)
    assert _yours("Wrath of God") > COMMANDER.creatures


def test_a_one_target_kill_counts_once_for_a_wait_on_any_creature():
    """Doom Blade kills one creature, whoever's: a trigger on any creature
    dying (Blood Artist) counts it once, where a sweep counts both sides."""
    from mtg_utils._analysis.need_reads import death_impact

    (wait,) = card_death_waits(test_card("Blood Artist"))
    blade, wrath = test_card("Doom Blade"), test_card("Wrath of God")
    assert death_impact((wait,), (), blade, board=COMMANDER) <= 1
    assert death_impact((wait,), (), blade, board=COMMANDER) == pytest.approx(
        impact(blade, COMMANDER, "any", dies=True)[0]
    )
    assert impact(wrath, COMMANDER, "any", dies=True)[0] == pytest.approx(
        _theirs("Wrath of God") + _yours("Wrath of God")
    )


def test_a_minus_loyalty_ability_is_not_used_each_turn():
    """One loyalty ability of a permanent a turn (CR 606.3), and a minus one
    takes loyalty away (606.4): Ob Nixilis Reignited's -3 destroys about one
    creature a game, not one each turn, as a kill spell does (both at the
    measured level, carried to the minus); Elspeth Tirel's -5 waits a turn of
    +2 before it can be paid (she enters with 4), and takes less than Wrath
    of God."""
    ob = test_card("Ob Nixilis Reignited")
    assert _theirs("Ob Nixilis Reignited") <= 1.13
    assert impact(ob, COMMANDER, "theirs")[0] == pytest.approx(
        _theirs("Doom Blade") * 1.13, abs=0.06
    )
    tirel = test_card("Elspeth Tirel")
    (sweep,) = [link for link in counted_links(tirel) if link.reach == "all"]
    # -5 against 4 printed: one turn of +2 first, then the counted share of the
    # walkers still out (ADR-0070, "a walker's ultimate, at its own turn")
    assert (sweep.loyalty, sweep.loyalty_wait) == (-5, 1)
    used = uses(sweep, 5, COMMANDER, stays="planeswalker")
    assert used == pytest.approx(0.1780, abs=0.002)  # 0.978 x 0.774 x 0.2351
    # the turn an X or a count would be read at; the uses above are the walker's own
    # (``use_turns``)
    turn, _why = sweep_cast_turn(tirel, sweep, COMMANDER)
    assert turn == COMMANDER.arrival.sweep_turn(6, COMMANDER.timed_sweep_delay)
    assert _theirs("Elspeth Tirel") < _theirs("Wrath of God")


def test_a_plus_loyalty_ability_is_used_each_turn():
    """Chandra, Pyromaster's +1 pings a creature on each of your turns."""
    pyromaster = test_card("Chandra, Pyromaster")
    (ping,) = counted_links(pyromaster)
    assert ping.loyalty == 1
    assert uses(ping, 4, COMMANDER) == turns_out(4, COMMANDER)


# invariant: a -X is read as a minus, not each turn
def test_a_minus_x_loyalty_ability_is_a_minus():
    """phase writes Chandra Nalaar's -X as removing X loyalty counters."""
    nalaar = test_card("Chandra Nalaar")
    link = next(link for link in counted_links(nalaar) if link.verb == "DealDamage")
    assert link.loyalty == -1
    assert link_impact(link, 4, COMMANDER, "theirs") <= 1.13


def test_an_x_in_an_ability_cost_is_mana_it_asks():
    """Crypt Rats' {X} counts as ``costs.X_COST_VALUE`` mana a use, where the
    link's own ``mana`` counts it 0 (CR 107.3k)."""
    from mtg_utils._analysis.costs import X_COST_VALUE

    rats = test_card("Crypt Rats")
    (sweep,) = counted_links(rats)
    assert sweep.x == 1
    assert uses(sweep, 1, COMMANDER) == uses(
        replace(sweep, mana=int(X_COST_VALUE), x=0), 1, COMMANDER
    )


def test_a_sweep_that_kills_the_card_itself_goes_off_once():
    """Crypt Rats' X damage to each creature takes the Rats too; Pestilence,
    an enchantment, sweeps each turn, and Massacre Girl's "all other
    creatures" leaves her out."""
    (rats,) = counted_links(test_card("Crypt Rats"))
    assert not rats.repeatable
    # once, as a Wrath: its X is big enough every time (E15 corrected, 1.00)
    assert _theirs("Crypt Rats") <= _theirs("Wrath of God")
    (pestilence,) = [
        link for link in counted_links(test_card("Pestilence")) if link.reach == "all"
    ]
    assert pestilence.repeatable


def test_a_one_shot_ability_waits_for_its_own_mana():
    """Universal Solvent costs one and asks seven to use: it destroys in the
    games that reach seven mana."""
    solvent = test_card("Universal Solvent")
    (destroy,) = counted_links(solvent)
    assert destroy.mana == 7
    assert not destroy.repeatable
    assert uses(destroy, 1, COMMANDER) == cast_by(7, COMMANDER)


def test_an_overload_is_paid_at_its_overload_cost():
    """Cyclonic Rift's every-target form is cast for {6}{U} (CR 702.96a, an
    alternative cost), so it sweeps in the games that reach seven mana."""
    rift = test_card("Cyclonic Rift")
    (overload,) = [link for link in counted_links(rift) if link.verb == "Overload"]
    assert cast_value(rift, overload) == 7
    assert card_link_impact(rift, overload, COMMANDER, "theirs") == pytest.approx(
        link_impact(overload, 7, COMMANDER, "theirs")
    )
    # it names every nonland permanent, so its player times it as a sweep of
    # creatures (removal leftovers, reading 3): cast after the turn seven mana
    # first can be, in fewer games than reach that turn
    turn, _why = sweep_cast_turn(rift, overload, COMMANDER)
    assert turn == COMMANDER.arrival.sweep_turn(7, COMMANDER.timed_sweep_delay)
    assert 0 < uses(overload, 7, COMMANDER) < cast_by(7, COMMANDER)


def test_a_static_shrink_thins_the_arrivals_too():
    """Under Elesh Norn, Grand Cenobite's -2/-2 a creature that small dies as
    it enters, Norn's kill: Pestilence gains nothing on her board."""
    from mtg_utils._analysis.need_reads import kills_gained

    norn = board_under(test_card("Elesh Norn, Grand Cenobite"), COMMANDER)
    survive = norn.creatures / COMMANDER.creatures
    assert norn.arrivals == pytest.approx(COMMANDER.arrivals * survive)
    assert kills_gained(norn, test_card("Pestilence"), board=COMMANDER) <= 0


def test_damage_kills_none_below_one_and_all_past_the_table():
    assert COMMANDER.killable(-1) == COMMANDER.killable(0) == 0
    assert COMMANDER.killable(len(COMMANDER.toughness_at_most)) == 1
    assert COMMANDER.killable(13) > COMMANDER.toughness_at_most[8]


def test_a_sweep_takes_the_creatures_that_are_there():
    """With no turn known, a sweep takes the mean board; timed, its player
    waits for a fuller one (``Board.timed_sweep``), each opponent's alike."""
    (wrath,) = card_leave_links(test_card("Wrath of God"))
    assert timed(wrath, LIMITED)
    for board in (LIMITED, COMMANDER):
        assert per_use(wrath, board, "theirs") == pytest.approx(
            board.players("theirs") * board.pooled_mean("theirs") * board.timed_sweep
        )


def test_bigger_damage_kills_more_of_a_board():
    (act,) = card_leave_links(test_card("Blasphemous Act"))
    weak = replace(act, amount=1)
    assert per_use(act, COMMANDER, "theirs") > per_use(weak, COMMANDER, "theirs")


def test_an_ability_that_asks_more_mana_goes_off_less_often():
    sorcerer = next(
        link
        for link in card_leave_links(test_card("Prodigal Sorcerer"))
        if link.route == "damage"
    )
    dear = replace(sorcerer, mana=8, use_kind="mana")
    # its {T} waits out summoning sickness (CR 302.6); a creature's {T}
    # ability is used on E28's measured share of the turns it is out, times
    # the uses on a turn with one (Dan's ruling of 2026-11-30)
    assert sorcerer.use_kind == "tap_creature"
    assert uses(sorcerer, 3, COMMANDER) == pytest.approx(
        turns_out(3, COMMANDER, wait=1) * COMMANDER.use_rate("tap_creature")
    )
    # a mana cost reads the grid by cost and the mana left
    assert 0 < uses(dear, 3, COMMANDER) < uses(sorcerer, 3, COMMANDER)


def test_a_dearer_card_is_cast_in_fewer_games():
    """A one-shot goes off in the share of games that reach the turn it can
    be cast: nearly all for two mana, about half of limited's for nine."""
    (blade,) = card_leave_links(test_card("Doom Blade"))
    assert uses(blade, 2, LIMITED) == 1
    assert 0.4 < uses(blade, 9, LIMITED) < 0.7
    assert uses(blade, 40, LIMITED) == 0
    assert turns_out(2, LIMITED) > turns_out(6, LIMITED) > 0


def test_a_sacrifice_trigger_counts_no_destroy():
    """Mazirek, Kraul Death Priest waits for a sacrifice: Wrath of God destroys,
    Fleshbag Marauder makes each player sacrifice."""
    (wait,) = card_death_waits(test_card("Mazirek, Kraul Death Priest"))

    def fed(name: str) -> float:
        return impact(
            test_card(name), COMMANDER, "theirs", accepts=lambda link: feeds(link, wait)
        )[0]

    assert fed("Wrath of God") == 0
    assert fed("Fleshbag Marauder") > 0


def test_a_card_sacrifices_itself_once():
    """Sakura-Tribe Elder's "Sacrifice this creature" is one death however
    long the game runs."""
    assert _yours("Sakura-Tribe Elder") == 1


@pytest.mark.parametrize(
    ("narrow", "wide"),
    [
        # all Goblins against all creatures
        ("Tivadar's Crusade", "Wrath of God"),
        # each creature with flying against each creature
        ("Hurricane", "Blasphemous Act"),
        # creature tokens against all creatures
        ("Illness in the Ranks", "Night of Souls' Betrayal"),
        # a tapped creature each turn against any creature each turn
        ("Royal Assassin", "Attrition"),
        # power 4 or greater against any nonblack creature
        ("Reprisal", "Doom Blade"),
    ],
)
def test_a_narrower_filter_takes_fewer_creatures(narrow, wide):
    assert 0 < _theirs(narrow) < _theirs(wide)


def test_a_link_says_what_else_its_target_has_to_be():
    def narrowed(name: str) -> tuple[str, ...]:
        (link,) = [link for link in card_leave_links(test_card(name)) if link.creature]
        return link.narrowed

    assert narrowed("Wrath of God") == ()
    assert narrowed("Doom Blade") == ("NotColor:Black",)
    assert narrowed("Smother") == ("Cmc:LE:3",)
    assert narrowed("Reprisal") == ("Power:GE:4",)
    assert narrowed("Tivadar's Crusade") == ("Subtype:Goblin",)
    assert narrowed("Terror") == ("Non:Artifact", "NotColor:Black")


def test_a_share_comes_from_the_measured_tables():
    assert LIMITED.names(()) == 1
    assert LIMITED.names(("Token",)) == LIMITED.token
    assert LIMITED.names(("NonToken",)) == 1 - LIMITED.token
    # mana value 3 or less: three creatures in four
    assert LIMITED.names(("Cmc:LE:3",)) == LIMITED.mana_value_at_most[3]
    # power 4 or greater: what is left above power 3
    assert LIMITED.names(("Power:GE:4",)) == pytest.approx(1 - LIMITED.power_at_most[3])
    assert LIMITED.names(("Non:Artifact", "NotColor:Black")) == pytest.approx(
        (1 - LIMITED.artifact) * (1 - LIMITED.one_colour)
    )


def test_a_share_reads_each_narrowing_by_what_it_names():
    """ "non-Demon" leaves out one creature type, "of the chosen type" names
    one, "untapped" is what "tapped" leaves, and no creature is basic."""
    assert LIMITED.names(("Non:Demon",)) == 1 - LIMITED.one_subtype
    assert LIMITED.names(("Non:Land",)) == 1
    assert LIMITED.names(("IsChosenCreatureType",)) == LIMITED.one_subtype
    assert LIMITED.names(("Untapped",)) == 1 - LIMITED.attack_rate
    assert LIMITED.names(("NotSupertype:Basic",)) == 1


def test_a_sweep_of_the_chosen_type_is_no_board_wipe():
    """Tsabo's Decree destroys the creatures of one creature type: a narrow
    sweep, short of the board-wipe row's two creatures."""
    from mtg_utils._analysis.links.labels import sweeps_for_a_row

    assert not sweeps_for_a_row(test_card("Tsabo's Decree"), COMMANDER)
    assert sweeps_for_a_row(test_card("Wrath of God"), COMMANDER)


def test_a_one_shot_sweep_counts_its_board_in_the_games_it_is_cast():
    """Blasphemous Act takes the board it is big enough for, in the share of
    games that reach the turn it is cast (its discount read off the board,
    ``cast_turn.sweep_cast_turn``), and no less."""
    from mtg_utils._analysis.links.cast_turn import sweep_cast_turn
    from mtg_utils._analysis.links.impact import card_per_use, reach_at

    card = test_card("Blasphemous Act")
    (act,) = card_leave_links(card)
    turn = sweep_cast_turn(card, act, COMMANDER)[0]
    expected = card_per_use(card, act, COMMANDER, "theirs") * reach_at(turn, COMMANDER)
    assert _theirs("Blasphemous Act") == pytest.approx(expected)
    assert 0 < reach_at(turn, COMMANDER) < 1


def test_each_board_carries_its_own_row_lines():
    """Commander's lines are Dan's (0.5 of a removal, a sweep of two); the
    two-player boards carry the lines fitted to limited's measured counts,
    where an opponent has under two creatures and no sweep could reach two."""
    from mtg_utils._analysis.links.impact import BOARDS
    from mtg_utils._analysis.links.labels import (
        removes_for_a_row,
        sweeps_for_a_row,
    )

    assert set(BOARDS) == {"limited", "brawl", "commander"}
    from mtg_utils._analysis.links.impact import plain_kill

    # the removal line is a share of a plain kill spell on the board (Dan's
    # decision, 2026-12-01: half in Commander; on the two-player boards the
    # fitted line of 0.2, a plain kill timed at 1.00); the wipe line is a
    # number of creatures
    assert (COMMANDER.removal_fraction, COMMANDER.wipe_line) == (0.5, 2.0)
    assert (LIMITED.removal_fraction, LIMITED.wipe_line) == (0.2, 0.75)
    assert (BRAWL.removal_fraction, BRAWL.wipe_line) == (0.2, 0.75)
    for board in (LIMITED, BRAWL, COMMANDER):
        assert board.removal_line == round(
            board.removal_fraction * plain_kill(board), 2
        )
    wrath = test_card("Wrath of God")
    for board in (LIMITED, BRAWL, COMMANDER):
        assert sweeps_for_a_row(wrath, board), board.name
        assert removes_for_a_row(test_card("Doom Blade"), board), board.name
        assert not sweeps_for_a_row(test_card("Doom Blade"), board), board.name


def test_a_delayed_link_goes_off_as_often_as_the_ability_that_makes_it():
    """Slave of Bolas' end-step sacrifice comes with the spell, once: the
    link says it is delayed and made by a spell (``via``)."""
    (sacrifice,) = [
        link
        for link in counted_links(test_card("Slave of Bolas"))
        if link.route == "sacrifice"
    ]
    assert (sacrifice.delivery, sacrifice.via) == ("delayed", "spell")
    assert uses(sacrifice, 5, COMMANDER) == cast_by(5, COMMANDER)
    assert _yours("Slave of Bolas") <= 1


def test_a_refiring_shrink_reads_as_a_kill_of_no_fixed_size():
    """Massacre Girl's "whenever a creature dies this turn, each creature
    other than Massacre Girl gets -1/-1" goes off again on each death: it
    takes more than her first -1/-1 does."""
    links = counted_links(test_card("Massacre Girl"))
    (first,) = [link for link in links if not link.refires]
    (again,) = [link for link in links if link.refires]
    assert per_use(again, COMMANDER, "theirs") > per_use(first, COMMANDER, "theirs")
    first = COMMANDER.killable(again.amount)
    # the chance one creature on either side is small enough for its first
    # round, from the measured spread of counts (Dan's decision, 2026-11-30)
    started = 1 - COMMANDER.none_named("yours", first) * COMMANDER.none_named(
        "theirs", first, COMMANDER.opponents
    )
    assert per_use(again, COMMANDER, "theirs") == pytest.approx(
        COMMANDER.creatures_on("theirs") * COMMANDER.unsized * started
    )


def test_a_mode_chosen_three_times_adds_its_damage_up():
    """Fiery Confluence's 1 damage to each creature, chosen three times, is 3
    damage (CR 700.2d)."""
    (sweep,) = [
        link
        for link in counted_links(test_card("Fiery Confluence"))
        if link.reach == "all"
    ]
    assert (sweep.amount, sweep.mode_times) == (1, 3)
    assert per_use(sweep, COMMANDER, "theirs") == pytest.approx(
        per_use(replace(sweep, amount=3, mode_times=1), COMMANDER, "theirs")
    )


def test_a_sacrifice_of_any_permanent_the_victim_picks_takes_a_share():
    """Zoyowa Lava-Tongue's "sacrifices a permanent": the victim gives up a
    creature a quarter of the time (``Board.victim_creature``, Dan's decision,
    2026-11-29); Diabolic Edict's creature edict takes one each time."""
    from mtg_utils._analysis.links.impact import per_use

    zoyowa = next(
        link
        for link in counted_links(test_card("Zoyowa Lava-Tongue"))
        if link.route == "sacrifice"
    )
    edict = next(link for link in counted_links(test_card("Diabolic Edict")))
    picked = per_use(zoyowa, COMMANDER, "theirs")
    assert picked > 0
    assert math.isclose(
        picked,
        COMMANDER.victim_creature
        * per_use(replace(zoyowa, spares=()), COMMANDER, "theirs"),
    )
    assert per_use(edict, COMMANDER, "theirs") > picked


def test_a_counter_narrowing_reads_with_and_without():
    assert COMMANDER.names(("Counters:EQ:0:fate",)) == 1 - COMMANDER.with_counter
    assert COMMANDER.names(("Counters:GE:1:M1M1",)) == COMMANDER.with_counter


# invariant: a minus is not used each turn
def test_a_walkers_minus_that_makes_tokens_is_counted_once():
    """Elspeth Tirel's -2 makes three Soldiers once a game, not each turn."""
    from mtg_utils._analysis.links.impact import bodies

    assert bodies(test_card("Elspeth Tirel"), COMMANDER) <= 3 * 1.27


# ── the 2026-11-29 verification of the number ──────────────────────────────────


def test_keep_one_sacrifice_the_rest_counts_what_is_left():
    """Cataclysm: each opponent keeps a creature of the ones they have, by
    the measured spread of counts (Dan's decision, 2026-11-30; a Poisson of
    the mean gave about 2.5): what is past one, not all 4.92."""
    assert _theirs("Cataclysm") == pytest.approx(
        COMMANDER.opponents * COMMANDER.past_kept("theirs", 1) * cast_by(4, COMMANDER)
    )
    assert _theirs("Cataclysm") < COMMANDER.creatures_on("theirs")


@pytest.mark.parametrize(
    "name", ["Nevinyrral's Disk", "Planar Collapse", "Perilous Vault", "Urza's Sylex"]
)
def test_a_sweep_that_removes_its_card_counts_once(name):
    """At most one use: no more than one use takes."""
    from mtg_utils._analysis.links.impact import card_per_use

    card = test_card(name)
    value, link = impact(card, COMMANDER, "theirs", dies=False)
    assert link is not None
    assert value <= card_per_use(card, link, COMMANDER, "theirs") + 0.01


def test_an_x_spell_with_counters_counts_its_counters():
    """Walking Ballista: cast for X = 3 (``costs.X_COST_VALUE``), three pings
    at most."""
    assert _theirs("Walking Ballista", dies=False) < 3.1


def test_an_unpriced_ability_counts_once():
    """The conservative rule (Dan's decision, 2026-11-29): Scavenger's
    Talent's "you may sacrifice three other nonland permanents" is under a
    condition the read doesn't price, so it counts once, not every turn;
    Viscera Seer's free sacrifice of a creature is priced, every turn."""
    from mtg_utils._analysis.links.impact import uses

    talent = next(
        link
        for link in counted_links(test_card("Scavenger's Talent"))
        if link.route == "sacrifice"
    )
    assert talent.unpriced
    assert uses(talent, 2, COMMANDER) <= 1
    seer = next(link for link in counted_links(test_card("Viscera Seer")))
    assert not seer.unpriced
    assert uses(seer, 1, COMMANDER) > 2 * COMMANDER.use_rate("other_cost")


def test_a_sacrifice_cost_is_priced_up_to_your_creatures():
    """Shattergang Brothers' "Sacrifice a creature: Each other player
    sacrifices a creature": no more uses than the creatures you hold and get."""
    from mtg_utils._analysis.links.impact import turns_out, uses

    link = next(
        link
        for link in counted_links(test_card("Shattergang Brothers"))
        if link.whose == "theirs"
    )
    assert link.sacrifices == 1
    supply = COMMANDER.your_creatures + COMMANDER.arrivals * turns_out(4, COMMANDER)
    assert uses(link, 4, COMMANDER) <= supply


def test_a_loyalty_zero_that_removes_the_walker_counts_once():
    """Ajani, Strength of the Pride's 0 exiles Ajani with what it takes: at
    most one use."""
    from mtg_utils._analysis.links.impact import card_per_use

    card = test_card("Ajani, Strength of the Pride")
    value, link = impact(card, COMMANDER, "theirs", dies=False)
    assert link is not None
    assert value <= card_per_use(card, link, COMMANDER, "theirs") + 0.01


def test_a_combat_relation_sweep_takes_one_a_use():
    """Wall of Nets' "exile all creatures blocked by this creature": one
    creature in the share of rounds the card blocks or is blocked."""
    link = next(link for link in counted_links(test_card("Wall of Nets")))
    from mtg_utils._analysis.links.impact import per_use

    assert per_use(link, COMMANDER, "theirs") <= COMMANDER.combat_rate(
        "blocksorbecomesblocked"
    )


def test_a_link_the_whitelist_fails_counts_once():
    """Fire Nation Turret's fifty charge counters and Karlov's six +1/+1
    counters are not the counters they enter with: once a game, not each
    turn; Gnarlbark Elm's two counters pay for one use."""
    for name in ("Fire Nation Turret", "Karlov of the Ghost Council"):
        assert _theirs(name, dies=False) <= 1, name
    assert _theirs("Gnarlbark Elm") <= 1


def test_an_unread_narrowing_counts_once():
    """A token the number has no share for keeps a repeatable link from
    counting every turn (Board.reads)."""
    assert not COMMANDER.reads(("WasDealtDamageThisTurn",))
    assert COMMANDER.reads(("Tapped", "NotColor:Black"))
    (assassin,) = counted_links(test_card("Royal Assassin"))
    assert uses(assassin, 3, COMMANDER) > 1
    unread = replace(assassin, narrowed=("WasDealtDamageThisTurn",))
    assert uses(unread, 3, COMMANDER) == cast_by(3, COMMANDER)


def test_the_x_a_player_picks_names_its_creature():
    """Disembowel's "mana value X": X is picked to fit the creature."""
    assert COMMANDER.names(("Cmc:EQ:X",)) == 1
    assert not COMMANDER.reads(("Cmc:EQ:counted",))


def test_all_attacking_creatures_are_one_players():
    """Aetherize and Settle the Wreckage take one player's attackers (CR
    506.2), the share of their creatures that attack. Aetherize returns them
    to hand, so it counts the share of turns away of Settle the Wreckage's
    exile."""
    aetherize = _theirs("Aetherize", dies=False)
    settle = _theirs("Settle the Wreckage", dies=False)
    # a return to hand: the share away (.45); was Settle's own 1.1305
    assert aetherize == pytest.approx(0.454 * settle, abs=1e-3)
    assert 0.5 < aetherize < COMMANDER.creatures_on("theirs")


# ── the residue of the reviews: limits priced, overcounts fixed ──────────────


def test_priced_limits_make_repeatable_removal_repeat():
    """King's Assassin ("only during your turn, before attackers are
    declared") repeats as Royal Assassin does; Grim Lavamancer's graveyard,
    Vona's life and Tradewind Rider's other creatures are supplies the number
    caps, not reasons to count once."""
    assert _theirs("King's Assassin", dies=False) == pytest.approx(
        _theirs("Royal Assassin", dies=False)
    )
    for name in ("Grim Lavamancer", "Vona, Butcher of Magan", "Tradewind Rider"):
        # repeating, not counted once
        value, link = impact(test_card(name), COMMANDER, "theirs")
        assert link is not None, name
        assert link.repeatable, name
        assert not link.unpriced, name
        # each turn out at E28's measured use rate, each on that turn's board
        # (Dan's rule, 2026-12-01: a repeatable use finds a target only when
        # one is there that turn)
        if name == "Tradewind Rider":
            # it returns to hand: the share away (.45) of 0.326
            assert 0.14 < value < 0.16
        else:
            assert value > 0.3, name


def test_a_supply_caps_the_uses():
    """Vona, Butcher of Magan's 7 life a use: no more than the life you can
    spare over the turns it is out (``Board.supply``: your measured life
    above the reserve kept, Dan's decision, 2026-11-30)."""
    (link,) = [
        link
        for link in counted_links(test_card("Vona, Butcher of Magan"))
        if link.spends
    ]
    weights = turn_weights(5, COMMANDER, "creature")
    cap = COMMANDER.supply("life", weights) / 7
    # its {T} waits out summoning sickness (CR 302.6): fewer turns, under
    # the cap; with no wait, the cap
    # and its {T} is used on E28's measured share of the turns it is out:
    # under the cap either way
    assert link.sick
    assert uses(link, 5, COMMANDER, stays="creature") <= cap
    assert uses(replace(link, sick=False), 5, COMMANDER, stays="creature") <= cap
    assert uses(link, 5, COMMANDER, stays="creature") < uses(
        replace(link, sick=False), 5, COMMANDER, stays="creature"
    )


def test_each_players_upkeep_goes_off_each_turn_of_a_round():
    """The Abyss destroys a creature at each player's upkeep: on the
    opponents' side three a round, against Royal Assassin's one a turn; on
    your side one a round, your own upkeep, which the turn the card arrives
    has passed (``impact.passed_step_share``): one use fewer in the games that
    reach that turn, the arrival weight (``impact.once_after`` with no
    wait)."""
    from mtg_utils._analysis.links.impact import once_after

    (abyss,) = counted_links(test_card("The Abyss"))
    assert uses(abyss, 4, COMMANDER, "theirs") == pytest.approx(
        3 * uses(abyss, 4, COMMANDER)
    )
    arrived = sum(weight for _turn, weight in once_after(4, COMMANDER, "", 0))
    assert uses(abyss, 4, COMMANDER, "yours") == pytest.approx(
        uses(abyss, 4, COMMANDER) - arrived
    )


def test_targets_take_no_more_creatures_than_a_route_can_kill():
    """Nefashu's "up to five target creatures each get -1/-1": no more than
    the creatures of toughness 1 there are."""
    (link,) = counted_links(test_card("Nefashu"))
    there = COMMANDER.creatures_on("theirs")
    assert per_use(link, COMMANDER, "theirs") <= there * COMMANDER.killable(1)


def test_divided_damage_is_all_to_one_or_a_share_to_each():
    """Forked Bolt's 2 damage divided among one or two targets (CR 601.2d)
    takes no more than two creatures of toughness 1, or one of toughness 2."""
    (link,) = [link for link in counted_links(test_card("Forked Bolt")) if link.divided]
    there = COMMANDER.creatures_on("theirs")
    assert per_use(link, COMMANDER, "theirs") <= max(
        2 * there * COMMANDER.killable(1), 1.0
    )
    assert per_use(link, COMMANDER, "theirs") < per_use(
        replace(link, divided=False), COMMANDER, "theirs"
    )


def test_a_random_target_takes_a_share():
    """Goblin Test Pilot: "any target chosen at random" — creatures and
    players alike."""
    assert _theirs("Goblin Test Pilot", dies=False) < _theirs(
        "Prodigal Pyromancer", dies=False
    )


def test_a_mark_of_an_unread_limit_counts_once():
    """Cursed Scroll's "If that card has the chosen name" and Goblin Snowman's
    "target creature it's blocking", which phase does not type, count once."""
    for name in ("Cursed Scroll", "Goblin Snowman"):
        assert _theirs(name, dies=False) < 1, name
    paladin = test_card("Pentarch Paladin")
    (chosen,) = [lk for lk in counted_links(paladin) if lk.narrowed == ("Unread",)]
    assert chosen.unpriced
    assert uses(chosen, 3, COMMANDER, stays="creature") <= 1


def test_the_board_reads_its_supplies_and_combat_rates():
    """Stated, each from the board's own shares: two other untapped creatures
    on fewer than all of your turns; a blocked attack rarer than an attack."""
    assert 0 < COMMANDER.untapped_others(2) < COMMANDER.untapped_others(1) < 1
    assert COMMANDER.combat_rate("becomes_blocked") < COMMANDER.attack_rate
    assert COMMANDER.combat_rate("exerted") == COMMANDER.attack_rate / 2


def test_a_stock_is_what_is_past_its_reserve_when_the_card_arrives():
    """Lands and life are stocks (Dan's decisions, 2026-11-30): the lands
    past five and the life above the winners' lower quartile the turn the
    card arrives, plus the lands that come past five later; life only
    falls. Graveyard cards and spare cards are each turn's measured flow."""
    one = ((5, 1.0),)
    assert LIMITED.supply("life", one) == pytest.approx(
        LIMITED.your_life[5] - LIMITED.life_kept
    )
    assert LIMITED.supply("lands", one) == 0.0  # 4.66 lands on turn 5
    later = ((5, 1.0), (9, 0.5))
    assert LIMITED.supply("lands", later) == pytest.approx(
        0.5 * (LIMITED.your_lands[9] - LIMITED.lands_kept)
    )
    assert LIMITED.supply("life", later) == LIMITED.supply("life", one)
    assert LIMITED.supply("graveyard", later) == pytest.approx(
        LIMITED.graveyard_per_turn[5] + 0.5 * LIMITED.graveyard_per_turn[9]
    )
    assert COMMANDER.supply("graveyard", one) == COMMANDER.graveyard_per_turn[0]


def test_a_repeatable_ability_counts_only_the_turns_its_card_stays_out():
    """E19, measured on limited (``~/mtg/tuner-work/cause-graph/impact/
    survival.py``, ``survival.txt``; the phantom last turn dropped, Dan's
    decision, 2026-11-30): a creature is still in play one of its
    controller's turns later 74% of the time and three turns later 50%;
    another permanent 82% and 69% (71%, 48%, 79% and 66% with the phantom
    turn, ``survival-v1.txt``). A repeatable ability counts over those turns,
    not over every turn the game has left."""
    whole = turns_out(2, COMMANDER)
    creature = turns_out(2, COMMANDER, "creature")
    other = turns_out(2, COMMANDER, "other")
    assert creature < other < whole
    assert LIMITED.survives_creature[1] == 0.741
    assert LIMITED.survives_other[3] == 0.693
    # Royal Assassin kills each turn it is out: fewer creatures than a Wrath
    # takes at once, now that it has to live to do it.
    assert _theirs("Royal Assassin", dies=False) < _theirs("Wrath of God", dies=False)
    # a one-shot is not shortened
    _value, blade = impact(test_card("Doom Blade"), COMMANDER, "theirs")
    assert blade is not None
    assert _theirs("Doom Blade", dies=False) == pytest.approx(
        per_use(blade, COMMANDER, "theirs") * cast_by(2, COMMANDER)
    )


def test_an_x_the_player_picks_reads_one_way():
    """Ugin's and Pernicious Deed's "mana value X or less" both read 1.0: the
    X is picked to take what the player wants; Ugin's "one or more colors" is
    the measured coloured share (1 - colourless, E25 item 2)."""
    assert COMMANDER.names(("Cmc:LE:X",)) == 1.0
    assert COMMANDER.names(("Cmc:LE:X", "ColorCount:GE:1")) == pytest.approx(
        1 - COMMANDER.colourless
    )


def test_false_wipes_are_no_wipes():
    """Oracle en-Vec, Fall of the First Civilization and Trailblazer's Torch
    take nowhere near a sweep's count."""
    for name in (
        "Oracle en-Vec",
        "Fall of the First Civilization",
        "Trailblazer's Torch",
    ):
        assert _theirs(name, dies=False) < 1.5, name


def test_a_tribe_the_card_makes_dies_as_its_tokens_do_and_itself_once():
    """Omnath, Locus of Rage, "or another Elemental": its own death once and its
    tokens', beside half of all your creatures' (G781, G800)."""
    from mtg_utils._analysis.links.impact import bodies

    card = test_card("Omnath, Locus of Rage")
    # its landfall Elementals come at the land-drop rate from the turn after
    # its seven-mana cast (Dan's decision, 2026-11-30): fewer than one a game
    made = bodies(card, COMMANDER)
    assert 0.5 < made < 1
    # by hand: it dies on half of its copies, half of that among your creatures' deaths;
    # a third of what it makes dies while it is out (.23); of your other creatures' 1.2
    # deaths over its 2.6 turns half are Elementals': 1.08 aims of 3 damage
    aims = 0.5 * 0.5 + made / 3 + 0.6
    assert 0.9 * aims < _theirs("Omnath, Locus of Rage", dies=False) < aims


def test_the_combat_shares_and_the_engines_creature_stay_are_the_measured_ones():
    """E20: a creature able to attack does so on 0.42 of its controller's
    turns (0.40 before the phantom last turn was dropped, Dan's decision,
    2026-11-30), an attacker is blocked a quarter of the time, and a creature blocks
    on 0.10 of an opponent's turns (limited, six sets; 0.09 before each
    player's empty last turn was dropped). A card held until an
    attack finds 0.69 of that player's creatures attacking and 0.21 of the
    attacked player's blocking. In the engine's games 0.25 of a player's
    creatures are gone by their next turn in Commander and 0.17 in Brawl."""
    assert (LIMITED.attack_rate, LIMITED.blocked, LIMITED.blocks) == (0.42, 0.25, 0.1)
    assert LIMITED.names(("Attacking",)) == 0.69
    assert LIMITED.names(("Blocking",)) == 0.21
    assert LIMITED.names(("Tapped",)) == 0.42
    assert LIMITED.combat_rate("becomes_blocked") == pytest.approx(0.42 * 0.25)
    assert COMMANDER.survives_creature[1] == 0.75
    assert BRAWL.survives_creature[1] == 0.83
    assert LIMITED.survives_creature[1] == 0.741
    # "destroy all attacking creatures" is cast when a player attacks
    assert _theirs("Settle the Wreckage", dies=False) > 1


# ── the removal number's two faults, and landfall (Dan's decisions, 2026-11-30) ──


def test_the_survival_tables_are_the_ones_measured_without_the_phantom_turn():
    """``~/mtg/tuner-work/cause-graph/impact/survival.py`` (``survival.txt``):
    the empty last turn of a game that ends on the opponent's turn with the
    user on the draw is no turn, so it no longer counts as one on which
    everything had left (``survival_v1.py``: 0.711 and 0.555)."""
    assert LIMITED.survives_creature[:4] == (1.0, 0.741, 0.605, 0.502)
    assert LIMITED.survives_other[5] == 0.601
    # Commander and Brawl keep their engine-measured creature curves and take
    # limited's other-permanent curve
    assert COMMANDER.survives_creature[1] == 0.75
    assert COMMANDER.survives_other == LIMITED.survives_other


def test_an_upkeep_trigger_of_your_own_first_kills_the_turn_after_the_cast():
    """Anowon, the Ruin Sage's "At the beginning of your upkeep, each player
    sacrifices a non-Vampire creature": the cast turn's upkeep has passed, so
    its first use is the next turn's. Sheoldred, Whispering One's edict is
    on each opponent's upkeep, which comes after the cast: no wait."""
    from mtg_utils._analysis.links.impact import use_turns

    anowon = next(
        link
        for link in card_death_links(test_card("Anowon, the Ruin Sage"))
        if link.delivery == "triggered:phase"
    )
    assert (anowon.step, anowon.turns) == ("Upkeep", "")
    now = use_turns("triggered:phase", 5, COMMANDER, repeatable=True, stays="creature")
    later = use_turns(
        "triggered:phase",
        5,
        COMMANDER,
        repeatable=True,
        stays="creature",
        step="Upkeep",
    )
    assert later[0][0] == now[0][0] + 1
    sheoldred = next(
        link
        for link in card_death_links(test_card("Sheoldred, Whispering One"))
        if link.delivery == "triggered:phase" and link.turns == "opponents"
    )
    # its step is read, but on another player's turn it comes round after
    # the cast: ``impact.uses`` passes no step for it
    assert (sheoldred.step, sheoldred.turns) == ("Upkeep", "opponents")
    from mtg_utils._analysis.links.impact import uses

    assert uses(sheoldred, 7, COMMANDER, "theirs", "creature") == pytest.approx(
        uses(replace(sheoldred, step=""), 7, COMMANDER, "theirs", "creature")
    )
    assert uses(anowon, 5, COMMANDER, "theirs", "creature") < uses(
        replace(anowon, step=""), 5, COMMANDER, "theirs", "creature"
    )


def test_a_landfall_kill_repeats_at_the_measured_land_drop_rate():
    """Caustic Crawler's "Landfall — Whenever a land you control enters, you
    may have target creature get -1/-1 until end of turn": a land of yours
    entering is rated at the share of your turns you play a land
    (``Board.land_drop``, ``impact/land_drop.py``), so it repeats, from the
    turn after the cast (the cast turn's land paid for the card)."""
    from mtg_utils._analysis.links.impact import impact

    _value, link = impact(test_card("Caustic Crawler"), COMMANDER, "theirs")
    assert link is not None
    assert (link.landfall, link.repeatable, link.unpriced) == (True, True, ())
    assert LIMITED.land_drop_on(3) == 0.958
    assert COMMANDER.land_drop == LIMITED.land_drop
    # more than the one use it counted when the trigger had no rate
    once = per_use(link, COMMANDER, "theirs") * cast_by(5, COMMANDER)
    assert _theirs("Caustic Crawler", dies=False) > once


def test_a_land_trigger_that_asks_more_than_a_land_still_counts_once():
    """Valakut, the Molten Pinnacle waits for a Mountain, and five others: a
    land of a type, under a condition, is no land drop's rate."""
    from mtg_utils._analysis.links.deaths import watches_your_land_entering
    from mtg_utils._card_ir.trees import trees_for

    card = test_card("Valakut, the Molten Pinnacle")
    assert not any(
        watches_your_land_entering(u) for t in trees_for(card) for u in t.units
    )
    (link,) = [ln for ln in card_death_links(card) if ln.delivery.startswith("trig")]
    assert link.unpriced
    assert not link.landfall


def test_landfall_tokens_come_at_the_land_drop_rate():
    """Rampaging Baloths' "Landfall — … you may create a 4/4 green Beast
    creature token": ``bodies`` reads the same rate."""
    from mtg_utils._analysis.links.bodies import card_body_links

    (body,) = card_body_links(test_card("Rampaging Baloths"))
    assert body.landfall
    assert body.repeatable


@pytest.mark.parametrize(
    "name", ["Faldorn, Dread Wolf Herald", "Tiller Engine", "Skyclave Shade"]
)
def test_a_land_trigger_that_asks_more_is_no_land_drop(name):
    """Faldorn's land enters "from exile" (phase's ``origin``), Tiller
    Engine's "if" it enters tapped (``condition``), Skyclave Shade's trigger
    works from the graveyard (``trigger_zones``): none is a land drop's rate."""
    from mtg_utils._analysis.links.deaths import watches_your_land_entering
    from mtg_utils._card_ir.trees import trees_for

    card = test_card(name)
    assert not any(
        watches_your_land_entering(u) for t in trees_for(card) for u in t.units
    )


@pytest.mark.parametrize(
    ("name", "delivery"),
    [
        # "Whenever you draw your second card each turn, create a token that's
        # a copy of this creature": the card itself, a creature
        ("Homunculus Horde", "triggered:drawn"),
        # "Whenever another legendary creature you control dies, create a
        # token that's a copy of that creature": the watched creature
        ("Ratadrabik of Urborg", "triggered:dies"),
        # "Whenever another nontoken creature you control dies, exile it. If
        # you do, create a token that's a copy of that creature": the trigger's
        # object, named by the earlier exile
        ("Hofri Ghostforge", "triggered:dies"),
        # "… exile target creature card from your graveyard. If you do, create
        # a token that's a copy of that card": a creature card
        ("Séance", "triggered:phase"),
        # "… create a token that's a copy of the exiled card, except it's a
        # 3/3 Golem artifact creature in addition to its other types"
        ("Nexus of Becoming", "triggered:phase"),
    ],
)
def test_a_token_copy_of_a_creature_is_a_body(name, delivery):
    """A token copy takes the copiable values of what it copies, its card
    types among them (CR 707.2), and a type the copy effect adds (CR 707.9b):
    a copy of a creature, or one made a creature, is a creature token of
    yours."""
    from mtg_utils._analysis.links.bodies import card_body_links

    assert delivery in {body.delivery for body in card_body_links(test_card(name))}


@pytest.mark.parametrize(
    "name",
    [
        # "a copy of another target nonland permanent you control": any type
        "Extravagant Replication",
        # "a copy of that creature, except it's a Food artifact … and it loses
        # all other card types"
        "Shelob, Child of Ungoliant",
        # "a copy of this Vehicle": an artifact, a creature only past eight
        "Phoenix Fleet Airship",
        # "for each of them, create a tapped token that's a copy of it", each
        # token an opponent's entering: Treasures as often as creatures
        "Kambal, Profiteering Mayor",
        # double team conjures a duplicate into the hand (DD10.1), no token:
        # phase's token copy is rewritten (``misparsed_shapes``)
        "Amber-Plate Ainok",
    ],
)
def test_a_token_copy_that_may_be_no_creature_is_no_body(name):
    from mtg_utils._analysis.links.bodies import card_body_links

    assert not card_body_links(test_card(name))


def test_each_upkeeps_tokens_do_not_wait_for_the_next_turn():
    """Verdant Force's "At the beginning of each upkeep, create a 1/1 green
    Saproling creature token": an opponent's upkeep comes round after the
    cast, so ``bodies`` takes no step wait (``impact.own_turn_step``, the test
    the removal number uses); it goes off on each of the four players' upkeeps
    a round, three in the round it arrives (``impact.step_turns``,
    ``impact.passed_step_share``: the owner's G46, ADR-0070's amendment "the
    token count, slice 6")."""
    from mtg_utils._analysis.links.bodies import card_body_links
    from mtg_utils._analysis.links.impact import bodies, own_turn_step, times

    card = test_card("Verdant Force")
    (body,) = card_body_links(card)
    assert (body.step, body.turns) == ("Upkeep", "each")
    assert own_turn_step(body) == ""
    assert bodies(card, COMMANDER) == pytest.approx(
        4
        * times(
            "triggered:phase",
            8,
            COMMANDER,
            repeatable=True,
            stays="creature",
            arrival_share=0.75,
        )
    )


# ── The stated values, measured (Dan's decisions, 2026-11-30) ─────────────────


def _conditional_links(name: str):
    return [link for link in counted_links(test_card(name)) if link.conditional]


@pytest.mark.parametrize(
    "name",
    [
        # raid: "if you attacked this turn"
        "Gorehorn Raider",
        # "you may discard any number of cards. When you do"
        "Miasma Demon",
        # "if it was kicked"
        "Shivan Emissary",
        # "you may pay {1}{R} and discard a card. If you do": the "if you do"
        # reaches back past the mandatory discard to the optional payment
        "Wolf of Devil's Breach",
        # "you may sacrifice an artifact. When you do, put a +1/+1 counter on
        # Ace, then it fights": a "when you do" on each instruction of the chain
        "Ace, Fearless Rebel",
    ],
)
def test_a_condition_its_controller_meets_is_their_own(name):
    links = _conditional_links(name)
    assert links
    assert all(link.own_condition for link in links)


@pytest.mark.parametrize(
    "name",
    [
        # a threshold on a count
        "Tidecaller Mentor",
        # a clash's "if you win" (CR 701.30d: no chance is fixed; a coin flip
        # is weighed at its half since either/or outcomes' S7, no condition)
        "Fire Juggler",
        # "If it shares a creature type with this creature, you may reveal
        # it. If you do": the choice waits on a condition of its own
        "Pyroclast Consul",
    ],
)
def test_any_other_condition_is_not_their_own(name):
    links = _conditional_links(name)
    assert links
    assert not any(link.own_condition for link in links)


def test_the_catch_all_narrowing_is_broken_down_into_measured_shares():
    """E25 item 2 (Dan's decision, 2026-11-30): each narrowing the replays
    measured takes its share; the true remainder stays the stated catch-all."""
    board = LIMITED
    assert board.names(("ColorCount:EQ:0",)) == board.colourless
    assert board.names(("ColorCount:GE:2",)) == board.multicoloured
    assert board.names(("ColorCount:EQ:1",)) == pytest.approx(
        1 - board.colourless - board.multicoloured
    )
    assert board.names(("ColorCount:GE:1",)) == pytest.approx(1 - board.colourless)
    assert board.names(("ManaValueParity:Even",)) == board.even_mana_value
    assert board.names(("ManaValueParity:Odd",)) == pytest.approx(
        1 - board.even_mana_value
    )
    assert board.names(("Historic",)) == board.historic
    assert board.names(("Type:Enchantment",)) == board.enchantment
    assert board.names(("EnteredThisTurn",)) == board.entered_this_turn
    # "exactly two colors" is no share the three counts settle
    assert board.names(("ColorCount:EQ:2",)) == board.other_narrowing


@pytest.mark.parametrize(
    ("name", "token"),
    [
        ("Ravnica at War", "ColorCount:GE:2"),
        ("Desecrate Reality", "ManaValueParity:Even"),
        ("Leonin Iconoclast", "Type:Enchantment"),
        ("Force of Despair", "EnteredThisTurn"),
    ],
)
def test_a_measured_narrowing_is_read_off_the_link(name, token):
    links = counted_links(test_card(name))
    assert any(token in link.narrowed for link in links)


def test_a_narrowing_with_a_share_lets_a_priced_link_repeat():
    """Defiler of Souls' "each player sacrifices a monocolored creature" at
    each upkeep: the narrowing now has a reading, so the whitelist's
    narrowing test passes and the edict repeats."""
    card = test_card("Defiler of Souls")
    (link,) = [link for link in counted_links(card) if link.repeatable]
    assert "ColorCount:EQ:1" in link.narrowed
    assert COMMANDER.reads(link.narrowed)
    assert (
        impact(card, COMMANDER, "theirs")[0]
        > impact(test_card("Doom Blade"), COMMANDER, "theirs")[0]
    )


def test_the_measured_activation_rate_is_recorded_and_read_by_neither_number():
    """Decision 3 (2026-11-30) is on hold (Dan, 2026-12-01): an ability that
    asks mana is used on its share of your mana, as before; the measured rates
    are on the board, unread."""
    from mtg_utils._analysis.links.impact import times

    for board in (LIMITED, BRAWL, COMMANDER):
        assert len(board.activations) == 6
        weights = turn_weights(3, board)
        left = sum(w for _t, w in weights)
        middle = 3 + left / 2
        assert times("activated", 3, board, repeatable=True, mana=3) == pytest.approx(
            left * min(1.0, middle * board.spare_mana / 3)
        )


def test_a_trigger_on_your_creature_dying_goes_off_at_the_measured_rate():
    """Grave Pact's "Whenever a creature you control dies": the measured rate
    of your creatures dying a round (E25 item 4 by turn for limited; E24 for
    Brawl and Commander), not the stated event rate (Dan's decision,
    2026-11-30). Mayhem Devil's sacrifice of any player's permanent keeps
    the stated rate."""
    card = test_card("Grave Pact")
    (link,) = [link for link in counted_links(card) if link.repeatable]
    assert link.rate_event == "dies"
    once = replace(BRAWL, your_deaths=(1.0,))
    assert uses(link, 4, BRAWL) == pytest.approx(
        uses(link, 4, once) * BRAWL.your_deaths[0]
    )
    judith = [
        link
        for link in counted_links(test_card("Judith, the Scourge Diva"))
        if link.repeatable
    ]
    assert judith
    assert all(link.rate_event == "dies" for link in judith)
    devil = [
        link for link in counted_links(test_card("Mayhem Devil")) if link.repeatable
    ]
    assert devil
    # "whenever a player sacrifices a permanent": yours and an opponent's
    rows = {link.rate_event.row for link in devil}
    assert rows == {"gave_permanent+their_gave_permanent"}


def test_limiteds_rate_of_your_creatures_dying_is_read_by_turn():
    assert LIMITED.your_creatures_leaving("dies", 3) < LIMITED.your_creatures_leaving(
        "dies", 8
    )
    assert LIMITED.your_creatures_leaving("leaves", 30) == LIMITED.your_leaves[-1]
    assert COMMANDER.your_creatures_leaving("dies", 2) == COMMANDER.your_deaths[0]


def test_the_spread_of_creature_counts_is_the_measured_one():
    """Dan's decision, 2026-11-30: the measured spread of a player's creature
    counts in place of a Poisson around the board's mean (E25 item 8 for
    limited; E24 for Brawl and Commander). A single kill its player does not
    time (Royal Assassin's {T}, each turn it is out) finds an opposing
    creature as often as the spread says one is there; a spell is held until
    one is (Dan's rule, 2026-12-01), so only its narrowing thins it, read
    among boards with a creature, and it takes the measured level a cast
    (``kill_level``, E31)."""
    for board in (LIMITED, BRAWL, COMMANDER):
        assert board.at_least("theirs", 0) == pytest.approx(1.0, abs=0.001)
        assert board.at_least("yours", 0) == pytest.approx(1.0, abs=0.001)
        assert board.carried() == pytest.approx(board.at_least("yours", 1))
    # a Poisson of limited's mean has no creature of the opponent's 0.20 of the
    # time; measured, 0.30
    assert LIMITED.none_named("theirs", 1.0) == pytest.approx(0.299)
    _value, assassin = impact(test_card("Royal Assassin"), LIMITED, "theirs")
    assert assassin is not None
    assert not timed(assassin, LIMITED)
    named = LIMITED.names(assassin.narrowed)
    assert per_use(assassin, LIMITED, "theirs", turn=5) == pytest.approx(
        1 - LIMITED.none_named("theirs", named, turn=5)
    )
    _value, swords = impact(test_card("Swords to Plowshares"), LIMITED, "theirs")
    assert swords is not None
    assert timed(swords, LIMITED)
    assert per_use(swords, LIMITED, "theirs", turn=2) == pytest.approx(
        LIMITED.kill_level
    )


def test_a_creature_in_combat_with_the_card_is_there_when_it_fights():
    """Engulfing Slagwurm's "Whenever this creature blocks or becomes blocked
    by a creature, destroy that creature": the creature is there whenever
    the trigger goes off, so no spread of counts thins it."""
    card = test_card("Engulfing Slagwurm")
    (link,) = [link for link in counted_links(card) if link.repeatable]
    assert per_use(link, COMMANDER, "theirs") == pytest.approx(1.0)


def test_a_planeswalker_has_its_own_stay():
    """Dan's decision, 2026-11-30: a planeswalker stays on its own measured
    curve (limited's Kaplan-Meier estimate to five turns, then its last
    measured hazard; Brawl's own; Commander takes limited's), for both
    numbers."""
    from mtg_utils._analysis.links.impact import _still_out, stays_as

    assert stays_as(test_card("Liliana of the Veil")) == "planeswalker"
    assert stays_as(test_card("Sol Ring")) == "other"
    for board in (LIMITED, BRAWL, COMMANDER):
        assert turns_out(3, board, "planeswalker") < turns_out(3, board, "other")
    table = LIMITED.survives_planeswalker
    assert _still_out(LIMITED, "planeswalker", 7) == pytest.approx(
        table[-1] * (table[-1] / table[-2]) ** 2
    )
    assert COMMANDER.survives_planeswalker == LIMITED.survives_planeswalker
    assert BRAWL.survives_planeswalker != LIMITED.survives_planeswalker


def test_a_counter_the_card_places_itself_sets_what_it_can_take():
    """Dan's decision, 2026-11-30: "with a counter on it" stays the board's
    stated share, except where the card places that counter itself: Bounty
    Hunter's kill takes the creatures its own {T} marks, no more."""
    from mtg_utils._analysis.links.impact import own_counters

    hunter = test_card("Bounty Hunter")
    value, link = impact(hunter, COMMANDER, "theirs")
    assert link is not None
    assert "Counters:GE:1:bounty" in link.narrowed
    # its mark and its kill are both {T} abilities, one a turn between them
    # (CR 107.5): they alternate, so half the marks' uses are kills
    assert link.chained
    placed = own_counters(hunter, {"bounty"}, COMMANDER, "theirs", link.chained)
    alone = own_counters(hunter, {"bounty"}, COMMANDER, "theirs")
    assert placed is not None
    assert alone is not None
    assert placed == pytest.approx(alone / 2)
    unmarked = replace(link, narrowed=())
    assert value == pytest.approx(
        min(
            link_impact(
                unmarked, cast_value(hunter, link), COMMANDER, "theirs", "creature"
            ),
            placed,
        )
    )
    # a card that puts no such counter keeps the stated share
    assert (
        own_counters(test_card("Crumbling Ashes"), {"M1M1"}, COMMANDER, "theirs")
        is None
    )
    # "put a -1/-1 counter on each creature with a -1/-1 counter on it" marks
    # no creature that was not marked
    assert (
        own_counters(test_card("Lockjaw Snapper"), {"M1M1"}, COMMANDER, "theirs")
        is None
    )


def _by_link(name: str):
    card = test_card(name)
    return [
        (card_link_impact(card, link, COMMANDER, "theirs"), link)
        for link in counted_links(card)
    ]


def test_links_of_separate_abilities_are_added():
    """Dan's decision, 2026-11-30: a card's number is the best link among the
    modes of one ability and the sum over separate abilities that can both
    happen in a game: Ashen Rider exiles a permanent as it enters and again
    as it dies."""
    scored = _by_link("Ashen Rider")
    assert len({link.ability for _got, link in scored}) == 2
    best = {}
    for got, link in scored:
        best[link.ability] = max(best.get(link.ability, 0.0), got)
    assert _theirs("Ashen Rider", dies=False) == pytest.approx(sum(best.values()))


# invariant: one ability takes its best link whatever share a return to hand counts
# (the share is 1 on the base, so the rule reads the same there)
@pytest.mark.parametrize(
    "name",
    [
        # the modes of a spell ("Choose one —"; tiered)
        "Prismari Charm",
        "Fire Magic",
        # two abilities that sacrifice the card as they are paid
        "Scrap Compactor",
        # two {T} abilities: one use a turn between them (CR 107.5)
        "Nightscape Master",
        # an Aura's two triggers that take the one creature it enchants
        "Fatal Attraction",
        # "enters or the creature it haunts dies", read twice by phase
        "Orzhov Pontiff",
    ],
)
def test_one_ability_or_one_choice_takes_its_best_link(name):
    card = test_card(name)
    # a return to hand counts the share of turns away (Prismari Charm's and
    # Nightscape Master's bounce): their other mode is now the best link
    scored = [
        (got * kept_away(card, link, COMMANDER), link) for got, link in _by_link(name)
    ]
    assert len({link.ability for _got, link in scored}) == 1
    assert _theirs(name, dies=False) == pytest.approx(max(got for got, _link in scored))


def test_a_use_from_the_hand_is_the_alternative_to_casting():
    """Decree of Pain is cast or cycled, not both: the better of the two."""
    scored = _by_link("Decree of Pain")
    hand = [got for got, link in scored if "|hand:" in link.ability]
    cast = [got for got, link in scored if "|hand:" not in link.ability]
    assert hand
    assert cast
    assert _theirs("Decree of Pain", dies=False) == pytest.approx(max(*hand, sum(cast)))


def test_a_fight_takes_its_own_measured_share():
    """E15 corrected (Dan's decision, 2026-11-30): a kill of no fixed size
    is big enough 1.00 of the time (23 spells), a fight 0.83 (six)."""
    from mtg_utils._analysis.links.impact import _big_enough

    assert COMMANDER.unsized == 1.0
    assert COMMANDER.fight == 0.83
    links = [
        link for link in counted_links(test_card("Prey Upon")) if link.route == "fight"
    ]
    assert links
    assert _big_enough(links[0], COMMANDER) == COMMANDER.fight


# ── the review of the measured values (2026-12-01) ───────────────────────────


def _keys(name: str) -> set[str]:
    """The ability keys of a card's links on other creatures than itself."""
    return {
        link.ability for link in counted_links(test_card(name)) if link.whose != "self"
    }


def test_a_walkers_loyalty_abilities_are_alternatives():
    """CR 606.3: one loyalty ability a turn, each paid from the one loyalty:
    Liliana of the Veil's -2 and -6 are never added, and her number is the
    better of them."""
    card = test_card("Liliana of the Veil")
    assert _keys("Liliana of the Veil") == {"Liliana of the Veil|loyalty"}
    best = max(
        card_link_impact(card, link, COMMANDER, "theirs")
        for link in counted_links(card)
    )
    assert impact(card, COMMANDER, "theirs")[0] == pytest.approx(best)


def test_an_ultimate_waits_on_the_walkers_stay():
    """A minus that costs more loyalty than the walker starts with comes after
    the turns of plus that pay for it, and only while the walker is out
    (``Board.survives_planeswalker``)."""
    from mtg_utils._analysis.links.impact import use_turns

    got = use_turns(
        "activated",
        3,
        COMMANDER,
        repeatable=False,
        loyalty=-6,
        loyalty_wait=3,
        stays="planeswalker",
    )
    # three of your turns after its arrival, the walkers still out then, the counted
    # share that uses it: 0.978 x 0.531 x 0.2351
    ((turn, share),) = got
    assert turn == 6
    assert share == pytest.approx(0.1221, abs=0.0005)


@pytest.mark.parametrize(
    "name",
    [
        # "dies or is put into exile": one trigger phase types per destination
        "Syr Vondam, Sunstar Exemplar",
        # the mark and the kill of one chain (decision 8)
        "Banewhip Punisher",
    ],
)
def test_one_ability_read_twice_is_one_key(name):
    assert len(_keys(name)) == 1


def test_an_attack_trigger_shares_the_tap_of_its_creature():
    """CR 508.1f: attacking taps the creature, so Radha's attack trigger and
    her {T} mana ability are one use a turn between them."""
    from mtg_utils._analysis.links.mana import card_mana_links

    keys = {link.ability for link in card_mana_links(test_card("Radha, Heir to Keld"))}
    assert keys == {"Radha, Heir to Keld|tap"}


def test_a_second_copy_to_discard_counts_as_often_as_a_game_sees_one():
    """Grandeur discards another card with the card's name (CR 903.5b: a
    Commander or Brawl deck holds one): Skoa's grandeur link counts nothing
    there, and in limited only in the share of games that see a second copy
    (0.029, measured), not on every turn Skoa is out (0.42 a turn misread)."""
    card = test_card("Skoa, Embermage")
    (grand,) = [link for link in counted_links(card) if link.needs_copy]
    assert card_link_impact(card, grand, COMMANDER, "theirs") == 0
    limited = card_link_impact(card, grand, LIMITED, "theirs")
    always = card_link_impact(
        card, grand, replace(LIMITED, second_copy_seen=1.0), "theirs"
    )
    assert limited == pytest.approx(LIMITED.second_copy_seen * always)
    assert 0 < limited < 0.05


def test_edicts_take_a_creature_from_each_player_who_has_one():
    """Decision 6 applied to edicts, under Dan's rule of 2026-12-01: an edict
    its player times is cast when an opponent has a creature. "Each opponent
    sacrifices a creature" on Fleshbag Marauder's own enters trigger takes
    one from the opponent it is timed for and one from each other opponent
    who has one at the pooled spread's share (1 + 2 x 0.59 in Commander); a
    one-player edict the caster aims takes 1 (Diabolic Edict). Grave Pact's,
    on a creature of yours dying, comes when it comes: each opponent at that
    turn's share."""
    fleshbag = test_card("Fleshbag Marauder")
    link = next(link for link in counted_links(fleshbag) if link.whose != "self")
    assert link.own_moment
    assert timed(link, COMMANDER)
    expected = 1 + (COMMANDER.opponents - 1) * COMMANDER.at_least("theirs", 1)
    assert per_use(link, COMMANDER, "theirs", "creature", 3) == pytest.approx(expected)
    assert expected == pytest.approx(2.18, abs=0.01)
    edict = test_card("Diabolic Edict")
    (one,) = counted_links(edict)
    assert per_use(one, COMMANDER, "theirs") == pytest.approx(1.0)
    assert _theirs("Diabolic Edict", dies=False) == pytest.approx(cast_by(2, COMMANDER))
    pact = test_card("Grave Pact")
    (each,) = counted_links(pact)
    assert not timed(each, COMMANDER)
    assert per_use(each, COMMANDER, "theirs", "other", 6) == pytest.approx(
        COMMANDER.opponents * COMMANDER.at_least("theirs", 1, 6)
    )


def test_the_spread_is_read_by_turn_and_its_engine_tail_at_limiteds_mean():
    """E25 item 8 by turn for limited, E24 by turn for Commander and Brawl
    (rough), with the engine's six or more at limited's measured 7.0."""
    assert LIMITED.at_least("theirs", 1, 2) < LIMITED.at_least("theirs", 1, 8)
    for board in (BRAWL, COMMANDER):
        for row in (*board.your_spread, *board.their_spread):
            assert len(row) <= 8
            assert len(row) < 7 or row[6] == 0.0


def test_a_creature_that_entered_this_turn_is_read_by_the_turn_of_use():
    """E25 item 2: at the end of the opponent's turn 0.348 of their creatures
    entered that turn, at the end of yours 0.024. Force of Despair is an
    instant."""
    from mtg_utils._analysis.links.impact import _at_instant_speed

    assert COMMANDER.names(("EnteredThisTurn",)) == 0.348
    assert COMMANDER.names(("EnteredThisTurn:Yours",)) == 0.024
    card = test_card("Force of Despair")
    (link,) = [
        link for link in counted_links(card) if "EnteredThisTurn" in link.narrowed
    ]
    assert _at_instant_speed(card, link)


@pytest.mark.parametrize("name", ["Sulfurous Blast", "Nefarox, Overlord of Grixis"])
def test_a_cast_timing_and_an_attack_alone_are_ones_own(name):
    links = [link for link in counted_links(test_card(name)) if link.conditional]
    assert links
    assert all(link.own_condition for link in links)


def test_a_mode_chosen_as_the_card_enters_is_no_condition():
    """The owner's ruling of 2026-12-04 (the table step's C8): "A mode chosen
    as the permanent enters (...) is covered by the earlier ruling that such
    a mode is a free choice, like a modal spell's." Frontier Siege: "As this
    enchantment enters, choose Khans or Dragons. (...) • Dragons — Whenever a
    creature you control with flying enters, you may have it fight target
    creature you don't control." Its fight was the controller's own condition
    (DEATH L12, deleted); it is none."""
    links = counted_links(test_card("Frontier Siege"))
    assert links
    assert not any(link.conditional or link.own_condition for link in links)


def test_a_one_shot_its_player_times_finds_its_target():
    """Dan's rule of 2026-12-01: a spell, the card's own enters trigger, or an
    ability counted once is held until there is a creature to aim it at (E15
    corrected, per cast: plain kill spells 1.04 and enters-trigger removal
    1.07 of the number read so), on every board and any turn, and a spell's
    or that trigger's takes the measured level a cast (``kill_level``, E31,
    Dan's ruling of 2026-12-01). Its narrowing still thins it, read among
    boards with a creature (Plummet needs a flyer)."""
    swords = test_card("Swords to Plowshares")
    (exile,) = counted_links(swords)
    engineers = test_card("Arbalest Engineers")
    (enters,) = counted_links(engineers)
    assert enters.own_moment
    for board in (LIMITED, BRAWL, COMMANDER):
        assert timed(exile, board)
        assert per_use(exile, board, "theirs") == pytest.approx(board.kill_level)
        assert per_use(exile, board, "theirs", turn=1) == pytest.approx(
            board.kill_level
        )
        assert timed(enters, board)
        assert per_use(enters, board, "theirs", "creature", 1) == pytest.approx(
            per_use(enters, board, "theirs", "creature")
        )
    # a narrowed timed kill of what a creature IS takes the measured presence
    # (Dan's ruling of 2026-12-01): Plummet's flyer-only
    (plummet,) = counted_links(test_card("Plummet"))
    assert per_use(plummet, LIMITED, "theirs") == pytest.approx(
        LIMITED.kill_level * dict(LIMITED.presence)["WithKeyword:Flying"]
    )


def test_a_loyalty_minus_is_timed():
    """A minus is used once (CR 606.3, counted once a game), so Liliana of
    the Veil's -2 ("target player sacrifices a creature") is aimed at an
    opponent with a creature."""
    lili = test_card("Liliana of the Veil")
    minus = next(link for link in counted_links(lili) if link.loyalty == -2)
    assert timed(minus, COMMANDER)
    assert per_use(minus, COMMANDER, "theirs") == pytest.approx(1.0)


def test_the_wipe_row_reads_a_trigger_on_the_turns_it_goes_off():
    """Grave Pact's "each other player sacrifices a creature" goes off from
    its cast turn on, on boards fuller than every turn pooled: the wipe row
    reads it there (``card_per_use``)."""
    from mtg_utils._analysis.links.impact import card_per_use

    pact = test_card("Grave Pact")
    (each,) = counted_links(pact)
    assert per_use(each, COMMANDER, "theirs") < COMMANDER.wipe_line
    assert card_per_use(pact, each, COMMANDER, "theirs") >= COMMANDER.wipe_line


def test_a_timed_sweep_is_cast_into_the_board_its_player_waits_for():
    """Rule C (Dan's decision of 2026-11-30): a sweep is cast the measured
    delay after the turn it can first be (``cast_board.py``: 2.79 turns in
    limited, carried unscaled to Brawl and Commander), takes that turn's
    mean times the same-turn timing (1.233), each opponent's board alike,
    and counts in the games that reach that turn; the turn is read as it
    falls, board and reach alike, never rounded (the fourth review)."""
    from mtg_utils._analysis.links.impact import card_per_use, reach_at

    card = test_card("Pyroclasm")
    (sweep,) = counted_links(card)
    assert timed(sweep, LIMITED)
    for board in (LIMITED, BRAWL, COMMANDER):
        turn = 2 + board.timed_sweep_delay
        expected = (
            board.players("theirs")
            * board.timed_sweep
            * board.mean_on("theirs", turn)
            * board.killable(2)
        )
        assert card_per_use(card, sweep, board, "theirs") == pytest.approx(expected)
        assert uses(sweep, 2, board) == pytest.approx(reach_at(turn, board))
        assert reach_at(turn, board) < cast_by(2, board)


def test_a_sweep_cast_turn_reads_the_cost_that_sweeps():
    """The fourth review: rule C's first turn is the card's cost feature read
    by structure. Blasphemous Act costs {1} less per creature on the
    battlefield (``read_self_discount``): castable once the board's creatures
    bring it within your lands, never under its one {R} (CR 601.2f); Martial
    Coup sweeps only with X 5 or more (``x_needed``), its caster's choice and
    no condition; Fire Magic's tiers each cost their own (every mode sweeps,
    so no mode share); a convoke or miracle card takes the measured mean."""
    from mtg_utils._analysis.links.cast_turn import sweep_cast_turn

    def sweep_of(name: str):
        return max(
            (lk for lk in counted_links(test_card(name)) if lk.reach == "all"),
            key=lambda lk: lk.amount or 0,
        )

    act = test_card("Blasphemous Act")
    turn, why = sweep_cast_turn(act, sweep_of("Blasphemous Act"), COMMANDER)
    assert why.startswith("a discount")
    assert turn - COMMANDER.timed_sweep_delay < 9
    assert COMMANDER.your_lands[int(turn - COMMANDER.timed_sweep_delay)] >= 1

    coup = sweep_of("Martial Coup")
    assert coup.x_needed == 5
    assert not coup.conditional
    turn, _ = sweep_cast_turn(test_card("Martial Coup"), coup, COMMANDER)
    assert turn == pytest.approx(2 + 5 + COMMANDER.timed_sweep_delay)

    fire = sweep_of("Fire Magic")
    assert fire.modal
    assert fire.every_mode_sweeps
    turn, why = sweep_cast_turn(test_card("Fire Magic"), fire, LIMITED)
    assert why == "its tier's cost"
    assert turn == pytest.approx(1 + 5 + LIMITED.timed_sweep_delay)

    # a tiered spell's sweeping tier at its own cost (Cloud's Limit Break's
    # third tier, {3}{W}: the fifth review)
    limit = sweep_of("Cloud's Limit Break")
    turn, why = sweep_cast_turn(test_card("Cloud's Limit Break"), limit, COMMANDER)
    assert why == "its tier's cost"
    assert turn == pytest.approx(2 + 4 + COMMANDER.timed_sweep_delay)


def test_a_miracle_sweep_is_cast_as_drawn_never_above_its_hard_cast():
    """Terminus by miracle (CR 702.94a) is cast as it is drawn, not held:
    an untimed sweep at its miracle cost, never above its hard cast (the
    fifth review)."""
    from mtg_utils._analysis.links.impact import card_link_impact, link_impact, stays_as

    card = test_card("Terminus")
    (sweep,) = [lk for lk in counted_links(card) if lk.reach == "all"]
    hard = link_impact(
        sweep,
        6,
        COMMANDER,
        "theirs",
        stays_as(card),
        cast_turn=6 + COMMANDER.timed_sweep_delay,
    )
    untimed = link_impact(
        replace(sweep, delivery="triggered:drawn", own_moment=False),
        1,
        COMMANDER,
        "theirs",
        stays_as(card),
    )
    assert card_link_impact(card, sweep, COMMANDER, "theirs") == pytest.approx(
        min(hard, untimed)
    )


def test_a_sweep_bound_its_player_picks_is_read():
    """The fourth review: "Destroy the rest" after choosing up to one
    creature (Duneblast: ``Not:chosen``) and a power bound its player picks
    (Expel the Interlopers' chosen number: ``Power:GE:chosen``) are timed
    sweeps; a lower bound picked at its least names every creature with power
    above 0 (stated: the player's own are not weighed)."""
    from mtg_utils._analysis.links.impact import _timed_sweep

    (dune,) = [lk for lk in counted_links(test_card("Duneblast")) if lk.reach == "all"]
    assert dune.narrowed == ("Not:chosen",)
    assert _timed_sweep(dune, COMMANDER)
    (expel,) = [
        lk
        for lk in counted_links(test_card("Expel the Interlopers"))
        if lk.reach == "all"
    ]
    assert expel.narrowed == ("Power:GE:chosen",)
    assert _timed_sweep(expel, COMMANDER)
    assert LIMITED.names(expel.narrowed) == pytest.approx(1 - LIMITED.power_at_most[0])
    # "greater than that creature's power" (Fell the Mighty): above the least
    # power among the creatures in play, n of them the board's mean
    (fell,) = [
        lk for lk in counted_links(test_card("Fell the Mighty")) if lk.reach == "all"
    ]
    assert fell.narrowed == ("Power:GT:target",)
    n = max(1, round(LIMITED.creatures_on("any")))
    table = LIMITED.power_at_most
    least0 = 1 - (1 - table[0]) ** n
    assert LIMITED.names(fell.narrowed) < 1 - table[0]
    assert LIMITED.names(fell.narrowed) > least0 * (1 - table[0])


def test_an_x_paid_in_mana_is_the_mana_of_the_cast_turn_less_the_rest():
    """The fifth review: Wrath of the Skies' "mana value less than or equal
    to the amount paid", its energy bought with X, is the mana you have on
    the cast turn less the rest of its cost."""
    import math

    from mtg_utils._analysis.links.cast_turn import sweep_cast_turn
    from mtg_utils._analysis.links.impact import with_x

    card = test_card("Wrath of the Skies")
    (sweep,) = [lk for lk in counted_links(card) if lk.reach == "all"]
    assert all(t.endswith(":X") for t in sweep.narrowed)
    turn = sweep_cast_turn(card, sweep, COMMANDER)[0]
    low = math.floor(turn)
    have = COMMANDER.your_mana[low] * (1 - (turn - low)) + COMMANDER.your_mana[
        low + 1
    ] * (turn - low)
    read = with_x(card, sweep, COMMANDER, turn)
    assert read.narrowed[0].endswith(f":{math.floor(have - card['cmc'])}")


def test_an_untap_cost_and_a_crewed_vehicles_attack_wait_out_sickness():
    """CR 107.6: a creature's ability with {Q} in its cost waits as {T} does
    (Order of Whiteclay); a Vehicle crewed is an artifact creature (CR
    301.7, 702.122a), so its trigger on its own attack waits (Goliath
    Truck)."""
    from mtg_utils._analysis.links.deaths import summoning_sick
    from mtg_utils._card_ir.trees import trees_for

    for name in ("Order of Whiteclay", "Goliath Truck"):
        trees = trees_for(test_card(name))
        assert any(summoning_sick(t, u) for t in trees for u in t.units), name


def test_a_sweep_sized_by_an_unread_count_is_a_measured_share_of_a_full_sweep():
    """The fifth review: -X/-X to each other creature, X the cards exiled
    (Specter of Mortality), or damage counted off energy paid (Territorial
    Aetherkite) is a sweep at the measured share of a plain full sweep
    (``counted_sweeps_measure.py``: 0.817), and a wipe where it reaches the
    line; a count the text gives a floor (Essence Pulse's "You gain 2 life",
    -X/-X at least -2/-2) or the board carries (Nibelheim Aflame's creature's
    power: your greatest) is read at it."""
    from mtg_utils._analysis.links.impact import _timed_sweep
    from mtg_utils._analysis.links.labels import sweeps_for_a_row

    for name in ("Specter of Mortality", "Territorial Aetherkite"):
        card = test_card(name)
        (sweep,) = [lk for lk in counted_links(card) if lk.reach == "all"]
        assert sweep.counted_amount, name
        assert _timed_sweep(sweep, COMMANDER), name
        full = replace(sweep, counted_amount=False, chosen_amount=True)
        assert per_use(sweep, COMMANDER, "theirs") == pytest.approx(
            COMMANDER.counted_sweep_share * per_use(full, COMMANDER, "theirs")
        ), name
        assert sweeps_for_a_row(card, COMMANDER), name
    (pulse,) = [
        lk for lk in counted_links(test_card("Essence Pulse")) if lk.reach == "all"
    ]
    assert pulse.counts == "floor:2"
    (aflame,) = [
        lk for lk in counted_links(test_card("Nibelheim Aflame")) if lk.reach == "all"
    ]
    assert aflame.counts == "power:yours"


def test_a_modal_sweep_takes_its_mode_share():
    """A modal spell with a sweep mode is a timed sweep on the measured share
    of casts that take that mode (``modal_sweeps.py``: 0.747), and the card
    takes the best of its modes (Seeker's Folly)."""
    from mtg_utils._analysis.links.impact import _timed_sweep

    sweep = next(
        lk for lk in counted_links(test_card("Seeker's Folly")) if lk.reach == "all"
    )
    assert sweep.modal
    assert _timed_sweep(sweep, LIMITED)
    from dataclasses import replace

    plain = replace(sweep, modal=False)
    assert per_use(sweep, LIMITED, "theirs") == pytest.approx(
        per_use(plain, LIMITED, "theirs") * LIMITED.modal_sweep_share
    )


def test_a_narrowed_timed_kill_takes_its_kinds_measured_figure():
    """Dan's rulings of 2026-11-30 ("Measured by kind", M7) and 2026-12-01
    ("Measured presence for identity kinds"): a narrowed timed kill takes
    its kind's own per-game figure (at most 1: Smother's mana value 3 or
    less); a narrowing about what a creature IS the measured presence p of a
    matching opposing creature over any creature (flyer-only, a Wall,
    legendary, Deathmark's "green or white" as the or); a size bound the
    curve ``1 - (1 - s)^k`` (k fitted); with several opponents each
    ``1 - (1 - x)^opponents``; several narrowings the smaller; a kill only
    of a creature in combat keeps main's share (Divine Verdict); each takes
    the measured level (``kill_level``) on its reading."""
    import math

    (plummet,) = counted_links(test_card("Plummet"))
    (strike,) = counted_links(test_card("Gallant Strike"))
    (smother,) = counted_links(test_card("Smother"))
    figures = dict(LIMITED.timed_named)
    presence = dict(LIMITED.presence)
    assert "WithKeyword:Flying" not in figures
    level = LIMITED.kill_level
    assert per_use(smother, LIMITED, "theirs") == pytest.approx(level)
    assert per_use(strike, LIMITED, "theirs") == pytest.approx(
        level * figures["Toughness:GE"]
    )
    for token in (
        "WithKeyword:Flying",
        "Subtype:Wall",
        "HasSupertype:Legendary",
        "Either:HasColor:Green|HasColor:White",
    ):
        assert LIMITED.narrowing_basis((token,)) == (
            pytest.approx(presence[token]),
            "presence",
        ), token
        assert COMMANDER.timed_names((token,))[0] == pytest.approx(
            1 - (1 - presence[token]) ** COMMANDER.opponents
        ), token
    assert LIMITED.narrowing_basis(("Toughness:LE:2",))[1] == "curve"
    assert LIMITED.timed_names(("WithKeyword:Flying", "Toughness:GE:4"))[0] == (
        pytest.approx(min(presence["WithKeyword:Flying"], figures["Toughness:GE"]))
    )
    assert LIMITED.timed_names(("BlockingSource",)) == (None, 1.0)
    (verdict,) = counted_links(test_card("Divine Verdict"))
    there = COMMANDER.creatures_on("theirs") * COMMANDER.names(verdict.narrowed)
    assert per_use(verdict, COMMANDER, "theirs") == pytest.approx(
        COMMANDER.kill_level * min(1 - math.exp(-there), there)
    )
    _ = plummet


def test_a_fight_spell_and_a_bite_spell_take_one_share_of_the_level():
    """E31 (Dan's ruling of 2026-12-01): a fight spell and a bite spell each
    take ``spell_fight_share`` (0.96) of a plain timed kill, which takes the
    measured level, once whatever the opponents (``test_links_kill_level``
    holds the hand values)."""
    (bite,) = counted_links(test_card("Bite Down"))
    assert bite.bite
    (fight,) = counted_links(test_card("Prey Upon"))
    assert fight.route == "fight"
    (swords,) = counted_links(test_card("Swords to Plowshares"))
    for board in (LIMITED, COMMANDER):
        plain = per_use(swords, board, "theirs")
        assert plain == pytest.approx(board.kill_level)
        assert per_use(bite, board, "theirs") == pytest.approx(
            board.spell_fight_share * plain
        )
        assert per_use(fight, board, "theirs") == pytest.approx(
            board.spell_fight_share * plain
        )


def test_a_supply_capped_use_comes_once_the_supply_has_built_up():
    """Grim Lavamancer's two cards from your graveyard a use cap its uses:
    they fall where the graveyard has filled (limited's measured flow by
    turn), not from turn 1 pro rata."""
    card = test_card("Grim Lavamancer")
    _value, link = impact(card, LIMITED, "theirs")
    assert link is not None
    from mtg_utils._analysis.links.impact import stays_as, uses_by_turn

    count, by_turn = uses_by_turn(link, 1, LIMITED, "theirs", stays_as(card))
    first = dict(by_turn).get(1, 0.0)
    assert first < 0.1 * count
    assert sum(used for _turn, used in by_turn) == pytest.approx(count)


def test_the_two_player_line_is_a_fifth_of_a_plain_kill():
    """The line's yardstick is a plain kill spell with no level (1.00 a cast,
    cast once on curve: Dan's ruling B of 2026-12-01, the line does not move
    with ``kill_level``): the two-player boards' line is 0.20 of one (the line
    fitted to limited's measured counts); Commander's half (Dan's decision,
    2026-12-01)."""
    from mtg_utils._analysis.links.impact import plain_kill

    for board in (LIMITED, BRAWL, COMMANDER):
        assert plain_kill(board) == pytest.approx(1.0, abs=0.01)
        assert plain_kill(replace(board, kill_level=0.5)) == plain_kill(board)
    assert LIMITED.removal_line == pytest.approx(0.2)
    assert BRAWL.removal_line == pytest.approx(0.2)
    assert COMMANDER.removal_line == pytest.approx(0.5)


def test_a_use_counted_once_on_no_known_turn_reads_every_turn_pooled():
    """Satyr Firedancer's trigger on your spell's damage is counted once (the
    conservative rule: an event it has no rate for); it could come on any
    turn the card is out, so its one use reads every turn pooled, not the
    card's first turn out. A Saga's chapter III reads the board two of your
    turns after the Saga enters (CR 715.3c), a turn its facts fix."""
    from mtg_utils._analysis.links.impact import (
        card_per_use,
        stays_as,
        uses_by_turn,
    )

    satyr = test_card("Satyr Firedancer")
    _value, link = impact(satyr, COMMANDER, "theirs")
    assert link is not None
    assert not timed(link, COMMANDER)
    assert card_per_use(satyr, link, COMMANDER, "theirs") == pytest.approx(
        per_use(link, COMMANDER, "theirs", stays_as(satyr))
    )
    saga = test_card("Fall of Gil-galad")
    (chapter,) = [lk for lk in counted_links(saga) if lk.chapter == 3]
    _count, by_turn = uses_by_turn(chapter, 3, COMMANDER, "theirs")
    assert [turn for turn, _used in by_turn] == [5]


def test_an_end_step_sacrifice_of_that_player_takes_one_player_each_turn():
    """Archfiend of Depravity: "At the beginning of each opponent's end step,
    that player chooses up to two creatures they control, then sacrifices
    the rest": one use on each opponent's end step takes that opponent's
    creatures past two, not every opponent's at once (phase's
    ``TriggeringPlayer``, ``DeathLink.active_player``)."""
    (link,) = counted_links(test_card("Archfiend of Depravity"))
    assert link.active_player
    assert not link.each_player
    assert per_use(link, COMMANDER, "theirs") == pytest.approx(
        COMMANDER.past_kept("theirs", 2)
    )


def test_an_edict_of_the_greatest_names_one_of_each_players():
    """ "Each opponent sacrifices a creature with the greatest power among
    creatures that player controls" (Crackling Doom): each player's greatest
    is one of theirs whenever they have a creature, so it takes as
    "each opponent sacrifices a creature" does (Fleshbag Marauder)."""
    doom = test_card("Crackling Doom")
    (edict,) = [lk for lk in counted_links(doom) if lk.route == "sacrifice"]
    fleshbag = test_card("Fleshbag Marauder")
    each = next(lk for lk in counted_links(fleshbag) if lk.whose != "self")
    assert per_use(edict, COMMANDER, "theirs") == pytest.approx(
        per_use(each, COMMANDER, "theirs")
    )


def test_a_counted_cast_adds_to_its_cards_main_effect():
    """Kozilek's Return's graveyard trigger ("an Eldrazi creature spell with mana value 7
    or greater") is counted as often as a spell that dear is cast, .1 to .12 a game: its
    five damage (4.4 creatures on Commander) once, beside the spell's 1.90."""
    card = test_card("Kozilek's Return")
    links = counted_links(card)
    spell = next(lk for lk in links if lk.delivery == "spell")
    value, _best = impact(card, COMMANDER, "theirs")
    alone = card_link_impact(card, spell, COMMANDER, "theirs")
    assert 0.18 < (value - alone) / alone < 0.36  # .24 by hand


def test_a_sweep_of_every_permanent_is_no_measured_creature_sweep():
    """Eye of Singularity's enters trigger reads as "destroy all permanents"
    (phase drops "with the same name as another permanent"): no sweep of
    creatures the cast board was measured for, so no timed board."""
    from mtg_utils._analysis.links.impact import _timed_sweep

    eye = test_card("Eye of Singularity")
    enters = next(lk for lk in counted_links(eye) if lk.own_moment)
    assert "Permanent" in enters.types
    assert not _timed_sweep(enters, COMMANDER)


def test_the_legend_rule_takes_only_a_legendary_copy():
    """CR 704.5j: City of Death's copies of a token you control die to the
    legend rule only where that token is legendary."""
    city = test_card("City of Death")
    legend = [lk for lk in counted_links(city) if lk.route == "legend"]
    assert legend
    assert all("HasSupertype:Legendary" in lk.narrowed for lk in legend)


def test_uses_that_share_a_tap_or_your_mana_are_alternatives():
    """Lavamancer's Skill's two granted {T} abilities share the creature's
    tap (CR 107.5); Scourge of Kher Ridges' two mana abilities share your
    mana; Festering Evil's sacrifice ends the stay its upkeep trigger repeats
    over: the best of each, not the sum."""
    for name in ("Lavamancer's Skill", "Scourge of Kher Ridges", "Festering Evil"):
        card = test_card(name)
        best = max(
            card_link_impact(card, lk, COMMANDER, "theirs")
            for lk in counted_links(card)
        )
        assert impact(card, COMMANDER, "theirs")[0] == pytest.approx(best), name


def test_the_players_own_moments_are_timed():
    """Exploit's "when ~ exploits" (CR 702.110b), a "when you cycle this
    card" trigger (CR 702.29c) and an escape's "when it enters this way" (CR
    702.138c: the card's own enters trigger) each come when the player
    picks."""
    for name in ("Sidisi's Faithful", "Gempalm Incinerator", "Pharika's Spawn"):
        card = test_card(name)
        assert any(
            timed(lk, COMMANDER) for lk in counted_links(card) if lk.whose != "self"
        ), name


def test_the_timed_sweep_is_read_only_inside_its_measured_population():
    """The cast board was measured on creature sweeps of the whole board,
    every narrowing read, a fixed or chosen amount (a modal spell's sweep mode at its
    measured share): "with the same name" (Bile Blight) and a back face's, which comes
    as the card turns over, are outside it; "all creatures and Spacecraft" (Beyond the
    Quiet), a chosen X (Toxic Deluge) and an omen's face (Exude Toxin), cast for itself
    like any sweep, inside."""
    from mtg_utils._analysis.links.impact import _timed_sweep

    def sweep(name):
        return next(lk for lk in counted_links(test_card(name)) if lk.reach == "all")

    assert not _timed_sweep(sweep("Bile Blight"), COMMANDER)
    for name in (
        "Beyond the Quiet",
        "Toxic Deluge",
        "Wrath of God",
        "Scavenger Regent // Exude Toxin",
    ):
        assert _timed_sweep(sweep(name), COMMANDER), name
        turned = replace(sweep(name), back_face=True)
        assert not _timed_sweep(turned, COMMANDER), name


@pytest.mark.parametrize(
    ("name", "faces", "expected"),
    [
        # one face, a token beside it: a Spellgorger Weird (chapter III)
        (
            "Ral and the Implicit Maze",
            False,
            (0.981, 0.691, 1.850),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # one face, Powerstone tokens beside it
        (
            "Terisiare's Devastation",
            False,
            (1.130, 0.804, 4.780),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # one face, no token
        (
            "Pyroclasm",
            False,
            (0.960, 0.630, 1.939),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # two faces: a split card, a battle that transforms
        (
            "Find // Finality",
            True,
            # at Finality's own six mana, not both halves' eight (CR 709.3a): a spell of
            # six is cast .658 for .526 of the copies seen, .433 for .455, .567 for .645
            # by hand .658 x the 2.85 a board waited for holds, nearly all of them dead
            (1.873, 0.862, 3.926),
        ),
        (
            "Invasion of Fiora // Marchesa, Resolute Monarch",
            True,
            # "choose one or both": every legendary creature and every other one, a board it
            # waited for (.886 / .628 / 2.837 on the average one), by hand 1.7 on limited
            (1.610, 1.025, 4.874),
        ),
    ],
)
def test_a_token_the_card_makes_is_no_face_of_it(name, faces, expected):
    """``trees_for`` holds the tree of a token a card makes beside the card's
    own (``trees._known_token_trees``); that tree is no face of the card, so
    a one-face card that makes a token is timed like any one-face sweep, and so
    is the sweep of a card of two faces (``DeathLink.faces``, read off its phase
    face records) that comes with the face's own cast. Each removal number is pinned on the real boards to 3% around
    its value: before the fix Ral read 0.581 / 0.678 / 1.682 and Terisiare's
    Devastation 0.692 / 0.709 / 3.168, outside them; Ral's is checked by hand
    on the on-curve boards in the test below."""
    from mtg_utils._analysis.links import impact as imp
    from mtg_utils._analysis.links.impact import _timed_sweep
    from mtg_utils._analysis.links.labels import creature_removals

    card = test_card(name)
    assert {link.faces for link in card_leave_links(card)} == {faces}
    sweeps = [lk for lk in counted_links(card) if lk.reach == "all" and lk.creature]
    assert sweeps
    for sweep in sweeps:
        assert _timed_sweep(sweep, imp.COMMANDER)
    for board, value in zip(
        (imp.LIMITED, imp.BRAWL, imp.COMMANDER), expected, strict=True
    ):
        assert creature_removals(card, board) == pytest.approx(value, rel=0.03), (
            board.name
        )


def test_a_one_face_saga_that_makes_a_token_sweeps_the_board_it_waits_for():
    """Ral and the Implicit Maze's chapter I ("This Saga deals 2 damage to
    each creature and planeswalker your opponents control") goes off as the
    five-mana Saga enters: the timed sweep of Pyroclasm's test, from turn 5,
    on each opponent's board, though the card also makes a Spellgorger Weird
    token (chapter III)."""
    from mtg_utils._analysis.links.impact import card_per_use, reach_at
    from mtg_utils._analysis.links.labels import removes

    card = test_card("Ral and the Implicit Maze")
    (sweep,) = [lk for lk in counted_links(card) if lk.reach == "all"]
    for board in (LIMITED, BRAWL, COMMANDER):
        turn = 5 + board.timed_sweep_delay
        expected = (
            board.players("theirs")
            * board.timed_sweep
            * board.mean_on("theirs", turn)
            * board.killable(2)
        )
        assert card_per_use(card, sweep, board, "theirs") == pytest.approx(expected)
        assert impact(card, board, "theirs", accepts=removes)[0] == pytest.approx(
            expected * reach_at(turn, board)
        )


def test_the_players_own_cast_triggers_are_timed_and_a_back_face_is_not():
    """Mutate's "whenever this creature mutates" (CR 702.140d: Chittering
    Harvester) is its controller's own moment; heroic's "whenever you cast a
    spell that targets ~" (Agent of the Fates) repeats at the counted rate of
    such spells (``aimed``), and is no one timed use; a chapter on the
    back face of a card that transforms (CR 712.2: Sheoldred // The True
    Scriptures) is reached only when it transforms, at the stated rate."""
    assert any(
        timed(lk, COMMANDER) for lk in counted_links(test_card("Chittering Harvester"))
    )
    heroic = counted_links(test_card("Agent of the Fates"))
    assert {lk.rate_event.row for lk in heroic} == {"aimed:yours"}
    assert not any(timed(lk, COMMANDER) for lk in heroic)
    back = [
        lk
        for lk in counted_links(test_card("Sheoldred // The True Scriptures"))
        if lk.back_face
    ]
    assert back
    assert not any(lk.own_moment for lk in back)
    for lk in back:
        assert uses(lk, 5, COMMANDER) <= COMMANDER.event_rate + 1e-9


def test_a_then_sentence_is_not_under_the_first_sentences_condition():
    """Wolf Strike: "gets +2/+0 until end of turn if it's night. Then it
    deals damage equal to its power": the bite happens either way."""
    for name in ("Wolf Strike", "Burrog Barrage"):
        (bite,) = counted_links(test_card(name))
        assert not bite.conditional, name


def test_a_counter_and_the_kill_that_needs_it_count_once():
    """Banewhip Punisher's enters -1/-1 counter and its sacrifice that
    destroys a creature with a -1/-1 counter are one creature at most: the
    counter that kills an X/1 is the one the sacrifice needs."""
    card = test_card("Banewhip Punisher")
    best = max(
        card_link_impact(card, lk, COMMANDER, "theirs") for lk in counted_links(card)
    )
    assert impact(card, COMMANDER, "theirs")[0] == pytest.approx(best)


def test_a_graveyard_trigger_is_no_wipe_of_its_own():
    """Ugin's Binding's graveyard trigger has no rate and its total is capped
    at the main effect: it puts the card in no wipe row."""
    from mtg_utils._analysis.links.labels import sweeps_for_a_row

    assert not sweeps_for_a_row(test_card("Ugin's Binding"), COMMANDER)


def test_conditions_hold_on_the_one_measured_value():
    """E39 (the owner's rulings of 2026-12-02): every condition holds on the
    one pooled value, 0.70, read from ``data/general_inputs.json``, whoever's
    it is: Gorehorn Raider's raid (the controller's own), Agrus Kos, Spirit of
    Justice's "if it's suspected" and Tidecaller Mentor's threshold (other
    kinds) alike, a use the value times the use with the condition at 1."""
    assert LIMITED.conditional == inputs()["condition"]["value"] == 0.7
    neutral = replace(LIMITED, conditional=1.0)
    for name in (
        "Gorehorn Raider",
        "Agrus Kos, Spirit of Justice",
        "Tidecaller Mentor",
    ):
        link = next(lk for lk in counted_links(test_card(name)) if lk.conditional)
        assert per_use(link, LIMITED, "theirs") == pytest.approx(
            LIMITED.conditional * per_use(link, neutral, "theirs")
        ), name


def test_an_each_opponent_edict_is_a_wipe_only_with_more_than_one_opponent():
    """Dan's decision of 2026-11-30: with one opponent "each opponent
    sacrifices a creature" is removal and no board wipe; with three it is a
    wipe where it reaches the line (Fleshbag Marauder's 2.18)."""
    from mtg_utils._analysis.links.labels import sweeps_for_a_row

    card = test_card("Fleshbag Marauder")
    assert sweeps_for_a_row(card, COMMANDER)
    assert not sweeps_for_a_row(card, BRAWL)
    assert not sweeps_for_a_row(card, LIMITED)
    # only a fixed, read count: "sacrifices X creatures" (Death Cloud) and
    # "a third of the creatures they control" (Pox) stay wipes (the fourth
    # review)
    for name in ("Death Cloud", "Pox"):
        assert sweeps_for_a_row(test_card(name), BRAWL), name


def test_a_creature_tap_ability_waits_out_summoning_sickness():
    """CR 302.6: a creature's activated ability with {T} in its cost can't be
    activated until the creature has been yours since your turn began, so
    Royal Assassin's first use is the turn after its cast; haste lifts it
    (CR 702.10c: Cunning Sparkmage); a noncreature permanent's {T} ability
    does not wait (Rod of Ruin). The one read is ``deaths.summoning_sick``,
    the wait ``impact.use_turns``' own, for both numbers."""
    from mtg_utils._analysis.links.impact import cast_value, stays_as, uses_by_turn

    def first_turn(name: str) -> tuple[bool, float]:
        card = test_card(name)
        (link,) = counted_links(card)
        _count, by_turn = uses_by_turn(
            link, cast_value(card, link), LIMITED, "theirs", stays_as(card)
        )
        unsick = replace(link, sick=False)
        _count, plain = uses_by_turn(
            unsick, cast_value(card, link), LIMITED, "theirs", stays_as(card)
        )
        return link.sick, by_turn[0][0] - plain[0][0]

    assert first_turn("Royal Assassin") == (True, 1)
    assert first_turn("Cunning Sparkmage") == (False, 0)
    assert first_turn("Rod of Ruin") == (False, 0)


def test_the_sixth_reviews_reads_of_counts_and_conditions():
    """The sixth review: a count its player picks is the greatest unless the
    pick gives the creature up (Corpse Explosion's exiled creature card: your
    greatest power; Fling's sacrifice: a creature's mean); "X target
    Mountains ... damage equal to the number put into a graveyard this way"
    is the X paid in mana, on another's condition (Volcanic Eruption); a
    delayed sweep sized by a later event is no sweep on cast (Arcbond); an
    own option that gives up a plain creature is a cost priced by the
    creatures you have, no condition (Heart-Piercer Manticore, since costs
    part one, item 2; the one condition value before it); "dealt damage to
    you this turn" is a combat narrowing (Reciprocate: main's reading)."""
    from mtg_utils._analysis.links.impact import _chance, _timed_sweep, with_x

    def link_of(name, reach):
        return next(lk for lk in counted_links(test_card(name)) if lk.reach == reach)

    assert link_of("Corpse Explosion", "all").counts == "power:yours"
    assert link_of("Fling", "one").counts == "power:mean"
    eruption = link_of("Volcanic Eruption", "all")
    assert eruption.counts == "x-targets"
    read = with_x(test_card("Volcanic Eruption"), eruption, COMMANDER, 7.0)
    assert read.conditional
    assert not read.own_condition
    assert read.count_size > 0
    assert not _timed_sweep(link_of("Arcbond", "all"), COMMANDER)
    manticore = next(
        lk
        for lk in counted_links(test_card("Heart-Piercer Manticore"))
        if lk.route == "damage"
    )
    assert manticore.gives_up
    assert manticore.sacrifices == 1
    assert _chance(manticore, COMMANDER) == pytest.approx(1.0)
    (recip,) = [
        lk for lk in counted_links(test_card("Reciprocate")) if lk.reach == "one"
    ]
    assert COMMANDER.timed_names(recip.narrowed) == (None, 1.0)


def test_a_delayed_trigger_s_own_object_is_whose_its_filter_says():
    """Green Dragon's "whenever a creature an opponent controls is dealt damage,
    destroy it" is made by its own entering: the "it" is the damaged creature."""
    board = BOARDS["limited"]
    theirs, link = impact(test_card("Green Dragon"), board, "theirs")
    assert link.whose == "theirs"
    assert 0.3 < theirs < 0.55
    assert impact(test_card("Green Dragon"), board, "yours")[0] == 0
