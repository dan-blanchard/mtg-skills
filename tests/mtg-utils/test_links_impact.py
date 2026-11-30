"""The impact number (``_analysis.links.impact``) on real cards (ADR-0056).
The tests pin what the arithmetic orders, never a number a constant sets."""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from mtg_utils._analysis.links.deaths import (
    card_death_links,
    card_death_waits,
    card_leave_links,
    feeds,
)
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    board_under,
    card_link_impact,
    cast_by,
    cast_value,
    counted_links,
    impact,
    link_impact,
    per_use,
    turns_out,
    uses,
)
from mtg_utils.testkit import test_card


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
        # each of your turns against once
        ("Royal Assassin", "Doom Blade"),
        # each opponent against one opponent
        ("Fleshbag Marauder", "Cruel Edict"),
        # a sweep each turn against a sweep once
        ("Pestilence", "Massacre Girl"),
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
    # once a turn it is out, and a creature is out fewer turns than the game has
    assert out / 2 < _yours("Viscera Seer") <= min(out, ever)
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
    assert death_impact((wait,), (), blade) <= 1
    assert death_impact((wait,), (), blade) == pytest.approx(
        impact(blade, COMMANDER, "any", dies=True)[0]
    )
    assert impact(wrath, COMMANDER, "any", dies=True)[0] == pytest.approx(
        _theirs("Wrath of God") + _yours("Wrath of God")
    )


def test_a_minus_loyalty_ability_is_used_once():
    """One loyalty ability of a permanent a turn (CR 606.3), and a minus one
    takes loyalty away (606.4): Ob Nixilis Reignited's -3 destroys one
    creature a game, not one each turn; Elspeth Tirel's -5 waits a turn of
    +2 before it can be paid (she enters with 4), and takes less than Wrath
    of God."""
    ob = test_card("Ob Nixilis Reignited")
    assert _theirs("Ob Nixilis Reignited") <= 1
    assert impact(ob, COMMANDER, "theirs")[0] == pytest.approx(
        _theirs("Doom Blade"), abs=0.05
    )
    tirel = test_card("Elspeth Tirel")
    (sweep,) = [link for link in counted_links(tirel) if link.reach == "all"]
    # -5 against 4 printed: one turn of +2 first
    assert (sweep.loyalty, sweep.loyalty_wait) == (-5, 1)
    assert uses(sweep, 5, COMMANDER) == cast_by(6, COMMANDER)
    assert _theirs("Elspeth Tirel") < _theirs("Wrath of God")


def test_a_plus_loyalty_ability_is_used_each_turn():
    """Chandra, Pyromaster's +1 pings a creature on each of your turns."""
    pyromaster = test_card("Chandra, Pyromaster")
    (ping,) = counted_links(pyromaster)
    assert ping.loyalty == 1
    assert uses(ping, 4, COMMANDER) == turns_out(4, COMMANDER)


def test_a_minus_x_loyalty_ability_is_a_minus():
    """phase writes Chandra Nalaar's -X as removing X loyalty counters."""
    nalaar = test_card("Chandra Nalaar")
    link = next(link for link in counted_links(nalaar) if link.verb == "DealDamage")
    assert link.loyalty == -1
    assert link_impact(link, 4, COMMANDER, "theirs") <= 1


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
    assert _theirs("Crypt Rats") < _theirs("Wrath of God")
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
    assert _theirs("Cyclonic Rift", dies=False) < _theirs("Wrath of God")


def test_a_static_shrink_thins_the_arrivals_too():
    """Under Elesh Norn, Grand Cenobite's -2/-2 a creature that small dies as
    it enters, Norn's kill: Pestilence gains nothing on her board."""
    from mtg_utils._analysis.need_reads import kills_gained

    norn = board_under(test_card("Elesh Norn, Grand Cenobite"), COMMANDER)
    survive = norn.creatures / COMMANDER.creatures
    assert norn.arrivals == pytest.approx(COMMANDER.arrivals * survive)
    assert kills_gained(norn, test_card("Pestilence")) <= 0


def test_damage_kills_none_below_one_and_all_past_the_table():
    assert COMMANDER.killable(-1) == COMMANDER.killable(0) == 0
    assert COMMANDER.killable(len(COMMANDER.toughness_at_most)) == 1
    assert COMMANDER.killable(13) > COMMANDER.toughness_at_most[8]


