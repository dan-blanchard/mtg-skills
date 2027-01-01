"""The cost-change number (ADR-0070's amendment "the cost-change number"):
``mana_saved(card, board, deck=)``, the mana a card's cost changes are worth to its
controller over a game, per seen copy, by part, each with a status. Read on real cards
from the testkit, against the board's own inputs. Nothing reads it yet."""

from __future__ import annotations

import ast
import json
from importlib.resources import files
from pathlib import Path

import pytest

from mtg_utils._analysis.links import cost_impact, having
from mtg_utils._analysis.links.cost_changes import card_cost_links
from mtg_utils._analysis.links.cost_impact import (
    ABILITIES_CUT,
    ABOVE_FOUR,
    ASKED_COUNTED,
    AVERAGE_DECK,
    CEILING,
    COLOUR_STAND_IN,
    COLOURED_ONLY,
    CONDITION_VALUE,
    DECK_COLOUR,
    EARLIER_CAST,
    KIND_MIX,
    MEASURED_CASTS,
    MINIMUM,
    NAMED_CARD,
    NO_GROUP,
    NO_OPPOSING_CASTS,
    ON_A_PLAYER,
    ON_A_SPELL,
    ONE_OPPONENT_TURN,
    OPPONENTS_CARRIED,
    OWN_ARRIVAL_UNPRICED,
    SAVED_AT_USE,
    SAVED_INFO,
    THEIRS_FLOOR,
    USED,
    Part,
    casts_event,
    kind,
    link_status,
    mana_saved,
    placed,
)
from mtg_utils._analysis.links.impact import (
    BY_KIND as BOARDS,
)
from mtg_utils._analysis.links.impact import (
    cast_again,
    cast_turns,
    printed_value,
    stays_as,
    use_turns,
)
from mtg_utils.testkit import test_card

COMMANDER = BOARDS["commander"]
BRAWL = BOARDS["brawl"]
LIMITED = BOARDS["limited"]

#: The inputs file read directly (not through the module's own series code).
_FILE = json.loads(files("mtg_utils").joinpath("data/own_cast_rates.json").read_text())


def _row(side, whose, which, field, on=None):
    if which.startswith("non:"):
        whole = _row(side, whose, "all", field, on)
        part = _row(side, whose, which[4:], field, on)
        return [w - p for w, p in zip(whole, part, strict=True)]
    node = _FILE[side][whose][which]
    node = node[on] if on else node
    return node["mean"] if field == "mean" else node["save"][field]


def _on(series, turn):
    return series[min(turn, 20) - 1]


def _profile(card, board):
    """The turns the card is out after its arrival, and its arrivals, by own turn."""
    mv, stays = printed_value(card), stays_as(card)
    out = use_turns(
        "triggered:cast_spell",
        mv,
        board,
        repeatable=True,
        rate=1.0,
        arrival_rate=0.0,
        stays=stays,
    )
    arrived = use_turns(
        "triggered:cast_spell",
        mv,
        board,
        repeatable=True,
        rate=0.0,
        arrival_rate=1.0,
        stays=stays,
    )
    return dict(out), dict(arrived)


def _by_hand(card, board, side, which, field, window=""):
    """A side's casts or savings over the card's stay, by hand from the file: your
    own turn t out (not the arrival turn), and the opponent's turn that follows:
    their t when you are on the play, t + 1 on the draw, by the play share."""
    out, arrived = _profile(card, board)
    mine, after = ("own", "other") if side == "yours" else ("other", "own")
    own = _row(side, mine, which, field)
    play = _row(side, after, which, field, "play")
    draw = _row(side, after, which, field, "draw")
    share = _FILE["meta"]["play_share"]
    total = 0.0
    for t in set(out) | set(arrived):
        p = _on(share, t)
        follows = p * _on(play, t) + (1 - p) * _on(draw, t + 1)
        on_mine = _on(own, t) if window != "other" else 0.0
        on_theirs = follows if window != "own" else 0.0
        total += out.get(t, 0.0) * (on_mine + on_theirs)
        total += arrived.get(t, 0.0) * on_theirs
    return total


def _stand_in(name, letter, board, saves=None):
    """The no-deck colour stand-in over your own turns out: its casts, or with
    ``saves`` its casts times every spell's saving per cast that turn."""
    out, _arrived = _profile(test_card(name), board)
    stand = _FILE["colour"][letter]
    every = _row("yours", "own", "all", "mean")
    total = 0.0
    for t, w in out.items():
        per = 1.0
        if saves:
            per = _on(_row("yours", "own", "all", saves), t) / _on(every, t)
        total += w * _on(stand, t) * per
    return total


