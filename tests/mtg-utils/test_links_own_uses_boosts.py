"""The boosts read a card's own counts in limited, and what is no body stays as long as
its own copies did (ADR-0070's amendment "a counted line's boosts, and the stay of what
is no body"). Real cards against the file (``data/own_counts.json``); each range is
worked by hand from the card's uses a copy there. A counter is placed on .95 of its uses
(``delivered_share``: the rest are answered)."""

import math
from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links import own_stay, ways
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.impact import BOARDS, BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.learned import learned_lines

COUNTED = BOARDS["limited"]
PLACED = "counters placed"
MANA = "abilities' mana"


def _parts(name, board=COUNTED, family="boosts"):
    """part -> value of one family of a card's readout, a part's units added."""
    out = {}
    for read in value_readout.card_readout(testkit.test_card(name), board).families:
        for one in read.figures if read.family == family else ():
            out[one.part] = out.get(one.part, 0) + one.value
    return out


def _uses(name, unit):
    """How often the file counts a line of a card, a copy."""
    return math.fsum(oc.use(testkit.test_card(name), f"{name}|{unit}").uses)


# ── counters: the count by own turn, not once more its limits ────────────────


@pytest.mark.parametrize(
    ("name", "unit", "uses", "each"),
    [
        # "Outlast {1}{B}"
        ("Disowned Ancestor", 0, 1.354, 1),
        # "Exhaust": once a copy, three counters
        ("Hazard of the Dunes", 0, 0.193, 3),
        # it connives: a counter where the card discarded is no land, .617
        ("Psychic Pickpocket", 0, 0.800, 0.617),
        # "Whenever this creature attacks while saddled, put a +1/+1 counter on target
        # creature that saddled it": no saddler is asked for again (CR 603.3d)
        ("Giant Beaver", 0, 0.365, 1),
        # "{4}, {T}, Sacrifice this land: Put two +1/+1 counters on target creature"
        ("Captivating Cave", 2, 0.347, 2),
        # each creature of four kinds that came this turn: nobody pays for none
        ("Oakhollow Village", 2, 0.956, 1),
        # mentor: "target attacking creature with lesser power"
        ("Nyxborn Unicorn", 0, 0.622, 1),
        # it spends its counters by another line; how often they come is counted
        ("District Mascot", 1, 0.950, 1),
        # "Whenever you sacrifice another Eldrazi": other cards set it off, so the
        # holders' count only brings the average deck's rate down
        ("Writhing Chrysalis", 1, 1.443, 1),
    ],
)
def test_a_counted_line_places_its_counters_as_often_as_counted(name, unit, uses, each):
    assert _uses(name, unit) == pytest.approx(uses, abs=0.001)
    assert _parts(name)[PLACED] == pytest.approx(uses * each * 0.95, abs=0.005)
    assert abs(_parts(name, LIMITED)[PLACED] - uses * each * 0.95) > 0.015


def test_each_step_of_a_growing_creature_comes_at_its_own_count():
    """Evolved Sleeper: "If this creature is a Cleric, put a deathtouch counter on it",
    .635 a copy, and "If this creature is a Phyrexian, put a +1/+1 counter on it", .565:
    what the card must be was seen before the mana was paid, and nobody pays for a
    second deathtouch, so each use placed one: (.635 + .565) x .95."""
    name = "Evolved Sleeper"
    assert [round(_uses(name, n), 2) for n in (0, 1, 2)] == [0.85, 0.64, 0.57]
    assert _parts(name)[PLACED] == pytest.approx(1.140, abs=0.005)
    assert _parts(name, LIMITED)[PLACED] < 0.4


def test_a_counted_trigger_is_no_repeat_without_a_rate():
    """Brightfield Mustang, "Whenever this creature attacks while saddled ... put a
    +1/+1 counter on it", .718 a copy: 1.6 points each, as a counter that is paid for
    (Disowned Ancestor 1.5), not the figure for repeats nobody counted."""
    card = testkit.test_card("Brightfield Mustang")
    (link,) = (k for k in card_boost_links(card) if k.held == "counter")
    assert bi.repeats_unread(link, card, LIMITED)
    read = bi.at_its_count(link, card, ways.as_cast(card, COUNTED))
    assert not bi.repeats_unread(read, card, COUNTED)
    assert _parts("Brightfield Mustang")["yours"] == pytest.approx(1.10, abs=0.05)


