"""The families that read a card's own counts in limited (ADR-0070's amendment "a
counted ability goes off as often as it did"): cards drawn, seen and lost, life, taps,
mill, graveyards and the events of no number of their own. Real cards against the file (``data/own_counts.json``); each range is worked by hand from the
card's uses a copy there and the general delivered share, .95."""

import math
from itertools import pairwise

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import effect_events_impact as ei
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import life_impact as lim
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.graveyard_impact import graveyard_cards_moved
from mtg_utils._analysis.links.impact import BOARDS, LIMITED, body_use_turns
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils._analysis.links.mill_impact import cards_milled
from mtg_utils._analysis.links.tap_impact import permanents_tapped
from mtg_utils._analysis.links.ways import best_ways, card_ways

COUNTED = BOARDS["limited"]


def _figures(name, board=COUNTED):
    """(family, part) -> value of a card's readout, the units of a part added."""
    out = {}
    for family in value_readout.card_readout(testkit.test_card(name), board).families:
        for one in family.figures:
            key = (family.family, one.part)
            out[key] = out.get(key, 0) + one.value
    return out


def _all(profile):
    return sum(count for _turn, count in profile)


def _used(name, family, unit, board=COUNTED, **facts):
    """How often a family uses the link of one of the card's lines."""
    card, fam = testkit.test_card(name), fm.by_name(family)
    found = [
        link
        for link in fam.built(card, None)
        if link.unit.endswith(f"|{unit}")
        and all(getattr(link, key) == value for key, value in facts.items())
    ]
    return fm.times_used(fam, card, found[0], None, board)


@pytest.mark.parametrize(
    ("name", "family", "unit", "facts", "uses"),
    [
        # an arrival's offer, .830 a copy, .827 of them taken
        ("Selfcraft Mechan", "draw", 0, {}, 0.687),
        # "you may discard a card. If you do, draw a card": .868, .833 taken
        ("Rubble Rouser", "draw", 1, {}, 0.723),
        # its other line, a tap: its own count
        ("Rubble Rouser", "life", 0, {}, 1.172),
        # "When this creature enters or dies", 1.666 a copy: the casts, .897, then the
        # rest
        ("Vinereap Mentor", "life", 0, {}, 0.897),
        ("Vinereap Mentor", "life", 1, {}, 0.769),
        # cycled from the hand: no use of a permanent
        ("Troll of Khazad-dûm", "draw", 0, {}, 0.450),
    ],
)
def test_a_line_is_used_as_often_as_it_was_logged(name, family, unit, facts, uses):
    assert _used(name, family, unit, **facts) == pytest.approx(uses, abs=0.002)
    assert _used(name, family, unit, LIMITED, **facts) != pytest.approx(uses, abs=0.01)


def test_each_use_is_on_its_own_turn():
    """Rubble Rouser's rummage by own turn, the first first, as the file has it."""
    card = testkit.test_card("Rubble Rouser")
    link = next(one for one in card_draw_links(card) if one.route == "draw")
    counted = oc.use(card, link.unit)
    turns = dict(di.card_use_turns(link, card, COUNTED))
    assert turns == pytest.approx(
        {n: u * counted.accepted for n, u in enumerate(counted.uses, 1) if u}
    )


def test_what_a_use_does_is_kept():
    """Rubble Rouser's tap, "When you do, this creature deals 1 damage to each
    opponent": 1.172 uses, one life each, .95 of them delivered: 1.113. Selfcraft
    Mechan's draw, .687 taken: .652."""
    assert _figures("Rubble Rouser")["life", "theirs"] == pytest.approx(1.113, abs=0.01)
    got = _figures("Selfcraft Mechan")["card draw", "yours"]
    assert got == pytest.approx(0.652, abs=0.01)


def test_a_cycled_card_is_drawn_for_as_often_as_it_was_cycled():
    """Troll of Khazad-dûm, "Swampcycling {1}": .450 of its copies, .31 for the kind."""
    got = _figures("Troll of Khazad-dûm")["card draw", "yours"]
    assert got == pytest.approx(0.450, abs=0.01)


def test_a_price_is_paid_as_often_as_its_offer_was_taken():
    """Rubble Rouser's rummage gives up a card for each it draws, neither in the uses
    that were declined: .24 of a card a use. Furyblade Vampire, "you may discard a card.
    If you do, this creature gets +3/+0": 2.573 combats, .198 of them paid: .484 cards
    given up, for as many turns of +3/+0 (G793: one number of uses for both)."""
    net = _figures("Rubble Rouser")["card draw", "yours"]
    assert net / 0.723 == pytest.approx(
        _figures("Rubble Rouser", LIMITED)["card draw", "yours"]
        / _used("Rubble Rouser", "draw", 1, LIMITED),
        rel=0.06,  # (.956 of the kind's have a card to discard; the count holds that)
    )
    got = _figures("Furyblade Vampire")
    assert got["card draw", "yours: cards given up"] == pytest.approx(0.484, abs=0.01)
    assert got["boosts", "yours"] > 0


