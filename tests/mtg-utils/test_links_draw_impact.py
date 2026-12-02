"""The card-draw number (``_analysis.links.draw_impact``) on real cards
(ADR-0056), on the real boards: the cards a card is expected to gain its
controller over a game. Each card's value is worked from its text and the
data file (``data/draws.json``, E37) by the board's own arrival and stay, and
the number must fall within a two-sided range around it; the Clue table's
composition is held to the file's own board figures."""

from __future__ import annotations

import ast
import hashlib
import inspect
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import draw_impact
from mtg_utils._analysis.links.draw_impact import (
    Cards,
    DrawDeck,
    cards_gained,
    clue_cracks,
    counted_links,
    held_back,
    input_status,
    inputs,
    link_draws,
)
from mtg_utils._analysis.links.draw_impact import (
    draw_impact as card_draw_impact,
)
from mtg_utils._analysis.links.impact import (
    BOARDS,
    BRAWL,
    COMMANDER,
    LIMITED,
    arrival_class,
    arrival_profiles,
    cast_by,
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


DELIVERED = _fig("cast_delivered", "value")
QUARTER = _fig("stated", "filtered_card", "value")
PER_USE = _fig("ability.cards_per_use", "own", "value")
OWN = _fig("condition", "own", "value")
OTHER = _fig("condition", "other", "value")
MAY = _fig("condition", "may", "value")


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
    table = _fig("hand_by_turn", "table")
    return table[str(min(max(turn, 1), 15))]["start_after_draw"]


# ── the data file ─────────────────────────────────────────────────────────────


def test_the_data_file_is_e37s_byte_for_byte():
    """``data/draws.json`` is E37's ``impact/e37/draws.json`` (round 3,
    verified), copied unchanged: its digest is pinned."""
    raw = files("mtg_utils").joinpath("data/draws.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "8032a264b4f94b6b8157b0928c6ee7a5c3c18f6386c525230012d65e030d8e02"
    )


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


def _reads(path: list[str]) -> bool:
    """The nearest ``reads`` flag along ``path`` (the file's rule)."""
    node, flag = inputs(), None
    for key in path:
        node = node[key]
        if isinstance(node, dict) and isinstance(node.get("reads"), bool):
            flag = node["reads"]
    return bool(flag)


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
def test_every_input_a_card_reads_is_marked_read_with_a_status(name):
    """Each figure the number reads is ``reads: true`` in the file and has a
    status on every board."""
    card = test_card(name)
    for board in ALL:
        seen: list[str] = []
        for link in counted_links(card):
            link_draws(link, card, board, deck=DrawDeck(0.4), note=seen.append)
        for read in set(seen):
            assert input_status(read, board) in ("measured", "carried", "stated")
            if read in draw_impact._ELSEWHERE:
                continue
            assert _reads(read.split("/")), read


# ── the Clue table ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_clue_composes_to_the_files_own_board_figures(board):
    """``clue_cracks`` composes the measured table with the board's reaches as
    ``clue.composition`` words it, and lands on the figures E37 composed for
    each board (``expected_cracks_per_clue_made``, 4 decimals)."""
    table = _fig("clue", "expected_cracks_per_clue_made", board.name)
    for half in ("own", "opp"):
        for made, cell in table[half].items():
            got = clue_cracks(int(made), board, opponents_half=half == "opp")
            assert got == pytest.approx(cell["ST"], abs=1e-4), (half, made)


def test_a_clue_past_the_table_holds_the_last_row():
    """A made turn past the table reads its last row (``clue.fallback``)."""
    last = int(_fig("clue", "ST", "last_made_turn", "own"))
    assert clue_cracks(last + 1, LIMITED) >= 0.0
    assert clue_cracks(len(LIMITED.reaches) + 3, LIMITED) == 0.0


# ── one-shots a cast delivers ─────────────────────────────────────────────────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_draw_two_sorcery(board):
    """Divination, "Draw two cards.": two cards at the flat share a cast."""
    hand = 2 * DELIVERED * _cast(3, board)
    assert _gained("Divination", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_cantrip_with_a_scry(board):
    """Opt, "Scry 1. Draw a card.": one card and one filtered card (the
    stated quarter), one use."""
    hand = (1 + QUARTER) * DELIVERED * _cast(1, board)
    assert _gained("Opt", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_dig_keeps_one_and_filters_three(board):
    """Impulse: one of the top four to hand, three filtered."""
    hand = (1 + 3 * QUARTER) * DELIVERED * _cast(2, board)
    assert _gained("Impulse", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_tutor_to_hand_gains_and_a_tutor_to_the_top_filters_one(board):
    """Demonic Tutor gains a card (ruling 6); Vampiric Tutor's card goes on
    top: selection only, one filtered card at the stated quarter (the
    owner's ruling R14 of 2026-12-02), a cast of a 1-drop at the flat
    share; Worldly Tutor likewise."""
    hand = DELIVERED * _cast(2, board)
    assert _gained("Demonic Tutor", board) == pytest.approx(hand, rel=WITHIN)
    for name in ("Vampiric Tutor", "Worldly Tutor"):
        top = QUARTER * DELIVERED * _cast(1, board)
        assert _gained(name, board) == pytest.approx(top, rel=WITHIN), name


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_wheel_gives_up_the_hand_it_draws_over(board):
    """Wheel of Fortune: seven drawn, less the hand at the start of its turn
    after the natural draw, the wheel itself not in it (ruling 7)."""
    hand = DELIVERED * _by_arrival(3, board, "spell", lambda t: 7 - (_hand(t) - 1))
    assert _gained("Wheel of Fortune", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_impulse_draw_by_its_window(board):
    """Light Up the Stage (until the end of your next turn) plays its two at
    the longer window's stated share; Act on Impulse (this turn) its three at
    the shorter's (ruling 5)."""
    later = _fig("stated", "impulse_until_end_of_next_turn", "value")
    now = _fig("stated", "impulse_this_turn", "value")
    stage = 2 * later * DELIVERED * _cast(3, board)
    act = 3 * now * DELIVERED * _cast(3, board)
    assert _gained("Light Up the Stage", board) == pytest.approx(stage, rel=WITHIN)
    assert _gained("Act on Impulse", board) == pytest.approx(act, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_conditional_draw_reads_its_condition_in_place(board):
    """Into the Roil's kicked draw: ``condition.own`` IN PLACE OF the flat
    share, never times it."""
    own = _fig("condition", "own", "value")
    assert _gained("Into the Roil", board) == pytest.approx(
        own * _cast(2, board), rel=WITHIN
    )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_symmetrical_draw_counts_yours_only(board):
    """Vision Skeins, "Each player draws two cards.": your two (ruling 2)."""
    hand = 2 * DELIVERED * _cast(2, board)
    assert _gained("Vision Skeins", board) == pytest.approx(hand, rel=WITHIN)


def test_another_players_gain_is_none_of_yours():
    """Master of the Feast, "each opponent draws a card": no link of yours."""
    card = test_card("Master of the Feast")
    assert counted_links(card) == []
    assert cards_gained(card, LIMITED) == 0.0


# ── tokens ─────────────────────────────────────────────────────────────────────


def _clue_table(board, turn: int) -> float:
    """The file's own composed cracks per Clue made on own turn ``turn``."""
    own = _fig("clue", "expected_cracks_per_clue_made", board.name, "own")
    last = max(int(k) for k in own)
    return own[str(min(turn, last))]["ST"] if turn <= len(board.reaches) else 0.0


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_one_shot_clue_maker(board):
    """Thraben Inspector: one Clue as it enters, at the flat share, cracked
    as the Clue table composes for the turn it is made, a card a crack."""
    hand = DELIVERED * _by_arrival(
        1, board, "creature", lambda t: _clue_table(board, t)
    )
    assert _gained("Thraben Inspector", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_repeatable_clue_maker(board):
    """Tireless Tracker: a Clue each turn a land of yours enters (the measured
    land-drop share), from the turn after the cast (its land is played first),
    at the measured cards per use."""
    weights = turn_weights(3, board, "creature", 1)
    hand = PER_USE * sum(
        w * board.land_drop_on(t) * _clue_table(board, t) for t, w in weights
    )
    assert _gained("Tireless Tracker", board) == pytest.approx(hand, rel=WITHIN)


def test_a_blood_crack_gains_none_and_filters_one():
    """Bloodtithe Harvester's Blood: drawn one and discarded one, the discard a
    filtered card (ruling 3), on the Clue table, carried."""
    hand = (
        QUARTER
        * DELIVERED
        * _by_arrival(2, LIMITED, "creature", lambda t: _clue_table(LIMITED, t))
    )
    assert _gained("Bloodtithe Harvester", LIMITED) == pytest.approx(hand, rel=WITHIN)


def test_a_map_explores_at_the_decks_land_share():
    """Waterwind Scout's Map: a land to hand at the deck's land share, the rest
    a filtered card; with no deck, the revealed card is one filtered card."""
    share = 0.4
    cracks = _by_arrival(3, LIMITED, "creature", lambda t: _clue_table(LIMITED, t))
    deck = DrawDeck(land_share=share)
    hand = DELIVERED * cracks * (share + QUARTER * (1 - share))
    assert _gained("Waterwind Scout", LIMITED, deck=deck) == pytest.approx(
        hand, rel=WITHIN
    )
    assert _gained("Waterwind Scout", LIMITED) == pytest.approx(
        DELIVERED * cracks * QUARTER, rel=WITHIN
    )


# ── cycling, against casting ───────────────────────────────────────────────────


def test_cycling_is_the_alternative_to_casting():
    """Hieroglyphic Illumination: casting draws two, cycling one at the
    measured cycled share of plain cycling; the two each spend the card, so
    the number is the better (ruling 8)."""
    card = test_card("Hieroglyphic Illumination")
    cast = 2 * DELIVERED * _cast(4, LIMITED)
    cycled = _fig("cycling", "plain_2", "cycled")
    assert cards_gained(card, LIMITED) == pytest.approx(max(cast, cycled), rel=WITHIN)
    (cycle,) = [link for link in counted_links(card) if link.cycling]
    assert link_draws(cycle, card, LIMITED) == Cards(gained=cycled)


# ── repeatable triggers and abilities ────────────────────────────────────────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_cast_trigger_reads_its_groups_two_rates(board):
    """Archmage of Runes ("Whenever you cast an instant or sorcery spell"):
    the broad group's measured uses each turn out, its arrival-round rate on
    the turn a copy arrives; Sunstar Lightsmith (your second spell each turn)
    the narrow group's."""
    for name, group, mv in (
        ("Archmage of Runes", "broad", 5),
        ("Sunstar Lightsmith", "narrow", 4),
    ):
        rates = _fig("cast_trigger", group)
        later = rates["uses_per_turn_out"]["value"]
        first = rates["uses_arrival_round"]["value"]
        uses = sum(
            weight * (first if turn == cast else later)
            for cast, weights in arrival_profiles(mv, board, "creature")
            for turn, weight in weights
        )
        assert _gained(name, board) == pytest.approx(PER_USE * uses, rel=WITHIN)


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
    at the measured cards per use."""
    weights = turn_weights(3, board, "other", 1)
    hand = PER_USE * sum(w for _t, w in weights)
    assert _gained("Phyrexian Arena", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_activated_draw_reads_the_one_use_rate_table(board):
    """Jayemdae Tome ("{4}, {T}: Draw a card."): the use-rate table for a
    four-mana cost with {T} by the mana left after paying it (the card's own
    mana value too on the turn it arrives), at the measured cards per use."""
    uses = 0.0
    for cast, weights in arrival_profiles(4, board, "other"):
        for turn, weight in weights:
            left = board.on_turn(board.your_mana, turn) - 4 - (4 if turn == cast else 0)
            uses += weight * board.use_rate("mana_tap", 4, left)
    assert _gained("Jayemdae Tome", board) == pytest.approx(PER_USE * uses, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_looter_nets_its_filtered_card(board):
    """Merfolk Looter ("{T}: Draw a card, then discard a card."): a card in,
    a card out, one filtered (the quarter), each use from the turn after the
    cast (CR 302.6), at the use-rate table's {T} creature rate."""
    uses = 0.0
    for _cast_turn, weights in arrival_profiles(2, board, "creature", 1):
        uses += sum(w for _t, w in weights) * board.use_rate("tap_creature")
    hand = QUARTER * PER_USE * uses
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
            "cast_delivered",
            "condition/own",
            "condition/may",
            "cycling/plain_2",
            "cast_trigger/broad",
            "clue",
            "clue_rate_carried_to",
            "crack.map",
            "hand_by_turn",
            "wheel",
            "stated/impulse_this_turn",
            "ability.cards_per_use",
        ):
            assert input_status(name, board) in ("measured", "carried", "stated")
    assert input_status("condition/may", LIMITED) == "carried"
    assert input_status("cast_delivered", COMMANDER) == "carried"


# ── exclusive outcomes of one ability (the owner's ruling R13, 2026-12-02) ──────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_die_table_is_weighed_by_the_faces_each_row_covers(board):
    """Contact Other Plane (d20): 1—9 draw two (9/20), 10—19 scry 2 and draw
    two (10/20), 20 scry 3 and draw three (1/20; CR 706.1a, 706.3a), never
    added: 0.45 x 2 + 0.5 x (2 + 2 x 0.25) + 0.05 x (3 + 3 x 0.25) = 2.3375
    cards a cast at the flat share."""
    rows = 0.45 * 2 + 0.5 * (2 + 2 * QUARTER) + 0.05 * (3 + 3 * QUARTER)
    hand = rows * DELIVERED * _cast(4, board)
    assert _gained("Contact Other Plane", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_instead_reads_its_condition_and_the_rest_the_other_share(board):
    """Fblthp, the Lost's enters trigger: two cards at ``condition.other`` in
    place of the flat share (its condition is not the controller's own), the
    one card at the flat share for the rest: (1 - 0.498) x 0.97 x 1 +
    0.498 x 2 a cast of the 2-drop."""
    hand = ((1 - OTHER) * DELIVERED + OTHER * 2) * _cast(2, board, "creature")
    assert _gained("Fblthp, the Lost", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_instead_paid_for_reads_the_own_value(board):
    """Spirit Water Revival: "Draw two cards. If this spell's additional cost
    was paid, instead … draw seven cards": seven at ``condition.own`` (a cost
    the controller pays), two at the flat share for the rest."""
    hand = ((1 - OWN) * DELIVERED * 2 + OWN * 7) * _cast(3, board)
    assert _gained("Spirit Water Revival", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_vote_reads_its_smaller_outcome(board):
    """Sail into the West (will of the council): return up to two cards from
    your graveyard (2) or discard your hand and draw seven (read at 7: the
    "may discard" nets no hand, a listed limit): the smaller, 2, at the flat
    share (R13, stated)."""
    hand = 2 * DELIVERED * _cast(4, board)
    assert _gained("Sail into the West", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_coin_flip_is_weighed_at_a_half(board):
    """Winter Sky: "If you lose the flip, each player draws a card": your
    card at a half (CR 705.1, 705.2), at the flat share, not the condition
    value."""
    hand = 0.5 * DELIVERED * _cast(1, board)
    assert _gained("Winter Sky", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_if_you_dont_after_a_dig_reads_the_dig_as_found(board):
    """Inscribed Tablet ({1}, {T}, sacrifice): the dig keeps a land (one card,
    four filtered) at the measured cards per use, read as found as every
    typed dig is (the owner's ruling of 2026-12-02, fix G), so "If you didn't
    put a card into your hand this way, draw a card" gives nothing: per use
    0.921 x (1 + 4 x 0.25), over the uses its one activation gets."""
    card = test_card("Inscribed Tablet")
    (dig,) = [link for link in counted_links(card) if link.verb == "Dig"]
    used = sum(
        count
        for _turn, count in draw_impact.uses(
            dig, printed_value(card), board, stays_as(card)
        )
    )
    per_use = PER_USE * (1 + 4 * QUARTER)
    assert cards_gained(card, board) == pytest.approx(per_use * used, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_if_you_dont_after_a_typed_dig_gives_nothing(board):
    """Contagious Vorrac's enters trigger: "look at the top four … You may
    reveal a land card from among them and put it into your hand … If you
    didn't put a card into your hand this way, proliferate": the land taken
    as found (fix G; not at the rest of ``condition.other``), one card and
    three filtered at the flat share a cast of the 3-drop:
    (1 + 3 x 0.25) x 0.97 x cast share."""
    hand = (1 + 3 * QUARTER) * DELIVERED * _cast(3, board, "creature")
    assert _gained("Contagious Vorrac", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_if_you_donts_chain_is_weighed_with_it(board):
    """Covenant of Minds: "Target opponent may choose to put those cards into
    your hand. If they don't, put those cards into your graveyard and draw
    five cards": the five are in the "if you don't" arm with the graveyard
    put (fix 1), at ``condition.other`` in place of the flat share, not
    unconditional: 5 x 0.498 a cast of the 5-mana sorcery. The opponent's
    choice is phase's ``Unimplemented``: its three cards have no link (a
    listed limit)."""
    hand = 5 * OTHER * _cast(5, board)
    assert _gained("Covenant of Minds", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_if_you_donts_chained_surveil_is_in_its_arm(board):
    """Tell Me What You See's enters trigger: "target opponent may have you
    draw a card. If they don't, they lose 4 life and you surveil 1": the
    draw another player decides, at ``condition.other`` (not weighed twice);
    the surveil chained after the life loss in the "if you don't" arm (fix
    1), one filtered card at ``condition.other`` in place of the flat share:
    (0.498 x 1 + 0.498 x 0.25) a cast of the 2-mana enchantment."""
    hand = (OTHER + OTHER * QUARTER) * _cast(2, board, "other")
    assert _gained("Tell Me What You See", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_search_sits_in_the_outcome_of_its_put(board):
    """Distant Memories: "Search your library for a card, exile it, then
    shuffle. Any opponent may have you put that card into your hand. If no
    player does, you draw three cards": the found card reaches the hand only
    in the arm the "if no player does" does not give (fix 5): (1 - 0.498) x
    0.97 x 1 + 0.498 x 3 a cast of the 4-mana sorcery, never both."""
    hand = ((1 - OTHER) * DELIVERED + OTHER * 3) * _cast(4, board)
    assert _gained("Distant Memories", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_several_flips_read_each_flip_at_a_half(board):
    """Yusri, Fortune's Flame: "choose a number between 1 and 5. Flip that
    many coins. For each flip you win, draw a card": each flip a half (CR
    705.1, the owner's ruling R16), at the least number it can choose (one
    flip: no ruling reads the choice, so the conservative reading, listed):
    per attack 1 x 0.5 x 1 card at the measured cards per use, over the uses
    its attack trigger gets."""
    card = test_card("Yusri, Fortune's Flame")
    (link,) = counted_links(card)
    used = sum(
        count
        for _turn, count in draw_impact.uses(
            link, printed_value(card), board, stays_as(card)
        )
    )
    hand = 1 * 0.5 * PER_USE * used
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_friend_or_foe_reads_the_controllers_best_label(board):
    """Virtus's Maneuver: "For each player, choose friend or foe. Each friend
    returns a creature card from their graveyard to their hand": the label
    is the controller's own choice, read as a spell's modes are (R16): they
    are a friend, one card at the flat share a cast of the 3-mana sorcery."""
    hand = 1 * DELIVERED * _cast(3, board)
    assert _gained("Virtus's Maneuver", board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_links_of_one_unit_that_are_not_exclusive_still_add(board):
    """Deduce, "Draw a card. Investigate.": the card and the Clue both, at
    the flat share."""
    hand = DELIVERED * (
        _cast(2, board)
        + _by_arrival(2, board, "spell", lambda t: _clue_table(board, t))
    )
    assert _gained("Deduce", board) == pytest.approx(hand, rel=WITHIN)


# ── this round's other fixes ───────────────────────────────────────────────────


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_explore_is_discounted_once(board):
    """Jadelight Ranger explores twice as it enters: each a land at the deck's
    land share (CR 701.44a: the explore's own rule, not a condition), the
    rest a filtered card, at the flat share."""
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
    """Krosan Tusker: cycling draws a card at plain cycling's measured share,
    and the same cycle may search for a basic land (``condition.may``):
    0.274 + 0.274 x 0.9 = 0.521, the creature's cast gaining nothing."""
    cycled = _fig("cycling", "plain_2", "cycled")
    hand = cycled + cycled * MAY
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
    cards": four at the flat share a cast."""
    hand = 4 * DELIVERED * _cast(10, board, "creature")
    assert _gained("Kozilek, Butcher of Truth", board) == pytest.approx(
        hand, rel=WITHIN
    )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_symmetric_step_does_not_count_the_cast_turns_passed_step(board):
    """Howling Mine: "At the beginning of each player's draw step, if this
    artifact is untapped, that player draws an additional card": yours on
    your own turns, its condition holding it to once, on the turn after the
    cast (the cast turn's draw step has passed): ``condition.other`` x the
    share cast by turn 3."""
    hand = OTHER * cast_by(3, board, "other")
    assert _gained("Howling Mine", board) == pytest.approx(hand, rel=WITHIN)


def test_a_saga_chapter_goes_off_on_its_chapters_turn():
    """The Mirari Conjecture: chapter II's return goes off one of your turns
    after chapter I's (CR 714.3c), the count kept."""
    card = test_card("The Mirari Conjecture")
    one, two = sorted(counted_links(card), key=lambda link: link.chapter)
    first = draw_impact.uses(one, printed_value(card), LIMITED, stays_as(card))
    second = draw_impact.uses(two, printed_value(card), LIMITED, stays_as(card))
    assert [(turn + 1, count) for turn, count in first] == list(second)


@pytest.mark.parametrize(
    ("name", "read", "status"),
    [
        ("Divination", "cast_delivered", "measured"),
        ("Demonic Tutor", "cast_delivered", "carried"),
        ("Jayemdae Tome", "ability.cards_per_use", "carried"),
        ("Archmage of Runes", "cast_trigger/broad", "measured"),
        ("Whirlwind of Thought", "cast_trigger/broad", "carried"),
        ("Valiant Rescuer", "cycling/plain_2", "measured"),
        ("Krosan Tusker", "cycling/plain_2", "carried"),
    ],
)
def test_an_input_is_carried_outside_its_measured_population(name, read, status):
    """``input_status`` with the link: ``cast_delivered`` measured on draws a
    spell delivers, carried on a tutor; ``ability.cards_per_use`` carried on
    a {T} ability; a cast trigger outside E37's card-sets carried; cycling
    measured at {2}, carried at {2}{G}."""
    card = test_card(name)
    reads = set()
    for link in counted_links(card):
        seen: list[str] = []
        link_draws(link, card, LIMITED, note=seen.append)
        reads |= {(r, input_status(r, LIMITED, link)) for r in seen}
    assert (read, status) in reads
