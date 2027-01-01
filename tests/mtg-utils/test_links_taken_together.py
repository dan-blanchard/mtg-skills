"""A card that lets one use take more than one mode is read with as many as it lets you
take (ADR-0070's amendment "a card that lets you take more than one mode"). Every range
is worked by hand from the modes' own figures on limited's board, before the code's
figure was read."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import taken_together as tt
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.value_readout import card_readout, option_readouts
from mtg_utils.testkit import test_card

LIMITED = im.LIMITED


def _figure(name: str, family: str, part: str) -> float:
    """One figure of the card's own readout; a part it does not show is 0."""
    return sum(
        figure.value
        for one in card_readout(test_card(name), LIMITED).families
        for figure in one.figures
        if one.family == family and figure.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # one or both: a Villain card back .19, a Hero card back .22
        ("Decoy Ploy", "card draw", "yours", 0.40, 0.42),
        # one or both: the search .70, an artifact card back .10
        ("Scour for Scrap", "card draw", "yours", 0.78, 0.80),
        # up to two of four: the creature card .69 and the land card .12, never all four
        ("Call Damage Control", "card draw", "yours", 0.79, 0.82),
        # one or both: every legendary creature .08, every other one .80, and
        # twice as many on a board it waited for: by hand 1.7
        (
            "Invasion of Fiora // Marchesa, Resolute Monarch",
            "removal",
            "theirs",
            1.45,
            1.85,
        ),
        # one or both: the sweep 1.05 over the .747 of the casts of a "choose one" that
        # take it, for the land costs it nothing
        ("Avengers Disassembled", "removal", "theirs", 1.39, 1.42),
        # one, or one or more with delirium on .36 of its casts: .52 x (.36 + .64 x .747)
        ("Let's Play a Game", "removal", "theirs", 0.42, 0.45),
    ],
)
def test_the_modes_one_use_takes_are_added(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= _figure(name, family, part) <= high


# invariant: a plain choice and modes with a price each read as they did
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Sheoldred's Edict", 0.71, 0.75),  # choose one
        ("Requisition Raid", 0.0, 0.10),  # spree: each mode has its own cost
        ("Collective Resistance", 0.0, 0.10),  # escalate: a cost for each mode more
    ],
)
def test_a_choice_of_one_and_a_price_a_mode_do_not_move(
    name: str, low: float, high: float
) -> None:
    assert low <= _figure(name, "removal", "theirs") <= high


def test_one_spell_on_the_stack_is_copied_once() -> None:
    """Choreographed Sparks: "copy target instant or sorcery spell you control" and
    "copy target creature spell you control": .55 of the casts find a spell of yours
    there, and nobody counted a second beside it."""
    copies = _figure("Choreographed Sparks", "effect events", "CopySpell: yours")
    assert 0.50 <= copies <= 0.60


def test_a_second_mode_on_the_counted_share_of_its_condition() -> None:
    """Flame of Anor takes two modes where you control a Wizard: .13 to .17 of the boards
    of own turns four to six have one."""
    card = test_card("Flame of Anor")
    link = next(lk for lk in card_draw_links(card) if lk.option is not None)
    (one, plain), (two, share) = tt.may_take(link, card, LIMITED)
    assert (one, two) == (1, 2)
    assert plain + share == pytest.approx(1)
    assert 0.12 <= share <= 0.18


