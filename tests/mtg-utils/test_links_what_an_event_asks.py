"""What a trigger's event asks of its object, and whose one object it is: a leaving that
comes once with its Aura, a graveyard entered from, a kind of spell or creature the
event names (``how_often.let_go``). Figures by hand: ADR-0070's amendment of the same
name."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import how_often, labels
from mtg_utils._analysis.links.arriving_bodies import ATTACHED_EVENT
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    Board,
    leave_turns,
)
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.crosswalk.reads import unit_repeats
from mtg_utils._card_ir.trees import trees_for

BOARDS = (LIMITED, COMMANDER, BRAWL)


def figure(name: str, family: str, part: str, board: Board) -> float:
    """One part of a card's figures in the readout, 0 where it has none."""
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), board).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


def events(name: str) -> list[how_often.Event | None]:
    """How often each trigger of a card goes off, in the order its lines are printed."""
    return [
        how_often.event_of(tree, unit)
        for tree in trees_for(testkit.test_card(name))
        for unit in tree.units
        if unit.origin == "trigger"
    ]


def rows(name: str) -> list[tuple[str, bool]]:
    return [(e.row, e.narrowed) for e in events(name) if e is not None]


# ONE OBJECT'S LEAVING: an Aura is gone with its creature (CR 303.4c, 704.5m), so its
# trigger goes off once at most, as often as a creature cast that turn leaves.
@pytest.mark.parametrize("board", BOARDS)
@pytest.mark.parametrize(
    ("name", "family", "part", "each"),
    [
        ("Valor of the Worthy", "tokens", "yours", 1),
        ("Griffin Guide", "tokens", "yours", 1),
        ("Bequeathal", "card draw", "yours", 2),
    ],
)
def test_an_auras_trigger_comes_once_with_its_creature(
    name: str, family: str, part: str, each: int, board: Board
) -> None:
    card = testkit.test_card(name)
    left = sum(
        share for _turn, share in leave_turns(int(card["cmc"]), board, "creature")
    )
    assert 0 < left < 1
    # a little less where the cards come too late to be drawn
    assert 0.9 * each * left <= figure(name, family, part, board) <= 1.01 * each * left


@pytest.mark.parametrize(
    ("board", "low", "high"), [(LIMITED, 0.2, 0.4), (COMMANDER, 0.3, 0.6)]
)
def test_funeral_march_takes_one_creature_at_most(
    board: Board, low: float, high: float
) -> None:
    """About half the casts see their creature leave; its controller then gives one up
    that the average board has about .7 to .9 of the time."""
    assert low <= figure("Funeral March", "removal", "theirs", board) <= high


@pytest.mark.parametrize(
    ("name", "again"),
    [
        ("Funeral March", False),
        ("Curator's Ward", False),
        # it comes back attached to another creature
        ("Traveling Plague", True),
        # an Equipment stays (CR 704.5n)
        ("Skullclamp", True),
        # a population's deaths, on a card that is no Equipment
        ("Stone Haven Outfitter", True),
    ],
)
def test_whether_a_worn_objects_leaving_comes_again(name: str, *, again: bool) -> None:
    said = [
        unit_repeats(unit, tree)
        for tree in trees_for(testkit.test_card(name))
        for unit in tree.units
        if unit.origin == "trigger" and unit.trigger_event in ("dies", "leaves")
    ]
    assert said == [again]


def test_the_word_for_what_has_no_rate_is_the_equipments_alone() -> None:
    """An Aura's trigger reads its creature's leaving (Incendiary); an Equipment's
    carrier is no supply yet (Skullclamp, ruling G73)."""
    burns = [
        link
        for link in card_leave_links(testkit.test_card("Incendiary"))
        if link.route == "damage"
    ]
    assert burns
    assert not any(link.repeatable or link.unpriced for link in burns)
    draws = card_draw_links(testkit.test_card("Skullclamp"))
    assert any(ATTACHED_EVENT in link.unpriced for link in draws)


# "ENTERS FROM YOUR GRAVEYARD" is a step of the ladder, never every creature's entering.
def test_entering_from_a_graveyard_is_no_entering_of_any_creature() -> None:
    assert rows("Dredging Claw") == [(how_often.FROM_GRAVEYARD, False)]
    assert how_often.FROM_GRAVEYARD in [
        row for row, _narrowed in rows("Flayer of the Hatebound")
    ]
    # "a land you control enters from exile" beside "cast a spell from exile"
    assert [row for row, _ in rows("Faldorn, Dread Wolf Herald")] == ["none", "none"]


