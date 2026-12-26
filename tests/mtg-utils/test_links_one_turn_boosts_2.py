"""Batch B6b: one-turn boosts by enlist, haste given, base power set, beside a save.

The figures were worked by hand before the code
(``~/mtg/tuner-work/cause-graph/impact/one-turn-boosts-2/hand.py``: the raw input
files, the card's turns out and the bodies' rents alone)."""

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.families import FAMILIES
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils.testkit import test_card

# (limited as its kinds are read, no card's own counts: ``test_links_own_uses_boosts``)
LIMITED, BRAWL = replace(BOARDS["limited"], own_counts=False), BOARDS["brawl"]
NEAR = 0.003


def _rows(parts):
    return {
        name for p in parts for name, _status in p.inputs if name.startswith("B6b.")
    }


# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize(
    ("name", "row", "limited", "brawl"),
    [
        (
            "Argivian Cavalier",
            "B6b.1",
            0.2351,
            0.1707,  # the step on the same creature, 2026-12-25
        ),  # the step on the same creature, 2026-12-25
        (
            "Brokers Initiate",
            "B6b.3",
            0.3425,
            0.2992,  # the step on the same creature, 2026-12-25
        ),  # the step on the same creature, 2026-12-25
        (
            "Voice of the Vermin",
            "B6b.3",
            0.4578,
            0.4074,  # the step on the same creature, 2026-12-25
        ),  # from the code; the step on the same creature, 2026-12-25
    ],
)
def test_an_ability_reads_its_hand_figure(name, row, limited, brawl):
    for board, hand in ((LIMITED, limited), (BRAWL, brawl)):
        got = ab.ability_boosts(test_card(name), board)
        assert got.yours == pytest.approx(hand, abs=NEAR)
        assert got.status == "quick pass"
        assert _rows(got.parts) == {row}


# invariant: the kinds' reading, no card's own counts
def test_haste_given_by_an_activation_is_life_never_points():
    for board, hand in ((LIMITED, 1.2889), (BRAWL, 1.1974)):  # from the code
        got = ab.ability_boosts(test_card("Raccoon Rallier"), board)
        assert got.life == pytest.approx(hand, abs=NEAR)
        assert got.yours == 0
        assert _rows(got.parts) == {"B6b.2"}


# invariant: the kinds' reading, no card's own counts
def test_haste_given_by_a_static_counts_every_creature_that_enters():
    for board, hand in ((LIMITED, 1.8045), (BRAWL, 1.5251)):
        got = bi.boosted(test_card("Fervor"), board)
        assert got.life == pytest.approx(hand, abs=NEAR)
        assert _rows(got.parts) == {"B6b.2"}


# invariant: the share is as it was, on a card that is none of its kind (one that is has
# its own haste beside it: test_links_left_numbers.py)
def test_haste_given_to_one_type_reaches_its_share_of_them():
    every = bi.boosted(test_card("Fervor"), LIMITED).life
    # a card that is no Mount or Vehicle itself: nothing but those that come after it
    mounts = bi.boosted(test_card("Kolodin, Triumph Caster"), LIMITED).life
    assert 0 < mounts < every / 5


# invariant: the kinds' reading, no card's own counts
def test_the_registry_keeps_haste_given_apart_from_its_own():
    family = next(f for f in FAMILIES if f.name == "boost")
    for name in ("Raccoon Rallier", "Fervor"):
        figures = {f.part: f for f in family.read(test_card(name), LIMITED, None)}
        given = figures["theirs, attacks of your creatures it gives haste"]
        assert given.value > 1
        assert given.status == "quick pass"
        assert figures["theirs, its own haste's arrival attack"].value == 0


# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize("name", ["Foot Elite", "Rampaging Spiketail"])
def test_the_boost_half_of_a_line_that_saves_is_read(name):
    got = ab.ability_boosts(test_card(name), LIMITED)
    assert 0.1 < got.yours < 0.17
    assert _rows(got.parts) == {"B6b.4"}