def test_a_state_asked_of_the_target_takes_nothing_off():
    """Expanding Ooze, "put a +1/+1 counter on target modified creature you control"
    (.770 a copy), beside "Adapt 1" (.428): each logged use placed one."""
    placed = _parts("Expanding Ooze")[PLACED]
    assert placed == pytest.approx((0.770 + 0.428) * 0.95, abs=0.005)


def test_what_is_asked_of_the_target_as_it_resolves_is_still_asked():
    """Turtle Van, 1.169 a copy: a counter on the creature that crewed it, "then if that
    creature is a Mutant, Ninja, or Turtle, double the number of +1/+1 counters on it":
    fewer than were it always one (CR 608.2c): by hand 2.35 a use, with what the
    attacks before left on it; 2.9 were it always."""
    each = _uses("Turtle Van", 0) * 0.95
    assert 2.0 * each < _parts("Turtle Van")[PLACED] < 2.6 * each


# invariant: cards put into exile are counted nowhere: the line stays a cap
def test_a_ceiling_bounds_the_uses_its_condition_left():
    """Ennis, Debate Moderator, "at the beginning of your end step, if one or more cards
    were put into exile this turn": 1.163 a copy at most, and ours meets it; the ceiling
    is one of those uses, not of the steps before the condition."""
    name = "Ennis, Debate Moderator"
    assert oc.use(testkit.test_card(name), f"{name}|1").mark == oc.CEILING
    assert _parts(name)[PLACED] == pytest.approx(1.163 * 0.95, abs=0.002)


# red before: .55, by the turns on which one dies
def test_a_step_that_asks_what_every_deck_has_comes_as_often_as_logged():
    """Cackling Prowler, "at the beginning of your end step, if a creature died this
    turn": one died on .399 of the average deck's turns, on .404 of its players'."""
    assert _parts("Cackling Prowler")[PLACED] == pytest.approx(0.822 * 0.95, abs=0.002)


def test_an_offer_of_energy_is_taken_as_often_as_energy_is_paid():
    """Thriving Skyclaw, "you may pay {E}{E}{E}. If you do, put a +1/+1 counter on it":
    .703 attacks a copy, and energy for one payment: .43 a cast copy pay (seen by the
    damage of its first attacks, 2026-12-31), .32 a copy seen."""
    assert _uses("Thriving Skyclaw", 1) == pytest.approx(0.703, abs=0.001)
    assert 0.26 < _parts("Thriving Skyclaw")[PLACED] < 0.38


# invariant: what is asked as it resolves says when a keyword counter first lands
def test_a_keyword_counter_with_a_condition_left_stays_unread():
    """Super-Adaptoid: for each of nine keywords, a counter if the target has it and the
    card has not."""
    assert not _parts("Super-Adaptoid").get(PLACED)


def test_a_counted_x_was_never_paid_for_at_none():
    """Spymaster's Vault, "{B}, {T}: Target creature you control connives X, where X is
    the number of creatures that died this turn": .646 a copy, X one or two, a counter on
    .617 of them."""
    one = _uses("Spymaster's Vault", 1) * 0.617 * 0.95
    assert one == pytest.approx(0.379, abs=0.002)
    assert one < _parts("Spymaster's Vault")[PLACED] < 2 * one
    assert _parts("Spymaster's Vault", LIMITED)[PLACED] < one


def test_a_planeswalkers_counted_ability_reads_its_own_activations():
    """Elspeth, Storm Slayer, "0: Put a +1/+1 counter on each creature you control. Those
    creatures gain flying until your next turn": .442 a copy, on two and a half to four
    creatures."""
    name = "Elspeth, Storm Slayer"
    each = _uses(name, 1) * 0.95
    assert 2.5 * each < _parts(name)[PLACED] < 4 * each
    assert _parts(name, LIMITED)[PLACED] > 10 * each


