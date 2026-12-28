"""The small arms: an effect beside a counted one that had only a word (ADR-0070's
amendment "the small arms beside another effect"). Each range is worked by hand from the
card's text and the number's own inputs; the sums stand in the comments."""

from __future__ import annotations

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import arrivals_impact as ar
from mtg_utils._analysis.links import bodies as bl
from mtg_utils._analysis.links import choices as ch
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import made_body_impact as mb
from mtg_utils._analysis.links import noncreature_impact as nc
from mtg_utils._analysis.links import (
    paid,
    takes,
    takes_impact,
    tap_impact,
    taps,
    trick_impact,
)
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BOARDS, BY_KIND
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]
#: The same board without the cards' own logged counts: what a card of the kind does.
KINDS = BY_KIND["limited"]
LEAVE = fm.by_name("leave")


def _figures(name, family, board=LIMITED):
    """The figures of one number of the card, by part."""
    read = vr.card_readout(test_card(name), board)
    assert not read.errors
    (figs,) = [one.figures for one in read.families if one.family == family]
    return {fig.part: fig.value for fig in figs}


def _silent(name):
    """The effects of the card nobody answers for."""
    row = fm.card_row(test_card(name), LIMITED)
    assert not row["errors"]
    return {one for a in ac.classify(row) for one in a.silent}


# --- a face-down 2/2 beside a removal or a return -------------------------------------


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # Manifest Dread's 9.02 one mana later: x .90 (the casts of a three-mana spell
        # at the stock of a small body of that turn, 6.26 over 6.95) = 8.1
        ("Unnerving Grasp", 7.7, 8.7),
        ("Under the Skin", 7.7, 8.7),
        # .17 uses of a six-mana ability, a 2/2 of turn 8 to 10 (6.4 x 9.02 / 6.95)
        ("Stay Hidden, Stay Silent", 1.2, 1.7),
    ],
)
def test_a_face_down_body_beside_a_removal_is_yours(name, least, most):
    """CR 701.62a: "manifest dread" is of YOUR library where no other player is named."""
    (link,) = bl.card_made_body_links(test_card(name))
    assert (link.theirs, link.other_player) == (False, False)
    got = mb.made_bodies(test_card(name), LIMITED)
    assert least < got.value < most
    assert got.theirs == 0
    assert "ManifestDread" not in _silent(name)


# invariant: the tree names the other player
@pytest.mark.parametrize("name", ["Unwanted Remake", "Reality Shift"])
def test_a_body_its_controller_gets_stays_theirs(name):  # invariant: as above
    got = mb.made_bodies(test_card(name), LIMITED)
    assert got.value == 0
    assert got.theirs < 0


# --- a permanent of yours taken back to your hand -------------------------------------


def test_an_artifact_of_yours_taken_back_is_counted_as_one_aimed_at_your_own():
    """Nobody: the casts of a three-mana creature by turn (.26 on turn 3, .12, .11, .09,
    .08, ...) times the boards with an artifact by then (.13, .19, .24, .27, .29, ...):
    .188. Nobody holds the creature back till an artifact is there."""
    got = nc.permanents_removed(test_card("Nobody"), LIMITED)
    assert 0.17 < got.yours.kinds.artifact + got.yours.creatures.artifact < 0.205
    assert got.theirs.kinds.total == got.theirs.creatures.total == 0
    assert _silent("Nobody") == set()


# invariant: its mana makes both, and the draw number counts the card back
def test_the_land_a_bounce_land_returns_is_no_loss():
    removed = nc.permanents_removed(test_card("Arid Archway"), LIMITED)
    assert removed.yours.kinds.total == 0


def test_a_land_returned_each_end_step_is_counted():
    """Zell Dincht: a land at each of its end steps, 1.74 a copy seen by its own count
    (.84 of the copies are cast, two turns each)."""
    removed = nc.permanents_removed(test_card("Zell Dincht"), LIMITED)
    assert 1.6 < removed.yours.kinds.land < 1.9
    # the land is in hand, to be played again: no land lost for good
    assert nc.BACK_TO_HAND in removed.yours.words
    assert nc.BACK_TO_HAND.startswith("HIGH")
    assert nc.BACK_TO_HAND not in removed.theirs.words


