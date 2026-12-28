"""What a card's OWN lines bring of the event another of its lines waits for, beside what
other cards bring (``links/fed.py``): its mills, the abilities of a kind it activates,
its damage past a creature's toughness, a creature it gives back, a card of an opponent's
it lets you cast.

Each range is a tenth either way of a hand figure (``impact/own-feeds/hand.tsv``): the
uses of the line that brings the event, times how often one use brings it, and the
ladder's .1 a turn past the one it arrives on for what other cards bring. A card off a
library is a land .425 of the time, a creature .343."""

import copy

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import fed, how_often, supplies
from mtg_utils._analysis.links.boost_impact import boosted
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import (
    COMMANDER,
    LIMITED,
    bodies,
    turn_weights,
)
from mtg_utils._analysis.links.life_impact import life_moved
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.crosswalk.reads import iter_cost_leaves, tag_of
from mtg_utils._card_ir.trees import (
    build_trees,
    seed_records,
    seed_trees,
    trees_for,
)


def _of_lines(*lines: dict) -> dict:
    """A card of the test's own: the body of Madame Masque with triggers of other
    cards, for what no real card has together."""
    oid = "two-lines-of-the-tests-own"
    record = {**testkit.test_phase_records("Madame Masque")[0], "triggers": [*lines]}
    seed_records(oid, [record])
    seed_trees(oid, build_trees(oid, [record]))
    return {**testkit.test_card("Madame Masque"), "oracle_id": oid}


def _line(name: str, index: int) -> dict:
    return testkit.test_phase_records(name)[0]["triggers"][index]


def _brought(card: dict, line: int) -> float:
    """How often over a game the card's own lines bring what one of them waits for."""
    tree = trees_for(card)[0]
    out = sum(weight for _t, weight in turn_weights(5, LIMITED, "creature"))
    return out * fed.beside(card, tree, tree.units[line], LIMITED)


def _beside(name: str, line: int, board=LIMITED) -> float:
    card = testkit.test_card(name)
    tree = trees_for(card)[0]
    return fed.beside(card, tree, tree.units[line], board)


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # three cards as it enters or attacks, 1.245 times: one or more of them a
        # creature 1 - .6565^3 = .717, one Zombie however many; .117 beside
        ("Sidisi, Brood Tyrant", 0.91, 1.11),
        # two cards on each of 2.118 upkeeps: one or more a land 1 - .575^2 = .669; .212
        ("Crawling Sensation", 1.47, 1.79),
        # its outlast .424 times, and nothing else activates it
        ("Herald of Anafenza", 0.38, 0.47),
        # one loyalty ability on each own turn it is out: 1.38, never one for each printed
        ("Ajani Unrelenting", 1.24, 1.52),
        # it has no exhaust ability of its own: the ladder's .1 on 2.118 turns
        ("Rangers' Aetherhive", 0.19, 0.23),
        # she connives as she enters, .73 a copy seen: the turn's second draw, past her
        # draw step's (CR 701.50a); .16 beside. Never one at the condition value: .51
        ("Madame Masque", 0.80, 0.98),
    ],
)
def test_a_token_comes_as_often_as_the_cards_own_line_brings_its_event(card, low, high):
    assert low < bodies(testkit.test_card(card), LIMITED) < high


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # .669 times it enters, 5 damage at a creature there .86, toughness 4 or less .94
        # (a creature of toughness 5 dies of it with none to spare); .115 beside
        ("Magmatic Galleon", 0.60, 0.73),
        # the creature it takes as it enters goes back at the turn's end: .628, once; .092
        ("Zidane, Tantalus Thief", 0.65, 0.79),
        # .788 cards of theirs exiled, a land .425 of the time, which is no spell; .117
        ("Gonti, Night Minister", 0.39, 0.48),
    ],
)
def test_a_treasure_comes_as_often_as_the_cards_own_line_brings_its_event(
    card, low, high
):
    assert low < mana_made(testkit.test_card(card), LIMITED) < high


