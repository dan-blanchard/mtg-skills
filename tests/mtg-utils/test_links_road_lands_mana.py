"""The road to an honest 95, lands: a land that fights for a turn (row R6.3), a land
found tapped that its use may untap (rows R6.1 and R6.2), a combat keyword on a land,
the card shown for a land to enter untapped, and which {T} ability a link stands on."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import families, having
from mtg_utils._analysis.links import made_body_impact as mb
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links.answers import unanswered
from mtg_utils._analysis.links.bodies import card_made_body_links
from mtg_utils._analysis.links.families import card_row
from mtg_utils._analysis.links.impact import BRAWL, LIMITED


def card(name: str) -> dict:
    return dict(testkit.test_card(name))


def _links(name: str, unit: int, family: str) -> list[dict]:
    row = card_row(card(name), LIMITED)
    mine = next(u for u in row["units"] if u["unit"] == unit)
    return [lk for lk in mine["links"] if lk["family"] == family]


def _figures(name: str, family: str) -> list[float]:
    """The family's figures for ``name`` on limited, the sides' zeroes left out."""
    read = families.by_name(family).read(card(name), LIMITED, None)
    return [f.value for f in read if f.value]


def test_a_land_that_fights_asks_its_own_mana_beside_its_ability():
    """Restless Cottage ({2}{B}{G}: a 4/4 until end of turn): one body for a turn, used
    from a turn with FIVE mana, half a round's rent of a 4/4 a use."""
    land = card("Restless Cottage")
    (link,) = card_made_body_links(land)
    assert (link.itself, link.base, link.lasts) == (True, 8, "for a turn")
    profile, _once = mb.use_profile(land, link, LIMITED)
    used = sum(q for _turn, q in profile)
    # by hand: the shared machinery's .322 uses less the turn the land arrives on
    assert used == pytest.approx(0.26, abs=0.005)
    whole = sum(
        q * mb.bp.size_worth("yours", "neither", 8, turn) for turn, q in profile
    )
    assert mb.link_value(land, link, LIMITED) == pytest.approx(
        mb.chance(link) * whole / 2
    )
    # five mana a use, each at the share that had a use on its turn
    mana = sum(q * mi.tapped_price_on(turn, "use") for turn, q in profile)
    assert mb.asked_mana(land, link, LIMITED) == pytest.approx(
        5 * mb.chance(link) * mana
    )
    assert 0 < mana < used


def test_a_bigger_price_is_paid_less_often():
    cottage = mb.made_bodies(card("Restless Cottage"), LIMITED).value
    hall = mb.made_bodies(card("Hall of Storm Giants"), LIMITED).value
    assert 0 < hall < cottage  # {5}{U} for a 7/7, {2}{B}{G} for a 4/4


# invariant: the figure the base's code reads, by hand from the curve
def test_the_token_a_lands_attack_makes_stays():
    """Den of the Bugbear's 3/2 brings a 1/1 that stays; Hive of the Eye Tyrant's 3/3,
    at the same price, brings none."""
    den, hive = card("Den of the Bugbear"), card("Hive of the Eye Tyrant")
    (mine,), (other,) = card_made_body_links(den), card_made_body_links(hive)
    assert (mine.brings, other.brings) == (2, 0)
    assert "Token" in mine.body_effects
    assert mb.link_value(den, mine, LIMITED) > mb.link_value(hive, other, LIMITED) > 0
    # by hand: half a round x .95 x the casts' turns x (a card 3/2's rent, the 5-point
    # line, and a TOKEN 1/1's stock, the token's step on it): 1.056, not 1.40 as a card's
    assert 1.05 < mb.link_value(den, mine, LIMITED) < 1.062