@pytest.mark.parametrize(
    ("name", "board", "row", "saved"),
    [
        # by hand from data/turn_counts.json's "enters" and the card's turns out: each
        # later turn's own mean and every turn's "after", x the {1} or {2}, no more than
        # the generic mana such a spell has (own_cast_rates' save over its mean: .87 of
        # creature spells have one; a creature of power 4 has two)
        # (on limited the Goblins of MKM, .83 of every set's)
        ("Goblin Warchief", "limited", "enters:Subtype:Goblin", 0.0562),
        # half of your creature spells (G800): .444 over its stay x .92
        ("Goblin Warchief", "commander", "enters:Subtype:Goblin", 0.408),
        ("Goreclaw, Terror of Qal Sisma", "limited", "enters:Power:GE:4", 0.42),
        # Auras are no counted kind: the ladder's "seldom", 1.939 later turns x .1 x .87
        ("Hero of Iroas", "limited", "enters, one kind", 0.169),
    ],
)
def test_a_kind_of_spell_no_cast_row_counts_reads_as_a_trigger_on_it(
    name, board, row, saved
):
    reducer = next(x for x in card_cost_links(test_card(name)) if x.what == "spells")
    assert kind(reducer) == ""
    assert casts_event(reducer).row == row
    got = mana_saved(test_card(name), BOARDS[board]).yours
    assert got.value == pytest.approx(saved, rel=0.05)
    assert got.status == "stated"
    assert AVERAGE_DECK in got.why


def test_a_one_shot_is_once_a_use():
    # "the next spell you cast this turn costs {1} less", on each attack: at most
    # one matching cast that turn, times its uses and the delivered share
    got = mana_saved(test_card("Hardened Berserker"), COMMANDER).yours
    assert 0 < got.value < 1
    plain = mana_saved(test_card("Ruby Medallion"), COMMANDER).yours.value
    assert got.value < plain


def test_a_tax_on_your_own_spells_is_negative():
    # "Green spells you cast cost {G} more": the no-deck colour stand-in's casts,
    # your own turns only, times the amount (a raise is no ceiling)
    got = mana_saved(test_card("Jade Leech"), COMMANDER).tax_yours
    assert got.value == pytest.approx(-_stand_in("Jade Leech", "G", COMMANDER))
    assert got.value < 0
    assert COLOUR_STAND_IN in got.why


def test_a_tax_on_two_kinds_at_once_is_unsized_on_the_opponents():
    # "Artifact and enchantment spells your opponents cast cost {2} more": two
    # kinds together are no measured kind
    got = mana_saved(test_card("Aura of Silence"), COMMANDER)
    assert got.tax_theirs.status == "unsized"
    assert got.tax_theirs.why == (NO_OPPOSING_CASTS,)
    assert got.yours.status == ""
    assert got.tax_yours.status == ""


def test_a_symmetric_tax_costs_you_and_the_opponents_apart():
    # "Noncreature spells cost {1} more to cast": your own noncreature casts as a
    # tax on you (G188), the opponents' as their own part, never netted
    got = mana_saved(test_card("Thalia, Guardian of Thraben"), COMMANDER)
    card = test_card("Thalia, Guardian of Thraben")
    mine = _by_hand(card, COMMANDER, "yours", "noncreature", "mean")
    theirs = _by_hand(card, COMMANDER, "theirs", "noncreature", "mean")
    assert got.tax_yours.value == pytest.approx(-mine)
    assert got.tax_theirs.value == pytest.approx(COMMANDER.opponents * theirs)
    assert CEILING not in got.tax_yours.why
    assert ONE_OPPONENT_TURN in got.tax_yours.why
    assert OPPONENTS_CARRIED in got.tax_theirs.why
    assert THEIRS_FLOOR in got.tax_theirs.why
    # a floor ("costs at least three mana") needs the spells' own costs
    floor = mana_saved(test_card("Trinisphere"), COMMANDER).tax_yours
    assert floor.status == "unsized"
    assert floor.why == (MINIMUM,)


def test_an_ability_reducer_is_unsized_and_counts_the_decks_abilities():
    alone = mana_saved(test_card("Training Grounds"), COMMANDER).abilities
    assert alone.status == "unsized"
    assert alone.why == (ABILITIES_CUT,)
    deck = [test_card(n) for n in ("Mother of Runes", "Grizzly Bears")]
    held = mana_saved(test_card("Training Grounds"), COMMANDER, deck=deck).abilities
    assert held.value == 0
    assert "deck cards holding a touched ability: 1" in held.why


@pytest.mark.parametrize(
    ("name", "why"),
    [
        ("Blasphemous Act", EARLIER_CAST),
        # its cut by your creatures' total power is read: the earlier cast
        ("Ghalta, Primal Hunger", EARLIER_CAST),
        ("Frogmite", EARLIER_CAST),
        ("Stoke the Flames", EARLIER_CAST),
        ("Treasure Cruise", EARLIER_CAST),
        ("Patron of the Kitsune", OWN_ARRIVAL_UNPRICED),
    ],
)
def test_a_cards_own_discount_is_its_arrival(name, why):
    got = mana_saved(test_card(name), COMMANDER)
    assert got.own_arrival.value == 0
    assert got.own_arrival.why == (why,)
    assert got.yours.status == ""