# invariant: "you may return another ... If you do": the price's own part holds it
def test_a_permanent_given_up_as_a_price_is_not_counted_twice():
    got = nc.permanents_removed(test_card("Stockpiling Celebrant"), LIMITED)
    assert got.yours.kinds.total == got.yours.creatures.total == 0


# --- the arm that replaces the other --------------------------------------------------


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # .700 logged uses, each with its target (.95 of it kept), a Mount there on .127
        ("Shepherd of the Clouds", 0.078, 0.092),
        # .594 logged hits, each with a creature card to choose (.95 of it kept), .468 of
        # them by one that was sneaked in this turn (CR 702.190b)
        ("Karai, Future of the Foot", 0.25, 0.28),
    ],
)
def test_the_battlefield_arm_is_its_share_of_the_return(name, least, most):
    """CR 614.6: the replaced move never happens, so the card comes from the yard."""
    (link,) = card_enter_links(test_card(name))
    assert link.from_zone == "graveyard"
    got = ar.arrivals(test_card(name), LIMITED)
    assert least < got.yours_creature.value < most
    assert got.presence.value > 5 * got.yours_creature.value
    assert _silent(name) == set()


# invariant: "if you control a creature, look ... you may sacrifice a creature. If you
# do" (Birthing Ritual) asks two things: the counted one settles no "if you do"
def test_an_arm_with_a_condition_of_its_own_beside_the_lines_keeps_it():
    got = ar.arrivals(test_card("Birthing Ritual"), LIMITED)
    assert 0.45 < got.yours_creature.value < 0.60


def test_a_hero_put_from_the_hand_is_counted_by_its_sets_hands():
    """Origin of the Avengers, chapter II: .881 uses by its own count (from turn 3 on), a
    hand of about five cards, .575 of them no land, .302 x .655 of those a Hero under
    four mana: .57 a use, less where the hand is spent, .48: .42."""
    got = ar.arrivals(test_card("Origin of the Avengers"), LIMITED)
    assert 0.37 < got.yours_creature.value < 0.47
    assert _silent("Origin of the Avengers") == set()


# invariant: the kinds' reading of next-57, asked of the kinds' board by name
def test_the_hero_put_and_the_card_drawn_are_options_of_one_choice():
    """Origin of the Avengers, chapter II: "If you don't, draw a card": one of the two,
    each at its full number, the card at the .70 chapters its own line has."""
    card = test_card("Origin of the Avengers")
    beside, put, drawn = vr.option_readouts(card, KINDS)
    assert (put.option.choice, put.option.chosen, put.option.printed) == (
        drawn.option.choice,
        1,
        2,
    )
    assert [fam.family for fam in put.families] == ["arrivals"]
    (cards,) = [fam for fam in drawn.families if fam.family == "card draw"]
    assert 0.65 < cards.figures[0].value < 0.76
    # chapter I's scry stands whatever is chosen
    (scry,) = [fam for fam in beside.families if fam.family == "card draw"]
    assert 0.3 < scry.figures[0].value < 0.5


# invariant: an opponent's offer is their choice, no option of yours
def test_an_offer_an_opponent_takes_up_is_no_choice_of_yours():
    assert ch.card_options(test_card("Rakdos, Patron of Chaos")) == ()


def test_one_card_of_each_graveyard():
    """Breach the Multiverse: .526 casts, most on turns 7 to 9, a creature card in .88
    or more of each of the two yards then: .93 (its own ten cards milled left out)."""
    got = ar.arrivals(test_card("Breach the Multiverse"), LIMITED)
    assert 0.88 < got.yours_creature.value < 1.05
    assert _silent("Breach the Multiverse") == set()


def test_a_die_that_returns_the_card_to_hand():
    """Loathsome Troll: half of the rolls (10 to 19 of 20) of the .34 uses its four mana
    has from the graveyard, a twentieth of them the battlefield."""
    got = di.cards_gained(test_card("Loathsome Troll"), LIMITED)
    assert 0.12 < got < 0.20
    assert "Bounce" not in _silent("Loathsome Troll")


# --- a sacrifice beside another effect ------------------------------------------------


