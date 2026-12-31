"""Every link a quick-pass row reads through ``quick_pass.admits`` carries its
condition's facts (ADR-0070's amendment "the quick pass: every lifted link carries
its condition"): the signature ``condition`` (``terms.condition_leaf``) and the typed
reads ``condition_reads`` (``reads.condition_reads``), set where the link is built by
the shared ``boosts._condition`` / ``boosts._condition_reads``, so the table's OUT
kinds reach the mana, countering and leave families' links as they reach the boosts'.
No number's formula changes: ``admits`` applies the ``out`` block by itself."""

import dataclasses

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.boosts import BoostLink
from mtg_utils._analysis.links.cost_changes import CostLink
from mtg_utils._analysis.links.countering import (
    CounteringLink,
    card_countering_links,
)
from mtg_utils._analysis.links.deaths import DeathLink, card_leave_links
from mtg_utils._analysis.links.effect_events import EffectEventLink
from mtg_utils._analysis.links.impact import BOARDS, LIMITED
from mtg_utils._analysis.links.mana import ManaLink, card_mana_links
from mtg_utils._analysis.links.noncreature_impact import permanents_removed
from mtg_utils._analysis.links.protection import ProtectionLink
from mtg_utils._card_ir.crosswalk.reads import (
    COND_CREATURE_TYPE,
    COND_OPPONENT,
    COND_THRESHOLD,
)

#: Each family a row of ``data/quick_pass.json`` names, and the link class its
#: number hands ``quick_pass.row_for`` (so ``admits``); ``None`` where the number
#: finds its row with no link: the arrivals' rows (Q4) by word alone
#: (``arrivals_impact.quick_reading``), the made bodies' (A5) by id. A row of a
#: new family fails the first test until its class is named here.
ROW_CLASSES: dict[str, type | None] = {
    "boost": BoostLink,
    "protection": ProtectionLink,
    "mana": ManaLink,
    "countering": CounteringLink,
    "cost": CostLink,
    "leave": DeathLink,
    "enters": None,
    "made body": None,
    "token body": None,
    "presence": None,
    "locks": None,
    "taken": None,
    # rows its own number reads (CG.1, CM.1), handed to no `admits`
    "draw": None,
    "mill": None,
    # a counted amount: a factor of 1 on the life link's own reading, no ``admits``
    "life": None,
    "ambush": None,
    # a creature of yours tapped as a price: read by its facts, by id
    "taps": None,
    # packet p3-bodies: a copy's own lines, a count of the card's own copies and a wait
    # for the turn a card may be cast on read no link's condition
    "second cast": None,
    "bodies": None,
    "every family": None,
    "every": None,
}
#: The facts ``quick_pass._out_kinds`` reads.
FACTS = frozenset({"condition", "condition_reads"})


def _fields(cls: type) -> set[str]:
    return {f.name for f in dataclasses.fields(cls)}


# invariant: every class a row hands to admits has the condition fields; the class
# table grows with each batch's rows
# invariant: a row's condition is read off the class the number hands it
def test_every_class_a_row_hands_to_admits_carries_its_condition():
    families = {str(row["family"]) for row in qp.table()["rows"]}
    assert families <= set(ROW_CLASSES)
    for family, cls in ROW_CLASSES.items():
        if cls is not None:
            assert _fields(cls) >= FACTS, family
    # the generic events family calls ``admits`` itself (no row)
    assert _fields(EffectEventLink) >= FACTS


def _conditional_mana(name: str) -> ManaLink:
    (link,) = [lk for lk in card_mana_links(testkit.test_card(name)) if lk.conditional]
    return link


@pytest.mark.parametrize("board", ["limited", "brawl", "commander"])
@pytest.mark.parametrize("name", ["Famished Foragers", "Flamecache Gecko"])
def test_an_opponents_life_lost_is_counted_by_turn_never_the_flat_value(name, board):
    """ "When this creature enters, if an opponent lost life this turn, add ...": an
    opponent's state (G313.2), so the one condition value has no say; row WW.5 reads
    the mana at the counted chance, by turn, that an opponent lost life."""
    link = _conditional_mana(name)
    assert (COND_OPPONENT, 0) in link.condition_reads
    assert "LifeLost" in qp.condition_tags(link)
    assert not qp.admits(link)
    card = testkit.test_card(name)
    got, word = mu.link_used(link, card, BOARDS[board])
    always, _word = mu.link_used(
        dataclasses.replace(link, asks=None, conditional=False), card, BOARDS[board]
    )
    assert word == ""
    # an opponent has lost life on a third to three fifths of the turns it comes down
    assert 0.25 < got / always < 0.62
    assert mu.mana_with_a_use(card, BOARDS[board]).status == qp.QUICK