# invariant: asked as phase v0.155.0 says it, and the base has that pin
def test_a_condition_reads_the_one_condition_value():
    # "Dragons — Spells your opponents cast that target you or a permanent you control
    # cost {2} more to cast": how many of their spells aim at you nobody counts. Phase
    # types that kind since v0.155.0, as on every other such card: unsized, not the one
    # condition value over all their casts
    got = mana_saved(test_card("Monastery Siege"), LIMITED).tax_theirs
    assert (got.value, got.status) == (0, "unsized")
    assert got.why == (NO_OPPOSING_CASTS,)
    # "Max speed — Spells you cast cost {1} less to cast": a chance a file counts
    counted = mana_saved(test_card("Racers' Scoreboard"), LIMITED).yours
    assert CONDITION_VALUE not in counted.why
    assert ASKED_COUNTED in counted.why


def test_a_turn_window_reads_whose_turn_not_the_condition_value():
    # "During turns other than yours, spells you cast cost {1} less": your casts on
    # the opponent's turn alone, no condition value
    card = test_card("Geyser Drake")
    got = mana_saved(card, LIMITED).yours
    assert got.value == pytest.approx(
        _by_hand(card, LIMITED, "yours", "all", "1", window="other")
    )
    assert CONDITION_VALUE not in got.why
    # "Spells your opponents cast during your turn cost {1} more": the
    # opponents' casts on your turns alone
    taker = test_card("Tithe Taker")
    tax = mana_saved(taker, LIMITED).tax_theirs
    assert tax.value == pytest.approx(
        _by_hand(taker, LIMITED, "theirs", "all", "mean", window="own")
    )


def test_a_counted_amount_and_an_unplaced_narrowing_are_unsized():
    # (a count nobody holds is ONE since the packet p3-worth, row R2C.G1.w3)
    got = mana_saved(test_card("Animar, Soul of Elements"), COMMANDER).yours
    assert got.status == "quick pass"
    assert "R2C.G1.w3" in got.why
    (tax,) = card_cost_links(test_card("Terror of the Peaks"))
    assert not placed(tax)
    assert NO_GROUP.startswith("unsized")


def test_the_module_holds_no_number_but_zero_and_one():
    tree = ast.parse(Path(cost_impact.__file__).read_text())
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, int | float)
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Ruby Medallion", ""),
        ("Blasphemous Act", EARLIER_CAST),
        ("Ghalta, Primal Hunger", EARLIER_CAST),
        ("Frogmite", EARLIER_CAST),
        ("Training Grounds", ABILITIES_CUT),
        ("Aura of Silence", NO_OPPOSING_CASTS),
        ("Thalia, Guardian of Thraben", ""),
        ("God-Pharaoh's Statue", ""),
        ("Disruptor Flute", NAMED_CARD),
        ("Curse of Silence", ON_A_PLAYER),
        ("Sparks Ablaze", ON_A_SPELL),
        ("Animar, Soul of Elements", ""),  # read at ONE (row R2C.G1.w3)
    ],
)
def test_a_links_status_word_is_read_off_its_facts(name, word):
    # the word the coverage rows give a link the number leaves at 0
    first = next(
        x for x in card_cost_links(test_card(name)) if x.verb != "AbilityCostReduction"
    )
    assert link_status(first) == word


def test_a_keyword_link_names_its_keyword():
    (link,) = card_cost_links(test_card("Frogmite"))
    assert link.ability == "Frogmite|kw:Affinity"


@pytest.mark.parametrize(
    ("name", "row", "saved"),
    [
        # by hand: the share of turns with a second spell (data/event_rates.json) or
        # with an instant or sorcery cast (data/own_cast_rates.json), x the generic mana
        # there is to cut of {1} and {3} (its save over its mean: .87; 1.2 to 1.5). By
        # hand Melek is .574; the reader takes every such cast for the turn's first
        # (HIGH, .67): no file counts the turns with one
        ("Highspire Bell-Ringer", "second_spell", 0.29),
        ("Melek, Reforged Researcher", "cast:instant_sorcery", 0.62),
    ],
)
def test_the_nth_spell_each_turn_is_a_narrowing_not_a_condition(name, row, saved):
    # "The second spell you cast each turn costs {1} less": which spell it
    # touches, no condition value
    (link,) = card_cost_links(test_card(name))
    assert "NthSpellThisTurn" in link.narrowed
    assert not link.conditional
    assert casts_event(link).row == row
    assert casts_event(link).once
    got = mana_saved(test_card(name), COMMANDER).yours
    assert got.value == pytest.approx(saved, rel=0.1)