# ── a turn's boost by an ability ─────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "uses", "low", "high"),
    [
        # "Discard a card: This creature gets +1/+1 until end of turn"
        ("Noose Constrictor", 0.726, 0.2, 0.3),
        # "Discard a card: This creature gains flying until end of turn"
        ("Olivia's Dragoon", 0.901, 0.2, 0.3),
        # "Pay 2 life: This creature gets +2/+2 until end of turn": more than one +1/+1,
        # less than two of them on their own turns
        ("Desolation Prowler", 1.219, 0.35, 0.5),
        # "you may discard a card. If you do, ... +3/+0": 2.57 a copy, .198 taken
        ("Furyblade Vampire", 0.509, 0.25, 0.5),
    ],
)
def test_a_boost_at_a_loss_by_our_price_is_worth_its_counted_uses(
    name, uses, low, high
):
    """Read without its count, a turn of it is worth less than what it costs, so nobody
    buys it. Players did: its points a use, and what it cost in the price's numbers."""
    counted = oc.use(testkit.test_card(name), f"{name}|0")
    assert math.fsum(counted.uses) * counted.taken == pytest.approx(uses, abs=0.001)
    assert uses * low < _parts(name)["yours"] < uses * high
    assert not _parts(name, LIMITED).get("yours")


@pytest.mark.parametrize(
    ("name", "unit", "uses", "mana"),
    [
        ("Sunbathing Rootwalla", 0, 0.495, 4),  # "{3}{G}: ... only once each turn"
        ("Zookeeper Mechan", 1, 0.287, 7),  # "{6}{R}: ... only as a sorcery"
    ],
)
def test_the_mana_of_a_boost_is_paid_as_often_as_counted(name, unit, uses, mana):
    """Of the mana it took, a quarter to four tenths had another use that turn."""
    assert _uses(name, unit) == pytest.approx(uses, abs=0.001)
    paid = -_parts(name)[MANA]
    assert 0.25 * uses * mana < paid < 0.4 * uses * mana
    assert -_parts(name, LIMITED)[MANA] > 0.42 * uses * mana


def test_the_boosts_of_two_counted_lines_happened_both():
    """Efreet Weaponmaster, "+3/+0 until end of turn" as it enters (.298 a copy) and as
    it is turned face up (.085): not the better of the two."""
    name = "Efreet Weaponmaster"
    entered, turned = _uses(name, 0), _uses(name, 1)
    assert (entered, turned) == pytest.approx((0.298, 0.085), abs=0.001)
    card = testkit.test_card(name)
    board = ways.as_cast(card, COUNTED)
    came, up = (ab.link_ability_boost(x, card, board) for x in card_boost_links(card))
    assert came.value / entered == pytest.approx(up.value / turned, rel=0.1)
    for yours in (ab.ability_boosts(card, board).yours, _parts(name)["yours"]):
        assert yours == pytest.approx(came.value + up.value, abs=0.001)


def test_a_trigger_that_found_nothing_to_count_was_a_use_worth_nothing():
    """Bag End Porter, "whenever this creature attacks, it gets +X/+X ... where X is the
    number of legendary creatures you control": .882 attacks a copy, on few of which
    there was one."""
    card = testkit.test_card("Bag End Porter")
    (link,) = card_boost_links(card)
    read = ab.link_ability_boost(link, card, ways.as_cast(card, COUNTED))
    assert read.uses == pytest.approx(0.882, abs=0.001)
    assert 0.03 < read.value < 0.15


def test_the_haste_of_a_counted_boost_comes_with_each_of_its_uses():
    """Yavimaya Iconoclast, "if it was kicked, it gets +1/+1 and gains haste": .477 a
    copy; the life of an attack is as much for each as on the average board."""
    card = testkit.test_card("Yavimaya Iconoclast")
    (link,) = (k for k in card_boost_links(card) if k.held == "turn")
    kinds, counted = (
        ab.link_ability_boost(link, card, ways.as_cast(card, board))
        for board in (LIMITED, COUNTED)
    )
    assert counted.uses == pytest.approx(0.477, abs=0.001)
    assert kinds.uses > 0.6
    assert counted.life / counted.uses == pytest.approx(kinds.life / kinds.uses, 0.05)


def test_the_counters_of_two_counted_lines_were_placed_both():
    """Ornery Tumblewagg: a counter at the beginning of combat, and "whenever this
    creature attacks while saddled, double the number of +1/+1 counters"."""
    card = testkit.test_card("Ornery Tumblewagg")
    read = bi.boosted(card, ways.as_cast(card, COUNTED))
    each = [p.value for p in read.parts if p.value]
    assert len(each) == 2
    assert min(each) > 0.5
    assert read.yours == pytest.approx(sum(each), abs=0.001)


