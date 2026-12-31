"""The arrivals number (ADR-0070's amendment "the arrivals number: the graveyard
supply and one-shot reanimation"; the design
``drafts/design-counter-and-arrivals-numbers.md`` PART B, slice A1): the cards a
card puts onto the battlefield without casting them, per seen copy, as events,
with the arriving creatures' presence beside them in points. Real cards only
(``mtg_utils.testkit``); every value through the public ``arrivals`` on the real
boards, inside a two-sided range around a value computed by hand from the data
files alone (``~/mtg/tuner-work/cause-graph/impact/arrivals-number-a1/hand.py``,
``hand-values.txt``), each with the other reading of the owner's question Q4
(untimed) beside it. Slice A2 (repeating reanimation, the design's B2.2): the
hand values of ``impact/arrivals-number-a2/hand.py`` (``hand-values.txt``), from
the data files and the shared machinery's uses (``machinery.json``)."""

from __future__ import annotations

import ast
import dataclasses
import inspect
import pathlib

import pytest

from mtg_utils._analysis.links import arrivals_impact
from mtg_utils._analysis.links.arrivals_impact import (
    ALL_GRAVEYARDS,
    BOUND_CAP_UNREAD,
    CAPPED,
    EXILED_FIRST,
    HAND,
    LASTS,
    LEAVES_WITH_IT,
    MIX_STATED,
    NARROWING_UNREAD,
    NONCREATURE_PUT,
    ONCE,
    OPPOSING_BODIES,
    OWN_EXILE,
    OWNER_UNREAD,
    TIMED,
    ZONE_UNREAD,
    Arrived,
    Events,
    arrivals,
    input_line,
    link_arrivals,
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
        ("brawl", True): (
            0.5836,
            6.052,
        ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H)
        ("commander", True): (0.6897, 7.061),  # repinned: hold's level (slice H)
        ("commander", False): (0.571, 5.704),  # repinned: hold's level (slice H)
    },
    "Animate Dead": {
        ("limited", True): (0.7631, 7.9885),
        ("limited", False): (0.4655, 4.7153),
        ("commander", True): (0.775, 8.266),  # repinned: hold's level (slice H)
        ("commander", False): (0.5027, 5.111),  # repinned: hold's level (slice H)
    },
    "Ashen Powder": {
        ("limited", True): (0.6368, 6.2328),
        ("limited", False): (0.4759, 4.6220),
        ("commander", True): (0.583, 5.809),  # repinned: hold's level (slice H)
        ("commander", False): (0.5217, 5.148),  # repinned: hold's level (slice H)
    },
    "Feed the Bog": {
        ("limited", True): (0.6016, 5.3396),
        ("limited", False): (0.3702, 3.2303),
        ("commander", True): (0.561, 4.858),  # repinned: hold's level (slice H)
        ("commander", False): (0.3415, 2.895),  # repinned: hold's level (slice H)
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
    assert 0.689 < cmd.yours_creature.value < 0.691  # repinned: hold's level (slice H)
    assert 7.05 < cmd.presence.value < 7.07  # repinned: hold's level (slice H)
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
        (COMMANDER, True, 0.6032, 5.914, 1.8284),  # repinned: hold's level (slice H)
        (COMMANDER, False, 0.3795, 3.639, 1.155),  # repinned: hold's level (slice H)
    ):
        got = arrivals(test_card("Exhume"), board, timed=timed)
        assert _near(got.yours_creature.value, yours)
        assert points - 0.02 < got.presence.value < points + 0.02
        assert _near(got.theirs_creature.value, theirs)
        assert OPPOSING_BODIES in got.theirs_creature.why
        assert got.theirs_creature.status == "stated"


