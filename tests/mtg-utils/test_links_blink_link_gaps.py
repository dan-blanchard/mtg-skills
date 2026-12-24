"""Before the blink lanes become labels: the link gaps the census found, fixed at
their cause (ADR-0070's amendment "before the blink lanes become labels: the
link gaps the census found"). Each gap's link facts on real cards, and its
movers' numbers through the public entry (``impact``) on the three real boards,
inside a two-sided range narrower than the move, around a value worked in the
comment from the card's oracle text and the number's own pieces
(``~/mtg/tuner-work/cause-graph/impact/blink-link-gaps/hand.py``)."""

from __future__ import annotations

import copy

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links, leave_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, impact
from mtg_utils._analysis.links.labels import blink_key_view_links, removes_for_a_row
from mtg_utils._analysis.signal_trees import as_signal_tree
from mtg_utils._card_ir.crosswalk.reads import returns_what_it_took
from mtg_utils._card_ir.trees import _committed_schema, face_tree
from mtg_utils.testkit import test_card, test_phase_records

#: The half-width of the range around a hand value, well inside every move.
WITHIN = 0.002

BOARDS = (LIMITED, BRAWL, COMMANDER)


def _id(value: object) -> str:
    """A parametrized case's id: a board by its name, anything else as is."""
    return getattr(value, "name", None) or str(value)


def _exiles(name: str) -> list[tuple]:
    """The card's leave links to exile: whose, back, delivery, types."""
    return sorted(
        (link.whose, link.back, link.delivery, link.types)
        for link in card_leave_links(test_card(name))
        if link.to == "exile"
    )


# ── Gap (i): a self-exile whose return names the card itself ────────────────


def test_a_return_of_the_card_itself_puts_back_what_its_exile_took():
    # CR 400.7: the card exiled and returned by the same ability is a blink,
    # whether phase writes the return as "it" (a back-reference) or as the
    # card itself both times.
    assert returns_what_it_took("SelfRef", "SelfRef")
    assert returns_what_it_took("Typed", "ParentTarget")
    assert returns_what_it_took("Typed", "TrackedSet")
    assert not returns_what_it_took("Typed", "SelfRef")
    # unearth returns the card from the graveyard, then exiles it
    assert not returns_what_it_took("SelfRef", "SelfRef", "Graveyard", "Exile")


def test_unearth_is_no_blink():
    # Dregscape Zombie: "Unearth {B} (... Return this card from your graveyard
    # to the battlefield. It gains haste. Exile it at the beginning of the
    # next end step ...)": the return comes before the exile, from the
    # graveyard, so the exile is for good.
    assert _exiles("Dregscape Zombie") == [("self", "", "delayed", ("Creature",))]


@pytest.mark.parametrize(
    ("name", "delivery", "types"),
    [
        # "{U}: Exile this creature. Return it to the battlefield under its
        # owner's control at the beginning of the next end step."
        ("Aetherling", "activated", ("Creature",)),
        # "{3}{W}: Exile this creature, then return it to the battlefield
        # under its owner's control."
        ("Flickering Spirit", "activated", ("Creature",)),
        # "At the beginning of your end step, you may exile Obzedat. If you
        # do, return it ...": main's reading, the return written as "it"
        ("Obzedat, Ghost Council", "triggered:phase", ("Creature",)),
    ],
    ids=_id,
)
def test_a_self_exile_and_return_is_a_blink_of_the_card(name, delivery, types):
    assert _exiles(name) == [("self", "blink", delivery, types)]


def test_a_transformed_self_return_is_a_blink_link():
    # Elesh Norn // The Argent Etchings: "{2}{W}, Sacrifice three other
    # creatures: Exile Elesh Norn, then return it to the battlefield
    # transformed under its owner's control." The link says the card comes
    # back; whether a transformed return is served as a blink is the views'
    # slice (the owner's boundaries for the blink family).
    assert ("self", "blink", "activated", ("Creature",)) in _exiles(
        "Elesh Norn // The Argent Etchings"
    )


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        # "As long as Deadeye Navigator is paired with another creature, each
        # of those creatures has '{1}{U}: Exile this creature, then return it
        # to the battlefield under your control.'" The holder is the card or
        # the creature it is paired with, a creature you control (CR 702.95a).
        ("Deadeye Navigator", [("yours", "blink", "granted:activated", ("Creature",))]),
        # "... except it has 'At the beginning of your upkeep, you may exile
        # this enchantment. If you do, return it to the battlefield under its
        # owner's control.'"
        (
            "Estrid's Invocation",
            [("self", "blink", "granted:triggered", ("Enchantment",))],
        ),
        # "Commander creatures you own have 'At the beginning of your end
        # step, exile up to one target tapped creature you control, then
        # return it to the battlefield under its owner's control.'"
        ("Far Traveler", [("yours", "blink", "granted:triggered", ("Creature",))]),
    ],
    ids=_id,
)
def test_a_granted_self_blink_is_the_holders(name, expected):
    assert _exiles(name) == expected


