"""A card record's colours as the rules give them (``card_colours``), and the readers
that take it.

A ``transform`` or ``modal_dfc`` record carries no top-level ``colors``; they sit on
its ``card_faces``. Outside the battlefield and the stack a double-faced card has
only its front face's characteristics (CR 712.8a), and so does a double-faced
permanent with its front face up (CR 712.8d): the read is the front face's.
"""

from __future__ import annotations

from mtg_utils._analysis.commander_need import commander_needs, satisfies
from mtg_utils._card_ir.trees import object_facts
from mtg_utils._tuner.classify import CardClass
from mtg_utils._tuner.swaps import deck_profile
from mtg_utils.card_classify import DeckLands, mana_source, restricted_mana_pays
from mtg_utils.card_colours import card_colours
from mtg_utils.testkit import test_card

ETALI = "Etali, Primal Conqueror // Etali, Primal Sickness"
VALKI = "Valki, God of Lies"


def test_a_transform_card_is_its_front_faces_colours():
    # Etali, Primal Conqueror is red; its back face, Etali, Primal Sickness,
    # is red and green.
    assert "colors" not in test_card(ETALI)
    assert card_colours(test_card(ETALI)) == {"R"}


def test_a_modal_double_faced_card_is_its_front_faces_colours():
    # Valki, God of Lies is black; its back face, Tibalt, Cosmic Impostor, is
    # black and red.
    assert card_colours(test_card(VALKI)) == {"B"}


def test_a_colorless_double_faced_card_is_colorless_not_unstated():
    # Treasure Map // Treasure Cove: an artifact and a land, neither with a
    # coloured mana symbol (CR 105.2c).
    assert card_colours(test_card("Treasure Map")) == frozenset()


def test_a_preparation_card_is_its_creature_faces_colours():
    # A preparation card's normal characteristics are its creature's (CR 722.2).
    assert card_colours(test_card("Bloodline Recollector // Ancestral Craving")) == {
        "B"
    }


def test_a_devoid_card_is_colorless():
    # Devoid: "This object is colorless" (CR 702.114a).
    assert card_colours(test_card("Eldrazi Displacer")) == frozenset()


def test_a_card_coloured_by_its_indicator_has_that_colour():
    # Ancestral Vision has no mana cost and a blue colour indicator (CR 202.2e).
    assert card_colours(test_card("Ancestral Vision")) == {"U"}


def test_a_single_faced_card_is_its_own_colours():
    assert card_colours(test_card("Llanowar Elves")) == {"G"}


def test_a_record_stating_no_colour_is_none():
    assert card_colours({"name": "Fictional Blank"}) is None


# --- the readers, through their public entries --------------------------------------


def test_object_facts_reads_a_double_faced_cards_front_face_colours():
    assert object_facts(test_card(VALKI), zone="battlefield").colors == {"B"}
    assert object_facts(test_card(ETALI), zone="elsewhere").colors == {"R"}


def _cc(name: str, bucket: str) -> CardClass:
    record = test_card(name)
    return CardClass(
        name=name,
        bucket=bucket,
        roles=(),
        served=(),
        dual_purpose=False,
        cmc=float(record.get("cmc") or 0.0),
        record=record,
        edhrec_rank=1000,
    )


def test_the_deck_profile_counts_a_double_faced_cards_colour():
    _keys, _tribes, types = deck_profile([_cc(VALKI, "commander")])
    assert types["color:b"] == 1
    assert types["color:r"] == 0


def test_a_coloured_double_faced_spell_is_no_colorless_spell():
    """Zhulodok, Void Gorger's "colorless spells … with mana value 7 or
    greater" and Omarthis, Ghostfire Initiate's colorless spells: a red
    double-faced seven-drop (Etali) and a black double-faced card (Valki) are
    no colorless spells."""
    (big,) = (
        n
        for n in commander_needs([test_card("Zhulodok, Void Gorger")])
        if n.label == "colorless spells at 7+ mana"
    )
    assert not satisfies(test_card(ETALI), big)
    assert satisfies(test_card("Ulamog, the Ceaseless Hunger"), big)
    (any_spell,) = (
        n
        for n in commander_needs([test_card("Omarthis, Ghostfire Initiate")])
        if n.label == "colorless spells"
    )
    assert not satisfies(test_card(VALKI), any_spell)
    assert satisfies(test_card("Sol Ring"), any_spell)


def test_multicolored_restricted_mana_pays_a_multicolored_double_faced_spell():
    # Pillar of the Paruns: "Spend this mana only to cast a multicolored spell."
    pillar = test_card("Pillar of the Paruns")
    (restricted,) = mana_source(pillar, DeckLands.of([pillar])).restricted
    # Arlinn, the Pack's Hope is red and green.
    arlinn = test_card("Arlinn, the Pack's Hope // Arlinn, the Moon's Fury")
    assert restricted_mana_pays(restricted, arlinn)
    assert not restricted_mana_pays(restricted, test_card(VALKI))