def test_a_noncreature_put_reads_the_noncreature_supply_quick():
    """Argivian Restoration ("Return target artifact card from your graveyard
    to the battlefield"): never the file's nonland-permanent supply, which is
    mostly creature cards (0.641 cards on limited before fix round 2); the quick
    pass's row Q4.8 reads the noncreature cards' own mean (the nonland-permanent
    mean less the creature mean), events only, marked QUICK PASS (its hand
    values: ``test_links_arrivals_quick_pass.py``)."""
    card = test_card("Argivian Restoration")
    assert {link_word(link) for link in card_enter_links(card)} == {NONCREATURE_PUT}
    for board in (LIMITED, COMMANDER):
        for timed in (True, False):
            got = arrivals(card, board, timed=timed)
            assert 0 < got.yours_noncreature.value < 0.2
            assert got.yours_creature.value == got.presence.value == 0
            assert got.yours_noncreature.status == "quick pass"
            assert got.left == ()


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
    ("name", "word", "left"),
    [
        # "Whenever an opponent sacrifices a nontoken permanent or discards a
        # permanent card, you may put that card from a graveyard onto the
        # battlefield under your control": the card the trigger watched
        ("Show and Tell", HAND, ZONE_UNREAD),
        ("Living Death", EXILED_FIRST, EXILED_FIRST),
        ("Gisa, Glorious Resurrector", OWN_EXILE, OWN_EXILE),
        # "all artifact and enchantment cards from all graveyards": every graveyard's
        # cards, which the design's B2 counts as one graveyard's
        ("Open the Vaults", ALL_GRAVEYARDS, NONCREATURE_PUT),
    ],
)
# invariant: the words no quick-pass row reads (Tergrid, Bloodghast, Natural Order and
# Leyline of the Void now read the quick pass: test_links_arrivals_quick_pass.py)
def test_an_enter_link_this_slice_does_not_size_reads_0_with_its_word(name, word, left):
    card = test_card(name)
    assert word in {link_word(link) for link in card_enter_links(card)}
    for board in (LIMITED, COMMANDER):
        got = arrivals(card, board)
        assert left in {w for w, _unit in got.left}
        if not any(not link_word(link) for link in card_enter_links(card)):
            assert got.events() == Events()
            assert got.supply_status == ""


