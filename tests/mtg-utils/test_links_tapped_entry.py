"""The price of a land entering tapped (ADR-0070's amendment "the price of a land
entering tapped"): the measured input (``data/tapped_land_price.json``), the read of
the chance a land enters untapped by kind and land-drop turn
(``card_classify.untapped_chance``, beside ``enters_untapped``), and the land's
negative mana link (``ManaLink`` kind ``tapped_entry``) the mana number reads.
Real cards only (``mtg_utils.testkit``); numbers through the public entry
(``mana_made``) on the real boards, each inside a two-sided range around a value
computed by hand (``~/mtg/tuner-work/cause-graph/impact/tapped-land-number/
hand-values.txt``)."""

from __future__ import annotations

import hashlib
import json
from importlib.resources import files

import pytest

from mtg_utils._analysis.links.deaths import ability_key
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.labels import makes_mana, ramp_links
from mtg_utils._analysis.links.life import ENTRY_PAYMENT, card_life_links
from mtg_utils._analysis.links.life_impact import life_moved
from mtg_utils._analysis.links.mana import (
    AS_PLAYED_WORD,
    BOUNCE_WORD,
    CHOICE_WORD,
    SHOCK_WORD,
    TAPPED_ENTRY,
    card_mana_links,
)
from mtg_utils._analysis.links.mana_impact import (
    TAPPED_PRICE_READ,
    land_drop_turns,
    link_mana,
    mana_made,
    tapped_drop_turns,
    tapped_entries_price,
    tapped_entry_status,
    tapped_price_on,
)
from mtg_utils._card_ir.crosswalk.reads import taps_itself_entering
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.card_classify import (
    ALWAYS,
    BASICS,
    CHOICE,
    NEVER,
    OPPONENTS,
    STARTING,
    DeckLands,
    enters_untapped,
    tapped_entries,
    tapped_land_price,
    untapped_chance,
    untapped_key,
    untapped_status,
)
from mtg_utils.testkit import test_card

# ── The input: the measurement's own output, byte for byte ─────────────────────


def test_the_data_file_is_the_scripts_byte_for_byte():
    """``data/tapped_land_price.json`` is the output of
    ``impact/tapped-turn1-measured/tapped_land_inputs.py``: the saved script of
    ``impact/tapped-land-price/`` run unchanged over that folder's ``price.csv``
    and ``conditional.csv``, extended by the turn-1 run's ``turn1.json``
    (``impact/turn1-tapped-land/``) and its re-derivation, copied unchanged:
    its digest is pinned."""
    raw = files("mtg_utils").joinpath("data/tapped_land_price.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "465e935f211c124be6176cb455a65859fac36d4576ba09e906c3808dd6acd53f"
    )


def test_the_input_holds_the_re_derived_figure():
    data = json.loads(
        files("mtg_utils").joinpath("data/tapped_land_price.json").read_text()
    )
    known = data["known_answers"]["use_4_held_out"]
    assert known["value"] == data["price"]["use"]["4"] == 0.612784
    assert known["spent"] == 7427724
    assert known["turns"] == data["price"]["basic_drops"]["4"] == 12121275
    assert data["read"] == "as_played"
    # the conditional kinds' re-derived figure (rederive-tapped-conditional)
    life = data["known_answers"]["a_k_4_life_le"]
    assert (life["spent"], life["turns"]) == (15514, 29648)
    cell = data["conditional_as_played"]["life_le"]["by_turn"]["4"]
    assert (cell["tapped_drops"], cell["a"]) == (29648, 0.523273)
    assert data["boards"] == {
        "limited": "measured",
        "brawl": "carried",
        "commander": "carried",
    }


# ── The read: the chance a land enters untapped, beside enters_untapped ─────────


def _deck(*names: str) -> DeckLands:
    return DeckLands.of([test_card(n) for n in names])


