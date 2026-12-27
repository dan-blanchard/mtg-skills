"""The most-played cards of limited with a line no number answered (ADR-0070's amendment
"the most-played lines no number answered"). Real cards through the public entry: the
card's row, its classes and its links' figures; each range is worked by hand from the
inputs its docstring names."""

import hashlib
from dataclasses import replace
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import fed, how_many, mana, mana_impact, paid
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.deaths import card_death_links
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.families import by_name, card_row
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.life_impact import life_moved
from mtg_utils._analysis.links.mill_impact import cards_milled
from mtg_utils._analysis.links.tap_impact import permanents_tapped
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card


def _row(name: str, board: str = "limited") -> dict:
    row = card_row(test_card(name), BOARDS[board])
    assert not row["errors"]
    return row


def _open(name: str) -> set[str]:
    """Every effect of the card nobody answers for, and every line with only a word."""
    classed = ac.classify(_row(name))
    out = {silent for a in classed for silent in a.silent}
    return out | {f"{a.cls} {a.sub}" for a in classed if a.cls in ("Z", "E", "U")}


def _links(name: str, family: str, verb: str = "") -> list[dict]:
    row = _row(name)
    rows = [*row["units"], *row["keywords"], {"links": row["unplaced"]}]
    return [
        lk
        for u in rows
        for lk in u["links"]
        if lk["family"] == family and lk["verb"].startswith(verb)
    ]


def _figure(name: str, family: str, verb: str = "") -> float:
    """The largest figure of the card's links of a family (one worth may stand on two)."""
    return max((lk["value"] or 0.0 for lk in _links(name, family, verb)), default=0.0)


# ── a Role token's ward, and a Role on each of a group ────────────────────────────


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .87 casts a copy, another creature on about .8 of them; that creature leaves
        # on .12 to .2 of its turns, a third to half of it to an aimed answer, of which
        # ward {1} stops .085; each kept creature is worth 7 to 11 points: .04 to .12
        ("Redtooth Genealogist", 0.03, 0.15),
        # the same Role by a spell of one mana, any creature of yours
        ("Besotted Knight", 0.03, 0.15),
        ("Charmed Clothier", 0.02, 0.12),
    ],
)
def test_a_royal_roles_ward_is_counted_while_the_token_stays(name, low, high):
    assert low < _figure(name, "protection", "ward") < high
    assert not _open(name)


def test_a_role_for_each_rat_goes_on_the_rat_just_made():
    """.75 casts a copy, 1.94 Rats of hers as the trigger resolves (26,627 logged uses,
    the one it makes among them): +1/+1 for good is 1.4 to 2.1 points a Rat, so 2.0 to
    3.0; each Wicked Role takes one life as it goes, .3 to .5 of them a game."""
    assert 2.0 < _figure("Twisted Sewer-Witch", "boost", "Token") < 3.0
    lost = life_moved(test_card("Twisted Sewer-Witch"), BOARDS["limited"])
    assert 0.45 < lost.theirs < 0.75
    assert not _open("Twisted Sewer-Witch")


# ── an Equipment put on a creature by a trigger, and another card's Equipment moved ──


def _asked(name: str) -> float:
    return bi.boosted(test_card(name), BOARDS["limited"]).asked


def test_an_equip_its_own_trigger_does_is_not_paid_for():
    """Cori-Steel Cutter: .77 equips logged a copy, where the first equip and one more
    each time its creature leaves would be 1.3 (its Monk takes the Equipment for
    nothing), {2} each at the share of spare mana that had a use (.3 to .5)."""
    assert 0.45 < _asked("Cori-Steel Cutter") < 0.77
    assert not _open("Cori-Steel Cutter")
    # a Ninja you control enters on about .14 of the turns: 1.11 mana less a seventh
    assert 0.85 < _asked("Quintessential Katana") < 1.02
    assert not _open("Quintessential Katana")