@pytest.mark.parametrize(
    "name",
    [
        # "All Slivers have '{0}: ... flip a coin. If you win the flip, exile
        # this permanent and return it ...'": the shared effect walk skips a
        # flip outcome that removes the card itself as its own drawback
        # (``reads.is_own_drawback``), which every lane reads.
        "Frenetic Sliver",
        # "If a permanent you control would be put into a graveyard from the
        # battlefield this turn, exile it instead. Return it ...": a
        # replacement (CR 614.1a) makes no permanent leave; it changes where
        # one that leaves goes.
        "Cosmic Intervention",
    ],
)
def test_what_gap_i_holds(name):
    assert not _exiles(name)


@pytest.mark.parametrize("board", BOARDS, ids=_id)
def test_a_self_blink_no_longer_leaves_for_good(board):
    # Flickering Spirit's only link is its blink: your own creature no longer
    # leaves for good (main 0.2364 / 0.5054 / 0.4921 on limited / Brawl /
    # Commander), and it reads as before where blinks are counted.
    card = test_card("Flickering Spirit")
    assert impact(card, board, "yours")[0] == 0.0
    assert impact(card, board, "yours", blinks=True)[0] > 0.2


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (BRAWL, 0.5473),
        (COMMANDER, 0.5907),
    ],  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
    ids=_id,
)
def test_a_self_blink_beside_another_link(board, hand):
    # Ghost Council of Orzhova: "{1}, Sacrifice a creature: Exile Ghost Council
    # of Orzhova. Return it to the battlefield under its owner's control at the
    # beginning of the next end step." Main counted the creature sacrificed
    # and the card exiled (1.6643 on Commander); the exile comes back, so your
    # side is the sacrifice alone: the ability's uses (0.8807 / 0.8322 on
    # Brawl / Commander) x one creature.
    value = impact(test_card("Ghost Council of Orzhova"), board, "yours")[0]
    assert hand - WITHIN < value < hand + WITHIN


# ── Fix round 1: a return under an opponent's control (G124) ────────────────


def test_a_return_under_an_opponents_control_puts_back_nothing():
    # CR 110.2a: the object enters under the player the effect states; under
    # an opponent's control the permanent does not come back to its
    # controller, so it is no blink (the coordinator's G124).
    assert not returns_what_it_took("SelfRef", "SelfRef", under="Opponent")
    assert not returns_what_it_took("SelfRef", "ParentTarget", under="Opponent")
    assert returns_what_it_took("SelfRef", "SelfRef", under="You")


