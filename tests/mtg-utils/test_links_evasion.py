"""A creature that is hard to block, and one that does not untap (batch B5b,
rows B5b.1 to B5b.3; ADR-0070's amendment "hard to block, and slow to untap").

The figures are the work order's, worked by hand before the code
(``impact/evasion/hand.py`` and ``hand_fly.py``)."""

from __future__ import annotations

import dataclasses
import hashlib
from importlib.resources import files
from types import SimpleNamespace

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.creature_body import card_body
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils._card_ir.crosswalk import reads
from mtg_utils._card_ir.mirror.runtime import MirrorVariant
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

#: (card, limited, Brawl), at each body's own size (the curve by size, 2026-12-24)
HAND = (
    (test_card("Bilbo, Luckwearer"), 9.9235, 8.625),  # from the code
    (test_card("Phantom Warrior"), 11.2296, 8.954),  # from the code
    (test_card("Silent Hallcreeper"), 9.9235, 8.625),  # from the code
    (test_card("Mystic of the Hidden Way"), 10.4625, 7.389),  # from the code
    (test_card("The Mindskinner"), 24.4505, 19.127),  # from the code
    (test_card("Haunting Figment"), 11.0924, 9.665),  # from the code
    (test_card("Nimble Brigand"), 10.5252, 8.489),  # from the code
    (test_card("April O'Neil, Kunoichi Trainee"), 12.1717, 10.651),  # from the code
    (test_card("Daxos of Meletis"), 9.7864, 8.008),  # from the code
    (test_card("Fogwalker"), 12.3981, 10.845),  # from the code
    (test_card("Rust-Shield Rampager"), 13.7133, 10.472),  # from the code
    (test_card("Prehistoric Pet"), 13.204, 12.871),  # from the code
    (test_card("Duskwatch Hunter"), 8.8663, 7.358),  # from the code
    (test_card("Troll of Khazad-dûm"), 12.8902, 9.512),  # from the code
    (test_card("Lifebane Zombie"), 10.1565, 8.244),  # from the code
    (test_card("Pathrazer of Ulamog"), 16.6402, 9.067),  # from the code
    (test_card("Sheoldred, Whispering One"), 12.8175, 6.964),  # from the code
    (test_card("Slumbering Cerberus"), 10.4539, 9.203),  # from the code
    (test_card("Lurking Roper"), 11.4397, 9.436),  # from the code
    (test_card("Soldevi Golem"), 8.5740, 6.668),  # from the code
    (test_card("Thousand Moons Infantry"), 13.0402, 10.731),  # from the code
    (test_card("Endbringer"), 9.8951, 7.323),  # from the code
    (test_card("Bayou Dragonfly"), 9.7875, 8.520),  # from the code
)

#: cards whose own body reads an evasion, with the size a plain body of theirs has
EVASIVE = (
    "Bilbo, Luckwearer",
    "Haunting Figment",
    "April O'Neil, Kunoichi Trainee",
    "Daxos of Meletis",
    "Fogwalker",
    "Rust-Shield Rampager",
    "Troll of Khazad-dûm",
    "Lifebane Zombie",
    "Nimble Brigand",
)


def _the_orders_part(card: dict, board) -> float:
    """The body and this batch's part alone: the printed measured keywords' rents
    (other slices') taken off."""
    got = bp.presence(card, board)
    printed = bp.keyword_columns(card_body(card))
    return got.value - sum(got.sources.get(column, 0) for column in printed)


def _body_rows(name: str) -> list[ac.Ability]:
    return ac.classify(fm.card_row(test_card(name), LIMITED))


@pytest.mark.parametrize(
    ("card", "limited", "brawl"), HAND, ids=[c[0]["name"] for c in HAND]
)
def test_the_hand_figure_on_both_boards(card, limited, brawl):
    for board, hand in ((LIMITED, limited), (BRAWL, brawl)):
        assert _the_orders_part(card, board) == pytest.approx(hand, abs=0.02), (
            board.name
        )


