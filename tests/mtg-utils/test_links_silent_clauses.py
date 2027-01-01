"""A line is READ only where every effect its tree types is answered for (ADR-0070's
amendment "silent clauses"): real cards through the coverage row and the classes."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import answers
from mtg_utils._analysis.links.effect_events import table
from mtg_utils._analysis.links.families import FAMILIES, card_row
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._slice_kit.declaration import family_names
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]


def _silent(card: dict) -> set[str]:
    return {s for a in ac.classify(card_row(card, LIMITED)) for s in a.silent}


def test_a_card_taken_from_the_milled_ones_is_answered_by_the_draw():
    assert _silent(test_card("Dredger's Insight")) == set()


def test_a_found_card_put_into_a_hand_beside_the_battlefield_is_silent():
    assert _silent(test_card("Ripples of Undeath")) == {"ChangeZone/Hand"}


def test_an_untap_beside_a_counted_boost_is_answered():
    assert _silent(test_card("Shore Up")) == set()


# invariant: true on the base on purpose, the slice must not break it
def test_an_effect_silent_beside_a_counted_one_opens_the_card():
    row = card_row(test_card("Ripples of Undeath"), LIMITED)
    got = ac.classify(row)
    assert ac.card_class(got) == "partly"
    heard = [ac.replace(a, silent=()) for a in got]
    assert ac.card_class(heard) == "covered"


# invariant: true on the base on purpose, the slice must not break it
def test_the_readout_says_it_in_plain_words():
    why = {
        n.why for n in card_readout(test_card("Ripples of Undeath"), LIMITED).not_read
    }
    assert "silent: a card put into a hand" in why


# invariant: a line whose every effect is answered for stays read on both
@pytest.mark.parametrize(
    "card",
    [
        test_card("Lightning Bolt"),  # one effect, two families
        test_card("Faithless Looting"),  # the discard is folded in the draw's net
        test_card("Badgermole"),  # the earthbend's counters are the made body's
        test_card("Graceful Takedown"),  # the removal family's own group damage
    ],
)
def test_an_answered_line_is_not_silent(card):
    assert _silent(card) == set()


def test_a_fold_is_a_fact_of_the_link():
    links = [{"family": "draw", "verb": "Draw", "folds": ["Discard"]}]
    assert answers.unanswered(("Draw", "Discard"), links) == ()
    del links[0]["folds"]
    assert answers.unanswered(("Draw", "Discard"), links) == ("Discard",)


def test_every_kind_the_events_family_leaves_out_says_who_answers():
    rows = table()["answers"]
    named = {k.partition("/")[0] for k in rows} | set(rows)
    assert not [k for k in table()["out"] if k not in named]
    families = {f.name for f in FAMILIES} | {answers.SPENT}
    assert {by.partition(":")[0] for r in rows.values() for by in r["by"]} <= families
    assert all(r["said"] for r in rows.values())


def test_the_untap_of_a_creature_taken_for_a_turn_is_its_attacks_step():
    assert _silent(test_card("Act of Treason")) == set()


def test_an_opponents_gift_is_read_as_a_drawback():
    assert not _silent(test_card("Longstalk Brawl"))


def test_the_land_the_exile_hands_its_controller_is_read():
    assert not _silent(test_card("Path to Exile"))


def test_a_slice_may_declare_the_silent_family():
    assert "silent" in family_names()


# invariant: phase says it since v0.155.0, and the base has that pin
def test_a_condition_phase_reads_is_not_silent():
    """Long Rest's "if eight or more cards were returned to your hand this way", left
    out before v0.155.0."""
    assert answers.NO_CONDITION not in _silent(test_card("Long Rest"))


def test_energy_no_ability_of_the_card_spends_is_learned():
    assert not _silent(test_card("Tune the Narrative"))


# invariant: the grammar read this card's discard before our parser did
def test_a_discard_under_an_unless_is_read():
    assert _silent(test_card("Oblivious Bookworm")) == set()


# invariant: the draw of this one holds its discard, so the parked "unless" is read
def test_a_discard_under_an_unless_the_draw_holds_is_read():
    assert _silent(test_card("Waterbending Lesson")) == set()


def test_a_learned_line_with_an_unanswered_effect_is_silent(monkeypatch):
    # its kind no longer says what it is made of: the line opens the card
    kind = ac.replace(ac.LEARNED["N1t"], reads=())
    monkeypatch.setitem(ac.LEARNED, "N1t", kind)
    got = ac.classify(card_row(test_card("Fell Horseman // Deathly Ride"), LIMITED))
    assert {s for a in got if a.cls == ac.W for s in a.silent} == {
        "PutAtLibraryPosition"
    }
    assert ac.card_class(got) == "partly"


def test_a_hideaways_own_link_answers_for_the_play():
    assert "CastFromZone" not in _silent(test_card("Cemetery Tampering"))


def test_counters_their_own_line_tallies_are_spent():
    assert "PutCounter/own" not in _silent(test_card("Assemble the Legion"))


def test_a_play_permission_is_answered_by_its_own_link_alone():
    # the card taken from their hand has a play link of its own since packet-cards-1; a
    # hand exiled and drawn again is held by the draw's, which loses what is not played
    assert "GrantCastingPermission" not in _silent(test_card("Cruelclaw's Heist"))
    assert "GrantCastingPermission" not in _silent(test_card("Hex Magic"))


def test_a_rider_the_tap_link_keeps_down_is_read():
    assert _silent(test_card("Tidebinder Mage")) == set()


def test_energy_its_own_line_pays_is_spent():
    assert "GainEnergy" not in _silent(test_card("Wrath of the Skies"))


def test_the_rest_put_back_after_a_look_is_the_looks_step():
    assert "PutAtLibraryPosition" not in _silent(test_card("Memories Returning"))


def test_a_search_that_is_counted_answers_for_itself():
    assert "SearchLibrary" not in _silent(test_card("Beseech the Mirror"))


@pytest.mark.parametrize(
    "card",
    [
        test_card("Terrarion"),  # enters tapped
        test_card("Spelunking"),  # your lands enter untapped
        test_card("Fell Horseman // Deathly Ride"),  # goes back into the library
        test_card("Fangorn, Tree Shepherd"),  # unspent mana stays
        test_card("Thranduil, the Elvenking"),  # the abilities of other cards
        test_card("Feywild Visitor"),  # a trigger handed out, of one effect
    ],
)
def test_a_learned_line_answers_the_effect_it_is_made_of(card):
    assert _silent(card) == set()


def test_a_second_effect_beside_a_learned_lines_own_stays_silent():
    names = ("SetTapState/Tap", "Draw")
    assert answers.beside_learned(
        names, names, reads={"SetTapState/Tap"}, hands_out=False
    ) == ("Draw",)
    # of two effects handed out, the parser does not say which is the line's
    handed = ("Token", "Draw")
    assert answers.beside_learned(handed, handed, reads=set(), hands_out=True) == handed
    one = ("PayCost", "Token")  # a step of the line is no second effect
    assert answers.beside_learned(one, ("Token",), reads=set(), hands_out=True) == ()
