"""What a card makes itself belongs to the group and the amount its own lines name
(ADR-0070's amendment of 2026-12-25; the coordinator's G770 (2)): real cards, limited."""

import pytest

from mtg_utils._analysis.links import (
    ability_boost_impact,
    boost_impact,
    deaths,
    draws,
    fed,
    gates,
    how_many,
    how_often,
    impact,
    life,
    made_body_impact,
    mana_impact,
    mana_use,
    token_counts,
)
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.life_impact import UNREAD_AMOUNT, left_word, life_moved
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


def _alive(name: str, kind: str, turn: int) -> float:
    held = token_counts.own_tokens(test_card(name), (kind,), LIMITED, turn)
    return sum(one.count for one in held)


# invariant: the reader is new
def test_the_tokens_alive_beside_the_card():
    # one Golem as it enters: whole on the turn it comes, two thirds of them left some
    # four turns on (a made token's stay)
    assert _alive("Sandstorm Salvager", "Token", 3) == pytest.approx(1.0, abs=0.02)
    assert 0.55 < _alive("Sandstorm Salvager", "Token", 7) < 0.75
    # a Goblin each combat, each staying as a token does: two or so by turn 7
    assert 1.6 < _alive("Howlsquad Heavy", "Subtype:Goblin", 7) < 2.6
    # none of a kind it does not make
    assert _alive("Howlsquad Heavy", "Subtype:Elf", 7) == 0


def test_a_counter_on_each_creature_token_finds_the_cards_own():
    # .5 uses a game, each with the Golem beside it seven times in ten, and the average
    # deck's tokens (.07 of the others): .35 to .6 counters, .23 without its own
    placed = boost_impact.boosted(test_card("Sandstorm Salvager"), LIMITED).events
    assert 0.35 < placed < 0.6


def test_other_goblins_have_haste_the_cards_own_too():
    # 2.28 Goblins, each a 1/1 that attacks on its first able turn .45 of the time and
    # is blocked a fifth of it: .8 life, beside .06 for the average deck's Goblins
    life = boost_impact.boosted(test_card("Howlsquad Heavy"), LIMITED).life
    assert 0.6 < life < 1.2


def test_x_is_the_number_of_humans_the_horn_made_too():
    # its first Human there three times in four, .3 of the average deck's, and those of
    # the uses before: two a use, no more one (.48 uses beside .81 as it enters)
    made = impact.bodies(test_card("Horn of Gondor"), LIMITED)
    assert 1.6 < made < 2.4


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # one use at max speed (had by the end of .34 .53 .63 .68 of turns 5 to 8), never on
        # the turn it came (CR 302.6): the Goblins of the combats before are .75, 1.4, 1.9
        # and more, itself one, .1 others: 2.7
        ("Howlsquad Heavy", 2.2, 3.2),
        # 1.56 uses of itself, its two copies there on .6 of the turns after, .2 others: 3.7
        ("The Notary Hobbits", 3.3, 4.1),
        # .54 of the third chapter, on its own turn (the log says .538 a copy): the two
        # Villains of two turns before at .61 each, a third of 2.5 others: 1.09
        ("Avengers: Under Siege", 0.95, 1.25),
    ],
)
def test_mana_for_each_of_a_type_counts_its_own(name, low, high):
    assert low < mana_impact.mana_made(test_card(name), LIMITED) < high


@pytest.mark.parametrize(
    ("board", "low", "high"),
    # .60 / .51 / .60 copies' games get to chapter III, half a round of +2/+1 on a 2/2
    # (.85) for each of 1.36 Knights (.61 of chapter I's, .75 of chapter II's), and
    # the deck's (.168 / .031 / .043): .40 / .27 / .31
    [(LIMITED, 0.35, 0.48), (BRAWL, 0.23, 0.31), (COMMANDER, 0.26, 0.36)],
    ids=lambda b: getattr(b, "name", ""),
)
def test_a_chapter_finds_the_knights_of_the_chapters_before(board, low, high):
    got = ability_boost_impact.ability_boosts(test_card("History of Benalia"), board)
    assert low < got.yours < high
    # Q2.2, chapter III read on its own turn (a quick pass row)
    rows = {name for part in got.parts for name, _status in part.inputs}
    assert ability_boost_impact.CHAPTER in rows