def test_a_reduction_of_coloured_mana_alone_is_unsized():
    # "Spells of the chosen type you cast cost {W}{U}{B}{R}{G} less to cast.
    # This effect reduces only the amount of colored mana you pay": it saves at
    # most each spell's coloured mana, which no input holds
    (link,) = card_cost_links(test_card("Morophon, the Boundless"))
    assert link.coloured_only
    got = mana_saved(test_card("Morophon, the Boundless"), COMMANDER).yours
    assert got.status == "unsized"
    assert got.why == (COLOURED_ONLY,)


@pytest.mark.parametrize(
    ("name", "which"),
    [
        ("Helm of Awakening", "all"),
        ("Thalia, Guardian of Thraben", "noncreature"),
        ("Lodestone Golem", "non:artifact"),
        ("Etherium Sculptor", "artifact"),
        ("Goblin Electromancer", "instant_sorcery"),
        ("Turri Island", "creature"),
        ("Ruby Medallion", "colour:R"),
        ("Goblin Warchief", ""),
        ("Highspire Bell-Ringer", ""),
    ],
)
def test_the_kind_is_read_by_structure(name, which):
    # a card type alone, one narrowing token that is a measured kind, a "non-"
    # token as every spell less its kind, a colour; a creature type or the Nth
    # spell each turn is no measured kind
    link = next(x for x in card_cost_links(test_card(name)) if x.what == "spells")
    assert kind(link) == which


#: The hand values (ADR-0070's amendment "the cost-change number reads your own
#: casts as measured"): the file's rows over the card's turns out, recomputed by
#: hand (``impact/cost-number-2/hand2.py``); each a two-sided range.
_HAND = [
    ("Ruby Medallion", "yours", LIMITED, 0.9661),
    ("Ruby Medallion", "yours", COMMANDER, 1.176),  # repinned: hold's level (slice H)
    (
        "Lodestone Golem",
        "tax_yours",
        COMMANDER,
        -1.324,
    ),  # repinned: hold's level (slice H)
    (
        "Lodestone Golem",
        "tax_theirs",
        COMMANDER,
        5.446,
    ),  # repinned: hold's level (slice H)
    (
        "Thalia, Guardian of Thraben",
        "tax_yours",
        COMMANDER,
        -0.837,
    ),  # repinned: hold's level (slice H)
    # in MOM's decks: .16 to .33 noncreature spells a turn for .24 to .44
    ("Thalia, Guardian of Thraben", "tax_yours", LIMITED, -0.8646),
    (
        "Sphere of Resistance",
        "tax_yours",
        COMMANDER,
        -3.328,
    ),  # repinned: hold's level (slice H)
    (
        "Sphere of Resistance",
        "tax_theirs",
        BRAWL,
        3.264,  # repinned: hold's level (slice H)
    ),  # repinned: Brawl length 8.225 (slice L)
    (
        "Highspire Bell-Ringer",
        "yours",
        COMMANDER,
        0.2867,
    ),  # the turns with a second spell (event_rates.json; ruling G731)
    # Goblins cast (ruling G731), half of your creature spells (G800)
    ("Goblin Warchief", "yours", COMMANDER, 0.4082),
    (
        "Helm of Awakening",
        "yours",
        COMMANDER,
        2.858,
    ),  # repinned: hold's level (slice H)
    (
        "Helm of Awakening",
        "theirs",
        COMMANDER,
        -10.258,
    ),  # repinned: hold's level (slice H)
    (
        "Grand Arbiter Augustin IV",
        "tax_theirs",
        COMMANDER,
        5.988,
    ),  # repinned: hold's level (slice H)
    (
        "Grand Arbiter Augustin IV",
        "tax_theirs",
        BRAWL,
        1.938,  # repinned: hold's level (slice H)
    ),  # repinned: Brawl length 8.225 (slice L)
    (
        "Grand Arbiter Augustin IV",
        "yours",
        COMMANDER,
        1.010,
    ),  # repinned: hold's level (slice H)
    # 1.6 on every turn it is out (1.12 at the one condition value of .7); max speed on
    # .07 .20 .31 .40 .46 .52 of own turns 5 to 10, half as each begins and half as it
    # ends, .36 of its turns
    ("Racers' Scoreboard", "yours", LIMITED, 0.5803),
]


@pytest.mark.parametrize(("name", "part", "board", "hand"), _HAND)
def test_the_hand_values(name, part, board, hand):
    got = getattr(mana_saved(test_card(name), board), part).value
    low, high = sorted((hand * 0.995, hand * 1.005))
    assert low <= got <= high


def test_a_measured_reduction_saves_its_amount_capped_by_each_spells_generic():
    # "Creature spells cost {2} less to cast", every player's: the mean of
    # min(2, generic) of your creature spells (CR 118.7a), and the opponents'
    # saving apart, negative to you
    card = test_card("Turri Island")
    got = mana_saved(card, LIMITED)
    assert got.yours.value == pytest.approx(
        _by_hand(card, LIMITED, "yours", "creature", "2")
    )
    assert got.yours.value < 2 * _by_hand(card, LIMITED, "yours", "creature", "mean")
    assert got.theirs.value == pytest.approx(
        -_by_hand(card, LIMITED, "theirs", "creature", "2")
    )
    assert MEASURED_CASTS in got.yours.why
    assert got.yours.status == "measured"