# invariant: Mistbreath Elder's "you may return this creature to its owner's hand"
def test_a_creature_taken_home_from_the_battlefield_is_no_card_drawn():
    assert card_draw_links(test_card("Mistbreath Elder")) == ()


@pytest.mark.parametrize(
    ("name", "kind", "least", "most"),
    [
        # .78 casts by turn (.12 on 5 and on 6, .10 on 7, .07, .05, .03, .02 ...), no
        # card in hand on .01, .03, .07, .11, .14, .17, .18 of them, an artifact out on
        # half of those boards and more: .023
        ("Vision of Love", "artifact", 0.018, 0.028),
        # the same casts and hands, a land out on nearly every board: .043
        ("Highway Robbery", "land", 0.035, 0.050),
    ],
)
def test_a_permanent_or_a_card_paid_as_the_spell_resolves(name, kind, least, most):
    """ "You may sacrifice an artifact or discard a card. If you do, draw two cards" is
    one price paid one of two ways (CR 118.12), as Demand Answers' additional cost."""
    given = paid.given(test_card(name), LIMITED)
    assert set(given) == {kind}
    assert least < given[kind][0] < most
    assert _silent(name) == set()
    assert di.cards_gained(test_card(name), LIMITED) == pytest.approx(
        di.cards_gained(test_card("Demand Answers"), LIMITED)
    )


@pytest.mark.parametrize("name", ["Cycle of Renewal", "Larval Scoutlander"])
def test_a_land_the_lands_found_are_counted_without_is_no_second_loss(name):
    """ "Sacrifice a land. Search your library for up to two basic land cards": the mana
    number reads one land more, so the land given up is answered and not charged again."""
    assert _silent(name) == set()
    assert not paid.given(test_card(name), LIMITED)


def test_what_an_equipped_creature_gives_up_is_paid_as_often_as_it_is_taken():
    """Dire Blunderbuss: "you may sacrifice an artifact other than Dire Blunderbuss. When
    you do": its own count, .59 attacks a copy with .73 of the offers taken, .43
    artifacts; damage of its creature's power, 3 and more, kills on about three in
    four."""
    card = test_card("Dire Flail // Dire Blunderbuss")
    got = {(f.part, f.unit): f.value for f in fm.figures_of(LEAVE, card, LIMITED, None)}
    kills = got["turned over: theirs", fm.CREATURES_REMOVED]
    artifacts = got["turned over: yours: paid artifact", fm.NONCREATURE_REMOVED]
    assert artifacts == pytest.approx(0.587 * 0.733, abs=0.01)
    assert 0.65 < kills / artifacts < 0.9
    assert _silent(card["name"]) == set()


def test_a_permanent_an_opponent_gives_to_be_spared_the_life_is_answered():
    """Osseous Sticktwister: the life number reads the three arms of their choice."""
    assert _silent("Osseous Sticktwister") == set()


# invariant: "Sacrifice this artifact", an ability handed to artifacts, is no price of
# the card that hands it out
def test_the_price_an_aura_hands_out_with_its_card_stays_its_own():
    assert paid.given(test_card("Senator Peacock"), LIMITED) == {}


# --- an Army or an Incubator of a counted size ----------------------------------------


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # .651 arrivals, paid for on .797 of them; "if excess damage was dealt" is not in
        # that count and is asked at .7; a 1/1 worth 6.4 on turn 5, 5.9, 5.2, 4.7: 1.9
        ("Bolg of the North", 1.5, 2.3),
        # the same arrivals x .95; an opponent's yard holds .7 of them on turn 5, 1.1 on
        # 6, 1.4 on 7, 1.8 on 8, and three milled cards are .16 each one more: an Army of
        # 1.2, 1.5, 1.9, 2.3, at 6.4 to 6.9 points a use: 4.7
        ("The Mouth of Sauron", 4.0, 5.5),
        # .67 casts x .95, 4.7 creatures on both boards on turn 6, 5.2 on 7, 5.6 on 8: a
        # 5/5 a turn later is worth about 12, less the games that end: 6.7
        ("Sunfall", 5.7, 7.6),
    ],
)
def test_a_counted_body_beside_what_it_counts(name, least, most):
    got = mb.made_bodies(test_card(name), LIMITED)
    assert least < got.value < most
    assert got.theirs == 0
    assert _silent(name) == set()


