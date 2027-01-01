"""A condition is asked once, and of the instruction it stands before (ADR-0070's
amendment of 2026-12-25 of that name): one test a shape, on the public figures of real
cards, each worked by hand from the card's text and the counted share of what it asks."""

import hashlib
import json
from importlib.resources import files

from test_links_left_numbers import _figure

from mtg_utils._analysis.links.families import FAMILIES, figures_of
from mtg_utils._analysis.links.impact import BRAWL
from mtg_utils.testkit import test_card


# ── an offer under a condition of its own ────────────────────────────────────────
def test_if_you_do_after_your_own_offer_is_no_second_condition():
    """ "If you control a Raccoon, you may discard a card. If you do, draw a card": two
    mana, .782 of the copies seen used, a Raccoon there .217 of the time in its own set's
    decks (.13 on turn 2 to .24), a card to give up .95 of it: .161 cards drawn, each at
    a loot's quarter less a little: .038 (.027 with the general .7 on top). A creature
    with power 4 or more, .385 in its own set's (.22 on turn 3, .46 on turn 6): .071."""
    trash, away = test_card("Take Out the Trash"), test_card("Force Away")
    assert 0.034 < _figure(trash, "card draw", "yours") < 0.042
    assert 0.063 < _figure(away, "card draw", "yours") < 0.078


# ── what a later sentence asks ───────────────────────────────────────────────────
def test_a_later_sentences_condition_is_not_the_first_ones():
    """ "Create a Cat if you gained life this turn. Then if you have the city's blessing,
    ...": the first Cat asks the life alone, which its own lifelink brings when it
    attacks (.42) beside the average deck's .12: 1 - .88 x .58 = .49 of 3.4 end steps,
    1.67 Cats. A Treasure if an opponent has more lands: .754 casts at .32, not .7."""
    assert 1.5 < _figure(test_card("Ocelot Pride"), "tokens", "yours") < 1.85
    beza = test_card("Beza, the Bounding Spring")
    assert 0.2 < _figure(beza, "mana", "made") < 0.29


def test_a_mode_picked_as_it_entered_is_no_condition():
    """ "Mardu — At the beginning of your end step, if a creature died under your control
    this turn": the mode is its player's free choice, so the death alone is asked, .15
    of its 2.0 end steps: .29 creatures, not .34 at one use and the general .7."""
    siege = test_card("Barrensteppe Siege")
    assert 0.25 < _figure(siege, "removal", "theirs") < 0.32


# ── a counted condition beside one nobody counts ─────────────────────────────────
def test_what_nobody_counts_is_asked_beside_what_a_file_counts():
    """Level 3, reached by .51 of its copies before they are gone, AND three other
    permanents given up, which nobody counts (.7): .30 uses, once, and a creature card
    in the graveyard for half of them: .14 creatures back. The two are two questions.
    "It deals 1 damage to any target. If a Dragon is dealt damage this way, destroy it":
    .05 of their creatures are Dragons, the damage nobody counts .7: .84 x .05 x .7 = .03
    destroyed, less than the .34 the 1 damage kills alone (.52 with all of it at .7)."""
    talent, arrow = test_card("Scavenger's Talent"), test_card("The Black Arrow")
    assert 0.12 < _figure(talent, "arrivals", "yours creature") < 0.16
    assert 0.29 < _figure(arrow, "removal", "theirs") < 0.40


# ── a line that waits at a step of each turn, and is used once ───────────────────
def test_what_waits_each_turn_is_there_as_often_as_it_ever_was():
    """ "At the beginning of each end step, if a creature died this turn, untap this
    creature": a round's two end steps find a death .06 .20 .33 .43 .49 .52 of the time
    on turns 2 to 7, a 4/2 for two mana is still out for 1, .85, .7, .5, .4, .3 of them:
    .6 to .74 of its copies ever, by the turn they came, of .873 cast .59 (.15 on the
    turn of the cast alone; the logs' own count is .94 at most)."""
    cerberus = test_card("Slumbering Cerberus")
    untapped = "SetTapState/Untap: yours"
    assert 0.53 < _figure(cerberus, "effect events", untapped) < 0.65


def test_a_creature_that_just_came_has_not_attacked():
    """ "At the beginning of your second main phase, if this creature is tapped, draw a
    card if you control a Glimmer": 2.12 own turns out, .68 of them the one it came on
    (CR 302.6), leave 1.44, .42 of them with an attack. The Glimmer its own other arm
    makes is counted on limited alone: .7 here, each time: .42 (.62 with the turn it
    came)."""
    seeker = test_card("Glimmer Seeker")
    assert 0.36 < _figure(seeker, "card draw", "yours") < 0.48