@pytest.mark.parametrize(
    ("name", "deck", "multiplayer", "untapped"),
    [
        # a shock land: the player's choice (pay 2 life)
        ("Hallowed Fountain", (), False, True),
        ("Azorius Guildgate", ("Plains", "Island"), True, False),
        # a check land: a third of the deck's other lands of a type
        ("Glacial Fortress", ("Plains", "Island", "Forest"), False, True),
        ("Glacial Fortress", ("Forest", "Forest", "Forest"), False, False),
        ("Spirebluff Canal", (), False, True),
        # a slow land: met (untapped from the third land drop on)
        ("Deserted Beach", (), False, True),
        # a battle land: half the deck's other lands basic
        ("Canopy Vista", ("Plains", "Island"), False, True),
        ("Canopy Vista", (), False, False),
        # a bond land: two or more opponents
        ("Spectator Seating", (), True, True),
        ("Spectator Seating", (), False, False),
        ("Den of the Bugbear", ("Mountain",), False, False),
        ("Forest", (), False, True),
    ],
)
def test_enters_untapped_answers_as_before(name, deck, multiplayer, untapped):
    """``enters_untapped`` reads the one walk (``tapped_entries``) and answers
    as it did on main (the whole-bulk proof: ``impact/tapped-land-number/
    read_proof.txt``, 0 differences in 354,470 answers)."""
    card = test_card(name)
    assert enters_untapped(card, _deck(*deck), multiplayer=multiplayer) is untapped


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("Azorius Guildgate", ALWAYS),
        ("Hallowed Fountain", CHOICE),
        ("Glacial Fortress", "sub_any"),
        ("Spirebluff Canal", "other_le"),
        ("Deserted Beach", "other_ge"),
        ("Canopy Vista", "basic_ge"),
        ("Realm of Koh", "basic_any"),
        ("Minas Tirith", "leg_cre"),
        ("Country Roads", "mount_vehicle"),
        ("The Lonely Mountain", "equip"),
        ("Den of the Bugbear", "if_other_ge"),
        ("Abandoned Campground", "life_le"),
        ("Port Town", "reveal"),
        ("Spectator Seating", OPPONENTS),
        ("Desert Cenote", STARTING),
        ("Starting Town", "early:3"),
        # a condition the read places nowhere: read as tapped
        ("Taiga Stadium", NEVER),
        ("Mystic Sanctuary", NEVER),
    ],
)
def test_each_kind_is_read_by_its_structure(name, key):
    keys = [
        untapped_key(entry)
        for tree in trees_for(test_card(name))
        for entry in tapped_entries(tree)
    ]
    assert keys == [key]


def test_a_shock_lands_tap_is_what_declining_it_does():
    """Hallowed Fountain's tap is the ``MayCost`` mode's ``decline`` effect:
    read only with ``declinable`` (the land passes read it as no tap)."""
    (entry,) = [
        e for t in trees_for(test_card("Hallowed Fountain")) for e in tapped_entries(t)
    ]
    assert taps_itself_entering(entry.unit, declinable=True)
    assert not taps_itself_entering(entry.unit)
    # Echoing Deeps's "you may have this land enter tapped as a copy" is no tap of
    # its own entry: no bearing
    assert untapped_chance(test_card("Echoing Deeps"), 2, opponents=1) == 1.0


@pytest.mark.parametrize(
    ("name", "turn", "opponents", "chance"),
    [
        ("Starting Town", 3, 1, 1.0),
        ("Starting Town", 4, 1, 0.0),
        ("Spectator Seating", 2, 1, 0.0),
        ("Spectator Seating", 2, 3, 1.0),
        # tapped only for the starting player: one seat of the game's players
        ("Desert Cenote", 5, 1, 0.5),
        ("Desert Cenote", 5, 3, 0.75),
        ("Azorius Guildgate", 4, 1, 0.0),
        ("Hallowed Fountain", 1, 1, 1.0),
        ("Forest", 1, 1, 1.0),
    ],
)
def test_the_rules_chances(name, turn, opponents, chance):
    assert untapped_chance(test_card(name), turn, opponents=opponents) == chance


def test_a_measured_kind_reads_the_file_by_own_turn():
    measured = tapped_land_price()["conditional"]
    for turn in (1, 2, 5, 20):
        assert (
            untapped_chance(test_card("Glacial Fortress"), turn, opponents=1)
            == (measured["sub_any"]["untapped_by_turn"][str(turn)])
        )
    # past the last turn, the last value
    assert (
        untapped_chance(test_card("Spirebluff Canal"), 40, opponents=1)
        == (measured["other_le"]["untapped_by_turn"]["20"])
    )
    # a battle land reads the slow land's share (stated)
    assert (
        untapped_chance(test_card("Canopy Vista"), 3, opponents=1)
        == (measured["other_ge"]["untapped_by_turn"]["3"])
    )
    assert untapped_status("other_ge", "limited") == "measured"
    assert untapped_status("other_ge", "commander") == "carried"
    assert untapped_status(BASICS, "limited") == "stated"
    assert untapped_status(ALWAYS, "brawl") == "rule"


# ── The link and the number ─────────────────────────────────────────────────────


def _tapped(name: str) -> list:
    return [
        link for link in card_mana_links(test_card(name)) if link.kind == TAPPED_ENTRY
    ]