def test_a_mill_brings_each_card_a_trigger_names():
    """Dreadhound, "or a creature card is put into a graveyard from a library": one life
    for EACH creature of the three (.594 x 3 x .343 = .61). Skola Grovedancer: .467
    cards at {2}{G} each, a land .425, and .194 beside. Syr Konrad mills a card off each
    library: two creatures' chances a use, four in a game of four."""
    assert 0.42 < _beside("Dreadhound", 1) < 0.52  # over 1.31 turns out
    dancer = life_moved(testkit.test_card("Skola Grovedancer"), LIMITED).yours
    assert 0.35 < dancer < 0.43
    two, four = (_beside("Syr Konrad, the Grim", 1, at) for at in (LIMITED, COMMANDER))
    assert 0.10 < two < 0.15
    assert four > 1.9 * two


def test_a_permanent_that_connives_draws_and_discards():
    """Kang connives on each of .493 attacks: the turn's second draw, .192 beside. Toluz
    as she enters, .837 a copy seen: a discard, over 2.27 turns out. Doctor Doom, King
    of Latveria waits for a LAND discarded, "it connives" said of a Villain of yours."""
    drained = life_moved(testkit.test_card("Kang, Temporal Tyrant"), LIMITED).yours
    assert 0.60 < drained < 0.75
    assert 0.33 < _beside("Toluz, Clever Conductor", 1) < 0.41
    assert _beside("Doctor Doom, King of Latveria", 0) > 0


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # .61 of its mill's creatures, .07 of others' mills, and every creature that
        # dies: 1.28 of yours and theirs leave over its turns out, x .77 that die; .95
        ("Dreadhound", 1.44, 1.76),
        # creatures dying: 1.61 leave x .78; .22 of its own mills, .09 beside; .95
        ("Syr Konrad, the Grim", 1.31, 1.61),
        # another artifact of yours goes: .26 in its sets over .92 turns, .09 beside; .95
        ("Ultron the Annihilator", 0.30, 0.37),
    ],
)
def test_each_of_several_ways_a_card_moves_is_counted_as_itself(card, low, high):
    """ "Whenever a creature dies OR a creature card is put into a graveyard from a
    library": the deaths as every death trigger reads them, never the ladder's step."""
    assert low < life_moved(testkit.test_card(card), LIMITED).theirs < high


def test_on_commander_the_creatures_of_three_opponents_die_too():
    """Dreadhound: .71 of yours leave x .78, .77 of each of three opponents' x .77, and
    .54 of its own mill: 2.87 firings, a life of each of three opponents, x .95 = 8.2."""
    lost = life_moved(testkit.test_card("Dreadhound"), COMMANDER).theirs
    assert 7.3 < lost < 9.1


def test_the_card_that_dies_is_one_of_the_creatures_that_died():
    """Inga Rune-Eyes, "when Inga dies, draw three cards if three or more creatures died
    this turn": of the turns with a death a tenth have three, and three of the dying see
    each such turn, .21. .451 deaths x .27 on her later turns x 3 x .95 = .35, beside the
    .567 of her scry."""
    assert 0.85 < cards_gained(testkit.test_card("Inga Rune-Eyes"), LIMITED) < 0.98


def test_a_creature_may_be_one_of_the_creatures_its_own_text_taps():
    """Raff, "you may tap two untapped creatures you control": himself and one other, so
    .714 casts x the .79 of turns with a second creature x .95. Tradewind Rider's {T}
    has tapped it already: two others."""
    raff = card_draw_links(testkit.test_card("Raff, Weatherlight Stalwart"))
    assert [link.spends for link in raff] == [(("tapped", 1),)]
    drawn = cards_gained(testkit.test_card("Raff, Weatherlight Stalwart"), LIMITED)
    assert 0.48 < drawn < 0.59
    rider = card_leave_links(testkit.test_card("Tradewind Rider"))
    assert {link.spends for link in rider} == {(("tapped", 2),)}


