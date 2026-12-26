"""Single cards the read-through's first judges found misread, the second half
(ADR-0070's amendment "small kinds and single cards"): real cards through the registry's
entry on limited, each inside a range around the figure worked by hand."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import arriving_bodies, how_many, ways
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.learned import learned_lines


def figures(name: str, family: str, board: im.Board = im.LIMITED) -> dict:
    """A family's figures as the page shows them, by part."""
    read = vr.card_readout(testkit.test_card(name), board)
    assert not read.errors
    return {
        one.part: one for x in read.families if x.family == family for one in x.figures
    }


def value(name: str, family: str, part: str, board: im.Board = im.LIMITED) -> float:
    one = figures(name, family, board).get(part)
    return one.value if one else 0.0


def near(got: float, by_hand: float, *, by: float = 0.03) -> bool:
    return abs(got - by_hand) <= by * abs(by_hand) + 0.001


def casts(name: str) -> list[tuple[int, float]]:
    """The own turns a copy seen is cast on, each with its share."""
    card = testkit.test_card(name)
    cost = im.printed_value(card)
    return list(im.cast_turns(cost, ways.as_cast(card, im.LIMITED), im.stays_as(card)))


# ── a card of more than seven mana ────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "counted"),
    [
        # 64,962 of 146,002 copies seen of the 33 cards of eight mana nothing makes cheaper
        ("Armaggon, Future Shark", 0.503),
        # 9,219 of 24,474 of the ten of nine; warped, this is its cast at the full price
        ("Bygone Colossus", 0.377),
    ],
)
def test_a_dearer_card_than_the_table_holds_comes_out_less_often(name, counted):
    """The arrival table ends at seven or more mana (.619 of the creatures seen, on turn
    7.9): the counted share of cards of eight and nine, each a turn later a mana."""
    out = casts(name)
    share = sum(q for _turn, q in out)
    assert near(share, counted)
    assert sum(turn * q for turn, q in out) / share > 8.4


def test_a_body_of_nine_mana_is_there_for_fewer_turns():
    """Bygone Colossus: 13.0 points at seven mana's arrival; .377 of .619 of the copies
    seen, and turns 9.3 on hold .85 of what turns 7.9 on do: 6 to 7."""
    one = figures("Bygone Colossus", "creature body")["yours"]
    assert 6.0 < one.value < 7.2
    assert one.status == "stated"


# invariant: the table's last row was counted on such cards
@pytest.mark.parametrize(
    "name",
    [
        "Treasure Cruise",
        "Twisted Riddlekeeper",
        # its cut ("costs {X} less, where X is the difference") is a line nobody reads
        "Shadow of Mortality",
        # ten mana, or five of five colours: {2/W} is one white mana (CR 107.4e)
        "Reaper King",
    ],
)
def test_a_card_whose_cost_is_cut_keeps_the_tables_last_row(name):
    """The first two were counted at .666 and .651 of the copies seen."""
    assert 0.6 < sum(q for _turn, q in casts(name)) < 0.68


# invariant: eleven mana is both its doors, and no cast pays for both (CR 709.3a)
def test_a_room_is_not_a_card_of_its_two_costs_together():
    """The hexproof of the seven-mana door, .607 where the card was one of eleven mana."""
    room = "Restricted Office // Lecture Hall"
    assert near(value(room, "protection", "the second door: yours"), 0.784)


# invariant: nine mana is both its halves, and the first costs four (CR 709.3a)
def test_an_aftermath_card_is_not_a_card_of_its_two_costs_together():
    assert near(value("Dusk // Dawn", "removal", "theirs"), 0.462)


# ── how many cards ────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "by_hand"),
    [
        # "draw that many cards": .282 hits a copy seen, each its printed power of two
        ("Fear of Failed Tests", 0.282 * 2),
        # any creature of yours hits: .463 hits, each an average creature's 2.22 power
        ("Starwinder", 0.463 * 2.22),
        # .443 hits, two cards drawn and one discarded after them, a filter's quarter
        ("April, Reporter of the Weird", 0.443 * (2 - 1 + 0.25)),
    ],
)
def test_that_many_cards_of_a_hit_are_the_power_that_hit(name, by_hand):
    """A creature deals combat damage equal to its power (CR 510.1a); each read ONE."""
    assert near(value(name, "card draw", "yours"), by_hand)


def test_a_hand_given_up_for_as_many_cards_but_one_costs_each_player_a_card():
    """Dark Deal: .763 of the copies seen are cast, .95 of them resolve; each player is a
    card down (CR 701.9a), where the draw of one card beside a hand of 2.4 read 0."""
    got = figures("Dark Deal", "card draw")
    assert near(got["yours: cards given up"].value, 0.725)
    assert near(got["theirs: cards lost"].value, 0.725)
    assert "yours" not in got or not got["yours"].value