def test_a_boost_set_off_by_cycling_its_card_comes_as_often_as_it_is_cycled():
    """Howler's Heavy, "When you cycle this card, target creature ... gets -3/-0": .31
    cyclings a copy on the average board, .586 logged."""
    average = _parts("Howler's Heavy", LIMITED)["yours"] / 0.312
    counted = _parts("Howler's Heavy")["yours"] / 0.586
    assert 0.3 < average < 0.6
    assert counted == pytest.approx(average, rel=0.2)


def test_the_price_of_an_offer_nobody_counted_is_still_paid():
    """Unassuming Sage, "When this creature enters, you may pay {2}. If you do, create a
    Sorcerer Role token attached to it": .910 a copy, a Role each time 1.57 points;
    the offer is taken .7 of the time."""
    assert _uses("Unassuming Sage", 0) == pytest.approx(0.910, abs=0.001)
    assert 1.0 < _parts("Unassuming Sage")["yours"] < 1.25


def test_an_offer_whose_answer_nobody_counted_keeps_our_reading_of_its_price():
    """Civil Servant, "Whenever this creature attacks, you may tap another untapped
    Citizen you control. If you do ... +1/+0 and gains lifelink": 1.288 attacks a copy,
    another untapped Citizen on under a third of them."""
    assert _uses("Civil Servant", 0) == pytest.approx(1.288, abs=0.001)
    # +1/+0 on them; the lifelink is life (ruling G808 (3))
    assert 0.03 < _parts("Civil Servant")["yours"] < 0.09


def test_the_haste_an_ability_gives_comes_as_often_as_counted():
    """Raccoon Rallier, "{T}: Target creature you control gains haste until end of turn",
    .887 a copy: under a point of an attack's life each time."""
    given = "theirs, attacks of your creatures it gives haste"
    assert _uses("Raccoon Rallier", 0) == pytest.approx(0.887, abs=0.001)
    assert 0.5 < _parts("Raccoon Rallier")[given] < 0.887
    assert _parts("Raccoon Rallier", LIMITED)[given] > 1.2


# ── what is paid to equip, and what a line learned from games gives ──────────


@pytest.mark.parametrize(
    ("name", "uses", "price", "low", "high"),
    [
        ("Goblin Plate Mail", 0.547, 4, 0.25, 0.45),
        ("Glimmerlight", 2.388, 1, 0.35, 0.55),
    ],
)
def test_an_equip_is_paid_for_as_often_as_counted(name, uses, price, low, high):
    """The price once a counted equip: a quarter to a half of that mana had another use
    (more of one mana than of four)."""
    assert _uses(name, 0) == pytest.approx(uses, abs=0.001)
    paid = -_parts(name)["equips"]
    assert low * uses * price < paid < high * uses * price


def test_a_learned_line_comes_as_often_as_counted():
    """Frog Butler, "{2}: This creature gains reach until end of turn": .044 a copy, .63
    for its kind."""
    card = testkit.test_card("Frog Butler")
    (counted,), (kinds,) = (learned_lines(card, b) for b in (COUNTED, LIMITED))
    assert counted.amount == pytest.approx(_uses("Frog Butler", 1), abs=0.001)
    assert counted.amount == pytest.approx(0.044, abs=0.001)
    assert kinds.amount > 0.5


# invariant: a count that only bounds a line brings no other family's figure up
def test_a_land_that_becomes_a_creature_keeps_its_ceiling():
    """Cavernous Maw, "{2}: This land becomes a 3/3 ... creature until end of turn", .320
    a copy at most: its body reads the count itself, not once more by the boost its uses
    are read with."""
    name, family = "Cavernous Maw", "bodies made (no token)"
    paid = -_parts(name, family=family)["the bodies' mana"]
    assert paid < -_parts(name, LIMITED, family)["the bodies' mana"]
    assert 0.1 < paid < 2 * _uses(name, 1)


# ── the own stay of what is no body ──────────────────────────────────────────


def _turns_out(card, board):
    rows = im.turn_weights(im.printed_value(card), board, im.stays_as(card))
    return math.fsum(weight for _turn, weight in rows)


def _as_the_file(card):
    """The own turns a copy was out by the file, however often it came: its arrivals by
    own turn, each times the shares of its copies still there, a copy."""
    every = math.fsum(
        came * math.fsum(row)
        for came, row in zip(oc.came_on(card), oc.stay(card), strict=True)
    )
    return every / oc._entry(card)["copies"]