def _learned(name: str, board: str = "limited") -> dict[str, float]:
    lines = learned_lines(test_card(name), BOARDS[board])
    return {line.kind: line.amount for line in lines}


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # "if you control an Equipment, you may pay {1}": 1.64 offers logged a copy, so
        # with one there, and .51 of them paid: .84; the average deck has an Equipment out
        # on .57 as many of its turns: .48
        ("Weapons Vendor", "limited", 0.43, 0.53),
        # its line's 2.88 logged uses a copy, all of them at level 2
        ("Blacksmith's Talent", "limited", 2.6, 3.2),
        # no log: each combat it is out, 4.3 a copy, at .7 for the condition: 3.0
        ("Blacksmith's Talent", "brawl", 2.5, 3.5),
    ],
)
def test_a_condition_of_a_moved_equipment_is_taken_off_once(name, board, low, high):
    assert low < _learned(name, board)["moves-equipment"] < high


def test_another_cards_equipment_moved_beside_a_figure_is_learned():
    """A line whose only effect moves another card's Equipment is learned as an equip
    you do not pay for; beside a save it is the same kind, where the card itself wears
    one. Zack Fair: .555 uses logged a copy; before .25 of them something was put on a
    creature while he was out, on one of about 3.5: .02 to .14 with one on him."""
    beside = _learned("Zack Fair")
    assert 0.5 < beside["MoveCounters"] < 0.62
    assert 0.02 < beside["moves-equipment"] < 0.14
    assert not _open("Zack Fair")


def _cards(name: str) -> float:
    return cards_gained(test_card(name), BOARDS["limited"])


# ── cards seen and taken by a count ──────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # {2}{B}: about 2.8 basic land types in the sets that play it, two taken where
        # there are two: .9 cards left over, at the .86 of its copies that are cast
        ("Shadow Prophecy", 0.5, 1.0),
        # creatures you control, itself among them, 2.6 as it comes (turn 6 on), one
        # taken: 1.6 left, at .86
        ("Stirring Honormancer", 1.1, 1.8),
        # "twice X ... X of them": as many are left as are taken, X three at a .67
        ("Stargaze", 1.6, 2.5),
    ],
)
def test_a_look_at_a_counted_number_of_cards_puts_the_rest_away(name, low, high):
    assert low < cards_milled(test_card(name), BOARDS["limited"]).yours < high
    assert not _open(name)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # tapped on your turn: .42 of their 2.2 creatures, .9, and the one its second
        # chapter tapped with a stun counter for sure (.5 more): 1.4 cards; the third
        # chapter comes on .35 to .5 of its copies' games
        ("Summon: Shiva", 0.4, 0.8),
        # a creature on .65 of your turns, another type on .4 to .7: 1.1 to 1.4 types an
        # end step (1.41 by the log), on 1.99 uses a copy: 2.80 cards by the log
        ("April O'Neil, Hacktivist", 2.2, 3.1),
    ],
)
# invariant: April O'Neil's figure stands, her range is nearer the logged 2.80
def test_a_number_of_cards_that_can_be_none_is_read_at_its_mean(name, low, high):
    assert low < _cards(name) < high
    assert not _open(name)


def test_a_draw_of_the_second_cast_alone_is_that_casts():
    """Ruthless Negotiation: "If this spell was cast from a graveyard, draw a card": .88
    casts a copy, and a flashback of five mana follows .46 of them (counted): .41, and
    the copies that came to the graveyard another way."""
    links = card_draw_links(test_card("Ruthless Negotiation"))
    assert any(link.cast_elsewhere for link in links)
    assert not _open("Ruthless Negotiation")
    row = _row("Ruthless Negotiation")
    assert 0.38 < row[ac.SECOND_CAST]["value"] < 0.55


# ── life and damage by a count ───────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "side", "low", "high"),
    [
        # {5}{G}{U}: .618 casts a copy, 2.4 to 2.8 nonbasic lands as it is cast (22,021
        # casts; the average deck has about one)
        ("Omega, Heartless Evolution", "yours", 1.45, 1.8),
        # {5}{W}, saddled attacks .4 to .6 a copy, 1.5 to 2.2 other creatures
        ("Bounding Felidar", "yours", 0.55, 1.3),
    ],
)
def test_life_by_a_count_that_can_be_none_is_read_at_its_mean(name, side, low, high):
    assert low < getattr(life_moved(test_card(name), BOARDS["limited"]), side) < high
    assert not _open(name)


