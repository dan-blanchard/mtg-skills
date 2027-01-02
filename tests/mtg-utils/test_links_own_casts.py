"""A counted card is cast as often, and when, as its own copies were
(``links.own_casts``; ADR-0070's amendment "a counted card is cast as its own copies
were"): the board every family is handed (``ways.card_ways``) on limited, against
``data/own_counts.json`` as it stands."""

import dataclasses

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ambush_impact as ai
from mtg_utils._analysis.links import animated as an
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import card_kinds, ways
from mtg_utils._analysis.links import counter_impact as ct
from mtg_utils._analysis.links import face_down as fd
from mtg_utils._analysis.links import faces as fc
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import how_many as hm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import life_impact as li
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import save_impact as si
from mtg_utils._analysis.links import trick_impact as ti
from mtg_utils._analysis.links.impact import BOARDS, BRAWL, LIMITED

COUNTED = BOARDS["limited"]
#: The part of a save: how many of your creatures it keeps.
KEPT = "yours, kept by a save"


def _by_turn(card, board, value=None):
    """The casts of a seen copy by own turn, as every family reads them."""
    value = im.printed_value(card) if value is None else value
    return dict(im.cast_turns(value, board, im.stays_as(card)))


def _casts(card, board):
    """The same over all the ways to cast the card: they share out one cast."""
    out = {}
    for way, on in ways.card_ways(card, board):
        for turn, share in _by_turn(way, on).items():
            out[turn] = out.get(turn, 0) + share
    return out


def _figure(card, figure):
    """What the readout on the counted board says for one family's part."""
    family, part = figure
    read = vr.card_readout(card, COUNTED).families
    (got,) = [
        g for x in read if x.family == family for g in x.figures if g.part == part
    ]
    return got.value


def _of_the_file(card):
    return dict(enumerate(oc.of(card).casts, start=1))


# ── The neck ─────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Howler's Heavy", 0.18, 0.21),
        ("Snakeskin Veil", 0.68, 0.71),
        ("Lórien Revealed", 0.42, 0.45),
        ("Gorehorn Raider", 0.60, 0.80),
    ],
)
def test_a_counted_card_is_cast_as_its_own_copies_were(name, low, high):
    """How often, and on which own turn: the file's figure on each."""
    card = testkit.test_card(name)
    got, held = _casts(card, COUNTED), _of_the_file(card)
    assert low <= sum(got.values()) <= high
    assert {t: n for t, n in held.items() if n} == pytest.approx(got, abs=1e-9)


def test_a_card_of_few_copies_is_cast_when_its_kind_is():
    """Drill Too Deep, 2,550 copies: .68 of them cast, on the turns any instant of its
    mana value is."""
    card = testkit.test_card("Drill Too Deep")
    got, kind = _casts(card, COUNTED), _casts(card, LIMITED)
    assert 0.66 <= sum(got.values()) <= 0.70
    level = sum(oc.of(card).casts) / sum(kind.values())
    assert got == pytest.approx({t: n * level for t, n in kind.items()})
    assert not oc.of(card).by_turn


# invariant: no board but limited's own reads the counts
@pytest.mark.parametrize("board", [LIMITED, BRAWL], ids=["limited, off", "brawl"])
def test_a_board_without_the_counts_reads_the_kind(board):
    card = testkit.test_card("Snakeskin Veil")
    assert ways.as_cast(card, board) is card_kinds.at_home(card, board)


# invariant: a card the file has not keeps its kind
def test_a_card_nobody_counted_reads_its_kind():
    card = testkit.test_card("Venerated Loxodon")
    assert _casts(card, COUNTED) == _casts(card, LIMITED)


def test_a_dearer_cast_comes_no_oftener_than_the_card():
    """An ability of Howler's Heavy read as a card of its own six mana: a six-mana
    creature's turns, at the level of a card cast .19 where its kind is cast .80."""
    card = testkit.test_card("Howler's Heavy")
    [(_way, on)] = ways.card_ways(card, COUNTED)
    got, kind = _by_turn(card, on, 6), _by_turn(card, LIMITED, 6)
    level = sum(_casts(card, COUNTED).values()) / sum(_casts(card, LIMITED).values())
    assert 0.2 < level < 0.3
    assert got == pytest.approx({t: n * level for t, n in kind.items()})


def test_the_body_comes_with_the_own_casts():
    """Howler's Heavy, a 3/4 cast .193 of the time where its kind is cast .795: worth
    about a quarter of what it was, a little less for it comes later."""
    card = testkit.test_card("Howler's Heavy")

    def worth(board):
        return sum(bp.presence(*way).value for way in ways.card_ways(card, board))

    assert 0.18 <= worth(COUNTED) / worth(LIMITED) <= 0.193 / 0.795


