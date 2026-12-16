"""The arrivals number (ADR-0070's amendment "the arrivals number: the graveyard
supply and one-shot reanimation"; the design
``drafts/design-counter-and-arrivals-numbers.md`` PART B, slice A1): the cards a
card puts onto the battlefield without casting them, per seen copy, as events,
with the arriving creatures' presence beside them in points. Real cards only
(``mtg_utils.testkit``); every value through the public ``arrivals`` on the real
boards, inside a two-sided range around a value computed by hand from the data
files alone (``~/mtg/tuner-work/cause-graph/impact/arrivals-number-a1/hand.py``,
``hand-values.txt``), each with the other reading of the owner's question Q4
(untimed) beside it."""

from __future__ import annotations

import ast
import dataclasses
import inspect
import pathlib

import pytest

from mtg_utils._analysis.links import arrivals_impact
from mtg_utils._analysis.links.arrivals_impact import (
    ALL_GRAVEYARDS,
    BEGINS,
    EXILED_FIRST,
    HAND,
    ITSELF,
    LASTS,
    LEAVES_WITH_IT,
    LIBRARY,
    MIX_STATED,
    NARROWING_UNREAD,
    NONCREATURE_PUT,
    OPPOSING_BODIES,
    OWN_EXILE,
    REPEATING,
    TIMED,
    Arrived,
    Events,
    arrivals,
    input_line,
    link_word,
)
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.graveyard_moves import card_graveyard_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils.testkit import test_card

_TOL = 0.002


def _near(got: float, want: float) -> bool:
    return want - _TOL < got < want + _TOL


# ── hand values (hand-values.txt): (board, timed) -> (yours, presence) ───────────
_HAND = {
    "Reanimate": {
        ("limited", True): (0.7218, 7.3795),
        ("limited", False): (0.5280, 5.2761),
        ("brawl", True): (0.7393, 7.5484),
        ("commander", True): (0.8164, 8.3582),
        ("commander", False): (0.6761, 6.7521),
    },
    "Animate Dead": {
        ("limited", True): (0.7631, 7.9885),
        ("limited", False): (0.4655, 4.7153),
        ("commander", True): (0.8319, 8.8747),
        ("commander", False): (0.5397, 5.4869),
    },
    "Ashen Powder": {
        ("limited", True): (0.6368, 6.2328),
        ("limited", False): (0.4759, 4.6220),
        ("commander", True): (0.7974, 7.9452),
        ("commander", False): (0.7135, 7.0407),
    },
    "Feed the Bog": {
        ("limited", True): (0.6016, 5.3396),
        ("limited", False): (0.3702, 3.2303),
        ("commander", True): (0.7110, 6.1568),
        ("commander", False): (0.4328, 3.6691),
    },
}
_BOARDS = {"limited": LIMITED, "brawl": BRAWL, "commander": COMMANDER}


@pytest.mark.parametrize(
    ("name", "board", "timed"),
    [(name, b, t) for name, rows in _HAND.items() for (b, t) in rows],
)
def test_a_one_shot_reanimation_by_hand(name, board, timed):
    """Reanimate and Animate Dead (any graveyard: ``1 - (1 - p_y)(1 - p_o)^n``),
    Ashen Powder (an opponent's: ``1 - (1 - p_o)^n``), Feed the Bog (mana value 3
    or less: ``share_le[3]``, ``kind_le[3]``), each timed (Q4) and untimed."""
    want_cards, want_points = _HAND[name][(board, timed)]
    got = arrivals(test_card(name), _BOARDS[board], timed=timed)
    assert _near(got.yours_creature.value, want_cards)
    assert want_points - 0.02 < got.presence.value < want_points + 0.02
    assert got.yours_noncreature.value == 0
    assert got.theirs_creature.value == got.theirs_noncreature.value == 0
    assert got.reading == ("timed" if timed else "untimed")


def test_reanimate_reads_the_designers_hand_figures():
    """The design's B4: Reanimate on limited 0.760 x 0.95 = 0.722 arrivals and
    7.77 x 0.95 = 7.38 points; on Commander 0.859 x 0.95 = 0.816 and 8.80 x
    0.95 = 8.36; untimed on limited 0.556 x 0.95 = 0.528."""
    lim = arrivals(test_card("Reanimate"), LIMITED)
    assert 0.7215 < lim.yours_creature.value < 0.7225
    assert 7.37 < lim.presence.value < 7.39
    # the supply measured, the delivered share 0.95 stated (``general_inputs.json``:
    # the owner's G6, carried here): every part reads its worst input, stated
    assert (lim.yours_creature.status, lim.presence.status) == ("stated", "stated")
    assert lim.supply_status == "measured"
    cmd = arrivals(test_card("Reanimate"), COMMANDER)
    assert 0.815 < cmd.yours_creature.value < 0.817
    assert 8.35 < cmd.presence.value < 8.37
    # Commander: the supply carried, the share and the kind mix stated
    assert (cmd.yours_creature.status, cmd.presence.status) == ("stated", "stated")
    assert MIX_STATED in cmd.presence.why
    assert (cmd.supply_status, cmd.mix_status) == ("carried", "stated")
    # each input keeps its own status (the review's point 2): the supply
    # measured on limited, the delivered share stated, each arrival's worth
    # carried, the kind mix measured on limited and stated on Commander
    assert dict(lim.yours_creature.inputs) == {
        "the supply": "measured",
        "the delivered share": "stated",
    }
    assert dict(lim.presence.inputs) == {
        "the supply": "measured",
        "the delivered share": "stated",
        "each arrival's worth": "carried",
        "the kind mix": "measured",
    }
    assert dict(cmd.yours_creature.inputs)["the supply"] == "carried"
    assert dict(cmd.presence.inputs)["the kind mix"] == "stated"
    assert input_line(lim.yours_creature.inputs) == (
        "stated: the delivered share (0.95, the owner's G6); the supply measured"
        " on limited, carried elsewhere"
    )
    untimed = arrivals(test_card("Reanimate"), LIMITED, timed=False)
    assert 0.5275 < untimed.yours_creature.value < 0.5285


