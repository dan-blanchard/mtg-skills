"""When a card comes out (E29 v1.1, Dan's ruling of 2026-11-30: arrival for all
three numbers), checked against the Board: the use rate against E28's measured
turns with a use per turn out (check a), a plain kill per seen copy against
E29's measured removals (check b), and turns out per seen copy against E29
section F (check c). The measured targets are E28's and E29's figures
(``~/mtg/tuner-work/cause-graph/impact/e28-use-grid.txt``,
``e29-arrival.txt``); E28's cards behind its per-turn-out figures are
``tests/fixtures/e28_mv_weights.json`` (``e28_mv_weights.py``)."""

from __future__ import annotations

import json
import pathlib

import pytest

from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    _still_out,
    arrival_class,
    counted_links,
    link_impact,
    turns_out,
)
from mtg_utils.testkit import test_card

FIXTURES = pathlib.Path(__file__).resolve().parents[1] / "fixtures"


def implied_use_share(board, weights):
    """E28's per-turn-out figure on ``board``: each card's turns out from
    its arrival, the grid's share of turns with a use for the ability's cost
    and the mana left (the card's own mana value taken off on its arrival
    turn, as E28 defines it), weighted by E28's turns out per card."""
    num = den = 0.0
    for cost, mv, creature, n in weights:
        stays = "creature" if creature else "other"
        total = used = 0.0
        for cast, share in board.arrival.turns(mv, board.reaches, arrival_class(stays)):
            for turn, reach in enumerate(board.reaches):
                if turn < cast:
                    continue
                weight = share * reach * _still_out(board, stays, turn - cast, cast)
                left = board.on_turn(board.your_mana, turn) - cost
                left -= mv if turn == cast else 0
                total += weight
                used += weight * board.use_turn_share("mana", cost, left)
        if total > 0:
            num += n * used / total
            den += n
    return num / den


#: E28 v5.1 section E (measured turns with a use per turn out) and section F
#: (the grid fitted on half the sets against the other half: the error).
E28_MEASURED = {"1": 0.275, "2": 0.206, "3": 0.159, "4+": 0.090}
E28_HELD_OUT_ERROR = 0.034  # mean absolute, section F


def test_check_a_the_use_rate_reproduces_e28_per_turn_out():
    weights = json.loads((FIXTURES / "e28_mv_weights.json").read_text())
    errors = [
        implied_use_share(LIMITED, weights[cost]) - target
        for cost, target in E28_MEASURED.items()
    ]
    assert all(abs(e) < 0.056 for e in errors), errors
    assert sum(abs(e) for e in errors) / len(errors) <= E28_HELD_OUT_ERROR, errors
    for board in (BRAWL, COMMANDER):
        assert all(implied_use_share(board, weights[c]) > 0 for c in E28_MEASURED)


#: E29 v1.1 section G: a plain kill spell's removals per seen copy by mana
#: value (pooled 0.722), with its seen copies (the pooling's weights). At
#: mana value 5 and 6 the measured cards remove more than one creature a
#: cast (1.06, 1.10), which a single kill does not.
E29_PLAIN_KILL = {
    1: (0.757, 805_723),
    2: (0.739, 561_424),
    3: (0.714, 2_146_942),
    4: (0.692, 2_610_723),
    5: (0.797, 744_410),
    6: (0.741, 179_018),
}


def test_check_b_a_plain_kill_reads_e29s_removals_per_seen_copy():
    from mtg_utils._analysis.links.impact import stays_as

    murder = test_card("Murder")
    (kill,) = counted_links(murder)
    # what the card itself is read as (an instant: the instant-or-sorcery
    # row), at each mana value
    stays = stays_as(murder)
    assert stays == "spell"
    read = {
        mv: link_impact(kill, mv, LIMITED, "theirs", stays) for mv in E29_PLAIN_KILL
    }
    seen = sum(n for _t, n in E29_PLAIN_KILL.values())
    pooled = sum(read[mv] * n for mv, (_t, n) in E29_PLAIN_KILL.items()) / seen
    # the arrival this check is of, before the measured level a cast (E31's
    # 0.915, own turn with no attack; the per-seen figure here holds every
    # cast's, 0.937): the level against measured kills per copy seen is the
    # standing check a1's, in its band of 0.90 to 1.11
    level = LIMITED.kill_level
    assert pooled / level == pytest.approx(0.722, abs=0.03)
    assert 0.90 <= pooled / 0.722 <= 1.11
    for mv, (target, _n) in E29_PLAIN_KILL.items():
        assert read[mv] / level == pytest.approx(target, abs=0.13), mv