def test_a_condition_nobody_counts_adds_no_mode() -> None:
    """Akroma's Will asks for a commander you control: read as one mode, LOW."""
    card = test_card("Akroma's Will")
    options = [
        tt.may_take(lk, card, LIMITED)
        for lk in card_boost_links(card)
        if lk.option is not None
    ]
    assert options
    assert set(options) == {((1, 1.0),)}


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # {P} a card, five of them on .66 of a copy's casts: .62 each
        ("Season of Weaving", "card draw", "yours", 3.0, 3.25),
        # {P} a Rabbit, five of them: .67 each
        ("Season of the Burrow", "tokens", "yours", 3.3, 3.45),
        # "choose three. You may choose the same mode more than once": three lands, 1.92
        # mana each over the game
        ("Cosmium Confluence", "mana", "made", 5.5, 6.0),
        # "choose up to four": over the turns a seven-mana card is cast, by what a
        # graveyard holds, a creature card back .37 to .51, a second .29 to .34, a
        # third .19 to .20, a fourth .11 to .12
        ("Moment of Reckoning", "arrivals", "yours creature", 0.96, 1.17),
    ],
)
def test_a_mode_is_bought_as_often_as_it_can_be(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= _figure(name, family, part) <= high


def test_a_budget_goes_to_the_best_purchase() -> None:
    """Three modes to choose, the same one again if you like: a card drawn three times
    1.87, never three draws and three creatures' cards back beside them."""
    card = test_card("Wretched Confluence")
    links = [lk for lk in card_draw_links(card) if lk.option is not None]
    draws, returns = (next(lk for lk in links if lk.option.option == n) for n in (0, 2))
    ((share, picked),) = tt.taken(
        {draws.option: 1.87, returns.option: 0.6}, draws, card, LIMITED
    )
    assert share == 1
    assert picked == ((draws.option, 1.0),)


def test_each_mode_once_in_a_game() -> None:
    """Gollum's counter comes once in a game: one +1/+1 counter .69 on the .72 of the
    copies that see an opponent's spell, never one for each spell."""
    placed = _figure("Gollum, Riddle Master", "boosts", "counters placed")
    assert 0.62 <= placed <= 0.75


@pytest.mark.parametrize(
    ("name", "part", "low", "high"),
    [
        # flying and double strike for all of yours: the row of a pump of all by your
        # average creature's power, whole
        ("Akroma's Will", "theirs, killed by a trick", 0.2, 0.215),
        # kept as such pumps keep them (.025), never one creature's .139
        ("Akroma's Will", "yours, kept by a trick", 0.023, 0.027),
        # lifelink and indestructible are the other mode: one cast takes one
        ("Akroma's Will", "yours, a trick's lifelink", 0.0, 0.0),
        # the row of a pump with deathtouch and the least power counted, whole
        ("Widow's Bite", "theirs, killed by a trick", 0.108, 0.119),
        # "your choice of double strike or lifelink", inside one instruction
        ("Practiced Offense", "theirs, killed by a trick", 0.085, 0.095),
        ("Practiced Offense", "yours, a trick's lifelink", 0.0, 0.0),
        # +1/+0 and first strike .133, and with delirium on .29 of its casts the 1.49 life
        # of double strike in its place: .095 + .436
        ("Violent Urge", "theirs, a trick's damage", 0.51, 0.55),
    ],
)
def test_a_pump_reads_at_its_modes_full_number(
    name: str, part: str, low: float, high: float
) -> None:
    assert low <= _figure(name, "boosts", part) <= high


@pytest.mark.parametrize(
    ("name", "says"),
    [
        ("Decoy Ploy", "taken together: 2 in one use"),
        ("Season of Weaving", "taken together: at most 5 times in one use"),
        ("Three Bowls of Porridge", "one after another, each once"),
    ],
)
def test_the_readout_says_taken_together(name: str, says: str) -> None:
    options = option_readouts(test_card(name), LIMITED)
    assert [one.taken for one in options if one.option is None] == [""]
    assert any(one.taken.startswith(says) for one in options)


def test_the_modes_of_a_counted_line_come_out_of_its_count() -> None:
    """Silent Hallcreeper, "Whenever this creature deals combat damage to a player,
    choose one that hasn't been chosen": 1.316 hits a copy were logged on .916 casts.
    Each mode's own share of the hits is counted (2026-12-31): the card on .42 of them,
    the two counters on .30, and each stands whole beside the others."""
    card, counted = test_card("Silent Hallcreeper"), im.BOARDS["limited"]
    (drawn,) = card_draw_links(card)
    assert tt.uses_in_all(drawn, card, counted) == pytest.approx(
        (1.316, 1.316 * 0.4158), abs=0.001
    )
    (grown,) = (one for one in card_boost_links(card) if tt.several(one))
    hits = tt.uses_in_all(grown, card, counted)
    assert hits == pytest.approx((1.316, 1.316 * 0.3013), abs=0.001)
    three = {drawn.option._replace(option=at): 3.0 - at for at in range(3)}
    whole = dict.fromkeys(range(3), 1.0)
    ((_share, picked),) = tt.taken(three, drawn, card, counted)
    assert {one.option: part for one, part in picked} == whole
    ((_share, picked),) = tt.taken(three, drawn, card, LIMITED)
    assert {one.option: part for one, part in picked} != whole
    assert tt.uses_in_all(grown, card, LIMITED)[0] < 0.7