def test_a_land_drop_face_has_one_link_per_tapped_entry_keyed_to_its_unit():
    (link,) = _tapped("Azorius Guildgate")
    (tree,) = trees_for(test_card("Azorius Guildgate"))
    (entry,) = tapped_entries(tree)
    assert link.ability == ability_key(tree, entry.index, entry.unit)
    assert (link.amount, link.net, link.whose, link.land_source) == (
        -1,
        -1,
        "yours",
        True,
    )
    assert link.enters_tapped
    assert not link.repeatable
    # not in the mana family's label: it makes no mana (the ramp row never sees it)
    assert not makes_mana(link)
    assert link not in ramp_links(test_card("Azorius Guildgate"))
    # a land with no tapped entry, and a nonland that enters tapped, have none
    assert _tapped("Forest") == []
    assert _tapped("Coldsteel Heart") == []


def test_a_rock_that_enters_tapped_already_waits_its_arrival_turn():
    """The design's check for a nonland (Coldsteel Heart): the mana number
    already holds a card's own activated mana ability a turn where the card
    enters tapped (``mana_impact._wait``: ``enters_tapped``), so it builds no
    tapped-entry link."""
    (link,) = [
        link
        for link in card_mana_links(test_card("Coldsteel Heart"))
        if link.kind == "mana"
    ]
    assert link.enters_tapped
    assert link.delivery == "activated"


#: The hand values (``impact/tapped-land-number-2/hand-values.txt``, own turn 1
#: since ``impact/tapped-turn1-measured/hand-values.txt``: by hand from the file and
#: the run's own rows, not the number's code), mana a game, limited / Brawl /
#: Commander. AS PLAYED, the number's (the owner's decision 1): a land that always
#: enters tapped ``-sum_t q(t) x as_played(t)``; a conditional kind
#: ``-T_k x sum_t r_k(t) x a_k(t)`` on its own rows (decision 13); own turn 1 the
#: kind's measured turn-1 cell (decision 23, carried).
AS_PLAYED = -0.292460
HAND_AS_PLAYED = {
    "Azorius Guildgate": (AS_PLAYED,) * 3,
    "Raging Ravine": (AS_PLAYED,) * 3,
    "Glacial Fortress": (-0.047626,) * 3,
    "Spirebluff Canal": (-0.138540,) * 3,
    "Deserted Beach": (-0.032587,) * 3,
    "Port Town": (-0.187331,) * 3,
    "Den of the Bugbear": (-0.207629,) * 3,
}
#: FORCED (``use``), the ceiling printed beside:
#: ``-sum_t P(played on t) x (1 - u(t)) x use(t)``.
HAND_FORCED = {
    "Azorius Guildgate": (
        -0.508615,
        -0.514576,
        -0.487599,
    ),  # repinned: Brawl length 8.225 (slice L)
    "Glacial Fortress": (
        -0.102278,
        -0.106931,
        -0.093619,
    ),  # repinned: Brawl length 8.225 (slice L)
    "Spirebluff Canal": (
        -0.248305,
        -0.239352,
        -0.251724,
    ),  # repinned: Brawl length 8.225 (slice L)
    "Deserted Beach": (
        -0.150387,
        -0.159118,
        -0.136235,
    ),  # repinned: Brawl length 8.225 (slice L)
    "Port Town": (-0.233783, -0.230567, -0.230334),
    "Raging Ravine": (
        -0.508615,
        -0.514576,
        -0.487599,
    ),  # repinned: Brawl length 8.225 (slice L)
    "Den of the Bugbear": (-0.358188, -0.353782, -0.351335),
}
TOL = 0.002


@pytest.mark.parametrize("name", sorted(HAND_AS_PLAYED))
def test_mana_made_reads_the_as_played_price_by_hand(name):
    """``mana_made``, the public entry, inside a two-sided range around the
    hand value on each board."""
    for board, want in zip(
        (LIMITED, BRAWL, COMMANDER), HAND_AS_PLAYED[name], strict=True
    ):
        got = mana_made(test_card(name), board)
        assert want - TOL < got < want + TOL, (name, board.name, got)


@pytest.mark.parametrize("name", sorted(HAND_FORCED))
def test_the_forced_price_is_the_ceiling_beside(name):
    card = test_card(name)
    links = _tapped(name)
    for board, want in zip((LIMITED, BRAWL, COMMANDER), HAND_FORCED[name], strict=True):
        got = tapped_entries_price(links, card, board, "use")
        assert want - TOL < got < want + TOL, (name, board.name, got)
        assert got <= mana_made(card, board) + TOL / 10


def test_the_read_is_as_played_by_default():
    assert TAPPED_PRICE_READ == tapped_land_price()["read"] == "as_played"