@pytest.mark.parametrize(
    ("name", "row", "way"),
    [
        # one damage to spare at EVERY kill: many a kill leaves none
        ("Bolg of the North", "W5.spare_damage", "high"),
        # its body stands on the board its spell has just emptied, not on an average one
        ("Sunfall", "W5.swept", "low"),
    ],
)
def test_a_counted_bodys_figure_says_which_way_it_errs(name, row, way):
    assert row in mb.made_bodies(test_card(name), LIMITED).rows
    assert qp.row(row)["direction"] == way


def test_the_army_goes_with_the_creature_that_dies():
    """Azog, Moria's Ruin: .86 arrivals x .665, an Army as large as the creature that
    died (2.2 power): 11 to 13 points a use, an opponent's where theirs dies, 10 to 11
    of yours, beside the card drawn, where yours does: never the two together."""
    card = test_card("Azog, Moria's Ruin")
    got = mb.made_bodies(card, LIMITED)
    assert -7.8 < got.theirs < -5.8
    assert 5.4 < got.value < 6.6
    links = {one.option.option: one.theirs for one in bl.card_made_body_links(card)}
    assert links == {0: True, 1: False}
    _none, theirs, yours = vr.option_readouts(card, LIMITED)
    sides = [
        {
            f.part: f.value
            for fam in one.families
            for f in fam.figures
            if "bodies" in fam.family and f.value
        }
        for one in (theirs, yours)
    ]
    assert [set(one) for one in sides] == [{"theirs"}, {"yours"}]
    assert "card draw" in {fam.family for fam in yours.families}
    assert "card draw" not in {fam.family for fam in theirs.families}
    assert _silent("Azog, Moria's Ruin") == set()


# --- a counter placed under a condition -----------------------------------------------


# invariant: next-57's reading; only the helper above takes a board now
@pytest.mark.parametrize(
    ("name", "counters", "points"),
    [
        # its upkeep came 2.35 times a copy, as logged; another creature of yours there
        # as the turn BEFORE ended (.13 of the second turns, .49, .68, .77), over half
        # of them: 1.25 returns, a counter each; 2.2 points a counter on turn 4, 1.4 on
        # turn 8
        ("Mistbreath Elder", (1.15, 1.35), (2.0, 2.4)),
        # a counter on each attack with a Faerie: 1.43 logged x .91, the average deck's
        # share of them, x .95: 1.23, at 1.8 points
        ("Talion's Messenger", (1.05, 1.4), (1.95, 2.55)),
        # the third token in one turn, seldom (.1) of half a token's arrival, on each of
        # 2.5 creatures: .13 counters at 2 points
        ("Belladonna Took", (0.08, 0.2), (0.15, 0.4)),
    ],
)
def test_a_counter_placed_where_the_line_has_just_done_something(
    name, counters, points
):
    got = _figures(name, "boosts")
    assert counters[0] < got["counters placed"] < counters[1]
    assert points[0] < got["yours"] < points[1]
    assert _silent(name) == set()


# invariant: next-57's reading; only the helper above takes a board now
def test_what_is_returned_is_paid_as_often_as_the_counter_it_buys():
    """Mistbreath Elder: no other creature there, no return and no counter."""
    paid_for = _figures("Mistbreath Elder", "removal")["yours: paid"]
    placed = _figures("Mistbreath Elder", "boosts")["counters placed"]
    assert paid_for == pytest.approx(placed, abs=0.01)


# invariant: the kinds' reading of next-57, asked of the kinds' board by name
def test_an_upkeep_finds_what_the_turn_before_left():
    """Inventors' Fair, "at the beginning of your upkeep, if you control three or more
    artifacts" (CR 503.1a: before your main phase): the third upkeep finds the second
    turn's boards (.001), then .02, .07, .14, .19, .23, .26 of them. Asked of the same
    turn's end it read .43."""
    got = _figures("Inventors' Fair", "life", KINDS)
    assert 0.34 < got["yours"] < 0.40


# invariant: an opponent with more lands than you is counted at your turn's START, and
# their upkeep comes right after your turn: neither is asked of a turn before
def test_what_is_counted_at_the_start_and_an_opponents_upkeep_stay():
    assert 0.33 < _figures("Discerning Financier", "card draw", KINDS)["yours"] < 0.41
    assert 4.6 < _figures("Manic Scribe", "mill", KINDS)["theirs"] < 5.5


