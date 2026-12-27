"""The card-draw number (``_analysis.links.draw_impact``) on real cards
(ADR-0056), on the real boards: the cards a card is expected to gain its
controller over a game. Each card's value is worked by hand from its text and
the general inputs file (``data/general_inputs.json``: the one delivered share
0.95, a token's share cracked 0.6983, the cycled share 0.3125, the
cast-trigger rates, the one condition value 0.70) by the board's own arrival and
stay, and the number must fall within a two-sided range around it. The
figures in the comments are LIMITED's (a 3-mana sorcery cast 0.7628 a seen
copy, a 1-drop creature 0.9017, and so on: ``impact.cast_by``)."""

from __future__ import annotations

import ast
import dataclasses
import hashlib
import inspect
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import draw_impact
from mtg_utils._analysis.links.boost_impact import event_rates
from mtg_utils._analysis.links.cost_impact import own_cast_rates_input
from mtg_utils._analysis.links.draw_impact import (
    Cards,
    DrawDeck,
    cards_gained,
    counted_links,
    held_back,
    input_status,
    inputs,
    link_draws,
)
from mtg_utils._analysis.links.draw_impact import (
    draw_impact as card_draw_impact,
)
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import (
    BOARDS,
    BRAWL,
    COMMANDER,
    LIMITED,
    arrival_class,
    arrival_profiles,
    cast_by,
    once_after,
    printed_value,
    stays_as,
    turn_weights,
)
from mtg_utils._card_ir.crosswalk.reads import cast_trigger_breadth
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

ALL = [LIMITED, BRAWL, COMMANDER]

#: A two-sided range around a value worked by hand.
WITHIN = 0.005


def _fig(*path):
    node = inputs()
    for key in path:
        node = node[key]
    return node


DELIVERED = _fig("delivered_share", "value")
QUARTER = _fig("stated", "filtered_card", "value")
TOKEN = _fig("token_cracked", "value")
CYCLED = _fig("cycled", "nonland", "value")
COND = _fig("condition", "value")


def _gained(name: str, board, **kwargs) -> float:
    return cards_gained(test_card(name), board, **kwargs)


def _cast(mana_value: float, board, stays="spell") -> float:
    """The share of seen copies cast, by the board's own arrival."""
    return cast_by(mana_value, board, stays)


def _by_arrival(mana_value, board, stays, worth) -> float:
    """``worth(turn)`` summed over the turns a one-shot is cast on, each by
    its share of seen copies (the board's arrival) and the games reaching it."""
    return sum(
        share * board.reaches[turn] * worth(turn)
        for turn, share in board.arrival.turns(
            mana_value, board.reaches, arrival_class(stays)
        )
        if turn < len(board.reaches)
    )


def _hand(turn: int) -> float:
    return _fig("hand_by_turn", "value")[str(min(max(turn, 1), 15))]


# ── the data file ─────────────────────────────────────────────────────────────


def test_the_data_file_is_the_scripts_byte_for_byte():
    """``data/general_inputs.json`` is the output of
    ``impact/general_inputs.py`` (slice C, over E37's re-derived
    ``impact/e37/draws.json``; slice 2b stated the condition's unit gap in
    its ``reads_rule``), copied unchanged but for ``their_choice`` and
    ``card_to_discard`` (``impact/counts3-b/make_*.py``) and ``given_up``
    (``impact/mend-body-step/given_up.py``) and ``cycled.nonland.cast``
    (``impact/mend-hand-and-words/cast_share.py``) and ``food_eaten``
    (``impact/mend-known-top/write_foods.py``, then
    ``impact/mend-next-84/write_foods.py``): its digest is pinned."""
    raw = files("mtg_utils").joinpath("data/general_inputs.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "81eee19abbcc60ae506e0ee815f2a9fe63d9db176d61123724deba752c75de20"
    )


def test_the_general_inputs():
    """The values the brief names (the owner's rulings G5 and G6 of
    2026-12-02): one delivered share, stated; a token's share cracked and the
    cycled shares measured on limited; every entry says what it is per, its
    population and its source."""
    assert DELIVERED == 0.95
    assert TOKEN == 0.6983
    assert CYCLED == 0.3125
    assert _fig("cycled", "land", "value") == 0.0604
    assert _fig("cycled", "nonland", "cast", "value") == 0.4787
    fields = ("per", "population", "source", "status", "boards")

    def walk(node: dict, path: str, held: dict) -> None:
        held = {**held, **{f: node[f] for f in fields if f in node}}
        if "value" in node:
            assert set(fields) <= set(held), (path, set(fields) - set(held))
        for key, child in node.items():
            if isinstance(child, dict) and key not in ("checks", "boards"):
                walk(child, f"{path}/{key}", held)

    for name, entry in inputs().items():
        walk(entry, name, {})