def test_what_is_given_up_for_an_offer_is_given_as_often_as_it_was_taken():
    """Selfcraft Mechan, "you may sacrifice an artifact. When you do, ... draw a card":
    .830 arrivals, .827 of them with the offer taken; one artifact for each card."""
    got = _figures("Selfcraft Mechan")
    price = got["removal", "yours: paid artifact"]
    assert price == pytest.approx(0.830 * 0.827, abs=0.003)
    assert got["card draw", "yours"] == pytest.approx(price * 0.95, abs=0.003)


# ── what the count does not hold ─────────────────────────────────────────────


def test_what_is_asked_as_it_resolves_is_asked_again():
    """Spelunking, "you may put a land card from your hand onto the battlefield. If you
    put a Cave onto the battlefield this way, you gain 4 life": .904 arrivals, few of
    them a Cave's, each four life."""
    got = _figures("Spelunking")["life", "yours"]
    assert 0.2 < got < 0.45 < 0.904 * 4 * 0.95
    # (its kind arrives .806 a copy: the same share of fewer)
    kind = _figures("Spelunking", LIMITED)["life", "yours"]
    assert got / kind == pytest.approx(0.904 / 0.806, rel=0.03)


def test_a_gate_asked_as_it_resolves_is_asked_on_the_counts_turns():
    """Unholy Annex, "at the beginning of your end step, draw a card. If you control a
    Demon, each opponent loses 2 life": 2.195 uses, the Demon its other door makes (.81
    a copy, mostly from turn 5 on) beside three to nine in twenty of them."""
    lost = _figures("Unholy Annex // Ritual Chamber")["life", "theirs"]
    assert 0.15 * 2.195 * 2 < lost < 0.45 * 2.195 * 2


def test_a_line_that_counts_its_own_uses_grows_by_the_counted_ones():
    """Savanti Romero, a counter each combat, then a card a counter: 1.488 uses of .771
    casts. Were every cast to live 1.93 combats, 1 + ... of them is 2.18 cards; were the
    chance of one more always the same, 4.36."""
    name, part = "Savanti Romero, Time's Exile", ("card draw", "yours")
    drawn = _figures(name)[part]
    assert 0.95 * 2.18 < drawn < 0.95 * 4.36
    assert drawn < _figures(name, LIMITED)[part]  # its kind stays out longer


def test_a_mode_chosen_once_comes_no_more_often_than_the_card():
    """Zuko, Conflicted, "choose one that hasn't been chosen": 2.407 uses of .892 casts,
    one card at most for each cast. Rotisserie Elemental, "you may sacrifice it. If you
    do, exile the top X cards", X its hits so far: .957 casts, fewer than two hits."""
    drawn = _figures("Zuko, Conflicted")["card draw", "yours"]
    assert drawn == pytest.approx(0.892 * 0.95, abs=0.002)
    assert _used("Rotisserie Elemental", "draw", 0) < 0.957 * 2


def test_a_trigger_on_every_turn_serves_the_player_whose_turn_it_is():
    """Academy Loremaster, "at the beginning of each player's draw step, that player may
    draw an additional card": 4.484 uses a copy, half of them on your own turns."""
    got = _figures("Academy Loremaster")
    half = pytest.approx(4.484 / 2 * 0.95, abs=0.005)
    assert got["card draw", "yours"] == half
    assert got["card draw", "theirs: cards gained"] == half


@pytest.mark.parametrize("name", ["Zariel, Archduke of Avernus", "Pestbrood Sloth"])
def test_an_ability_handed_to_a_token_has_no_count(name):
    """Zariel makes Devils "with 'When this token dies, it deals 1 damage to any
    target'", 1.668 a copy: the log counts the making, not the deaths. As many of those
    made die as of our own reading's: .42 of them (.40), .60 of the Sloth's (.55), a
    few more, for the counted ones are made a little sooner."""
    card = testkit.test_card(name)
    link = next(one for one in card_life_links(card) if one.delivery == "granted:token")
    assert oc.use(card, link.unit) is not None
    assert oc.on(card, link, COUNTED) is link
    (maker,) = card_body_links(card)
    share = [
        math.fsum(n for _t, n in lim.card_use_turns(link, card, board))
        / math.fsum(n * maker.count for _t, n in body_use_turns(card, maker, board))
        for board in (COUNTED, LIMITED)
    ]
    assert share[1] < share[0] < 1.12 * share[1] < 0.65