# invariant: another card's casts are never this one's
def test_a_second_card_on_the_board_keeps_its_kinds_casts():
    """The yardstick of a removal line is a plain kill spell's, whoever's board asks."""
    card = testkit.test_card("Howler's Heavy")
    [(_way, on)] = ways.card_ways(card, COUNTED)
    assert im.plain_kill(on) == im.plain_kill(LIMITED)


def test_a_face_that_only_turns_comes_no_oftener_than_the_card():
    """Arlinn Kord's back is read once, in the games that reach its turn: no more of
    them than cast the card."""
    card = testkit.test_card("Arlinn Kord // Arlinn, Embraced by the Moon")
    [(_way, on)] = ways.card_ways(card, COUNTED)
    ((_turn, share),) = im.transformed_once(im.printed_value(card), on)
    ((_same, before),) = im.transformed_once(im.printed_value(card), LIMITED)
    assert share == pytest.approx(sum(oc.of(card).casts))
    assert share < before


# invariant: the switch off is limited as it was
def test_the_switch_alone_decides():
    """The counted board with its switch off is limited as it was."""
    card = testkit.test_card("Howler's Heavy")
    off = dataclasses.replace(COUNTED, own_counts=False)
    assert _casts(card, off) == _casts(card, LIMITED)


# ── The ways to cast it ──────────────────────────────────────────────────────


def _way_casts(card, board):
    return [sum(_by_turn(way, on).values()) for way, on in ways.card_ways(card, board)]


def test_what_a_cost_cuts_is_in_the_count():
    """Tolarian Terror ({6}{U}, less for each instant and sorcery in your graveyard) is
    cast as logged; what it is worth by its printed mana is untouched."""
    card = testkit.test_card("Tolarian Terror")
    [(_way, on)] = ways.card_ways(card, COUNTED)
    assert _by_turn(card, on) == pytest.approx(
        {t: n for t, n in _of_the_file(card).items() if n}, abs=1e-9
    )
    [(_same, kind)] = ways.card_ways(card, LIMITED)
    shares = [ways.printed_mana(on.arrival, on, turn) for turn in (5, 8, 11)]
    assert shares == [ways.printed_mana(kind.arrival, kind, t) for t in (5, 8, 11)]
    assert shares[0] < 0.1 < shares[1] < shares[2] < 1


def test_the_count_of_the_kicked_line_is_the_kicked_share():
    """Ghitu Amplifier, 1,000 seen: 905 cast, 444 of them kicked (its "if it was
    kicked" line went off 444 times); the two ways add up to the casts."""
    card = testkit.test_card("Ghitu Amplifier")
    shares = sorted(_way_casts(card, COUNTED))
    assert 0.42 <= shares[0] <= 0.47 or 0.42 <= shares[1] <= 0.47
    assert sum(shares) == pytest.approx(sum(oc.of(card).casts), abs=0.01)


# invariant: a graveyard is counted nowhere, so the line stays the cap it was
def test_a_ceiling_only_brings_the_paid_share_down():
    """Vitu-Ghazi Inspector's line asks for evidence, and nobody counted what a
    graveyard holds: the share by our own reading stands (.27 of its kind's casts, more
    of its own, which come later), being smaller than the .418 logged."""
    card = testkit.test_card("Vitu-Ghazi Inspector")
    plain, paid = _way_casts(card, COUNTED)
    assert plain + paid == pytest.approx(sum(oc.of(card).casts), abs=0.002)
    assert 0.22 < paid < 0.35


def test_what_every_deck_has_to_pay_with_is_paid_as_counted():
    """Agatha's Champion was bargained .643 times a copy, and there is as much to
    bargain in the average deck as in its own (on .82 of its turns for .84): not the
    .57 by lands and by what is there."""
    plain, paid = _way_casts(testkit.test_card("Agatha's Champion"), COUNTED)
    assert paid == pytest.approx(0.643, abs=0.002)
    assert plain + paid == pytest.approx(0.755, abs=0.002)


