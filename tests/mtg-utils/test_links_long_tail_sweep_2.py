"""The long tail's second sweep: small classes of line, each learned, counted on
another line, or a zero answer, on real cards (ADR-0070's amendment "the long tail,
second sweep")."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import counter_impact as cn
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import learned
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.impact import BRAWL, LIMITED


def _classed(name: str) -> list[ac.Ability]:
    return ac.classify(fm.card_row(testkit.test_card(name), LIMITED))


@pytest.mark.parametrize(
    ("name", "kind", "low", "high"),
    [
        # turns out: the static holds while its card stays
        ("Tetsuko Umezawa, Fugitive", "static:CantBeBlocked", 2.3, 3.2),
        # under a condition: times the board's one condition value
        ("Security Bypass", "static:CantBeBlocked", 1.8, 2.5),
        # once a copy at most: below the copies seen that are cast and die
        ("Brokers Veteran", "PutCounter/shield", 0.3, 0.7),
        # the same casts, where a creature of theirs has a counter: about .3 of them
        ("Heartless Act", "RemoveCounter/theirs", 0.15, 0.35),
        ("Pugnacious Hammerskull", "PutCounter/stun", 0.4, 0.8),
        # each creature of yours that hits a player: 1.10 on its later turns out
        ("Kaito, Cunning Infiltrator", "PutCounter/loyalty", 1.0, 1.2),
        ("Host of the Hereafter", "MoveCounters", 0.3, 0.9),
        # the turns it can tap: not the one it arrives on (CR 302.6)
        ("Omen Hawker", "narrow-mana", 2.2, 2.9),
        ("Overgrown Zealot", "narrow-mana", 1.6, 2.3),
        ("Fire Nation Cadets", "N9", 0.6, 0.9),
    ],
)
def test_a_line_no_number_holds_is_learned(
    name: str, kind: str, low: float, high: float
) -> None:
    lines = [
        ln
        for ln in learned.learned_lines(testkit.test_card(name), LIMITED)
        if ln.kind == kind
    ]
    assert len(lines) == 1
    assert low < lines[0].amount < high
    assert lines[0].group == ac.LEARNED[kind].group
    # Kaito's "can't be blocked" is silent (ADR-0070's "silent clauses"), no fault here
    heard = [ac.replace(a, silent=()) for a in _classed(name)]
    assert ac.card_class(heard) == "covered"


def test_a_pump_before_its_own_spells_fight_reads_its_attack() -> None:
    """A pump that raises power has the figure of its attack (row W1.bite: Savage
    Punch's, with a creature of power 4, .32 to .49 of KTK's turns); one of toughness alone deals nobody more (CR
    510.1a) and keeps its zero."""
    numbers = [a.number for a in _classed("Savage Punch") if not a.sub.startswith("Z")]
    assert [0.1 < n < 0.114 for n in numbers].count(True) == 1
    assert not [a for a in _classed("Savage Punch") if a.sub.startswith(ac.ZERO)]
    toughness = tr.tricks(testkit.test_card("Chelonian Tackle"), LIMITED)
    assert (toughness.damage, toughness.words) == (0, (tr.FIGHTS,))


def test_an_equip_whose_static_is_learned_is_carried_by_it() -> None:
    keys = {a.key for a in _classed("Thieves' Tools")}
    assert {ac.ATTACH_CARRIED, "static:CantBeBlocked"} <= keys


@pytest.mark.parametrize("name", ["Flashfreeze", "Gainsay"])
def test_a_counter_that_names_a_colour_is_unsized_with_its_word(name: str) -> None:
    """No row counts one colour's casts: the card keeps its word, and no error."""
    got = cn.spells_stopped(testkit.test_card(name), LIMITED)
    parts = (got.measured, got.inferred, got.stated)
    assert not any(p.value for p in parts)
    assert any(p.why for p in parts)
    assert ac.card_class(_classed(name)) != "covered"


# invariant: these lines are no learned line on the base either; the new names must
# not take them in
@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("Clash of the Eikons", "RemoveCounter/theirs"),  # a Saga of yours
        ("Waterlogged Hulk // Watertight Gondola", "static:CantBeBlocked"),  # its own
    ],
)
def test_what_the_sweep_leaves_to_others(name: str, kind: str) -> None:
    assert kind not in {k for a in _classed(name) for k in a.kinds}


def test_a_bestowed_line_is_worth_no_more_than_the_creature() -> None:
    """Its "enchanted creature ... can't be blocked" holds only bestowed (CR 702.103b)."""
    lines = {a.unit: a for a in _classed("Flitterstep Eidolon") if a.unit >= 0}
    assert lines[1].sub == lines[2].sub == f"{ac.ZERO}: {bi.BESTOWED_NO_MORE}"


# invariant: a mode's pump is its own option; a narrowed wait is read by its effect, at
# the deaths of that kind the board counts (G4, G5)
def test_a_modal_pump_stays_as_it_was_and_a_narrowed_wait_is_read() -> None:
    assert not any(tr.FIGHTS in a.sub for a in _classed("Epic Fight"))
    assert not any(a.cls == ac.B for a in _classed("Éomer, Marshal of Rohan"))


# invariant: on a board whose decks nobody counted by kind, the line stays open (G520)
def test_mana_for_one_kind_of_spell_is_priced_on_limited_and_open_on_brawl() -> None:
    card = testkit.test_card("Delighted Halfling")
    family = next(f for f in fm.FAMILIES if f.name == "mana")
    whys = {
        board.name: {row["why"] for _link, row in fm.link_rows(family, card, board)}
        for board in (LIMITED, BRAWL)
    }
    assert mu.NO_COUNT in whys[BRAWL.name]
    assert mu.NO_COUNT not in whys[LIMITED.name]
    assert mu.NO_COUNT in {w for w, _v in mu.mana_with_a_use(card, BRAWL).left}
    assert mu.NO_COUNT not in ac.NO_VALUE_LINKS