# ── a line whose deck feeds it ───────────────────────────────────────────────


def test_a_ceiling_holds_after_the_lines_own_condition():
    """Servant of the Stinger, "Whenever this creature deals combat damage to a player,
    if you've committed a crime this turn, you may sacrifice this creature. If you do,
    search your library for a card": .303 a copy, .792 of them taken, so .24 at most.
    The count holds the crime, which the number takes off by itself after the uses:
    they are held to what leaves .24, not to .24 itself."""
    card = testkit.test_card("Servant of the Stinger")
    link = next(one for one in card_draw_links(card) if one.route == "to_hand")
    assert oc.use(card, link.unit).mark == oc.CEILING
    most = 0.303 * 0.792
    before = di.link_draws(link, card, LIMITED).gained
    after = di.link_draws(link, card, COUNTED).gained
    assert after < before
    assert after == pytest.approx(most * 0.95, abs=0.005)
    assert _all(di.card_use_turns(link, card, COUNTED)) > most + 0.05


# invariant: other cards set it off, and the average deck does less than its holders
def test_a_line_other_cards_set_off_is_not_raised():
    """Archmage of Runes: 1.107 cards a copy in the decks that hold it, .5 for ours."""
    card = testkit.test_card("Archmage of Runes")
    link = card_draw_links(card)[0]
    assert sum(oc.use(card, link.unit).uses) == pytest.approx(1.107, abs=0.001)
    ours = di.link_draws(link, card, COUNTED)
    assert ours == di.link_draws(link, card, LIMITED)
    assert ours.gained < 1


# ── taps and mill ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "tapped", "kept"),
    [
        # its arrival's target, "tap target creature an opponent controls and put a
        # stun counter on it": .848 a copy, each with a creature there
        ("Floodpits Drowner", 0.848, 0.848),
        # "Whenever this creature attacks, you may sacrifice a Food or pay {2}{W}. When
        # you do, tap target creature an opponent controls": 1.270, .312 of them paid
        ("Nimble Hobbit", 0.396, 0.0),
    ],
)
def test_a_tap_is_made_as_often_as_it_was_logged(name, tapped, kept):
    got = permanents_tapped(testkit.test_card(name), COUNTED)
    assert (got.tapped, got.kept) == pytest.approx((tapped, kept), abs=0.002)


# invariant: a line its deck feeds is not raised to its holders'
def test_a_tap_its_deck_feeds_is_read_at_the_average_decks_share():
    """Waylaying Pirates, "When this creature enters, if you control an artifact, tap
    target artifact or creature": .844 a copy in decks built with artifacts, which have
    one on .902 of the turns; the average deck on .759 (ours was .54)."""
    card = testkit.test_card("Waylaying Pirates")
    assert oc.use(card, "Waylaying Pirates|0").set_off == oc.CEILING
    tapped = permanents_tapped(card, COUNTED).tapped
    assert tapped == pytest.approx(0.844 * 0.842, abs=0.002)


@pytest.mark.parametrize(
    ("name", "theirs", "within"),
    [
        # "target player mills four cards": .768 arrivals a copy
        ("Returned Centaur", 0.768 * 4, 0.01),
        # "{1}{B}: Each player mills a card": .651 a copy
        ("Syr Konrad, the Grim", 0.651, 0.002),
    ],
)
def test_a_library_is_milled_as_often_as_it_was_logged(name, theirs, within):
    got = cards_milled(testkit.test_card(name), COUNTED)
    assert got.theirs == pytest.approx(theirs, abs=within)


def test_a_mill_other_cards_set_off_comes_down():
    """The Master of Lake-town, "Whenever a player loses life, that player mills that
    many cards": 1.466 a copy even in its own decks."""
    card = testkit.test_card("The Master of Lake-town")
    assert oc.use(card, "The Master of Lake-town|0").mark == oc.PRINTED_ONLY
    before, after = cards_milled(card, LIMITED), cards_milled(card, COUNTED)
    assert after.theirs < before.theirs
    assert after.yours < before.yours


# ── events of no number of their own ─────────────────────────────────────────


def _events(name, verb, board=COUNTED):
    return dict(ei.events(testkit.test_card(name), board).parts)[verb, "yours"]