# ── Several objects on one card ──────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Elusive Otter // Grove's Bounty", 0.77, 0.79),
        ("Sagu Wildling // Roost Seek", 0.80, 0.83),
    ],
)
def test_the_halves_share_out_the_first_casts(name, low, high):
    """A creature and its Adventure or Omen: their first casts add up to the file's on
    each own turn; the creature's from exile comes beside them, after its spell."""
    from mtg_utils._analysis.links import own_casts

    card = testkit.test_card(name)
    creature, spell = (half.arrival for half in own_casts.halves(card, COUNTED))
    first = [a + b for a, b in zip(creature.casts, spell.casts, strict=True)]
    assert low <= sum(first) <= high
    assert first[1:16] == pytest.approx(oc.of(card).casts, abs=1e-9)
    assert min(sum(creature.casts), sum(spell.casts)) > 0.1
    assert 0 < sum(creature.later) < sum(spell.casts)
    assert not spell.later


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # no arrivals in the file: its kind's, over the kind's mean spell, not over
        # the casts of a spell of this one's price
        ("Imodane's Recruiter // Train Troops", 0.72, 0.79),
        ("Rimrock Knight // Boulder Rush", 0.71, 0.78),
        # arrivals in the file: its own
        ("The Arkenstone // Seek the Heart", 0.70, 0.72),
        ("Virtue of Courage // Embereth Blaze", 0.30, 0.32),
    ],
)
def test_the_permanent_follows_its_spell_as_often_as_it_arrives(name, low, high):
    from mtg_utils._analysis.links import own_casts

    creature, _spell = own_casts.halves(testkit.test_card(name), COUNTED)
    arrival = creature.arrival
    assert low <= sum(arrival.casts) + sum(arrival.later) <= high


def test_an_omens_creature_seldom_follows_its_spell():
    """Of an Adventure's spells most are followed by the creature; an Omen is shuffled
    away (CR 721.3), its creature is another draw's."""

    from mtg_utils._analysis.links import own_casts

    def follows(name):
        creature, spell = own_casts.halves(testkit.test_card(name), COUNTED)
        return sum(creature.arrival.later) / sum(spell.arrival.casts)

    assert follows("Elusive Otter // Grove's Bounty") > 0.4
    # counted where the deck holds one copy: .18 of the Omens were followed (G817)
    assert 0.15 < follows("Sagu Wildling // Roost Seek") < 0.22


def test_a_rooms_doors_come_out_of_one_cast():
    """Glassworks // Shattered Yard, cast .887 a seen copy: the casts of its two halves
    add up to that, and no door opens oftener."""
    card = testkit.test_card("Glassworks // Shattered Yard")
    pair = fc._door_views(card)
    shares = fc.door_first(card, *pair)
    boards = fc._own_doors(card, COUNTED, pair, shares)
    outright = [
        share * sum(on.arrival.casts) for share, on in zip(shares, boards, strict=True)
    ]
    assert 0.88 <= sum(outright) <= 0.90
    opened = [
        sum(_by_turn(read.card, read.board).values())
        for read in fc.reads(card, COUNTED)
    ]
    assert all(
        cast < opens <= 0.89 for cast, opens in zip(outright, opened, strict=True)
    )


# ── Face down ────────────────────────────────────────────────────────────────


def _castings(name):
    card = testkit.test_card(name)
    return card, *(b.arrival.casts for b in fd.castings(card, COUNTED))


def test_face_up_and_face_down_share_out_the_casts():
    """Abzan Guide ({3}{W}{B}{G}, morph): .854 a seen copy, face down or up. Under six
    lands it can only be the 2/2; later either."""
    card, up, down = _castings("Abzan Guide")
    both = [a + b for a, b in zip(up, down, strict=True)]
    assert 0.84 <= sum(both) <= 0.87
    assert both[1:16] == pytest.approx(oc.of(card).casts, abs=1e-9)
    assert 0.45 <= sum(down) <= 0.60
    assert sum(up[:5]) < 0.05 < sum(down[:5])


def test_a_card_seldom_cast_early_is_cast_face_down():
    """Dog Walker, a two-drop with disguise: on own turn 2 cast a sixth as often as
    another two-drop, so its later casts are mostly the 2/2."""
    _card, up, down = _castings("Dog Walker")
    assert 0.10 <= sum(up) <= 0.20
    assert 0.70 <= sum(down) <= 0.80


def test_no_more_are_turned_up_than_were_cast_face_down():
    """Watcher of the Roost was turned face up .61 a seen copy: as many at least were
    cast face down, though its two castings cost the same."""
    card, _up, down = _castings("Watcher of the Roost")
    turned = fd._counted_turnings(card, COUNTED)
    assert 0.59 <= sum(turned.values()) <= 0.63
    for turn in range(16):
        assert (
            sum(n for t, n in turned.items() if t <= turn)
            <= sum(down[: turn + 1]) + 1e-9
        )


def test_what_a_turning_up_does_comes_as_often_as_it_was_turned():
    """Unyielding Gatekeeper, "when this creature is turned face up, exile another target
    nonland permanent": turned up .518 a copy in the logs, an opponent's creature there
    on .915 of those turns: .474 gone. Its kind's cards, all turned up, .80. The 2/2 it
    hands over falls by the same share and by the turns it comes later."""
    card = testkit.test_card("Unyielding Gatekeeper")
    assert _figure(card, ("removal", "theirs")) == pytest.approx(0.474, abs=0.01)
    given = "bodies made (no token)", "theirs"
    kind = _figures("Unyielding Gatekeeper", LIMITED)
    was = next(v for (_f, part, _n), v in kind.items() if part == "theirs" and v < 0)
    assert 0.35 < _figure(card, given) / was < 0.518 / 0.873