@pytest.mark.parametrize("name", EVASIVE)
def test_evasion_never_takes_from_a_plain_body(name):
    card = test_card(name)
    plain = bp.presence(card, LIMITED)
    assert plain.sources["evasion"] > 0
    assert plain.value > plain.sources[bp.KIND_SOURCE]
    assert plain.status == qp.QUICK
    assert any(m.startswith("quick pass B5b.1") for m in plain.marks)


# invariant: it does not move; the meter's unit is what is new
@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [("Juggernaut", 11.9037, 9.257)],  # from the code
)
def test_a_zero_answer_covers_the_unit_and_moves_nothing(name, limited, brawl):
    for board, hand in ((LIMITED, limited), (BRAWL, brawl)):
        assert _the_orders_part(test_card(name), board) == pytest.approx(hand, abs=0.02)
        assert bp.presence(test_card(name), board).status != qp.QUICK
    body = card_body(test_card(name))
    (evasion,) = body.evasions
    rows = [a for a in _body_rows(name) if a.unit == evasion.unit]
    assert [(a.cls, a.families, a.input) for a in rows] == [
        (ac.A, ac.PRESENCE, "stated")
    ]


# invariant: a plain body prints no evasion, on either tree
def test_a_plain_bear_does_not_move():
    for board, hand in (
        (LIMITED, 11.7447),
        (BRAWL, 10.3285),
    ):  # the curve by size, 2026-12-24
        got = bp.presence(test_card("Grizzly Bears"), board)
        assert got.value == pytest.approx(hand, abs=0.01)


@pytest.mark.parametrize(
    "name",
    [
        # blocked by more than one: learned, no zero by decree
        "Rocksteady, Crash Courser",
        # filters nobody counted: a colour, artifact creatures, a toughness
        "Lightning Mare",
        "Species 8472",
        "Ghost of Ramirez DePietro",
        # phase drops "the monarch controls": an empty filter, as Gadabout's
        "Azure Fleet Admiral",
        "Pompous Gadabout",
    ],
)
def test_an_evasion_nobody_counted_stays_open(name):
    body = card_body(test_card(name))
    assert not body.evasions
    blocking = {
        i
        for i, unit in enumerate(trees_for(test_card(name))[0].units)
        if "CantBeBlocked" in (reads.static_mode_tag(unit.node) or "")
    }
    rows = [a for a in _body_rows(name) if a.unit in blocking]
    assert rows
    assert all(a.cls != ac.A for a in rows)


def test_a_condition_on_a_partial_kind_is_read():
    """Arctic Foxes: "not by power 2 or greater", only against a snow land."""
    card = test_card("Arctic Foxes")
    body = card_body(card)
    assert [(e.kind, e.conditional) for e in body.evasions] == [("strong", True)]
    # what flying adds to a 1/1, at the share of its blocks the evasion avoids over the
    # share flying avoids
    x = float(im.evasion_input()["kinds"]["strong"]["x"])
    blocked = im.body_presence_input()["blocked"]["rows"]
    avoided = 1 - blocked["flying small"]["share"] / blocked["plain small"]["share"]
    flier = dataclasses.replace(body, flying=True)
    whole = sum(
        (bp.rent_of("yours", flier, turn) - bp.rent_of("yours", body, turn))
        * x
        / avoided
        * weight
        for turn, weight in bp.weights(card, LIMITED)
    )
    got = bp.presence(card, LIMITED)
    assert got.sources["evasion"] == pytest.approx(LIMITED.conditional * whole)


def test_a_flier_with_menace_reads_the_smaller_share_still_blocked():
    """No card flies, has menace and an evasion: a made-up body."""
    body = dataclasses.replace(
        card_body(test_card("Bilbo, Luckwearer")), flying=True, keywords=("menace",)
    )
    rows = im.body_presence_input()["blocked"]["rows"]
    size = bp.band(body.size)
    least = min(rows[f"flying {size}"]["share"], rows["menace"]["share"])
    assert rows[f"flying {size}"]["share"] != rows["menace"]["share"]
    assert bp._still_blocked(body, size) == pytest.approx(
        least / rows[f"plain {size}"]["share"]
    )


