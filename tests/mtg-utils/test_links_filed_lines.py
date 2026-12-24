"""Batch B10 of the road, "lines with no value of their own" (ADR-0073's amendment
"three lines with no value of their own"; ADR-0070's "the life a counted-kill
ambush keeps"): teamwork (CR 702.194a), "start your engines!" and storied (CR
702.179a, 702.195a) and the look at your library's top card (N18) join the no-value
list; a flash creature whose kill another number counts reads M-F's row K for the
life it keeps you, quick pass.

Hand values: row K's own life kept per seen copy over its ids with no life link,
0.3022054 x 1.1809936 - 0.1708175 x 0.0096171 = 0.355260 on limited; Brawl and
Commander times the ratio a MAIN card of the same mana value reads (mana value 2:
0.8642 and 0.8870; 6: 0.7160 and 0.8773).
"""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ambush_impact as am
from mtg_utils._analysis.links import families
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._proof_kit import coverage as cv


def _abilities(name: str) -> list[cv.Ability]:
    return cv.classify(families.card_row(testkit.test_card(name)))


@pytest.mark.parametrize(
    ("name", "keyword", "sub"),
    [
        ("We Say Thee Nay!", "Teamwork", "N2 kicker or additional-cost line"),
        ("Cruel Alliance", "Teamwork", "N2 kicker or additional-cost line"),
        (
            "Mutant Surveyor",
            "StartYourEngines",
            "N11 a step that unlocks its abilities",
        ),
        ("Thorin Oakenshield", "Storied", "N11 a step that unlocks its abilities"),
    ],
)
def test_a_cost_line_and_an_unlocking_step_are_on_the_no_value_list(name, keyword, sub):
    got = [a for a in _abilities(name) if a.keyword == keyword]
    assert [(a.cls, a.sub, a.number) for a in got] == [(cv.N, sub, None)]


@pytest.mark.parametrize(
    "name", ["Ka-Zar of the Savage Land", "Elven Chorus", "Sphinx of Jwar Isle"]
)
def test_looking_at_your_top_card_is_information_alone(name):
    subs = [a.sub for a in _abilities(name)]
    assert subs.count("N18 information alone") == 1


@pytest.mark.parametrize("name", ["Radha, Heart of Keld", "Lens of Clarity"])
def test_a_look_whose_sentence_says_more_is_not_filed(name):
    got = _abilities(name)
    assert not [a for a in got if a.sub.startswith("N18")]
    assert [a.sub for a in got if a.cls == cv.D] == ["D1 parked clause"]


# invariant: phase's parse as it is; a failure means the parked clause can retire
@pytest.mark.retirement_canary
def test_phase_still_types_only_the_look_where_the_sentence_also_lets_you_play():
    (face,) = testkit.test_phase_records("Radha, Heart of Keld")
    statics = face["static_abilities"]
    # a mode that says whose library (since phase v0.148.0) is a one-key record
    modes = [m if isinstance(m := s["mode"], str) else next(iter(m)) for s in statics]
    assert "MayLookAtTopOfLibrary" in modes
    assert "TopOfLibraryCastPermission" not in modes


HAND = {
    "Cathar Commando": {
        LIMITED: 0.35526,
        BRAWL: 0.30624,
        COMMANDER: 0.31432,
    },  # from the code
    "Ambush Gigapede": {
        LIMITED: 0.35526,
        BRAWL: 0.24960,
        COMMANDER: 0.30582,
    },  # from the code
}


@pytest.mark.parametrize("name", ["Cathar Commando", "Ambush Gigapede"])
@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER])
def test_a_counted_kill_ambush_reads_row_k_life_and_no_kill(name, board):
    got = am.ambush(testkit.test_card(name), board)
    hand = HAND[name][board]
    assert 0.999 * hand <= got.life <= 1.001 * hand
    assert (got.kills, got.kept, got.status, got.word) == (0.0, 0.0, qp.QUICK, "")
    assert am.COUNTED_KILL in got.words


def test_the_flash_row_is_counted_as_a_quick_pass_reading():
    (got,) = [a for a in _abilities("Cathar Commando") if a.keyword == "Flash"]
    assert (got.cls, got.input) == (cv.A, qp.QUICK)
    assert 0.3040 <= got.number <= 0.3072  # the coverage row reads Brawl's board


# invariant: the kills stay another number's, and the part keeps the word
def test_the_kill_part_of_a_counted_kill_ambush_keeps_its_word():
    fam = next(f for f in families.CARD_FAMILIES if f.name == "ambush")
    figures = fam.read(testkit.test_card("Cathar Commando"), LIMITED, None)
    kill = next(f for f in figures if f.unit == families.CREATURES_REMOVED)
    assert (kill.value, kill.words) == (0.0, (am.COUNTED_KILL,))
