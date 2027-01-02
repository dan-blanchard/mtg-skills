"""Lines of often played cards nobody answered for (ADR-0070's amendment "the most
played lines nobody answered for"): real cards through each number's public entry, the
coverage row and the learned lines. Hand figures: the share of seen copies cast (the
card's own row of ``data/arrival.json``) times what the test says. A test that asks
:func:`_printed` reads the board a sheet prints, with the cards' own counts."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import face_down as fd
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import how_many as hm
from mtg_utils._analysis.links import noncreature_impact as nc
from mtg_utils._analysis.links import (
    opened,
    own_casts,
    own_counts,
    paid,
    takes_impact,
)
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BOARDS as COUNTED_BOARDS
from mtg_utils._analysis.links.impact import BY_KIND as BOARDS
from mtg_utils._analysis.links.impact import printed_value
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.mill import card_mill_links
from mtg_utils._analysis.links.prices import prices
from mtg_utils._analysis.links.takes import card_take_links
from mtg_utils._analysis.links.token_bodies import card_token_body_links
from mtg_utils._analysis.links.token_counts import bodies_on
from mtg_utils._analysis.links.trick_impact import tricks
from mtg_utils._analysis.links.ways import card_casts
from mtg_utils._card_ir.crosswalk.reads import filter_predicates
from mtg_utils._card_ir.paid_costs import way_id
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]
COUNTED = COUNTED_BOARDS["limited"]


def _silent(name: str) -> set[str]:
    """The effects of the card's lines nobody answers for."""
    lines = ac.classify(fm.card_row(test_card(name), LIMITED))
    return {effect for line in lines for effect in line.silent}


def _printed(name: str, family: str, part: str) -> float:
    """The figure a card's sheet prints: limited's board with the cards' own counts."""
    sheet = vr.card_readout(test_card(name), COUNTED)
    (read,) = [one for one in sheet.families if one.family == family]
    return sum(fig.value for fig in read.figures if fig.part == part)


def _learned(name: str) -> dict[str, float]:
    return {line.kind: line.amount for line in learned_lines(test_card(name), LIMITED)}


# ── the Equipment on the creature a removal names ────────────────────────────────
def test_the_equipment_on_the_creature_goes_with_it():
    """FIN's log: an opponent has an Equipment at 45 in a hundred casts of Light of
    Judgment and loses it at 23, .70 casts a copy: .16. FDN's, at Fiery Annihilation's:
    7 and 5, .83 casts: .04."""
    part = "theirs: artifact"
    assert 0.13 < _printed("Light of Judgment", "removal", part) < 0.19
    assert 0.03 < _printed("Fiery Annihilation", "removal", part) < 0.05
    got = nc.permanents_removed(test_card("Light of Judgment"), LIMITED)
    assert nc.RIDES_ALONG in got.theirs.words
    assert nc.TIMED_FLOOR not in got.theirs.words
    assert not _silent("Light of Judgment")


def test_an_equipment_counted_in_no_set_of_the_card_has_a_word():
    """Turn to Slag ("destroy all Equipment attached to that creature") is in none of
    the counted sets, and Commander's decks are not Final Fantasy's."""
    slag = nc.permanents_removed(test_card("Turn to Slag"), COUNTED)
    assert slag.theirs.kinds.total == 0
    assert nc.ALONG_ELSEWHERE in {word for word, _verb in slag.left}
    table = COUNTED_BOARDS["commander"]
    light = nc.permanents_removed(test_card("Light of Judgment"), table)
    assert light.theirs.kinds.total == 0
    assert nc.ALONG_ELSEWHERE in light.theirs.words


# ── any number of your lands tapped for what follows ─────────────────────────────
def test_a_card_for_each_gate_tapped_counts_the_gates():
    """The decks that play Gates have .93 of them at the end of turn 5 and 1.09 at the
    end of turn 6 (``data/kinds_of_land.json``): one card a cast."""
    summit = test_card("Guild Summit")
    counted = [lk for lk in di.card_draw_links(summit) if lk.amount_kind == "counted"]
    assert [lk.amount_at for lk in counted] == [("yours:Subtype:Gate", 1)]
    got = di.cards_gained(summit, LIMITED)
    assert 0.8 < got < 1.25
    # the Gates it taps are lands: no creature of yours is the price
    assert "SetTapState/Tap" not in _learned("Guild Summit")
    assert not _silent("Guild Summit")