def test_a_counted_condition_is_read_with_its_ritual():
    """Dark Petition's spell mastery (two or more instant and sorcery cards in your
    graveyard): the counted share of its casts that find them (.43) of the three mana
    beside its search, whose five pay for the search too (.74 of three used): .32."""
    link = _conditional_mana("Dark Petition")
    assert link.condition_reads == ((COND_THRESHOLD, 2),)
    assert qp.admits(link)
    card = testkit.test_card("Dark Petition")
    notes: list[str] = []
    # the registry's per-link value (the card's entry floors a ritual's net at 0)
    value = sum(
        mu.link_used(lk, card, BOARDS["limited"], notes.append)[0]
        for lk in mi.counted_links(card)
    )
    assert 0.29 < value < 0.35


def test_a_counters_creature_type_is_out():
    """Dazzling Denial's "if you control a Bird, counter that spell unless its
    controller pays {4} instead": a count of a creature subtype (G291.6) the link now carries,
    so ``admits`` keeps it out of any row."""
    card = testkit.test_card("Dazzling Denial")
    links = [lk for lk in card_countering_links(card) if lk.conditional]
    assert links
    assert all("ObjectCount" in qp.condition_tags(lk) for lk in links)
    assert all((COND_CREATURE_TYPE, 0) in lk.condition_reads for lk in links)
    assert not any(qp.admits(lk) for lk in links)


def test_a_leave_links_creature_type_is_out():
    """Thopter Assembly's "if you control no Thopters other than this creature,
    return it to its owner's hand": a creature subtype (G291.6) its leave links
    now carry, so ``admits`` keeps them out of row Q5.5."""
    card = testkit.test_card("Thopter Assembly")
    links = [
        lk
        for share in ("another", "you")
        for lk in card_leave_links(card, share)
        if lk.conditional
    ]
    assert links
    assert all("ObjectCount" in qp.condition_tags(lk) for lk in links)
    assert all((COND_CREATURE_TYPE, 0) in lk.condition_reads for lk in links)
    assert not any(qp.admits(lk) for lk in links)


def test_a_search_takes_the_deciding_puts_condition():
    """Embermouth Sentinel's search: "If you control a Dragon, put that card onto
    the battlefield tapped instead" decides where its land goes, so its link takes
    that put's condition, with what it is (``mana._DECIDED``)."""
    link = _conditional_mana("Embermouth Sentinel")
    assert "ObjectCount" in qp.condition_tags(link)
    assert (COND_CREATURE_TYPE, 0) in link.condition_reads
    assert not qp.admits(link)


#: Each inside a two-sided 1% range. They come whether wanted or not, so at the share of
#: any three extra mana of that turn (.48 to .41 of each on turns 4 to 7), no ritual's:
#: 1.389 and 1.475 before.
_IF_CAST_LIMITED = {
    "Iridescent Tiger": 0.855044,
    "Coal Stoker": 0.912892,
}  # from the code


@pytest.mark.parametrize("name", ["Iridescent Tiger", "Coal Stoker"])
# invariant: the kind's hand figure, on the board without a card's own counts
def test_an_if_you_cast_it_link_is_unconditional_and_keeps_its_figure(name):
    """ "When this creature enters, if you cast it, add ...": the cast meets its own
    condition, so the link is unconditional and carries no facts (an empty
    ``condition``, no ``condition_reads``): ``admits`` takes it and row Q5.4 reads
    its one-shot mana. Facts set on an unconditional link too would turn it OUT."""
    card = testkit.test_card(name)
    (link,) = card_mana_links(card)
    assert not link.conditional
    assert link.condition == ""
    assert link.condition_reads == ()
    assert qp.admits(link)
    got = mu.mana_with_a_use(card, LIMITED)  # no count of its own uses
    assert got.status == qp.QUICK
    want = _IF_CAST_LIMITED[name]
    assert want * 0.99 < got.yours < want * 1.01


def test_an_if_you_cast_it_leave_link_keeps_its_sweep():
    """Furnace Dragon's "if you cast it, exile all artifacts": the same, for the
    leave family's link, read by the sweep on Brawl (row Q5.5): the head's own
    0.12765 of an opposing artifact a seen copy."""
    card = testkit.test_card("Furnace Dragon")
    for share in ("another", "you"):
        (link,) = card_leave_links(card, share)
        assert not link.conditional
        assert link.condition == ""
        assert link.condition_reads == ()
        assert qp.admits(link)
    got = permanents_removed(card, BOARDS["brawl"]).theirs
    assert got.status == qp.QUICK
    assert 0.12765 * 0.99 < got.kinds.artifact < 0.12765 * 1.01
