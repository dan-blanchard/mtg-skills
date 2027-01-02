"""The parser's part of the road to an honest 95 (docs/adr/0070/
2026-12-23-parked-and-misread-clauses-fifth-part.md): cards whose clause phase leaves
parked or reads wrongly, read by the public entry, each inside a range. The ranges were
set after the figures were seen, but those that name a hand figure or a yardstick."""

import hashlib
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import opened
from mtg_utils._analysis.links.gates import A_NAMESAKE
from mtg_utils._analysis.links.impact import BOARDS, BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.open_lines import OPEN_SHA256, open_rows
from mtg_utils.testkit import test_card, test_card_ir

#: Limited with the cards' own counts on; ``LIMITED`` reads the kinds' rates alone.
COUNTED = BOARDS["limited"]


def _figure(name: str, family: str, part: str) -> float:
    test_card_ir(name)  # the trees, from the snapshot's own records
    return sum(
        f.value
        for fam in card_readout(test_card(name), LIMITED).families
        for f in fam.figures
        if fam.family == family and f.part == part
    )


@pytest.mark.parametrize("name", ["Rogues' Gallery", "All Suns' Dawn"])
def test_a_card_of_each_color_is_a_card_of_the_decks_colors(name):
    """A deck of two colors gets back one card or two, never five."""
    assert 0.8 <= _figure(name, "card draw", "yours") <= 2


# invariant: the limit is typed now, and the figure keeps its place
def test_cards_with_different_names_are_counted_as_cards():
    """Up to six creature cards of a graveyard for seven mana: about one is there, and a
    second copy of a card, which the names leave out, is next to never."""
    got = _figure("Behold the Sinister Six!", "arrivals", "yours creature")
    assert 0.6 <= got <= 1.4


DIFFUSION = ("Venser's Diffusion", "removal")


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # 4 damage kills .698 a copy; at a tapped creature alone it kills .937 of that,
        # and at one of three kinds no less
        ("Sonar Strike", "removal", "theirs", 0.64, 0.69),
        # what Boomerang's kind returns: a nonland permanent, and beside them a card in
        # exile, which is none; artifacts and enchantments are on .3 of their boards
        (*DIFFUSION, "theirs: artifact, alternative to its creature", 0.15, 0.35),
        (*DIFFUSION, "theirs: enchantment, alternative to its creature", 0.12, 0.3),
        # nearly every Aura is on a creature: one is there in one game of fifteen
        ("Devout Harpist", "removal", "theirs: enchantment", 0.03, 0.08),
        ("Radiant Strike", "removal", "theirs", 0.4, 0.75),
        ("Cut Short", "removal", "theirs", 0.4, 0.76),
        # one Forest to the hand at each turning up, beside the one put
        ("Flourishing Bloom-Kin", "card draw", "yours", 0.6, 1.0),
        # two permanents exiled at an attack: Ulamog's Crusher's annihilator 2, .1214
        ("Bane of Bala Ged", "removal", "theirs", 0.11, 0.13),
    ],
)
def test_the_figures_of_mended_clauses(name, family, part, low, high):
    assert low <= _figure(name, family, part) <= high


@pytest.mark.parametrize("name", ["Savaen Elves", "Miracle Worker"])
def test_an_aura_on_some_permanents_alone_has_no_figure_of_all_auras(name):
    """No figure says how many Auras lie on lands, or on creatures of yours."""
    fams = card_readout(test_card(name), LIMITED).families
    (removal,) = [fam for fam in fams if fam.family == "removal"]
    assert removal.figures == ()
    assert "a narrowing the supply cannot read" in str(removal)


def test_a_strike_at_a_creature_aims_no_damage_at_a_player():

    assert _figure("Sonar Strike", "life", "theirs") == 0
    assert _figure("Sonar Strike", "life", "aimed") == 0