def test_the_chapters_before_made_no_more_than_they_say():
    # three at each of four chapters: .4, .5, .61 and .75 of them left at the fifth is
    # 6.8, and 2.4 others; half a round of +2/+2 (1.15) x the .19 copies whose
    # game gets to it, not the .62 that come: 1.0
    card = test_card("Summon: Knights of Round")
    assert 0.75 < ability_boost_impact.ability_boosts(card, LIMITED).yours < 1.05


def test_what_one_resolution_makes_stands_as_it_goes_on():
    # X Fractals with X counters each: over the casts of turns 3 to 12 the mean of the
    # squares, 1.2 to 14.5, is 3.85; the Fractals of an older Jadzi are not among them
    card = test_card("Jadzi, Steward of Fate // Oracle's Gift")
    assert 3.4 < boost_impact.boosted(card, LIMITED).events < 4.3


def test_the_food_of_the_chapter_before_is_counted():
    # .76 of the third chapter, one and the Food of the second (one in ten used by
    # then), and a few of the deck's: 1.1 to 1.5 counters
    placed = boost_impact.boosted(test_card("Welcome to Sweettooth"), LIMITED).events
    assert 1.1 < placed < 1.5


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # 2.23 uses of itself and .085 other Elves on turns 3 to 8: 2.4
        ("Elvish Archdruid", 2.2, 2.6),
        # 2.61 uses of itself, .07 Elves of yours and .056 x 1.9 of theirs: 3.05
        ("Priest of Titania", 2.8, 3.3),
        # 2.23 uses of itself and .15 other Raccoons: 2.55
        ("Muerra, Trash Tactician", 2.35, 2.75),
    ],
)
def test_mana_for_each_of_a_type_is_the_types_counted_share(name, low, high):
    # half your creatures (1.05 a use) stood here on limited, where the type is counted
    assert low < mana_impact.mana_made(test_card(name), LIMITED) < high


def test_where_no_file_counts_a_type_half_your_creatures_stays():
    # half of Commander's 2.73 creatures is 1.37 a use; the Hobbits are three, two of
    # them tokens there on .6 of the turns after they came: 2.2, 1.6 times the half
    half = mana_impact.TRIBE_SHARE * COMMANDER.your_creatures
    uses = impact.turns_out(5, COMMANDER, "mana_creature", wait=1)
    made = mana_impact.mana_made(test_card("The Notary Hobbits"), COMMANDER)
    assert 1.4 < made / (half * uses) < 1.8


def test_a_creature_made_a_bear_each_combat_is_one_of_your_bears():
    # one more each combat: .95, 1.7, 2.2, 2.5, 2.7 at ages 0 to 4, on .75 .47 .30 .18
    # .10 turns out, 3.2 creature-turns at +2/+2 (.5 to 1.2 a turn, own turns 3 to 7): 3.0
    links = card_boost_links(card := test_card("Beorn the Fierce"))
    (static,) = (lk for lk in links if lk.held == "static")
    assert 2.5 < boost_impact.link_boosted(static, card, LIMITED).value < 3.4


def test_a_spell_that_copies_itself_brings_the_second_equipment():
    # 1.07 where the average deck's other Equipment (.22) alone holds the condition
    card = test_card("Brass Knuckles")
    assert 3.2 < boost_impact.boosted(card, LIMITED).yours < 4.5


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # two Spawns given up 1.38, and as another option tapped on the 1.97 turns after,
        # 1.1 of them there and 1.1 Eldrazi of the deck's: 5.7
        ("Path of Annihilation", 5.0, 6.4),
        # its own Food from the turn it came, there on .7 of the 1.93 turns, .3 of the
        # deck's: 1.6 (one tap a game: .7)
        ("Night of the Sweets' Revenge", 1.2, 2.0),
    ],
)
def test_what_the_card_makes_taps_for_the_mana_it_hands_out(name, low, high):
    assert low < mana_impact.mana_made(test_card(name), LIMITED) < high