#: E29 v1.1 section F (iii): own turns out per seen copy, the measured
#: arrival with the stay by cast turn.
E29_TURNS_OUT = {
    "creature": (3.174, 2.862, 2.392, 2.067, 1.790, 1.403),
    "other": (3.598, 3.201, 2.816, 2.194, 1.977, 1.499),
}


def test_check_c_turns_out_per_seen_copy_are_e29s():
    from mtg_utils._analysis.links.impact import stays_as

    # what real cards are read as: a creature, an artifact
    assert stays_as(test_card("Grizzly Bears")) == "creature"
    assert stays_as(test_card("Mind Stone")) == "other"
    for stays, targets in E29_TURNS_OUT.items():
        for mv, target in enumerate(targets, start=1):
            assert turns_out(mv, LIMITED, stays) == pytest.approx(target, rel=0.08), (
                stays,
                mv,
            )


def test_an_adventure_spell_face_takes_its_own_arrival():
    """E29 tables an adventure's spell face apart (``arrival.spell_faces``):
    Bonecrusher Giant's Stomp is read at its own mana value (2) and the
    ``adventure`` class's arrival, not the creature's."""
    from mtg_utils._analysis.links.impact import card_link_impact

    card = test_card("Bonecrusher Giant")
    (stomp,) = [lk for lk in counted_links(card) if lk.card == "Stomp"]
    assert card_link_impact(card, stomp, LIMITED, "theirs") == pytest.approx(
        link_impact(stomp, 2.0, LIMITED, "theirs", "adventure")
    )
    assert LIMITED.arrival.turns(2, LIMITED.reaches, "adventure") != (
        LIMITED.arrival.turns(2, LIMITED.reaches, "creature")
    )


# ── the real boards, through the entry points real cards use (the seventh
# review: the mechanics suites read ``on_curve`` boards, so a misread arrival
# passed them) ──────────────────────────────────────────────────────────────


def test_a_kill_instant_reads_the_instant_or_sorcery_row():
    """Murder is a removal instant: E29 v1.2's removal row (0.79 at mana
    value 3), not another permanent's (0.806) nor every spell's (0.763),
    times the measured level a cast (``kill_level``)."""
    from mtg_utils._analysis.links.impact import impact

    murder = impact(test_card("Murder"), LIMITED, "theirs")[0]
    assert 0.78 < murder / LIMITED.kill_level < 0.80


def test_a_sweep_sorcery_reads_the_sweep_row():
    """Wrath of God, a sorcery sweep: 1.925 in limited on E29 v1.2's sweep
    row (1.747 on the other-permanent row it misread)."""
    from mtg_utils._analysis.links.impact import impact

    assert 1.85 < impact(test_card("Wrath of God"), LIMITED, "theirs")[0] < 2.0


def test_a_ramp_sorcery_reads_the_instant_or_sorcery_row():
    """Rampant Growth's land: 2.90 in limited on the spell row (3.51 misread)."""
    from mtg_utils._analysis.links.mana_impact import mana_made

    assert 2.75 < mana_made(test_card("Rampant Growth"), LIMITED) < 3.05


