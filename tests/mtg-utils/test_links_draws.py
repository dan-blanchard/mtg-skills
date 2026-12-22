"""The card family of derived links (``_analysis.links.draws``) and its labels
(``links.labels.gains_cards`` / ``selects_cards``), on real cards (ADR-0056).
A link is facts; the labels ask only whether a card's own text can put a card
at its controller's disposal, or let them choose among cards with none gained.
One test or more per shape of the draw census (2026-12-01)."""

from __future__ import annotations

import re

import pytest

from mtg_utils._analysis.links import draws
from mtg_utils._analysis.links.draws import (
    CARD_TOKENS,
    EFFECT_READS,
    KEYWORD_ROUTES,
    NO_DRAW_EFFECTS,
    ROUTES,
    UNREAD_DRAW_EFFECTS,
    UNREAD_SHAPES,
    DrawLink,
    card_draw_links,
)
from mtg_utils._analysis.links.labels import (
    gain_links,
    gains_cards,
    gains_cards_by_own_target,
    own_target_gain_links,
    select_links,
    selects_cards,
)
from mtg_utils._card_ir.mirror import EFFECT_VARIANTS
from mtg_utils.testkit import test_card


def _links(name: str) -> tuple[DrawLink, ...]:
    return card_draw_links(test_card(name))


def _one(name: str) -> DrawLink:
    (link,) = _links(name)
    return link


def _route(name: str, route: str) -> DrawLink:
    (link,) = [link for link in _links(name) if link.route == route]
    return link


# ── the roster gate ────────────────────────────────────────────────────────────


def test_every_phase_effect_is_classified():
    """phase's ``Effect`` enum is closed: each variant is read (as a route, or
    as a card leaving the hand beside one), is known to put cards at a
    player's disposal by a way not read yet, or is no part of the family. A
    new variant fails here until someone classifies it."""
    tables = [set(EFFECT_READS), set(UNREAD_DRAW_EFFECTS), set(NO_DRAW_EFFECTS)]
    for i, one in enumerate(tables):
        for other in tables[i + 1 :]:
            assert not one & other
    assert set().union(*tables) == set(EFFECT_VARIANTS)
    assert set(EFFECT_READS.values()) <= {*ROUTES, "takes"}


def test_every_rule_row_cites_its_defining_subrule():
    """A predefined token's row cites its own 111.10 subrule and a keyword's
    its 702 subrule, so a row can be checked against ``rules-lookup``."""
    assert set(CARD_TOKENS) == {"Clue", "Blood", "Map"}
    for row in CARD_TOKENS.values():
        assert re.fullmatch(r"CR 111\.10[a-z]", row.rule)
    for rule, route in KEYWORD_ROUTES.values():
        assert re.fullmatch(r"CR 702\.\d+[a-z]", rule)
        assert route in ROUTES
    for rule in ROUTES.values():
        assert rule.startswith("CR ")


# ── route: draw ────────────────────────────────────────────────────────────────


def test_a_plain_draw_spell_draws_its_number():
    link = _one("Harmonize")
    assert (link.route, link.whose, link.amount, link.amount_kind) == (
        "draw",
        "yours",
        3,
        "fixed",
    )
    assert (link.delivery, link.repeatable, link.mana_in) == ("spell", False, 4)
    assert (link.discards, link.returned, link.filters) == (0, 0, 0)
    assert gains_cards(link)
    assert not selects_cards(link)


def test_a_loot_discards_after_it_draws():
    """Faithless Looting: "Draw two cards, then discard two cards." A loot of
    N filters N (the owner's ruling 3)."""
    link = _one("Faithless Looting")
    assert (link.amount, link.discards, link.discard_when, link.filters) == (
        2,
        2,
        "after",
        2,
    )
    assert gains_cards(link)


def test_a_rummage_discards_before_it_draws():
    link = _one("Fear of Missing Out")
    assert (link.amount, link.discards, link.discard_when) == (1, 1, "before")
    assert (link.delivery, link.repeatable) == ("triggered:enters", False)


def test_an_optional_rummage_on_a_cast_repeats():
    """Artist's Talent: "Whenever you cast a noncreature spell, you may discard
    a card. If you do, draw a card." The discard is a cost priced by the cards
    you can spare (ADR-0070's amendment "costs, part two"): no option, its
    supply on the link."""
    link = _one("Artist's Talent")
    assert (link.discard_when, link.optional, link.repeatable) == (
        "before",
        False,
        True,
    )
    assert link.spends == (("discard", 1),)


def test_a_discard_paid_as_a_cost_is_the_draws():
    """Thrill of Possibility: "As an additional cost to cast this spell,
    discard a card. / Draw two cards." (CR 601.2f: costs may include
    discarding cards.)"""
    link = _one("Thrill of Possibility")
    assert (link.amount, link.discards, link.discard_when) == (2, 1, "cost")
    assert "discard" in link.costs


def test_a_draw_beside_treasures_makes_no_card_link_of_the_treasures():
    """Big Score's Treasures are the mana family's (CR 111.10a)."""
    link = _one("Big Score")
    assert (link.route, link.amount, link.discard_when) == ("draw", 2, "cost")


def test_cycling_spends_the_card_from_the_hand():
    """CR 702.29a: "'Cycling [cost]' means '[Cost], Discard this card: Draw a
    card.'" The use spends the card, so it is an alternative to casting it
    (the owner's ruling 8): ``from_hand`` and a ``hand:`` ability key."""
    link = _one("Ozolith, the Shattered Spire")
    assert (link.route, link.amount, link.delivery) == ("draw", 1, "activated")
    assert (link.spends_itself, link.from_hand, link.repeatable) == (True, True, False)
    assert "discard:self" in link.costs
    assert "|hand:" in link.ability
    assert link.discards == 0  # the card itself is no other card of the hand


def test_typecycling_is_a_tutor_used_from_the_hand():
    links = _links("Lórien Revealed")
    spell = next(link for link in links if link.delivery == "spell")
    cycling = next(link for link in links if link.from_hand)
    assert (spell.route, spell.amount) == ("draw", 3)
    assert (cycling.route, cycling.verb, cycling.spends_itself) == (
        "to_hand",
        "SearchLibrary",
        True,
    )
    assert spell.ability != cycling.ability


