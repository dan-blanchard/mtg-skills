"""Lines whose own logged count said another number than their sheet (slice own-scale-1;
ADR-0070's amendment "a line your attack sets off"): each card's figure on limited
inside a range worked by hand from its text and its own logged uses."""

from __future__ import annotations

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils.testkit import test_card

BOOSTS, DRAWS, EVENTS, LIFE = "boosts", "card draw", "effect events", "life"
BODIES, REMOVAL, TOKENS = "creature tokens' bodies", "removal", "tokens"
PLACED, BODY, MANA = "counters placed", "creature body", "mana"


def _figure(name: str, family: str, part: str, board: str = "limited") -> float:
    read = vr.card_readout(test_card(name), BOARDS[board])
    return sum(
        figure.value
        for one in read.families
        if one.family == family
        for figure in one.figures
        if figure.part == part
    )


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize(
    ("unit", "mark"),
    [
        # your attack, whoever makes it (CR 508.3d): every deck attacks
        ("Bonny Pall, Clearcutter|1", oc.OWN),
        # each creature of yours tapped on your own turn is an attacker (CR 508.1f)
        ("Captain America, Living Legend|0", oc.OWN),
        # that one attacks alone (CR 506.5) asks nothing of the deck
        ("Cathedral of War|1", oc.OWN),
        # a keyword's own attack, which phase writes without the card
        ("Dalkovan Packbeasts|0", oc.OWN),
        # an opponent is attacked: by you
        ("Party Dude|4", oc.OWN),
        # your taps of their creatures, which other cards of the deck make (phase
        # types the event since v0.155.0)
        ("Sharae of Numbing Depths|1", oc.PRINTED_ONLY),
        # an event nobody has read yet: nothing says other cards bring it
        ("Rigo, Streetwise Mentor|0", oc.OWN),
        # three attackers, a creature of power 4 or greater, a Bat, a Mount or Vehicle
        ("Seasoned Consultant|0", oc.CEILING),
        ("The Chief Warg|0", oc.CEILING),
        ("Zoraline, Cosmos Caller|0", oc.CEILING),
        ("Miriam, Herd Whisperer|0", oc.CEILING),
        # what each asks of the turn is what another line of its own does
        ("The Raven Man|1", oc.OWN),
        ("Fractal Tender|1", oc.OWN),
        # the attacker its target must be wears an Equipment, which other cards are;
        # one its own line makes and attaches is asked of nobody
        ("Item Shopkeep|0", oc.CEILING),
        ("Dáin Ironfoot|1", oc.OWN),
        # life paid is life lost (CR 119.4): the life gained is left to ask
        ("Lunar Convocation|2", oc.CEILING),
        # any player's attack, an attack on you
        ("Aurelia, the Law Above|0", oc.PRINTED_ONLY),
        ("Sabotage Strategist|1", oc.PRINTED_ONLY),
    ],
)
def test_your_attack_is_not_what_other_cards_do(unit, mark):
    assert oc.mark(test_card(unit.partition("|")[0]), unit) == mark


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # 2.27 logged, one for each creature that attacked: as it stands
        ("Captain America, Living Legend", EVENTS, "Untap: yours", 2.1, 2.4),
        # 1.05 logged x .334 / .454, the attack turns with a creature of power 4
        ("The Chief Warg", DRAWS, "yours", 0.66, 0.82),
        ("The Chief Warg", LIFE, "yours", -0.82, -0.66),
        # 1.08 logged of any attack, a card each
        ("Bonny Pall, Clearcutter", DRAWS, "yours", 0.95, 1.15),
        ("Far Fortune, End Boss", LIFE, "theirs", 1.35, 1.65),
        # an attack by creatures of power 1 or less, 1.21 logged, a card each
        ("Rigo, Streetwise Mentor", DRAWS, "yours", 1.1, 1.3),
        # 1.73 logged Bats' attacks x .621 / 1.137, a life each; 2 life paid at .81 of
        # its .69 returns
        ("Zoraline, Cosmos Caller", LIFE, "yours", -0.3, 0.0),
        # her own Mercenary's ability each turn: 1.53 logged, a copy each
        ("Ertha Jo, Frontier Mentor", EVENTS, "CopySpell: yours", 1.3, 1.6),
        # .83 logged, her own arrival's tap nearly every time
        ("Sharae of Numbing Depths", DRAWS, "yours", 0.7, 0.9),
        # .217 logged x .226 / .517: the counter goes on the one that attacked, so
        # whether a Mount or a Vehicle is there is not asked again
        ("Miriam, Herd Whisperer", BOOSTS, PLACED, 0.08, 0.11),
        # 1.75 logged at the least, a counter for each nonland card of X discarded: the
        # count is the line's, not each size's of X
        ("Raffine, Scheming Seer", BOOSTS, PLACED, 1.2, 2.4),
    ],
)
def test_a_line_your_attack_sets_off_is_read_at_its_own_count(
    name, family, part, low, high
):
    assert low <= _figure(name, family, part) <= high