def test_a_card_counts_what_its_own_player_has_on_limited_alone():
    """Omega's stun counters are as many as its nonbasic lands: a creature kept down for
    1.2 to 1.7 of the untap steps still played, on .618 casts. Take Inventory draws one
    and .57 copies cast before it (24,665 casts), at .8 to .9 casts a copy. On Brawl
    nobody counted Omega's deck, and the sheet says which way the average deck errs."""
    omega, own = test_card("Omega, Heartless Evolution"), BOARDS["limited"]
    kept, average = (
        permanents_tapped(omega, board).kept
        for board in (own, replace(own, own_counts=False))
    )
    assert 0.75 < kept < 1.05
    assert 0 < average < 0.75 * kept
    assert 1.2 < _cards("Take Inventory") < 1.5
    words = "LOW (R2E.nonbasic.j2)"
    assert words not in str(card_readout(omega, own))
    assert words in str(card_readout(omega, BOARDS["brawl"]))


def test_the_file_of_what_a_cards_own_player_has_is_pinned():
    """``data/own_deck.json``, written by ``impact/mend-unread-top-numbers/own_deck.py``."""
    held = files("mtg_utils").joinpath("data/own_deck.json").read_bytes()
    assert hashlib.sha256(held).hexdigest() == (
        "f7f532752ec460b2f7b413c8443c4509bc92a7c746c4b87956b2284ecff552bb"
    )


def test_that_much_of_what_the_condition_counts():
    """Sawblade Skinripper: "if you sacrificed one or more permanents this turn, this
    creature deals that much damage": on such a turn 1.03 to 1.15 permanents, whatever
    the damage is aimed at; a planeswalker of loyalty one or two is next to none."""
    (at,) = {
        link.amount_at
        for link in card_death_links(test_card("Sawblade Skinripper"))
        if link.verb == "DealDamage" and link.creature
    }
    assert at is not None
    for turn in (4, 6, 8):
        spread = how_many.levels(
            at[0], BOARDS["limited"], turn, out=False, itself=False
        )
        assert 1.02 < sum(n * share for n, share in spread) < 1.2
    assert not _open("Sawblade Skinripper")


# ── a second effect beside a counted one ──────────────────────────────────────────


def _given_up(name: str) -> float:
    figs = by_name("draw").read(test_card(name), BOARDS["limited"], None)
    return next(f.value for f in figs if f.part == "yours: cards given up")


def test_a_later_sentence_is_not_under_the_first_ones_condition():
    """Ent's Fury: the counter asks power 4, the +1/+1 "then" does not (CR 608.2c). .77
    casts, the creature attacks on .4 to .5 of them, one point more each: .15 to .4."""
    links = {lk.verb: lk for lk in card_boost_links(test_card("Ent's Fury"))}
    assert links["PutCounter"].conditional
    assert not links["Pump"].conditional
    assert 0.12 < _figure("Ent's Fury", "boost", "Pump") < 0.4
    assert not _open("Ent's Fury")


def test_any_number_discarded_is_one_for_the_one_target_counted():
    """Miasma Demon: .71 arrivals counted, .71 of them taken: .50 cards at most, one a
    target, less the hands with none (.95)."""
    assert 0.4 < _given_up("Miasma Demon") < 0.51
    assert not _open("Miasma Demon")
    assert _given_up("Tamiyo Meets the Story Circle") > 0.4


def test_a_treasure_for_a_land_and_two_mana_is_no_mana_won():
    (link,) = _links("Redrock Sentinel", "mana", "Treasure")
    assert link["why"] == mu.ABOVE_ITS_PRICE
    assert not _open("Redrock Sentinel")


def test_haste_a_trigger_gives_the_card_itself():
    """Wingnut's third choice: a 1/2's attack on its first turn is .3 to .5 life, and
    another creature has to enter after it that same turn: a tenth. Hellcat is back as
    she dies: ready by your next turn without it."""
    haste = [lk for lk in _links("Wingnut, Bat on the Belfry", "boost") if lk["value"]]
    assert 0.02 < min(lk["value"] for lk in haste) < 0.09
    assert not _open("Wingnut, Bat on the Belfry")
    whys = {lk["why"] for lk in _links("Hellcat, Undying Vigilante", "boost")}
    assert whys == {bi.HASTE_AS_IT_DIED}
    assert not _open("Hellcat, Undying Vigilante")