def test_connive_draws_then_discards_as_many():
    """CR 701.50a: the permanent's controller "draws a card, then discards a
    card"."""
    link = _one("Ledger Shredder")
    assert (link.route, link.verb, link.whose) == ("draw", "Connive", "yours")
    assert (link.amount, link.discards, link.discard_when, link.filters) == (
        1,
        1,
        "after",
        1,
    )
    assert (link.delivery, link.repeatable) == ("triggered:cast_spell", True)


def test_brainstorm_draws_three_and_puts_two_back():
    """The owner's ruling 3: Brainstorm gains 1 and filters 2."""
    link = _one("Brainstorm")
    assert (link.amount, link.returned, link.filters, link.discards) == (3, 2, 2, 0)


def test_sylvan_library_returns_two_unless_life_is_paid():
    link = _one("Sylvan Library")
    assert (link.amount, link.returned, link.keep_for_life) == (2, 2, 4)
    assert (link.delivery, link.optional, link.repeatable) == (
        "triggered:phase",
        True,
        True,
    )


def test_a_draw_each_upkeep_loses_life_beside_it():
    link = _one("Phyrexian Arena")
    assert (link.delivery, link.repeatable, link.life_lost) == (
        "triggered:phase",
        True,
        True,
    )


def test_a_draw_spell_that_loses_life():
    assert _one("Night's Whisper").life_lost


def test_a_draw_for_each_is_counted():
    link = _one("The One Ring")
    assert (link.amount, link.amount_kind, link.counts) == (
        None,
        "counted",
        "CountersOn",
    )
    assert (link.delivery, link.tap) == ("activated", True)


def test_a_draw_of_x_says_x():
    link = _one("Pull from Tomorrow")
    assert (link.amount, link.amount_kind) == (None, "x")
    assert (link.discards, link.discard_when) == (1, "after")


@pytest.mark.parametrize("name", ["Opt", "Preordain"])
def test_a_cantrip_scries_then_draws_one(name):
    links = _links(name)
    assert sorted(link.route for link in links) == ["draw", "select"]
    draw = _route(name, "draw")
    scry = _route(name, "select")
    assert draw.amount == 1
    assert (scry.verb, scry.filters) == ("Scry", scry.amount)


# ── whose ──────────────────────────────────────────────────────────────────────


def test_each_players_draw_step_draw_is_everyones():
    """Howling Mine: "that player draws an additional card" — each player."""
    link = _one("Howling Mine")
    assert (link.whose, link.conditional) == ("each", True)
    assert gains_cards(link)


def test_a_target_players_draw_is_a_player_you_choose():
    link = _one("Sign in Blood")
    assert link.whose == "chosen"
    assert gains_cards(link)


def test_a_controller_draw_under_an_opponent_scope_is_the_opponents():
    """Deadpool, Trading Card: "Each other player draws a card", which phase
    writes as a ``Controller`` draw under ``player_scope: Opponent``."""
    link = _one("Deadpool, Trading Card")
    assert link.whose == "theirs"
    assert not gains_cards(link)
    assert gain_links(test_card("Deadpool, Trading Card")) == ()


def test_each_opponent_draws_then_you_draw_for_each():
    whose = sorted((link.whose, link.amount_kind) for link in _links("Cut a Deal"))
    assert whose == [("theirs", "fixed"), ("yours", "counted")]


def test_an_opponents_discard_is_not_your_hand():
    """Syphon Mind: "Each other player discards a card. You draw a card for
    each card discarded this way." The discards are the opponents'."""
    link = _route("Syphon Mind", "draw")
    assert (link.whose, link.discards, link.amount_kind) == ("yours", 0, "counted")
    # the opponents' discards: a discard link of theirs (each opponent, CR 701.9a)
    lost = _route("Syphon Mind", "discard")
    assert (lost.whose, lost.amount, lost.one_player) == ("theirs", 1, False)


def test_you_and_target_opponent_each_draw():
    link = _one("Loran of the Third Path")
    assert (link.whose, link.also) == ("yours", "opponent")


def test_a_countered_spells_controller_may_draw_and_you_draw():
    """Arcane Denial: its controller "may draw up to two cards at the beginning
    of the next turn's upkeep. / You draw a card at the beginning of the next
    turn's upkeep." Both delayed."""
    links = sorted(_links("Arcane Denial"), key=lambda link: link.whose)
    assert [(link.whose, link.amount, link.delivery) for link in links] == [
        ("controller_of", 2, "delayed"),
        ("yours", 1, "delayed"),
    ]
    assert links[0].up_to
    assert links[0].compensates
    assert not gains_cards(links[0])


def test_an_opponent_may_pay_to_stop_your_draw():
    """Rhystic Study: "you may draw a card unless that player pays {1}"."""
    link = _one("Rhystic Study")
    assert (link.opponent_decides, link.optional, link.repeatable) == (True, True, True)
    assert link.costs == ()


def test_an_opponent_who_chooses_whether_you_draw():
    link = _route("Palantír of Orthanc", "draw")
    assert (link.whose, link.opponent_decides) == ("yours", True)


# ── wheels ─────────────────────────────────────────────────────────────────────


def test_a_wheel_gives_up_the_hand_and_draws_seven():
    link = _one("Wheel of Fortune")
    assert (link.whose, link.amount, link.hand, link.per_discarded) == (
        "each",
        7,
        "graveyard",
        False,
    )
    assert link.filters is None


def test_a_wheel_that_draws_as_many_as_were_discarded():
    link = _one("Windfall")
    assert (link.hand, link.per_discarded, link.amount) == ("graveyard", True, None)


def test_a_wheel_that_shuffles_the_hand_in():
    assert _one("Midnight Clock").hand == "library"


# ── costs ──────────────────────────────────────────────────────────────────────


def test_a_draw_paid_in_life():
    link = _one("Greed")
    assert (link.life_paid, link.mana_in, link.repeatable) == (2, 1, True)
    assert "life" in link.costs