@pytest.mark.parametrize(
    "name",
    [
        "Canopy Vista",
        "Spectator Seating",
        "Starting Town",
        "Desert Cenote",
        "Taiga Stadium",
    ],
)
def test_a_kind_with_no_measured_row_is_unsized_as_played_with_its_word(name):
    """A figure is used only for the kind of card it was measured on (the
    owner's decision 13): a battle, bond or starting-player land, Starting Town
    and a condition read nowhere have no as-played row: 0 with the word."""
    (link,) = _tapped(name)
    assert link.unpriced == (AS_PLAYED_WORD,)
    assert link_mana(link, test_card(name), BRAWL) == 0.0


def test_a_conditional_kind_reads_its_own_rows_never_the_chance_twice():
    """``-T_k x sum_t r_k(t) x a_k(t)``: r_k is the turn mix of the kind's
    TAPPED drops, so the chance of entering tapped is in it already and is
    never multiplied in again; own turn 1 reads the kind's measured turn-1 cell;
    a thin cell reads the kind's share pooled over its turns 2..20 (a slow
    land's turn 2)."""
    row = tapped_land_price()["conditional_as_played"]["other_ge"]
    assert row["by_turn"]["2"]["mark"].startswith("thin")
    assert row["by_turn"]["2"]["a"] == row["later_turns_pooled_a"]
    assert row["by_turn"]["1"]["a"] != tapped_land_price()["price"]["use"]["1"]
    want = -row["tapped_share"] * sum(
        cell["r"] * cell["a"] for cell in row["by_turn"].values()
    )
    card = test_card("Deserted Beach")
    assert tapped_entries_price(_tapped("Deserted Beach"), card, BRAWL) == (
        pytest.approx(want)
    )
    assert sum(cell["r"] for cell in row["by_turn"].values()) == pytest.approx(
        1.0, abs=1e-5
    )


def test_a_shock_land_whose_choice_comes_first_pays_its_life():
    """Multiversal Passage: "choose a basic land type. Then you may pay 2 life.
    If you don't, it enters tapped": the tap sits in the decline's sub ability,
    after the choice (``reads.taps_itself_entering``'s decline chain)."""
    card = test_card("Multiversal Passage")
    (link,) = _tapped("Multiversal Passage")
    assert link.unpriced == (SHOCK_WORD,)
    (pay,) = [p for p in card_life_links(card) if p.surface == ENTRY_PAYMENT]
    assert pay.amount == 2
    got = life_moved(card, LIMITED).yours
    assert -0.4294 - TOL < got < -0.4294 + TOL  # as often as counted: .215 x 2


def test_a_shock_land_loses_no_mana_and_pays_its_life():
    """The owner's decision 2: the player pays 2 life when the mana has a use
    (CR 119.4), so no mana is lost (the mana link says the life is counted)
    and the life number counts ``-2 x sum_t P(t) x use(t)`` on your side; on limited,
    where such lands were counted, 2 life on .215 of the plays, and the mana of the
    other plays is lost (his decision 279: ``test_links_open_top_2d``)."""
    card = test_card("Hallowed Fountain")
    (link,) = _tapped("Hallowed Fountain")
    assert link.unpriced == (SHOCK_WORD,)
    assert SHOCK_WORD.endswith("no mana lost")
    assert mana_made(card, BRAWL) == mana_made(card, COMMANDER) == 0.0
    (pay,) = [p for p in card_life_links(card) if p.surface == ENTRY_PAYMENT]
    assert (pay.route, pay.amount, pay.whose, pay.ability) == (
        "pay",
        2,
        "yours",
        link.ability,
    )
    for board, want in zip(
        (LIMITED, BRAWL, COMMANDER),
        (-0.4294, -1.029152, -0.975198),
        strict=True,  # repinned: Brawl length 8.225 (slice L)
    ):
        got = life_moved(card, board)
        assert want - TOL < got.yours < want + TOL, (board.name, got)
        assert (got.theirs, got.everyone, got.aimed) == (0.0, 0.0, 0.0)


def test_the_life_paid_is_read_from_the_tree():
    """The Black Gate pays 3 life (its tree's amount, not a number typed in);
    Theorist's Sanctum's behold is no life: no life link, its own word."""
    (pay,) = [
        p
        for p in card_life_links(test_card("The Black Gate"))
        if p.surface == ENTRY_PAYMENT
    ]
    assert pay.amount == 3
    sanctum = test_card("Theorist's Sanctum")
    assert not [p for p in card_life_links(sanctum) if p.surface == ENTRY_PAYMENT]
    (link,) = _tapped("Theorist's Sanctum")
    assert link.unpriced == (CHOICE_WORD,)


