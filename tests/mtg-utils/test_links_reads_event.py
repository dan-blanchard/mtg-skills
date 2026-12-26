"""One event, one rate, whatever number asks (``links/how_often.py``, ruling G723).

Each range is a tenth either way of a hand figure: the turns a card of its mana value is
out (a creature of 2, 3 and 4 mana: 1.94, 1.48 and 1.17 turns past the one it comes on, 2.77,
2.27 and 1.93 with it) times the counted rate of its event on them."""

import hashlib
from dataclasses import replace
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import aimed, fed, having, how_often
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.boost_impact import boosted, event_rates
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.cost_changes import card_cost_links
from mtg_utils._analysis.links.cost_impact import (
    casts_event,
    mana_saved,
    own_cast_rates_input,
)
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.how_often import HITS, Event
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    OneTurn,
    arrival_profiles,
    bodies,
)
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils._analysis.links.life_impact import life_moved
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._card_ir.trees import trees_for


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # another creature: 1.48 x .80 on your turn, 2.27 x .036 on theirs
        ("Dazzling Angel", 1.14, 1.39),
        # it becomes tapped as it attacks: 1.94 x .40
        ("Compassionate Healer", 0.70, 0.86),
    ],
)
def test_a_life_a_trigger_brings_comes_at_its_events_counted_rate(card, low, high):
    assert low < life_moved(testkit.test_card(card), LIMITED).yours < high


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # an instant or a sorcery of yours, at its own sets' casts: 1.17 x .39 and
        # 1.93 x .08
        ("Murmuring Mystic", 0.55, 0.67),
        # an enchantment of yours dies, in the sets that ask: 1.94 x .09, 2.77 x .07
        ("Warehouse Tabby", 0.33, 0.40),
        # +1/+1 counters put on it: its own adapt's .632, and 1.94 x .1 beside
        ("Basking Broodscale", 0.76, 0.89),
    ],
)
def test_a_token_a_trigger_makes_comes_at_its_events_rate(card, low, high):
    assert low < bodies(testkit.test_card(card), LIMITED) < high


def _event(card: str, unit: int) -> Event | None:
    tree = trees_for(testkit.test_card(card))[0]
    return how_often.event_of(tree, tree.units[unit])


def test_a_creature_entering_reads_the_events_file():
    row = event_rates()["events"]["enters_creature"]
    for turn in (3, 5, 7):
        own, after = how_often.sides("enters_creature", LIMITED, turn)
        assert (own, after) == (
            row["own"]["mean"][turn - 1],
            row["after"]["mean"][turn - 1],
        )


def test_an_event_is_read_off_the_typed_trigger():
    assert _event("Dazzling Angel", 0) == Event("enters_creature")
    assert _event("Haazda Vigilante", 0) == Event(
        how_often.ENTERS_OR_ATTACKS, itself=True
    )
    assert _event("Bakersbane Duo", 1) == Event("spell_mana:4")


def test_enters_or_attacks_is_once_as_it_comes_and_at_its_attacks_after():
    once = Event(how_often.ENTERS_OR_ATTACKS, itself=True)
    turns = how_often.over(once, LIMITED, [(3, [(3, 1.0), (4, 1.0), (5, 0.5)])])
    assert turns == (
        (3, 1.0),
        (4, LIMITED.attack_rate),
        (5, LIMITED.attack_rate / 2),
    )


def test_the_card_comes_after_its_own_turns_events():
    came = Event("enters_creature")
    own, after = how_often.on_turn(came, LIMITED, 5)
    assert how_often.over(came, LIMITED, [(5, [(5, 1.0)])]) == ((5, after),)
    assert own > after > 0


def test_expending_four_asks_the_mana_spent_on_spells_this_turn():
    four, eight = (how_often.sides(f"spell_mana:{n}", LIMITED, 6)[0] for n in (4, 8))
    assert 0.3 < four < 0.6
    assert eight < four / 3


def test_an_event_nobody_counted_reads_its_step_of_the_ladder():
    steps = qp.row(how_often.LADDER_ROW)["steps"]
    for event, step in steps.items():
        on = (0.0, qp.step(step))
        on = on if event == how_often.THEY_AIM else on[::-1]
        assert how_often.sides(event, LIMITED, 6) == on
        assert not how_often.is_counted(Event(event))