def test_the_body_of_both_castings_adds():
    """The two castings share out one count, so the body is both together: no longer
    the better one alone."""
    card = testkit.test_card("Abzan Guide")
    got, kind = fd.presence(card, COUNTED), fd.presence(card, LIMITED)
    assert got.value == pytest.approx(sum(got.castings.values()))
    assert kind.value == pytest.approx(max(kind.castings.values()))
    assert 0.9 <= got.value / kind.value <= 1.1


def test_a_printed_line_waits_for_the_turning_up():
    """Of Abzan Guide's casts a third are face up and the rest turned up later, some of
    them never: its lifelink's body has its text on .65 a seen copy."""
    card = testkit.test_card("Abzan Guide")
    [(way, on)] = ways.card_ways(card, COUNTED)
    assert 0.64 <= sum(_by_turn(way, on).values()) <= 0.67


# ── Cast twice ───────────────────────────────────────────────────────────────


def test_a_warped_copy_stays_only_once_it_is_cast_again():
    """Starbreach Whale (five mana, warp {1}{U}): .55 of its .86 casts a seen copy are
    warped, gone as the turn ends, and .39 come back from exile: it stays .70 times.
    On own turn 2 it is cast .16 times, all of them warped."""
    from mtg_utils._analysis.links import own_casts

    card = testkit.test_card("Starbreach Whale")
    [(way, on)] = ways.card_ways(card, COUNTED)
    casts, stays = on.arrival.casts, own_casts.for_its_stay(way, on).arrival.casts
    assert 0.14 <= casts[2] <= 0.18
    assert sum(stays[:4]) < 0.03
    assert 0.83 <= sum(casts) <= 0.88
    assert 0.67 <= sum(stays) <= 0.73
    # as its later turns show: more stays than casts there, for the copies come back
    assert sum(stays[7:]) > sum(casts[7:])
    assert an.presence(way, on).value == pytest.approx(
        bp.presence(way, own_casts.for_its_stay(way, on)).value
    )
    assert an.presence(way, on).value < bp.presence(way, on).value


# invariant: the code held this already; no test did (mutation 7 of the review)
def test_a_warped_cast_of_a_card_of_few_copies_begins_no_stay():
    """Bygone Colossus: 2,064 copies, too few for a curve of its own, and of its .58
    casts a seen copy .41 are warped and .10 come back from exile: it stays
    .58 - .41 + .10 = .27 times, not the .58 it is cast from the hand."""
    from mtg_utils._analysis.links import own_casts, own_counts

    card = testkit.test_card("Bygone Colossus")
    own = own_counts.of(card)
    assert own.warped
    assert not own.by_turn
    [(way, on)] = ways.card_ways(card, COUNTED)
    casts, stays = on.arrival.casts, own_casts.for_its_stay(way, on).arrival.casts
    assert 0.55 <= sum(casts) <= 0.60
    assert 0.25 <= sum(stays) <= 0.30
    assert an.presence(way, on).value == pytest.approx(
        bp.presence(way, own_casts.for_its_stay(way, on)).value
    )
    assert an.presence(way, on).value < 0.7 * bp.presence(way, on).value


def test_a_warp_card_whose_warped_casts_nobody_told_stays_from_its_printed_mana_on():
    """Timeline Culler (two mana, warp {B} and 2 life) is warped from the graveyard too,
    so the logs cannot tell which cast lasts: a cast before its printed mana is there is
    a warped one, and the stay begins on turn 2."""
    from mtg_utils._analysis.links import own_casts, own_counts

    card = testkit.test_card("Timeline Culler")
    assert own_counts.of(card).again
    assert own_counts.of(card).warped == ()
    [(way, on)] = ways.card_ways(card, COUNTED)
    casts, stays = on.arrival.casts, own_casts.for_its_stay(way, on).arrival.casts
    assert casts[1] > 0
    assert stays[1] == 0
    assert casts[2] < stays[2] <= sum(casts[:3])
    assert stays[3:] == casts[3:]


# ── Lands ────────────────────────────────────────────────────────────────────


def _read_on(name, board):
    card = testkit.test_card(name)
    [(way, on)] = ways.card_ways(card, board)
    return way, on