@pytest.mark.parametrize(
    ("name", "verb", "times"),
    [
        # an arrival's target: .852 a copy, a permanent of theirs to detain each time
        ("Lyev Skyknight", "Detain", 0.852),
        # a death's: .437
        ("Brokers Veteran", "PutCounter/shield", 0.437),
        # "[+1]: You may exile a nonland card with mana value 3 or less from your hand":
        # .667 a copy, such a card there in .854 of them (nobody logged the offer)
        ("Jace Reawakened", "CastFromZone", 0.570),
        # five mana and its tap for a meld: nobody pays without the other half
        ("Hanweir Battlements", "Meld", 0.075),
    ],
)
def test_an_effect_happens_as_often_as_its_line_was_logged(name, verb, times):
    assert _events(name, verb) == pytest.approx(times, abs=0.002)
    assert _events(name, verb, LIMITED) != pytest.approx(times, abs=0.002)


def test_an_if_you_dont_is_the_offers_other_share():
    """Devouring Sugarmaw, "At the beginning of your upkeep, you may sacrifice an
    artifact, enchantment, or token. If you don't, tap this creature": 1.230 upkeeps a
    copy; on .575 of them an artifact, an enchantment or a token is gone at the turn's
    end beyond the turns without one (it attacked on .50), so it is tapped in .425."""
    counted = oc.use(
        testkit.test_card("Devouring Sugarmaw // Have for Dinner"),
        "Devouring Sugarmaw|0",
    )
    assert sum(counted.uses) == pytest.approx(1.230, abs=0.002)
    assert counted.accepted == pytest.approx(0.575, abs=0.001)
    got = _events("Devouring Sugarmaw // Have for Dinner", "SetTapState/Tap")
    assert got == pytest.approx(1.230 * 0.425, abs=0.003)


# invariant: its other half is asked before it triggers (CR 603.4), so a ceiling holds
# that chance: not taken off a second time
@pytest.mark.parametrize(
    "name", ["Gisela, the Broken Blade", "Vanille, Cheerful l'Cie"]
)
def test_a_ceiling_of_a_meld_holds_its_other_half(name):
    assert _events(name, "Meld") == pytest.approx(_events(name, "Meld", LIMITED))


# invariant: a word that turns into a chance is taken off before the ceiling is held
def test_an_attack_with_others_comes_as_often_as_in_the_average_deck():
    """Legion Loyalist, "Battalion — Whenever this creature and at least two other
    creatures attack": .911 a copy, where its players attack with three on .239 of the
    turns it is out and the average deck would on .189 (ours was .90)."""
    verb = "GenericEffect/AddStaticMode"
    got = _events("Legion Loyalist", verb)
    assert got == pytest.approx(0.911 * 0.789, abs=0.002)


# ── graveyards ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "side", "uses"),
    [
        # "[+2]: Surveil 2, then exile a card from a graveyard": .246 a copy
        ("Kaya, Spirits' Justice", "theirs", 0.246),
        # "Whenever this land attacks, ... exile up to one target card from a
        # graveyard": .498
        ("Restless Cottage", "theirs", 0.498),
    ],
)
def test_a_graveyard_loses_a_card_as_often_as_it_was_logged(name, side, uses):
    got = graveyard_cards_moved(testkit.test_card(name), COUNTED)
    assert getattr(got, side) == pytest.approx(uses * 0.95, abs=0.002)


def test_a_ceilings_condition_is_taken_off_once():
    """Roving Actuator, "Void — When this creature enters, if a nonland permanent left
    the battlefield this turn or a spell was warped this turn, exile up to one target
    instant or sorcery card with mana value 2 or less": .411 a copy, the condition in it,
    .95 of them delivered, and such a card there on .37 of turns 6: .15 to .23 (.09 with
    the condition taken off twice)."""
    card = testkit.test_card("Roving Actuator")
    assert oc.use(card, "Roving Actuator|0").mark == oc.CEILING
    got = graveyard_cards_moved(card, COUNTED).yours
    assert got < graveyard_cards_moved(card, LIMITED).yours
    assert 0.13 < got < 0.24


# ── one copy, one count ──────────────────────────────────────────────────────


def _parts(name, words):
    return [part for _family, part in _figures(name) if words in part]


def test_a_card_with_two_ways_to_be_cast_has_one_count():
    """Steampath Charger, offspring {2}, "When this creature dies, it deals 1 damage to
    target player": .885 deaths a copy, its offspring's among them, one damage each:
    .84, not once for each way to cast it (1.68)."""
    got = _figures("Steampath Charger")
    assert got["life", "theirs"] == pytest.approx(0.885 * 0.95, abs=0.01)
    card = testkit.test_card("Steampath Charger")
    (plain, on), (paid, again) = card_ways(card, COUNTED)
    assert again.read_before == oc.held_lines(plain)
    dies = [
        next(one for one in card_life_links(way) if one.delivery == "triggered:dies")
        for way in (plain, paid)
    ]
    assert _all(lim.card_use_turns(dies[0], plain, on)) == pytest.approx(
        0.885, abs=0.002
    )
    assert lim.card_use_turns(dies[1], paid, again) == ()


