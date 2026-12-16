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
    BEGINS,
    BOUND_CAP_UNREAD,
    CAPPED,
    EXILED_FIRST,
    HAND,
    ITSELF,
    LASTS,
    LEAVES_WITH_IT,
    LIBRARY,
    MIX_STATED,
    NARROWING_UNREAD,
    NONCREATURE_PUT,
    ONCE,
    OPPOSING_BODIES,
    OWN_EXILE,
    TIMED,
    WATCHED,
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
        # "Whenever an opponent sacrifices a nontoken permanent or discards a
        # permanent card, you may put that card from a graveyard onto the
        # battlefield under your control": the card the trigger watched
        ("Tergrid, God of Fright // Tergrid's Lantern", WATCHED),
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
        # "up to two target creature cards with total mana value 3 or less":
        # a rule over the targets together (phase's target constraint)
        ("Patch Up", "TotalManaValue:LE:3"),
        # a spree's mode, its rule on the spell ("up to two creature cards with
        # total mana value 4 or less")
        ("Lively Dirge", "TotalManaValue:LE:4"),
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
        got = arrivals(card, board)
        assert got.events() == Events()
        assert BOUND_CAP_UNREAD in {w for w, _unit in got.left}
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
        "commander": (0.3564, 3.5542),
    },
    # "At the beginning of your upkeep, put target creature card from a
    # graveyard onto the battlefield under your control": any graveyard
    "Portal to Phyrexia": {"limited": (0.7903, 6.8303), "commander": (1.7911, 15.3734)},
    # "{B}{B}{B}, Pay 3 life: Put target creature card from a graveyard onto
    # the battlefield under your control": an activation at the use-rate table
    "Chainer, Dementia Master": {
        "limited": (0.2530, 2.2736),
        "commander": (0.5605, 5.0903),
    },
    # "At the beginning of your upkeep, you may return target creature card from
    # your graveyard to the battlefield ... Exile it at the beginning of the
    # next end step": its stay ends with the turn, presence 0; the cap binds
    "Dawn of the Dead": {"limited": (0.9202, 0.0), "commander": (1.6449, 0.0)},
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


#: hand-values-item1.txt of the A2 fix round (the review's hand.py with the side
#: ``one``): (board) -> your arrivals, after the delivered share.
_SIDE_HAND = {
    # "Whenever ~ deals combat damage to a player, you may put target creature
    # card from that player's graveyard onto the battlefield under your
    # control": one opponent's own graveyard (the coordinator's G205), read
    # as any graveyard before (0.2068 / 0.4177)
    "Ink-Eyes, Servant of Oni": ("one", {"limited": 0.1872, "commander": 0.3717}),
    # "choose target permanent card in your graveyard … return the chosen card
    # from your graveyard to the battlefield": yours, read as any graveyard
    # before (0.4053 / 0.5361)
    "Spirit-Sister's Call": ("yours", {"limited": 0.3324, "commander": 0.3982}),
}


@pytest.mark.parametrize(
    ("name", "board"),
    [(name, b) for name, (_side, rows) in _SIDE_HAND.items() for b in rows],
)
def test_whose_graveyard_a_repeating_reanimation_reads(name, board):
    """G205: "that player's graveyard" on a combat damage trigger of yours is ONE
    opponent's own (its share and its cap one opponent's graveyard, not yours
    and each opponent's pooled); "your graveyard" behind a chosen card is
    yours. The link's side fact at its cause, the number at the hand value."""
    side, rows = _SIDE_HAND[name]
    card = test_card(name)
    (link,) = (link for link in card_enter_links(card) if not link_word(link))
    assert link.zone_whose == side
    got = arrivals(card, _BOARDS[board])
    assert _near(got.yours_creature.value, rows[board])
    assert got.theirs_creature.value == 0


def test_defending_players_graveyard_is_one_opponents():
    """Chorale of the Void's "put target creature card from defending player's
    graveyard" on its enchanted creature's attack: the defending player is an
    opponent of the attacking creature's controller (CR 506.2, 802.2)."""
    (link,) = (
        link
        for link in card_enter_links(test_card("Chorale of the Void"))
        if link.from_zone == "graveyard"
    )
    assert link.zone_whose == "one"


def test_from_a_graveyard_on_a_combat_damage_trigger_stays_any():
    """Teneb, the Harvester's "put target creature card from a graveyard" on the
    same trigger is any graveyard: the misparsed-shapes row's description
    check keeps it out."""
    (link,) = (
        link
        for link in card_enter_links(test_card("Teneb, the Harvester"))
        if link.from_zone == "graveyard"
    )
    assert link.zone_whose == "any"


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
    assert _near(lifted, 1.9709)
    assert capped < lifted - 0.3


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


def test_a_watched_card_stays_unsized():
    """Tergrid returns the card its trigger watched (an opponent's sacrificed or
    discarded card), not the graveyard supply's average card: 0 with its word."""
    card = test_card("Tergrid, God of Fright // Tergrid's Lantern")
    for board in (LIMITED, COMMANDER):
        got = arrivals(card, board)
        assert got.events() == Events()
        assert {w for w, _u in got.left} == {WATCHED}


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