# invariant: only a row left it (Persist, which has a number now); these stay unread
@pytest.mark.parametrize(
    ("name", "token"),
    [
        # "permanent cards in your graveyard that were put there from the
        # battlefield this turn": a window the supply does not read
        ("Faith's Reward", "ZoneChangedThisTurn"),
        ("Brought Back", "ZoneChangedThisTurn"),
        # "X target outlaw creature cards": a subtype
        ("Back in Town", "Subtype:Assassin|Mercenary|Pirate|Rogue|Warlock"),
        # (Barrowin's dungeon, Patch Up's and Lively Dirge's totals are read since row
        # R2N.G4.c4: test_links_p4_cards_1.py; Persist's smaller body:
        # test_links_left_numbers.py)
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


def test_a_repeating_reanimations_mana_value_bound_is_unsized():
    """G204: Sun Titan's "return target permanent card with mana value 3 or less
    from your graveyard" on each entering and attack: each use's share is the
    supply's by the bound, but its cap would read the mean and refill of every
    creature card, which the file holds by no bound, so it is 0 with its word
    (0.4425 / 0.7854 before); a one-shot's bound stays sized (Feed the Bog)."""
    card = test_card("Sun Titan")
    assert [link_word(lk) for lk in card_enter_links(card) if lk.repeatable] == [
        BOUND_CAP_UNREAD
    ]
    for board in (LIMITED, COMMANDER):
        # "a permanent card" has a type now, so row S3.1 reads one creature card of the
        # bound, as it did for a creature card
        got = arrivals(card, board)
        assert got.yours_creature.status == "quick pass"
    assert arrivals(test_card("Feed the Bog"), COMMANDER).yours_creature.value > 0


# ── a repeating reanimation (slice A2, the design's B2.2) ───────────────────────
#: hand-values.txt of slice A2: (board) -> (your arrivals, presence points), after
#: the delivered share (and the condition value for Meren's "otherwise" arm).
_REPEAT_HAND = {
    # "At the beginning of your end step, choose target creature card in your
    # graveyard. If that card's mana value is less than or equal to the number
    # of experience counters you have, return it to the battlefield": your
    # graveyard at the END, held back by its condition, so counted once
    "Meren of Clan Nel Toth": {
        "limited": (0.3291, 3.3165),
        "commander": (0.253, 2.523),  # repinned: hold's level (slice H)
    },
    # "At the beginning of your upkeep, put target creature card from a
    # graveyard onto the battlefield under your control": any graveyard
    "Portal to Phyrexia": {
        "limited": (0.8058, 6.9709),  # from the code
        "commander": (1.410, 12.103),
    },  # repinned: hold's level (slice H)
    # "{B}{B}{B}, Pay 3 life: Put target creature card from a graveyard onto
    # the battlefield under your control": an activation at the use-rate table
    "Chainer, Dementia Master": {
        "limited": (0.2580, 2.3193),  # from the code
        "commander": (0.3797, 3.448),  # repinned: hold's level (slice H)
    },
    # "At the beginning of your upkeep, you may return target creature card from
    # your graveyard to the battlefield ... Exile it at the beginning of the
    # next end step": its stay ends with the turn, presence 0; the cap binds
    "Dawn of the Dead": {
        "limited": (0.9202, 0.0),
        "commander": (1.1694, 0.0),
    },  # repinned: hold's level (slice H)
}


@pytest.mark.parametrize(
    ("name", "board"),
    [(name, b) for name, rows in _REPEAT_HAND.items() for b in rows],
)
def test_a_repeating_reanimation_by_hand(name, board):
    """Each use by the shared machinery takes ``min(p(t), left / out)`` times its
    uses, the uses together at most ``left`` (the supply's mean as each copy
    arrives plus its creature refill a round, less the arrivals taken)."""
    want_cards, want_points = _REPEAT_HAND[name][board]
    got = arrivals(test_card(name), _BOARDS[board])
    assert _near(got.yours_creature.value, want_cards)
    assert want_points - 0.02 < got.presence.value < want_points + 0.02
    assert got.theirs_creature.value == got.yours_noncreature.value == 0
    assert got.left == ()
    assert CAPPED in got.yours_creature.why
    assert (ONCE in got.yours_creature.why) == (name == "Meren of Clan Nel Toth")


def test_any_graveyard_pools_yours_and_each_opponents():
    """Portal to Phyrexia's "from a graveyard": a use finds a target where yours
    or any opponent's holds one, and its cap pools yours and each opponent's,
    more than yours alone."""
    card = test_card("Portal to Phyrexia")
    (link,) = (link for link in card_enter_links(card) if not link_word(link))
    assert (link.zone_whose, link.repeatable) == ("any", True)
    turn = len(COMMANDER.reaches) - 1
    limited = arrivals_impact._cap(card, LIMITED, "any", "start")(turn)[0]
    alone = arrivals_impact._cap(card, LIMITED, "yours", "start")(turn)[0]
    assert alone < limited


@pytest.mark.parametrize(
    "name",
    [
        # "put target creature card from that player's graveyard" on a combat
        # damage trigger (phase drops the owner): 0.2068 / 0.4177 as any before
        "Ink-Eyes, Servant of Oni",
        # "choose target permanent card in your graveyard": an And beside a
        # ParentTarget, 0.4053 / 0.5361 as any before
        "Spirit-Sister's Call",
        # "put target creature card from defending player's graveyard"
        "Chorale of the Void",
    ],
)
def test_a_graveyard_is_read_as_its_owners(name):
    """G205's word is gone (2026-12-23): "that player's" and "defending player's"
    graveyard are one opponent's, a chosen card's "your" graveyard yours, never every
    graveyard pooled; no lane reads an enter link."""
    whose = "yours" if name == "Spirit-Sister's Call" else "theirs"
    assert whose in {lk.zone_whose for lk in card_enter_links(test_card(name))}
    assert OWNER_UNREAD not in {
        link_word(lk) for lk in card_enter_links(test_card(name))
    }


def _lifted(monkeypatch):
    """The cap lifted: every graveyard holds more than any use takes."""
    real = arrivals_impact._cap

    def cap(card, board, side, moment):
        at = real(card, board, side, moment)
        return lambda turn: (float("inf"), at(turn)[1])

    monkeypatch.setattr(arrivals_impact, "_cap", cap)


def test_the_cap_binds_and_never_lets_events_past_the_supply(monkeypatch):
    """Dawn of the Dead returns one card each upkeep of yours; on Commander its
    uses (2.39 a copy) outrun what your graveyard gains (the supply's mean as it
    arrives plus its refill a round): the cap holds it to 1.645 arrivals from
    1.971 uncapped (hand-values.txt), and its arrivals never pass the supply plus
    the refill the card's games gather."""
    card = test_card("Dawn of the Dead")
    capped = arrivals(card, COMMANDER).yours_creature.value
    last = len(COMMANDER.reaches) - 1
    there, _out = arrivals_impact._cap(card, COMMANDER, "yours", "start")(last)
    share = arrivals_impact.inputs_value("delivered_share")
    assert capped / share <= there + 1e-12
    _lifted(monkeypatch)
    lifted = arrivals(card, COMMANDER).yours_creature.value
    assert _near(lifted, 1.4012)  # repinned: hold's level (slice H)
    assert (
        capped < lifted - 0.2
    )  # repinned: hold's level (slice H): a margin 0.3 before; back-solved, no derivation


def test_the_cap_carries_across_a_cards_links():
    """B2.9: Archpriest of Shadows' own combat-damage trigger and the one its
    backup grants return from the same graveyard: read together their uses take
    at most what it holds (the cap's last turn), less than each read alone."""
    card = test_card("Archpriest of Shadows")
    links = [link for link in card_enter_links(card) if not link_word(link)]
    assert len(links) == 2
    assert all(link.repeatable for link in links)
    together = sum(r.cards for r in arrivals_impact._repeating(links, card, LIMITED))
    alone = sum(
        arrivals_impact._repeating([link], card, LIMITED)[0].cards for link in links
    )
    last = len(LIMITED.reaches) - 1
    there, _out = arrivals_impact._cap(card, LIMITED, "yours", "start")(last)
    assert 0 < together <= there + 1e-12 < alone


def test_a_watched_card_reads_its_triggers_rate_events_only():
    """Luminous Broodmoth returns the creature its trigger watched (your own
    creature that died with no flying), not the graveyard supply's average card:
    never the supply; the quick pass's row Q4.4 reads one a firing of the
    trigger, events only. (Tergrid's "permanent card" is untyped on the link:
    out, G299.3.)"""
    card = test_card("Luminous Broodmoth")
    for board in (LIMITED, COMMANDER):
        got = arrivals(card, board)
        assert got.yours_creature.value > 0
        assert got.presence.value == 0
        assert got.yours_creature.status == "quick pass"
        assert got.left == ()


def test_a_one_shot_beside_a_repeating_link_is_unmoved():
    """U.S.S. Reliant's enter trigger (a one-shot timed at its arrival) reads as
    slice A1 reads it, with no cap; its combat-damage return is the repeating
    one, bounded by mana value 4 or less, so unsized (G204)."""
    card = test_card("U.S.S. Reliant, From Hell's Heart")
    words = {link.repeatable: link_word(link) for link in card_enter_links(card)}
    assert words == {False: "", True: BOUND_CAP_UNREAD}
    (link,) = (link for link in card_enter_links(card) if not link.repeatable)
    read = link_arrivals(link, card, COMMANDER)
    assert read.events.yours_creature > 0
    assert CAPPED not in read.marks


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
    bloodghast = arrivals(test_card("Bloodghast"), LIMITED)
    # the quick pass's row Q4.2: the return as events, never a second presence
    assert bloodghast.yours_creature.value > 0
    assert bloodghast.presence.value == 0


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
    # the boost number reads its stock and its arrival rows (itself read by nothing
    # on that path); the one-turn ability number reads the arrival rows (likewise);
    # the made bodies' number reads both (likewise); the cost number reads the graveyard
    # supply (a cut by the creature cards in your graveyard; likewise)
    assert readers == [
        "_analysis/links/ability_boost_impact.py",
        # the word of a card that comes back as no creature: a learned line
        "_analysis/links/ability_classes.py",
        # the words it names for who carries whom (no number read)
        "_analysis/links/answers.py",
        "_analysis/links/arriving_bodies.py",
        # an ask the supply holds no cell for, said in asks it holds
        "_analysis/links/asked_puts.py",
        "_analysis/links/boost_impact.py",
        "_analysis/links/cost_impact.py",
        # how many of the casts made the token that holds a counter (R2K.S4.b6)
        "_analysis/links/counter_impact.py",
        # the small creature cards a return to hand finds in your graveyard (RK.1)
        "_analysis/links/draw_impact.py",
        "_analysis/links/families.py",
        # its own return, as an event a trigger of the card's waits for
        "_analysis/links/fed.py",
        # how many of the cards in a graveyard are small enough: its supply alone
        "_analysis/links/graveyard_impact.py",
        # the creature cards in your graveyard, a boost's count (batch B8c)
        "_analysis/links/having.py",
        # the amount a life link counts: its levels, the graveyard's mean card
        "_analysis/links/how_many.py",
        "_analysis/links/impact.py",
        # the locked body, on their kinds' stocks (batch B3)
        "_analysis/links/lock_impact.py",
        "_analysis/links/made_body_impact.py",
        "_analysis/links/protection_impact.py",
        # a save's first turn: the arrival rows alone (batch B9)
        "_analysis/links/save_impact.py",
        "_analysis/links/takes_impact.py",
        # the casts of an Aura whose creature its own card removes
        "_analysis/links/tap_impact.py",
        # the turns a Saga comes on, for its later chapters
        "_analysis/links/token_counts.py",
    ]


@pytest.mark.parametrize(
    ("name", "creature"),
    [("Visage of Dread", True), ("Vengeful Strangler", False)],
)
def test_a_card_that_returns_transformed_arrives_as_its_back_face(name, creature):
    """CR 712.11a: it enters back face up, so the back face says what arrives."""
    (link,) = [x for x in card_enter_links(test_card(name)) if x.transformed]
    assert link.creature is creature
    for board in (LIMITED, BRAWL):
        got = arrivals(test_card(name), board)
        hit, miss = got.yours_creature, got.yours_noncreature
        if not creature:
            hit, miss = miss, hit
        assert 0.3 < hit.value < 0.8
        assert miss.value == 0


def test_a_card_that_returns_as_a_land_is_no_arrival_of_this_family():
    links = card_enter_links(test_card("Ojer Taq, Deepest Foundation"))
    assert not [x for x in links if x.transformed]


@pytest.mark.parametrize("name", ["Brilliance Unleashed", "Relive the Past"])
def test_a_card_its_rider_makes_a_creature_arrives_as_one(name):
    """The rider's added type and size; the count stays the noncreature supply's."""
    for board in (LIMITED, BRAWL):
        got = arrivals(test_card(name), board)
        assert got.yours_creature.value > 0
        assert got.yours_noncreature.value == 0


def test_a_rider_under_a_condition_is_not_certain():
    (lk,) = card_enter_links(test_card("Dance of the Manse"))
    assert not lk.animated


# invariant: the base filed it as a noncreature too
def test_a_rider_with_a_type_and_no_size_stays_noncreature():
    """Tune Up: "if it's a Vehicle, it becomes an artifact creature" keeps no
    condition in the tree, and no size."""
    for board in (LIMITED, BRAWL):
        got = arrivals(test_card("Tune Up"), board)
        assert got.yours_noncreature.value > 0
        assert got.yours_creature.value == 0