def test_a_rock_that_sacrifices_itself_to_draw():
    link = _one("Mind Stone")
    assert (link.spends_itself, link.repeatable, link.tap) == (True, False, True)
    assert "sacrifice:self" in link.costs
    assert not link.from_hand


@pytest.mark.parametrize("name", ["Village Rites", "Deadly Dispute"])
def test_a_draw_that_sacrifices_another_permanent(name):
    link = _one(name)
    assert "sacrifice:other" in link.costs
    assert not link.spends_itself
    assert link.discards == 0  # a permanent sacrificed is no card of the hand


def test_a_delayed_draw_after_a_look():
    link = _one("Mishra's Bauble")
    assert (link.route, link.delivery, link.spends_itself) == ("draw", "delayed", True)


# ── route: to_hand ─────────────────────────────────────────────────────────────


def test_a_dig_looks_at_seven_and_keeps_two():
    """The owner's ruling 3: a dig of N keeping K filters N - K."""
    link = _one("Dig Through Time")
    assert (link.route, link.looked, link.amount, link.filters) == ("to_hand", 7, 2, 5)


def test_a_tutor_to_hand_is_a_card_gained():
    link = _one("Demonic Tutor")
    assert (link.route, link.verb, link.amount, link.from_zone) == (
        "to_hand",
        "SearchLibrary",
        1,
        "Library",
    )
    assert gains_cards(link)


def test_a_tutor_to_the_top_is_selection_only():
    """The owner's ruling 6: Vampiric Tutor selects; Demonic Tutor gains.
    R14 (2026-12-02): the card it puts on top is one filtered card."""
    link = _one("Vampiric Tutor")
    assert (link.route, link.verb, link.filters) == ("select", "SearchLibrary", 1)
    assert selects_cards(link)
    assert not gains_cards(link)
    assert select_links(test_card("Vampiric Tutor")) == (link,)


def test_a_land_search_split_puts_one_into_your_hand():
    link = _one("Cultivate")
    assert (link.route, link.amount) == ("to_hand", 1)


def test_a_graveyard_return_to_hand():
    link = _one("Eternal Witness")
    assert (link.route, link.from_zone, link.whose, link.optional) == (
        "to_hand",
        "Graveyard",
        "yours",
        True,
    )
    assert (link.delivery, link.repeatable) == ("triggered:enters", False)


def test_a_return_of_up_to_three_land_cards():
    links = _links("Life from the Loam")
    spell = next(link for link in links if link.delivery == "spell")
    assert (spell.amount, spell.amount_kind, spell.up_to) == (3, "up_to", True)


def test_a_wish_from_outside_the_game():
    link = _one("Burning Wish")
    assert (link.route, link.from_zone) == ("to_hand", "Outside")


def test_an_explore_puts_a_land_into_your_hand_by_its_own_rule():
    """CR 701.44a: a land card revealed goes into the hand. The land is the
    explore's own rule (the number reads it at the deck's land share), not a
    condition: Jadelight Ranger's explores carry none."""
    links = _links("Jadelight Ranger")
    assert len(links) == 2
    for link in links:
        assert (link.route, link.verb, link.conditional, link.looked) == (
            "to_hand",
            "Explore",
            False,
            1,
        )


def test_a_pile_split_is_the_smaller_half():
    link = _one("Fact or Fiction")
    assert (link.route, link.amount, link.amount_kind) == ("to_hand", 2, "fixed")


# ── route: play ────────────────────────────────────────────────────────────────


def test_an_impulse_for_this_turn():
    link = _route("Jeska's Will", "play")
    assert (link.amount, link.from_zone, link.window, link.play_mode, link.free) == (
        3,
        "Exile",
        "turn",
        "play",
        False,
    )
    assert link.mode == 1  # the second mode of "Choose one"


def test_an_activated_impulse_that_sacrifices_a_treasure():
    link = _one("Professional Face-Breaker")
    assert (link.window, link.repeatable, link.delivery) == ("turn", True, "activated")
    assert "sacrifice:token" in link.costs  # "Sacrifice a Treasure" (CR 111.10a)


def test_a_free_cast_while_the_trigger_resolves_from_each_library():
    link = _one("Etali, Primal Storm")
    assert (link.window, link.free, link.play_mode, link.source) == (
        "resolving",
        True,
        "cast",
        "each",
    )


def test_an_impulse_from_an_opponents_library():
    link = _route("Ragavan, Nimble Pilferer", "play")
    assert link.window == "turn"
    assert link.source != ""  # "that player's library"


def test_a_dig_with_an_exiled_card_to_play():
    links = sorted(_links("Expressive Iteration"), key=lambda link: link.route)
    assert [(link.route, link.amount) for link in links] == [
        ("play", 1),
        ("to_hand", 1),
    ]
    assert links[0].play_mode == "play"


def test_a_card_exiled_face_down_from_an_opponents_library():
    link = _one("Gonti, Lord of Luxury")
    assert (link.route, link.window, link.source) == ("play", "none", "theirs")


def test_a_play_from_the_top_of_the_library_is_a_static():
    link = _one("Bolas's Citadel")
    assert (link.route, link.delivery, link.repeatable, link.window) == (
        "play",
        "static",
        True,
        "none",
    )
    assert (link.from_zone, link.narrowed) == ("Library", False)
    assert link.costs == ("life",)


def test_a_play_of_lands_from_the_top_is_narrowed():
    (link,) = [link for link in _links("Courser of Kruphix") if link.route == "play"]
    assert link.narrowed


def test_cascade_is_a_free_cast_from_exile():
    """CR 702.85a: "You may cast that card without paying its mana cost"."""
    (link,) = [link for link in _links("Bloodbraid Elf") if link.verb == "Cascade"]
    assert (link.route, link.free, link.window, link.rule) == (
        "play",
        True,
        "resolving",
        "CR 702.85a",
    )


# ── route: token ───────────────────────────────────────────────────────────────


