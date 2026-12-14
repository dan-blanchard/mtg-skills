"""Sweeps that spare some ("choose N, the rest go"): the chooser's side (ADR-0070's amendment "each player keeps N, the rest go"). Real
cards only (``mtg_utils.testkit``); numbers through the public entry on the real
boards, each inside a two-sided range around a value computed by hand
(``~/mtg/tuner-work/cause-graph/impact/wipe-keep-n/hand-recomputation.txt``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import COMMANDER, impact
from mtg_utils.testkit import test_card


def _sweeps(name: str, verb: str):
    return [
        link
        for link in card_leave_links(test_card(name))
        if link.verb == verb and link.reach == "all"
    ]


# ── The chooser's side: only opponents keep and sacrifice ─────────────────────


@pytest.mark.parametrize(
    "name",
    [
        # "At the beginning of each opponent's end step, that player chooses up
        # to two creatures they control, then sacrifices the rest."
        "Archfiend of Depravity",
        # [-9]: "Each opponent chooses a permanent they control of each
        # permanent type and sacrifices the rest."
        "Liliana, Dreadhorde General",
        # [-4]: "Each opponent chooses an artifact, a creature, an enchantment,
        # and a planeswalker from among the nonland permanents they control,
        # then sacrifices the rest."
        "Ajani, Nacatl Pariah",
    ],
)
def test_an_opponents_keep_takes_only_theirs(name):
    (link,) = _sweeps(name, "ChooseAndSacrificeRest")
    assert link.whose == "theirs"


def test_each_players_keep_takes_either():
    """'Each player chooses from among the permanents they control an
    artifact, a creature, an enchantment, and a land, then sacrifices the
    rest' (Cataclysm): you among them."""
    (link,) = _sweeps("Cataclysm", "ChooseAndSacrificeRest")
    assert link.whose == "either"


def test_ajanis_ultimate_takes_none_of_yours():
    """Ajani, Nacatl Avenger's -4 no longer reads your creatures: your side
    is its 0 ability's damage alone (0.99 before, 0.52 now), the opponents'
    side unchanged."""
    card = test_card("Ajani, Nacatl Pariah")
    assert impact(card, COMMANDER, "yours")[0] == pytest.approx(0.516, abs=0.02)
    assert impact(card, COMMANDER, "theirs")[0] == pytest.approx(1.877, abs=0.02)