def test_a_line_that_sends_its_card_away_at_its_condition_does_it_once():
    """ "Then if there are seven or more cards in your graveyard, sacrifice this
    artifact, it deals 2 damage to each opponent, and you gain 2 life": seven cards lie
    there at the end of .01 .06 .17 .34 .51 .65 of turns 6 to 11, and the upkeep after
    finds them (CR 503.1a), when a copy that came on turn 2 is out for .39 .29 .21 .14
    .09 .06: .0047 + .0135 + .0230 + .0233 + .0158 + .0084 on turns 7 to 12, .117 over
    the copies of every turn, 2 x .95 life each: .22, not 2 life on every upkeep that
    finds them (.90). The card its surveil may add first is not in it (LOW)."""
    eye = test_card("Eye of Jace")
    family = next(f for f in FAMILIES if f.name == "life")
    (gained,) = [
        f.value for f in figures_of(family, eye, BRAWL, None) if f.part == "yours"
    ]
    assert 0.19 < gained < 0.25


# ── one effect on both arms, and what gates the other ────────────────────────────
def test_an_effect_on_both_arms_asks_nothing():
    """ "If you do, add three mana ... and put it into your hand. If you don't reveal it,
    put it into your hand": the top card is yours either way, one on each first main phase
    he is out for: .943 of them a seen copy x .95 = .90, not two halves at .7 and .3 of
    ONE use (.53). The three mana wait for a card with three coloured symbols, .0265 of
    limited's nonland cards x .575 that it is no land: 1.56 first main phases on which
    mana counts x .0153 x 3 = .071 made (.47 at the ladder's step), .02 that had a use."""
    omnath = test_card("Omnath, Locus of All")
    assert 0.82 < _figure(omnath, "card draw", "yours") < 0.97
    assert 0.060 < _figure(omnath, "mana", "made") < 0.083
    assert 0.016 < _figure(omnath, "mana", "had a use") < 0.028


def test_the_coloured_symbols_are_the_ones_counted():
    """``impact/join-left-numbers-3/coloured_symbols.py``'s output (2026-12-25)."""
    raw = files("mtg_utils").joinpath("data/coloured_symbols.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "edeaaf704ea8d8b45270a3d29c48df6a3b424a257236fba184c3b27cbe456cf1"
    )
    shares = list(json.loads(raw)["at_least"].values())
    assert shares == sorted(shares, reverse=True)


# ── a counted part beside one nobody counts ──────────────────────────────────────
def test_a_target_that_is_there_and_what_it_must_be_are_one_question():
    """ "Return up to one other target nonland permanent you control to its owner's hand.
    If it was a token, draw a card": that a target is there at all is no condition beside
    what it was. A token of yours is out on .07 .11 .16 .22 .29 .33 of turns 2 to 7, .37
    later: .165 of the .87 cast, x .95 = .16 cards (.12 with a general .7 on top)."""
    kirin = test_card("Sunpearl Kirin")
    assert 0.14 < _figure(kirin, "card draw", "yours") < 0.19


def test_a_maker_held_to_one_use_keeps_its_counted_part():
    """ "At the beginning of your second main phase, if this creature is tapped, ... If you
    don't control a Glimmer, create a 1/1 white Glimmer": 1.44 own turns out after the one
    it came on, .42 of them with an attack, x .7 for the Glimmer each time: .42.
    "If a creature died this turn, you may pay {1}.
    If you do, create a 1/1 black Skeleton": 1.94 end steps x .28 = .54, x .7 for the
    mana: .38 (the logs' trigger: .69 at most)."""
    seeker, priest = test_card("Glimmer Seeker"), test_card("Death-Priest of Myrkul")
    assert 0.36 < _figure(seeker, "tokens", "yours") < 0.48
    assert 0.33 < _figure(priest, "tokens", "yours") < 0.43


def test_a_copy_beside_max_speed_keeps_the_speeds_share():
    """ "Max speed - Whenever you cast an artifact spell, you may pay {1}. If you do, copy
    it": max speed by the end of .33 of the turns he is out x .7 for the mana = .23, of
    .61 copies that see such a spell .14 (.43 at the general value alone). LOW: an average
    deck's artifact spells, not those of a deck that plays him (the logs: .41)."""
    core = test_card("Mendicant Core, Guidelight")
    assert 0.11 < _figure(core, "effect events", "CopySpell: yours") < 0.18


def test_a_line_that_sends_its_card_away_goes_off_once():
    """Fblthp draws two cards as an opponent is dealt combat damage on your turn and is
    shuffled away: one copy draws two at most, the first time that damage comes while it
    is out. Seen copies are cast .29 on turn 2 and about .09 a turn after that; a hit
    comes on .39 of turns 3, .58 of turns 4, .69 to .75 later; a 1/1 that is taken .2 a
    turn and a game that ends leave .08, .09, .08, .06 of the copies drawing on turns 3
    to 6 and .12 after: .42 of them, .83 cards (1.66 if each cast drew). Tellah, Great Sage
    draws two at four mana and is sacrificed at eight: that draw comes again, .695
    noncreature spells at .37 to .42 with four mana spent (its own set's): .55."""
    fblthp = test_card("Fblthp, Impossibly Lost")
    assert 0.75 < _figure(fblthp, "card draw", "yours") < 0.95
    tellah = test_card("Tellah, Great Sage")
    assert 0.48 < _figure(tellah, "card draw", "yours") < 0.62