def test_a_trigger_that_draws_and_gains_life_has_one_rate():
    card = testkit.test_card("Compassionate Healer")
    found = [*card_life_links(card), *card_draw_links(card)]
    assert {link.rate_event for link in found} == {Event(how_often.TAPPED)}


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # its own outlet, used .53 times a game, and the deck's other creatures given up
        # (.054 a turn): .53 + 1.94 x .04 + 2.77 x .001 = .62
        ("Body Dropper", 0.55, 0.69),
        # no outlet of its own: the average deck's permanents given up alone,
        # 1.48 x .085 + 2.27 x .005
        ("Bloodbriar", 0.12, 0.155),
    ],
)
def test_a_card_that_feeds_its_own_event_fires_at_each_of_its_own_uses(card, low, high):
    """ "Whenever you sacrifice another ...", in firings a game, never below the uses of
    the card's own outlet."""
    record = testkit.test_card(card)
    (link,) = [x for x in card_boost_links(record) if x.event_row.startswith("gave")]
    event = fed.on(link, record, LIMITED).rate_event
    profiles = arrival_profiles(record["cmc"], LIMITED, "creature")
    came = sum(n for _t, n in how_often.over(event, LIMITED, profiles))
    assert low < came < high


def test_a_spell_aimed_at_a_creature_is_a_row_of_the_one_reader():
    five = [how_often.sides(row, LIMITED, 5) for row in aimed.EVENTS]
    assert [round(sum(s), 3) for s in five] == [
        round(aimed.a_round(row, 5), 3) for row in aimed.EVENTS
    ]
    # an opponent aims on their own turn
    theirs = how_often.sides(how_often.THEY_AIM, LIMITED, 5)
    assert theirs == (0.0, pytest.approx(0.1))


def test_a_trigger_that_goes_off_once_does_so_at_its_events_first_coming():
    once = Event(how_often.THEY_AIM)
    turns = how_often.first(once, LIMITED, [(3, [(3, 1.0), (4, 1.0)])])
    assert turns == ((3, pytest.approx(0.1)), (4, pytest.approx(0.09)))


def test_the_first_and_the_third_spell_of_a_turn_read_the_turns_with_so_many():
    first, third = (how_often.sides(f"spells:{n}", LIMITED, 6)[0] for n in (1, 3))
    assert 0.75 < first < 0.9
    assert third < 0.05
    # an opponent's, on the turn after yours
    mine = how_often.sides("noncreature_spells:1", LIMITED, 6)
    assert how_often.sides("their_noncreature_spells:1", LIMITED, 6) == mine[::-1]


@pytest.mark.parametrize(
    ("row", "own"),
    [
        # "a player loses life" (The Master of Lake-town), "their second spell"
        ("you_lose_life", "you_lose_life"),
        ("second_spell", "second_spell"),
        ("discarded", "discarded"),
    ],
)
def test_any_players_event_is_both_sides(row, own):
    mine = how_often.sides(own, LIMITED, 6)
    assert how_often.sides(how_often.of_players(row, "yours"), LIMITED, 6) == mine
    theirs = how_often.sides(how_often.of_players(row, "theirs"), LIMITED, 6)
    assert theirs == mine[::-1]
    both = how_often.sides(how_often.of_players(row, "any"), LIMITED, 6)
    assert both == pytest.approx((sum(mine), sum(mine)))


def test_a_spell_of_one_subtype_is_counted_by_its_kind():
    every = sum(how_often.sides("cast:all", LIMITED, 5))
    lone = how_often.of_a_kind_cast(("Lizard",), "yours", "")
    assert sum(how_often.sides(lone, LIMITED, 5)) < every / 10
    # "a noncreature or Dragon spell": beside the other arm's
    joined = how_often.of_a_kind_cast(("Dragon",), "yours", "cast:noncreature")
    assert joined.startswith("cast:noncreature+")


def test_a_cards_own_outlet_feeds_what_waits_for_a_permanent_to_leave():
    """Oni-Cult Anvil: "{T}, Sacrifice an artifact" beside "Whenever one or more
    artifacts you control leave the battlefield": .83 uses over 3.11 turns out."""
    assert 0.24 < _brought("Oni-Cult Anvil") < 0.29


def _brought(name: str) -> float:
    record = testkit.test_card(name)
    (tree,) = trees_for(record)
    triggers = [unit for unit in tree.units if unit.origin == "trigger"]
    return sum(fed.beside(record, tree, unit, LIMITED) for unit in triggers)