def test_the_card_its_first_line_takes_back_sets_off_the_second():
    # .21 uses a game were .91 points; the creature card taken back in .71 of the seen
    # copies is one amass more each: 3.5
    made = made_body_impact.made_bodies(test_card("Along the Crooked Way"), LIMITED)
    assert 2.8 < made.value < 4.3


def test_the_land_it_made_a_creature_taps_while_the_creature_stands():
    # one {G} more on each tap of the land while both are there: the Cub's own stay, and
    # the land's stay as a creature (about 1.9 own turns, the Cub's arrival turn one of
    # them), a third of the mana with a use: .6 to .8, where every turn the Cub is out
    # read 1.07
    card = test_card("Badgermole Cub")
    assert 1.8 < mana_impact.mana_made(card, LIMITED) < 2.6
    used = mana_use.mana_with_a_use(card, LIMITED)
    assert 0.6 < used.yours < 0.8
    assert mana_use.MADE_LAND in [word for word, _verb in used.left]


@pytest.mark.parametrize(
    ("board", "low", "high"),
    # ONE each attack is .70 on Brawl and .73 on Commander; the Treasures of the upkeeps
    # before make it a third more, whose spells take most of them
    [(BRAWL, 0.8, 1.1), (COMMANDER, 0.85, 1.15)],
    ids=lambda b: getattr(b, "name", ""),
)
def test_its_treasures_are_counted_where_no_game_reaches_the_last_turn(
    board, low, high
):
    # no game of Brawl's counts reaches turn 20: nothing made then is left over
    aimed = life_moved(test_card("Smaug the Magnificent"), board).aimed
    assert low < aimed < high


# invariant: the draw reads as on the base of 2026-12-25, where the scope was unread
def test_you_gain_1_life_beside_each_opponents_loss_is_yours():
    # .6 times you gain life with its own {T} among them (.2 without), half of them paid
    # and delivered: .3
    drawn = cards_gained(test_card("Niv-Mizzet, Ghost Counsel"), LIMITED)
    assert 0.2 < drawn < 0.4


# invariant: the average deck's artifacts never reach six, so the condition's one value
# stands, as on the base: the small chance its own Constructs bring is not put in its place
def test_its_own_tokens_never_lower_a_condition_on_several():
    card = test_card("Metallurgic Summonings")
    (back,) = draws.card_draw_links(card)
    assert gates.share(back, card, COMMANDER) is None
    # how many instants and sorceries come back no file holds: there may be none
    assert cards_gained(card, COMMANDER) == 0


def _events(name: str, board: impact.Board = LIMITED) -> float:
    """How often over a game the one trigger of a card that waits for a kind goes off,
    its own part beside the average deck's."""
    card = test_card(name)
    ((tree, unit, event),) = [
        (tree, unit, event)
        for tree in trees_for(card)
        for unit in tree.units
        if (event := how_often.event_of(tree, unit)) and event.of
    ]
    event = fed.fed_event(card, tree, unit, event, board)
    out = impact.arrival_profiles(
        impact.printed_value(card), board, impact.stays_as(card)
    )
    return sum(n for _turn, n in how_often.over(event, board, out))


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # its own death once (.55 of the copies of a two-drop), and one in twenty of the
        # .9 others that die while it is out: once in all was .87
        ("Rundvelt Hordemaster", 0.5, 0.62),
        # its own .49 less the row's .3 of it, and .3 of the .79 others: .57
        ("Xathrid Necromancer", 0.5, 0.65),
        # .4 Saprolings at an average out, each dying .17 a round, 1 in 100 others: .1
        ("Slimefoot, the Stowaway", 0.07, 0.14),
        # its own .25, .34 Elementals made and a third of them dead while it is out
        ("Omnath, Locus of Rage", 0.3, 0.45),
        # a creature more a Mutant each combat, 1 to 2.5 of them, each dying .16 a round,
        # a third of it on your turn: .18; .19 of the .7 others there: .04
        ("Jenova, Ancient Calamity", 0.17, 0.27),
        # either of two types: Elves .06, Berserkers .01 of the .87 that die
        ("Skemfar Avenger", 0.04, 0.09),
        # its own .5 and a tenth or so of the others: a Zombie or a Mutant
        ("The Ghoul, Gunslinger", 0.45, 0.68),
        # an attacker of two types: its own death on your turn (.15), and .012
        ("Kithkin Mourncaller", 0.11, 0.21),
    ],
)
def test_a_type_that_dies_is_its_share_of_your_deaths_and_its_own(name, low, high):
    assert low < _events(name) < high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # its own attack on .42 of the 2.5 turns after it came, and a Lizard among the
        # attackers of .09 of the rest: 1.09
        ("Hired Claw", 0.95, 1.2),
        # .795 Bears of 4/4, each attacking .42 of the turns after: .29; a creature of
        # power 4 among the others' attacks on a sixth of .9 turns: .15
        ("The Earth King", 0.35, 0.55),
        # itself .42 of the turns after it came, and a Bat in twenty of the attackers
        ("Zoraline, Cosmos Caller", 0.58, 0.76),
    ],
)
def test_a_type_that_attacks_is_its_share_of_your_attackers_and_its_own(
    name, low, high
):
    assert low < _events(name) < high