def test_a_lands_plays_are_its_casts():
    """Scoured Barrens, played .94 a seen copy where a permanent of no mana is cast
    .80: what it does as it enters, gaining 1 life, comes as often (at the share of
    any ability that comes about, .95)."""
    from mtg_utils._analysis.links import own_casts

    way, on = _read_on("Scoured Barrens", COUNTED)
    assert dict(own_casts.plays(way, on)) == pytest.approx(
        {t: n for t, n in _of_the_file(way).items() if n}
    )
    [link] = li.card_life_links(way)
    kind = li.link_moved(link, *_read_on("Scoured Barrens", LIMITED)).yours
    assert 0.74 <= kind <= 0.77
    assert 0.88 <= li.link_moved(link, way, on).yours <= 0.91


def test_a_tapped_land_costs_what_its_own_turns_cost():
    """Evolving Wilds: each own turn's plays times the share of tapped drops whose mana
    had a use there. A third of its copies come on turn 1, where a land tapped costs
    little."""
    way, on = _read_on("Evolving Wilds", COUNTED)
    tapped = [k for k in mi.card_mana_links(way) if k.kind == mi.TAPPED_ENTRY]
    by_hand = sum(
        n * mi.tapped_price_on(t, "as_played") for t, n in _of_the_file(way).items()
    )
    assert 0.25 <= by_hand <= 0.29
    assert mi.tapped_entries_price(tapped, way, on) == pytest.approx(-by_hand)


@pytest.mark.parametrize("name", ["Den of the Bugbear", "Shire Terrace"])
def test_a_price_counted_a_drop_is_paid_as_often_as_the_land_is_played(name):
    """A land tapped under a condition and one cracked for another carry the turns of
    their kind's drops in their price: the own plays say how many drops there are."""
    way, on = _read_on(name, COUNTED)
    tapped = [k for k in mi.card_mana_links(way) if k.kind == mi.TAPPED_ENTRY]
    drop = mi.tapped_entries_price(tapped, *_read_on(name, LIMITED))
    played = sum(oc.of(way).casts)
    assert 0.8 < played < 1
    assert mi.tapped_entries_price(tapped, way, on) == pytest.approx(played * drop)


def test_a_land_paid_for_as_it_enters_is_played_from_turn_two_on():
    """Command Bridge asks a permanent tapped as it enters: its price on its own plays,
    none on turn 1."""
    way, on = _read_on("Command Bridge", COUNTED)
    tapped = [k for k in mi.card_mana_links(way) if k.kind == mi.TAPPED_ENTRY]
    drop = mi.tapped_entries_price(tapped, *_read_on("Command Bridge", LIMITED))
    price = mi.tapped_entries_price(tapped, way, on)
    assert 0.75 * drop > price > sum(oc.of(way).casts) * drop


def test_the_life_a_land_asks_is_paid_on_its_own_plays():
    """Watery Grave: 2 life on .215 of its .77 plays a seen copy, as lands that ask 2
    were counted to be paid for (``data/land_life.json``): .33."""
    way, on = _read_on("Watery Grave", COUNTED)
    [link] = li.card_life_links(way)
    by_hand = 0.215 * sum(_of_the_file(way).values())
    assert li.link_moved(link, way, on).yours == pytest.approx(-2 * by_hand, abs=0.01)
    assert 0.28 <= 2 * by_hand <= 0.42


def test_the_land_a_land_takes_goes_on_the_turn_it_is_played():
    """Arid Archway returns a land as it enters: the mana of a land from the next turn
    on, by its own plays, no longer all of it from turn 1."""
    way, on = _read_on("Arid Archway", COUNTED)
    before = mi.land_losses(*_read_on("Arid Archway", LIMITED))
    assert 0.4 * before < mi.land_losses(way, on) < 0.7 * before


def test_a_spell_with_a_land_behind_is_cast_as_counted_and_its_land_left_alone():
    """Akoum Warrior // Akoum Teeth: the file holds the creature's casts, .27 a seen
    copy, and no play of the land: the land's price stands."""
    from mtg_utils._analysis.links import own_casts

    way, on = _read_on("Akoum Warrior // Akoum Teeth", COUNTED)
    assert 0.25 <= sum(_by_turn(way, on).values()) <= 0.29
    assert own_casts.plays(way, on) is None


# ── What a cast is worth, counted on other cards ─────────────────────────────


@pytest.mark.parametrize(
    ("name", "low", "high"), [("Defiant Strike", 1.08, 1.14), ("Bulk Up", 0.87, 0.93)]
)
def test_a_trick_is_worth_its_own_casts_over_the_casts_of_the_measured_ones(
    name, low, high
):
    """A trick's kills are counted a seen copy of the row's tricks, .71 to .76 of them
    cast: a counted trick's are a cast's, times its own casts (Defiant Strike, which
    draws a card, .85; Bulk Up .64)."""
    way, on = _read_on(name, COUNTED)
    [link] = [k for k in ti.card_boost_links(way) if ti.link_trick(k, way, on).kills]
    got = ti.link_trick(link, way, on)
    row = ti.trick_inputs()["rows"][got.row]
    own = sum(oc.of(way).casts)
    assert low <= own / row["cast_share"] <= high
    assert got.kills == pytest.approx(row["kills"] / row["cast_share"] * own)
    before = ti.link_trick(link, *_read_on(name, LIMITED))
    assert before.kills == pytest.approx(row["kills"])