# ── a creature of yours exiled and cast again ────────────────────────────────────
def test_your_creature_cast_again_from_exile_is_an_event():
    """DSK's log: a blocked creature of the player's is offered 1.55 times a copy of
    Norin seen and cast again on that turn after .27 of them: .43. Its mark says that
    other cards set the line off, and what was seen done is a count of its own."""
    part = "CastFromZone: yours"
    norin = "Norin, Swift Survivalist"
    assert 0.35 < _printed(norin, "effect events", part) < 0.45
    use = own_counts.use(test_card(norin), f"{norin}|0")
    assert (use.mark, use.set_off) == (own_counts.OWN, own_counts.PRINTED_ONLY)
    assert use.holds
    assert not _silent(norin)


# ── the event a replacement lets happen ──────────────────────────────────────────
def test_the_event_a_replacement_replaces_is_no_gain_of_its_line():
    """ "Instead you draw a card, then that creature connives": the card is the gain."""
    leader = test_card("Leader, Super-Genius")
    draws = next(f for f in fm.FAMILIES if f.name == "draw")
    words = {
        (link.verb, link.delivery): got["why"]
        for link, got in fm.link_rows(draws, leader, LIMITED)
    }
    assert words["Connive", "replacement"] == di.AS_IT_WOULD_HAVE
    assert not words["Draw", "replacement"]
    assert not _silent("Leader, Super-Genius")


def test_a_replacement_of_what_the_card_does_comes_as_often_as_that_line():
    """Every connive of Leader's own second line (2.06 a copy in MSH's log) draws one
    card more, .95 of them delivered, beside the connive's own look at a card (.49);
    Twists and Turns explores as it enters, .92 a copy, and scries 1 before."""
    draws = next(f for f in fm.FAMILIES if f.name == "draw")

    def more(name: str, verb: str, board) -> float:
        rows = fm.link_rows(draws, test_card(name), board)
        return next(
            got["value"]
            for link, got in rows
            if link.verb == verb and link.delivery == "replacement"
        )

    assert 1.9 < more("Leader, Super-Genius", "Draw", COUNTED) < 2.2
    assert 1.6 < more("Leader, Super-Genius", "Draw", LIMITED) < 2.2
    assert 2.2 < _printed("Leader, Super-Genius", "card draw", "yours") < 2.7
    assert 0.20 < more("Twists and Turns", "Scry", COUNTED) < 0.23


def test_a_card_drawn_in_place_of_a_draw_is_no_draw_of_the_cards_own():
    """ "If you would draw one or more cards, you draw that many cards plus one instead"
    waits for each turn's draw, not for the card's one as it enters."""
    riddler = test_card("Quantum Riddler")
    enters, instead = di.card_draw_links(riddler)
    assert (enters.verb, instead.replaces) == ("Draw", "Draw")
    assert di._makes_what_it_replaces(instead, riddler) == []
    leader = test_card("Leader, Super-Genius")
    (instead,) = [
        link
        for link in di.card_draw_links(leader)
        if link.verb == "Draw" and link.delivery == "replacement"
    ]
    assert [one.verb for one in di._makes_what_it_replaces(instead, leader)] == [
        "Connive"
    ]


# ── the second time a trigger resolves in a turn ─────────────────────────────────
def test_a_second_time_this_turn_is_the_counted_share_of_its_uses():
    """The creatures of yours that enter a turn past its first (``turn_counts.json``):
    a fifth to a third of them, of two to three a game."""
    assert 0.4 < _learned("Elrond, Lord of Rivendell")["RingTemptsYou"] < 0.6
    assert not _silent("Elrond, Lord of Rivendell")


# ── one more counter, by a trigger handed out ────────────────────────────────────
def test_a_handed_trigger_that_adds_a_counter_is_the_replacements_kind():
    assert _learned("Cursed Wombat")["replacement:AddCounter"] > 0
    assert not _silent("Cursed Wombat")
    # a counter put for another event is no one more counter
    assert not any(lk.one_more for lk in card_boost_links(test_card("Security Bypass")))


@pytest.mark.parametrize("name", ["Izzet Generatorium", "Aether Refinery"])
def test_more_energy_is_learned_beside_energy_and_no_counter_on_a_permanent(name):
    """{E} is a counter of a player (CR 107.14): one shared read tells it from the
    counters a player puts on permanents (Hardened Scales)."""
    assert "replacement:AddCounter" not in _learned(name)
    assert _learned(name)["counters-you-get-more"] > 0
    assert ac.LEARNED["counters-you-get-more"].group == "spend"
    assert "counters-you-get-more" not in _learned("Hardened Scales")