def test_a_raise_on_opponents_is_the_amount_times_their_casts():
    # "Spells your opponents cast cost {2} more to cast": no ceiling
    card = test_card("God-Pharaoh's Statue")
    got = mana_saved(card, BRAWL).tax_theirs
    assert got.value == pytest.approx(
        2 * _by_hand(card, BRAWL, "theirs", "all", "mean")
    )
    assert got.status == "carried"
    assert OPPONENTS_CARRIED not in got.why


def test_a_colour_reads_the_decks_own_share_with_a_deck():
    # with a deck: its own share of its spells of the colour times every spell's
    # savings; with none, the measured stand-in
    card = test_card("Ruby Medallion")
    deck = [test_card(n) for n in ("Lightning Bolt", "Shock", "Opt", "Mountain")]
    got = mana_saved(card, LIMITED, deck=deck).yours
    every = _by_hand(card, LIMITED, "yours", "all", "1")
    assert got.value == pytest.approx(2 / 3 * every)
    assert DECK_COLOUR in got.why
    alone = mana_saved(card, LIMITED).yours
    assert alone.value == pytest.approx(_stand_in("Ruby Medallion", "R", LIMITED, "1"))
    assert COLOUR_STAND_IN in alone.why


def test_the_carry_marks():
    # Commander: one opponent's turn of your casts a round (likely low), the
    # opponents' part three of limited's opponent; Brawl and Commander read
    # limited's kind mix
    thalia = test_card("Thalia, Guardian of Thraben")
    assert ONE_OPPONENT_TURN in mana_saved(thalia, COMMANDER).tax_yours.why
    assert ONE_OPPONENT_TURN not in mana_saved(thalia, BRAWL).tax_yours.why
    assert KIND_MIX in mana_saved(thalia, BRAWL).tax_yours.why
    assert KIND_MIX not in mana_saved(thalia, LIMITED).tax_yours.why
    helm = mana_saved(test_card("Helm of Awakening"), BRAWL).yours
    assert KIND_MIX not in helm.why
    # the colour stand-in reads your own turns alone: no opponent turn to carry
    ruby = mana_saved(test_card("Ruby Medallion"), COMMANDER).yours
    assert COLOUR_STAND_IN in ruby.why
    assert ONE_OPPONENT_TURN not in ruby.why


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Disruptor Flute", NAMED_CARD),
        ("Anointed Peacekeeper", NAMED_CARD),
        ("Curse of Silence", ON_A_PLAYER),
    ],
)
def test_a_change_the_link_cannot_place_is_held_on_every_part(name, word):
    # a card-name choice the link does not carry, or an Aura on a player: the
    # change falls on cards or a player the link does not name
    got = mana_saved(test_card(name), COMMANDER)
    for part in (got.yours, got.theirs, got.tax_yours, got.tax_theirs):
        assert part.status in ("", "unsized")
        assert part.value == 0
    assert word in (*got.tax_yours.why, *got.tax_theirs.why)


def test_defense_grid_is_known_wrong():
    # KNOWN WRONG, pinned: phase drops "except during its controller's turn" and
    # has no condition on the spell's controller's turn; the change reads as on
    # every spell at every turn. This test fails once the link carries a window.
    (link,) = card_cost_links(test_card("Defense Grid"))
    assert link.turns == ""
    assert not link.conditional
    got = mana_saved(test_card("Defense Grid"), LIMITED)
    assert got.tax_yours.value < 0
    assert got.tax_theirs.value > 0


def test_a_reduction_above_four_is_unsized():
    # the file holds the savings of amounts 1 to 4; a larger one is unsized
    got = mana_saved(test_card("Avatar Aang // Aang, Master of Elements"), LIMITED)
    assert got.yours.status == "unsized"
    assert ABOVE_FOUR in got.yours.why


def test_a_double_faced_card_counts_by_its_front_faces_colour():
    # the deck's colour share asks the shared read (card_colours): a transform
    # card's record carries no colours of its own, its front face's are red
    card = test_card("Ruby Medallion")
    deck = [test_card("Kruin Outlaw"), test_card("Opt")]
    got = mana_saved(card, LIMITED, deck=deck).yours
    every = _by_hand(card, LIMITED, "yours", "all", "1")
    assert got.value == pytest.approx(every / 2)
    assert got.value > 0


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize("name", ["Sparks Ablaze"])
def test_a_static_line_of_an_instant_or_sorcery_is_unsized(name):
    # CR 113.6: an instant's or sorcery's abilities usually function only while
    # it is on the stack, so no permanent's stay reads them
    got = mana_saved(test_card(name), COMMANDER)
    parts = (got.yours, got.theirs, got.tax_yours, got.tax_theirs)
    assert any(part.status == "unsized" for part in parts)
    for part in parts:
        assert part.value == 0
        assert part.status in ("", "unsized")
        if part.status:
            assert part.why == (ON_A_SPELL,)