# invariant: a line opened with its word gives no number on any tree that has the row
@pytest.mark.parametrize("name", ["Dragonhawk, Fate's Tempest", "Grand Abolisher"])
def test_what_is_left_wrong_is_open(name):
    assert test_card(name)["name"] in {row["card"] for row in open_rows().values()}


def test_wild_slash_reads_its_two_damage():
    """While its ferocious line's condition is dropped, the line is open."""
    # from the code: under a plain kill's .72, toughness 2 or less
    assert 0.35 <= _figure("Wild Slash", "removal", "theirs") <= 0.7


def test_a_said_again_permission_is_a_learned_line():
    test_card_ir("Ninja Teen")
    kinds = {
        line.kind: line for line in learned_lines(test_card("Ninja Teen"), LIMITED)
    }
    # from the code: the turns the Class stands at its third level
    assert 1.0 <= kinds["static:GraveyardCastPermission"].amount <= 3.0


def _family(name: str, family: str, board):
    test_card_ir(name)
    fams = card_readout(test_card(name), board).families
    (one,) = [fam for fam in fams if fam.family == family]
    return one


def test_the_next_exhaust_ability_is_an_ability_copied():
    """Pit Automaton's second ability, by hand: the logs of its set count .3155 uses a
    copy, and each copies one ability at most, so no more than those; it is no spell."""
    (copied,) = _family("Pit Automaton", "effect events", COUNTED).figures
    assert copied.part.startswith("CopySpell/ability")
    assert 0.28 <= copied.value <= 0.32


@pytest.mark.parametrize("board", [BRAWL, COMMANDER])
def test_an_ability_you_must_activate_that_turn_is_waited_for(board):
    """Off limited the uses are its kind's, and one in some turns finds an ability: no
    more than the kind's own copies of an ability on the stack."""
    (copied,) = _family("Pit Automaton", "effect events", board).figures
    assert 0.0 < copied.value < 0.1
    assert "waits for you to activate" in str(copied)


@pytest.mark.parametrize(
    ("name", "family", "low", "high"),
    [
        # by hand: the logs' .32 teamwork payments a copy, a card and a counter each
        ("Agent Maria Hill", "card draw", 0.26, 0.34),
        # by hand: 10 life at a spell of a buried name, in one copy of thirty or forty
        ("Dragonlord Kolaghan", "life", 0.2, 0.36),
        # a noncreature spell countered unless {1} is paid, by a token that is given up
        ("Mage's Attendant", "counterspells", 0.03, 0.15),
    ],
)
def test_the_figures_of_lines_no_longer_open(name, family, low, high):
    first, *_rest = _family(name, family, COUNTED).figures
    assert low <= first.value <= high


@pytest.mark.parametrize("board", [BRAWL, COMMANDER])
def test_a_tap_that_pays_a_cost_is_no_attack(board):
    """Agent Maria Hill where nobody counted her: "to pay a teamwork cost" comes as often
    as an event nobody counted, a sixth to a fifth of a card a copy; any tap of hers,
    her attacks among them, had given .7 to .9."""
    (drawn,) = _family("Agent Maria Hill", "card draw", board).figures
    assert 0.1 <= drawn.value <= 0.3


@pytest.mark.parametrize("board", [BRAWL, COMMANDER])
def test_a_namesake_in_a_graveyard_has_no_rate_off_limited(board):
    """A deck of one of each has no spell of a buried name of its own, and how often an
    opponent's comes nobody counted: no figure, and the word."""
    life = _family("Dragonlord Kolaghan", "life", board)
    assert life.figures == ()
    assert A_NAMESAKE in str(life)


def test_a_line_that_lets_the_card_be_cast_again_is_its_second_cast():
    """Timeline Culler: "from your graveyard using its warp ability" and "Warp" are one
    way to have it again, counted once at the second cast."""
    test_card_ir("Timeline Culler")
    assert not learned_lines(test_card("Timeline Culler"), LIMITED)