def test_a_line_each_for_what_is_put_on_yours_and_for_what_you_get():
    both = _learned("Winding Constrictor")
    assert both["replacement:AddCounter"] == both["counters-you-get-more"] > 0


# ── counters its own ability takes off at a price ────────────────────────────────
def test_a_creature_that_pays_with_its_counters_grows_and_pays():
    """Experiment One evolves as Cloudfin Raptor does, saves itself by two counters, and
    pays no more for it than the save brings."""
    one = test_card("Experiment One")
    (grown,) = [
        got["value"]
        for link, got in fm.link_rows(fm.by_name("boost"), one, LIMITED)
        if link.verb == "PutCounter"
    ]
    assert 1.0 < grown < 3.5
    ((_link, save),) = fm.link_rows(fm.by_name("protection"), one, LIMITED)
    saved = save["value"]
    (price,) = prices(one, LIMITED)
    assert price.count == 2
    assert 0 < -price.value <= saved * 1.001
    assert not _silent("Experiment One")
    # an effect that takes them off is no price: Undergrowth Champion stays unread
    assert bi.SPENT in bi.boosted(test_card("Undergrowth Champion"), LIMITED).words


# ── cleave ───────────────────────────────────────────────────────────────────────
def test_cleave_is_a_second_way_to_cast():
    """{1}{W} for an attacking creature, {5}{W} for any: more than the first alone (.55),
    never the two together (CR 702.148a)."""
    card = test_card("Fierce Retribution")
    plain, cleaved = card_casts(card)
    assert (plain.extra.mana, cleaved.extra.mana) == (0, 4)
    asked = [
        filter_predicates(tree.units[0].effects[0].node.target)
        for cast in (plain, cleaved)
        for tree in trees_for(
            {**card, "oracle_id": way_id(card["oracle_id"], cast.way)}
        )
    ]
    assert ["Attacking" in one for one in asked] == [True, False]
    row = fm.card_row(card, LIMITED)
    theirs = next(lk for lk in row["units"][0]["links"] if lk["side"] == "theirs")
    assert 0.56 < theirs["value"] < 0.75
    # the keyword's own line is that second cast's, and no line of the card is open
    assert {line.cls for line in ac.classify(row)} == {"A", "N"}


# ── a creature held while a Saga stays ───────────────────────────────────────────
def test_a_saga_holds_what_it_took_until_its_last_chapter():
    """Three chapters: the ends of two own turns, a part of what a creature taken for
    good brings (CR 715.4). Two creatures of six mana together: .63 and the half of it
    again that finds a second one small enough."""
    war = test_card("The Super Hero Civil War")
    (link,) = card_take_links(war)
    share = takes_impact.held_share(war, link, LIMITED, 5)
    assert 0.2 < share < 0.6
    got = takes_impact.creatures_taken(war, LIMITED)
    assert 0.75 < got.events < 1.05
    assert got.gone > 0


# ── a hone counter ───────────────────────────────────────────────────────────────
# invariant: the range was mended, no number moved: the base's code gives it too
def test_a_hone_counter_raises_the_creature_its_equipment_is_on():
    """+1/+0 for each Equipment (CR 122.1j), as often as HOB's log has the line (2.07 a
    copy), by the Equipment HOB's average deck has out on those turns: .1 on turn 2, .36
    on turn 5, .47 on turn 7. .75 counters, a point of power each and no toughness: the
    measured step is .9 on turn 5, .7 on turn 7, more on a flier: some .8 of a point."""
    dwalin = test_card("Dwalin, Weaponmaster")
    (link,) = card_boost_links(dwalin)
    assert (link.power, link.toughness, link.asks) == (1, 0, None)
    assert link.counts == f"{hm.PERMANENT}Subtype:Equipment"
    assert 0.6 < _printed("Dwalin, Weaponmaster", "boosts", "counters placed") < 0.95
    assert 0.45 < _printed("Dwalin, Weaponmaster", "boosts", "yours") < 0.85
    assert not _silent("Dwalin, Weaponmaster")


def test_how_many_equipment_there_are_is_the_own_sets_count():
    """The average deck of FIN has .57 Equipment out at the end of turn 6, HOB's .42, all
    sets' .30; a set nobody counted reads all sets'."""

    def mean(sets: tuple[tuple[str, float], ...]) -> float:
        board = replace(LIMITED, sets=sets)
        key = f"{hm.PERMANENT}Subtype:Equipment"
        return sum(n * p for n, p in hm.levels(key, board, 6, out=False, itself=False))

    assert 0.55 < mean((("FIN", 1.0),)) < 0.60
    assert 0.40 < mean((("HOB", 1.0),)) < 0.45
    assert 0.26 < mean(()) < 0.34
    assert mean((("MKM", 1.0),)) == pytest.approx(mean(()))