def test_a_save_is_worth_its_own_casts_over_the_casts_of_the_measured_ones():
    """Snakeskin Veil, cast .694 a seen copy where the saves counted were cast .686: a
    creature kept 1.01 times as often as a seen copy of those."""
    card = testkit.test_card("Snakeskin Veil")
    way, on = _read_on("Snakeskin Veil", COUNTED)
    [link] = pr.card_protection_links(way)
    got, before = si.link_save(link, way, on), si.link_save(link, card, LIMITED)
    share = si.save_inputs()["cells"][got.cell]["cast_per_seen"]
    assert got.kept / before.kept == pytest.approx(sum(oc.of(card).casts) / share)
    assert 0.98 <= got.kept / before.kept <= 1.04


def test_an_ambush_is_worth_its_own_casts_over_those_of_the_rows_cards():
    """The rows were counted on flash cards, which are cast less often than the other
    cards of their mana value: a card's own casts are over theirs."""
    card = testkit.test_card("Brineborn Cutthroat")
    way, on = _read_on("Brineborn Cutthroat", COUNTED)
    row = ai.ambush_inputs()["rows"]["MAIN|small"]
    assert 0.70 <= row["own_casts"] <= 0.78
    ratio, _inputs = ai._on_board(way, on, row)
    assert ratio == pytest.approx(sum(oc.of(card).casts) / row["own_casts"])
    kind = sum(_casts(card, LIMITED).values())
    assert row["own_casts"] < kind - 0.05
    assert ai._on_board(card, LIMITED, row)[0] == pytest.approx(1)


# ── A save, a phasing and a counter, a cast at a time ────────────────────────


@pytest.mark.parametrize(
    ("name", "figure", "low", "high"),
    [
        # .656 casts: the row "a lasting boost, aimed answers" keeps .0611 on its .692
        # casts a copy, .0883 a cast: .058
        ("Slip Out the Back", ("protection", KEPT), 0.055, 0.061),
        # .602 casts on turn 8.4: .0985 pay the white kicker, .026 have the mana of two,
        # whose colours are both there on .587 of those (the basic land types of its
        # set): .0153; a second creature to save on about .85 of them, at the .95
        # delivered: .106
        ("Temporal Firestorm", ("protection", KEPT), 0.1015, 0.1115),
        # .721 casts: "a lasting boost, destruction" keeps .0429 on .680, .0631 a cast.
        # Each logged cast gave its creature up: .0455, and no .92 of it
        ("Duty Beyond Death", ("protection", KEPT), 0.043, 0.048),
        # .615 casts: "a keyword alone, aimed answers" keeps .0349 on .330 counted casts
        # (half of its copies are a two-faced card's, whose casts were not counted),
        # .106 a cast: .065. By the moments its own casts fell on .112 a cast: .069
        ("Fleeting Reflection", ("protection", KEPT), 0.062, 0.069),
        # .864 casts for its kind's .840, whose uses are worth .950 points: .98
        ("Blink Dog", ("protection", "yours"), 0.95, 1.01),
        # .739 casts, .571 creatures a cast (.368 black for good, .203 for a round): .422
        ("Divine Smite", ("removal", "theirs"), 0.40, 0.44),
        # .812 casts: the counter 1.91 points on turn 3, 1.94 to 1.69 on turns 4 to 6,
        # 1.06 by turn 12: 1.33; and one use of vigilance, .12 a cast: 1.43
        ("Dig Site Inventory", ("boosts", "yours"), 1.40, 1.47),
    ],
)
def test_what_one_cast_brings_comes_as_often_as_the_card_was_cast(
    name, figure, low, high
):
    assert low < _figure(testkit.test_card(name), figure) < high


# ── Counterspells ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "casts", "stopped"),
    [("Disdainful Stroke", 0.541, 0.455), ("Negate", 0.544, 0.458)],
)
def test_a_narrow_counter_is_cast_at_a_spell_it_takes(name, casts, stopped):
    """Read from a plain counter's casts times the share of spells it takes, it stopped
    .18 and .22; its own casts hold that choice, and a plain counter's cast stops .85."""
    got = ct.spells_stopped(*_read_on(name, COUNTED))
    assert sum(oc.of(testkit.test_card(name)).casts) == pytest.approx(casts, abs=0.002)
    assert got.casts_opp + got.casts_own == pytest.approx(casts, abs=0.002)
    assert got.measured.value + got.inferred.value == pytest.approx(stopped, abs=0.01)


