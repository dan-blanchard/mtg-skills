"""The small families' open lines (ADR-0070's amendment "the small families' open lines"):
a put creature that may not fight gains no body, two zero answers of the ambush, a raise
for a kind of target, "that player" at an opponent's step, and three learned kinds. Real
cards through the public entries."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import ambush_impact as am
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import cast_turn as ct
from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import save_impact as sv
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.ambush_impact import ambush
from mtg_utils._analysis.links.cost_changes import card_cost_links
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.tap_impact import permanents_tapped


def _classed(name: str) -> tuple[ac.Ability, ...]:
    return tuple(ac.classify(fm.card_row(testkit.test_card(name))))


def _presence(name: str, board) -> tuple[float, float]:
    fam = next(f for f in fm.FAMILIES if f.name == "enters")
    figures = fm.figures_of(fam, testkit.test_card(name), board, None)
    got = {f.part: f.value for f in figures}
    return got["yours creature"], got["yours, the arrivals' presence"]


@pytest.mark.parametrize(
    ("board", "low", "high", "body"),
    # the body by hand: 1.54 on limited, 1.23 on Brawl; a return's band is 25%
    [(LIMITED, 0.47, 0.57, (1.16, 1.92)), (BRAWL, 0.33, 0.42, (0.92, 1.54))],
)
def test_a_creature_that_may_not_fight_gains_a_body_after_its_card(
    board, low, high, body
):
    """Extraction Specialist's creature "can't attack or block for as long as you control
    this creature": the arrival stays; its body is an average creature's rents on the
    turns after this card has left (arrivals x rent x the share after it)."""
    cards, points = _presence("Extraction Specialist", board)
    assert low < cards < high
    assert body[0] < points < body[1]


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_a_creature_that_may_fight_keeps_its_body(board):  # invariant: no restriction
    cards, points = _presence("Zombify", board)
    assert cards > 0
    assert points > 0


def test_the_fact_stands_on_the_link():
    (link,) = card_enter_links(testkit.test_card("Extraction Specialist"))
    assert not link.fights
    assert all(link.fights for link in card_enter_links(testkit.test_card("Zombify")))


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Hope-Ender Coatl", "CAST_ON_A_SPELL"),  # when you cast it
        ("Fear of Impostors", "CAST_ON_A_SPELL"),  # when it enters
    ],
)
def test_the_ambush_has_nothing_left_to_count(name, word):
    word = getattr(am, word)
    got = ambush(testkit.test_card(name), LIMITED)
    assert (got.kills, got.life, got.word) == (0, 0, word)
    (row,) = [a for a in _classed(name) if a.keyword.lower() == "flash"]
    assert (row.cls, row.sub) == (ac.A, f"{ac.ZERO}: {word}")


@pytest.mark.parametrize(
    ("board", "low", "high"), [(LIMITED, 0.3, 0.4), (BRAWL, 0.2, 0.35)]
)
def test_a_body_with_a_life_number_keeps_life_by_its_ambush(board, low, high):
    """Orcish Bowmasters: the life its block keeps is no part of its damage."""
    got = ambush(testkit.test_card("Orcish Bowmasters"), board)
    assert got.kills == 0
    assert low < got.life < high
    assert got.status == "quick pass"


def test_a_raise_for_one_kind_of_target_is_the_plain_casts():
    """ "Costs {2} more to cast if it targets a Dragon": the plain cast is the number."""
    (row,) = [a for a in _classed("Dragon's Prey") if a.unit == 1]
    assert (row.cls, row.sub) == (ac.A, f"{ac.ZERO}: {ci.OWN_RAISE_TARGET}")


@pytest.mark.parametrize(
    ("board", "low", "high"), [(LIMITED, 1.5, 1.75), (BRAWL, 1.2, 1.45)]
)
def test_that_player_at_an_opponents_step_is_an_opponent(board, low, high):
    """Topplegeist: .90 taps as it enters, and one more each turn under delirium,
    .83 of a turn a copy by hand on limited (DSK's own graveyards)."""
    got = permanents_tapped(testkit.test_card("Topplegeist"), board)
    assert low < got.tapped < high


@pytest.mark.parametrize(
    ("name", "kind", "group"),
    [
        ("Reprieve", "Bounce/spell", "limits"),
        ("Obscura Interceptor", "Bounce/spell", "limits"),
        ("Hama, the Bloodbender", "CastFromZone", "extra"),
        ("Lurrus of the Dream-Den", "static:GraveyardCastPermission", "extra"),
    ],
)
def test_the_lines_the_refit_learns(name, kind, group):
    kinds = {k for a in _classed(name) for k in (*a.kinds, a.group, a.sub)}
    assert any(kind in k for k in kinds), kinds
    assert ac.LEARNED[kind].group == group
    assert not any(a.silent for a in _classed(name))


def test_a_returned_permanent_is_no_returned_spell():  # invariant: Unsummon's is the leave's
    assert not any("Bounce/spell" in a.kinds for a in _classed("Unsummon"))


@pytest.mark.parametrize("name", ["Hope-Ender Coatl", "Dragon's Prey"])
def test_a_chosen_zero_is_a_quick_pass_reading(name):
    """G609: a zero a quick-pass row chose is counted on the quick pass's own line."""
    (row,) = [a for a in _classed(name) if a.sub.startswith(ac.ZERO)]
    assert row.input == "quick pass"
    words = {qp.word_of(qp.row(i)) for i in ("SF.1", "SF.2")}
    # and the fourth part's chosen zero (G614 (A)): the set is one set
    assert (
        words
        | {
            pi.NO_SUCH_ANSWER,
            ab.KEEPS_ITS_SIZE,
            bi.GRANTER_SPENT,
            # a second effect beside a pump (row R2B.second): held by its spell's pooled
            # row, or haste for a creature already out
            tr.RIDER_POOLED,
            tr.RIDER_HASTE,
            # the returned land's own mana, and a price that buys less (G709.1, .2)
            mu.RETURNED_LAND,
            mu.ABOVE_ITS_PRICE,
            # a warped creature with nothing else of its own for its one turn (shapes-4)
            ct.WARPED_NOTHING,
            # a save of a permanent whose own count shows no leaving of it (G778 (2))
            sv.NEVER_LEAVES,
        }
        == ac.QUICK_ZEROS
    )


def test_a_body_tapped_on_their_turn_keeps_no_life():
    """Horned Loch-Whale enters tapped on the opponent's turn: it can block nothing there
    (CR 509.1a), so the .36 life its counted kill's row gave was wrong."""
    got = ambush(testkit.test_card("Horned Loch-Whale // Lagoon Breach"), LIMITED)
    assert (got.kills, got.life) == (0, 0)


def test_that_player_is_one_player():
    """Citadel Siege taps a creature of the one opponent whose turn it is."""
    got = permanents_tapped(testkit.test_card("Citadel Siege"), COMMANDER)
    assert 5.8 < got.tapped < 6.9


def test_a_raise_by_a_count_of_targets_stays_open():  # invariant: Fireball's own raise
    links = card_cost_links(testkit.test_card("Fireball"))
    words = {ci.own_cut_word(link) for link in links if link.direction == "raise"}
    assert words == {ci.OWN_ARRIVAL_UNPRICED}


def test_a_spell_or_creature_returned_is_both():
    """The creature is the leaves'; the spell, the target's other arm, a kind beside."""
    assert any("Bounce/spell" in a.kinds for a in _classed("Unsubstantiate"))


def test_suspends_last_ability_is_the_cards_own_cast():
    (row,) = [a for a in _classed("Crashing Footfalls") if a.unit == 3]
    assert (row.cls, row.sub) == (ac.R, ac.KEYWORD_RULE)


def test_the_card_itself_cast_again_is_a_kind_of_its_own():
    kinds = {k for a in _classed("Detective's Phoenix") for k in a.kinds}
    assert kinds == {"static:GraveyardCastPermission/self"}