# ── the pile not taken ───────────────────────────────────────────────────────────
def test_the_pile_not_taken_goes_to_the_graveyard():
    """Five cards, the smaller pile taken: three milled, .6 of the copies cast at six
    mana."""
    curator = test_card("Curator of Destinies")
    (link,) = card_mill_links(curator)
    assert (link.count, link.keeps) == (5, 2)
    assert 1.6 < _learned("Curator of Destinies")["mill"] < 2.3
    assert not _silent("Curator of Destinies")


@pytest.mark.parametrize("name", ["Steam Augury", "Intrude on the Mind"])
def test_the_pile_an_opponent_leaves_goes_to_the_graveyard(name):
    """Five cards revealed, the smaller pile taken: three milled, on .7 of the copies
    seen. phase writes these as a reveal and a choice, no two piles."""
    (link,) = card_mill_links(test_card(name))
    assert (link.count, link.keeps) == (5, 2)
    assert 1.6 < _printed(name, "mill", "yours") < 2.4
    assert not _silent(name)


def test_the_card_of_two_not_taken_goes_to_the_graveyard():
    """ "Put one into your hand and the other into your graveyard": one card milled as
    it enters, on the .9 of a copy seen that does."""
    (link,) = card_mill_links(test_card("Codecracker Hound"))
    assert (link.count, link.keeps) == (2, 1)
    assert 0.7 < _printed("Codecracker Hound", "mill", "yours") < 1.0


def test_a_pile_of_x_cards_put_into_the_graveyard_keeps_its_word():
    epiphany = test_card("Epiphany at the Drownyard")
    assert card_mill_links(epiphany) == ()
    words = [one.word for one in opened.open_lines(epiphany).values()]
    assert words == [opened.PILE_REST]


# ── bloodrush ────────────────────────────────────────────────────────────────────
# invariant: on the plain board both read as before; its own count is the next test's
def test_a_creature_discarded_for_a_boost_is_the_trick_an_instant_is():
    """{R}{G}, discard it: +4/+4 and trample for the turn, as Larger Than Life gives for
    the same two mana."""
    thrown = tricks(test_card("Ghor-Clan Rampager"), LIMITED)
    spell = tricks(test_card("Larger Than Life"), LIMITED)
    assert thrown.damage == pytest.approx(spell.damage, rel=0.05)
    assert not _silent("Ghor-Clan Rampager")


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # PIO's log: thrown on .36 of the copies seen, cast on .51; a trick of its size,
        # cast on .72 of the copies seen, brings 1.9 damage, so .36 / .72 of that
        ("Ghor-Clan Rampager", "boosts", "theirs, a trick's damage", 0.8, 1.0),
        # at instant speed: four toughness keeps yours as an instant's does, .23 of the
        # copies of one cast on .72 of them, where a sorcery's keeps next to none
        ("Ghor-Clan Rampager", "boosts", "yours, kept by a trick", 0.08, 0.15),
        # {2}{W}, discarded: thrown on .23 of the copies, seven in ten of them a kill
        ("Team Avatar", "removal", "theirs", 0.11, 0.2),
        # "destroy target artifact or enchantment", on .15 of the copies: a kill in
        # three of them has an artifact
        ("Kogla and Yidaro", "removal", "theirs: artifact", 0.02, 0.08),
        # {6}, discarded, on .19 of the copies late in the game: a counter on each of
        # some three creatures, at 2 points a counter
        ("Action News Crew", "boosts", "yours", 0.6, 1.4),
        # reinforce, on .40 of the copies: two counters, .73 with a creature there, at
        # the measured step of turns 6 to 8 (1.8 to 1.4 a counter)
        ("Fowl Strike", "boosts", "yours", 0.9, 1.4),
        # "when you cycle this card", on .33 of the copies: two counters, .60 with a
        # creature there, at the measured step of turns 6 to 10 (1.7 to 1.2 a counter)
        ("Agonasaur Rex", "boosts", "yours", 0.65, 1.1),
        # the same trigger, on .31 of the copies: an artifact to destroy in one of five,
        # and no share of the copies cycled taken off a second time
        ("Webstrike Elite", "removal", "theirs: artifact", 0.05, 0.075),
    ],
)
# invariant: the range was mended, no number moved: the base's code gives it too
def test_an_ability_from_the_hand_comes_as_often_as_its_own_line(
    name, family, part, low, high
):
    """A copy is cast or used from the hand: how often it is cast says nothing of the
    other, and the line has a count of its own."""
    assert low < _printed(name, family, part) < high