def test_a_counter_on_its_groups_curve_stops_as_often_as_it_is_cast():
    """Bar the Gate: its group's counters are cast .665 a seen copy and stop .57; cast
    .629, it stops .54. One with a curve of its own reads it on both boards."""

    def stopped(name, board):
        return ct.spells_stopped(*_read_on(name, board)).measured.value

    now, before = (stopped("Bar the Gate", board) for board in (COUNTED, LIMITED))
    assert now / before == pytest.approx(0.629 / 0.665, abs=0.01)
    assert stopped("Essence Scatter", COUNTED) == stopped("Essence Scatter", LIMITED)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .394 casts a copy, a card each, drawn where the spell can't be countered too
        ("Hindering Light", 0.36, 0.40),
        # .535 casts, three Clues each, two in three of them cracked
        ("Confirm Suspicions", 1.02, 1.15),
    ],
)
def test_what_a_counterspell_brings_besides_comes_with_every_logged_cast(
    name, low, high
):
    """Each of its casts had a spell to counter (CR 601.2c): the count holds that, and
    neither the ladder's half nor the counter number's share is taken off it again."""
    assert low < _figure(testkit.test_card(name), ("card draw", "yours")) < high


# ── A draw that ends the game ────────────────────────────────────────────────


def test_an_x_that_ends_the_game_draws_its_caster_nothing():
    """Mathemagics, "target player draws 2 to the X cards": 448 of the 489 counted casts
    with an X of four or more were the game's last turn, aimed at an opponent whose
    library held fewer (CR 104.3c). By hand on its own .400 casts: 5.3 cards on turn
    8, 3.2 on turn 14, 1.96 in all; 2.54 with every X. Uncounted on Brawl."""
    card = testkit.test_card("Mathemagics")
    assert _figure(card, ("card draw", "yours")) == pytest.approx(1.96, abs=0.03)
    late = {
        board.name: hm.levels_of(hm.TWO_TO_X, card, board, 14, out=False, itself=False)
        for board in (COUNTED, BRAWL)
    }
    assert {n for n, share in late["limited"] if share} == {0, 8}
    assert max(n for n, share in late["brawl"] if share) > 8
    read = vr.card_readout(card, COUNTED).families
    words = next(g.words for x in read if x.family == "card draw" for g in x.figures)
    assert [w.split(" (")[0] for w in words] == ["HIGH", "LOW"]


# ── A count, or a share of one by a rule ─────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "stated"),
    [
        ("Howler's Heavy", False),
        ("Tolarian Terror", False),  # its cut moves no turn any more
        ("Drill Too Deep", False),
        ("Elusive Otter // Grove's Bounty", True),
        ("Abzan Guide", True),
    ],
)
# invariant: what is stated did not move; `is_read` of a plain count did
def test_a_share_of_the_count_is_stated_and_the_count_is_not(name, stated):
    arrival = ways.as_cast(testkit.test_card(name), COUNTED).arrival
    assert ways.is_stated(arrival) is stated


@pytest.mark.parametrize(
    ("name", "figure", "low", "high"),
    [
        ("Ice Magic", ("removal", "theirs"), 0.44, 0.49),
        ("Collective Resistance", ("removal", "theirs: artifact"), 0.19, 0.22),
        ("Nocturnal Hunger", ("effect events", "GiftDelivery: theirs"), 0.23, 0.27),
    ],
)
def test_a_counted_card_of_several_priced_ways_is_shared_out_over_them(
    name, figure, low, high
):
    """The counted casts are of the card: they are shared out over its modes and its
    gift, as any board's casts are."""
    assert low <= _figure(testkit.test_card(name), figure) <= high


# invariant: the paragraph was split so before; no test held it
def test_an_entering_is_counted_no_oftener_than_the_face_up_casts():
    """Ponyback Brigade's one paragraph holds "enters" and "is turned face up": the
    entering's part is no more than the casts face up (CR 708.8), turn by turn."""
    card = testkit.test_card("Ponyback Brigade")
    up, _down = fd.by_casting(card, COUNTED)
    enters = oc.use(card, f"{card['name']}|0").uses
    assert all(n <= cast + 1e-9 for n, cast in zip(enters, up[1:], strict=False))
    assert 0 < sum(enters) <= sum(up) < sum(oc.of(card).casts) - 0.1


# ── What the readout says ────────────────────────────────────────────────────


