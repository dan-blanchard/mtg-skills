"""A condition is asked once, and of the instruction it stands before (ADR-0070's
amendment of 2026-12-25 of that name): one test a shape, on the public figures of real
cards, each worked by hand from the card's text and the counted share of what it asks."""

from test_links_left_numbers import _figure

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
    """Level 3 (.38 of its end steps) AND three other permanents given up, which nobody
    counts (.7): .39 end steps, .105 creatures back. The two are two questions: at the
    level alone it read .15, for the wrong line of the card was asked for its price."""
    talent = test_card("Scavenger's Talent")
    assert 0.09 < _figure(talent, "arrivals", "yours creature") < 0.12


# ── one effect on both arms, and what gates the other ────────────────────────────
def test_an_effect_on_both_arms_asks_nothing():
    """ "If you do, add three mana ... and put it into your hand. If you don't reveal it,
    put it into your hand": the top card is yours either way, one on each first main phase
    he is out (1.56 a seen copy; .90 as late cards count for less), not two halves at .7
    and .3 of ONE use (.53). The three mana wait for a card with three coloured symbols,
    the ladder's least step .1: .47 made, .15 that had a use, not .40."""
    omnath = test_card("Omnath, Locus of All")
    assert 0.82 < _figure(omnath, "card draw", "yours") < 0.97
    assert 0.40 < _figure(omnath, "mana", "made") < 0.54
    assert 0.12 < _figure(omnath, "mana", "had a use") < 0.18


def test_a_line_that_sends_its_card_away_goes_off_once():
    """Fblthp draws two cards as an opponent is dealt combat damage on your turn and is
    shuffled away: one copy draws two at most, on .83 of seen copies 1.66 (2.38 if the
    line came again, 1.16 with a general .7 for "during your turn"). Tellah, Great Sage
    draws two at four mana and is sacrificed at eight: that draw comes again, .695
    noncreature spells at .37 to .42 with four mana spent (its own set's): .55."""
    fblthp = test_card("Fblthp, Impossibly Lost")
    assert 1.5 < _figure(fblthp, "card draw", "yours") < 1.85
    tellah = test_card("Tellah, Great Sage")
    assert 0.48 < _figure(tellah, "card draw", "yours") < 0.62