def test_a_copy_is_never_cast_and_used_from_the_hand():
    for name in ("Ghor-Clan Rampager", "Team Avatar", "Action News Crew"):
        card = test_card(name)
        (link,) = [lk for lk in card_boost_links(card) if "|hand:" in lk.ability] or [
            lk for lk in card_leave_links(card) if "|hand:" in lk.ability
        ][:1]
        board = own_casts.on(card, COUNTED, printed_value(card))
        thrown = own_casts.in_all(own_casts.from_the_hand(card, link, board))
        assert thrown < own_casts.in_all(board)
        assert thrown + own_casts.in_all(board) < 1


# ── an opponent's effect discards the card itself ────────────────────────────────
def test_a_card_put_out_in_place_of_its_discard_comes_as_often_as_counted():
    """PIO's log: 46 of 7,970 copies seen, each a 4/4 of some seventeen points: .1."""
    ((_link, got),) = fm.link_rows(
        fm.by_name("enters"), test_card("Loxodon Smiter"), COUNTED
    )
    assert 0.05 < got["value"] < 0.2


# ── a creature made smaller for the turn ─────────────────────────────────────────
def test_a_small_base_size_is_put_on_a_creature_of_theirs():
    """1/1 for a turn on the average creature, after a completed dungeon (a tenth to a
    third of the late turns)."""
    ((_link, got),) = fm.link_rows(
        fm.by_name("boost"), test_card("Eccentric Apprentice"), LIMITED
    )
    assert 0.03 < got["value"] < 0.25


# ── damage by a creature of a type ───────────────────────────────────────────────
def test_a_types_share_of_the_hits_is_the_counted_one():
    """One creature in twenty-three is a Vampire where the card is played: a tenth of
    what a Vampire that watches itself too gets (Rakish Heir, 1.0)."""
    figures = [
        got["value"]
        for link, got in fm.link_rows(
            fm.by_name("boost"), test_card("Stensia Masquerade"), LIMITED
        )
        if link.verb == "PutCounter"
    ]
    assert len(figures) == 1
    assert 0.04 < figures[0] < 0.3


# ── the creature taken is smaller ────────────────────────────────────────────────
def test_a_creature_taken_with_its_power_lowered_is_worth_less_as_yours():
    """-3/-0 and no abilities: theirs is gone whole, yours is a smaller body."""
    card = test_card("Duskmourn's Domination")
    got = takes_impact.creatures_taken(card, LIMITED)
    whole = takes_impact.creatures_taken(test_card("Mind Control"), LIMITED)
    lessened, plain = got.gained / got.gone, whole.gained / whole.gone
    assert 0.5 * plain < lessened < 0.9 * plain
    assert not _silent("Duskmourn's Domination")


# ── a card that is no creature, cast face down ───────────────────────────────────
# invariant: the range was mended, no number moved: the base's code gives it too
def test_a_card_that_is_no_creature_is_a_body_until_it_is_turned_up():
    """MKM's log: Branch of Vitu-Ghazi is cast face down on .47 of its copies, Concealed
    Weapon on .69, and turned up on .12 and .27. A 2/2 for three mana that stays one is
    10.7 points a cast here: 5.0 and 7.4, less the turns after it is turned up."""
    branch = _printed("Branch of Vitu-Ghazi", "creature body", "yours")
    weapon = _printed("Concealed Weapon", "creature body", "yours")
    assert 3.5 < branch < 5.0
    assert 5.0 < weapon < 7.4
    # an Equipment only where it was cast face up (.16) or turned up: half its casts,
    # the most of them late; three points of power at .31 a turn each (.5 on a flier),
    # less the bend past size 6, for some two turns worn: 1.9 points on half its casts
    assert 0.7 < _printed("Concealed Weapon", "boosts", "yours") < 1.5
    # the body answers for the keyword, and no other kind of line stands for it
    for name in ("Branch of Vitu-Ghazi", "Concealed Weapon"):
        lines = ac.classify(fm.card_row(test_card(name), COUNTED))
        (disguise,) = [line for line in lines if line.keyword == "Disguise"]
        assert (disguise.cls, disguise.families) == ("A", "presence")
        assert "another cast" not in _learned(name)