def test_a_keyword_on_the_creature_it_takes_is_on_one_of_yours():
    """Zidane: lifelink for one turn on a creature of about 2.7 power, .73 of them."""
    assert 0.05 < _figure("Zidane, Tantalus Thief", "boost") < 0.4
    assert not _open("Zidane, Tantalus Thief")


# invariant: its helper alone changed, it takes a board now
def test_a_suspicion_lifted_waits_for_a_suspect():
    """A suspected creature is there one time in ten (stated); the Goat, which suspects
    itself, asks nobody: once a cast copy (.96), as it is suspected no longer then, where
    the offer is taken (.7)."""
    assert 0.05 < _learned("Eliminate the Impossible")["Unsuspect"] < 0.11
    assert 0.05 < _learned("Airtight Alibi")["Unsuspect"] < 0.11
    assert 0.6 < _learned("Frantic Scapegoat")["Unsuspect"] < 0.75
    assert not _open("Eliminate the Impossible") | _open("Airtight Alibi")


def test_a_land_given_up_is_paid_where_the_mana_it_buys_is_none():
    """Redrock Sentinel, "{2}, {T}, Sacrifice a land: Draw a card and create a Treasure":
    the Treasure gives less than the use asks, so no mana number takes the land off: it
    is a price of the card drawn, .78 logged uses a copy. Cycle of Renewal's land
    is taken off the two it brings (its mana number), so it is no price beside them."""
    board = BOARDS["limited"]
    lands, _read = paid.given(test_card("Redrock Sentinel"), board)[paid.LAND]
    assert 0.7 < lands < 0.85
    assert paid.LAND not in paid.given(test_card("Cycle of Renewal"), board)


# ── a condition or a group nothing read ───────────────────────────────────────────


def test_a_keyword_on_the_land_it_makes_a_creature_is_in_that_body():
    (static,) = _links("Tatyova, Steward of Tides", "boost", "Continuous")
    assert static["why"] == bi.FLIES_AS_A_LAND
    (made,) = _links("Tatyova, Steward of Tides", "made body")
    assert made["value"]
    assert not _open("Tatyova, Steward of Tides")


def test_counters_an_effect_asks_for_are_counted_from_its_own_line():
    """Earthbender Ascension: 4.47 lands a copy by the log, the one it fetches as it
    enters among them, so the fourth quest counter comes on about three copies in five:
    its +1/+1 counter was put 1.62 to 1.78 times a copy (22,369 uses, 13,794 copies),
    1.6 to 2.0 points each. Elsewhere the average deck's lands bring far fewer."""
    card, board = test_card("Earthbender Ascension"), BOARDS["limited"]
    lines = _links("Earthbender Ascension", "boost")
    assert [lk["value"] > 0 for lk in lines] == [True, True]
    assert 1.5 < bi.boosted(card, board).events < 1.9
    assert 2.5 < _figure("Earthbender Ascension", "boost", "PutCounter") < 3.6
    assert bi.boosted(card, replace(board, own_counts=False)).events < 0.4
    assert not _open("Earthbender Ascension")


def test_a_land_with_counters_first_is_a_body():
    """Rootwise Survivor: a 3/3 on the land, on the .42 of its turns out it is tapped
    by; its haste comes after combat and ends before the next one (CR 505.1)."""
    (made,) = _links("Rootwise Survivor", "made body")
    assert 7 < made["value"] < 14
    (haste,) = _links("Rootwise Survivor", "boost")
    assert haste["why"] == bi.HASTE_AFTER_COMBAT
    assert not _open("Rootwise Survivor")


def test_hexproof_for_the_turn_a_counter_comes():
    """Kid Loki: his second draw comes on .15 of your turns, one creature of about 2.5,
    and .4 of what would take it comes on your own turn."""
    assert 0.02 < _figure("Kid Loki", "protection") < 0.15
    assert not _open("Kid Loki")