@pytest.mark.parametrize(
    ("name", "turns"),
    [
        ("Broodheart Engine", 2.864),  # it gives itself up for a card
        ("Deconstruction Hammer", 4.384),
        ("Banishing Light", 3.442),
        ("Hunter's Talent", 3.560),  # a Class
        ("Compulsory Rest", 1.938),  # an Aura ends with its creature
    ],
)
def test_what_is_no_body_stays_as_its_own_copies_did(name, turns):
    card = testkit.test_card(name)
    assert _as_the_file(card) == pytest.approx(turns, abs=0.001)
    board = ways.as_cast(card, COUNTED)
    assert _turns_out(card, board) == pytest.approx(turns, rel=0.02)
    kinds = _turns_out(card, replace(board, own_stay=()))
    assert abs(kinds - turns) > 0.05 * turns


def test_a_turn_no_copy_outlived_reads_none_of_its_kinds():
    """Dead Weight, -2/-2 on a creature that mostly dies of it: .323 turns a copy, where
    its kind stays 2.5; of the 2,128 copies that came on turn one none was left as the
    turn ended."""
    card = testkit.test_card("Dead Weight")
    board = ways.as_cast(card, COUNTED)
    assert _turns_out(card, board) == pytest.approx(0.323, rel=0.02)
    assert not any(board.own_stay[1])


def test_a_thin_turn_of_arrival_reads_the_cards_other_turns():
    """Compulsory Rest came on no turn one, and fewer than 500 copies on the late turns:
    they stay as long, beside their kind, as its copies of every turn did."""
    card = testkit.test_card("Compulsory Rest")
    board = ways.as_cast(card, COUNTED)
    came = oc.came_on(card)
    assert came[0] < oc.least_copies() <= came[1]
    kinds = replace(board, own_stay=())
    for later in (1, 2, 3):
        usual = im._own_stay(kinds, "other", later, 1, im.printed_value(card))
        assert 0.5 * usual < board.own_stay[1][later] < 0.95 * usual


# invariant: how long a creature lives is part of what winning looks like
@pytest.mark.parametrize(
    "name",
    [
        "Noose Constrictor",
        "Disowned Ancestor",
        "Cavernous Maw",  # a land
    ],
)
def test_a_body_and_a_land_keep_their_kinds_stay(name):
    card = testkit.test_card(name)
    board = ways.as_cast(card, COUNTED)
    assert board.own_stay == ()
    assert own_stay.on(card, board) is board


# invariant: the count of a stay ends as the card turns over, and a Saga does what its
# last chapter says before it goes (CR 715.4)
def test_a_card_that_turns_over_and_a_saga_keep_their_kinds_stay():
    for card in (
        testkit.test_card("Lodestone Needle // Guidestone Compass"),
        testkit.test_card("Love Song of Night and Day"),
    ):
        assert im.stays_as(card) in im.NO_BODY
        assert oc.stay(card) is not None
        assert ways.as_cast(card, COUNTED).own_stay == ()


def test_no_board_without_the_counts_reads_a_stay_or_a_boosts_count():
    for name in ("Broodheart Engine", "Deconstruction Hammer", "Disowned Ancestor"):
        card = testkit.test_card(name)
        for board in (LIMITED, BRAWL, COMMANDER):
            assert ways.as_cast(card, board).own_stay == ()
            for link in card_boost_links(card):
                assert bi.at_its_count(link, card, board) is link


def test_what_a_card_makes_does_not_stay_as_long_as_the_card():
    """A token of Broodheart Engine's board: no own stay, its kind's (a stay with no
    mana value is a token's)."""
    board = ways.as_cast(testkit.test_card("Broodheart Engine"), COUNTED)
    kinds = replace(board, own_stay=())
    for later in (1, 2, 4):
        token, its = (im._own_stay(b, "other", later, 3, None) for b in (board, kinds))
        assert token == its
        assert im._own_stay(board, "other", later, 3, 2.0) != token


def test_the_end_of_its_creature_is_taken_off_an_auras_stay_once():
    """An Aura is gone with its creature (CR 704.5m): its own stay holds that already,
    its kind's does not."""
    card = testkit.test_card("Compulsory Rest")
    board = ways.as_cast(card, COUNTED)
    there = bi.on_its_creature(card, board)
    assert [there(turn) for turn in range(3, 9)] == [1.0] * 6
    kinds = bi.on_its_creature(card, ways.as_cast(card, LIMITED))
    assert 0.8 < kinds(5) < 0.95