#: .95 delivered; an event's count by own turn and the turn after it, over the turns the
#: card is out (:mod:`arrival`). Each read wrongly before: the figure then, beside it.
@pytest.mark.parametrize(
    ("name", "number", "part", "low", "high"),
    [
        # her own arrival too (.80), beside 1.4 creatures and .64 artifacts: 1.80 before
        ("Haliya, Guided by Light", life_moved, "yours", 2.4, 2.9),
        # its own manifested card enters face down: a land each time it comes, 1.54, and
        # .1 a turn for others (.38): .38 alone before
        ("Threats Around Every Corner", mana_made, "", 1.7, 2.3),
        # the opponents' own count of artifacts given up, never yours: .18 before
        ("Vengeful Tracker", life_moved, "theirs", 0.72, 0.88),
        # a Pirate AND a Vehicle attacked: the one condition value, 1.17 attacks x .7;
        # 1.36 for "somebody attacked"
        ("Fearless Swashbuckler", cards_gained, "", 0.75, 0.92),
    ],
)
def test_an_event_reads_what_its_card_says(name, number, part, low, high):
    got = number(testkit.test_card(name), LIMITED)
    assert low < (getattr(got, part) if part else got) < high


def test_a_warped_permanent_sees_its_own_turn_and_no_other():
    """Weftstalker Ardent, "whenever another creature or artifact you control enters":
    out for its controller's turn alone (CR 702.185a), the entering of that turn."""
    card = testkit.test_card("Weftstalker Ardent")
    warped = replace(LIMITED, face=OneTurn(turn=0.5))
    # .80 come x 1.19 enter on the turn x .95 (HIGH: its own cast takes mana)
    assert 0.81 < life_moved(card, warped).theirs < 0.99


def test_a_legendary_spell_is_counted_as_a_legendary_permanent():
    """Venat, "whenever you cast a legendary spell": .25 cards, not .7 of every spell's
    (.76)."""
    links = card_draw_links(testkit.test_card("Venat, Heart of Hydaelyn"))
    (event,) = [link.rate_event for link in links if link.rate_event]
    assert (event.row, event.narrowed) == ("enters_legendary", False)


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # 3 mana: one or more of either side die on 1.00 halves of its rounds, as counted
        # (the two shares added: 1.33) x .95
        ("Morbid Opportunist", 0.85, 1.05),
        # each one, nontoken: 1.19 x .80, and its own outlet's .33, x .95
        ("High-Society Hunter", 1.18, 1.30),
        # a Bat, a Bird, a Mouse or a Rabbit: .47 of its halves bring one or more (the
        # four shares added: .51) x .95, a scry a quarter card
        ("Valley Questcaller", 0.105, 0.118),
    ],
)
def test_two_sides_shares_are_one_count_and_never_added(card, low, high):
    assert low < cards_gained(testkit.test_card(card), LIMITED) < high


def test_what_dies_on_either_side_is_counted_between_two_players():
    """Own turn 5: creatures of either side die on .247 of the turns, .244 of the
    opponent's; with three opponents each brings their own beside yours."""
    row = "dying:leaves_creature+dying:their_creature_leaves"
    own, after = how_often.sides(row, LIMITED, 5, once=True)
    assert 0.23 < own < 0.26
    assert 0.23 < after < 0.26
    assert how_often.sides(row, LIMITED, 5)[0] > own
    more, others = how_often.sides(row, COMMANDER, 5, once=True)
    assert own < more <= 1
    assert after < others <= COMMANDER.opponents


def test_a_life_gained_is_counted_where_cards_ask_for_it():
    """The sets that print cards asking for it gain more often than the rest (own turn 5:
    .142 a turn for .102): Marauding Blight-Priest .262 gains x .95, .193 before, and
    Ajani's Pridemate .317 of them; the condition reads the same count."""
    priest = life_moved(testkit.test_card("Marauding Blight-Priest"), LIMITED)
    assert 0.22 < priest.theirs < 0.27
    assert 0.27 < boosted(testkit.test_card("Ajani's Pridemate"), LIMITED).events < 0.34
    own, _after = how_often.sides("gained", LIMITED, 5)
    assert 0.13 < own < 0.155
    assert having.this_turn("gained", 5, own=True) == own


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # a colourless spell of yours, one with devoid among them (CR 702.114a), in the
        # sets that ask (four fifths of it MH3): .316 on its later turns, .025 on theirs;
        # .101 with a devoid card counted by its cost's colours
        # (MH3's own decks: 1.15 times the four sets')
        ("Glaring Fleshraker", 0.365, 0.45),
        # an artifact spell: .206 over every set, .468 and .027 in the six that ask;
        # 1.35 times that in its own, TMT
        ("Ravenous Robots", 0.60, 0.73),
        # an enchantment spell in DSK: .484 and .032; .143 over every set
        ("Hallowed Haunting", 0.465, 0.567),
    ],
)
def test_a_spell_only_some_sets_have_is_cast_as_often_as_where_it_is_asked(
    card, low, high
):
    assert low < bodies(testkit.test_card(card), LIMITED) < high