@pytest.mark.parametrize(
    ("board", "low", "high"), [("commander", 0.6, 0.8), ("limited", 0.36, 0.48)]
)
def test_damage_of_a_grown_power_is_still_divided(board, low, high):
    """Orca, Siege Demon deals its power, five and a counter for each other creature
    that died, divided as you choose (CR 601.2d): two or three creatures, the smallest
    first, not one (.33 on limited at an even share to each)."""
    assert low <= _figure("Orca, Siege Demon", REMOVAL, "theirs", board) <= high


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # +1/+1 for a turn at its set's own spells: about one a copy, 1.6 logged
        ("Deluge Virtuoso", BOOSTS, "yours", 0.33, 0.6),
        # .218 logged arrivals with the gift, each with its target (CR 603.3d)
        ("Scrapshooter", REMOVAL, "theirs: artifact", 0.095, 0.115),
        ("Scrapshooter", REMOVAL, "theirs: enchantment", 0.08, 0.1),
        # {2}{B} at .378 logged turnings, as often as the back destroys
        (
            "Kindly Stranger // Demon-Possessed Witch",
            BODY,
            "turning's mana",
            -0.5,
            -0.33,
        ),
    ],
)
def test_one_count_serves_all_of_a_line(name, family, part, low, high):
    assert low <= _figure(name, family, part) <= high


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # .839 logged casts of Deep Sight, a card and a life each, where one landfall in
        # two was read
        ("Tam, Observant Sequencer // Deep Sight", DRAWS, "yours", 0.75, 0.88),
        ("Tam, Observant Sequencer // Deep Sight", LIFE, "yours", 0.75, 0.88),
        # .655 of a card that enters prepared, where every arrival cast it
        ("Emeritus of Woe // Demonic Tutor", DRAWS, "yours", 0.58, 0.7),
        # .885 casts, two life each
        ("Leech Collector // Bloodletting", LIFE, "theirs", 1.55, 1.85),
    ],
)
def test_a_prepare_spell_is_cast_as_often_as_logged(name, family, part, low, high):
    assert low <= _figure(name, family, f"the prepared spell: {part}") <= high


# invariant: a board without counts reads the prepared spell as before
def test_a_prepare_spell_stands_on_its_lines_where_nobody_reads_counts():
    read = _figure(
        "Tam, Observant Sequencer // Deep Sight",
        DRAWS,
        "the prepared spell: yours",
        "commander",
    )
    assert read > 0


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # "that many" Elves at .429 logged hits, 2.32 each (her power is 2)
        ("Lathril, Blade of the Elves", TOKENS, "yours", 0.9, 1.1),
        # any creature's hit: .502 x 4.2 Treasures
        ("Old Gnawbone", MANA, "made", 1.9, 2.3),
        # "equal to its power": .429 deaths x 4.46
        ("Goldvein Hydra", MANA, "made", 1.7, 2.1),
        # one for each card in the graveyard: .62 arrivals x 4.47
        ("Aatchik, Emerald Radian", TOKENS, "yours", 2.5, 3.0),
        # .29 activations x 17 Cats, a life total, on the few copies that get there
        ("Ajani, Caller of the Pride", TOKENS, "yours", 0.36, 0.48),
        # a Bird on each turn of his own discard: .82 logged
        ("The Raven Man", TOKENS, "yours", 0.74, 0.9),
        ("Fractal Tender", TOKENS, "yours", 0.66, 0.82),
        # .90 logged x .339, the turns the average deck gains life
        ("Lunar Convocation", TOKENS, "yours", 0.26, 0.36),
        # X can be none: .61 artifacts an opponent has, not one
        ("Smaug, Wicked Worm", MANA, "made", 0.35, 0.6),
    ],
)
def test_that_many_tokens_are_as_many_as_logged(name, family, part, low, high):
    assert low <= _figure(name, family, part) <= high


# invariant: the number was read before the sizes, and still is
def test_a_least_count_of_tokens_does_not_lower_a_number_that_is_read():
    """A Soldier for each muster counter: 2.43 a use by the ordinal of 4,322 logged ones.
    What came to the board, 1.94, leaves out the games' last turns, where most come."""
    assert 4.4 <= _figure("Assemble the Legion", TOKENS, "yours") <= 5.4


# invariant: the base charged it (.158); the slice's first head lost the charge
def test_a_prepared_spells_treasure_is_less_what_its_copy_is_cast_for():
    """Craft with Pride ({R}), cast .695 times a copy seen: each Treasure is about .71
    of a mana that has a use, less the {R} at about .52 by the turn: .13 (CR 723.3c,
    111.10a). Without the charge it reads .49."""
    name = "Goblin Glasswright // Craft with Pride"
    assert 0.12 < _figure(name, MANA, "the prepared spell: had a use") < 0.18


