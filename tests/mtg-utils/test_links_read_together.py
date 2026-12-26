"""What ONE use gives to one creature is read together, and which of two ways to use a
spell is the better one is asked in one unit (ruling G794; ADR-0070's amendment "what one
use gives to one creature is read together"). Every range is worked by hand from the
card's text and the counted rows (``data/trick_inputs.json``), before the code's figure
was read."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import how_often
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

LIMITED = im.LIMITED
FIGHT = (
    "theirs, killed by a trick",
    "yours, kept by a trick",
    "theirs, a trick's damage",
)
LIFE = "yours, a trick's lifelink"


def _figure(name: str, part: str, board: im.Board = LIMITED) -> float:
    """One boost figure of the card's own readout; a part it does not show is 0."""
    return sum(
        figure.value
        for one in card_readout(test_card(name), board).families
        for figure in one.figures
        if one.family == "boosts" and figure.part == part
    )


def _fight(name: str, board: im.Board = LIMITED) -> list[float]:
    return [_figure(name, part, board) for part in FIGHT]


# ── raises that may name one creature ──────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "fight"),
    [
        # +3/+0 and +0/+3 on one creature are a +3/+3 (Giant Growth's counted row): 3.1
        # points in creatures, 1.1 in life. One each: the first loses its creature .077
        # of the time, the second keeps one .214 x .404: 1.6 points in all
        ("Martial Glory", (0.093, 0.223, 0.662)),
        # three times +1/+1 is the same +3/+3: 4.2 points; one each .044 / .126 / .176 x
        # 1.541 attackers: 3.0
        ("Seeds of Strength", (0.093, 0.223, 0.662)),
        # three times +3/+3: more on one creature saves no second one, so one each
        ("Bounty of Might", (0.143, 0.344, 1.021)),
        # "up to one OTHER target creature gets +1/+1": never one +3/+3
        ("Mabel's Mettle", (0.106, 0.265, 0.423)),
        # +0/+2 on up to one OTHER creature than the +2/+0 with first strike
        ("Rally Maneuver", (0.088, 0.426, 0.077)),
    ],
)
def test_raises_that_may_name_one_creature_are_read_at_the_better_way(
    name: str, fight: tuple[float, ...]
) -> None:
    assert _fight(name) == pytest.approx(fight, abs=0.004)


# ── lifelink by all the power the use gives ────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .744 cast x .7 whose creature deals its damage x (2.22 + the +1/+1 counter)
        ("Take Up the Shield", 1.64, 1.71),
        # +2/+2 on the line before, lifelink on the .66 of its casts that are bargained
        # (its own set's players): .33 x 4.22; and Revelation's, on a creature with a
        # counter on it, .19 x 4.22
        ("Archon's Glory", 1.38, 1.52),
        ("Revelation of Power", 0.78, 0.83),
        # all of yours get +2/+1, the Warriors lifelink: .0644 x 4.22 (2.22 + 1.74 times
        # as many attackers stand in the .0644)
        ("Rush of Battle", 0.26, 0.28),
        # lifelink on ANOTHER creature than the one that gets +2/+0: 2.22 alone, .404 of
        # the time
        ("Rally Maneuver", 0.40, 0.46),
        # its own +3/+1 counted once: .744 x .7 x 5.22
        ("Grotesque Mutation", 2.67, 2.76),
    ],
)
def test_lifelink_drains_by_all_the_power_the_use_gives(
    name: str, low: float, high: float
) -> None:
    assert low <= _figure(name, LIFE) <= high