def test_a_colourless_spell_of_seven_mana_is_counted_as_that():
    """It That Heralds the End, "colorless spells you cast with mana value 7 or greater
    cost {1} less to cast": .072 such casts on its later turns out, in the set that asks,
    each saving .87 of a mana as every spell does: .062, never .7 of every colourless
    spell's (.087 before the count held the two together)."""
    card = testkit.test_card("It That Heralds the End")
    assert 0.056 < mana_saved(card, LIMITED).yours.value < 0.069
    row = "cast:colourless|7"
    (link,) = card_cost_links(card)
    event = casts_event(link)
    assert (event.row, event.narrowed) == (row, False)
    # a trigger on such a spell reads the same row; a value nobody counted does not
    tree = trees_for(testkit.test_card("Ugin's Binding"))[0]
    waits = [how_often.event_of(tree, unit) for unit in tree.units]
    assert [(e.row, e.narrowed) for e in waits if e] == [(row, False)]
    five = how_often.casts_of((), ("ColorCount:EQ:0", "Cmc:GE:5"))
    assert (five.row, five.narrowed) != (row, False)
    assert how_often.sides(row, LIMITED, 6)[0] < 0.05


def test_the_casts_by_set_are_the_counted_ones():
    """As ``impact/mend-reads-3/casts-by-set/make.py`` wrote them (2026-12-24), and each
    set's own beside them (``impact/judged-mana/by-set/make_casts.py``, 2026-12-25)."""
    raw = files("mtg_utils").joinpath("data/casts_by_set.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "544d3cf630c98a4d6fe04de541078330714c7900838d34d5d626d877bbdcaf84"
    )


def test_a_kind_every_set_has_keeps_the_count_over_every_set():
    pooled = own_cast_rates_input()["yours"]["own"]["creature"]["mean"]
    assert how_often.sides("cast:creature", LIMITED, 5)[0] == pooled[4]
    assert "creature" not in how_often.casts_by_set()["kinds"]


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # "a creature you control": .806 hit on its later turns out
        ("Enduring Curiosity", 0.735, 0.795),
        # "one or more": the turns with a hit, .515 (.749 cards when it read half a turn)
        ("Elegy Acolyte", 0.465, 0.515),
        # "one or more" again, of a creature a turn sooner: .655 turns with a hit
        ("Grazilaxx, Illithid Scholar", 0.59, 0.655),
    ],
)
# invariant: hits by any creature of yours, no kind asked, stay
def test_a_creature_that_hits_a_player_is_counted(card, low, high):
    assert low < cards_gained(testkit.test_card(card), LIMITED) < high


def _events(card: dict) -> list:
    """Every event of a card's triggers that a row counts."""
    found = (how_often.event_of(t, u) for t in trees_for(card) for u in t.units)
    return [event for event in found if event is not None]


@pytest.mark.parametrize(
    ("card", "row", "once", "narrowed"),
    [
        ("Gonti, Night Minister", "hits_player", False, False),
        # Dragons (only creatures deal combat damage, CR 510.1), a kind a file counts
        ("Zurgo and Ojutai", "hits_player", True, False),
    ],
)
def test_whose_creatures_hit_whom(card, row, once, narrowed):
    events = _events(testkit.test_card(card))
    assert [
        e for e in events if e.row == row and (e.once, e.narrowed) == (once, narrowed)
    ]


def test_a_spell_after_your_first_of_the_turn_makes_a_zombie():
    """Geralf, the Fleshwright, "whenever you cast a spell during your turn other than
    your first spell that turn": a second spell on .351 of your turns while he is out. It
    waits for a rule of our parser: phase drops the "other than", and every spell of
    yours made one (1.78)."""
    made = bodies(testkit.test_card("Geralf, the Fleshwright"), LIMITED)
    assert 0.31 < made < 0.39


# invariant: the base reads it so too, and no test held it (a mutation that lived)
def test_anybodys_creature_that_hits_a_player_is_no_hit_of_yours():
    """Turf War, "whenever a creature deals combat damage to a player": any player's
    creature, any player hit; the count of your creatures' hits is not that."""
    assert not [e for e in _events(testkit.test_card("Turf War")) if e.row == HITS]