def test_a_target_that_must_be_equipped_asks_for_the_equipment():
    """1.17 logged uses at the .60 of attack turns with an Equipment the average deck
    has of its holders' (.446 / .748): menace .11, where the whole count reads .18."""
    assert 0.10 < _figure("Item Shopkeep", BOOSTS, "yours") < 0.12


def test_an_increment_places_no_fewer_than_the_end_steps_that_saw_one():
    """Fractal Tender's end steps make a Fractal .744 times a copy, each only after a
    turn it got a counter (CR 603.4): increment placed at least .744, beside the three
    on each Fractal (2.12): 2.86 in all, where the walk alone placed .30."""
    assert 2.8 < _figure("Fractal Tender", BOOSTS, "counters placed") < 2.95


def test_a_token_for_each_mana_from_a_cave_is_as_many_as_the_average_decks_caves():
    """Bat Colony is cast .795 times a copy; the average deck of its set has .28 (turn 3)
    to .53 (turn 8) of its three mana from Caves: .34 Bats, not the 2.07 a cast its own
    holders, built round Caves, logged."""
    card = test_card("Bat Colony")
    assert card["name"] == "Bat Colony"
    assert 0.3 < _figure("Bat Colony", TOKENS, "yours") < 0.4


def _figures(name: str, family: str, start: str) -> float:
    """The figures of ``family`` whose part starts with ``start``, added."""
    read = vr.card_readout(test_card(name), BOARDS["limited"])
    return sum(
        figure.value
        for one in read.families
        if one.family == family
        for figure in one.figures
        if figure.part.startswith(start)
    )


def test_an_exile_that_waits_for_one_of_two_kickers_had_its_target():
    """Wastescape Battlemage's {G} exile was logged .384 times a copy, each with its
    target (CR 603.3d): about .4 permanents, not .26 with the target asked again."""
    name = "Wastescape Battlemage"
    assert test_card("Wastescape Battlemage")["name"] == name
    assert 0.35 < _figures(name, REMOVAL, "theirs: ") < 0.45


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # extort's gain 1.19 less 2 x 1.42 offers x .7 taken x .95: -.71
        ("The Kingpin of Crime", -0.8, -0.6),
        # 2.14 cards drawn at 2 life each: 3.22 choices of a Ring-bearer, one an upkeep
        # as logged, x .7 taken x .95 (.607 while the choice was read once a game)
        ("Call of the Ring", -4.7, -3.9),
    ],
)
def test_life_offered_as_a_line_resolves_is_paid_as_often_as_taken(name, low, high):
    names = [test_card("The Kingpin of Crime"), test_card("Call of the Ring")]
    assert name in [one["name"] for one in names]
    assert low < _figure(name, LIFE, "yours") < high


def test_a_look_is_nothing_beside_the_free_cast_from_it():
    """Cosmic Cube was used 2.13 times a copy: a card cast at .75 of them in its
    window, .95 delivered, 1.52, and nothing for the five cards looked past."""
    card = test_card("Cosmic Cube")
    assert card["name"] == "Cosmic Cube"
    assert 1.45 < _figure("Cosmic Cube", DRAWS, "yours") < 1.56


# invariant: the slice's first head has it (a mutation of it survived its tests)
def test_a_payment_of_life_leaves_the_life_gained_to_ask():
    """Lunar Convocation's third line pays 2 life, so "if you gained and lost life this
    turn" asks its deck for the gain alone (CR 119.4)."""
    tree = next(iter(oc._trees(test_card("Lunar Convocation"))))
    (left,) = oc.left_to_ask(tree, tree.units[2])
    assert "LifeGained" in repr(left)
    assert "LifeLost" not in repr(left)


# invariant: the base held both as other cards' doing
def test_another_players_attack_is_not_yours():
    """Phase writes both as "you attack": Argent Dais takes any player's attack,
    Trouble in Pairs an opponent's on you."""
    dais, trouble = test_card("Argent Dais"), test_card("Trouble in Pairs")
    assert oc.mark(dais, "Argent Dais|1") == oc.PRINTED_ONLY
    assert oc.mark(trouble, "Trouble in Pairs|0") == oc.PRINTED_ONLY


def test_a_prepared_copy_is_not_asked_for_the_spell_its_casts_hold():
    """Striking Palette was cast .296 times a copy seen; nobody casts it with no spell
    to copy, so about that many copies, not .58 of them."""
    name = "Pigment Wrangler // Striking Palette"
    assert test_card("Pigment Wrangler // Striking Palette")["name"] == name
    assert 0.26 < _figures(name, EVENTS, "the prepared spell: CopySpell") < 0.31