def test_a_land_that_returns_a_land_pays_the_tapped_price():
    """Arid Archway's second mana is the returned land's own (G709.1), so it pays what
    any tapped land pays; a land that gives lands up for good keeps the word."""
    (link,) = _tapped("Arid Archway")
    assert link.unpriced == ()
    paid = link_mana(link, test_card("Arid Archway"), BRAWL)
    assert paid == pytest.approx(AS_PLAYED, abs=1e-6)
    (field,) = _tapped("Lotus Field")
    assert field.unpriced == (BOUNCE_WORD,)
    assert link_mana(field, test_card("Lotus Field"), BRAWL) == 0.0


def test_the_price_is_added_past_the_floor():
    """The card's other links keep their floor at 0; the tapped entry's price is
    added past it: a land that always enters tapped and makes more than its
    land drop (Krosan Verge's two lands found) reads its plain number less the
    price; a plain tapped land reads the price below 0."""
    card = test_card("Krosan Verge")
    price = tapped_entries_price(_tapped("Krosan Verge"), card, BRAWL)
    plain = mana_made(card, BRAWL, accepts=lambda link: link.kind != TAPPED_ENTRY)
    assert price == pytest.approx(AS_PLAYED, abs=1e-6)  # the hand value's 6 places
    assert price < 0 < plain
    assert mana_made(card, BRAWL) == pytest.approx(plain + price)
    assert mana_made(test_card("Azorius Guildgate"), BRAWL) < 0


def test_the_land_drop_turns_are_the_boards_land_drops():
    for board in (LIMITED, BRAWL, COMMANDER):
        turns = land_drop_turns(board)
        assert sum(share for _t, share in turns) == pytest.approx(1.0)
        # turns 1 and 2 hold every game's land drop: the same share
        assert turns[0][1] == pytest.approx(turns[1][1])
        assert turns[0][0] == 1


def test_the_price_reads_the_files_tables_by_turn():
    price = tapped_land_price()["price"]
    assert tapped_price_on(4, "use") == price["use"]["4"] == 0.612784
    assert tapped_price_on(40, "use") == price["use"]["20"]
    # as played, the default: turn 1 reads the measured K1 cell (the file's
    # as-played table is 1 by construction there)
    assert tapped_price_on(1) == price["as_played_turn1"]["pooled"] == 0.118565
    assert tapped_price_on(2) == price["as_played"]["2"]
    assert tapped_price_on(40) == price["as_played"]["20"]


def test_the_as_played_weights_are_the_turns_tapped_lands_were_played():
    """q(t): the file's share of unconditional tapped-land drops on own turn t,
    its ``tapped_drops`` over their sum."""
    turns = tapped_drop_turns()
    drops = tapped_land_price()["price"]["tapped_drops"]
    total = sum(drops.values())
    assert sum(q for _t, q in turns) == pytest.approx(1.0, abs=1e-5)
    for turn, q in turns:
        assert q == pytest.approx(drops[str(turn)] / total, abs=1e-6)
    assert turns[0] == (1, pytest.approx(0.383838))


def test_status_as_played_is_carried_where_turn_one_reads_the_measured_cell():
    """As played, own turn 1 reads the kind's measured turn-1 cell (carried: the
    hand mix measured, the rate carried from basic drops): a kind with a tapped
    drop on turn 1 (an unconditional tapped land, a check land) is ``carried``
    on every board, limited included; the fast land has none (no turn-1 cell
    in its row) and keeps the file's status, measured on limited, carried
    elsewhere."""
    for name in ("Azorius Guildgate", "Glacial Fortress"):
        (link,) = _tapped(name)
        for board in (LIMITED, BRAWL):
            assert tapped_entry_status(link, test_card(name), board) == "carried"
    (fast,) = _tapped("Spirebluff Canal")
    canal = test_card("Spirebluff Canal")
    assert tapped_entry_status(fast, canal, LIMITED) == "measured"
    assert tapped_entry_status(fast, canal, BRAWL) == "carried"


def test_status_forced_is_the_worse_of_two_and_unsized_keeps_the_files():
    card = test_card("Azorius Guildgate")
    (link,) = _tapped("Azorius Guildgate")
    assert tapped_entry_status(link, card, LIMITED, "use") == "measured"
    assert tapped_entry_status(link, card, BRAWL, "use") == "carried"
    vista = test_card("Canopy Vista")
    (stated,) = _tapped("Canopy Vista")
    assert tapped_entry_status(stated, vista, LIMITED, "use") == "stated"
    # as played, an unsized link (no row: it prices nothing) keeps the file's
    # status
    assert tapped_entry_status(stated, vista, LIMITED) == "measured"