def test_a_land_found_tapped_costs_less_where_its_use_untaps_it():
    """Fabled Passage's basic untaps with four lands or more; Evolving Wilds' never."""
    lands = (card("Evolving Wilds"), card("Fabled Passage"), card("Elven Passage"))
    price = {
        land["name"]: sum(
            mi.tapped_entry_price(link, land, LIMITED)
            for link in mi.card_mana_links(land)
            if link.kind == mi.TAPPED_ENTRY
        )
        for land in lands
    }
    by_hand = -sum(
        q
        * mi.tapped_price_on(turn)
        * (1 - having.chance(having.LANDS, 4, LIMITED, turn, out=False, itself=False))
        for turn, q in mi.tapped_drop_turns()
    )
    assert price["Fabled Passage"] == pytest.approx(by_hand)
    assert price["Evolving Wilds"] < price["Fabled Passage"] < 0
    # an Elf beheld: the one condition value
    assert price["Elven Passage"] == pytest.approx(0.3 * price["Evolving Wilds"])


def test_the_untap_is_in_the_price_and_no_event():
    assert not _links("Fabled Passage", 0, "effect_events")
    mana = _links("Fabled Passage", 0, "mana")
    assert ("sized", "quick pass") in [(lk["state"], lk["input"]) for lk in mana]


@pytest.mark.parametrize(
    ("name", "unit"),
    [("Mines of Moria", 1), ("Fountainport", 3), ("The Lonely Mountain", 1)],
)
def test_a_link_stands_on_the_ability_that_makes_the_mana(name: str, unit: int):
    """Every {T} ability of a face shares one key: the Treasure is the Treasure maker's,
    the mana the mana ability's, not a unit's whose cost names mana."""
    assert _links(name, unit, "mana")


def test_a_card_shown_is_the_tapped_entrys_own_condition():
    links = _links("Fortified Village", 1, "mana")
    assert links[0]["state"] == "sized"
    assert not unanswered(("RevealFromHand",), links)


def test_a_combat_word_on_a_land_is_learned():
    from mtg_utils._analysis.links import ability_classes as ac

    assert ac._waits_for_a_body(
        card_row(card("Rumble Arena"), LIMITED), "Rumble Arena", "vigilance"
    )
    assert not ac._waits_for_a_body(
        card_row(card("Serra Angel"), LIMITED), "Serra Angel", "vigilance"
    )


def test_brawl_reads_the_land_on_its_own_timing():
    land = card("Restless Cottage")
    assert mb.made_bodies(land, BRAWL).value > 0


def test_a_land_does_not_fight_on_the_turn_it_arrives():
    """CR 302.6, 508.1a: Restless Cottage attacks from the turn after. By hand, the
    review's figures: .765 points on limited where an arrival-turn use read .954."""
    land = card("Restless Cottage")
    (link,) = card_made_body_links(land)
    assert (
        0.684 <= mb.link_value(land, link, LIMITED) <= 0.721
    )  # the curve by size, 2026-12-24


def test_a_fights_trigger_the_animation_hands_it_goes_off_only_when_it_fights():
    """Hive of the Eye Tyrant's exile comes with its 3/3, Restless Cottage's Food with
    its 4/4: both as often as the attack, .159 uses (cards at the delivered share;
    a Food is 3 life)."""
    (moved,) = _figures("Hive of the Eye Tyrant", "graveyard")
    assert 0.14 <= moved <= 0.17
    (life,) = _figures("Restless Cottage", "life")
    assert 0.29 <= life <= 0.34


def test_an_activation_condition_lowers_the_body():
    """Cavernous Maw asks three Caves, read at the one condition value: .743 points,
    where the same body with no condition read 1.06."""
    land = card("Cavernous Maw")
    (link,) = card_made_body_links(land)
    assert (
        0.840 <= mb.link_value(land, link, LIMITED) <= 0.874
    )  # the curve by size, 2026-12-24


def test_a_land_card_exiled_at_each_use_is_asked_of_your_graveyard():
    """Hostile Desert ({2}, exile a land card from your graveyard: a 3/4): each use at
    the counted share of turns with that many land cards there, about a quarter of the
    1.06 an unpaid cost read."""
    land = card("Hostile Desert")
    (link,) = card_made_body_links(land)
    assert link.buried
    assert (
        0.274 <= mb.link_value(land, link, LIMITED) <= 0.374
    )  # the curve by size, 2026-12-24