def test_investigate_makes_a_clue_on_each_landfall():
    link = _one("Tireless Tracker")
    assert (link.route, link.verb, link.rule) == ("token", "Clue", "CR 111.10f + 111.2")
    assert (link.delivery, link.repeatable) == ("triggered:enters", True)
    assert gains_cards(link)


def test_a_blood_token_maker():
    (link,) = [link for link in _links("Glass-Cast Heart") if link.verb == "Blood"]
    assert (link.route, link.rule, link.repeatable) == (
        "token",
        "CR 111.10g + 111.2",
        True,
    )
    assert CARD_TOKENS["Blood"].discards == 1


def test_maps_for_the_destroyed_permanents_controller():
    link = _one("Get Lost")
    assert (link.route, link.verb, link.amount, link.whose) == (
        "token",
        "Map",
        2,
        "controller_of",
    )


def test_a_map_on_entering():
    link = _one("Spyglass Siren")
    assert (link.verb, link.whose, CARD_TOKENS["Map"].explores) == (
        "Map",
        "yours",
        True,
    )


@pytest.mark.parametrize("name", ["Gilded Goose", "Smothering Tithe"])
def test_food_and_treasure_are_no_card_links(name):
    assert _links(name) == ()


# ── route: select ──────────────────────────────────────────────────────────────


def test_scry_alone_is_selection():
    link = _one("Viscera Seer")
    assert (link.route, link.verb, link.amount, link.filters) == (
        "select",
        "Scry",
        1,
        1,
    )
    assert "sacrifice:other" in link.costs
    assert selects_cards(link)
    assert not gains_cards(link)


def test_a_temples_scry_on_entering():
    link = _one("Temple of Mystery")
    assert (link.route, link.delivery, link.repeatable) == (
        "select",
        "triggered:enters",
        False,
    )


def test_look_and_reorder_then_draw():
    """Ponder: "Look at the top three cards of your library, then put them
    back in any order. … Draw a card." (CR 701.20e)."""
    select = _route("Ponder", "select")
    draw = _route("Ponder", "draw")
    assert (select.verb, select.amount, select.filters) == ("Dig", 3, 3)
    assert draw.amount == 1


def test_a_look_at_another_players_top_card_put_on_the_bottom():
    (link,) = [
        link for link in _links("Jace, the Mind Sculptor") if link.route == "select"
    ]
    assert (link.whose, link.delivery) == ("chosen", "loyalty")
    brainstorm = _route("Jace, the Mind Sculptor", "draw")
    assert (brainstorm.amount, brainstorm.returned) == (3, 2)


# ── replacements ───────────────────────────────────────────────────────────────


def test_a_replacement_that_draws_two_instead():
    link = _one("Alhammarret's Archive")
    assert (link.delivery, link.replaces, link.replaces_whose, link.amount) == (
        "replacement",
        "Draw",
        "yours",
        2,
    )


def test_a_replacement_of_an_opponents_draw_that_draws_for_you():
    link = _one("Notion Thief")
    assert (link.whose, link.replaces_whose) == ("yours", "theirs")


def test_dredge_returns_the_card_in_place_of_a_draw():
    """CR 702.52a: "if you would draw a card, you may instead mill N cards and
    return this card from your graveyard to your hand"."""
    link = next(
        link for link in _links("Life from the Loam") if link.delivery == "replacement"
    )
    assert (link.route, link.from_zone, link.replaces) == (
        "to_hand",
        "Graveyard",
        "Draw",
    )


def test_abundance_reveals_until_in_place_of_a_draw():
    link = _one("Abundance")
    assert (link.route, link.verb, link.replaces) == ("to_hand", "RevealUntil", "Draw")


def test_a_draw_given_up_for_another_effect_is_no_link():
    """Words of Wind: ``CreateDrawReplacement`` is an unread row."""
    assert _links("Words of Wind") == ()
    assert "CreateDrawReplacement" in UNREAD_DRAW_EFFECTS


# ── modes, gifts, keywords ─────────────────────────────────────────────────────


def test_a_modal_spells_draw_mode_says_its_mode():
    link = _one("Prismari Command")
    assert (link.whose, link.mode, link.discards) == ("chosen", 1, 2)


def test_a_modal_triggers_mode_is_its_own_body():
    """Rankle, Master of Pranks: each mode resolves apart; the discard mode is
    not the draw mode's rummage."""
    link = _route("Rankle, Master of Pranks", "draw")
    assert (link.whose, link.mode, link.discards) == ("each", 1, 0)
    # the discard mode: a discard link of its own, every player's
    lost = _route("Rankle, Master of Pranks", "discard")
    assert (lost.whose, lost.mode, lost.amount) == ("each", 0, 1)


def test_a_gift_of_a_card_goes_to_an_opponent():
    """CR 702.174e: "The chosen player draws a card"; 702.174a: an opponent, "As an
    additional cost to cast this spell, you may choose an opponent.": the
    controller's own option, no condition (record fixes, part one, fix 2)."""
    gift = next(
        link for link in _links("Peerless Recycling") if link.verb == "GiftDelivery"
    )
    assert (gift.whose, gift.conditional, gift.optional) == ("theirs", False, True)
    assert not gains_cards(gift)
    assert any(gains_cards(link) for link in _links("Peerless Recycling"))


# ── nothing to read ────────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", ["Lightning Bolt", "Counterspell", "Grizzly Bears"])
def test_a_card_that_draws_nothing_has_no_links(name):
    assert _links(name) == ()
    assert gain_links(test_card(name)) == ()
    assert select_links(test_card(name)) == ()


def test_the_links_are_memoized_per_tree():
    from mtg_utils._card_ir.trees import trees_for

    (tree,) = trees_for(test_card("Brainstorm"))
    assert draws.draw_links(tree) is draws.draw_links(tree)


# ── fixes from the differences against the role ────────────────────────────────


@pytest.mark.parametrize(
    ("name", "replaces"), [("Lich", "GainLife"), ("Eligeth, Crossroads Augur", "Scry")]
)
def test_a_replacement_of_another_event_that_draws(name, replaces):
    """A replacement's body is read whatever event it replaces: "If you would
    gain life, draw that many cards instead" (Lich)."""
    link = _one(name)
    assert (link.route, link.delivery, link.replaces, link.amount_kind) == (
        "draw",
        "replacement",
        replaces,
        "counted",
    )