def test_the_open_lines_are_the_ones_pinned():
    """The table's digest here as in its own module: whoever changes a row changes both
    (``tools/box/merge_open_lines.py`` writes the module's alone)."""
    raw = files("mtg_utils").joinpath("data/open_lines.json").read_bytes()
    pinned = "9023ffe6de118ca820532fe2d79da4b12f2be964fb858e2e86bd6aa191d895f7"
    assert hashlib.sha256(raw).hexdigest() == pinned == OPEN_SHA256


# invariant: a line opened with its word gives no number of its family
@pytest.mark.parametrize(
    ("name", "family"),
    [
        ("Aegar, the Freezing Flame", "card draw"),
        ("Shanna, Purifying Blade", "card draw"),
        ("Thorin, Mountain-king", "removal"),
        # a natural 20, an X of 6 (face-down spells are read as such: Goblin Maskmaker,
        # test_links_p4_effects)
        ("Critical Hit", "card draw"),
        ("Zero Point Ballad", "arrivals"),
        # "other than your first spell that turn"
        ("Geralf, the Fleshwright", "tokens"),
        ("Geralf, the Fleshwright", "creature tokens' bodies"),
    ],
)
def test_a_dropped_condition_keeps_its_family_out(name, family):
    for part in ("yours", "theirs"):
        assert _figure(name, family, part) == 0


def test_an_opponents_exiled_card_is_no_card_of_yours():
    """Urabrask: the card the opponent exiles is the opponent's. Your own upkeep's
    card stands at the base's .439."""
    assert _figure("Urabrask, Heretic Praetor", "card draw", "yours") == pytest.approx(
        0.4481,
        abs=0.001,  # from the code
    )


def test_an_exile_is_no_sacrifice():
    """Bane of Bala Ged exiles (CR 701.21a: a sacrifice goes to the graveyard)."""
    keys = {signal.key for signal in testkit.test_signals("Bane of Bala Ged")}
    assert "exile_removal" in keys
    assert "edict_makers" not in keys


def test_an_upkeep_is_an_upkeep():
    """Ephara draws at each upkeep (CR 503.1a), not at an end step."""
    keys = {s.key for s in testkit.test_signals("Ephara, God of the Polis")}
    assert "upkeep_triggers" in keys


def test_a_row_for_one_card_leaves_its_sisters_line():
    """The solved condition is the Case's alone (``only``): the Archmage's and
    Indris's same words keep the figures they had."""
    assert _figure("Archmage of Runes", "card draw", "yours") == pytest.approx(
        0.4003,  # from the code, by the casts of its own sets
        abs=0.001,  # casts counted (G731; worked: Archmage of Runes)
    )
    assert _figure("Indris, the Hydrostatic Surge", "card draw", "yours") == (
        # counted (G731; worked: Archmage of Runes)
        pytest.approx(0.318, abs=0.001)  # from the code
    )
    assert _figure("Case of the Ransacked Lab", "card draw", "yours") < 0.6


# invariant: a lock right as far as it goes stands beside the word of what is missing
def test_an_opened_lock_keeps_its_floor():
    part = "opposing casts a cast lock forbids"
    assert _figure("Grand Abolisher", "protection", part) == pytest.approx(
        0.1661, abs=0.001
    )
    assert _figure("Myrel, Shield of Argive", "protection", part) == pytest.approx(
        0.1131,
        abs=0.001,  # from the code
    )


def test_an_opened_line_is_out_at_the_second_cast_too(monkeypatch):
    test_card_ir("Think Twice")
    card = test_card("Think Twice")

    def drawn() -> float:
        return sum(f.value for f in fm._second_cast_read(card, LIMITED, None))

    assert drawn() > 0
    line = {(0, 0): opened.Opened("a word", (fm.SECOND_CAST,))}
    monkeypatch.setattr(opened, "open_lines", lambda _card: line)
    assert drawn() == 0