def test_each_player_puts_counts_theirs_as_events_only():
    """Exhume: yours the one-shot on your own graveyard, theirs n times the same
    on one opponent's own (events only: opposing bodies unread)."""
    for board, timed, yours, points, theirs in (
        (LIMITED, True, 0.6571, 6.5548, 0.6657),
        (LIMITED, False, 0.4135, 4.0536, 0.4198),
        (COMMANDER, True, 0.7645, 7.4959, 2.3173),
        (COMMANDER, False, 0.4809, 4.6126, 1.4640),
    ):
        got = arrivals(test_card("Exhume"), board, timed=timed)
        assert _near(got.yours_creature.value, yours)
        assert points - 0.02 < got.presence.value < points + 0.02
        assert _near(got.theirs_creature.value, theirs)
        assert OPPOSING_BODIES in got.theirs_creature.why
        assert got.theirs_creature.status == "stated"


def test_a_noncreature_put_is_unsized_with_its_word():
    """Argivian Restoration ("Return target artifact card from your graveyard
    to the battlefield"): the file's nonland-permanent supply is mostly creature
    cards, measured for no noncreature type (the owner's standing rule: a figure
    is used only for the kind of card it was measured on), so it reads 0 with
    its word, never that supply (0.641 cards on limited before fix round 2)."""
    card = test_card("Argivian Restoration")
    assert {link_word(link) for link in card_enter_links(card)} == {NONCREATURE_PUT}
    for board in (LIMITED, COMMANDER):
        for timed in (True, False):
            got = arrivals(card, board, timed=timed)
            assert got.events() == Events()
            assert (NONCREATURE_PUT, "Argivian Restoration|0") in got.left


def test_a_stay_that_ends_with_the_turn_has_no_presence():
    """Gruesome Encore ("Exile it at the beginning of the next end step"): the
    event counted, its presence 0 (``EnterLink.lasts``)."""
    got = arrivals(test_card("Gruesome Encore"), LIMITED)
    assert got.yours_creature.value > 0
    assert got.presence.value == 0
    assert LASTS in got.yours_creature.why


def test_animate_dead_reads_the_stock_and_marks_its_aura():
    """The design's B2.1: ``leaves_with_it`` reads the stock, marked; the
    sacrifice when the Aura leaves is the leave family's (B5, 2)."""
    got = arrivals(test_card("Animate Dead"), LIMITED)
    assert LEAVES_WITH_IT in got.presence.why
    assert any(
        link.verb == "Sacrifice" for link in card_leave_links(test_card("Animate Dead"))
    )


# ── the words ──────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Sun Titan", REPEATING),
        ("Bloodghast", ITSELF),
        ("Show and Tell", HAND),
        ("Living Death", EXILED_FIRST),
        ("Natural Order", LIBRARY),
        ("Gisa, Glorious Resurrector", OWN_EXILE),
        ("Leyline of the Void", BEGINS),
        # "all creature and planeswalker cards from all graveyards", "all
        # artifact and enchantment cards from all graveyards": every graveyard's
        # cards, which the design's B2 counts as one graveyard's
        ("Breach the Multiverse", ALL_GRAVEYARDS),
        ("Open the Vaults", ALL_GRAVEYARDS),
    ],
)
def test_an_enter_link_this_slice_does_not_size_reads_0_with_its_word(name, word):
    card = test_card(name)
    assert word in {link_word(link) for link in card_enter_links(card)}
    for board in (LIMITED, COMMANDER):
        got = arrivals(card, board)
        assert word in {w for w, _unit in got.left}
        if not any(not link_word(link) for link in card_enter_links(card)):
            assert got.events() == Events()
            assert got.supply_status == ""