def test_the_code_holds_no_input_number_of_its_own():
    """Every number the card-draw number reads comes from the data file or the
    ``Board``: the module's only numeric literals are 0 and 1."""
    tree = ast.parse(inspect.getsource(draw_impact))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


def _entry(path: list[str]) -> object:
    """The file's node at ``path``."""
    node = inputs()
    for key in path:
        node = node[key]
    return node


@pytest.mark.parametrize(
    "name",
    [
        "Divination",
        "Opt",
        "Merfolk Looter",
        "Impulse",
        "Wheel of Fortune",
        "Light Up the Stage",
        "Act on Impulse",
        "Thraben Inspector",
        "Tireless Tracker",
        "Bloodtithe Harvester",
        "Waterwind Scout",
        "Hieroglyphic Illumination",
        "Archmage of Runes",
        "Sunstar Lightsmith",
        "Phyrexian Arena",
        "Jayemdae Tome",
        "Into the Roil",
    ],
)
def test_every_input_a_card_reads_is_in_the_file_with_a_status(name):
    """Each figure the number reads is an entry of the file and has a status
    on every board."""
    card = test_card(name)
    for board in ALL:
        seen: list[str] = []
        for link in counted_links(card):
            link_draws(link, card, board, deck=DrawDeck(0.4), note=seen.append)
        for read in set(seen):
            assert input_status(read, board) in ("measured", "carried", "stated")
            if read in draw_impact._ELSEWHERE:
                continue
            assert isinstance(_entry(read.split("/")), dict), read