def test_a_permanent_face_is_never_held_as_a_spell():
    # a permanent face whose other face is a spell keeps its link as before: an
    # equipment's counted reduction (by its bearer's power), a creature's sized
    # reduction (its adventure is the spell face)
    glamdring = test_card("Glamdring, Foe-hammer")
    (link,) = [x for x in card_cost_links(glamdring) if x.what == "spells"]
    assert not link.on_a_spell
    got = mana_saved(glamdring, COMMANDER).yours
    assert got.value > 0
    beluna = test_card("Beluna Grandsquall")
    links = [x for x in card_cost_links(beluna) if x.what == "spells"]
    assert links
    assert not any(x.on_a_spell for x in links)
    sized = mana_saved(beluna, COMMANDER).yours
    assert sized.value > 0
    assert ON_A_SPELL not in sized.why


# ── batch Q5c: an UNPRICED cut of the card's own spell (G259, G310; quick pass) ──

#: Bolt Bend's cut is for having a kind: the counted chance (row CN.2, G540),
#: impact/counts-tail/hand_cuts.py; the others:
#: (card, board) -> the hand value of impact/quick-pass/q5c/hand.py, which reads the
#: board's cast shares, the condition value and the board count, never the new code:
#: the cut (at most the card's own generic mana) x the share of seen copies cast
#: (x the board's count on the cast turn for a cut by a count) (x 0.7 for a
#: condition held)
OWN_CUT_HAND = {
    ("Bolt Bend", "limited"): 0.6758,
    ("Bolt Bend", "brawl"): 0.496,
    ("Bolt Bend", "commander"): 0.7809,
    # "if a creature died this turn", counted as it is cast (.49 .57 .58 on turns 4 to
    # 6; wave1-mends): 3 x .7885 cast x .5526
    ("Bone Picker", "limited"): 1.307153,
    ("Discontinuity", "limited"): 1.841924,
    ("Discontinuity", "brawl"): 1.213253,
    ("Discontinuity", "commander"): 1.586486,
    ("The Great Henge", "limited"): 0.182046,
    ("The Great Henge", "brawl"): 0.233312,
    ("The Great Henge", "commander"): 0.553731,
    # the count's cap binds (devotion x 1 at most its own generic 2: R1's mutation)
    ("Drag to the Underworld", "limited"): 1.308777,
    ("Drag to the Underworld", "brawl"): 0.980249,
    ("Drag to the Underworld", "commander"): 1.145243,
}


@pytest.mark.parametrize(("name", "board"), list(OWN_CUT_HAND))
def test_an_unpriced_own_cut_saves_its_amount_once_a_cast(name, board):
    """The mana its one cast saves, within 2% of the hand value both sides, quick
    pass, in its own part (never added to a cut of other spells)."""
    hand = OWN_CUT_HAND[(name, board)]
    got = mana_saved(test_card(name), BOARDS[board])
    assert hand * 0.98 < got.own_arrival.value < hand * 1.02
    assert got.own_arrival.status == cost_impact.QUICK
    assert cost_impact.OWN_CUT_ONCE in got.own_arrival.why
    assert got.yours.status == ""


@pytest.mark.parametrize("name", ["Drag to the Underworld"])
def test_the_count_is_capped_at_the_cards_own_generic_mana(name):
    # a literal for the snapshot's scan: the hand table's names are not read by it
    (link,) = card_cost_links(test_card(name))
    assert link.board_count
    assert link_status(link) == ""


def test_a_cut_by_a_count_reads_the_count_the_board_carries():
    (link,) = card_cost_links(test_card("The Great Henge"))
    assert link.board_count == "power:yours"
    assert link_status(link) == ""
    got = mana_saved(test_card("The Great Henge"), LIMITED).own_arrival
    assert cost_impact.OWN_CUT_COUNTED in got.why
    assert CONDITION_VALUE not in got.why


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Emrakul, the Promised End", cost_impact.OWN_CUT_COUNT),
        ("March of Otherworldly Light", cost_impact.OWN_CUT_PAID),
    ],
)
# invariant: an unread cut keeps its word on the base too
def test_an_own_cut_the_quick_pass_does_not_read_keeps_its_word(name, word):
    got = mana_saved(test_card(name), LIMITED).own_arrival
    assert got.value == 0
    assert got.status == "unsized"
    assert got.why == (word,)
    own = next(x for x in card_cost_links(test_card(name)) if x.what == "itself")
    assert link_status(own) == word


def test_an_own_cut_paid_another_way_is_on_the_no_value_list():
    # decision 78 (1)'s words "paid another way" (the March cycle's exiled cards)
    from mtg_utils._analysis.links import ability_classes

    assert ability_classes.NO_VALUE_LINKS[cost_impact.OWN_CUT_PAID] == "N8"