@pytest.mark.parametrize(
    ("name", "token"),
    [
        # "permanent cards in your graveyard that were put there from the
        # battlefield this turn": a window the supply does not read
        ("Faith's Reward", "ZoneChangedThisTurn"),
        ("Brought Back", "ZoneChangedThisTurn"),
        # "X target outlaw creature cards": a subtype
        ("Back in Town", "Subtype:Assassin|Mercenary|Pirate|Rogue|Warlock"),
        # "Return all creature cards with mana value 2 or less": a bound the
        # file holds, beside a count above one (the count's distribution is
        # every creature card's, not the bound's)
        ("Raise the Past", "Cmc:LE:2"),
    ],
)
def test_a_narrowing_the_supply_does_not_read_is_unsized(name, token):
    """The coordinator's G192: a figure is applied only inside the population it
    was measured on; the supply holds "a graveyard holds a creature card" and
    the average creature card, so a narrowing it does not read is 0 with its
    word, never the whole supply."""
    card = test_card(name)
    assert f"{NARROWING_UNREAD}: {token}" in {
        link_word(lk) for lk in card_enter_links(card)
    }
    for board in (LIMITED, COMMANDER):
        got = arrivals(card, board)
        assert got.events() == Events()
        assert f"{NARROWING_UNREAD}: {token}" in {w for w, _unit in got.left}


def test_a_bound_the_file_holds_stays_sized():
    """The design's B2.1: "A mana-value bound reads share_le[N] and kind_le[N]":
    Feed the Bog's "mana value 3 or less" (one card) is sized; Claim // Fame's
    "mana value 2 or less" too."""
    for name in ("Feed the Bog", "Claim // Fame"):
        got = arrivals(test_card(name), LIMITED)
        assert got.yours_creature.value > 0
        assert not [w for w, _u in got.left if w.startswith(NARROWING_UNREAD)]


# ── the switches (the owner's questions Q3 and Q4) ──────────────────────────────
def test_timed_is_the_default_and_never_below_untimed():
    assert TIMED is True
    for name in ("Reanimate", "Animate Dead", "Exhume", "Ashen Powder"):
        card = test_card(name)
        default, untimed = (
            arrivals(card, COMMANDER),
            arrivals(card, COMMANDER, timed=False),
        )
        assert default == arrivals(card, COMMANDER, timed=True)
        assert default.events().yours > untimed.events().yours


def test_worth_reads_one_unit_never_both(monkeypatch):
    """Q3 (the design's B1, B5 item 6): the presence, else your events; with the
    other reading (the presence alone) an arrival with no presence is worth 0
    (Gruesome Encore's creature is exiled at the next end step)."""
    reanimate = arrivals(test_card("Reanimate"), LIMITED)
    assert reanimate.worth == reanimate.presence.value
    encore = arrivals(test_card("Gruesome Encore"), LIMITED)
    assert encore.worth == encore.yours_creature.value > 0
    monkeypatch.setattr(arrivals_impact, "EVENTS_BESIDE_PRESENCE", False)
    assert encore.worth == 0
    assert reanimate.worth == reanimate.presence.value


# ── what the number must not count (the design's B5) ────────────────────────────
def test_no_token_and_no_own_body():
    """B5, 1: a token is never an arrival (CR 111.7: no enter link); a card's own
    return is slice A3's, 0 here, so its body presence's first stay is never
    counted twice."""
    assert card_enter_links(test_card("Raise the Alarm")) == ()
    got = arrivals(test_card("Raise the Alarm"), LIMITED)
    assert (got.events(), got.left, got.supply_status) == (Events(), (), "")
    assert arrivals(test_card("Bloodghast"), LIMITED).events() == Events()


def test_no_event_is_the_graveyard_numbers():
    """B5, 3: a move to the battlefield is no graveyard-moves link."""
    for name in ("Reanimate", "Exhume", "Animate Dead"):
        assert card_graveyard_links(test_card(name)) == ()


def test_a_land_only_put_is_the_mana_familys():
    """B5, 4: "Return all land cards from your graveyard to the battlefield
    tapped" has no enter link."""
    assert card_enter_links(test_card("Splendid Reclamation")) == ()
    got = arrivals(test_card("Splendid Reclamation"), COMMANDER)
    assert (got.events(), got.left, got.supply_status) == (Events(), (), "")


def test_the_record_holds_no_life_and_no_boost():
    """B5, 5: Reanimate's life loss is the life family's; the record has events
    and a presence, nothing else."""
    assert card_life_links(test_card("Reanimate"))
    assert Events._fields == (
        "yours_creature",
        "yours_noncreature",
        "theirs_creature",
        "theirs_noncreature",
        "presence",
    )
    parts = {f.name for f in dataclasses.fields(Arrived)}
    assert not {p for p in parts if "life" in p or "boost" in p}


# ── the code holds no number of its own, and nothing reads the number ─────────
def test_the_code_holds_no_input_number_of_its_own():
    tree = ast.parse(inspect.getsource(arrivals_impact))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


def test_nothing_reads_the_number():
    """Read by nothing on the swap loop's path: the families registry reads it for
    the proof kit's coverage row and the value readout (``deck-tune --values``)."""
    root = pathlib.Path(inspect.getfile(arrivals_impact)).parents[2]
    readers = sorted(
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if path.name != "arrivals_impact.py"
        and (
            "arrivals_impact" in (text := path.read_text(encoding="utf-8"))
            or "graveyard_supply_input" in text
        )
    )
    assert readers == ["_analysis/links/families.py", "_analysis/links/impact.py"]