def test_the_casts_the_log_lists_face_down_are_read_as_listed():
    """Not shared out by a rule: .155 of the Weapon's copies are cast face up."""
    up, down = fd.by_casting(test_card("Concealed Weapon"), COUNTED)
    assert 0.14 < sum(up) < 0.17
    assert 0.66 < sum(down) < 0.71
    # turned up by nobody's count, a land is a body until its cost fits the mana
    cavern = fd.presence(test_card("Zoetic Cavern"), COUNTED)
    assert 0.8 < cavern.value < 2.5
    assert cavern.casting == "face down"


# ── a lock on a bestowed creature card ───────────────────────────────────────────
def test_a_bestowed_lock_no_better_than_the_creature_adds_nothing():
    """A creature of theirs made a 3/3 is under one point; the 3/3 itself, cast, is over
    ten: the better casting is the creature's."""
    ((_link, got),) = fm.link_rows(
        fm.by_name("locks"), test_card("Trickster's Elk"), LIMITED
    )
    assert (got["value"], got["why"]) == (0.0, bi.BESTOWED_NO_MORE)


# ── cards exiled for another line of the card ────────────────────────────────────
def test_cards_exiled_until_a_nonland_one_are_the_line_that_casts_them():
    card = test_card("Krang & Shredder")
    classes = [a.cls for a in ac.classify(fm.card_row(card, LIMITED))]
    assert classes.count("N") == 2  # as it enters, and as it attacks
    assert not _silent("Krang & Shredder")


# ── every other card of the same name ────────────────────────────────────────────
def test_the_other_cards_of_a_name_are_a_second_copy():
    """The first return's arrivals (.38) at the chance of a second copy seen."""
    rows = fm.link_rows(
        fm.by_name("enters"), test_card("Rat King, Verminister"), LIMITED
    )
    first, others = (got["value"] for _link, got in rows)
    assert 0 < others < 0.1 * first
    # three Rats are given for each return of the one card, never for the second copy
    card = test_card("Rat King, Verminister")
    price = next(lk for lk in card_leave_links(card) if lk.role == "cost")
    uses = paid.bought(card, price, LIMITED).uses
    assert uses is not None
    assert 0.03 < uses < 0.05


# ── a loss of power that counts a graveyard ──────────────────────────────────────
def test_a_loss_of_power_counts_the_cards_of_their_graveyard():
    """-X/-0: a card or two on the turn it comes, four or five late: under the -5/-0 of
    Fresh Start from the first turn on (1.7)."""
    card = test_card("Disturbing Conversion")
    (link,) = card_boost_links(card)
    assert (link.counts, link.count_per) == ("graveyard:theirs:all", (-1, 0))
    fixed = next(
        lk for lk in card_boost_links(test_card("Fresh Start")) if lk.power == -5
    )
    top = bi.link_boosted(fixed, test_card("Fresh Start"), LIMITED).value
    assert 0.5 * top < bi.link_boosted(link, card, LIMITED).value < top


# ── tokens sized by the counters their line puts on their kind ───────────────────
# invariant: the counters placed were said already, and no test held them
def test_tokens_live_by_the_counters_put_on_every_creature_of_their_kind():
    """X Fractals with X counters each, X the mana past {U} halved: 1/1 on turn 3, two
    2/2 on turn 5; and the counters are no second figure."""
    card = test_card("Jadzi, Steward of Fate // Oracle's Gift")
    (token,) = card_token_body_links(card)
    assert (token.sized_by, token.laid) == ("n:x", True)
    sizes = {
        turn: sum(
            body.power * share for body, share in bodies_on(card, token, LIMITED, turn)
        )
        for turn in (3, 5, 9)
    }
    assert 0.9 < sizes[3] < 1.3
    assert 1.7 < sizes[5] < 2.2
    assert 2.7 < sizes[9] < 3.5
    ((_link, counters),) = fm.link_rows(fm.by_name("boost"), card, LIMITED)
    assert (counters["value"], counters["why"]) == (0.0, bi.ITS_SIZE)
    # they stay said, at the prepared spell's own .338 casts a copy, on turn 8.6 in the
    # mean: X is 2.9 there (.99 tokens) and X times X 9.0 (3.06 counters)
    spell = "the prepared spell: "
    placed = _printed(card["name"], "boosts", spell + "counters placed")
    made = _printed(card["name"], "tokens", spell + "yours")
    assert 2.6 < placed < 3.5
    assert 2.7 < placed / made < 3.4