# invariant: no damage read a row before; the new row must not take these
@pytest.mark.parametrize(
    "card",
    [
        "Contested War Zone",  # combat damage to you
        "Quilled Greatwurm",  # to anything
        "Imodane, the Pyrohammer",  # an instant's or a sorcery's
    ],
)
def test_other_damage_is_no_hit_of_your_creatures(card):
    assert not any(e.row == "hits_player" for e in _events(testkit.test_card(card)))


# invariant: a mutation that lived; the base reads it rightly
def test_once_each_turn_is_never_let_free():
    """Irreverent Gremlin, "do this only once each turn": a creature of power 2 or less
    comes on so many own turns 5, never as often as such creatures come."""
    counted = having.turn_counts()["enters"]["Power:LE:2"]["own"]
    event = _event("Irreverent Gremlin", 0)
    assert event is not None
    assert event.once
    assert how_often.on_turn(event, LIMITED, 5)[0] == pytest.approx(counted["share"][4])
    let_free = how_often.on_turn(replace(event, once=False), LIMITED, 5)[0]
    assert let_free == pytest.approx(counted["mean"][4])
    assert counted["share"][4] < 0.9 * counted["mean"][4]


# invariant: a mutation that lived; the base reads it rightly
def test_the_second_card_drawn_is_no_second_spell():
    """Mischievous Mystic: .296 of its turns bring a second card, .426 a second spell."""
    assert 0.27 < bodies(testkit.test_card("Mischievous Mystic"), LIMITED) < 0.325


@pytest.mark.parametrize(
    ("card", "kind", "read", "low", "high"),
    [
        # .88 Birds as it enters (itself, a defender) and .1 more for another there in
        # DMU; then .92 creatures come on its 1.14 later own turns, .115 of them with
        # defender there (.054 over every set): .1
        ("Wingmantle Chaplain", "WithKeyword:Defender", bodies, 1.0, 1.17),
        # .8 creatures a turn on 1.45 later turns, .215 colourless: .25; and the .34
        # Spawns its own first line makes: .59 damage
        (
            "Glaring Fleshraker",
            "ColorCount:EQ:0",
            lambda card, board: life_moved(card, board).theirs,
            0.54,
            0.66,
        ),
        # .65 hits on each of 1.3 later turns, .086 of them a Warrior's: .07 to .1
        ("Raiders' Spoils", "Subtype:Warrior", cards_gained, 0.06, 0.11),
        # .45 turns with a hit, 1.44 hits on each, .58 of your creatures Allies: one of
        # them on .71 of those turns: .3 to .4 cards, never .58 of the turns (.28)
        ("Invasion Tactics", "Subtype:Ally", cards_gained, 0.30, 0.38),
        # a creature's death on either side, 1.55, .053 of them a Zombie's: .08; and its
        # own, .46: never 1.55 permanents at .7, never the others' alone
        (
            "Vengeful Dead",
            "Subtype:Zombie",
            lambda card, board: life_moved(card, board).theirs,
            0.46,
            0.57,
        ),
        # "one or more artifact creatures": creatures alone, .18 of them artifacts
        ("Losheel, Clockwork Scholar", "Type:Artifact", cards_gained, 0.19, 0.27),
    ],
)
# invariant: the kinds of a colour the card is not, and of no colour, read as before
def test_a_creature_of_a_kind_comes_as_often_as_the_kind_is_counted(
    card, kind, read, low, high
):
    """The creatures an event counts, times the kind's counted share of yours on that own
    turn, whatever they do: never the one condition value (.7 of them)."""
    record = testkit.test_card(card)
    assert low < read(record, LIMITED) < high
    assert [(e.of, e.narrowed) for e in _events(record) if e.of] == [(kind, False)]


@pytest.mark.parametrize(
    "card",
    [
        "Umbris, Fear Manifest",
        "Maralen, Fae Ascendant",
        "Indelicate Healer",
    ],
)
def test_itself_or_another_of_two_types_counts_those_types_alone(card):
    """A creature of either of two types of yours entering: as often as those kinds
    enter (.09 a turn for Maralen's), never .7 of every creature (.56)."""
    entering = [e for e in _events(testkit.test_card(card)) if "enters" in e.row]
    assert entering
    for event in entering:
        assert "enters_creature" not in event.row
        assert how_often.sides(event.row, LIMITED, 5)[0] < 0.25