def test_a_sweep_takes_the_creatures_that_are_there():
    (wrath,) = card_leave_links(test_card("Wrath of God"))
    assert per_use(wrath, LIMITED, "theirs") == pytest.approx(LIMITED.creatures)
    assert per_use(wrath, COMMANDER, "theirs") == pytest.approx(
        COMMANDER.opponents * COMMANDER.creatures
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
    dear = replace(sorcerer, mana=8)
    assert uses(sorcerer, 3, COMMANDER) == turns_out(3, COMMANDER)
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
    """Blasphemous Act costs nine: it takes the board it is big enough for, in
    the share of games that reach its turn, and no less."""
    (act,) = card_leave_links(test_card("Blasphemous Act"))
    expected = per_use(act, COMMANDER, "theirs") * uses(act, 9, COMMANDER)
    assert _theirs("Blasphemous Act") == pytest.approx(expected)
    assert 0 < uses(act, 9, COMMANDER) < 1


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
    assert (COMMANDER.removal_line, COMMANDER.wipe_line) == (0.5, 2.0)
    assert (LIMITED.removal_line, LIMITED.wipe_line) == (0.2, 0.75)
    assert (BRAWL.removal_line, BRAWL.wipe_line) == (0.2, 0.75)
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
    started = 1 - math.exp(
        -COMMANDER.creatures_on("any") * COMMANDER.killable(again.amount)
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


def test_a_walkers_minus_that_makes_tokens_is_counted_once():
    """Elspeth Tirel's -2 makes three Soldiers once a game, not each turn."""
    from mtg_utils._analysis.links.impact import bodies

    assert bodies(test_card("Elspeth Tirel"), COMMANDER) <= 3


# ── the 2026-11-29 verification of the number ──────────────────────────────────


def test_keep_one_sacrifice_the_rest_counts_what_is_left():
    """Cataclysm: each opponent keeps a creature of about 1.64 (a Poisson
    count): about 2.5 of theirs a use, not 4.92."""
    assert 2.3 < _theirs("Cataclysm") < 2.7


@pytest.mark.parametrize(
    "name", ["Nevinyrral's Disk", "Planar Collapse", "Perilous Vault", "Urza's Sylex"]
)
def test_a_sweep_that_removes_its_card_counts_once(name):
    assert _theirs(name, dies=False) <= _theirs("Wrath of God") + 0.01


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
    assert uses(seer, 1, COMMANDER) > 5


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
    """Ajani, Strength of the Pride's 0 exiles Ajani with what it takes."""
    assert _theirs("Ajani, Strength of the Pride", dies=False) < 5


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
    506.2), the share of their creatures that attack."""
    aetherize = _theirs("Aetherize", dies=False)
    assert aetherize == pytest.approx(_theirs("Settle the Wreckage", dies=False))
    assert 0.5 < aetherize < COMMANDER.creatures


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
        assert _theirs(name, dies=False) > 1.5, name


def test_a_supply_caps_the_uses():
    """Vona, Butcher of Magan's 7 life a use: no more than the life you can
    spare over a game (``Board.spare_life``)."""
    (link,) = [
        link
        for link in counted_links(test_card("Vona, Butcher of Magan"))
        if link.spends
    ]
    assert uses(link, 4, COMMANDER) <= COMMANDER.spare_life / 7


def test_each_players_upkeep_goes_off_each_turn_of_a_round():
    """The Abyss destroys a creature at each player's upkeep: on the
    opponents' side three a round, against Royal Assassin's one a turn."""
    (abyss,) = counted_links(test_card("The Abyss"))
    assert uses(abyss, 4, COMMANDER, "theirs") == pytest.approx(
        3 * uses(abyss, 4, COMMANDER)
    )
    assert uses(abyss, 4, COMMANDER, "yours") == pytest.approx(
        uses(abyss, 4, COMMANDER)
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
    for name in ("Cursed Scroll", "Goblin Snowman", "Pentarch Paladin"):
        assert _theirs(name, dies=False) < 1, name


def test_the_board_reads_its_supplies_and_combat_rates():
    """Stated, each from the board's own shares: two other untapped creatures
    on fewer than all of your turns; a blocked attack rarer than an attack."""
    assert 0 < COMMANDER.untapped_others(2) < COMMANDER.untapped_others(1) < 1
    assert COMMANDER.combat_rate("becomes_blocked") < COMMANDER.attack_rate
    assert COMMANDER.combat_rate("exerted") == COMMANDER.attack_rate / 2
    assert COMMANDER.supply("life", 5) == COMMANDER.spare_life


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
    assert _theirs("Doom Blade", dies=False) == pytest.approx(0.98, abs=0.02)


def test_an_x_the_player_picks_reads_one_way():
    """Ugin's and Pernicious Deed's "mana value X or less" both read 1.0: the
    X is picked to take what the player wants; Ugin's "one or more colors" is
    the coloured share (1 - artifact)."""
    assert COMMANDER.names(("Cmc:LE:X",)) == 1.0
    assert COMMANDER.names(("Cmc:LE:X", "ColorCount:GE:1")) == pytest.approx(
        1 - COMMANDER.artifact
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


def test_a_tribe_the_card_makes_is_capped_by_what_it_makes():
    """Omnath, Locus of Rage's Elementals die no more often than it makes
    them; not a one-in-twenty share."""
    from mtg_utils._analysis.links.impact import bodies

    card = test_card("Omnath, Locus of Rage")
    # its landfall Elementals come at the land-drop rate from the turn after
    # its seven-mana cast (Dan's decision, 2026-11-30): fewer than one a game
    made = bodies(card, COMMANDER)
    assert 0.5 < made < 1
    assert _theirs("Omnath, Locus of Rage", dies=False) <= made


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


def test_each_upkeeps_tokens_do_not_wait_for_the_next_turn():
    """Verdant Force's "At the beginning of each upkeep, create a 1/1 green
    Saproling creature token": an opponent's upkeep comes round after the
    cast, so ``bodies`` takes no step wait (``impact.own_turn_step``, the test
    the removal number uses)."""
    from mtg_utils._analysis.links.bodies import card_body_links
    from mtg_utils._analysis.links.impact import bodies, own_turn_step, times

    card = test_card("Verdant Force")
    (body,) = card_body_links(card)
    assert (body.step, body.turns) == ("Upkeep", "each")
    assert own_turn_step(body) == ""
    assert bodies(card, COMMANDER) == pytest.approx(
        times("triggered:phase", 8, COMMANDER, repeatable=True, stays="creature")
    )