def test_a_search_of_a_library_and_graveyard_is_one_link():
    """Auditore Ambush's "searches their library and/or graveyard … and puts it
    into their hand": one search, its puts read with it."""
    link = _one("Auditore Ambush")
    assert (link.route, link.verb, link.whose, link.mode) == (
        "to_hand",
        "SearchLibrary",
        "chosen",
        1,
    )


def test_a_search_each_player_makes_is_everyones():
    link = _one("Weird Harvest")
    assert (link.whose, link.amount_kind) == ("each", "x")


def test_an_opponents_draw_of_the_hand_they_lost_is_theirs():
    """Elder Brain: "exile all cards from that player's hand, then they draw
    that many cards". Kept as a fact (the owner's ruling 2); the play of the
    exiled cards from that hand is an unread gap (a play from exile of cards
    not taken from a library)."""
    (link,) = [link for link in _links("Elder Brain") if link.route == "draw"]
    assert link.whose == "theirs"
    assert gain_links(test_card("Elder Brain")) == ()


def test_an_aftermath_half_has_no_tree():
    """phase carries no tree for an aftermath card's second half (Commit //
    Memory's "Each player shuffles their hand and graveyard into their
    library, then draws seven cards"): no link, a gap in the backlog. This
    fails once phase types the half, so the read can be checked."""
    assert _links("Commit // Memory") == ()


@pytest.mark.parametrize("name", ["Underworld Connections", "Ocular Halo"])
def test_a_draw_an_aura_hands_its_permanent_is_the_chosen_ones(name):
    """ "Enchanted land has '{T}, Pay 1 life: Draw a card.'" The role's IR walk
    does not see an ability a card hands out; the link reads it, its "you" the
    controller of the permanent the Aura's controller enchants."""
    link = _one(name)
    assert (link.route, link.delivery, link.whose, link.repeatable) == (
        "draw",
        "granted:activated",
        "chosen",
        True,
    )
    assert gains_cards(link)


# ── fixes from the independent review (2026-12-01) ─────────────────────────────


def test_an_investigate_by_the_removed_permanents_controller_is_theirs():
    """Fateful Absence: "Destroy target creature or planeswalker. Its
    controller investigates." The investigate's wrapper names the player
    (``player_scope: ParentObjectTargetController``): a consolation, out of the
    gaining label (the owner's ruling 2)."""
    link = _one("Fateful Absence")
    assert (link.verb, link.whose, link.compensates) == ("Clue", "controller_of", True)
    assert not gains_cards(link)


def test_an_investigate_for_each_is_counted():
    """Declaration in Stone: "That player investigates for each nontoken
    creature exiled this way" (a ``repeat_for`` on the wrapper)."""
    link = _one("Declaration in Stone")
    assert (link.whose, link.amount, link.amount_kind) == (
        "controller_of",
        None,
        "counted",
    )


def test_an_attacking_opponents_draw_is_theirs():
    """Coveted Jewel: "Whenever one or more creatures an opponent controls
    attack you and aren't blocked, that player draws three cards": the
    attacking player, an opponent (``reads.triggering_actor_side``). "That
    player gains control of Coveted Jewel" too, so the trigger does not
    repeat for you (``reads.unit_repeats``)."""
    (link,) = [
        link for link in _links("Coveted Jewel") if link.delivery != "triggered:enters"
    ]
    assert (link.whose, link.amount) == ("theirs", 3)
    assert not link.repeatable
    assert not gains_cards(link)


def test_whichever_player_attacks_draws():
    """Breena, the Demagogue: "Whenever a player attacks one of your
    opponents, … that attacking player draws a card": any player who attacks,
    you among them."""
    link = _one("Breena, the Demagogue")
    assert link.whose == "each"
    assert gains_cards(link)


def test_two_target_players_search():
    """Scheming Symmetry: "Choose two target players. Each of them searches
    their library for a card, then shuffles and puts that card on top.\""""
    link = _one("Scheming Symmetry")
    assert (link.route, link.whose) == ("select", "chosen")


def test_a_card_exiled_from_your_library_comes_back_to_your_hand():
    """Necropotence: "Exile the top card of your library face down. Put that
    card into your hand at the beginning of your next end step.\""""
    link = _one("Necropotence")
    assert (link.route, link.whose, link.from_zone, link.delivery) == (
        "to_hand",
        "yours",
        "Exile",
        "delayed",
    )
    assert (link.life_paid, link.costs) == (1, ("life",))


def test_memory_jar_exiles_each_hand_and_discards_the_seven_later():
    """Memory Jar: "Each player exiles all cards from their hand face down and
    draws seven cards. At the beginning of the next end step, each player
    discards their hand and returns to their hand each card they exiled this
    way.\""""
    draw = _route("Memory Jar", "draw")
    assert (draw.whose, draw.amount, draw.hand, draw.discarded_later) == (
        "each",
        7,
        "exile",
        True,
    )
    back = _route("Memory Jar", "to_hand")
    assert (back.whose, back.from_zone, back.hand, back.delivery) == (
        "each",
        "Exile",
        "graveyard",
        "delayed",
    )


@pytest.mark.parametrize("name", ["Court of Cunning", "Palace Jailer"])
def test_becoming_the_monarch_is_a_draw_each_end_step(name):
    """CR 726.2: "At the beginning of the monarch's end step, that player draws
    a card." The link is the becoming; the title says the draw repeats while
    it is held."""
    (link,) = [link for link in _links(name) if link.verb == "BecomeMonarch"]
    assert (link.route, link.whose, link.title, link.rule) == (
        "draw",
        "yours",
        "monarch",
        "CR 726.2",
    )
    assert gains_cards(link)


