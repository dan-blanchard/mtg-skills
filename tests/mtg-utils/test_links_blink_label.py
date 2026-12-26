"""The blink labels' facts and views (ADR-0070, "the blink labels: three facts
and a view per key"): ``DeathLink.returns`` (``reads.return_timing``),
``DeathLink.under`` (``reads.return_control``), ``DeathLink.transformed`` and
the views ``labels.blinks``, ``labels.blinks_others`` and
``labels.blinks_itself`` (``labels.BLINK_KEY_VIEWS``), on real cards
(``mtg_utils.testkit``). Nothing reads them yet: no lane, reader or number is
tested here."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import labels
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import snapshot_records, test_card


def _returns(name: str) -> set[tuple[str, str, str, str, bool]]:
    """Each exile link of the card that comes back: whose permanent, ``back``,
    ``returns``, ``under``, ``transformed``."""
    return {
        (link.whose, link.back, link.returns, link.under, link.transformed)
        for link in card_leave_links(test_card(name))
        if link.back or link.returns
    }


@pytest.mark.parametrize(
    ("name", "facts"),
    [
        # "Exile target creature you control, then return that card to the
        # battlefield under your control." — at once, under your control
        ("Cloudshift", {("yours", "blink", "now", "you", False)}),
        # "Exile target creature you control, then return it to the
        # battlefield under its owner's control."
        ("Ephemerate", {("yours", "blink", "now", "owner", False)}),
        # "exile another target permanent. Return that card to the battlefield
        # under its owner's control at the beginning of the next end step."
        ("Flickerwisp", {("either", "blink", "next:End", "owner", False)}),
        # "you may exile Obzedat. If you do, return it to the battlefield under its
        # owner's control at the beginning of your next upkeep."
        ("Obzedat, Ghost Council", {("self", "blink", "yours:Upkeep", "owner", False)}),
        # "Return that card to the battlefield under its owner's control at the
        # beginning of that player's next end step."
        ("The Eternal Wanderer", {("either", "blink", "owners:End", "owner", False)}),
        # "When this artifact leaves the battlefield or becomes untapped,
        # return that exiled card" — a delayed trigger on another event
        ("Tawnos's Coffin", {("either", "blink", "event", "owner", False)}),
        # "you may exile any number of non-Angel creatures you control until
        # this creature leaves the battlefield" (CR 610.3, 610.3c)
        ("Glorious Protector", {("yours", "until_leaves", "leaves", "owner", False)}),
        ("Oblivion Ring", {("either", "until_leaves", "leaves", "owner", False)}),
        # "{2}, Sacrifice this artifact: Return all cards exiled with this
        # artifact to the battlefield under your control." — the linked return
        # states its controller
        ("Synod Sanctum", {("yours", "until_leaves", "leaves", "you", False)}),
        # "Exile all nontoken permanents. Starting with you, each player
        # chooses one of the exiled cards and puts it onto the battlefield
        # tapped under their control."
        ("Thieves' Auction", {("either", "blink", "now", "redistributed", False)}),
        # "At the beginning of the next end step, put it onto the battlefield
        # under your control."
        ("Housemeld", {("either", "blink", "next:End", "you", False)}),
        # "Exile Sol'Kanar, then return it to the battlefield under an
        # opponent's control." — no blink (G124), its return kept
        ("Sol'Kanar the Tainted", {("self", "", "now", "opponent", False)}),
        # "exile Kytheon, then return him to the battlefield transformed under
        # his owner's control" (CR 712.11a)
        (
            "Kytheon, Hero of Akros // Gideon, Battle-Forged",
            {("self", "blink", "now", "owner", True)},
        ),
        # front: "Exile Elesh Norn, then return it to the battlefield
        # transformed under its owner's control."; back: "Exile this Saga,
        # then return it to the battlefield (front face up)." (CR 712.11)
        (
            "Elesh Norn // The Argent Etchings",
            {("self", "blink", "now", "owner", True)},
        ),
    ],
)
def test_the_return_facts(name, facts):
    assert _returns(name) == facts


def test_a_back_face_returned_front_face_up_is_another_face():
    by_face = {
        link.card: (link.back_face, link.transformed)
        for link in card_leave_links(test_card("Elesh Norn // The Argent Etchings"))
        if link.back == "blink"
    }
    assert by_face == {"Elesh Norn": (False, True), "The Argent Etchings": (True, True)}


def test_an_opponents_control_is_the_one_return_with_no_back():
    for card in snapshot_records():
        for link in card_leave_links(card):
            if link.returns and not link.back:
                assert link.under == "opponent", card["name"]
            if link.under == "opponent":
                assert not link.back, card["name"]
            if link.back:
                assert link.returns, card["name"]
                assert link.under, card["name"]


_VIEWS = {
    "blinks": labels.blinks,
    "blinks_others": labels.blinks_others,
    "blinks_itself": labels.blinks_itself,
}


def _views(name: str) -> set[str]:
    links = card_leave_links(test_card(name))
    return {view for view, test in _VIEWS.items() if any(map(test, links))}


@pytest.mark.parametrize(
    ("name", "views"),
    [
        ("Cloudshift", {"blinks", "blinks_others"}),
        ("Ephemerate", {"blinks", "blinks_others"}),
        ("Flickerwisp", {"blinks", "blinks_others"}),
        # a mass blink: "Exile each creature you control. Return those cards to
        # the battlefield under their owner's control at the beginning of the
        # next end step."
        ("Ghostway", {"blinks", "blinks_others"}),
        # your own creatures exiled until the card leaves: a delayed blink, a
        # maker (the owner's blink boundary (2))
        ("Glorious Protector", {"blinks_others"}),
        ("Synod Sanctum", {"blinks_others"}),
        # an Oblivion Ring exile that can take either side's permanent, and one
        # of an opponent's only: the removal family's
        ("Oblivion Ring", set()),
        ("Banisher Priest", set()),
        # a card that blinks only itself is no maker (the owner's boundary (1))
        ("Aetherling", {"blinks", "blinks_itself"}),
        ("Obzedat, Ghost Council", {"blinks", "blinks_itself"}),
        # a return as another face is no blink (G122 (1))
        ("Kytheon, Hero of Akros // Gideon, Battle-Forged", set()),
        ("Elesh Norn // The Argent Etchings", set()),
        # "Exile target attacking creature an opponent controls": a blink, no
        # maker (G122 (2))
        ("Mystifying Maze", {"blinks"}),
        # an opponent's creature returned under your control is no blink (G122
        # (3)); one returned under an opponent's control neither (G124)
        ("Housemeld", set()),
        ("Sol'Kanar the Tainted", set()),
        # redistributed among the players: not back to its controller for sure
        ("Thieves' Auction", set()),
    ],
)
def test_the_blink_views(name, views):
    assert _views(name) == views


def test_no_blink_view_is_removal():
    for card in snapshot_records():
        for link in card_leave_links(card):
            if any(test(link) for test in _VIEWS.values()):
                if link.back_if_yours:
                    # it gives back only what was yours: a blink of yours, and an
                    # opponent's is gone (Unyielding Gatekeeper)
                    assert labels.removes(link), card["name"]
                    continue
                assert not labels.removes(link), card["name"]
                assert not any(view(link) for view in labels.KEY_VIEWS.values()), card[
                    "name"
                ]


def test_the_two_key_views_are_disjoint():
    for card in snapshot_records():
        for link in card_leave_links(card):
            assert not (labels.blinks_others(link) and labels.blinks_itself(link)), (
                card["name"]
            )


@pytest.mark.parametrize("name", ["Flickerwisp", "Aetherling", "Glorious Protector"])
def test_the_tree_form_is_the_card_form(name):
    card = test_card(name)
    assert [link.card for link in labels.card_blink_links(card)] == [
        link.card for tree in trees_for(dict(card)) for link in labels.blink_links(tree)
    ]
    for key in labels.BLINK_KEY_VIEWS:
        per_tree = [
            link.card
            for tree in trees_for(dict(card))
            for link in labels.blink_key_view_links(tree, key)
        ]
        per_card = [link.card for link in labels.card_blink_key_view_links(card, key)]
        assert per_tree == per_card
