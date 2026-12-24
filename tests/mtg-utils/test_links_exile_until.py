"""A removal that lasts only while its own permanent stays (ADR-0070's amendment "an
exile until the card leaves"): `impact.kept_away` over `data/exile_until.json`. Every
figure was worked by hand (`impact/exile-until/hand.fix.txt`)."""

from __future__ import annotations

import hashlib
from dataclasses import replace
from pathlib import Path

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import families, impact
from mtg_utils._analysis.links.deaths import DeathLink, card_leave_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.labels import creature_removals
from mtg_utils.testkit import test_card as snapshot_card

FILE = Path(impact.__file__).parents[2] / "data" / "exile_until.json"
FILE_SHA256 = "a10e03c2ff3cb06078c59d982b81813458576e4c9d8ecc150ffe3e1d63f7738e"

_HAND = [
    # a creature dies or is killed, and gives the creature back
    ("Banisher Priest", 0.529, 0.437, 0.412),
    # may be cast by its controller while it is exiled: read LOW
    ("Hostage Taker", 0.508, 0.391, 0.382),
    # an enchantment is seldom answered: the older pair of triggers, the newer "until"
    ("Oblivion Ring", 0.698, 0.581, 0.622),
    ("Banishing Light", 0.698, 0.581, 0.622),
    # an Aura on a land stays as an enchantment does, one on a creature goes with it
    ("Ossification", 0.722, 0.679, 0.711),
    ("Sheltered by Ghosts", 0.491, 0.484, 0.466),
    # a Vehicle and an artifact, each a kind of its own
    ("Detention Chariot", 0.402, 0.330, 0.416),
    ("Glass Casket", 0.701, 0.660, 0.691),
]


@pytest.mark.parametrize(("name", "limited", "brawl", "commander"), _HAND)
def test_an_exile_until_the_card_leaves_counts_the_turns_it_lasts(
    name: str, limited: float, brawl: float, commander: float
) -> None:
    card = snapshot_card(name)
    for board, hand in ((LIMITED, limited), (BRAWL, brawl), (COMMANDER, commander)):
        got = impact.impact(card, board, "theirs")[0]
        assert hand - 0.005 <= got <= hand + 0.005
        assert creature_removals(card, board) == pytest.approx(got)


# invariant: a removal for good, and a bounce, are what they were
@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Swords to Plowshares", 0.723, 0.579),
        ("Murder", 0.725, 0.547),
        # an enters kill; Man-o'-War's return to hand is not for good (.49)
        ("Ravenous Chupacabra", 0.7277, 0.529),  # from the code
    ],
)
def test_a_removal_for_good_does_not_move(
    name: str, limited: float, brawl: float
) -> None:
    card = snapshot_card(name)
    assert impact.impact(card, LIMITED, "theirs")[0] == pytest.approx(
        limited, abs=0.001
    )
    assert impact.impact(card, BRAWL, "theirs")[0] == pytest.approx(brawl, abs=0.001)


def test_a_permanent_that_never_leaves_is_one_whole_removal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    card = snapshot_card("Banisher Priest")
    (link,) = card_leave_links(card)
    counted = impact.impact(card, LIMITED, "theirs")[0]
    whole = {"away": {"creature": [1.0] * len(LIMITED.survives_creature)}}
    monkeypatch.setattr(impact, "exile_until_input", lambda: whole)
    assert impact.kept_away(card, link, LIMITED) == pytest.approx(1.0)
    assert impact.impact(card, LIMITED, "theirs")[0] == pytest.approx(
        0.7684, abs=0.001
    )  # from the code
    assert counted < impact.impact(card, LIMITED, "theirs")[0]


# invariant: the event "a creature leaves" happens whole, whatever comes back
def test_a_reader_of_the_event_counts_it_whole() -> None:
    card = snapshot_card("Banisher Priest")
    left = impact.impact(card, LIMITED, "theirs", blinks=True)[0]
    assert left == pytest.approx(0.7684, abs=0.001)  # from the code