def test_an_opponent_splits_a_search_and_the_rest_go_to_hand():
    """Gifts Ungiven: "Search your library for up to four cards … Target
    opponent chooses two of those cards. Put the chosen cards into your
    graveyard and the rest into your hand.\""""
    link = _one("Gifts Ungiven")
    assert (link.route, link.looked, link.amount, link.filters, link.chooser) == (
        "to_hand",
        4,
        2,
        2,
        "opponent",
    )


def test_one_of_three_searched_cards_goes_to_hand():
    link = _one("Intuition")
    assert (link.looked, link.amount, link.filters) == (3, 1, 2)


def test_a_pile_an_opponent_picks_is_from_the_library():
    link = _one("Curator of Destinies")
    assert (link.route, link.from_zone, link.whose, link.looked, link.amount) == (
        "to_hand",
        "Library",
        "yours",
        2,  # half of the five, rounded down: no choice of yours among them
        2,
    )
    assert (link.chooser, link.filters) == ("opponent", 0)


def test_graveyard_cards_chosen_then_returned():
    """Deliver Unto Evil: "Choose up to four target cards in your graveyard. If
    you control a Bolas planeswalker, return those cards to your hand.\""""
    (link,) = [link for link in _links("Deliver Unto Evil") if link.route == "to_hand"]
    assert (link.from_zone, link.amount, link.up_to, link.conditional) == (
        "Graveyard",
        4,
        True,
        True,
    )


def test_a_pile_split_filters_none():
    link = _one("Fact or Fiction")
    assert (link.looked, link.amount, link.filters) == (2, 2, 0)


def test_a_dig_of_x_names_no_filtered_count():
    link = _one("Memory Deluge")
    assert (link.amount, link.looked, link.filters) == (2, None, None)


def test_an_ability_an_aura_hands_out_keeps_its_life_cost():
    link = _one("Underworld Connections")
    assert (link.life_paid, link.costs) == (1, ("tap", "life"))


def test_an_ability_an_aura_hands_out_keeps_its_discard():
    link = _one("Tin Street Market")
    assert (link.discards, link.discard_when, link.filters) == (1, "cost", 1)


def test_reveal_until_then_cast_is_one_play():
    """Treasure Keeper: "reveal cards … until you reveal a nonland card with
    mana value 3 or less. You may cast that card without paying its mana
    cost": one play link, no move to hand beside it."""
    (link,) = _links("Treasure Keeper")
    assert (link.route, link.free, link.window) == ("play", True, "resolving")


def test_a_flashback_cost_is_not_the_hand_casts():
    """Deep Analysis: "Flashback—{1}{U}, Pay 3 life" is another way to cast it
    (``ConceptNode.cost_surface: keyword``)."""
    link = _one("Deep Analysis")
    assert (link.life_paid, link.costs) == (None, ())


def test_a_spell_with_two_abilities_and_no_modes_has_no_mode():
    assert _one("Summoner's Pact").mode is None


def test_a_draw_of_that_many_counts_what_left_the_hand():
    link = _one("Teferi's Puzzle Box")
    assert (link.hand, link.per_discarded, link.counts) == (
        "library",
        True,
        "EventContextAmount",
    )


def test_maps_for_a_destroyed_permanents_controller_are_a_consolation():
    """Get Lost: "Destroy target creature, enchantment, or planeswalker. Its
    controller creates two Map tokens." Any player's permanent, so aimed at
    your own the Maps are yours: the own-target view, not the row's (the
    owner's decision of 2026-12-01)."""
    link = _one("Get Lost")
    assert (link.whose, link.compensates, link.target_side, link.amount) == (
        "controller_of",
        True,
        "any",
        2,
    )
    assert not gains_cards(link)
    assert gains_cards_by_own_target(link)
    assert gain_links(test_card("Get Lost")) == ()
    assert own_target_gain_links(test_card("Get Lost")) == (link,)


def test_a_tuck_whose_owner_draws_two_can_be_aimed_at_your_own():
    """Oblation: "The owner of target nonland permanent shuffles it into
    their library, then draws two cards." Any player's permanent."""
    link = _one("Oblation")
    assert (link.compensates, link.target_side, link.amount) == (True, "any", 2)
    assert gains_cards_by_own_target(link)
    assert not gains_cards(link)


def test_a_consolation_for_an_opponents_permanent_is_in_no_view():
    """King Solomon's Frogs: "exile up to one target permanent that player
    [each opponent] controls … its controller draws a card": only an
    opponent's permanent, never your gain."""
    (link,) = [link for link in _links("King Solomon's Frogs") if link.compensates]
    assert link.target_side == "opponents"
    assert not gains_cards(link)
    assert not gains_cards_by_own_target(link)


def test_a_target_players_draw_is_in_the_row_view():
    link = _one("Sign in Blood")
    assert gains_cards(link)
    assert not gains_cards_by_own_target(link)


def test_the_watched_creatures_controller_draws():
    """Fecundity: "Whenever a creature dies, that creature's controller may
    draw a card": whoever's creature it is (``reads.instruction_player`` on a
    trigger's first instruction), every player, you among them."""
    link = _one("Fecundity")
    assert (link.whose, link.compensates) == ("each", False)
    assert gains_cards(link)


def test_a_target_creature_of_either_side_connives_for_a_chosen_player():
    link = _one("Raffine, Scheming Seer")
    assert (link.verb, link.whose) == ("Connive", "chosen")


# ── the review's second round (2026-12-01) ─────────────────────────────────────


def test_another_players_attack_draw_is_theirs():
    """Firemane Commando: "Whenever another player attacks with two or more
    creatures, they draw a card …": phase leaves the attacker fields empty and
    names the attacking player on ``valid_target`` (``YouAttack`` mode, an
    opponent)."""
    links = sorted(_links("Firemane Commando"), key=lambda link: link.whose)
    assert [link.whose for link in links] == ["theirs", "yours"]
    assert not gains_cards(links[0])


@pytest.mark.parametrize("name", ["Elemental Teachings", "Emergent Ultimatum"])
def test_a_split_search_whose_rest_does_not_go_to_hand_gains_no_card_to_hand(name):
    """Elemental Teachings puts "the rest onto the battlefield tapped";
    Emergent Ultimatum lets you "cast the other cards": no put to a hand, so no
    move to hand (each put's own destination decides)."""
    assert [link for link in _links(name) if link.route == "to_hand"] == []