@pytest.mark.parametrize(("least", "kind"), [(2, None), (3, "many")])
def test_two_or_more_blockers_is_menace_and_no_kind_of_its_own(least, kind):
    """A made-up static: no card spells menace as a restriction."""
    minimum = MirrorVariant("min", None, least)
    kind_of = MirrorVariant("MinBlockers", None, minimum)
    mode = MirrorVariant(
        "CantBeBlockedExceptBy", None, MirrorVariant("kind", None, kind_of)
    )
    node = SimpleNamespace(mode=mode)
    assert reads._evasion_mode_kind(node, node) == kind


def test_the_meter_reads_skulk():
    rows = [a for a in _body_rows("Fogwalker") if a.keyword == "Skulk"]
    assert [(a.cls, a.input) for a in rows] == [(ac.A, qp.QUICK)]


def test_the_meter_reads_a_landwalk():
    rows = [
        a
        for a in _body_rows("Bayou Dragonfly")
        if a.keyword.lower() in ("swampwalk", "landwalk")
    ]
    assert rows
    assert {a.cls for a in rows} == {ac.A}


@pytest.mark.parametrize(
    ("name", "kinds"),
    [
        ("Nightwhorl Hermit", ["condition"]),
        ("Phantom Warrior", ["always"]),
        ("Lifebane Zombie", ["quality"]),
        ("Pathrazer of Ulamog", ["many"]),
        ("Prehistoric Pet", ["strong"]),
        ("Ant-Man, Elusive Avenger", ["strong"]),
        ("Locke, Treasure Hunter", ["strong"]),
        ("Juggernaut", ["named"]),
        ("Duskwatch Hunter", ["named"]),
    ],
)
def test_the_kind_each_evasion_reads(name, kinds):
    assert [e.kind for e in card_body(test_card(name)).evasions] == kinds


def test_an_evasion_given_to_another_creature_adds_nothing_to_its_giver():
    body = card_body(test_card("Delney, Streetwise Lookout"))
    assert body.creature
    assert not body.evasions


@pytest.mark.parametrize(
    "name",
    ["Bombur, Gentle Dreamer", "Traxos, Scourge of Kroog", "Grimgrin, Corpse-Born"],
)
def test_a_body_that_does_not_untap_reads_the_counted_share(name):
    """It reads the share of its own untapped figure, entering tapped or not."""
    card = test_card(name)
    body = card_body(card)
    assert body.untap_units
    assert not bp.waits_untapped(body)
    share = float(im.evasion_input()["untaps_at_a_price"]["share"])
    got = bp.presence(card, LIMITED)
    whole = sum(bp.rent_of("yours", body, t) * w for t, w in bp.weights(card, LIMITED))
    assert got.sources[bp.KIND_SOURCE] == pytest.approx(share * whole)
    assert got.status == qp.QUICK


def test_an_untap_trigger_of_its_own_is_read_by_the_count():
    body = card_body(test_card("Lurking Roper"))
    assert len(body.untap_units) == 2
    units = {a.unit: a.cls for a in _body_rows("Lurking Roper")}
    assert all(units[i] == ac.A for i in body.untap_units)


def test_the_input_file_is_the_scripts():
    raw = files("mtg_utils").joinpath("data/evasion.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "7b1ff6400b869d05940c935171a4859878bb283fd1d6c62ecd6740bbf58e80ca"
    )
    data = im.evasion_input()
    assert data["meta"]["written_by"] == "impact/evasion/evasion_inputs.py"
    assert data["kinds"]["always"]["x"] == pytest.approx(0.959392, abs=1e-6)
    assert data["kinds"]["named"]["x"] == 0
    assert data["kinds"]["weak"]["x"] == pytest.approx(0.332, abs=5e-4)
    assert "by_more_than_one" not in data["kinds"]
    assert data["untaps_at_a_price"]["share"] == pytest.approx(0.720283, abs=1e-6)