# invariant: held before, and the counted share of a kind must not take it
def test_an_army_its_own_lines_amass_attacks_as_a_creature_does():
    # no count of tokens holds an Army: the line reads one creature's attack each turn
    tree = trees_for(test_card("March from the Black Gate"))[0]
    assert [how_often.event_of(tree, u) for u in tree.units if u.trigger_event] == [
        None,
        None,
    ]


# invariant: a card of the colour it asks has no counted share (the owner, 2026-12-16)
def test_a_colour_asked_by_a_card_of_it_keeps_the_condition_value():
    card = test_card("Ayara, First of Locthwain")
    events = [
        event
        for tree in trees_for(card)
        for unit in tree.units
        if (event := how_often.event_of(tree, unit))
    ]
    assert events
    assert all(e.narrowed and not e.of for e in events)


# invariant: the number moves, never what a commander is found to wait for (G781 (5))
@pytest.mark.parametrize(
    "name", ["Omnath, Locus of Rage", "Slimefoot, the Stowaway", "Rundvelt Hordemaster"]
)
def test_the_death_stays_a_need_of_the_card(name):
    links = [
        *draws.card_draw_links(test_card(name)),
        *life.card_life_links(test_card(name)),
    ]
    assert any(link.delivery == "triggered:dies" for link in links)


def _made_by(name: str, delivery: str, board: impact.Board = LIMITED) -> float:
    card = test_card(name)
    (made,) = [m for m in card_body_links(card) if m.delivery == delivery]
    return impact.body_worth(card, made, board)


def test_the_eggs_it_has_just_made_answer_its_own_condition():
    # Palani's Hatcher: .74 of the copies are cast, .96 of them there at the combat that
    # follows, with both Eggs: .72; a turn later .68 are, and the other Egg on .68 of
    # those: .32; no third Egg. Once at the condition value was .52
    assert 0.95 < _made_by("Palani's Hatcher", "triggered:phase") < 1.12
    assert 0.7 < _made_by("Palani's Hatcher", "triggered:phase", BRAWL) < 0.85


# invariant: what asks for none of the kind, or for what it alone makes, reads as it did
def test_a_condition_its_own_line_alone_answers_waits_as_before():
    assert 0.5 < _made_by("Ophiomancer", "triggered:phase") < 0.65


def test_a_price_of_its_own_tokens_two_abilities_ask_is_no_chance():
    # Skeletal Vampire comes with two Bats: one for each ability that gives one up
    prices = [
        link
        for link in deaths.card_leave_links(test_card("Skeletal Vampire"), "you")
        if link.role == "cost"
    ]
    assert len(prices) == 2
    for link in prices:
        assert link.unpriced == ()
        assert (link.counter_uses.each, link.counter_uses.start) == (1, 1)