# invariant: "you may sacrifice another creature. If you do" (Rhovanion Rampager) is a
# price its player may keep, no creature that must be there: the one condition value
def test_an_offer_taken_up_is_not_what_the_line_has_just_done():
    (link,) = card_boost_links(test_card("Rhovanion Rampager"))
    assert link.condition == "EffectOutcome[OptionalEffectPerformed]"
    assert link.line_asks is None


# invariant: "the second time this ability has resolved this turn" (Captain Michael
# Burnham) comes far more often than the third, for which the step is stated
def test_the_step_of_the_third_time_is_not_read_for_the_second():
    (link,) = card_boost_links(test_card("Captain Michael Burnham"))
    assert link.condition == "AbilityUseCountThisTurn"
    assert link.line_asks is None


# invariant: next-57's reading; only the helper above takes a board now
def test_a_nonland_card_discarded_is_not_every_card_discarded():
    # invariant: Teo, Spirited Glider asks what was discarded: the one condition value
    # (.7) of its attacks: 1.32 logged x .94, the average deck's share, x .95: .83
    (link,) = card_boost_links(test_card("Teo, Spirited Glider"))
    assert link.line_asks is None
    placed = _figures("Teo, Spirited Glider", "boosts")["counters placed"]
    assert 0.7 < placed < 0.96


# invariant: next-57's reading; only the helper above takes a board now
def test_mana_of_three_colours_on_one_use_is_seldom_there():
    """Paragon of Modernity, used .644 times a copy: .37 points of its +1/+1 for a turn
    each, and on a tenth of them a counter that stays on a 2/2 flier (2 points)."""
    got = _figures("Paragon of Modernity", "boosts")
    assert 0.05 < got["counters placed"] < 0.075
    assert 0.32 < got["yours"] < 0.41
    assert _silent("Paragon of Modernity") == set()


# invariant: the kinds' reading of next-57, asked of the kinds' board by name
def test_a_counter_placed_on_a_cast_from_elsewhere_is_the_second_casts():
    """Antiquities on the Loose: its flashback at six mana comes .345 times a copy (.44 of
    its kind's casts); a counter on each of two 2/2 tokens and .8 Spirits there, 1.1 to
    1.6 points each so late: 1.1."""
    got = _figures("Antiquities on the Loose", "second cast", KINDS)
    parts = {k.partition("): ")[2]: v for k, v in got.items()}
    assert 1.0 < parts["boosts: yours"] < 1.2
    assert 0.7 < parts["boosts: counters placed"] < 0.85
    assert _silent("Antiquities on the Loose") == set()


# invariant: the price stood so before the Army was counted; the count must not cut it
def test_a_body_of_what_the_damage_has_over_is_no_use_of_its_own():
    """Bolg of the North: a creature is given up on .80 of its .65 arrivals a copy, by
    its own count, whatever the spare damage makes; damage equal to a small creature's
    power kills on fewer of them."""
    got = _figures("Bolg of the North", "removal")
    assert got["yours: paid"] == pytest.approx(0.65 * 0.80, abs=0.01)
    assert 0.6 < got["theirs"] / got["yours: paid"] < 0.85


# --- a tap the card hands on, its own tap, and an untap of yours ----------------------


# invariant: the kinds' reading of next-57, asked of the kinds' board by name
def test_the_tap_a_counters_creature_is_handed_is_one_attack_of_it():
    """Bola Slinger: .80 arrivals, a creature of yours attacking on .51 to .59 of those
    turns: .44 taps, beside the .44 of its own attacks."""
    card = test_card("Bola Slinger")
    own, handed = sorted(
        (tap_impact.link_tapped(card, link, KINDS).tapped, link.handed)
        for link in taps.card_tap_links(card)
    )
    assert {own[1], handed[1]} == {"", taps.ITS_ATTACK}
    assert 0.36 < min(own[0], handed[0]) <= max(own[0], handed[0]) < 0.52
    got = _figures("Bola Slinger", "taps", KINDS)["theirs: tapped"]
    assert got == pytest.approx(own[0] + handed[0], abs=0.001)
    assert _silent("Bola Slinger") == set()