# invariant: the kinds' reading, no card's own counts
def test_a_spell_that_sets_a_base_reads_the_rise_on_your_average_creature():
    # 5/5 over the average creature's P+T of 4.31 on its cast turns: a rise of 5.69
    got = tr.tricks(test_card("Dreadful as the Storm"), LIMITED)
    assert (got.kills, got.kept, got.damage) == pytest.approx(
        (0.0930, 0.2235, 0.6624), abs=0.0005
    )
    assert _rows(got.parts) == {"B6b.5"}


# invariant: the kinds' reading, no card's own counts
def test_the_rise_is_from_the_average_creature_of_its_cast_turns():
    card = test_card("Dreadful as the Storm")
    (link,) = [lk for lk in card_boost_links(card) if lk.base_set]
    raised = tr._raised(link, card, LIMITED)
    # 10 - 4.31, by hand; of it the power 5 - 2.22
    assert (raised.power, raised.toughness) == (3, 3)


def test_a_base_no_larger_than_the_creature_takes_nothing_from_it():
    cell = bi.boost_inputs()["mix"]["board"]["5"]
    # a creature of size 1 gains a point
    assert 0 < ab._based((1, 1), cell, 5) < 0.01
    assert ab._based((4, 4), cell, 5) > 0


# invariant: the kinds' reading, no card's own counts
def test_a_pump_that_also_gives_haste_reads_its_pump():
    got = tr.tricks(test_card("Wild Ride"), LIMITED)
    # +3/+0: no toughness, nobody kept; what it deals is its band's
    assert got.kept == pytest.approx(-0.0768, abs=0.0005)
    assert got.damage == pytest.approx(0.3523, abs=0.0005)
    assert "B6b.6" in _rows(got.parts)


# invariant: a stolen creature's haste and an artifact made a creature are other batches'
@pytest.mark.parametrize("name", ["Act of Treason", "The Mechanist, Aerial Artisan"])
def test_a_theft_and_an_animation_do_not_move(name):
    card = test_card(name)
    got = ab.ability_boosts(card, LIMITED)
    assert (got.yours, got.life) == (0, 0)
    assert not tr.tricks(card, LIMITED).status
    assert all(not getattr(lk, "base_set", None) for lk in card_boost_links(card))


@pytest.mark.parametrize(
    "name",
    ["Malevolent Whispers", "Mascot Interception", "Traitorous Instinct"],
)
# invariant: a stolen creature's pump is never yours
def test_a_theft_reads_no_trick(name):
    got = tr.tricks(test_card(name), LIMITED)
    assert (got.kills, got.kept, got.damage) == (0, 0, 0)


@pytest.mark.parametrize("name", ["Akroma, Vision of Ixidor", "Campsite Cuisine"])
# invariant: neither grant is read
def test_a_grant_of_many_keywords_or_a_paid_amount_reads_nothing(name):
    assert ab.ability_boosts(test_card(name), LIMITED).yours == 0


# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize(
    "name",
    [
        "Nightsky Mimic",
        "Shorecrasher Mimic",
        "Woodlurker Mimic",
        "Battlegate Mimic",
        "Riverfall Mimic",
    ],
)
def test_a_cast_of_a_colour_pair_is_no_cast_of_any_spell(name):
    got = ab.ability_boosts(test_card(name), LIMITED)
    assert got.yours == 0
    assert {p.word for p in got.parts} == {bi.UNNAMED_CAST}


# invariant: haste given to another creature for a land given up stays unread
def test_haste_bought_for_another_with_a_permanent_reads_no_life():
    assert ab.ability_boosts(test_card("Need for Speed"), LIMITED).life == 0


# invariant: the kinds' reading, no card's own counts
def test_a_back_face_reads_no_base_set():
    got = ab.ability_boosts(test_card("Gnottvold Hermit // Chrome Host Hulk"), LIMITED)
    assert got.yours == 0
    assert ab.BACK_FACE in {p.word for p in got.parts}


# the second pick's -2/-0 is never added to the first's +0/+2, which deals nothing
# invariant: the kinds' reading, no card's own counts
def test_a_second_pick_is_not_summed_with_the_first():
    got = tr.tricks(test_card("Rookie Mistake"), LIMITED)
    assert (got.kills, got.kept, got.damage) == pytest.approx(
        (0.0, 0.2235, 0.0), abs=0.0005
    )