# invariant: its helper alone changed, it takes a board now
def test_a_counter_on_their_creature_is_a_gift_to_them():
    """Hunter of Eyeblights gives an opponent's creature +1/+1 as it enters."""
    assert not _links("Hunter of Eyeblights", "boost", "PutCounter")
    assert 0.4 < _learned("Hunter of Eyeblights")["GiftDelivery"] < 0.9


def test_an_x_of_the_counters_on_it_is_one_at_least():
    """Warden of the Grove puts a counter on itself each end step, so a creature that
    comes on a later turn endures 1 at the least: .5 to 1 such creature a seen copy,
    a 1/1 body each (LOW: more counters by the turn)."""
    assert 3 < _figure("Warden of the Grove", "made body") < 9
    assert not _open("Warden of the Grove")


# ── the rest of the list ──────────────────────────────────────────────────────────


# invariant: its helper alone changed, it takes a board now
def test_a_replicated_spell_is_copied_three_casts_in_ten():
    """Reiterating Bolt: .55 to .76 casts a seen copy, one copy on .3 of them; what the
    energy is worth stays owed."""
    assert 0.15 < _learned("Reiterating Bolt")["CopySpell"] < 0.25


# invariant: it holds a condition no test held (a mutation lived)
def test_counters_put_there_on_a_condition_are_no_tally():
    """Obscura Ascendancy puts a soul counter only for a spell of one mana value, so its
    fifth is no fifth spell: its static keeps the one condition value (.62 points on the
    turns its own copies were out), where a count of every spell cast would read .75."""
    card, board = test_card("Obscura Ascendancy"), BOARDS["limited"]
    (static,) = [one for one in card_boost_links(card) if one.held == bi.STATIC]
    assert fed.tallied(static, card, board) is None
    assert 0.54 < _figure("Obscura Ascendancy", "boost") < 0.7


# invariant: it holds a condition no test held (a mutation lived)
def test_the_lands_an_attack_mills_are_not_there_as_it_comes():
    """World Shaper, "whenever this creature attacks, you may mill three cards": the
    average graveyard alone (.2 to .5 lands by the turns it dies), its attacks' own
    lands left out (LOW). Three cards for sure would be 1.2 lands more."""
    card = test_card("World Shaper")
    (link,) = [
        one
        for one in mana.card_mana_links(card)
        if one.counts == mana_impact.YOUR_BURIED_LANDS
    ]
    assert 0.1 < mana_impact._buried_lands(link, card, BOARDS["limited"], 7) < 0.8


# invariant: it holds a condition no test held (a mutation lived)
def test_a_counter_on_each_of_their_creatures_is_no_gift():
    """Aku Djinn raises the whole of their board each turn: no gift of one counter, so
    the line keeps its word for what an opponent's creatures get."""
    (counter,) = by_name("boost").built(test_card("Aku Djinn"), "yours")
    assert (counter.counter, counter.side, counter.targeted) == (
        "P1P1",
        "theirs",
        False,
    )
    assert not _learned("Aku Djinn")


def test_every_buried_land_is_counted_and_costs_more_than_it_gives():
    """Aftermath Analyst: her own three cards hold 1.2 lands, the average graveyard .2
    to .6 more: 1.4 to 1.9 tapped lands for {3}{G} on turn 5 or later, about one mana
    with a use against two."""
    (link,) = mana.card_mana_links(test_card("Aftermath Analyst"))
    given = mana_impact._amount(
        link, BOARDS["limited"], 7, test_card("Aftermath Analyst")
    )
    assert 1.3 < given < 1.9
    (row,) = _links("Aftermath Analyst", "mana")
    assert row["why"] == mu.ABOVE_ITS_PRICE
    assert not _open("Aftermath Analyst")


def test_what_they_save_on_spells_aimed_at_it_is_your_cost():
    """Accursed Witch: one mana each time she becomes their target, a tenth a turn over
    the two or so turns a seen copy is out."""
    witch = test_card("Accursed Witch // Infectious Curse")
    parts = {
        f.part: f.value for f in by_name("cost").read(witch, BOARDS["limited"], None)
    }
    assert -0.4 < parts["theirs"] < -0.1