@pytest.mark.parametrize(
    ("board", "low", "high"), [(LIMITED, 0.12, 0.25), (COMMANDER, 0.18, 0.35)]
)
def test_flayer_of_the_hatebound_sees_its_own_return(
    board: Board, low: float, high: float
) -> None:
    """Its own undying return (about .27 a cast) once, beside a tenth of a creature a
    turn of yours from other cards, each 4 or so damage to a creature or a face."""
    assert low <= figure("Flayer of the Hatebound", "removal", "theirs", board) <= high


# A QUALITY OF THE SPELL phase dropped is no spell at all: the ladder's least step, one
# colour where the card names a chosen one.
@pytest.mark.parametrize(
    ("name", "row", "colours"),
    [
        # "a spell with {H} in its mana cost": phase leaves the event as words
        ("Rage Extractor", "other", 0),
        ("Nightsky Mimic", "none", 0),
        ("Diamond Mare", "cast:all", 1),
    ],
)
def test_a_dropped_quality_of_the_spell_cast(name: str, row: str, colours: int) -> None:
    (event,) = [e for e in events(name) if e is not None]
    assert (event.row, event.colours) == (row, colours)


# invariant: held before, and it must stay: nothing is asked of these spells
def test_a_plain_cast_is_still_any_spell() -> None:
    for name in ("Hullbreaker Horror", "Blind Obedience", "Curse of Vengeance"):
        assert any(row.endswith(":all") for row, _narrowed in rows(name)), name


# invariant: asked as phase v0.155.0 says it, and the base has that pin
def test_rage_extractor_on_a_deck_without_phyrexian_mana() -> None:
    """Phase leaves its event as words since v0.155.0 (any spell before it): what
    nobody reads takes nothing, and the page says so."""
    assert figure("Rage Extractor", "removal", "theirs", LIMITED) < 0.001


# WHAT NEITHER A ROW NOR A NARROWING HOLDS narrows the event.
# invariant: held before, and a counted kind must not take them
@pytest.mark.parametrize(
    ("name", "row"),
    [
        ("Shadow the Hedgehog", "dying:leaves_creature"),  # with flash or haste
        ("Stone Haven Outfitter", "dying:leaves_creature"),  # an equipped creature
    ],
)
def test_what_an_event_asks_and_no_row_holds_narrows_it(name: str, row: str) -> None:
    assert rows(name) == [(row, True)]


def test_another_modified_creature_dies_at_the_stated_share_of_them() -> None:
    # a creature with a counter, an Aura of yours or an Equipment on it (CR 700.9): the
    # board's share of creatures with a counter, no condition value of every death
    (event,) = events("One with the Kami")
    assert (event.row, event.narrowed) == ("dying:leaves_creature", False)
    assert event.of == "Modified"


def test_an_attacking_one_of_two_types_dies_on_your_turn() -> None:
    # "an attacking Kithkin or Elf": the two types' counted shares, your own turn's half
    (event,) = events("Kithkin Mourncaller")
    assert (event.row, event.narrowed) == ("dying:leaves_creature", False)
    assert (event.of, event.own) == ("Either:Subtype:Kithkin|Subtype:Elf", True)


def test_a_counted_kind_holds_the_kind_alone() -> None:
    # "another legendary Elf": the count is every Elf's
    assert rows("Thranduil, the Elvenking") == [("enters:Subtype:Elf", True)]
    # "your first outlaw spell each turn": five kinds a file counts, no first spell
    ((outlaws, narrowed),) = rows("Discreet Retreat")
    assert outlaws.startswith("enters:Subtype:Assassin+")
    assert not narrowed
    # "another nontoken enchantment": no count of nontoken creatures
    assert ("enters_enchantment", True) in rows("Historian's Boon")


def test_whose_the_object_is_and_where_it_goes() -> None:
    # "another creature you own enters": yours, never every creature
    assert rows("Park Bleater") == [("enters_creature", False)]
    # "whenever an opponent attacks you": no attack of yours
    assert rows("Everett K. Ross, Hapless Attaché") == [("attacked_you", False)]
    # "is returned to your hand": the rows count every way a permanent leaves
    assert rows("Azorius Aethermage") == [("none", False)]
    # "your attacking creature or an opponent's blocking one": each on its side
    assert rows("Death Tyrant") == [
        ("dying:leaves_creature+dying:their_creature_leaves", True)
    ]
    # "your first instant or sorcery spell from your graveyard"
    assert rows("Sevinne, the Chronoclasm") == [("uncounted", False)]