def test_a_creature_and_a_rock_read_their_own_rows():
    """Banisher Priest's removal is a creature's arrival; Mind Stone's mana
    a rock's turns out from an other-permanent arrival, both well under on
    curve (0.837 and 3.78 in limited); the priest's enters trigger times the
    measured level a cast (``kill_level``, carried)."""
    from mtg_utils._analysis.links.impact import impact, on_curve
    from mtg_utils._analysis.links.mana_impact import mana_made

    priest = test_card("Banisher Priest")
    assert 0.80 < impact(priest, LIMITED, "theirs")[0] / LIMITED.kill_level < 0.87
    assert (
        impact(priest, LIMITED, "theirs")[0]
        < impact(priest, on_curve(LIMITED), "theirs")[0]
    )
    stone = test_card("Mind Stone")
    assert 3.6 < mana_made(stone, LIMITED) < 3.95
    assert mana_made(stone, LIMITED) < mana_made(stone, on_curve(LIMITED))


def test_a_life_cost_engine_keeps_its_life():
    """Vona, Butcher of Magan's 7 life a use: the life past the reserve on
    each arrival turn (it read 0.001 on Commander's board when the stock was
    taken at the first, tiny arrival share). Its cost holds a {T}, so a used
    turn is one use (CR 107.5), not the other-cost class's 1.155: 0.456."""
    from mtg_utils._analysis.links.impact import counted_links, impact

    vona = test_card("Vona, Butcher of Magan")
    (link,) = counted_links(vona)[:1]
    assert link.use_kind == "other_cost_tap"
    assert COMMANDER.uses_on_a_used_turn("other_cost_tap") == 1.0
    assert 0.42 < impact(vona, COMMANDER, "theirs")[0] < 0.50


def test_an_x_ability_pays_x_on_the_turn_it_is_used():
    """Karn's Sylex's {X}: paid on a later turn from that turn's mana, not
    the cast turn's less its own mana value (4.92 on main, 0.009 misread;
    3.81 now)."""
    from mtg_utils._analysis.links.impact import impact

    assert 3.6 < impact(test_card("Karn's Sylex"), COMMANDER, "theirs")[0] < 4.0


def test_a_suspend_sweep_reads_its_suspend_costs_row_shifted():
    """Living End (suspend 3, {2}{B}{B}): the 4 row's holding, cast three
    turns later, not a seven-drop's (1.64 in limited misread): 1.04 now,
    the 4 row being E29 v1.2's sweep row."""
    from mtg_utils._analysis.links.impact import impact

    assert 0.95 < impact(test_card("Living End"), LIMITED, "theirs")[0] < 1.15


def test_a_seven_drop_on_commanders_board_reads_commanders_model():
    """E29 v1.2 models Commander's mana value 7+ rows from the board's own
    parts: a 7-drop is cast about as often as a 6-drop (creature 0.82, other
    permanent 0.78, instant or sorcery 0.79), not limited's 0.615."""
    from mtg_utils._analysis.links.impact import cast_by

    for stays, about in (("creature", 0.82), ("other", 0.78), ("spell", 0.79)):
        assert cast_by(7, COMMANDER, stays) == pytest.approx(about, abs=0.02), stays
        assert cast_by(7, COMMANDER, stays) > cast_by(7, LIMITED, stays) + 0.05


def test_removal_spells_and_sweeps_read_their_own_rows():
    """E29 v1.2's removal (single-target removal instants and sorceries) and
    sweep rows: Murder reads ``removal`` (0.79 at mana value 3 in limited,
    flat to 4), Wrath of God ``sweep``; a fixed-damage spell (Lightning
    Strike: not in E29's removal population) the spell class."""
    from mtg_utils._analysis.links.impact import spell_class, stays_as

    (kill,) = counted_links(test_card("Murder"))
    assert spell_class(kill, LIMITED, stays_as(test_card("Murder"))) == "removal_spell"
    wrath = test_card("Wrath of God")
    (sweep,) = counted_links(wrath)
    assert spell_class(sweep, LIMITED, stays_as(wrath)) == "sweep_spell"
    strike = test_card("Lightning Strike")
    (burn,) = [lk for lk in counted_links(strike) if lk.creature]
    assert spell_class(burn, LIMITED, stays_as(strike)) == "spell"