def test_a_token_copys_lines_are_in_the_count():
    """Thornplate Intimidator, offspring {3}, "When this creature enters, target
    opponent loses 3 life unless they sacrifice a nonland permanent or discard a card":
    1.115 arrivals a copy with the token's; the opponent chooses in a share of them."""
    assert _parts("Thornplate Intimidator", "a copy's own lines: life") == []
    before = _figures("Thornplate Intimidator", LIMITED)
    after = _figures("Thornplate Intimidator")
    copied = "a copy's own lines: life: theirs"
    assert before["second cast", copied] > 0.2
    # three life, .95 delivered, .6 of them taken as life
    assert after["life", "theirs"] == pytest.approx(1.115 * 3 * 0.95 * 0.6, abs=0.02)


@pytest.mark.parametrize(
    ("name", "family"),
    [("Kroxa, Titan of Death's Hunger", "life"), ("Anticausal Vestige", "card draw")],
)
def test_a_second_cast_adds_nothing_to_a_counted_line(name, family):
    """Escape and warp: the count is the copy's, whichever cast brought it."""
    before = _figures(name, LIMITED)
    word = f"{family}: "
    assert any(word in part and v for (_f, part), v in before.items())
    assert [v for (_f, part), v in _figures(name).items() if word in part and v] == []


# invariant: a line whose share no count holds is read on both ways, as before
def test_a_line_without_a_count_is_read_on_each_way():
    """Battlewing Mystic, "When this creature enters, if it was kicked, discard your
    hand, then draw two cards": read on the way that pays for it alone."""
    card = testkit.test_card("Battlewing Mystic")
    (_plain, _on), (paid, again) = card_ways(card, COUNTED)
    link = next(one for one in card_draw_links(paid) if one.route == "draw")
    assert oc.on(paid, link, again) is link
    assert _all(di.card_use_turns(link, paid, again)) > 0


def test_the_best_ways_of_a_card_share_one_count():
    """A card of more ways than two: whatever two of them are taken, the second reads no
    line the first has read."""
    card = testkit.test_card("Archangel of Wrath")
    ways = best_ways(card, COUNTED, lambda way, _on: len(str(way["oracle_id"])))
    assert ways[0][1].read_before == frozenset()
    for (way, _on), (_next, again) in pairwise(ways):
        assert oc.held_lines(way) <= again.read_before


def test_no_other_board_reads_a_count():
    card = testkit.test_card("Rubble Rouser")
    link = card_life_links(card)[0]
    assert oc.on(card, link, LIMITED) is link
    assert oc.once(card, LIMITED) is LIMITED


# ── the readout ──────────────────────────────────────────────────────────────


def _words(name, family, part, board=COUNTED):
    return next(
        figure.words
        for row in value_readout.card_readout(testkit.test_card(name), board).families
        for figure in row.figures
        if (row.family, figure.part) == (family, part)
    )


def test_a_readout_names_the_count_beside_the_kinds_figure():
    """One line, one count: what Thornplate Intimidator's arrival takes as life and as
    cards names the same one."""
    count = "counted: 1.11 a copy, 49,480 copies, BLB"
    for family, part in (("life", "theirs"), ("card draw", "theirs: cards lost")):
        words = _words("Thornplate Intimidator", family, part)
        assert count in words
        assert any(word.startswith("its kind's figure: ") for word in words)
        assert count not in _words("Thornplate Intimidator", family, part, LIMITED)


def test_a_readout_says_a_count_is_only_a_ceiling():
    words = _words("Servant of the Stinger", "card draw", "yours")
    (count,) = (word for word in words if word.startswith("counted: "))
    assert count.startswith("counted: 0.30 a copy, 0.81 of it taken, 57,373 copies")
    assert "(ceiling" in count


@pytest.mark.parametrize(
    ("name", "family"),
    [("Troll of Khazad-dûm", "card draw"), ("Sidisi, Brood Tyrant", "mill")],
)
def test_a_figure_on_a_count_is_measured(name, family):
    """The uses are the card's own, whatever its kind's rate stands on: a land's cycling
    ({1}, typecycling) had its share carried from {2}."""
    readout = value_readout.card_readout(testkit.test_card(name), COUNTED)
    (figures,) = [f.figures for f in readout.families if f.family == family]
    assert {one.status for one in figures if one.value} == {"measured"}