def test_a_line_about_the_card_itself_is_not_paid_by_tapping_it():
    """Altar Golem, "tap five untapped creatures you control: untap this creature", is
    tapped already, and Captain Janeway, "tap an untapped creature you control: this
    creature can't be blocked this turn", must attack: five and one OTHERS. Sandsower
    taps an opposing creature for its three: two others."""
    spent = {
        name: {
            supplies.others_tapped(tree, leaf, supplies.activation_spend(leaf))
            for tree in trees_for(testkit.test_card(name))
            for unit in tree.units
            for leaf in iter_cost_leaves(getattr(unit.node, "cost", None))
            if tag_of(leaf) == "TapCreatures"
        }
        for name in ("Altar Golem", "Captain Janeway, Endgame", "Sandsower")
    }
    assert spent == {
        "Altar Golem": {("tapped", 5)},
        "Captain Janeway, Endgame": {("tapped", 1)},
        "Sandsower": {("tapped", 2)},
    }


def test_a_price_the_card_pays_with_itself_alone_asks_no_supply():
    """Field Surgeon, "tap an untapped creature you control": itself will do. No supply
    of none is left on a link to be divided by."""
    (surgeon,) = trees_for(testkit.test_card("Field Surgeon"))
    (paid,) = (unit.node.cost for unit in surgeon.units)
    assert supplies.cost_spends(surgeon, paid) == ()
    for name in ("Field Surgeon", "Captain Janeway, Endgame"):
        assert not card_readout(testkit.test_card(name), LIMITED).errors


def test_an_exhaust_ability_is_activated_once_by_its_card():
    """Rangers' Refueler, "whenever you activate an exhaust ability, draw a card": its
    own {4} once, in .69 of the copies seen, and .222 beside."""
    assert 0.80 < cards_gained(testkit.test_card("Rangers' Refueler"), LIMITED) < 0.98


def test_a_card_cast_from_their_library_is_a_spell_you_do_not_own():
    """Vaan, Street Thief casts .135 cards of theirs: the .50 turns with a hit (his own
    body's .47, a Scout's, and on the turns it brings none the others' of its kinds, a
    fifth to a seventh of them by the kinds' counted share), .27 of the cards exiled then
    (a land is no spell, CR 305.9). With .13 by other ways, each grows its 1.28 creatures
    of the kinds: .344."""
    vaan = boosted(testkit.test_card("Vaan, Street Thief"), LIMITED)
    assert 0.31 < vaan.events < 0.38


def test_a_mill_of_several_brings_a_batch_once():
    """Colossal Grave-Reaver, "one or more creature cards": .887 mills of three, .717 of
    them with a creature, over 1.31 turns out: .485 a turn, never 1.03 a card."""
    assert 0.44 < _beside("Colossal Grave-Reaver", 1) < 0.53


def test_nobody_else_activates_this_creatures_ability():
    """Herald of Anafenza, "this creature's outlast ability": other cards bring none."""
    tree = trees_for(testkit.test_card("Herald of Anafenza"))[0]
    event = how_often.event_of(tree, tree.units[1])
    assert event is not None
    assert how_often.on_turn(event, LIMITED, 5) == (0.0, 0.0)


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # "one or more Dragons", a Dragon with haste: its own .315 on each of 1.65
        # turns out (.52) and on the turns it brings none the others', a Dragon among
        # them one in sixteen on the turns he is out (.061): .52 looks x .95, a card and
        # half a one each: .75
        ("Zurgo and Ojutai", 0.68, 0.82),
        # "one or more Birds", a Bird: .30 turns with a hit, x .95: .29
        ("Kastral, the Windcrested", 0.26, 0.32),
    ],
)
def test_a_hit_by_a_kind_the_card_is_counts_its_own_hits(card, low, high):
    assert low < cards_gained(testkit.test_card(card), LIMITED) < high


