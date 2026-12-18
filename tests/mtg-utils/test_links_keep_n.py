"""Sweeps that spare some ("choose N, the rest go"): the kept count and the
chooser's side (ADR-0070's amendment "each player keeps N, the rest go"). Real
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


# ── The kept count: one for the whole board, its controller's pick ────────────


@pytest.mark.parametrize(
    ("name", "kept"),
    [
        # "Choose up to one creature. Destroy the rest."
        ("Duneblast", 1),
        # "{5}{B}{R}, {T}, Sacrifice Mount Doom and a legendary artifact:
        # Choose up to two creatures, then destroy the rest."
        ("Mount Doom", 2),
    ],
)
def test_a_controllers_choice_keeps_its_count_in_all(name, kept):
    (link,) = _sweeps(name, "DestroyAll")
    assert link.keeps == kept
    assert link.kept_in_all
    assert link.whose == "either"
    assert link.narrowed == ("Not:chosen",)


def test_a_kept_kind_the_board_has_no_count_of_is_not_read():
    """'Choose up to three Doctors. You may exile all other creatures.' (The
    Day of the Doctor's chapter IV): only as many as there are Doctors are
    kept, a count the board does not hold (stopped on: read as before)."""
    (link,) = _sweeps("The Day of the Doctor", "ChangeZoneAll")
    assert link.narrowed == ("Not:chosen",)
    assert link.keeps == 0
    assert not link.kept_in_all


def test_duneblast_keeps_one_of_yours_and_none_of_theirs():
    """The kept creature is read on the controller's side (``Not:chosen``'s
    stated reading): your side the creatures past the one kept, 0.75335 x
    1.4658 = 1.1043 (it read 2.0566 with the keep ignored); the opponents' side
    the timed sweep it was, 7.1529."""
    card = test_card("Duneblast")
    assert impact(card, COMMANDER, "yours")[0] == pytest.approx(
        0.903, abs=0.025
    )  # repinned: hold's level (slice H)
    assert impact(card, COMMANDER, "theirs")[0] == pytest.approx(
        5.851, abs=0.05
    )  # repinned: hold's level (slice H)


@pytest.mark.parametrize(
    ("name", "yours", "theirs"),
    [
        # each player keeps one of their own: 0.8416 x 1.4658, 0.8416 x 2.7774
        ("Divine Reckoning", 0.9019, 1.7090),  # repinned: hold's level (slice H)
        # no keep: 0.73114 x 2.73; the timed sweep
        ("Wrath of God", 1.4593, 4.5241),  # repinned: hold's level (slice H)
    ],
)
def test_the_other_sweeps_read_as_before(name, yours, theirs):
    card = test_card(name)
    assert not any(link.kept_in_all for link in card_leave_links(card))
    assert impact(card, COMMANDER, "yours")[0] == pytest.approx(yours, abs=0.01)
    assert impact(card, COMMANDER, "theirs")[0] == pytest.approx(theirs, abs=0.02)


@pytest.mark.parametrize(
    "name",
    [
        # "Each player chooses any number of creatures they control with total
        # power 4 or less, then sacrifices all other creatures they control":
        # no kept count; its power bound is ``DeathLink.keeps_power``
        # (``test_links_power_bound_keep``)
        "Slaughter the Strong",
        # "Each player chooses a party from among creatures they control, then
        # sacrifices the rest": a party, parked (stopped on)
        "Stick Together",
        # "... equal to the number of permanents controlled by the player who
        # controls the fewest, then sacrifices the rest" (stopped on)
        "Balancing Act",
    ],
)
def test_an_each_player_keep_with_no_count_reads_as_before(name):
    links = [link for link in card_leave_links(test_card(name)) if link.each_player]
    assert links
    assert all(link.keeps == 0 and not link.kept_in_all for link in links)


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
    assert impact(card, COMMANDER, "yours")[0] == pytest.approx(
        0.434, abs=0.02
    )  # repinned: hold's level (slice H)
    assert impact(card, COMMANDER, "theirs")[0] == pytest.approx(
        1.427, abs=0.02
    )  # repinned: hold's level (slice H)