@pytest.mark.parametrize(
    ("name", "at", "low", "high"),
    [
        # two +1/+1 counters: .744 x .7 x 4.22, in the mode that has them
        ("Archenemy's Charm", 2, 2.15, 2.24),
        # a counter on each creature of yours, then lifelink on one of them: x 3.22
        ("Practiced Offense", 1, 1.64, 1.71),
        # +1/+1, and lifelink where it is the keyword chosen
        ("Alchemist's Gift", 1, 1.64, 1.71),
    ],
)
def test_an_options_lifelink_drains_by_what_its_own_use_gives(
    name: str, at: int, low: float, high: float
) -> None:
    card = test_card(name)
    links = [lk for lk in card_boost_links(card) if tr.one_turn(lk)]
    life = [
        part.life
        for part, link in zip(tr.tricks(card, LIMITED).parts, links, strict=True)
        if link.option is not None and link.option.option == at
    ]
    assert low <= max(life) <= high


# ── one unit for the better way ────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "board", "fight", "life"),
    [
        # all yours +2/+0: (.207 - .127) x 9.79 points a creature + 1.67 x 1.716 a life =
        # 3.65; +0/+2 keeps .2235: 2.19
        ("Fortify", LIMITED, (0.207, -0.127, 1.672), 0.0),
        # .78 of limited's casts, a life at .8: 2.35 against 1.56
        ("Fortify", im.BRAWL, (0.162, -0.099, 1.304), 0.0),
        # a life at .5, and one of three opponents loses it: below 0 against 2.32
        ("Fortify", im.COMMANDER, (0.0, 0.229, 0.0), 0.0),
        # +4/+0 and trample on one: .010 x 9.79 + 1.89 x 1.716 = 3.3; two of +2/+0: 2.9
        ("Invigorated Rampage", LIMITED, (0.087, -0.077, 1.886), 0.0),
        # lifelink .202 x 9.79 + (.05 + 1.68) x 1.716 = 4.9; deathtouch 3.1
        ("Alchemist's Gift", LIMITED, (0.132, 0.070, 0.047), 1.677),
        # all yours +2/+0 is 3.65; one +2/+0 with first strike and a counter .429 x 9.79 +
        # .08 x 1.716 = 4.3
        ("Charge the Sanctum", LIMITED, (0.088, 0.341, 0.077), 0.0),
        # flying and double strike for all .232 x 9.79 + 1.67 x 1.716 = 5.1; lifelink 3.4
        ("Akroma's Will", LIMITED, (0.207, 0.025, 1.672), 0.0),
        # double strike .228 x 9.79 + 1.49 x 1.716 = 4.8; lifelink 2.9
        ("Practiced Offense", LIMITED, (0.089, 0.139, 1.492), 0.0),
        # invariant: Commander: a life at .858 and a creature at 10.1 points, what one of three
        # opponents loses a third. The strike (.173 x 10.1 + 1.394 x .858) / 3 + .021 x
        # 10.1 = 1.2; 2.187 life 1.88
        ("Akroma's Will", im.COMMANDER, (0.0, 0.0, 0.0), 2.187),
        # the strike (.079 x 10.1 + 1.334 x .858) / 3 + .125 x 10.1 = 1.9; 1.5 life 1.3
        ("Practiced Offense", im.COMMANDER, (0.079, 0.125, 1.334), 0.0),
    ],
)
def test_the_better_option_is_the_one_worth_more_points(
    name: str, board: im.Board, fight: tuple[float, ...], life: float
) -> None:
    assert _fight(name, board) == pytest.approx(fight, abs=0.004)
    assert _figure(name, LIFE, board) == pytest.approx(life, abs=0.03)


def test_a_mode_that_loses_more_than_it_brings_is_taken_beside_no_other() -> None:
    """The points of a loss are below those of nothing: your creature lost .1, a life."""
    assert max(tr._rank((0.0, -0.1, 0.5, 0.0, 0.0), LIMITED)) <= 0
    assert max(tr._rank((0.0, -0.1, 0.6, 0.0, 0.0), LIMITED)) > 0


# ── a keyword in place of another ──────────────────────────────────────────────────
def test_double_strike_in_place_of_first_strike_takes_its_share_out() -> None:
    """Violent Urge: .133 life of +1/+0 and first strike on the .71 of its casts without
    delirium, 1.49 of double strike on the .29 with it: .095 + .436."""
    assert 0.51 <= _figure("Violent Urge", FIGHT[2]) <= 0.55