# ── fix round 1 of batch Q5c (G336) ───────────────────────────────────────────────


def test_a_rebound_second_cast_reads_no_own_cut():
    """F1: rebound casts the card "without paying its mana cost" (CR 702.88a), an
    alternative cost (CR 118.9): there is no mana to cut (CR 601.2f)."""
    from mtg_utils._analysis.links import families as fm

    card = test_card("Unnatural Summons")
    assert mana_saved(card, LIMITED).own_arrival.value > 0
    again = mana_saved(card, cast_again(LIMITED, 0)).own_arrival
    assert again.value == 0
    assert again.why == (cost_impact.OWN_CUT_FREE_SECOND,)
    parts = [f.part for f in fm._second_cast_read(card, LIMITED, None)]
    assert parts
    assert not any("cost changes" in part for part in parts)


def _with_power_four(card, board):
    """Bolt Bend's "if you control a creature with power 4 or greater" over its cast
    turns, from ``kinds_held.json`` (the first cell: one or more; past 12, turn 12's)."""
    held = having.kinds_held()["held"]["Power:GE:4"]
    return sum(
        share * held[str(min(turn, 12))][0]
        for turn, share in cast_turns(printed_value(card), board, stays_as(card))
    )


def test_a_paid_second_casts_cut_reads_the_second_casts_own_generic_mana():
    """F1: machinery only (no card holds a paid second cast with an own cut it
    reads): the cap is the second cast's generic mana (CR 118.7a), never the
    first cast's."""
    card = test_card("Bolt Bend")
    (link,) = card_cost_links(card)
    assert link.amount == 3
    first = mana_saved(card, LIMITED).own_arrival.value
    board = cast_again(LIMITED, 2)
    got = mana_saved(card, board).own_arrival
    # CN.2: a counted chance replaces the one condition value (G540)
    assert got.value == pytest.approx(2 * _with_power_four(card, board))
    assert 0 < got.value < first


def test_a_second_casts_coloured_symbols_come_off_its_cuts_cap(monkeypatch):
    """Fix round 2 (G341): machinery only (no card holds a paid second cast with an
    own cut it reads): a second cast of mana value 4 whose cost carries two coloured
    symbols has two generic mana, which a cut of 3 never passes (CR 118.7a); with
    no coloured symbol the cut of 3 is whole."""
    from mtg_utils._analysis.links.cast_turn import SecondCast

    card = test_card("Bolt Bend")
    board = cast_again(LIMITED, 4)
    chances = _with_power_four(card, board)

    def second(pips):
        return lambda _card, _printed: SecondCast(
            "Bolt Bend", "flashback", "flashback", 4.0, "", pips
        )

    monkeypatch.setattr(cost_impact, "second_cast", second(2))
    coloured = mana_saved(card, board).own_arrival.value
    monkeypatch.setattr(cost_impact, "second_cast", second(0))
    plain = mana_saved(card, board).own_arrival.value
    assert coloured == pytest.approx(2 * chances)
    assert plain == pytest.approx(3 * chances)


def test_a_cut_the_spell_makes_before_it_is_countered_is_never_kept():
    """F2: Suspicious Detonation can't be countered; its saving happens at the cast,
    countered or not, so its kept parts hold no mana saved."""
    from mtg_utils._analysis.links.uncounterable_impact import kept

    card = test_card("Suspicious Detonation")
    assert mana_saved(card, LIMITED).own_arrival.value > 0
    got = kept(card, LIMITED)
    assert got.parts
    assert not any(name.startswith("cost") for name, *_rest in got.parts)


# invariant: a bar that keeps life down reads nothing
def test_an_upward_life_bar_the_base_admits_still_reads_its_figure():
    """F4: only a bar that keeps your life DOWN at a printed number is out. Elenda's
    "life total greater than your starting life total" reaches up and names no
    printed number: the boost family still reads it (the +5/+5 arm, "at least 10
    greater", keeps its high-threshold word apart)."""
    from mtg_utils._analysis.links import families as fm

    boosts = next(f for f in fm.FAMILIES if f.name == "boost")
    figs = boosts.read(test_card("Elenda, Saint of Dusk"), LIMITED, None)
    assert any(f.value and f.status == "quick pass" for f in figs)


# ── a saved mana that had a use (the owner's decision 114; ADR-0070's amendment "a
# saved mana that had a use"). Hand values by
# ~/mtg/tuner-work/cause-graph/impact/saved-mana-use/hand.py (hand-head.txt): each own
# turn's saving (your turn and the opponent's turn after it) held as that many extra
# mana, read at data/mana_use_share.json's share between its whole rows, every product
# and sum done from the JSON; only the turn profiles taken from the shared machinery.

_RED = ("Lightning Bolt", "Shock", "Opt", "Mountain")