# invariant: the die's result, and what an earlier instruction discards, are no hit's
@pytest.mark.parametrize("name", ["Ancient Silver Dragon", "Book Devourer"])
def test_that_many_after_an_amount_of_the_abilitys_own_is_that_amount(name):
    card = testkit.test_card(name)
    (link,) = [x for x in card_draw_links(card) if x.delivery.endswith("deals_damage")]
    assert link.amount_at == (how_many.SOME, 1)


# ── small kinds, a line each ──────────────────────────────────────────────────────
def lines(name: str) -> dict[str, tuple[str, float]]:
    """A card's learned lines on limited: the kind's side and its amount."""
    held = learned_lines(testkit.test_card(name), im.LIMITED)
    return {one.kind: (one.side, one.amount) for one in held}


@pytest.mark.parametrize(
    ("name", "ban"),
    [
        ("Clarion Conqueror", "static:CantBeActivated"),
        ("Cursed Totem", "static:CantBeActivated"),
        ("Eidolon of Rhetoric", "static:PerTurnCastLimit"),
        ("High Noon", "static:PerTurnCastLimit"),
        ("Sunspine Lynx", "static:CantGainLife"),
    ],
)
def test_a_ban_on_every_player_is_yours_as_well(name, ban):
    """ "Each player can't cast more than one spell each turn": as many turns of a
    drawback of your own as of a limit on the opponent."""
    held = lines(name)
    assert held[ban][0] == "benefit"
    assert held[f"{ban}/yours"] == ("drawback", held[ban][1])


# invariant: each names theirs, or a card you name
@pytest.mark.parametrize(
    "name", ["Drana and Linvala", "Pithing Needle", "Knight of Dusk's Shadow"]
)
def test_a_ban_on_the_opponents_alone_is_no_drawback(name):
    assert all(side == "benefit" for side, _amount in lines(name).values())


def test_a_limit_on_your_own_spells_alone_is_a_drawback():
    """Yawgmoth's Agenda: "You can't cast more than one spell each turn." """
    held = lines("Yawgmoth's Agenda")
    assert held["static:PerTurnCastLimit/yours"][0] == "drawback"
    assert "static:PerTurnCastLimit" not in held


@pytest.mark.parametrize(
    ("name", "kind", "by_hand"),
    [
        # a creature that must be blocked by all, and a land that is one: one use, cast
        # by .782 of the copies seen
        ("Vengeant Earth", "GenericEffect/AddStaticMode", 0.782),
        # "creatures your opponents control lose first strike and double strike"
        ("Quick Draw", "GenericEffect/RemoveKeyword", 0.781),
    ],
)
def test_one_effect_that_says_two_things_is_one_event(name, kind, by_hand):
    assert near(lines(name)[kind][1], by_hand)


def test_damage_to_the_opponent_who_chose_it_is_none_to_you():
    """Sin Prodder: "Any opponent may have you put that card into your graveyard. If a
    player does, this creature deals damage to that player"."""
    held = figures("Sin Prodder", "life")
    assert set(held) == {"theirs"}
    assert 0.5 < held["theirs"].value < 0.7


@pytest.mark.parametrize("name", ["Ebondeath, Dracolich", "Daring Thunder-Thief"])
def test_a_creature_that_enters_tapped_ambushes_nothing(name):
    """Flash and "enters tapped": it can block nothing the turn it comes (CR 509.1a)."""
    assert not figures(name, "flash ambush")


@pytest.mark.parametrize(
    ("name", "kept"),
    [
        # +3/+3 and trample: a pump of all by a sorcery keeps .0546 at +2 and more
        ("Hunter's Prowess", 0.055),
        ("Compelled Duel", 0.055),
        # +1/+1: fewer were kept with it than without
        ("Killian's Confidence", 0.0),
    ],
)
def test_a_sorcerys_pump_answers_no_spell(name, kept):
    """An instant of the same size keeps .22 to .23 (+3/+3) and .13 (+1/+1)."""
    assert near(value(name, "boosts", "yours, kept by a trick"), kept)


def test_a_sorcery_sneaked_in_after_blocks_keeps_what_an_instant_does():
    """Karai's Technique, +3/+3: .468 of its casts come after blocks at the sneak cost
    (CR 702.190a) and keep an instant's .22, the others a sorcery's .055: .13 a cast of
    the row's, and it is cast 1.15 times as often: .15, where all of them kept .063."""
    kept = figures("Karai's Technique", "boosts")["yours, kept by a trick"].value
    assert 0.13 < kept < 0.17


# invariant: the row the run counted
def test_an_instants_pump_keeps_what_it_did():
    assert value("Titanic Growth", "boosts", "yours, kept by a trick") > 0.2


def test_a_card_from_outside_the_game_for_this_turn_alone_is_half_a_card():
    """Wish: "You may play a card you own from outside the game this turn": .725 casts
    a copy seen, at the .5 of a card to be played this turn."""
    assert near(value("Wish", "card draw", "yours"), 0.362)


