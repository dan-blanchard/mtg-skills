"""Lines of often played cards nobody answered for (ADR-0070's amendment "the most
played lines nobody answered for"): real cards through each number's public entry, the
coverage row and the learned lines. Hand figures: the share of seen copies cast (the
card's own row of ``data/arrival.json``) times what the test says."""

from __future__ import annotations

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import noncreature_impact as nc
from mtg_utils._analysis.links.impact import BY_KIND as BOARDS
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]


def _silent(name: str) -> set[str]:
    """The effects of the card's lines nobody answers for."""
    lines = ac.classify(fm.card_row(test_card(name), LIMITED))
    return {effect for line in lines for effect in line.silent}


def _learned(name: str) -> dict[str, float]:
    return {line.kind: line.amount for line in learned_lines(test_card(name), LIMITED)}


# ── the Equipment on the creature a removal names ────────────────────────────────
def test_the_equipment_on_the_creature_goes_with_it():
    """Two in three copies are cast, at five mana round turn 6 or 7, where 8 to 9 in a
    hundred opponents have an Equipment (``data/noncreature_supply.json``)."""
    got = nc.permanents_removed(test_card("Light of Judgment"), LIMITED)
    assert 0.045 < got.theirs.kinds.artifact < 0.07
    assert nc.RIDES_ALONG in got.theirs.words
    assert nc.TIMED_FLOOR not in got.theirs.words
    assert not _silent("Light of Judgment")


# ── any number of your lands tapped for what follows ─────────────────────────────
def test_a_card_for_each_gate_tapped_counts_the_gates():
    """The decks that play Gates have .93 of them at the end of turn 5 and 1.09 at the
    end of turn 6 (``data/kinds_of_land.json``): one card a cast."""
    summit = test_card("Guild Summit")
    counted = [lk for lk in di.card_draw_links(summit) if lk.amount_kind == "counted"]
    assert [lk.amount_at for lk in counted] == [("yours:Subtype:Gate", 1)]
    got = di.cards_gained(summit, LIMITED)
    assert 0.8 < got < 1.25
    taps = _learned("Guild Summit")
    assert 0.7 < taps["SetTapState/Tap"] < 0.85
    assert not _silent("Guild Summit")


# ── a creature of yours exiled and cast again ────────────────────────────────────
def test_your_creature_cast_again_from_exile_is_an_event():
    """Nobody counts how often a creature of yours is blocked: once a copy cast."""
    assert 0.85 < _learned("Norin, Swift Survivalist")["CastFromZone"] < 1.0
    assert not _silent("Norin, Swift Survivalist")


# ── the event a replacement lets happen ──────────────────────────────────────────
def test_the_event_a_replacement_replaces_is_no_gain_of_its_line():
    """ "Instead you draw a card, then that creature connives": the card is the gain."""
    leader = test_card("Leader, Super-Genius")
    draws = next(f for f in fm.FAMILIES if f.name == "draw")
    words = {
        (link.verb, link.delivery): got["why"]
        for link, got in fm.link_rows(draws, leader, LIMITED)
    }
    assert words["Connive", "replacement"] == di.AS_IT_WOULD_HAVE
    assert not words["Draw", "replacement"]
    assert not _silent("Leader, Super-Genius")