@pytest.mark.parametrize(
    ("name", "deck", "part", "board", "hand"),
    [
        # a colour's static cut, the deck's red share (2/3) of each turn's saving
        ("Ruby Medallion", _RED, "yours", LIMITED, 0.474644),
        ("Ruby Medallion", _RED, "yours", BRAWL, 0.466670),
        # the same with no deck: the colour stand-in, your own turns only
        ("Ruby Medallion", None, "yours", LIMITED, 0.296377),
        ("Ruby Medallion", None, "yours", BRAWL, 0.292885),
        # a measured kind (instants and sorceries)
        ("Goblin Electromancer", None, "yours", LIMITED, 0.183105),  # from the code
        ("Goblin Electromancer", None, "yours", BRAWL, 0.171511),
        # a creature type: as often as one enters (join-readers/hand.py --spent)
        ("Goblin Warchief", None, "yours", LIMITED, 0.0174),  # from the code
        ("Goblin Warchief", None, "yours", BRAWL, 0.1383),  # half of them (G800)
        # its own cut by a count (greatest power), the count's mana held that turn
        ("The Great Henge", None, "own_arrival", LIMITED, 0.036676),  # from the code
        ("The Great Henge", None, "own_arrival", BRAWL, 0.060722),
    ],
)
def test_a_saving_is_read_as_mana_that_had_a_use(name, deck, part, board, hand):
    """Decision 114: a mana saved on a cast is one more mana held that turn, counted
    at the share made extra mana had a use. The range excludes the gross (about
    three times it), the deck's share taken outside the share (Ruby Medallion 0.4792
    on limited), the nearest whole mana (Goblin Electromancer 0) and the diagnosis's
    k-row reading (The Great Henge 0.5478 on limited, 0.4168 on Brawl)."""
    cards = [test_card(n) for n in deck] if deck else None
    got = mana_saved(test_card(name), board, deck=cards)
    used = getattr(got, USED[part])
    assert 0.998 * hand < used.value < 1.002 * hand
    # the gross stays beside it, never added to it
    assert getattr(got, part).value > 2 * used.value


def test_a_saving_with_a_use_is_stated_and_says_why():
    """The share was measured on made mana and is borrowed for a saving (decision
    114): stated where the gross is measured; a quick-pass own cut stays quick pass."""
    deck = [test_card(n) for n in _RED]
    got = mana_saved(test_card("Ruby Medallion"), LIMITED, deck=deck)
    assert got.yours.status == "measured"
    assert got.yours_used.status == "stated"
    assert SAVED_AT_USE in got.yours_used.why
    assert DECK_COLOUR in got.yours_used.why
    henge = mana_saved(test_card("The Great Henge"), BRAWL).own_arrival_used
    assert henge.status == "quick pass"


def test_a_tax_keeps_its_gross_mana_alone():
    """A tax on you or on the opponents is no extra mana for you: no part with a
    use; its gross parts as the hand values above, by the decks of its own set (MOM)."""
    got = mana_saved(test_card("Thalia, Guardian of Thraben"), LIMITED)
    assert got.yours_used == Part()
    assert got.own_arrival_used == Part()
    assert -0.868 < got.tax_yours.value < -0.861  # from the code
    assert 0.923 < got.tax_theirs.value < 0.931  # from the code


# invariant: decision 114 reads the rocks' share and never changes it: a rock's mana
# that had a use is the base's to the bit
@pytest.mark.parametrize(
    ("board", "base"),
    [(LIMITED, 1.109731916405712), (BRAWL, 1.106765635055736)],  # from the code
)
def test_a_rocks_mana_with_a_use_is_unchanged(board, base):
    from mtg_utils._analysis.links.mana_use import mana_with_a_use

    got = mana_with_a_use(test_card("Arcane Signet"), board).yours
    assert got == pytest.approx(base, rel=1e-12, abs=0)


def test_the_registry_counts_the_saving_with_a_use():
    """The cost family's counted figure for your saving is its part with a use (its
    coverage value and status, its plan part); the gross is a figure beside it, INFO."""
    from mtg_utils._analysis.links import families as fm

    fam = next(f for f in fm.FAMILIES if f.name == "cost")
    assert fm.MANA_WITH_A_USE in fam.units
    card = test_card("Ruby Medallion")
    figs = {f.part: f for f in fam.read(card, BRAWL, None)}
    assert figs["yours_used"].unit == fm.MANA_WITH_A_USE
    assert figs["yours"].unit == fm.MANA_SAVED
    assert SAVED_INFO in figs["yours"].words
    assert SAVED_INFO not in figs["yours_used"].words
    (link,) = card_cost_links(card)
    noted: list[str] = []
    value = fam.value(card, link, None, BRAWL, noted.append)
    assert value == pytest.approx(figs["yours_used"].value)
    assert noted == ["stated"]
    assert fam.parts is not None
    (part,) = fam.parts(card, link, None, BRAWL)
    assert part[:2] == ("yours", fm.MANA_WITH_A_USE)
    assert part[2] == pytest.approx(figs["yours_used"].value)