def test_the_cards_own_hits_come_whole_and_the_others_by_their_kind():
    """Fynn has deathtouch: his own .315 a turn (.61 over his turns out) and of every
    hit counted (1.25) less his own, a tenth (the filed step, no file counting the
    kind): .68 hits, each two poison counters as before; beside the others' his lines
    bring .55. Mu Yanling waits for a creature with flying and has none; Curiosity
    Crafter for a token: nothing beside. Neither for Raiders' Spoils, no Warrior."""
    out = sum(weight for _t, weight in turn_weights(2, LIMITED, "creature"))
    assert 0.52 < out * _beside("Fynn, the Fangbearer", 0) < 0.58
    assert _beside("Mu Yanling, Wind Rider", 1) == 0
    assert _beside("Curiosity Crafter", 0) == 0
    assert _beside("Raiders' Spoils", 0) == 0


def test_a_kind_that_is_no_creature_type_reads_its_counted_share():
    """Virulent Silencer, a nontoken artifact creature: its own .47 hits and .31 of the
    .54 others' (the share of your creatures that are such in its own set, EOE; .15 in
    the sets that play them, .07 over the 24): .64 hits, two counters each."""
    (poison,) = (
        figure.value
        for family in card_readout(
            testkit.test_card("Virulent Silencer"), LIMITED
        ).families
        for figure in family.figures
        if figure.part.startswith("GivePlayerCounter")
    )
    assert 1.22 < poison < 1.32


def test_a_double_strikers_own_hit_counts_twice():
    """Moria Marauder, a Goblin with double strike: its own .61 hits twice (CR 702.4b)
    and .13 of the .64 others': 1.30, x .475 cards a hit: .62. Once over it would be
    .33."""
    assert 0.605 < cards_gained(testkit.test_card("Moria Marauder"), LIMITED) < 0.632


def test_a_life_gain_of_its_own_lines_feeds():
    """South Wind Avatar: another creature of yours dies .74 times over its turns out,
    each a gain, beside .21 gains of other cards: .96 of a drain. Oloro, Ageless Ascetic
    gains at his own upkeep, once a later turn out (.56 a turn); his gain from the
    command zone comes while he is not there to see it."""
    drained = life_moved(testkit.test_card("South Wind Avatar"), LIMITED).theirs
    assert 0.86 < drained < 1.06
    assert 0.5 < _beside("Oloro, Ageless Ascetic", 1) < 0.62


def test_the_cards_own_lifelink_feeds():
    """Aerith Gainsborough attacks (.42) or blocks (.10) on 1.48 later turns and may
    block on the .80 she comes: .85 gains beside .26 of other cards', a counter each
    (1.06); as she dies a tenth as many again go to the legendary creatures beside her,
    herself not among them (CR 109.2): 1.16. Archangel of
    Thune: .52 x .94 + .10 x .70 over 1.65 turns out. Exemplar of Light has none."""
    placed = boosted(testkit.test_card("Aerith Gainsborough"), LIMITED).events
    assert 1.07 < placed < 1.25
    assert 0.31 < _beside("Archangel of Thune", 0) < 0.375
    assert _beside("Exemplar of Light", 0) == 0


def _conniving(controller: str) -> dict:
    """Toluz's "it connives" said of a creature of a player's."""
    line = copy.deepcopy(_line("Toluz, Clever Conductor", 0))
    aimed = {"type": "Typed", "controller": controller, "type_filters": ["Creature"]}
    line["execute"]["effect"]["target"] = {**aimed, "properties": []}
    return line


# invariant: the base reads it so too, and no test held it (a mutation that lived)
def test_a_connive_is_its_permanents_controllers():
    """A creature of yours connives as the card enters (.74 casts): "whenever you
    discard" goes off; one of an opponent's discards their card (CR 701.50a)."""
    waits = _line("Toluz, Clever Conductor", 1)
    assert 0.65 < _brought(_of_lines(_conniving("You"), waits), 1) < 0.81
    assert _brought(_of_lines(_conniving("Opponent"), waits), 1) == 0