def test_the_chooser_is_as_phase_types_it():
    """Intuition's text says "Target opponent chooses one"; phase types the
    choice's chooser as the controller, read as typed and listed in the
    backlog. A pick by you keeps the count of the pick."""
    link = _one("Intuition")
    assert (link.chooser, link.amount, link.looked, link.filters) == ("you", 1, 3, 2)


def test_an_opponents_split_with_one_put_reads_the_smaller_half():
    """Murmurs from Beyond ("An opponent chooses one of them. Put that card into
    your graveyard and the rest into your hand") and Steam Augury (a pile into
    your hand) are typed alike: a choice by an opponent, one put to a hand. The
    count (``draws._own_count``) is the smaller half, a floor for Murmurs."""
    for name, half in (("Murmurs from Beyond", 1), ("Steam Augury", 2)):
        link = _one(name)
        assert (link.route, link.chooser, link.amount, link.filters) == (
            "to_hand",
            "opponent",
            half,
            0,
        )


def test_a_damage_sources_controller_draws_in_the_own_target_view():
    """Swans of Bryn Argoll: "The source's controller draws cards equal to the
    damage prevented": any player's source, your own included."""
    link = _one("Swans of Bryn Argoll")
    assert (link.whose, link.target_side, link.compensates) == (
        "controller_of",
        "any",
        False,
    )
    assert gains_cards_by_own_target(link)


def test_an_opponents_graveyard_card_owner_draws_in_no_view():
    """Deadly Cover-Up's draws go to the owner of "a card from an opponent's
    graveyard": the nearest object the ability names, not its sweep."""
    link = _one("Deadly Cover-Up")
    assert link.target_side == "opponents"
    assert not gains_cards_by_own_target(link)


def test_a_revealed_card_exiled_after_is_no_card_gained():
    """Sibylline Soothsayer exiles the card it reveals (the correction layer
    writes the kept card's destination)."""
    assert gain_links(test_card("Sibylline Soothsayer")) == ()


def test_reveal_until_three_keeps_three():
    """Fathom Trawl: "until you reveal three nonland cards. Put the nonland
    cards revealed this way into your hand.\""""
    (link,) = [link for link in _links("Fathom Trawl") if link.route == "to_hand"]
    assert link.amount == 3


# ── the unread shapes, pinned (each fails once its reading changes) ────────────

#: ``UNREAD_SHAPES`` row -> the test that pins its reading on its named cards.
_PINNED_SHAPES = {
    "a reveal-until with nothing after it": "test_unread_reveal_until_default_pin",
    "a choice by another player with one put after it": "test_unread_split_pin",
    "a chooser typed as the controller": "test_unread_chooser_pin",
}


def test_every_unread_shape_is_pinned():
    assert set(_PINNED_SHAPES) == set(UNREAD_SHAPES)


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name", ["Kaboom!", "Chaos Mutation", "Chaotic Transformation"]
)
def test_unread_reveal_until_default_pin(name):
    """A reveal-until with nothing after it reads as a card to hand (phase's
    default ``kept_destination``), though these cards cast it or put it onto
    the battlefield."""
    moves = [
        link
        for link in _links(name)
        if link.route == "to_hand" and link.verb == "RevealUntil"
    ]
    assert moves, (
        f"UNREAD_SHAPES reveal-until default: RETIRE-READY — {name} no longer "
        "reads a move to hand; check the read and update or delete the row."
    )


@pytest.mark.retirement_canary
def test_unread_split_pin():
    """Murmurs from Beyond is really 2 to hand and 1 filtered; typed like Steam
    Augury's pile, it reads the smaller half: one, a floor."""
    link = _one("Murmurs from Beyond")
    assert link.amount == 1, (
        "UNREAD_SHAPES split: RETIRE-READY — Murmurs from Beyond reads a count; "
        "check it is 2 kept, 1 filtered, and update or delete the row."
    )


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Intuition", "The Celestial Toymaker"])
def test_unread_chooser_pin(name):
    """ "Target opponent chooses" / "Defending player chooses" carry phase's
    chooser ``Controller``: read as ``you``."""
    (link,) = [link for link in _links(name) if link.chooser]
    assert link.chooser == "you", (
        f"UNREAD_SHAPES chooser: RETIRE-READY — {name}'s chooser now reads "
        f"{link.chooser!r}; update or delete the row."
    )


@pytest.mark.parametrize("name", ["Horn of Greed", "Glademuse"])
def test_a_trigger_watching_any_player_gives_each_player_the_draw(name):
    """ "Whenever a player plays a land, that player draws a card" (Horn of
    Greed): phase writes no ``valid_target`` for "a player" (``Controller`` is
    "you" — Beast Whisperer; ``Opponent`` "an opponent" — Rhystic Study), so
    the draw is each player's, yours included."""
    link = _one(name)
    assert link.whose == "each"
    assert gains_cards(link)


def test_its_controller_after_a_payment_is_the_watched_creatures():
    """Gix, Yawgmoth Praetor: "Whenever a creature deals combat damage to one of
    your opponents, its controller may pay 1 life. If they do, they draw a
    card": a payment before the draw names no object, so "its controller" is
    the attacking creature's: each player's."""
    (link,) = [link for link in _links("Gix, Yawgmoth Praetor") if link.verb == "Draw"]
    assert (link.whose, link.target_side) == ("each", "")


# ── exclusive outcomes of one ability (the owner's ruling R13, 2026-12-02) ──────


def _arms(link: DrawLink) -> tuple[tuple[str, str, float | None], ...]:
    return tuple((b.kind, b.arm, b.share) for b in link.branch)


def test_a_die_tables_rows_carry_their_share_of_the_die():
    """Contact Other Plane, "Roll a d20. 1—9 | Draw two cards. 10—19 | Scry 2,
    then draw two cards. 20 | Scry 3, then draw three cards.": each row's
    links sit in its row, at the faces it covers over twenty (CR 706.1a,
    706.3a)."""
    rows = sorted(_arms(link) for link in _links("Contact Other Plane"))
    assert rows == [
        (("die", "0", 0.45),),
        (("die", "1", 0.5),),
        (("die", "1", 0.5),),
        (("die", "2", 0.05),),
        (("die", "2", 0.05),),
    ]


