"""The ``removal`` preset's toughness arm (ADR-0070, "the removal preset's toughness
arm reads its view"): a link of ``links.labels.shrinks`` that removes a target
(``labels.removes_a_target``), on real cards (``mtg_utils.testkit``). The count
with no measured board reads targeted removal only (the owner's decision of
2026-12-14), so a mass shrink, flanking and a power-only shrink are not counted
by the arm; nor, by the owner's ruling of 2026-12-14 ("Leave them out"), a switch
of power and toughness or a buff at a toughness cost."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils.theme_presets import _toughness_debuff_concept


def _arm(name: str) -> bool:
    testkit.test_card_ir(name)  # seeds the crosswalk trees memo
    return _toughness_debuff_concept(testkit.test_card(name))


@pytest.mark.parametrize(
    "name",
    [
        # "Target creature gets -2/-2 until end of turn." (CR 704.5f)
        "Disfigure",
        # "Target creature gets -3/-3 until end of turn."
        "Last Gasp",
        # "Target creature and all other creatures with the same name as that
        # creature get -3/-3 until end of turn."
        "Bile Blight",
        # "Target creature gets +4/-4 until end of turn.": an effect, not a
        # static, so no buff at a toughness cost (the hand walk counted it)
        "Auger Spree",
    ],
)
def test_a_targeted_shrink_is_in(name):
    assert _arm(name)


def test_a_shrink_granted_by_a_static_that_raises_no_power_is_in():
    # "Enchant creature / Enchanted creature has '{B}, {T}: Put a -1/-1 counter
    # on target creature.'": a granted shrink, but no buff
    assert _arm("Sadistic Obsession")


def test_an_auras_static_shrink_is_in():
    # "Enchant creature / Enchanted creature gets -2/-2." (CR 115.1b: the Aura
    # spell targets the creature it enchants)
    assert _arm("Dead Weight")


@pytest.mark.parametrize(
    "name",
    [
        # "Switch target creature's power and toughness until end of turn." (CR
        # 613.4d): it kills only a creature with no power
        "Twisted Image",
        # "At the beginning of combat on your turn, switch the power and
        # toughness of each of any number of target creatures until end of turn."
        "Inversion Behemoth",
    ],
)
def test_a_switch_is_out(name):
    assert not _arm(name)


@pytest.mark.parametrize(
    "name",
    [
        # "Enchanted creature gets +1/-1 and attacks each combat if able."
        "Guise of Fire",
        # "Enchanted creature gets +2/-2."
        "Immolation",
        # "Enchanted creature gets +3/-3."
        "Boon of Emrakul",
        # "Enchanted creature gets +3/+3 and has 'At the beginning of your
        # upkeep, put a -1/-1 counter on this creature.'": the shrink is an
        # ability the power-raising static grants
        "Consuming Fervor",
    ],
)
def test_a_buff_at_a_toughness_cost_is_out(name):
    assert not _arm(name)


@pytest.mark.parametrize(
    "name",
    [
        # "Put X -1/-1 counters on each creature." — untargeted (CR 115.10a);
        # the preset holds it by ``mass_removal``
        "Black Sun's Zenith",
        # "Creatures your opponents control get -2/-2." — a static of the card's
        # own over a whole board
        "Elesh Norn, Grand Cenobite",
    ],
)
def test_a_mass_shrink_is_out(name):
    assert not _arm(name)


def test_flanking_is_out():
    # Flanking (CR 702.25a): "the blocking creature gets -1/-1": tied to combat
    # and no target
    assert not _arm("Benalish Cavalry")


@pytest.mark.parametrize(
    "name",
    [
        # "Enchanted creature gets -1/-0."
        "Animate Dead",
        # "Enchanted creature gets -13/-0."
        "Chant of the Skifsang",
    ],
)
def test_a_power_only_shrink_is_out(name):
    assert not _arm(name)


# ── Four targeted shrinks the links could not read (ADR-0070's amendment "four
# targeted shrinks get their links") ─────────────────────────────────────────


def _target_shrinks(name: str) -> list:
    """The card's shrink links (``labels.shrinks``, the key view the arm
    reads) that remove a target
    (``labels.removes_a_target``), face by face."""
    from mtg_utils._analysis.links.labels import key_view_links, removes_a_target
    from mtg_utils._card_ir.trees import trees_for

    card = testkit.test_card(name)
    return [
        link
        for tree in trees_for(card, bulk=card)
        for link in key_view_links(tree, "toughness_debuff")
        if removes_a_target(tree, link)
    ]


@pytest.mark.parametrize(
    ("name", "verb", "targeted"),
    [
        # "... then up to one target creature gets -1/-1 until end of turn for
        # each Zombie that player controls." (phase typed the pump on a player)
        ("Dark Salvation", "Pump", True),
        # "Target creature gets -X/-X until end of turn, where X is the
        # toughness of the card returned this way." (phase parked the pump)
        ("Foul Renewal", "Pump", True),
        # "Enchant creature / Enchanted creature gets -X/-X, where X is the
        # number of creature cards in its controller's graveyard." (phase's
        # static parser failed on the line; CR 115.1b: the Aura spell targets)
        ("Death's Approach", "AddToughness", False),
        # "Choose target creature. Roll X six-sided dice. For each even result,
        # put two -1/-1 counters on that creature. ..." (phase parked the
        # counters; the coordinator's G141: a count of no fixed size)
        ("Attempted Murder", "PutCounter", True),
    ],
)
def test_a_targeted_shrink_the_links_could_not_read_is_in(name, verb, targeted):
    (link,) = _target_shrinks(name)
    assert link.route == "shrink"
    assert link.verb == verb
    assert link.reach == "one"
    assert link.targeted is targeted
    # the amount is counted or bound by an X: no fixed size (the number reads
    # a kill of no fixed size, ``Board.unsized``)
    assert link.amount is None
    assert _arm(name)


def test_a_power_only_static_by_an_x_gains_no_shrink():
    # "Enchanted creature gets -X/-0, where X is the number of cards in its
    # controller's graveyard.": the same parked line, no toughness lowered
    assert not _target_shrinks("Disturbing Conversion")
    assert not _arm("Disturbing Conversion")