# invariant: next-57's reading, asked of the kinds' board by name
@pytest.mark.parametrize("name", ["Wrench", "Trusty Boomerang"])
def test_the_tap_an_equipped_creature_has_is_used_as_an_ability_is(name):
    """A one-mana Equipment out from turn 2 or so for about five turns, an ability with
    a {T} and mana used on about an eighth of them: .5 to .7."""
    (link,) = taps.card_tap_links(test_card(name))
    assert (link.handed, link.use_kind) == (taps.AT_WILL, "mana_tap")
    assert 0.45 < _figures(name, "taps", KINDS)["theirs: tapped"] < 0.75


# invariant: the kinds' reading of next-57, asked of the kinds' board by name
def test_an_equipments_ability_is_counted_once_whatever_it_costs():
    """Trusty Boomerang's {1} and Wrench's {3} read alike: what an ability on another
    permanent does later has no rate (LOW; row W5.handed_tap says so)."""
    one, other = (
        _figures(name, "taps", KINDS)["theirs: tapped"]
        for name in ("Trusty Boomerang", "Wrench")
    )
    assert one == pytest.approx(other, abs=0.02)
    (link,) = taps.card_tap_links(test_card("Trusty Boomerang"))
    assert tap_impact.HANDED_ROW == "W5.handed_tap"
    assert "counted ONCE" in qp.row(tap_impact.HANDED_ROW)["why"]
    assert link.unpriced


# invariant: Web-Shooters' creature attacks each turn, not once: nobody reads it yet
def test_an_attack_trigger_an_equipment_hands_on_for_good_is_not_one_attack():
    card = test_card("Web-Shooters")
    (link,) = taps.card_tap_links(card)
    assert (link.granted, link.handed) == (True, "")
    assert tap_impact.permanents_tapped(card, LIMITED).tapped == 0


def test_a_tap_a_token_equipment_hands_on_stays_unread():
    # invariant: Icingdeath's Equipment is a token that comes as the Dragon dies: when
    # a creature wears it nobody reads
    card = test_card("Icingdeath, Frost Tyrant")
    (link,) = taps.card_tap_links(card)
    assert (link.granted, link.handed) == (True, "")
    assert tap_impact.permanents_tapped(card, LIMITED).tapped == 0


# invariant: the kinds' reading of next-57, asked of the kinds' board by name
def test_a_creature_tapped_for_what_follows_is_one_of_yours_tapped():
    """Spider-Man, To the Rescue: once an arrival (.84 of a three-mana creature's)."""
    card = test_card("Spider-Man, To the Rescue")
    got = tap_impact.permanents_tapped(card, KINDS)
    assert 0.75 < got.own < 0.9
    assert (got.tapped, got.kept) == (0, 0)
    assert _silent("Spider-Man, To the Rescue") == set()


# invariant: the kinds' reading of next-57, asked of the kinds' board by name
def test_a_creature_that_untaps_as_it_deals_its_damage_has_vigilance():
    """Quintessential Katana: +1/+1 and an untap in every combat it lives through: what
    Wrench's +1/+1 and vigilance is worth (both cost {W} and equip for {2})."""
    got = _figures("Quintessential Katana", "boosts", KINDS)["yours"]
    wrench = _figures("Wrench", "boosts", KINDS)["yours"]
    assert got == pytest.approx(wrench, abs=0.001)
    assert 2.1 < got < 2.4
    # its "attach it to the Ninja" keeps its word
    assert _silent("Quintessential Katana") == set()


# --- the same cards by their own logged games -----------------------------------------