def test_an_instead_and_the_instruction_it_replaces_are_two_arms():
    """Fblthp, the Lost: "draw a card. If it entered from your library …,
    draw two cards instead": the one card the rest arm, the two the arm its
    condition gives; the condition not the controller's own."""
    arms = {link.amount: _arms(link) for link in _links("Fblthp, the Lost")}
    assert arms == {1: (("instead", "rest", None),), 2: (("instead", "taken", None),)}
    assert {b.own for link in _links("Fblthp, the Lost") for b in link.branch} == {
        False
    }


def test_an_instead_chain_is_its_arm_and_a_new_sentence_is_not():
    """Spirit Water Revival's "instead shuffle …, draw seven cards" is all the
    arm its paid cost gives (its condition the controller's own); Take the
    Fall's "Draw a card." after its "instead" is a sentence of its own
    (phase's ``SequentialSibling``): in no arm."""
    arms = {link.amount: _arms(link) for link in _links("Spirit Water Revival")}
    assert arms == {2: (("instead", "rest", None),), 7: (("instead", "taken", None),)}
    (seven,) = [link for link in _links("Spirit Water Revival") if link.amount == 7]
    assert seven.branch[0].own
    (draw,) = [link for link in _links("Take the Fall") if link.verb == "Draw"]
    assert draw.branch == ()


def test_an_instruction_an_instead_asks_about_resolves_in_both_arms():
    """Lukka, Wayward Bonder: "You may discard a card. If you do, draw a card.
    If a creature card was discarded this way, draw two cards instead": the
    discard happens either way, so both draws net it."""
    draws_ = [
        link
        for link in _links("Mila, Crafty Companion // Lukka, Wayward Bonder")
        if link.card == "Lukka, Wayward Bonder"
    ]
    assert {(link.amount, link.discards) for link in draws_} == {(1, 1), (2, 1)}


def test_an_if_you_dont_is_an_arm_against_the_instruction_it_asks_about():
    """Inscribed Tablet: "Put a land card from among them into your hand …
    If you didn't put a card into your hand this way, draw a card"."""
    arms = {link.verb: _arms(link) for link in _links("Inscribed Tablet")}
    assert arms == {
        "Dig": (("if_not", "rest", None),),
        "Draw": (("if_not", "taken", None),),
    }


def test_an_if_you_donts_chain_to_a_new_sentence_is_its_arm():
    """Covenant of Minds: "If they don't, put those cards into your graveyard
    and draw five cards": the draw chained after the put (no new sentence)
    is in the "if you don't" arm, as an "instead"'s chain is."""
    (link,) = _links("Covenant of Minds")
    assert _arms(link) == (("if_not", "taken", None),)


def test_a_search_takes_the_outcome_of_the_put_that_decides_it():
    """Distant Memories: the search sits in no outcome, its put into a hand
    ("Any opponent may have you put that card into your hand") is the rest
    of the "If no player does, you draw three cards"."""
    arms = {link.verb: _arms(link) for link in _links("Distant Memories")}
    assert arms == {
        "SearchLibrary": (("if_not", "rest", None),),
        "Draw": (("if_not", "taken", None),),
    }


def test_several_coin_flips_are_a_half_each_flip():
    """Yusri, Fortune's Flame: "choose a number between 1 and 5. Flip that
    many coins. For each flip you win, draw a card": the win's arm at a half
    (CR 705.1), drawn as many times as the most it can choose (the owner's
    ruling G12 of 2026-12-02: a count the player chooses reads the best for
    the thing counted, five flips)."""
    (link,) = _links("Yusri, Fortune's Flame")
    assert _arms(link) == (("flip", "win_effect", 0.5),)
    assert link.branch[0].times == 5
    assert not link.conditional


def test_a_single_coin_flip_is_a_half_not_a_condition():
    """Winter Sky: "Flip a coin. … If you lose the flip, each player draws a
    card": the draw is the loss's arm at a half (CR 705.1: "equal likelihood
    that either side lands face up"), with no other condition."""
    (link,) = _links("Winter Sky")
    assert _arms(link) == (("flip", "lose_effect", 0.5),)
    assert not link.conditional


def test_a_will_of_the_council_votes_arms_and_a_council_dilemma_none():
    """Sail into the West (will of the council: the choice with more votes
    happens) has an arm a choice; Tivit's council's dilemma (each vote has
    its effect) has none."""
    kinds = {_arms(link)[0][:2] for link in _links("Sail into the West")}
    assert kinds == {("vote", "0"), ("vote", "1")}
    assert all(link.branch == () for link in _links("Tivit, Seller of Secrets"))


def test_a_trigger_on_casting_the_card_itself_goes_off_once():
    """Kozilek, Butcher of Truth: "When you cast this spell, draw four cards"
    triggers as the card becomes cast (CR 601.2i), once a cast."""
    (link,) = _links("Kozilek, Butcher of Truth")
    assert (link.delivery, link.own_moment, link.repeatable) == (
        "triggered:cast_spell",
        True,
        False,
    )


def test_a_trigger_on_cycling_the_card_rides_on_its_cycling():
    """Krosan Tusker: the cycling draw and "When you cycle Krosan Tusker, you
    may search …" are one cycle (its rulings): one unit, one key, its mana."""
    cycle, search = sorted(_links("Krosan Tusker"), key=lambda link: not link.cycling)
    assert cycle.cycling
    assert search.delivery == "triggered:cycled"
    assert (search.unit, search.ability, search.mana_in) == (
        cycle.unit,
        cycle.ability,
        cycle.mana_in,
    )


def test_a_sagas_chapters_carry_their_number():
    """The Mirari Conjecture: chapters I and II return a card (CR 715.2b)."""
    assert sorted(link.chapter for link in _links("The Mirari Conjecture")) == [1, 2]