# invariant: the base reads it so too, and no test held it (a mutation that lived)
def test_two_kinds_of_token_of_one_line_enter_together():
    """Specimen Collector's Squirrel and Crab come at once: one "one or more tokens"
    (.74 casts), two of "whenever you create a token"."""
    two = _line("Specimen Collector", 0)
    batch = _of_lines(two, _line("Caretaker's Talent", 0))
    assert 0.65 < _brought(batch, 1) < 0.81
    each = _of_lines(two, _line("Rosie Cotton of South Lane", 1))
    assert 1.31 < _brought(each, 1) < 1.61


# invariant: the base reads it so too, and no test held it (a mutation that lived)
def test_a_clue_is_an_artifact():
    """To investigate makes a Clue, an artifact (CR 701.16a, 111.10f): "whenever another
    artifact you control enters" goes off with it, once a cast (.74)."""
    clue, waits = _line("Thraben Inspector", 0), _line("Mechan Assembler", 0)
    assert 0.65 < _brought(_of_lines(clue, waits), 1) < 0.81


# invariant: the base reads it so too, and no test held it (a mutation that lived)
def test_two_lines_that_wait_for_one_event_do_not_feed_each_other():
    """A line "whenever you discard a creature card, it connives" beside "whenever you
    discard one or more cards": both go off on the discards counted, neither on the
    other's."""
    connives = _line("Toluz, Clever Conductor", 0)["execute"]
    line = {**_line("Bone Miser", 0), "execute": connives}
    card = _of_lines(line, _line("Toluz, Clever Conductor", 1))
    assert _brought(card, 1) == 0


# invariant: a card with no line that brings the event was never fed
def test_a_line_that_goes_off_on_the_event_itself_feeds_none():
    """Titania, Voice of Gaea waits for land cards from anywhere and mills nothing."""
    assert _beside("Titania, Voice of Gaea", 0) == 0


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # her Food is a token: .837 times she enters, others' tokens .419 over her turns;
        # a creature besides her to take the counter .78 of the time
        ("Rosie Cotton of South Lane", 0.85, 1.05),
        # its Mutant is another creature: .788, others' creatures 1.013; both x .95
        ("Mighty Mutanimals", 1.54, 1.88),
    ],
)
def test_a_token_the_card_makes_enters(card, low, high):
    """CR 701.7a: to create a token is to put it onto the battlefield."""
    assert low < boosted(testkit.test_card(card), LIMITED).events < high


def test_each_attack_that_makes_a_creature_sets_an_alliance_off():
    """Slash: others' creatures .800 over its turns, a Mutant on each of .388 attacks:
    2 damage each, x .95."""
    slash = life_moved(testkit.test_card("Slash, Reptile Rampager"), LIMITED)
    assert 2.03 < slash.theirs < 2.48


# invariant: a Treasure was no creature before either; the new feed must keep it so
def test_a_token_is_what_it_is_called():
    """A Treasure is no creature, a Soldier no Dragon; a copy of an artifact is one."""
    assert _beside("Prosperous Innkeeper", 1) == 0
    assert _beside("Teeming Dragonstorm", 1) == 0


def test_two_tokens_at_once_are_two_or_one_batch():
    """Teeming Dragonstorm's two Soldiers beside Rosie Cotton's "whenever you create a
    token" are two triggers (her ruling), beside Caretaker's Talent's "one or more
    tokens you control enter" one: .73 times the card enters."""
    two = _line("Teeming Dragonstorm", 0)
    each = _of_lines(two, _line("Rosie Cotton of South Lane", 1))
    assert 1.31 < _brought(each, 1) < 1.61
    batch = _of_lines(two, _line("Caretaker's Talent", 0))
    assert 0.65 < _brought(batch, 1) < 0.81


# invariant: nothing fed this before; the new feed must not
def test_a_populate_asks_a_token_you_have():
    """Nesting Dovehawk populates each combat; with no creature token to copy it makes
    none, and nobody has counted how often you have one."""
    assert _beside("Nesting Dovehawk", 1) == 0


