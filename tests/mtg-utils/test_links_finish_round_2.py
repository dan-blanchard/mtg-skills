"""The second round's owed tests: breaks its reviewers made that no test caught. Each is a
real card whose text needs the guard the break takes out, the figure worked by hand from
the counted inputs; two caps no card reaches are tested on their own arithmetic."""

from __future__ import annotations

import dataclasses
import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis import value_readout
from mtg_utils._analysis.links import (
    aimed,
    arrivals_impact,
    boost_impact,
    faces,
    families,
    mana_impact,
    mana_use,
)
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draw_impact import card_draw_links, is_price
from mtg_utils._analysis.links.effect_events import card_effect_event_links
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import COMMANDER, LIMITED, impact
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._card_ir.trees import trees_for
from mtg_utils._proof_kit import coverage
from mtg_utils.testkit import test_card


def _figure(name: str, family: str, part: str) -> float:
    read = value_readout.card_readout(test_card(name), LIMITED)
    assert not read.errors, read.errors
    return sum(
        figure.value
        for one in read.families
        for figure in one.figures
        if one.family == family and figure.part == part
    )


def test_a_price_never_covers_its_line() -> None:
    # a save that asks a historic card discarded has no number: the card is a price
    # (CR 602.1a), so the line stays uncounted
    card = test_card("Sanctum Spirit")
    assert any(map(is_price, card_draw_links(card)))
    (line,) = [
        one
        for one in coverage.classify(families.card_row(card))
        if (one.unit, one.families) == (0, "protection")
    ]
    assert line.cls == "Z"
    # a discard at each use, .691 of them, .95 with a card in hand: its hexproof is
    # counted on the .026 that met an answer, and paid for every time (G778 (1))
    assert 0.64 <= _figure("Mondo Gecko", "card draw", "yours: cards given up") <= 0.7


def test_another_card_of_its_own_name_is_no_price() -> None:
    # invariant: a second copy is hardly ever in hand to give up
    assert not any(map(is_price, card_draw_links(test_card("Skoa, Embermage"))))
    assert _figure("Skoa, Embermage", "card draw", "yours: cards given up") == 0


def test_only_the_craft_itself_is_held_by_the_turned_body() -> None:
    # a craft's own return is the turned body, whatever else the card puts anywhere is
    # not (no played card has both, so the second line is made here)
    card = test_card("Spring-Loaded Sawblades")

    def line(*deep: str) -> dict:
        return {"deep": deep, "links": [{"verb": "ChangeZone"}]}

    craft, other = families._held_by_a_number(card, [line("ExileMaterials"), line()])
    assert craft["links"][0]["worth"]
    assert "worth" not in other["links"][0]


def test_a_card_in_a_graveyard_deals_no_bite() -> None:
    # "if you do, ... that card's power": no creature of yours is asked for, and a
    # condition the bite spells' own share does not hold
    card = test_card("Dead Reckoning")
    (link,) = card_leave_links(card)
    assert (link.bite, link.counts, link.conditional) == (False, "power:yours", True)
    # .76 of copies cast x .7 for the card to put back x about .6 killed by its power
    assert 0.27 <= impact(card, LIMITED, "theirs")[0] <= 0.39


def test_a_treasure_made_as_it_arrives_is_cracked_later() -> None:
    # 1.49 turns out after its first (2.28 with it) x half a round of a point of power
    # (.07 to .34 by the turn) x the turns with a Treasure given up: .293 of its own
    # beside one in ten by the deck's other cards (the ladder's `seldom`), 1 - .707 x .9 =
    # .364: .07
    got = _figure("Captain Lannery Storm", "boosts", "yours")
    assert 0.0632 <= got <= 0.0762, got  # the step on the same creature, 2026-12-25


def test_a_spell_of_one_kind_or_the_other_reads_both() -> None:
    # "a noncreature spell or a Dragon spell", written as one filter with two arms: half
    # a one on an own turn from the fifth on, .12 on the other player's, over the 1.2
    # turns it is out per copy seen (the creature is cast from .51 of its copies, the
    # Omen from others), its own cast not among them: .49 uses, each half a round of
    # two points of a flier's power, both past size 6; in TDM twice the Dragons and a
    # tenth fewer noncreature spells
    name = "Runescale Stormbrood // Chilling Screech"
    got = _figure(name, "boosts", "yours")
    assert 0.118 <= got <= 0.144, (
        got
    )  # from the code  ; the step on the same creature, 2026-12-25


def test_mana_paid_beside_an_arrival_is_there_on_the_turns_that_have_both() -> None:
    # .84 of copies come, .46 on a turn with five mana, x .7 for a second copy to find
    # (row R2N.G4): .32 put; read by nothing with its condition left on it
    card = test_card("Llanowar Sentinel")
    (link,) = card_enter_links(card)
    got = arrivals_impact.link_arrivals(link, card, LIMITED).events.yours_creature
    assert 0.29 <= got <= 0.35, got
    # three mana for a one-drop and its price: .66 of copies x .0125 planeswalkers met
    part = "theirs: planeswalker, alternative to its creature"
    got = _figure("Lich's Relic", "removal", part)
    assert 0.0080 <= got <= 0.0085, got