@pytest.mark.parametrize(
    ("name", "row", "narrowed"),
    [
        # a player's event, never the creature's own: the hits on that player
        ("War Elemental", "hits_player", False),
        ("Darien, King of Kjeldor", "their_hits_player", False),
        # no combat's damage, or no creature's
        ("Chandra's Spitfire", "none", False),
        ("Smaug the Impenetrable", "none", False),
        # "is dealt 3 or more damage", "lose exactly 1 life"
        ("Innocent Bystander", "combat:damage_creature", True),
        ("Ob Nixilis, Captive Kingpin", "their_you_lose_life", True),
        # "blocks or becomes blocked by a white creature"; flanking's "by a creature
        # without flanking" asks what nearly every creature is
        ("Ghost Hounds", "combat:blocksorbecomesblocked", True),
        ("Benalish Cavalry", "combat:becomes_blocked", False),
    ],
)
def test_who_is_dealt_the_damage_how_and_how_much(
    name: str, row: str, *, narrowed: bool
) -> None:
    assert (row, narrowed) in rows(name)


def test_what_they_deal_you_the_players_share() -> None:
    """Darien, King of Kjeldor counts the hits on you, no more of them with three
    opponents than with one: each player deals as much as is dealt to it."""
    one, three = (
        figure("Darien, King of Kjeldor", "tokens", "yours", board)
        for board in (LIMITED, COMMANDER)
    )
    assert 0.7 < one < 1.1
    assert 0.8 * one < three < 1.25 * one


# A CARD OF TWO HALVES sweeps by the half that does, at that half's own mana.
@pytest.mark.parametrize("board", BOARDS)
def test_a_half_that_sweeps_is_asked_for_the_row_alone(board: Board) -> None:
    """Exude Toxin for {X}{B}{B} is cast for the turn's mana less two."""
    assert labels.sweeps_for_a_row(
        testkit.test_card("Scavenger Regent // Exude Toxin"), board
    )


def test_a_door_that_sweeps_is_asked_apart() -> None:
    """Restricted Office's "destroy all creatures with power 3 or greater" for {2}{W}{W},
    not for the Room's two doors together."""
    card = testkit.test_card("Restricted Office // Lecture Hall")
    assert labels.sweeps_for_a_row(card, COMMANDER)


# invariant: a two-part card with no sweep in either half fills no wipe row
def test_two_halves_without_a_sweep_fill_no_row() -> None:
    card = testkit.test_card("Callous Sell-Sword // Burn Together")
    assert not any(labels.sweeps_for_a_row(card, board) for board in BOARDS)


# A LAND OF A NAMED TYPE ENTERING: your land drops at the share of your lands that have
# the type in the decks that play the card. On limited beside a card of one colour (1.76
# of 3.88 lands on turn 4, 2.69 of 6.42 on turn 8: .45 to .42); .6 of a deck's lands
# elsewhere.
@pytest.mark.parametrize(
    ("board", "least", "most"),
    [(LIMITED, 0.42, 0.46), (BRAWL, 0.59, 0.61), (COMMANDER, 0.59, 0.61)],
)
def test_a_plains_entering_is_a_share_of_the_lands(
    board: Board, least: float, most: float
) -> None:
    any_land = figure("Koth of the Homestead", "life", "yours", board)
    plains = figure("Koth of the Homestead", "boosts", "counters placed", board)
    assert least * any_land <= plains <= most * any_land


def test_a_swamp_entering_draws_and_a_gate_only_where_gates_are_played() -> None:
    # Dread Presence: about .57 land drops a game past its cast, .44 of them Swamps
    assert 0.23 <= figure("Dread Presence", "card draw", "yours", LIMITED) <= 0.28
    (gate,) = (e for e in events("Guild Summit") if e and "Gate" in e.row)
    assert gate.row.startswith(f"{how_often.LANDS}:Gate:")
    # .93 Gates among 4.67 lands on turn 5, in the sets that play them
    lands = how_often.sides(how_often.LANDS, LIMITED, 5)[0]
    assert 0.18 * lands < how_often.sides(gate.row, LIMITED, 5)[0] < 0.22 * lands
    # no share off limited: the ladder's step, as any one kind that enters
    step = how_often.sides(how_often.ONE_KIND, COMMANDER, 5)
    assert how_often.sides(gate.row, COMMANDER, 5) == step
    # and the readout says so there, where it is counted it does not
    word = f"STATED ({how_often.LADDER_ROW})"
    for board, stated in ((LIMITED, False), (BRAWL, True), (COMMANDER, True)):
        families = card_readout(testkit.test_card("Guild Summit"), board).families
        (draw,) = (f for x in families if x.family == "card draw" for f in x.figures)
        assert any(one.startswith(word) for one in draw.words) == stated