# invariant: nothing fed this before; the new feed must not
def test_a_line_never_feeds_itself():
    """Mechan Assembler, "whenever another artifact you control enters, create a 2/2
    Robot artifact creature token": its Robot is one, and the count of its own uses
    would have no end."""
    assert _beside("Mechan Assembler", 0) == 0


def test_two_lines_that_feed_each_other_are_followed_once():
    """Madame Masque's "whenever you draw your second card each turn, create a Villain"
    beside "one or more tokens you control enter: draw a card", once each turn. The
    Villains bring the draw as often as OTHERS' second draws do (.16), the draws a
    second draw as often as others' tokens do (.16): never each other's again."""
    card = _of_lines(_line("Madame Masque", 1), _line("Caretaker's Talent", 0))
    assert 0.14 < _brought(card, 1) < 0.18
    assert 0.14 < _brought(card, 0) < 0.18


def test_a_line_at_its_tenth_counter_is_no_feed():
    """Shang-Chi grows with each card drawn, 1.82 over his turns, and draws five "when
    the tenth +1/+1 counter is put on" him: in few games, so nothing beside. His two
    lines once called each other without end, and no number of his was read."""
    card = testkit.test_card("Shang-Chi and the Ten Rings")
    assert not card_readout(card, LIMITED).errors
    assert _beside("Shang-Chi and the Ten Rings", 0) == 0
    assert 1.23 < boosted(card, LIMITED).events < 1.9


def test_evidence_and_a_forage_the_card_asks_for_are_collected():
    """Hand (evidence 4 as counted by own turn, .08 on turn 4, .36 on turn 6; a forage
    three cards in the yard): Surveillance Monitor collects .32 as it enters and others
    .12 beside it: .44 Thopters. Evidence Examiner pays the first combat it can (.45)
    and three in ten after it, .66 with others' .19: .85 Clues at .66 cards each.
    Corpseberry Cultivator forages .80 beside others' .17 (a Food beside three cards), at
    .95 counters each."""
    monitor = testkit.test_card("Surveillance Monitor")
    assert 0.39 < bodies(monitor, LIMITED) < 0.49
    examiner = testkit.test_card("Evidence Examiner")
    assert 0.51 < cards_gained(examiner, LIMITED) < 0.62
    cultivator = testkit.test_card("Corpseberry Cultivator")
    assert 0.84 < boosted(cultivator, LIMITED).events < 1


def test_a_line_that_scries_feeds_whenever_you_scry_or_surveil():
    """phase names the action where it names the event: Planetarium of Wan Shi Tong's own
    scry each time it is used, .35 a game over its 1.45 turns out: .24 a turn. To scry 2
    is to scry once (CR 701.22a): Arwen's own .11 beside others' .19, at .95 counters."""
    assert 0.2 < _beside("Planetarium of Wan Shi Tong", 1) < 0.28
    assert 0.26 < boosted(testkit.test_card("Arwen Undómiel"), LIMITED).events < 0.32


# invariant: the figure the base's code reads, by hand from the curve
def test_a_body_made_at_a_hit_reads_the_same_hits() -> None:
    """Etrata, Deadly Fugitive cloaks at her kind's hits, by the same two parts as any
    other line: .46 cloaks a copy seen, never her own beside seven tenths of every hit
    (1.16). By hand: each cloak a card's 2/2 on the curve's stock of the turn it is
    made, .95 a spell resolves: 5.15 (her ward {2} is read by nothing)."""
    etrata = testkit.test_card("Etrata, Deadly Fugitive")
    (points,) = (
        figure.value
        for family in card_readout(etrata, LIMITED).families
        for figure in family.figures
        if family.family == "bodies made (no token)"
    )
    assert 4.9 < points < 5.4


def _points(name: str, family: str) -> float:
    """The points of win chance a family reads a card at, its first figure."""
    readout = card_readout(testkit.test_card(name), LIMITED)
    return next(f.figures[0].value for f in readout.families if f.family == family)