# invariant: next-57 reads these cards' own counts; the pins are new
@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # .764 upkeeps logged a copy, three artifacts there on .78 as many turns of the
        # average deck as of its own: .595, x .95
        ("Inventors' Fair", "life", "yours", 0.55, 0.58),
        # its {2}{W} line .174 a copy (a Treasure must be there), x .95: .165
        ("Discerning Financier", "card draw", "yours", 0.155, 0.175),
        # .889 casts x 3 cards and at most .815 upkeeps x 3: 5.11
        ("Manic Scribe", "mill", "theirs", 4.95, 5.15),
        # cast again .559 times a copy for its kind's .345, and sooner: 1.08 x 1.62 =
        # 1.75 points and more, and .756 x 1.62 = 1.22 counters
        ("Antiquities on the Loose", "second cast", "boosts: yours", 1.75, 1.95),
        (
            "Antiquities on the Loose",
            "second cast",
            "boosts: counters placed",
            1.18,
            1.28,
        ),
        # its own attacks 1.242 as logged; the creature it hands the line to attacks on
        # .555 of its .88 arrivals, another creature's attack: .489; 1.73 of both
        ("Bola Slinger", "taps", "theirs: tapped", 1.68, 1.78),
        # cast .881 times, as its kind, and back in its owner's hand after 2.2 turns for
        # its kind's 3.0: over .591 x .74 = .438, and out again each time it came back,
        # 1.42 times the turns: .62; Wrench .916 times, .4 of a turn sooner,
        # and there for 4.4 turns for 3.4: about .591 x 1.040 x 1.27 = .78
        ("Trusty Boomerang", "taps", "theirs: tapped", 0.60, 0.70),
        ("Wrench", "taps", "theirs: tapped", 0.72, 0.82),
        # its arrival .738 a copy, the tap taken .396 of the times: .292
        ("Spider-Man, To the Rescue", "taps", "yours: tapped as a price", 0.28, 0.305),
        # 2.26 points on .881 casts; the Katana's .946, .8 of a turn sooner: over 2.43,
        # and it stays 5.75 turns for 3.7: over 3.77; Wrench's .916, .4 sooner, 4.4 turns
        # for 3.4: over 2.98
        ("Quintessential Katana", "boosts", "yours", 3.77, 4.4),
        ("Wrench", "boosts", "yours", 2.98, 3.3),
    ],
)
def test_a_logged_card_reads_its_own_count(name, family, part, low, high):
    """What the kinds' board says above, a time, by how often the card itself did it."""
    got = {k.rpartition("): ")[2]: v for k, v in _figures(name, family).items()}
    assert low < got[part] < high


# invariant: next-57 reads these cards' own counts; the pins are new
def test_a_chapters_option_reads_the_chapters_own_count():
    """Origin of the Avengers came to chapter II .881 times a copy: a card, x .95."""
    card = test_card("Origin of the Avengers")
    _, _, drawn = vr.option_readouts(card, LIMITED)
    (cards,) = [fam for fam in drawn.families if fam.family == "card draw"]
    assert 0.82 < cards.figures[0].value < 0.855


# --- one card each --------------------------------------------------------------------


def test_what_an_amassed_army_lets_the_card_take_is_as_small_as_that_army():
    """Grishnákh, Brash Instigator: .83 arrivals a copy by its own count, at .915 as any
    take, where the opponent holds a creature of power 2 or less that is no legend (.60
    of creatures; .79 of the boards that hold any, for the count is of the arrival and
    the target is chosen after it: CR 603.12): .60, and its one attack for a third
    less."""
    card = test_card("Grishnákh, Brash Instigator")
    (link,) = takes.card_take_links(card)
    assert link.army == 2
    got = takes_impact.creatures_taken(card, LIMITED)
    any_one = takes_impact.creatures_taken(test_card("Act of Treason"), LIMITED)
    assert 0.55 < got.events < 0.67 < any_one.events
    assert 0.35 < got.life < 0.48 < any_one.life
    assert _silent("Grishnákh, Brash Instigator") == set()


# invariant: next-57's reading; only the helper above takes a board now
def test_vigilance_before_a_bite_adds_no_damage():
    """Diplomatic Relations: what +1/+0 adds to the kill is in the kill's counted share,
    and its one power reads the life of any one power (.176), kills and kept left out; a
    creature that stays untapped deals the opponent no more (CR 702.20b)."""
    card = test_card("Diplomatic Relations")
    (pump,) = card_boost_links(card)
    got = trick_impact.link_trick(pump, card, LIMITED)
    assert 0.17 < got.damage < 0.18
    assert (got.kills, got.kept, got.word) == (0, 0, "")
    assert _figures("Diplomatic Relations", "removal") == {
        "theirs": pytest.approx(0.696, abs=0.02)
    }
    assert _silent("Diplomatic Relations") == set()