def test_a_creature_held_by_a_permanent_reads_that_permanents_stay():
    """Compulsory Rest keeps its creature from attacking and blocking while it is there,
    1.84 own turns a copy, 2.47 for its kind."""
    locked = _parts("Compulsory Rest", family="locks")["theirs: turns locked"]
    assert 1.0 < locked < 1.84
    assert _parts("Compulsory Rest", LIMITED, "locks")["theirs: turns locked"] > 1.5


# ── the ceiling comes last, and a copy that comes again is out again ─────────


# invariant: a line other cards set off stays at the average deck's rate, under its count
@pytest.mark.parametrize(
    ("name", "ours_at_least", "uses"),
    [
        # "Whenever a Mount or Vehicle you control attacks": .217 a copy logged, x .437,
        # what the average deck has of such attacks beside its holders'
        ("Miriam, Herd Whisperer", 0.07, 0.217 * 0.437),
    ],
)
def test_the_ceiling_is_laid_on_the_uses_that_had_their_creature(
    name, ours_at_least, uses
):
    assert ours_at_least < _parts(name)[PLACED] <= uses * 0.95 + 0.001


# red before: .19, the uses its players had
def test_a_target_of_a_kind_is_there_as_often_as_in_the_average_deck():
    """Lake-town, "{T}, Sacrifice this land: Put two +1/+1 counters on target Human you
    control": .116 a copy logged; a Human is there on .321 of the average deck's turns,
    on .808 of its players'."""
    counters = _parts("Lake-town")[PLACED]
    assert counters == pytest.approx(0.116 * 0.397 * 2 * 0.95, abs=0.002)


@pytest.mark.parametrize(
    ("name", "turns"),
    [
        # "you may return this enchantment to its owner's hand": .84 casts and 2.37
        # arrivals a copy
        ("Intimidation Campaign", 2.28),
        # "{1}{U}: Return this Equipment to its owner's hand"
        ("Cryptic Coat", 3.63),
    ],
)
def test_a_permanent_that_comes_again_is_out_as_long_as_its_copies_were(name, turns):
    card = testkit.test_card(name)
    assert _as_the_file(card) == pytest.approx(turns, abs=0.01)
    board = ways.as_cast(card, COUNTED)
    assert _turns_out(card, board) == pytest.approx(turns, rel=0.03)


def test_what_comes_again_is_returned_as_often_as_it_is_out():
    """Intimidation Campaign's returns: out 2.28 turns a copy where its first casts held
    1.01, so what was .113 is .26."""
    back = _parts("Intimidation Campaign", family="removal")["yours: back in hand"]
    assert 0.22 < back < 0.30


# ── three readings a mutation moved and nothing held ─────────────────────────


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # "{2}{W}: ... +1/+1 ... for each enchantment you control": nobody pays for a
        # boost of nothing, so no use without an enchantment is counted beside (.074)
        ("Slumbering Keepguard", 0.11, 0.17),
        # 2.771 uses a copy of +1/+0 for a turn, each on the turn its step comes (a turn
        # early: .346)
        ("Valor Singer", 0.30, 0.33),
        # 1.288 uses a copy of its own attack trigger, each on the turn after it came (a
        # turn early: .132)
        ("Civil Servant", 0.042, 0.055),
    ],
)
# invariant: these readings stand; a change to how they are read moves them
def test_a_one_turn_boost_is_read_on_its_own_uses_and_turns(name, low, high):
    assert low < _parts(name)["yours"] < high


def _words(name, board=COUNTED):
    card = testkit.test_card(name)
    reads = value_readout.card_readout(card, board).families
    return " / ".join(
        word
        for read in reads
        if read.family == "boosts"
        for one in read.figures
        for word in one.words
    )


@pytest.mark.parametrize(
    "name", ["Radha, Coalition Warlord", "Zar Ojanen, Scion of Efrava"]
)
def test_a_line_read_at_its_count_is_not_read_by_its_attacks(name):
    assert "tapped by its attack alone" not in _words(name)
    assert "tapped by its attack alone" in _words(name, COMMANDER)


def test_an_equipment_worn_for_longer_than_it_is_paid_for_is_said_to_be_high():
    """Bard's Bow's equip is counted under .7 as often as the boost's own reading pays
    for it; Cryptic Coat, which puts itself on, is not."""
    assert "own.worn" in _words("Bard's Bow")
    assert "own.worn" not in _words("Cryptic Coat")