# ── one-shots a cast delivers ─────────────────────────────────────────────────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_draw_two_sorcery(board):
    """Divination, "Draw two cards.": two cards at the one delivered share a
    cast: 2 x 0.95 x 0.7628 = 1.4493 on limited."""
    hand = 2 * DELIVERED * _cast(3, board)
    assert _gained("Divination", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_cantrip_with_a_scry(board):
    """Opt, "Scry 1. Draw a card.": one card and one filtered card (the
    stated quarter), one use: (1 + 0.25) x 0.95 x 0.7808 = 0.9272."""
    hand = (1 + QUARTER) * DELIVERED * _cast(1, board)
    assert _gained("Opt", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_dig_keeps_one_and_filters_three(board):
    """Impulse: one of the top four to hand, three filtered:
    (1 + 3 x 0.25) x 0.95 x 0.7823 = 1.3006."""
    hand = (1 + 3 * QUARTER) * DELIVERED * _cast(2, board)
    assert _gained("Impulse", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_tutor_to_hand_gains_and_a_tutor_to_the_top_filters_one(board):
    """Demonic Tutor gains a card (ruling 6); Vampiric Tutor's card goes on
    top: selection only, one filtered card at the stated quarter (the
    owner's ruling R14 of 2026-12-02), a cast of a 1-drop at the one
    delivered share; Worldly Tutor likewise: 0.95 x 0.7823 = 0.7432 and
    0.25 x 0.95 x 0.7808 = 0.1854."""
    hand = DELIVERED * _cast(2, board)
    assert _gained("Demonic Tutor", board) == pytest.approx(hand, rel=WITHIN)
    for name in ("Vampiric Tutor", "Worldly Tutor"):
        top = QUARTER * DELIVERED * _cast(1, board)
        assert _gained(name, board) == pytest.approx(top, rel=WITHIN), name


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_wheel_gives_up_the_hand_it_draws_over(board):
    """Wheel of Fortune: seven drawn, less the hand at the start of its turn
    after the natural draw, the wheel itself not in it (ruling 7), at 0.95:
    cast on limited's turn 3, 0.95 x (7 - (6.4809 - 1)) = 1.4431 cards."""
    hand = DELIVERED * _by_arrival(3, board, "spell", lambda t: 7 - (_hand(t) - 1))
    assert _gained("Wheel of Fortune", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_impulse_draw_by_its_window(board):
    """Light Up the Stage (until the end of your next turn) plays its two at
    the longer window's stated share; Act on Impulse (this turn) its three at
    the shorter's (ruling 5): 2 x 0.75 x 0.95 x 0.7628 = 1.0870 and
    3 x 0.5 x 0.95 x 0.7628 = 1.0870."""
    later = _fig("stated", "impulse_until_end_of_next_turn", "value")
    now = _fig("stated", "impulse_this_turn", "value")
    stage = 2 * later * DELIVERED * _cast(3, board)
    act = 3 * now * DELIVERED * _cast(3, board)
    assert _gained("Light Up the Stage", board) == pytest.approx(stage, rel=WITHIN)
    assert _gained("Act on Impulse", board) == pytest.approx(act, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_conditional_draw_reads_the_delivered_share_times_the_condition(board):
    """Into the Roil's kicked draw ("If this spell was kicked, draw a card"):
    the delivered share TIMES the one condition value (the owner's rulings of
    2026-12-02): 0.95 x 0.70 x 0.7823 = 0.5202."""
    assert _gained("Into the Roil", board) == pytest.approx(
        DELIVERED * COND * _cast(2, board), rel=WITHIN
    )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_symmetrical_draw_counts_yours_only(board):
    """Vision Skeins, "Each player draws two cards.": your two (ruling 2):
    2 x 0.95 x 0.7823 = 1.4864."""
    hand = 2 * DELIVERED * _cast(2, board)
    assert _gained("Vision Skeins", board) == pytest.approx(hand, rel=WITHIN)


def test_another_players_gain_is_none_of_yours():
    """Master of the Feast, "each opponent draws a card": no link of yours."""
    card = test_card("Master of the Feast")
    assert counted_links(card) == []
    assert cards_gained(card, LIMITED) == 0.0


# ── tokens ─────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_one_shot_clue_maker(board):
    """Thraben Inspector: one Clue as it enters, at the one delivered share,
    cracked at the one measured share a token made, whatever its turn (the
    owner's ruling G5), a card a crack: 0.95 x 0.6983 x 0.9017 = 0.5982."""
    hand = DELIVERED * TOKEN * _cast(1, board, "creature")
    assert _gained("Thraben Inspector", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_repeatable_clue_maker(board):
    """Tireless Tracker: a Clue each turn a land of yours enters (the measured
    land-drop share), from the turn after the cast (its land is played first),
    at the one delivered share, each Clue at the share cracked:
    0.95 x 0.6983 x the land drops over its turns out."""
    weights = turn_weights(3, board, "creature", 1)
    hand = DELIVERED * TOKEN * sum(w * board.land_drop_on(t) for t, w in weights)
    assert _gained("Tireless Tracker", board) == pytest.approx(hand, rel=WITHIN)


def test_a_blood_crack_gains_none_and_filters_one():
    """Bloodtithe Harvester's Blood: drawn one and discarded one, the discard a
    filtered card (ruling 3), at the Clue's share cracked, carried:
    0.25 x 0.95 x 0.6983 x 0.8713 = 0.1445."""
    hand = QUARTER * DELIVERED * TOKEN * _cast(2, LIMITED, "creature")
    assert _gained("Bloodtithe Harvester", LIMITED) == pytest.approx(hand, rel=WITHIN)


def test_a_map_explores_at_the_decks_land_share():
    """Waterwind Scout's Map: a land to hand at the deck's land share, the rest
    a filtered card, 0.95 x 0.6983 x 0.8372 x (0.4 + 0.25 x 0.6) = 0.3055; with no
    deck, at the stated land share of a hand, 0.425 for the 0.4: 0.3159."""
    share = 0.4
    cracks = TOKEN * _cast(3, LIMITED, "creature")
    deck = DrawDeck(land_share=share)
    hand = DELIVERED * cracks * (share + QUARTER * (1 - share))
    assert _gained("Waterwind Scout", LIMITED, deck=deck) == pytest.approx(
        hand, rel=WITHIN
    )
    stated = 0.425
    hand = DELIVERED * cracks * (stated + QUARTER * (1 - stated))
    assert _gained("Waterwind Scout", LIMITED) == pytest.approx(hand, rel=WITHIN)


# ── cycling, against casting ───────────────────────────────────────────────────


def test_cycling_is_the_alternative_to_casting():
    """Hieroglyphic Illumination: casting draws two, cycling one at the one
    measured cycled share of a nonland card; the two each spend the card, so
    the number is the better (ruling 8): max(2 x 0.95 x 0.738, 0.3125) =
    1.4022."""
    card = test_card("Hieroglyphic Illumination")
    cast = 2 * DELIVERED * _cast(4, LIMITED)
    cycled = CYCLED
    assert cards_gained(card, LIMITED) == pytest.approx(max(cast, cycled), rel=WITHIN)
    (cycle,) = [link for link in counted_links(card) if link.cycling]
    assert link_draws(cycle, card, LIMITED) == Cards(gained=cycled)


# ── repeatable triggers and abilities ────────────────────────────────────────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_cast_trigger_reads_the_average_decks_count(board):
    """Archmage of Runes ("Whenever you cast an instant or sorcery spell"): the average
    deck's instants and sorceries, on your turns after the one it arrives on and on every
    opponent's turn, a card each at the one delivered share; Sunstar Lightsmith (your
    second spell each turn) the counted turns with a second one. The two rates measured
    2026-12-02 were those of the decks that HOLD the card (.81 and .31 a turn out): what
    a deck of instants adds is the card's fit, never its own value (ruling G731)."""
    casts = own_cast_rates_input()["yours"]
    spells = [casts[side]["instant_sorcery"]["mean"] for side in ("own", "other")]
    second = event_rates()["events"]["second_spell"]
    twice = [second[side]["mean"] for side in ("own", "after")]
    for name, (own, after), mv in (
        ("Archmage of Runes", spells, 5),
        ("Sunstar Lightsmith", twice, 4),
    ):
        uses = sum(
            weight * (own[at] * (turn > came) + after[at])
            for came, weights in arrival_profiles(mv, board, "creature")
            for turn, weight in weights
            for at in (min(turn, len(own)) - 1,)
        )
        assert _gained(name, board) == pytest.approx(DELIVERED * uses, rel=0.02)


#: E37's measured card-sets by group, ``group:index`` -> name
#: (``cast_trigger.broad`` / ``.narrow``; Sram's two sets are one name).
_REAL_CASES = {
    "broad:0": "Archmage of Runes",
    "broad:1": "Elemental Mascot",
    "broad:2": "Muse Seeker",
    "broad:3": "The Mechanist, Aerial Artisan",
    "broad:4": "The Vision",
    "narrow:0": "Baron Helmut Zemo",
    "narrow:1": "Bygone Bishop",
    "narrow:2": "Defiler of Dreams",
    "narrow:3": "Firja, Judge of Valor",
    "narrow:4": "Forensic Gadgeteer",
    "narrow:5": "Geometer's Arthropod",
    "narrow:6": "Gnarlback Rhino",
    "narrow:7": "Helga, Skittish Seer",
    "narrow:8": "Jin-Gitaxias // The Great Synthesis",
    "narrow:9": "Kozilek's Unsealing",
    "narrow:10": "Kraum, Violent Cacophony",
    "narrow:11": "Malcolm, the Eyes",
    "narrow:12": "Monstrous Vortex",
    "narrow:13": "Pearl-Ear, Imperial Advisor",
    "narrow:14": "Riku of Many Paths",
    "narrow:15": "Season of Growth",
    "narrow:16": "Sram, Senior Edificer",
    "narrow:17": "Sunstar Lightsmith",
}


def test_the_groups_are_the_files():
    """The cards below are the file's two lists, by name."""
    for group in ("broad", "narrow"):
        listed = {n.rpartition(" (")[0] for n in _fig("cast_trigger", group, "cards")}
        mine = {n for key, n in _REAL_CASES.items() if key.startswith(group)}
        assert mine == listed


@pytest.mark.parametrize(("key", "name"), sorted(_REAL_CASES.items()))
def test_the_cast_trigger_groups_reproduce_e37s_classes(key, name):
    """The shared read (``reads.cast_trigger_breadth``) sorts the measured
    card-sets as E37 did: five broad, nineteen narrow, the four "second spell
    each turn" cards among the narrow."""
    got = {
        cast_trigger_breadth(unit.node)
        for tree in trees_for(test_card(name))
        for unit in tree.units
        if unit.trigger_event == "cast_spell"
    }
    assert got == {key.partition(":")[0]}, name


def test_a_trigger_on_a_land_or_a_spell_counts_once():
    """The Endstone ("Whenever you play a land or cast a spell, draw a
    card"): not a cast trigger; phase types two arms, both one ability,
    counted once."""
    card = test_card("The Endstone")
    links = counted_links(card)
    assert {link.ability for link in links} == {"The Endstone|0"}
    assert all(held_back(link, LIMITED) for link in links)
    once = max(link_draws(link, card, LIMITED).worth for link in links)
    assert cards_gained(card, LIMITED) == pytest.approx(once)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_upkeep_trigger_reads_the_rules_rate(board):
    """Phyrexian Arena: a card each of your upkeeps from the turn after it is
    cast (its upkeep has passed), the life it costs taking nothing (ruling 7),
    at the one delivered share: 0.95 x its turns out."""
    weights = turn_weights(3, board, "other", 1)
    hand = DELIVERED * sum(w for _t, w in weights)
    assert _gained("Phyrexian Arena", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_activated_draw_reads_the_one_use_rate_table(board):
    """Jayemdae Tome ("{4}, {T}: Draw a card."): the use-rate table for a
    four-mana cost with {T} by the mana left after paying it (the card's own
    mana value too on the turn it arrives), at the one delivered share 0.95."""
    uses = 0.0
    for cast, weights in arrival_profiles(4, board, "other"):
        for turn, weight in weights:
            left = board.on_turn(board.your_mana, turn) - 4 - (4 if turn == cast else 0)
            uses += weight * board.use_rate("mana_tap", 4, left)
    assert _gained("Jayemdae Tome", board) == pytest.approx(
        DELIVERED * uses, rel=WITHIN
    )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_looter_nets_its_filtered_card(board):
    """Merfolk Looter ("{T}: Draw a card, then discard a card."): a card in,
    a card out, one filtered (the quarter), each use from the turn after the
    cast (CR 302.6), at the use-rate table's {T} creature rate: 0.25 x 0.95
    a use."""
    uses = 0.0
    for _cast_turn, weights in arrival_profiles(2, board, "creature", 1):
        uses += sum(w for _t, w in weights) * board.use_rate("tap_creature")
    hand = QUARTER * DELIVERED * uses
    assert _gained("Merfolk Looter", board) == pytest.approx(hand, rel=WITHIN)


# ── the shape of the number ────────────────────────────────────────────────────


def test_links_of_one_unit_add_and_the_largest_is_named():
    """Opt's scry and draw are one ability: both counted, the draw named."""
    value, link = card_draw_impact(test_card("Opt"), LIMITED)
    assert link is not None
    assert link.route == "draw"
    assert value == pytest.approx((1 + QUARTER) * DELIVERED * _cast(1, LIMITED))


def test_every_board_has_a_status_for_every_input():
    """Each input name the number reads has a status on each board."""
    for board in BOARDS.values():
        for name in (
            "delivered_share",
            "condition",
            "cycled/nonland",
            "cycled/land",
            "cast_trigger/broad",
            "token_cracked",
            "crack/map",
            "hand_by_turn",
            "stated/impulse_this_turn",
        ):
            assert input_status(name, board) in ("measured", "carried", "stated")
    assert input_status("condition", LIMITED) == "measured"
    assert input_status("condition", COMMANDER) == "carried"
    assert input_status("delivered_share", LIMITED) == "stated"
    assert input_status("token_cracked", LIMITED) == "measured"
    assert input_status("token_cracked", COMMANDER) == "carried"


# ── exclusive outcomes of one ability (the owner's ruling R13, 2026-12-02) ──────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_die_table_is_weighed_by_the_faces_each_row_covers(board):
    """Contact Other Plane (d20): 1—9 draw two (9/20), 10—19 scry 2 and draw
    two (10/20), 20 scry 3 and draw three (1/20; CR 706.1a, 706.3a), never
    added: 0.45 x 2 + 0.5 x (2 + 2 x 0.25) + 0.05 x (3 + 3 x 0.25) = 2.3375
    cards a cast at the one delivered share: 2.3375 x 0.95 x 0.738 = 1.6388."""
    rows = 0.45 * 2 + 0.5 * (2 + 2 * QUARTER) + 0.05 * (3 + 3 * QUARTER)
    hand = rows * DELIVERED * _cast(4, board)
    assert _gained("Contact Other Plane", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_instead_reads_its_condition_and_the_rest_the_other_share(board):
    """Fblthp, the Lost's enters trigger: two cards at the delivered share
    times the condition value, the one card at the delivered share times the
    rest of it: (1 - 0.70) x 0.95 x 1 + 0.70 x 0.95 x 2 = 1.615 a cast of the
    2-drop, x 0.8713 = 1.4071."""
    hand = ((1 - COND) * DELIVERED + COND * DELIVERED * 2) * _cast(2, board, "creature")
    assert _gained("Fblthp, the Lost", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_instead_paid_for_reads_the_one_value(board):
    """Spirit Water Revival: "Draw two cards. If this spell's additional cost
    was paid, instead … draw seven cards": seven at the one condition value
    (an additional cost reads it too), two at the rest of it:
    (1 - 0.70) x 0.95 x 2 + 0.70 x 0.95 x 7 = 5.225 a cast, x 0.7628 =
    3.9857."""
    hand = ((1 - COND) * DELIVERED * 2 + COND * DELIVERED * 7) * _cast(3, board)
    assert _gained("Spirit Water Revival", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    "board", [b for b in ALL if b.opponents > 1], ids=lambda b: b.name
)
def test_a_vote_reads_its_smaller_outcome(board):
    """Sail into the West (will of the council): return up to two cards from
    your graveyard (2) or discard your hand and draw seven: among more than
    one opponent the smaller, 2, at the delivered share (R13, the vote
    ruling): 2 x 0.95 x 0.841 = 1.599 on Commander. Against one opponent the
    controller's vote forces embark, the tie's choice (either/or outcomes'
    S6: ``test_links_weighed_outcomes``)."""
    hand = 2 * DELIVERED * _cast(4, board)
    assert _gained("Sail into the West", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_coin_flip_is_weighed_at_a_half(board):
    """Winter Sky: "If you lose the flip, each player draws a card": your
    card at a half (CR 705.1, 705.2), at the delivered share, not the
    condition value: 0.5 x 0.95 x 0.7808 = 0.3709."""
    hand = 0.5 * DELIVERED * _cast(1, board)
    assert _gained("Winter Sky", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_if_you_dont_after_a_dig_reads_the_dig_as_found(board):
    """Inscribed Tablet ({1}, {T}, sacrifice): the dig keeps a land (one card,
    four filtered) at the delivered share, read as found as every typed dig
    is (the owner's ruling of 2026-12-02, fix G), so "If you didn't put a
    card into your hand this way, draw a card" gives nothing: per use
    0.95 x (1 + 1.19 x 0.25) = 1.23, over the uses its one activation gets."""
    card = test_card("Inscribed Tablet")
    (dig,) = [link for link in counted_links(card) if link.verb == "Dig"]
    used = sum(
        count
        for _turn, count in draw_impact.uses(
            dig, printed_value(card), board, stays_as(card)
        )
    )
    # the lands beyond the one kept, of the five seen: those it could have taken
    others = 5 * 0.425 - (1 - 0.575**5)
    per_use = DELIVERED * (1 + others * QUARTER)
    assert cards_gained(card, board) == pytest.approx(per_use * used, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_land_among_four_and_an_if_you_dont_after_it(board):
    """Contagious Vorrac's enters trigger: "look at the top four … You may
    reveal a land card from among them and put it into your hand … If you
    didn't put a card into your hand this way, proliferate": a land is among the four
    1 - 0.575 ** 4 = 0.891 of the time (the ruling G576, which ends fix G's "found"),
    three filtered beside it, at the delivered share a cast of the 3-drop."""
    found = 1 - 0.575**4
    # the lands beyond the one kept: those it could have taken
    hand = (
        (found + (4 * 0.425 - found) * QUARTER)
        * DELIVERED
        * _cast(3, board, "creature")
    )
    assert _gained("Contagious Vorrac", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_if_you_donts_chain_is_weighed_with_it(board):
    """Covenant of Minds: "Target opponent may choose to put those cards into
    your hand. If they don't, put those cards into your graveyard and draw
    five cards": the five are in the "if you don't" arm with the graveyard
    put (fix 1), at the delivered share times the condition value, not
    unconditional: 5 x 0.95 x 0.70 x 0.6744 = 2.2424. The opponent's
    choice is phase's ``Unimplemented``: its three cards have no link (a
    listed limit)."""
    hand = 5 * DELIVERED * COND * _cast(5, board)
    assert _gained("Covenant of Minds", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_if_you_donts_chained_surveil_is_in_its_arm(board):
    """Tell Me What You See's enters trigger: "target opponent may have you
    draw a card. If they don't, they lose 4 life and you surveil 1": the
    draw another player decides, at the delivered share times the condition
    value (not weighed twice). The surveil chained after the life loss is the
    other arm of the same choice (fix 1): never both, so the number reads the
    larger arm alone, 0.95 x 0.70 x 1 against 0.95 x 0.70 x 0.25. x 0.83 = 0.5519
    (phase v0.148.0 writes the option on the choice of the opponent, before the
    draw; it stood on the draw, and the two arms were added)."""
    hand = DELIVERED * COND * max(1, QUARTER) * _cast(2, board, "other")
    assert _gained("Tell Me What You See", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_search_sits_in_the_outcome_of_its_put(board):
    """Distant Memories: "Search your library for a card, exile it, then
    shuffle. Any opponent may have you put that card into your hand. If no
    player does, you draw three cards": the found card reaches the hand only
    in the arm the "if no player does" does not give (fix 5): (1 - 0.70) x
    0.95 x 1 + 0.70 x 0.95 x 3 = 2.28 a cast of the 4-mana sorcery, never
    both, x 0.738 = 1.6826."""
    hand = ((1 - COND) * DELIVERED + COND * DELIVERED * 3) * _cast(4, board)
    assert _gained("Distant Memories", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_several_flips_read_each_flip_at_a_half(board):
    """Yusri, Fortune's Flame: "choose a number between 1 and 5. Flip that
    many coins. For each flip you win, draw a card": each flip a half (CR
    705.1, the owner's ruling R16), at the most it can choose (the owner's
    ruling G12 of 2026-12-02: a count the player chooses reads the best for
    the thing counted, five flips; the damage a lost flip deals is a cost
    fact): per attack 5 x 0.5 x 1 = 2.5 cards, at the delivered share 2.375,
    over the uses its attack trigger gets."""
    card = test_card("Yusri, Fortune's Flame")
    (link,) = counted_links(card)
    used = sum(
        count
        for _turn, count in draw_impact.uses(
            link, printed_value(card), board, stays_as(card)
        )
    )
    assert link.branch[0].times == 5
    hand = 5 * 0.5 * DELIVERED * used
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_otherwise_put_on_top_is_a_tutor_to_the_top(board):
    """Loyal Inventor: "you may search your library for an artifact card,
    reveal it, then shuffle. Put that card into your hand if you control an
    Assassin. Otherwise, put that card on top of your library": the card to
    the hand at the delivered share times the counted condition; the
    "otherwise" arm a tutor to the top, one filtered card (the owner's ruling
    R14), optional and so unconditional (the owner's ruling of 2026-12-02),
    weighed by the rest of the condition: an Assassin of the average deck's on
    .03 of the turns, 0.95 x (0.03 + 0.97 x 0.25) = 0.259 a cast, x 0.8372 = 0.217.

    The search needs its card (row SL.1: an artifact, 0.0598 of the average
    deck): that figure times the chance the library holds one, limited (27
    cards) 0.217 x 0.811 = 0.176, Brawl (87) and Commander (86) 0.995 of it."""
    card = test_card("Loyal Inventor")
    top = [link for link in counted_links(card) if link.to_top]
    assert [link.branch[0].arm for link in top] == ["rest"]
    held = {"limited": 0.0301, "brawl": 0.0201, "commander": 0.02}[board.name]
    hand = (held + (1 - held) * QUARTER) * DELIVERED * _cast(3, board, "creature")
    found = {"limited": 0.8107, "brawl": 0.9953, "commander": 0.995}[board.name]
    read = {"limited": 0.1758, "brawl": 0.1639, "commander": 0.1716}[board.name]
    assert cards_gained(card, board) == pytest.approx(read, rel=WITHIN)
    assert read == pytest.approx(found * hand, abs=0.01)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_friend_or_foe_reads_the_controllers_best_label(board):
    """Virtus's Maneuver: "For each player, choose friend or foe. Each friend
    returns a creature card from their graveyard to their hand": the label
    is the controller's own choice, read as a spell's modes are (R16): they
    are a friend, one card at the delivered share a cast of the 3-mana
    sorcery: 0.95 x 0.7628 = 0.7247."""
    hand = 1 * DELIVERED * _cast(3, board)
    assert _gained("Virtus's Maneuver", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_links_of_one_unit_that_are_not_exclusive_still_add(board):
    """Deduce, "Draw a card. Investigate.": the card and the Clue both, at
    the delivered share: 0.95 x (1 + 0.6983) x 0.7823 = 1.2622."""
    hand = DELIVERED * (1 + TOKEN) * _cast(2, board)
    assert _gained("Deduce", board) == pytest.approx(hand, rel=WITHIN)


# ── this round's other fixes ───────────────────────────────────────────────────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_explore_is_discounted_once(board):
    """Jadelight Ranger explores twice as it enters: each a land at the deck's
    land share (CR 701.44a: the explore's own rule, not a condition), the
    rest a filtered card, at the delivered share:
    2 x 0.95 x 0.8372 x (0.4 + 0.25 x 0.6) = 0.8749."""
    share = 0.4
    hand = 2 * DELIVERED * _cast(3, board, "creature") * (share + QUARTER * (1 - share))
    got = _gained("Jadelight Ranger", board, deck=DrawDeck(land_share=share))
    assert got == pytest.approx(hand, rel=WITHIN)


def test_a_repeatable_explore_counts_each_turn():
    """Seeker of Sunlight ("{2}{G}: Seeker of Sunlight explores. Activate only
    as a sorcery."): no longer held back as "a condition"."""
    card = test_card("Seeker of Sunlight")
    (link,) = counted_links(card)
    assert link.repeatable
    assert held_back(link, LIMITED) == ()


def test_a_cycle_trigger_adds_to_the_cycling_draw():
    """Krosan Tusker: cycling draws a card at the one cycled share, and the
    same cycle may search for a basic land (optional, so unconditional, at the
    delivered share): 0.3125 + 0.3125 x 0.95 = 0.6094, the creature's cast
    gaining nothing."""
    hand = CYCLED + CYCLED * DELIVERED
    for board in ALL:
        assert _gained("Krosan Tusker", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_static_play_off_the_top_takes_no_delivered_share(board):
    """Future Sight: the stated cards a turn it is out, from the turn after
    it is cast, with no further share (its cards are the ones it plays)."""
    weights = turn_weights(5, board, "other", 0)
    hand = _fig("stated", "play_off_the_top", "value") * sum(w for _t, w in weights)
    assert _gained("Future Sight", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_trigger_on_casting_the_card_is_a_cast_delivered_one_shot(board):
    """Kozilek, Butcher of Truth: "When you cast this spell, draw four
    cards": four at the delivered share a cast: 4 x 0.95 x 0.6149 = 2.3366."""
    hand = 4 * DELIVERED * _cast(10, board, "creature")
    assert _gained("Kozilek, Butcher of Truth", board) == pytest.approx(
        hand, rel=WITHIN
    )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_symmetric_step_does_not_count_the_cast_turns_passed_step(board):
    """Howling Mine: "At the beginning of each player's draw step, if this
    artifact is untapped, that player draws an additional card": yours on
    your own turns, its condition holding it to once, on the turn after the
    cast (the cast turn's draw step has passed), while the copy is still out
    (``impact.once_after``): the delivered share times the condition value:
    0.95 x 0.70 x 0.6228 = 0.4141 on limited (0.5357 as a card one mana
    dearer)."""
    hand = DELIVERED * COND * sum(w for _t, w in once_after(2, board, "other", 1))
    assert hand == pytest.approx(
        {
            "limited": 0.4141,
            "brawl": 0.386,
            "commander": 0.4143,
        }[  # repinned: hold's level (slice H)
            board.name
        ],  # repinned: Brawl length 8.225 (slice L)
        rel=WITHIN,
    )
    assert _gained("Howling Mine", board) == pytest.approx(hand, rel=WITHIN)


def test_a_saga_chapter_goes_off_on_its_chapters_turn():
    """The Mirari Conjecture: chapter II's return goes off one of your turns
    after chapter I's (CR 715.3c), in the games that reach that turn."""
    card = test_card("The Mirari Conjecture")
    one, two = sorted(counted_links(card), key=lambda link: link.chapter)
    first = draw_impact.uses(one, printed_value(card), LIMITED, stays_as(card))
    second = draw_impact.uses(two, printed_value(card), LIMITED, stays_as(card))
    reaches = LIMITED.reaches
    later = [
        (turn + 1, count * reaches[turn + 1] / reaches[turn])
        for turn, count in first
        if turn + 1 < len(reaches)
    ]
    assert [turn for turn, _ in later] == [turn for turn, _ in second]
    for (_, hand), (_, count) in zip(later, second, strict=True):
        assert count == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("name", "read", "status"),
    [
        ("Divination", "delivered_share", "stated"),
        ("Jayemdae Tome", "delivered_share", "stated"),
        ("Thraben Inspector", "token_cracked", "measured"),
        ("Bloodtithe Harvester", "token_cracked", "carried"),
        ("Valiant Rescuer", "cycled/nonland", "measured"),
        ("Krosan Tusker", "cycled/nonland", "carried"),
    ],
)
def test_an_input_is_carried_outside_its_measured_population(name, read, status):
    """``input_status`` with the link: the delivered share stated for every
    link; a token's share cracked measured on a Clue, carried to a Blood; the cycled share measured
    at {2}, carried at {2}{G}."""
    card = test_card(name)
    reads = set()
    for link in counted_links(card):
        seen: list[str] = []
        link_draws(link, card, LIMITED, note=seen.append)
        reads |= {(r, input_status(r, LIMITED, link)) for r in seen}
    assert (read, status) in reads


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # by hand .7 to .8: out for about two of your upkeeps, a creature card there on
        # three of four; one use alone was .25
        ("Ravos, Soultender", COMMANDER, 0.65, 0.88),
        # by hand .2 to .45: .47 upkeeps with four creature cards there by its own count
        ("Oversold Cemetery", LIMITED, 0.15, 0.45),
        # mills four before it returns one, so it finds what it milled: 1.02 uses and
        # the attacks after them, .9 cards; the average deck's stock would hold it to .72
        ("Overlord of the Balemurk", COMMANDER, 0.8, 1.0),
        # a use every turn, by hand .85: cast on .6 of its copies with 1.1 creature
        # cards there and .3 more a round; 1.05 were more than lie there
        ("Liliana, Death Mage", LIMITED, 0.7, 0.92),
    ],
)
def test_a_return_takes_no_more_creature_cards_than_lie_there(name, board, low, high):
    assert low < cards_gained(test_card(name), board) < high


def test_the_card_on_top_is_taken_as_often_as_its_price_is_paid():
    """Stronghold Arena: by hand .91 to .96 cards on limited, 1.64 life lost at 1.7 to
    1.8 a card (its mana value, a land's 0)."""
    card = test_card("Stronghold Arena")
    assert 0.88 < cards_gained(card, LIMITED) < 1.0


# invariant: nothing held the reading, and it stands as it was
def test_a_land_off_the_top_is_played_but_never_cast():
    """Etali's attack exiles two cards off the top; it may CAST them, and .425 of a
    deck is lands (CR 305.9): .575 of what a "play" of the same cards gives."""
    card = test_card("Etali, Primal Storm")
    (link,) = card_draw_links(card)
    assert link.unsorted_top
    assert link.play_mode == "cast"
    played = dataclasses.replace(link, play_mode="play")
    cast = link_draws(link, card, LIMITED).gained
    share = cast / link_draws(played, card, LIMITED).gained
    assert 0.55 < share < 0.60
    # about .44 attacks a copy, the two spells cast free on about half of them
    assert 0.20 < cast < 0.32
