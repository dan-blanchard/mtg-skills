"""A printed paragraph's key (``_card_ir.unit_text``): the printed card, the replay
log's text and phase's description of one paragraph have one key, and every unit read
from a paragraph has that paragraph's. The log's spellings below are as Arena writes
them: ``{o2o(W/P)}`` for {2}{W/P}, CARDNAME for the card's name, markup in ``<>``."""

import pytest

from mtg_utils import testkit
from mtg_utils._card_ir import unit_text as ut
from mtg_utils._card_ir.trees import trees_for


def _keys(name, face=0):
    # phase holds a transforming card's back face first
    tree = trees_for(testkit.test_card(name))[face]
    return tree, [ut.unit_key(unit, tree) for unit in tree.units]


def _line(tree, begins):
    """The printed paragraph of ``tree`` that begins so."""
    return next(p for p in ut._paragraphs(tree.oracle) if p.startswith(begins))


def test_the_logs_symbols_are_the_cards():
    """Order of the Mirror's {3}{W/P}: the log writes ``{o3o(W/P)}``."""
    tree, keys = _keys("Order of the Mirror // Order of the Alabaster Host", face=1)
    logged = "{o3o(W/P)}: Transform CARDNAME. Activate only as a sorcery."
    assert ut.paragraph_key(logged, tree.name) in keys


@pytest.mark.parametrize(
    ("said", "printed"),
    [
        ("{oTK}{oTK}: Draw a card.", "{TK}{TK}: Draw a card."),
        ("{oEoEoE}: Draw a card.", "{E}{E}{E}: Draw a card."),
        ("{oXo2oG}: Draw a card.", "{X}{2}{G}: Draw a card."),
        ("CARDNAME gets <nobr>+1/+1</nobr>.", "This creature gets +1/+1."),
        ("CARDNAME gets -1/-1.", "This creature gets \u22121/\u22121."),
        ("CARDNAME can't block.", "Loran can\u2019t block."),
        ("Raid \u2014 Draw a card.", "RAID \u2013 Draw a card. (Not twice.)"),
        ("Draw a card.", "III \u2014 Draw a card."),
        ("Draw a card.", "[\u22122]: Draw a card."),
    ],
)
def test_two_spellings_of_one_paragraph_have_one_key(said, printed):
    name = "Loran of the Third Path"
    assert ut.paragraph_key(said, name) == ut.paragraph_key(printed, name) != ""


def test_other_words_have_another_key():
    name = "Loran of the Third Path"
    one = ut.paragraph_key("{1}{W}: Draw a card.", name)
    others = ("{1}{B}: Draw a card.", "{1}{W}: Draw two cards.", "{2}{W}: Draw a card.")
    assert len({one, *(ut.paragraph_key(said, name) for said in others)}) == 4
    assert ut.paragraph_key("(Reminder text alone.)", name) == ""


def test_two_events_of_one_paragraph_share_its_key():
    """Carrot Cake: "When this artifact enters and when you sacrifice it, ..." is two
    units; Sanguine Evangelist: "When this creature enters or dies, ..."."""
    for name, begins in (
        ("Carrot Cake", "When this artifact enters and"),
        ("Sanguine Evangelist", "When this creature enters or"),
    ):
        tree, keys = _keys(name)
        assert keys.count(ut.paragraph_key(_line(tree, begins), tree.name)) == 2, name
        assert len(set(keys)) == len(keys) - 1


def test_a_chapter_is_its_printed_line():
    """The Phasing of Zhalfir: chapters I and II are one paragraph, III another; the
    keyword's own unit (read ahead) is the first line."""
    tree, keys = _keys("The Phasing of Zhalfir")
    first, second, third, ahead = keys
    assert first == second == ut.paragraph_key(_line(tree, "I, II"), tree.name)
    assert third == ut.paragraph_key(_line(tree, "III"), tree.name)
    assert ahead == ut.paragraph_key("Read ahead", tree.name)


def test_a_keywords_unit_is_the_keywords_line():
    """phase says nothing of cycling (Krosan Tusker) or plot (Brimstone Roundup), and
    the rule's words of battle cry (Sanguine Evangelist)."""
    for name, keyword, at in (
        ("Krosan Tusker", "Cycling {2}{G}", 0),
        ("Brimstone Roundup", "Plot {2}{R}", 0),
        ("Sanguine Evangelist", "Battle cry", 2),
    ):
        tree, keys = _keys(name)
        assert keys[at] == ut.paragraph_key(keyword, tree.name), name


def test_the_two_sides_of_a_siege_are_two_paragraphs():
    """Barrensteppe Siege: each side is an ability of its own, never a line of the
    choice above it; a choice's options stay with it (Doomskar Warrior has none)."""
    tree, keys = _keys("Barrensteppe Siege")
    assert len(ut._paragraphs(tree.oracle)) == 3
    assert "" not in keys
    assert len(set(keys)) == 3


def test_a_unit_of_two_paragraphs_has_no_key():
    """Quicken's one unit is its whole text, two paragraphs."""
    _tree, keys = _keys("Quicken")
    assert keys == [""]