def test_a_kind_a_line_of_the_card_turns_a_permanent_into_is_its_own():
    """Jolrael, Voice of Zhalfir turns a land into a flying creature each combat and
    draws as a land creature hits a player: the .54 cards her own land brings, never the
    share of lands among every deck's creatures (.005)."""
    record = testkit.test_card("Jolrael, Voice of Zhalfir")
    assert [e.of for e in _events(record) if e.narrowed] == [""]
    assert cards_gained(record, BRAWL) == pytest.approx(0.537, rel=0.03)


@pytest.mark.parametrize(
    ("board", "cards"),
    [(LIMITED, 0.404), (BRAWL, 0.414), (COMMANDER, 0.657)],
    ids=["limited", "brawl", "commander"],
)
def test_a_group_a_line_turns_into_creatures_without_a_target_is_its_own(board, cards):
    """The Thanos-Copter turns the Vehicles you control, itself among them, into
    artifact creatures and draws as a Vehicle hits a player: never the share of
    Vehicles among every deck's hits (.012 cards on limited)."""
    record = testkit.test_card("The Thanos-Copter")
    assert cards_gained(record, board) == pytest.approx(cards, rel=0.03)


# invariant: the base reads these right; an event that falls back to every deck's
# share has no `narrowed`, only the kind it is read `of`
@pytest.mark.parametrize(
    "card",
    [
        "Ayara, First of Locthwain",
        "Sylvan Anthem",
        "Ivy Lane Denizen",
        "Savra, Queen of the Golgari",
    ],
)
def test_a_colour_the_card_is_has_no_share_of_every_decks(card):
    """A deck that casts the card plays its colour (CR 202.2), so the share of every
    deck, the other colours' among them, is not its share: the condition value."""
    asked = [e for e in _events(testkit.test_card(card)) if e.narrowed or e.of]
    assert asked
    assert [e.of for e in asked] == [""] * len(asked)
    assert how_often.narrow_share(asked[0], 5, LIMITED) == LIMITED.conditional
    said = vr.card_readout(testkit.test_card(card), LIMITED)
    words = {w for fam in said.families for f in fam.figures for w in f.words}
    assert any(w.startswith("HIGH (CR 202.2)") and "own colour" in w for w in words)
    assert not any("R2E.narrowed.j2" in w for w in words)


# invariant: the counted share of a colour the card is not was read before
def test_a_colour_the_card_is_not_keeps_its_counted_share():
    """Bereavement, a black card: "whenever a green creature dies"."""
    asked = [e.of for e in _events(testkit.test_card("Bereavement")) if e.of]
    assert asked == ["HasColor:Green"]


@pytest.mark.parametrize(
    ("card", "read", "hand"),
    [
        # its own entering .83, and the 1.16 creatures that follow, each taken for .7:
        # .81, a life each: 1.6 (the other boards' counts likewise)
        (
            "Ayara, First of Locthwain",
            lambda card, board: life_moved(card, board).yours,
            (1.60, 1.44, 1.43),
        ),
        # a scry 1 for itself none, and for .7 of the creatures that follow it
        ("Sylvan Anthem", cards_gained, (0.325, 0.314, 0.403)),
        # the .97 creatures that follow it, each taken for .7: a counter each
        (
            "Ivy Lane Denizen",
            lambda card, board: sum(
                g.value
                for f in vr.card_readout(card, board).families
                for g in f.figures
                if g.part == "counters placed"
            ),
            (0.68, 0.67, 0.68),
        ),
    ],
)
@pytest.mark.parametrize("board", range(3), ids=["limited", "brawl", "commander"])
def test_a_line_of_its_own_colour_is_sized_at_the_condition_value(
    card, read, hand, board
):
    at = (LIMITED, BRAWL, COMMANDER)[board]
    assert read(testkit.test_card(card), at) == pytest.approx(hand[board], rel=0.03)


def test_a_kind_no_file_counts_or_the_card_makes_itself_keeps_the_condition_value():
    """Fecund Greenshell's "toughness greater than its power" is on no file; the Vehicle
    Mu Yanling makes, which her own line lets fly, is in no average deck's share."""
    for card in ("Fecund Greenshell", "Mu Yanling, Wind Rider"):
        asked = [e for e in _events(testkit.test_card(card)) if e.narrowed]
        assert [e.of for e in asked] == [""]
        assert how_often.narrow_share(asked[0], 5, LIMITED) == LIMITED.conditional