def test_a_tap_handed_to_less_than_one_token_a_turn_still_had_a_use():
    # "Creature tokens you control have {T}: Add": Insidious Roots' own .06 to .23 Plants
    # a turn (rounded to none was 0) beside the tokens among the average deck's
    # creatures, a fifth of them: .55 or so of mana with a use, .15 with the Plants alone
    card = test_card("Insidious Roots")
    used = mana_use.mana_with_a_use(card, LIMITED).yours
    assert 0.45 < used < 0.75


# invariant: held before; the average deck's menace holds no creature the card suspects
def test_a_creature_the_card_suspects_is_no_average_creature_with_menace():
    # J. Jonah Jameson: one creature suspected as he comes, a Treasure as it attacks
    tree = trees_for(test_card("J. Jonah Jameson"))[0]
    assert [how_often.event_of(tree, u) for u in tree.units if u.trigger_event] == [
        None,
        None,
    ]
    used = mana_use.mana_with_a_use(test_card("J. Jonah Jameson"), LIMITED).yours
    assert 0.3 < used < 1


# invariant: held before; an option's token stands in no count of the card's own
def test_a_tap_handed_to_what_one_ability_of_a_walker_makes_stays_one_a_game():
    # Tyvar Kell: 1.3 to 2 Elf Warriors a game by the zero ability, .1 Elves without
    assert 0.15 < mana_use.mana_with_a_use(test_card("Tyvar Kell"), LIMITED).yours < 0.6


def test_whoever_its_own_line_makes_discard_sets_off_whenever_a_player_discards():
    # "whenever one or more players discard": the target opponent, as it comes
    tree = trees_for(test_card("Hostile Investigator"))[0]
    (watching,) = [u for u in tree.units if u.trigger_event == "discarded"]
    assert [index for index, _said in fed.does_it(tree, watching)] == [0]


# invariant: held before; "each opponent discards" is no less a player's discard
def test_each_opponents_discard_is_a_players_discard():
    # Tinybones, Pocket Nuisance: .8 of a discard as it comes, .2 of others' a game
    lost = life_moved(test_card("Tinybones, Pocket Nuisance"), LIMITED).theirs
    assert 0.8 < lost < 1.2


def test_a_line_that_comes_with_the_card_finds_no_later_token():
    # the counters come as it enters, the Spirits when a creature dies later: the copy
    # that comes then finds the average deck's creatures alone, 1.86 counters
    placed = boost_impact.boosted(test_card("Abzan Ascendancy"), LIMITED).events
    assert 1.75 < placed < 1.95


def test_a_count_of_creatures_nobody_holds_is_not_the_cards_own_alone():
    # "a red creature of yours": no file counts it, and the Goblins the card makes are
    # no count of the deck's
    card = test_card("Howlsquad Heavy")
    asker = card_boost_links(card)[0]
    assert not how_many.levels_of(
        "yours:HasColor:Red",
        card,
        LIMITED,
        7,
        out=True,
        itself=False,
        asker=asker,
    )


# invariant: the reading of the base, held against a mutation
def test_a_mutant_token_dies_as_often_as_your_creatures_leavings_are_deaths():
    # Jenova draws for a Mutant that dies on your turn: a made token's stay loses
    # creatures to more than death, and only the deaths' share of the loss is one (every
    # leaving a death: .57)
    drawn = cards_gained(test_card("Jenova, Ancient Calamity"), LIMITED)
    assert 0.4 < drawn < 0.5


# invariant: the reading of the base, held against a mutation
def test_one_or_more_goes_off_once_an_attack_with_any_of_the_kind_in_it():
    # Bitter Work draws once an attack with a creature of the kind in it, however many
    # attack (each attacker counted on its own: .275)
    drawn = cards_gained(test_card("Bitter Work"), LIMITED)
    assert 0.23 < drawn < 0.26


# invariant: the reading of the base, held against the creature tokens' share
def test_tokens_you_control_that_are_no_creature_tokens_take_no_creatures_share():
    # "each token you control", Treasures and Food among them: not the share of your
    # creatures that are tokens (.365 by it). How many stand no file holds: a word
    card = test_card("For the Common Good")
    (gain,) = life.card_life_links(card)
    assert left_word(gain, card, LIMITED) == UNREAD_AMOUNT
    assert life_moved(card, LIMITED).yours == 0