def test_a_card_that_returns_says_its_own_enters_line_is_left_out():
    """Haunted Dead makes a Spirit at each return (a new object, CR 400.7); a card with no
    such line says nothing."""
    word = arriving_bodies.ENTERS_AGAIN
    assert word in figures("Haunted Dead", "arrivals")["yours creature"].words
    assert word not in figures("Bloodghast", "arrivals")["yours creature"].words


# ── what one use gives one creature, once more ────────────────────────────────────
def options(name: str, board: im.Board = im.LIMITED) -> list[dict[str, float]]:
    """The figures of each option of a card's choice, read alone, by part."""
    read = vr.option_readouts(testkit.test_card(name), board)
    return [
        {f"{x.family}: {one.part}": one.value for x in o.families for one in x.figures}
        for o in read
        if o.option is not None
    ]


@pytest.mark.parametrize("name", ["Practiced Offense", "Alchemist's Gift"])
def test_an_options_lifelink_has_the_raise_that_comes_with_every_option(name):
    """+1/+1 and "your choice of ... or lifelink": 3.22 power and one more, .725 casts at
    the row's share: 1.677 life on the option's page as within the whole card (1.156 is
    the lifelink of a creature nothing raises); its flashback .506 casts for .763."""
    (_other, lifelink) = options(name)
    assert near(lifelink["boosts: yours, a trick's lifelink"], 1.677)
    if name == "Practiced Offense":
        again = (
            "second cast: second cast (flashback): boosts: yours, a trick's lifelink"
        )
        assert near(lifelink[again], 1.112)


@pytest.mark.parametrize(
    ("part", "by_hand"),
    [
        # the counted row of 3 or 4 points in all: .0878 creatures, .214 of yours, .352 life
        ("theirs, killed by a trick", 0.0878),
        ("yours, kept by a trick", 0.214),
        ("theirs, a trick's damage", 0.352),
    ],
)
def test_what_is_given_instead_does_not_come_on_top(part, by_hand):
    """Regent's Authority: +2/+2, or for some creatures a +1/+1 counter and +1/+1 INSTEAD:
    +2/+2 for the turn either way (it read +3/+3: .093, .224, .662)."""
    assert near(value("Regent's Authority", "boosts", part), by_hand, by=0.01)
    assert near(value("Will of the All-Hunter", "boosts", part), by_hand, by=0.01)


def test_an_it_of_a_spell_is_the_creature_it_named_before():
    """Regent's Authority's last "it" is phase's own spell in the tree, which is never on
    the battlefield to get +1/+1."""
    links = card_boost_links(testkit.test_card("Regent's Authority"))
    first, _counter, last = links
    assert (last.power, last.toughness, last.who, last.side) == (1, 1, "one", "either")
    assert last.targeted
    assert last.conditional
    assert last.acts_on == first.acts_on
    # "If target creature has toughness 5 or greater, it gets +4/-4": no target is typed
    lust = card_boost_links(testkit.test_card("Blood Lust"))
    assert {lk.who for lk in lust} == {"unknown"}


def test_two_modes_taken_together_are_one_pump_on_one_creature():
    """Borrowed Hostility's cast with escalate paid: "Target creature gets +3/+0" and
    "Target creature gains first strike" may name one creature (CR 115.3): the row of +3/+0
    and first strike (.0857 killed, .308 kept, .314 damage) on the .377 of the casts that
    pay four mana. It read the first mode alone (.033, -.029, .133). The page takes each
    figure's best way, which stays one mode's."""
    card = testkit.test_card("Borrowed Hostility")
    first, _second, both = ways.card_casts(card)
    paid = ways._pays_too(card, im.LIMITED, first, both)
    got = tr.tricks(*ways.cast_on(card, im.LIMITED, first, both, paid))
    for part, by_hand in (
        (got.kills, 0.0857 * 0.377),
        (got.kept, 0.308 * 0.377),
        (got.damage, 0.314 * 0.377),
    ):
        assert near(part, by_hand)


def test_two_modes_for_all_your_creatures_are_one_pump_of_all():
    """Borrowed Grace, +2/+0 and +0/+2 for {1}{W} more: the toughness keeps a little more
    on the casts that pay both (.2258 for .2235)."""
    assert near(
        value("Borrowed Grace", "boosts", "yours, kept by a trick"), 0.2258, by=0
    )


def test_a_loyalty_abilitys_lifelink_has_no_raise_of_another_one():
    """Ajani Steadfast's +1 gives +1/+1 and lifelink; the +1/+1 counters are his -2's, and
    a turn takes one of the two (CR 606.3). No figure reads it yet: only a spell's lifelink
    for the turn has one."""
    card = testkit.test_card("Ajani Steadfast")
    (lifelink,) = (lk for lk in card_boost_links(card) if "lifelink" in lk.keywords)
    assert tr._power_given(lifelink, card, im.LIMITED) == 1