# ── from the check of "a group is all of it" ───────────────────────────────────────
def _part(name: str, family: str, part: str, board: im.Board = LIMITED) -> float:
    return sum(
        figure.value
        for one in card_readout(test_card(name), board).families
        for figure in one.figures
        if one.family == family and figure.part == part
    )


def test_every_arm_of_an_or_of_casts_brings_its_event() -> None:
    """Danitha, Sword of Hope, "an Equipment spell or a spell that targets a creature you
    control": the aimed ones come .073 a round on own turn 5, an Equipment the ladder's
    tenth, .167 of the rounds bring one or both: .120 cards x .167 / .073 = .27, less on
    the early turns."""
    (tree,) = trees_for(test_card("Danitha, Sword of Hope"))
    (event,) = [e for u in tree.units if (e := how_often.event_of(tree, u))]
    assert event.row == "aimed:yours+enters, one kind"
    assert 0.23 <= _part("Danitha, Sword of Hope", "card draw", "yours") <= 0.28


# invariant: a first form of the reading above gave every such trigger all your casts
@pytest.mark.parametrize("name", ["Illuminator Virtuoso", "Nettle Guard"])
def test_a_creature_that_becomes_the_target_waits_for_no_other_cast(name: str) -> None:
    """ "Whenever this creature becomes the target of a spell you control": the trigger
    watches the creature, so there is no other arm of casts to add. Illuminator
    Virtuoso, .69 casts and 2.3 turns out, a spell aimed at it on a twentieth of them:
    .08 counters (every cast would make it 1.4)."""
    (tree,) = trees_for(test_card(name))
    (event,) = [e for u in tree.units if (e := how_often.event_of(tree, u))]
    assert event.row == "aimed:yours"
    if name == "Illuminator Virtuoso":
        assert 0.05 <= _part(name, "boosts", "counters placed") <= 0.12


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # as it enters, two face-down creatures and a card for each: .67 casts x .95
        # delivered x 2 = 1.27, and .11 for the deck's other face-down ones
        ("They Came from the Pipes", LIMITED, 1.30, 1.46),
        ("They Came from the Pipes", im.COMMANDER, 1.20, 1.38),
        # "you may pay {3}. If you do, proliferate twice": .40 proliferates of its own, a
        # card each, and .1 of the deck's others
        ("Ezuri, Stalker of Spheres", LIMITED, 0.44, 0.54),
    ],
)
def test_what_one_use_does_twice_sets_a_trigger_off_twice(
    name: str, board: im.Board, low: float, high: float
) -> None:
    assert low <= _part(name, "card draw", "yours", board) <= high


# invariant: right before this slice; no test failed without ``triggered:exerted``
def test_an_exerted_creature_untaps_the_others_alone() -> None:
    """Combat Celebrant, "untap all other creatures you control ... an additional combat
    phase": 1.4 to 1.95 creatures attack together, the Celebrant among them, so .4 to .95
    others for each extra combat; with itself 1.4 at least."""
    name = "Combat Celebrant"
    untapped = _part(name, "effect events", "Untap: yours")
    extra = _part(name, "effect events", "AdditionalPhase: yours")
    assert 0.6 <= untapped / extra <= 0.95


@pytest.mark.parametrize(
    ("board", "low", "high"),
    [
        # Willing, deathtouch and lifelink for all: .718 cast x .7 x 2.22 power x the 1.68
        # that attack together (never the mean count of the kills besides: 1 here)
        (LIMITED, 1.81, 1.93),
        # .894 of limited's casts, 2.20 attackers (1.15 in the mean count)
        (im.COMMANDER, 2.12, 2.26),
    ],
)
def test_a_lifelink_for_all_counts_its_attackers_once(
    board: im.Board, low: float, high: float
) -> None:
    assert low <= _figure("Ready // Willing", LIFE, board) <= high