@pytest.mark.parametrize(
    ("name", "family", "low", "high"),
    [
        # "as long as there are three or more cards exiled with this creature": it exiles
        # .81 a game over 3.4 turns out, .24 a turn, so three by the sixth turn after it
        # came .18 of the time; over its turns out .05, not the general .5 (6.84, 1.03)
        (
            "Veteran Survivor",
            "boosts",
            0.216,
            0.325,
        ),  # the step on the same creature, 2026-12-25
        ("Veteran Survivor", "protection", 0.05, 0.1),
        # five growth counters, one each time you gain life (.09 to .19 a turn): 14.7
        ("Comforting Counsel", "boosts", 0.02, 0.1),
    ],
)
def test_a_condition_the_card_alone_feeds_is_there_as_its_lines_bring_it(
    name: str, family: str, low: float, high: float
) -> None:
    assert low < _points(name, family) < high


# invariant: a line that asks a spell of one mana value is no count of your casts
def test_a_feeding_line_with_a_condition_of_its_own_is_not_counted() -> None:
    card = testkit.test_card("Obscura Ascendancy")
    (tree,) = trees_for(card)
    assert fed.tally_asked(tree.units[1]) == ("soul", 5)
    assert _points("Obscura Ascendancy", "boosts") == pytest.approx(
        0.523, abs=0.01
    )  # the step on the same creature, 2026-12-25


@pytest.mark.parametrize(
    ("name", "want"),
    [
        # "as long as this has three (four) or more +1/+1 counters on it": other cards put
        # such counters too, so the tally leaves it to the counters this number reads of
        # the card's own lines (``boost_impact.grown_to_it``)
        ("Skyknight Squire", 2.83),
        ("Vadmir, New Blood", 0.937),
    ],
)
def test_a_threshold_of_its_own_plus_one_counters_is_no_tally(name, want):
    got = boosted(testkit.test_card(name), LIMITED)
    assert got.yours == pytest.approx(want, rel=0.02)
    said = {word for part in got.parts for word in (part.word, *part.marks)}
    assert not said & {fed.TALLIED, fed.TALLIED_LOW}


@pytest.mark.parametrize(
    ("name", "want", "said"),
    [
        # the third card it exiles by itself, one a second main phase it is tapped in
        (
            "Veteran Survivor",
            0.2704,
            fed.TALLIED,
        ),  # the step on the same creature, 2026-12-25
        # a counter each time you gain life: .40 times a copy in the average deck, 3.11
        # in the decks that chose it (2,708 logged copies), so LOW there (G779)
        (
            "Comforting Counsel",
            0.0287,
            fed.TALLIED_LOW,
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_a_threshold_counted_from_its_own_lines_events_says_so(name, want, said):
    read = card_readout(testkit.test_card(name), LIMITED)
    (got,) = (
        figure
        for family in read.families
        for figure in family.figures
        if (family.family, figure.part) == ("boosts", "yours")
    )
    assert got.value == pytest.approx(want, abs=0.001)
    assert said in got.words


def test_a_card_exiled_off_your_library_by_its_own_line_is_the_event() -> None:
    """Laelia: she attacks on .42 of 2.28 turns out, .96 attacks a game, and each exiles
    the top card, played or not (.455 are): one counter each, and .14 for what other
    cards exile."""
    laelia = testkit.test_card("Laelia, the Blade Reforged")
    (placed,) = (
        figure.value
        for family in card_readout(laelia, LIMITED).families
        for figure in family.figures
        if figure.part == "counters placed"
    )
    assert 0.98 <= placed <= 1.16
    assert placed > 2 * cards_gained(laelia, LIMITED)
    # "from your graveyard" alone: no line off the library brings it
    lines = _of_lines(
        _line("Laelia, the Blade Reforged", 0), _line("Rakshasa Vizier", 0)
    )
    assert _brought(lines, 1) == 0
    both = _of_lines(*(_line("Laelia, the Blade Reforged", i) for i in (0, 1)))
    assert _brought(both, 1) > 0