def test_a_static_on_one_kind_reaches_no_token_of_another() -> None:
    # invariant, on a real card's own Slivers: the same static naming Goblins is none's
    card = test_card("Thrumming Hivepool")
    (link,) = [one for one in card_boost_links(card) if one.narrowed]
    other = dataclasses.replace(link, narrowed=("Subtype:Goblin",))
    assert boost_impact._on_own_tokens(link, card, LIMITED) is not None
    assert boost_impact._on_own_tokens(other, card, LIMITED) is None


def test_any_players_cast_is_not_a_cast_of_yours() -> None:
    def events(name: str) -> list[str]:
        trees = trees_for(test_card(name)) or ()
        return [aimed.event_of(unit) for tree in trees for unit in tree.units]

    assert events("Anax and Cymede") == [aimed.AT_YOURS]
    # yours beside an opponent's, never every spell cast
    theirs = f"{aimed.AT_YOURS}+{aimed.THEY_AIM}"
    assert events("Speedball, New Warrior") == [theirs]


def test_a_graveyard_gives_no_more_than_it_comes_to_hold(monkeypatch) -> None:
    # no card reaches the cap on a board of ours: the plan is made ten uses a turn
    card = test_card("Starfield of Nyx")
    (link,) = [one for one in card_enter_links(card) if one.from_zone == "graveyard"]
    plan = arrivals_impact.use_plan(link, card, LIMITED)
    often = dataclasses.replace(plan, profile=tuple((t, 10.0) for t in range(5, 9)))
    monkeypatch.setattr(arrivals_impact, "use_plan", lambda *_a, **_k: often)
    got = arrivals_impact.link_arrivals(link, card, LIMITED)
    # enchantment cards in the graveyard on own turn 8, the last of the four, in the sets
    # that play the card: 1.4 creature cards x .082 and 1.1 others x .118
    assert 0.21 <= got.events.yours_noncreature <= 0.28


def test_cards_given_up_are_not_there_again() -> None:
    # one use a turn, the cards there half the time: once they are spent they come back
    # no more, so half a use in all (a full use, times the row's own share, if they did)
    used = tuple((turn, 1.0) for turn in range(5, 12))
    held = faces._as_often(used, lambda _turn: 0.5, stock=True)
    kept = faces._as_often(used, lambda _turn: 0.5, stock=False)
    assert sum(n for _t, n in held) == pytest.approx(0.5)
    assert sum(n for _t, n in kept) > 1


def test_untapping_for_its_own_ability_is_no_vigilance() -> None:
    # CR 702.20b: the one has nothing to tap for but its attack, the other's {T}
    # abilities are what its untapping is for
    (link,) = card_boost_links(test_card("Thousand Moons Infantry"))
    assert link.keywords == ("vigilance",)
    assert not card_boost_links(test_card("Endbringer"))


def test_mana_on_each_other_players_turn_counts_the_players() -> None:
    card = test_card("Bender's Waterskin")
    (link,) = [one for one in card_mana_links(card) if one.their_turn]
    # 3.14 turns out x the .13 casts a turn of yours on another player's turns 6 to 9 x
    # three players = 1.22
    assert 1.10 <= mana_use.link_used(link, card, COMMANDER)[0] <= 1.35


def test_abilities_lost_for_a_turn_are_not_lost_while_it_stays() -> None:
    links = card_effect_event_links(test_card("Merfolk Trickster"))
    verbs = {link.verb for link in links}
    assert not any("while-it-stays" in verb for verb in verbs), verbs


def test_a_deck_of_one_colour_spends_one_colour() -> None:
    card = test_card("Bender's Waterskin")
    one = mana_impact.ManaDeck({}, 1)
    assert mana_impact.count_on("colours", LIMITED, 5, card, one) == 1
    # no deck in hand: the two a deck plays (row B1.2)
    assert mana_impact.count_on("colours", LIMITED, 5, card) == 2


def test_one_effect_is_one_learned_line() -> None:
    # G703: a sneak handed to the cards of your graveyard, and the leave to use it, are
    # one permission; two lines that hand different cards a flashback are two effects
    kind = "static:GraveyardCastPermission"
    for name, lines in (("Ninja Teen", 1), ("Iroh, Grand Lotus", 2)):
        read = learned_lines(test_card(name), LIMITED)
        assert [one.kind for one in read].count(kind) == lines, name


def test_the_fit_words_file_is_the_reviewed_one() -> None:
    # invariant: the digest of the fit number's words
    held = files("mtg_utils").joinpath("data", "fit_words.json").read_bytes()
    assert hashlib.sha256(held).hexdigest() == (
        "783ade8505e9cbba09efc65c8d6fc1ba0592ce1c1d73b7abc2dd72fa67369ab6"
    )
