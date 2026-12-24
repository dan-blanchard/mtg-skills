"""Answers of a kind (ADR-0070's amendment "answers of a kind"; batch B7): what the cards
a limited deck plays are narrows a removal by mana value, restricted mana by its kind of
spell and a chosen discard by its types; an artifact token is read off the board's own
count. Hand values are worked in each test; ``Disenchant``, plain mana and ``Duress`` are
the sisters each is held to."""

import hashlib
import json
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import card_kinds as ck
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import noncreature_impact as nc
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils.testkit import test_card

DIGEST = "082d466cf37b00488f7ec498874137af68c4e0858df4864a8d986fcf3e3e0709"


def _removed(name, board=LIMITED):
    got = nc.permanents_removed(test_card(name), board).theirs
    return got.kinds, got.creatures


def _events(name, board=LIMITED):
    return sum(part.total for part in _removed(name, board))


def test_the_file_is_the_scripts_and_says_what_it_is():
    raw = files("mtg_utils.data").joinpath("card_kinds.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == DIGEST
    data = json.loads(raw)
    assert set(data["meta"]["boards"]) == {"limited"}
    assert ck.played(lambda _types, _mv: True) == pytest.approx(1, abs=1e-6)
    # creatures are about six nonland cards in ten; Rooms and Angels under one in 100
    assert 0.55 < ck.played(lambda types, _mv: "Creature" in types) < 0.65
    assert ck.spell_share("Angel") < 0.01 < ck.spell_share("Legendary") < 0.12
    assert ck.spell_share("Zubera") is None or ck.spell_share("Zubera") < 0.001


def test_a_mana_value_takes_its_share_of_the_same_removal():
    # Disenchant 0.242 + 0.205 (and 0.039 + 0.008 creatures); of the played artifacts
    # 0.811 cost three or less, of the enchantments 0.735 (creatures 0.731, 0.652):
    # 0.196 + 0.150 + 0.028 + 0.005 = 0.379, at {G} a little earlier
    assert 0.35 < _events("Natural State") < 0.42 < _events("Disenchant")
    # an enchantment alone, held for a target from turn 2: 0.281; four or more 0.265
    # of the enchantments played: 0.075 (a creature's 0.348 more)
    kinds, _creatures = _removed("Murdock's Crusade")
    assert 0.060 < kinds.enchantment < 0.085
    assert kinds.artifact == 0
    # one or less, noncreature, of its own set's (LCI): 0.242 x
    # 0.273 = 0.066; 0.205 x 0.214 = 0.044
    kinds, creatures = _removed("Molten Collapse")
    assert 0.0557 < kinds.artifact < 0.0733
    assert 0.0352 < kinds.enchantment < 0.0506
    assert creatures.total == 0


def test_an_artifact_token_is_the_boards_own_count():
    # a board holds an artifact token in 0.117 of the states at turn 6, a creature one
    # in 0.032: one kill spell's cast finds about 0.1; any artifact 0.30
    assert 0.05 < _events("Pinecone Strike") < 0.16
    assert _events("Pinecone Strike") < _events("Smash to Smithereens") / 1.5


@pytest.mark.parametrize("name", ["Natural State", "Murdock's Crusade"])
def test_off_limited_the_mana_value_is_unsized(name):
    for board in (BRAWL, COMMANDER):
        assert _events(name, board) == 0
        assert nc.UNREAD in {
            nc.zero_word(link, board)
            for link in nc.counted_links(test_card(name), "theirs")
        }


def test_mana_for_a_kind_reads_the_kinds_share_of_what_is_played():
    # Freya Crescent: a {T} for one mana as Delighted Halfling's plain one (0.90) times
    # Equipment's share of FIN's spells, the one set that plays Freya, 0.0936 = 0.084 (it
    # read 0.0215, the plain mean of 25 sets, most without one); Creeping Peeper on enchantments' own cast rate, about
    # 0.08 of the casts, a turn later: 0.07
    freya = mu.mana_with_a_use(test_card("Freya Crescent"), LIMITED)
    peeper = mu.mana_with_a_use(test_card("Creeping Peeper"), LIMITED)
    assert 0.0692 < freya.yours < 0.0994
    assert 0.05 < peeper.yours < 0.09
    for board in (BRAWL, COMMANDER):
        got = mu.mana_with_a_use(test_card("Freya Crescent"), board)
        assert got.yours == 0
        assert mu.NO_COUNT in {word for word, _verb in got.left}


@pytest.mark.parametrize("name", ["Delighted Halfling", "Intrepid Stablemaster"])
def test_one_tap_makes_one_of_the_two(name):
    """The plain mana stands: the restricted one of the same tap adds nothing, though
    its own unit reads."""
    card = test_card(name)
    links = mu.mi.counted_links(card)
    plain, narrow = sorted(links, key=lambda link: link.restricted)
    alone = mu.link_used(plain, card, LIMITED)[0]
    assert mu.link_used(narrow, card, LIMITED)[0] > 0
    assert mu.mana_with_a_use(card, LIMITED).yours == pytest.approx(alone, abs=1e-6)


def test_a_restriction_no_spell_names_keeps_its_word():
    # invariant: by cost (Troyan) nothing is read
    got = mu.mana_with_a_use(test_card("Troyan, Gutsy Explorer"), LIMITED)
    assert got.yours == 0
    assert mu.NO_ROW in {word for word, _verb in got.left}


def test_one_of_several_types_lies_inside_noncreature():
    """The mix is what was measured; the pool file only splits each of its two columns: an
    instant or sorcery is 0.68 of the noncreature cards played."""
    duress = di.hit_share(("noncreature", "nonland"), LIMITED, 4)
    three = di.hit_share(("types:Artifact|Instant|Sorcery",), LIMITED, 4)
    two = di.hit_share(("types:Instant|Sorcery",), LIMITED, 4)
    assert 0.60 * duress < two < 0.76 * duress < three < duress
    assert di.hit_share(("types:Instant|Sorcery",), BRAWL, 4) is None


def test_a_card_chosen_among_types_is_lost():
    larcenist = di.cards_lost(test_card("Nimble Larcenist"), LIMITED)
    assert 0.3 < larcenist.theirs < 0.8
    assert di.cards_lost(test_card("Collective Brutality"), LIMITED).theirs > 0.2
    off = di.cards_lost(test_card("Nimble Larcenist"), BRAWL)
    assert off.theirs == 0
    assert di.UNREAD_FILTER in off.left


def test_a_union_with_creatures_reads_the_creature_column():
    # turn 4: 0.575 nonland x (0.648 creatures + 0.352 x 0.0045 planeswalkers) = 0.373;
    # with artifacts 0.575 x (0.648 + 0.352 x 0.149) = 0.403
    creature = di.hit_share(("creature",), LIMITED, 4)
    walker = di.hit_share(("types:Creature|Planeswalker",), LIMITED, 4)
    artifact = di.hit_share(("types:Artifact|Creature",), LIMITED, 4)
    assert creature < walker < 1.01 * creature
    assert 1.05 * creature < artifact < 1.12 * creature


def test_a_choice_with_no_narrowing_takes_any_card():
    # a three-drop's 0.838 casts x the shared 0.95 = 0.795; no played share is read
    taster = test_card("Taster of Wares")
    assert 0.76 < di.cards_lost(taster, LIMITED).theirs < 0.83
    assert 0.55 < di.cards_lost(taster, BRAWL).theirs < 0.70


def test_the_played_share_and_the_token_column_are_the_kinds_own():
    # 0.242 x 0.811 = 0.196: the noncreature artifacts' own share (0.776 with the
    # artifact creatures in); an enchantment token stands far below a nontoken one
    kinds, creatures = _removed("Natural State")
    assert 0.192 < kinds.artifact < 0.201
    assert 0.024 < creatures.artifact < 0.032
    snap = nc.permanents_removed(test_card("Aether Snap"), LIMITED).theirs.alternative
    assert 0.09 < snap.artifact < 0.13
    assert 0.008 < snap.enchantment < 0.025
