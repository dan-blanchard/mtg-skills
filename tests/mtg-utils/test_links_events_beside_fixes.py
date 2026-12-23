"""The review's fixes of the events beside a counted effect (the amendment "events
beside a counted effect"): each on a real card."""

from __future__ import annotations

import json
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.effect_events_impact import events
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.taps import card_tap_links
from mtg_utils._card_ir.dropped_conditions import reading
from mtg_utils.testkit import test_card, test_phase_records

_DROPPED = "a condition the parser could not read"
_TOUGHNESS = "GenericEffect/AssignDamageFromToughness"


def _verbs(name: str) -> set[str]:
    return {link.verb for link in fm.effect_event_links(test_card(name))}


@pytest.mark.parametrize(
    "name",
    [
        "Central Elevator // Promising Stairs",
        "Lost Isle Calling",
        "Howlpack Piper // Wildsong Howler",
    ],
)
def test_an_event_whose_condition_the_parser_dropped_is_never_certain(name):
    got = events(test_card(name), LIMITED)
    assert not got.parts
    assert _DROPPED in {word for word, _verb in got.left}


@pytest.mark.retirement_canary
# invariant: each open row still matches phase's own reading of the ability
def test_the_open_rows_still_match_the_parse():
    table = files("mtg_utils").joinpath("data/effect_events.json")
    for row in json.loads(table.read_text(encoding="utf-8"))["open"]:
        records = test_phase_records("Central Elevator // Promising Stairs")
        held = [a for r in records for a in r.get(row["field"]) or ()]
        assert row["read"] in {reading(a) for a in held}


@pytest.mark.parametrize("name", ["Chain of Smog", "Barroom Brawl", "Chain of Acid"])
def test_another_players_copy_is_not_yours(name):
    assert not events(test_card(name), LIMITED).parts


# invariant: a copy of your own, under its condition, stays yours
def test_your_own_copy_stays_yours():
    links = fm.effect_event_links(test_card("Sevinne's Reclamation"))
    assert [link.side for link in links if link.verb == "CopySpell"] == ["yours"]


@pytest.mark.parametrize(
    "name", ["Animate Dead", "Soul Sear", "Smite the Deathless", "Rebel Salvo"]
)
def test_a_lines_own_bookkeeping_is_no_event(name):
    assert not any("RemoveKeyword" in verb for verb in _verbs(name))


# invariant: indestructible lost with nothing removed is still an event
def test_a_keyword_lost_alone_is_an_event():
    assert "GenericEffect/RemoveKeyword" in _verbs("Bonds of Mortality")


@pytest.mark.parametrize("name", ["Goblin Maskmaker", "Armor Wars"])
def test_a_cost_cut_is_counted_once_by_the_cost_family(name):
    assert "GenericEffect/GrantStaticAbility" not in _verbs(name)


def test_tap_or_untap_is_two_options():
    card = test_card("Pestermite")
    (tap,) = card_tap_links(card)
    (untap,) = [x for x in fm.effect_event_links(card) if x.verb == "Untap"]
    assert tap.option.choice == untap.option.choice
    assert {tap.option.option, untap.option.option} == {0, 1}


@pytest.mark.parametrize(
    ("name", "kind", "group"),
    [
        ("Airtight Alibi", "Unsuspect", "extra"),
        # THEIR speed lowered, not yours raised (packet effects-3)
        ("Spikeshell Harrier", "ChangeSpeed/theirs", "limits"),
        ("Walking Bulwark", f"{_TOUGHNESS}/rules", "rules"),
    ],
)
def test_the_new_kinds_have_their_groups(name, kind, group):
    got = {line.kind: line.group for line in learned_lines(test_card(name), LIMITED)}
    assert got.get(kind) == group, got