@pytest.mark.parametrize(
    ("name", "hands"),
    [
        # "At the beginning of your end step, choose one that hasn't been
        # chosen — ... • Sol'Kanar deals 3 damage to up to one other target
        # creature or planeswalker. • Exile Sol'Kanar, then return it to the
        # battlefield under an opponent's control." Each mode once a game
        # (``reads.unit_repeats``): the damage (0.6753 / 0.7195 / 0.7197) and
        # the card leaving its controller, one use (0.7298 / 0.7998 / 0.8599)
        # x the card, on limited / Brawl / Commander: main's 1.4052 / 1.5193
        # / 1.5796 (before the hold's level; repinned after slice H).
        (
            "Sol'Kanar the Tainted",
            (1.4326, 0.972, 1.070),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # "At the beginning of your first main phase, choose one that hasn't
        # been chosen and you lose 2 life — ... • Exile Zuko, then return him
        # to the battlefield under an opponent's control." One use, at the
        # first main phase after the card arrives (its cast turn has passed
        # it: ``impact.once_after``), x the card: 0.5921 / 0.6880 / 0.6417 (before the hold's level; repinned after slice H)
        # (main 0, a blink).
        (
            "Zuko, Conflicted",
            (0.5921, 0.5693, 0.5396),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
    ids=_id,
)
def test_a_self_exile_returned_to_an_opponent_leaves_for_good(name, hands):
    assert _exiles(name) == [("self", "", "triggered:phase", ("Creature",))]
    card = test_card(name)
    for board, hand in zip(BOARDS, hands, strict=True):
        value = impact(card, board, "yours")[0]
        assert hand - WITHIN < value < hand + WITHIN, board.name


# ── Gap (ii): a return of the trigger's own object ──────────────────────────


def test_a_return_of_the_triggers_own_object_puts_back_what_it_took():
    # "you may exile it, then return it to the battlefield under its owner's
    # control" (Gossip's Talent): phase writes the trigger's own object
    # (``TriggeringSource``) both times, one object (CR 400.7).
    assert returns_what_it_took("TriggeringSource", "TriggeringSource")
    assert not returns_what_it_took("Typed", "TriggeringSource")


@pytest.mark.parametrize(
    "name",
    [
        # Gossip's Talent, level 3: "Whenever a creature you control deals
        # combat damage to a player, you may exile it, then return it ...".
        # Meandering Towershell: "Whenever this creature attacks, exile it.
        # Return it ... on your next turn." A move of a trigger's own object
        # is read only on the events ``deaths._EVENTS_ON_THE_BATTLEFIELD``
        # names; adding combat damage and attacks gives these their blink and
        # moves ten other cards' self-bounces and removal (held: the backlog).
        "Gossip's Talent",
        "Meandering Towershell",
        # "III — Exile the Borg assimilated with this Saga, then return it
        # ...": phase writes the exile's object as ``Any``.
        "The Best of Both Worlds",
    ],
)
def test_what_gaps_ii_and_iii_hold(name):
    assert not _exiles(name)


def test_kaya_reads_her_own_arm_alone():
    # Kaya, Ghost Assassin: "[0]: Exile Kaya or up to one target creature.
    # Return that card to the battlefield ...": phase types the "Exile Kaya"
    # arm alone; no node holds the creature arm (held).
    assert _exiles("Kaya, Ghost Assassin") == [
        ("self", "blink", "activated", ("Planeswalker",))
    ]


def test_a_move_of_the_card_or_a_target_is_a_link_of_each():
    # The same exile typed whole, an "or" of the card and the creature: a blink of
    # either (CR 400.7), so the card holds both blink keys by its links.
    (rec,) = [
        copy.deepcopy(r)
        for r in test_phase_records("Kaya, Ghost Assassin")
        if r["name"] == "Kaya, Ghost Assassin"
    ]
    creature = {
        "type": "Typed",
        "type_filters": ["Creature"],
        "controller": None,
        "properties": [],
    }
    exile = rec["abilities"][0]["effect"]
    exile["target"] = {"type": "Or", "filters": [exile["target"], creature]}
    schema = _committed_schema()
    assert schema is not None
    tree = face_tree(rec, schema, oracle_id="")
    assert tree is not None
    tree = as_signal_tree(tree)
    assert {
        (link.whose, link.back, link.types, link.targeted)
        for link in leave_links(tree)
        if link.to == "exile"
    } == {
        ("either", "blink", ("Creature",), True),
        ("self", "blink", ("Planeswalker",), False),
    }
    for key in ("blink_flicker", "self_blink"):
        assert blink_key_view_links(tree, key), key


# invariant: the read that gave the card up is the one the blink joined
def test_a_move_of_the_card_and_a_target_gives_the_card_up():
    # "Shuffle this creature and target creature with a stun counter on
    # it into their owners' libraries" (Floodpits Drowner) comes back from nowhere.
    links = card_leave_links(test_card("Floodpits Drowner"))
    assert [(x.role, x.types) for x in links if x.whose == "self"] == [
        ("cost", ("Creature",))
    ]


# ── Gap (iv): the creatures that crewed a Vehicle are yours ─────────────────


@pytest.mark.parametrize(
    ("name", "to", "back"),
    [
        # "Whenever Golden Argosy attacks, exile each creature that crewed it
        # this turn. Return them to the battlefield tapped under their owner's
        # control at the beginning of the next end step." Crew taps "other
        # untapped creatures you control" (CR 702.122a), and only the Vehicle's
        # controller activates it (CR 602.2).
        ("Golden Argosy", "exile", "blink"),
        # "Whenever this Vehicle attacks or blocks, return up to one target
        # creature that crewed it this turn to its owner's hand."
        ("Getaway Car", "hand", ""),
    ],
    ids=_id,
)
def test_the_creatures_that_crewed_it_are_yours(name, to, back):
    links = [link for link in card_leave_links(test_card(name)) if link.to == to]
    assert [(link.whose, link.back) for link in links] == [("yours", back)]


@pytest.mark.parametrize("board", BOARDS, ids=_id)
def test_a_bounce_of_your_crew_is_no_removal(board):
    # Getaway Car: its one leave link returns a creature of yours, so it takes
    # no opposing creature (main read either side's: 0.4006 / 0.2920 / 0.7025
    # on limited / Brawl / Commander) and leaves the removal row.
    card = test_card("Getaway Car")
    assert impact(card, board, "theirs")[0] == 0.0
    assert not removes_for_a_row(card, board)


# ── Gap (v): "any number of" is a count its controller picks ────────────────


@pytest.mark.parametrize(
    ("name", "targeted"),
    [
        # "Exile any number of target creatures you control. Return those
        # cards ..." (CR 601.2c: the player announces how many targets)
        ("Eerie Interlude", True),
        # "Exile any number of creatures you control, then return them ...":
        # chosen on resolution, no target
        ("Another Round", False),
        # "exile any number of target nonland permanents you control, then
        # return those cards ..."
        ("Brago, King Eternal", True),
        # a removal link of the same shape: "Destroy any number of target
        # creatures."
        ("Descent of the Dragons", True),
    ],
    ids=_id,
)
def test_any_number_is_a_count_its_controller_picks(name, targeted):
    (link,) = [link for link in card_leave_links(test_card(name)) if link.any_number]
    assert (link.reach, link.targets, link.targeted) == ("one", 1, targeted)


def test_a_fixed_count_is_not_any_number():
    # "Exile target creature you control, then return that card ..."
    assert not any(
        link.any_number for link in card_leave_links(test_card("Cloudshift"))
    )