def test_the_readout_names_the_count_beside_the_kind():
    said = vr.casts_said(testkit.test_card("Howler's Heavy"), COUNTED)
    assert said == "counted: 0.19 a copy, 72,888 copies, DFT (its kind: 0.80)"
    few = vr.casts_said(testkit.test_card("Drill Too Deep"), COUNTED)
    assert ", on its kind's turns (its kind: 0.7" in few
    later = vr.casts_said(testkit.test_card("Loan Shark"), COUNTED)
    assert ", the hand, or exile later (its kind: " in later


def test_the_readout_holds_it_only_where_the_counts_are_read():
    card = testkit.test_card("Howler's Heavy")
    held = vr.readout_json(vr.card_readout(card, COUNTED))
    assert held["casts"].startswith("counted: 0.19 a copy")
    assert "casts" not in vr.readout_json(vr.card_readout(card, LIMITED))


# ── No other board, and no answer kept from one ──────────────────────────────

#: One card of each shape that reads its casts in a way of its own.
SHAPES = (
    "Howler's Heavy",
    "Tolarian Terror",
    "Ghitu Amplifier",
    "Elusive Otter // Grove's Bounty",
    "Sagu Wildling // Roost Seek",
    "Glassworks // Shattered Yard",
    "Abzan Guide",
    "Dog Walker",
    "Starbreach Whale",
    "Scoured Barrens",
    "Command Bridge",
    "Arid Archway",
    "Watery Grave",
    "Defiant Strike",
    "Snakeskin Veil",
    "Brineborn Cutthroat",
    "Disdainful Stroke",
)


def _figures(name, board):
    card = testkit.test_card(name)
    return {
        (family.name, figure.part, n): figure.value
        for family in (*fm.FAMILIES, *fm.CARD_FAMILIES)
        if family.read is not None
        for n, figure in enumerate(fm.figures_of(family, card, board, None))
    }


# invariant: the counts are read on the one board that has them
def test_the_own_casts_reach_no_other_board(monkeypatch):
    """With the file and with none, Brawl, Commander and limited with the counts off
    read the same to the last place."""
    boards = (LIMITED, BRAWL, im.COMMANDER)
    held = {(n, b.name): _figures(n, b) for n in SHAPES for b in boards}
    empty = {"meta": oc.table()["meta"], "cards": {}}
    monkeypatch.setattr(oc, "table", lambda: empty)
    assert {(n, b.name): _figures(n, b) for n in SHAPES for b in boards} == held


@pytest.mark.parametrize("name", SHAPES)
def test_each_board_keeps_its_own_answers(name):
    """Asked in turn, in either order, each board answers as it does alone; and the
    counted one answers otherwise."""
    apart = _figures(name, LIMITED), _figures(name, COUNTED)
    again = [_figures(name, board) for board in (COUNTED, LIMITED, COUNTED)]
    assert again == [apart[1], apart[0], apart[1]]
    assert apart[0] != apart[1]


# invariant: The Gold Saucer stands where Collector's Vault, now read, stood
def test_a_lander_made_too_late_for_its_price_is_read_at_nothing():
    """Seedship Agrarian's first Lander comes on own turn 4 but for two copies in a
    thousand, too late for a land to give back the {2}: next to nothing by its number,
    not unread; half a Treasure for {2} (The Gold Saucer) never gives back its price."""
    got = vr.card_readout(testkit.test_card("Seedship Agrarian"), COUNTED)
    assert got.not_read == ()
    (mana,) = (family for family in got.families if family.family == "mana")
    (used,) = (one.value for one in mana.figures if one.part == "had a use")
    assert 0 <= used < 0.001
    got = vr.card_readout(testkit.test_card("The Gold Saucer"), COUNTED)
    assert got.not_read == ()
    (mana,) = (family for family in got.families if family.family == "mana")
    assert mu.ABOVE_ITS_PRICE in mana.left


@pytest.mark.parametrize(
    ("name", "figure", "low", "high"),
    [
        # "when turned face up", on the copies turned up alone (CR 702.37e)
        ("Ruthless Ripper", ("life", "theirs"), 0.6, 0.7),
        ("Alley Assailant", ("life", "yours"), 0.57, 0.67),
        # .966 counters, turned up at 1.4 points each (turn 8)
        ("Greenbelt Radical", ("boosts", "yours"), 1.27, 1.41),
        # "when this creature enters", on the face-up casts alone (CR 708.8)
        ("Nightdrinker Moroii", ("life", "yours"), -1.13, -0.93),
        # both, each on its own copies, at the one paragraph's own count (.514 x 3)
        ("Ponyback Brigade", ("tokens", "yours"), 1.45, 1.63),
        ("Gadget Technician", ("tokens", "yours"), 0.68, 0.78),
    ],
)
def test_a_line_of_one_casting_is_read_on_that_castings_copies(name, figure, low, high):
    assert low <= _figure(testkit.test_card(name), figure) <= high