# invariant: a link's row and the card's number are one figure
def test_the_registrys_link_row_reads_the_same_share() -> None:
    card = snapshot_card("Banisher Priest")
    (link,) = card_leave_links(card)
    row = families._leave_value(card, link, "theirs", LIMITED, lambda _status: None)
    assert row == pytest.approx(impact.impact(card, LIMITED, "theirs")[0])


def _link_row(name: str, link: DeathLink, board: impact.Board) -> list[str]:
    notes: list[str] = []
    families._leave_value(snapshot_card(name), link, "theirs", board, notes.append)
    return notes


# invariant: the share is never called measured; off limited it is carried
def test_a_link_row_says_carried_off_limited_and_nothing_on_it() -> None:
    (link,) = card_leave_links(snapshot_card("Banisher Priest"))
    assert _link_row("Banisher Priest", link, BRAWL) == ["carried"]
    assert _link_row("Banisher Priest", link, COMMANDER) == ["carried"]
    assert _link_row("Banisher Priest", link, LIMITED) == []


def test_a_card_given_back_to_hand_reads_the_kinds_share_quick_pass() -> None:
    """Fear of Abduction with the fact set by hand: the creature host's share (the
    coordinator's G610 (C)), quick pass on every board."""
    card = snapshot_card("Fear of Abduction")
    (link,) = card_leave_links(card)
    back = replace(link, back="until_leaves", handed_back=True)
    for board in (LIMITED, BRAWL):
        assert _link_row("Fear of Abduction", back, board) == ["quick pass"]
        assert 0.65 < impact.kept_away(card, back, board) < 0.80


def test_a_vehicle_and_an_artifact_are_kinds_of_their_own() -> None:
    chariot = testkit.test_card("Detention Chariot")
    casket = testkit.test_card("Glass Casket")
    assert impact._exiler(chariot) == ("vehicle", False)
    assert impact._exiler(casket) == ("artifact", False)


def test_fear_of_abductions_link_says_it_gives_the_card_back_to_hand() -> None:
    (link,) = card_leave_links(snapshot_card("Fear of Abduction"))
    assert (link.back, link.handed_back) == ("until_leaves", True)


# invariant: a death is counted whole, whatever a link says comes back
def test_a_reader_of_a_death_counts_it_whole(monkeypatch: pytest.MonkeyPatch) -> None:
    card = snapshot_card("Banisher Priest")
    real = impact.counted_links
    monkeypatch.setattr(
        impact, "counted_links", lambda c, **kw: real(c, **{**kw, "dies": False})
    )
    got = impact.impact(card, LIMITED, "theirs", dies=True)[0]
    assert got == pytest.approx(0.7684, abs=0.001)  # from the code


def test_another_board_reads_its_own_stay_of_a_creature() -> None:
    """Brawl's creatures stay longer than limited's and Commander's shorter; an
    enchantment's stay is limited's on all three."""
    priest, ring = snapshot_card("Banisher Priest"), snapshot_card("Oblivion Ring")
    (one,) = card_leave_links(priest)
    (other,) = [k for k in card_leave_links(ring) if k.back == "until_leaves"]
    limited, brawl, commander = (
        impact.kept_away(priest, one, board) for board in (LIMITED, BRAWL, COMMANDER)
    )
    assert commander < limited < brawl
    assert impact.kept_away(ring, other, BRAWL) == pytest.approx(
        impact.kept_away(ring, other, LIMITED), abs=0.01
    )


def test_the_counts_are_the_pinned_file() -> None:
    assert hashlib.sha256(FILE.read_bytes()).hexdigest() == FILE_SHA256
    away = impact.exile_until_input()["away"]
    # the longer a permanent of the kind stays, the more of the removal is kept
    assert away["creature"][1] == pytest.approx(0.712, abs=0.0005)
    assert away["enchantment"][1] == pytest.approx(0.953, abs=0.0005)
