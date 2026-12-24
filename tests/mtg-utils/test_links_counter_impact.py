"""The counterspell number (ADR-0070's amendment "the counterspell number: its
inputs and the limited read"; the design ``drafts/design-counter-and-arrivals-numbers.md``
PART A, slice C1): the opposing spells a card stops over a game, per seen copy,
in three parts never added. Real cards only (``mtg_utils.testkit``); every value
through the public ``spells_stopped`` on the real boards, inside a two-sided
range around a value computed by hand from the inputs file alone
(``~/mtg/tuner-work/cause-graph/impact/counter-number-c1/hand.py``,
``hand-values.txt``: the card's curve summed over own turns 1..21 times its
group's per-cast stop shares)."""

from __future__ import annotations

import ast
import dataclasses
import inspect
import pathlib

import pytest

from mtg_utils._analysis.links import counter_impact
from mtg_utils._analysis.links.counter_impact import (
    ABILITIES,
    CARRIED,
    LATER,
    MEASURED_OWN,
    NARROWED_ARMS,
    NO_VALUE,
    PROTECTION,
    cell_supported,
    counter_group,
    counters_creature_spells,
    link_parts,
    spells_stopped,
)
from mtg_utils._analysis.links.countering import card_countering_links
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils.testkit import test_card

_TOL = 1e-5


# ── the hand values ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "group", "curve", "status", "measured", "inferred"),
    [
        # "Counter target spell." {U}{U}: its own curve (15,375 seen copies)
        ("Counterspell", "HARD", "own", MEASURED_OWN, 0.460885, 0.146789),
        # "Counter target creature spell." {1}{U}: its own curve
        ("Essence Scatter", "NARROWED", "own", MEASURED_OWN, 0.657901, 0.028956),
        # "Counter target spell unless its controller pays {3}." {1}{U}: not
        # measured; SOFT mv 2's cell is supported (17 cards, 12.5 effective)
        ("Mana Leak", "SOFT", "cell", CARRIED, 0.492050, 0.099987),
        # "Choose one — • Counter target sorcery spell. …" {U}{B}: not
        # measured; MODAL mv 2's cell is supported (6 cards, 3.2 effective)
        ("Dimir Charm", "MODAL", "cell", CARRIED, 0.282757, 0.128998),
        # "Flash … When you cast this spell, counter target spell an opponent
        # controls unless they pay {1}.": its own curve, PERMANENT's shares
        ("Hope-Ender Coatl", "PERMANENT", "own", MEASURED_OWN, 0.299202, 0.049147),
        # "Counter target spell." with an alternative cost: under the own floor
        # (965 seen copies), HARD mv 5's cell unsupported: the group's pooled
        ("Force of Will", "HARD", "pooled", CARRIED, 0.424226, 0.152280),
    ],
)
def test_the_limited_read_by_hand(name, group, curve, status, measured, inferred):
    got = spells_stopped(test_card(name), LIMITED)
    assert got.group == group
    assert got.curve == curve
    assert measured - _TOL < got.measured.value < measured + _TOL
    assert inferred - _TOL < got.inferred.value < inferred + _TOL
    assert got.measured.status == status
    assert got.stated.value == 0
    assert got.whose == "theirs"
    assert got.worth == got.measured.value


def test_the_parts_are_never_added():
    got = spells_stopped(test_card("Counterspell"), LIMITED)
    fields = {f.name for f in dataclasses.fields(got)}
    assert {"measured", "inferred", "stated"} <= fields
    assert "total" not in fields


# ── what reads no value, with its word ─────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "word"),
    [
        # "Ward {2}" (CR 702.21a): protection
        ("Tolarian Terror", PROTECTION),
        # "Whenever Frost Titan becomes the target of a spell or ability an
        # opponent controls, counter that spell or ability unless its
        # controller pays {2}.": protection
        ("Frost Titan", PROTECTION),
        # "Whenever you cast a spell, counter it unless you sacrifice a
        # permanent.": its own spell
        ("Blood Funnel", NO_VALUE),
        # "Counter target activated or triggered ability.": C3
        ("Stifle", ABILITIES),
        # (Remand, a counter that returns the spell, is read by the quick pass's
        # row Q5.2 since batch Q5: test_links_quick_pass_counters.py)
        # "Whenever an opponent casts a spell, if no mana was spent to cast it,
        # counter that spell.": a repeating trigger, C3
        # turned face up at its own cost (Boromir reads the counted free casts, R2K.G5c.k1)
        ("Kheru Spellsnatcher", LATER),
    ],
)
def test_a_link_this_slice_does_not_size_reads_nothing_with_its_word(name, word):
    got = spells_stopped(test_card(name), LIMITED)
    assert got.measured.value == got.inferred.value == got.stated.value == 0
    assert word in got.stated.why
    assert {w for w, _verb in got.left} == {word}


# ── NARROWED: only its creature counters are the measured population ──────────


@pytest.mark.parametrize(
    ("name", "curve", "measured"),
    [
        # "Counter target creature spell.": its own curve
        ("Essence Scatter", "own", 0.657901),
    ],
)
def test_a_creature_counter_reads_the_narrowed_group(name, curve, measured):
    got = spells_stopped(test_card(name), LIMITED)
    assert got.curve == curve
    assert measured - _TOL < got.measured.value < measured + _TOL
    assert all(
        counters_creature_spells(link)
        for link in card_countering_links(test_card(name))
    )


@pytest.mark.parametrize(
    "name",
    [
        # a legendary spell: no creature arm, and no row in the cast-rate file
        # for the quick pass's share (Dispel, Negate and Disdainful Stroke are
        # read by the quick pass's row Q5.1 since batch Q5)
        "Tale's End",
    ],
)
def test_a_narrowed_counter_of_no_creature_spell_waits_on_c4(name):
    """The review of C1, D: the NARROWED group's stop share is its creature
    counters'; a counter whose arms admit no creature spell reads nothing,
    own curve or not, unless the quick pass reads its kind (batch Q5)."""
    got = spells_stopped(test_card(name), LIMITED)
    assert got.group == "NARROWED"
    assert got.measured.value == got.inferred.value == 0
    assert got.stated.why == (NARROWED_ARMS,)


# ── the review's surviving mutations, pinned ──────────────────────────────────


@pytest.mark.parametrize(
    ("cards", "effective", "seen", "supported"),
    [
        (3, 2.0, 20_000, True),
        # two cards evenly split: 2.0 effective cards and copies enough, but
        # fewer than three cards (no real cell has this shape: the review's M2)
        (2, 2.0, 50_000, False),
        (3, 1.9, 50_000, False),
        (5, 4.0, 19_999, False),
    ],
)
def test_the_cell_support_rule_on_a_synthetic_cell(cards, effective, seen, supported):
    """Machinery only: ``meta.cell_support``'s three thresholds, each one
    deciding a cell on its own."""
    cell = {"cards": cards, "effective_cards": effective, "seen_copies": seen}
    assert cell_supported(cell) is supported


def test_a_permanents_cast_trigger_without_flash_reads_nothing():
    """ "When an opponent casts a spell, sacrifice this enchantment and counter
    that spell.": a cast trigger, once (it sacrifices the card), but on a
    permanent with no flash, so not the run's measured PERMANENT delivery (the
    review's M3): used after its permanent's cast."""
    card = test_card("Lunar Force")
    (link,) = card_countering_links(card)
    assert link.delivery == "triggered:cast_spell"
    assert not link.repeatable
    assert not link.flash
    got = spells_stopped(card, LIMITED)
    assert got.group == "PERMANENT"
    assert got.measured.value == got.inferred.value == 0
    assert got.stated.why == (LATER,)


# ── the group (the run's roll-up, a card's) ────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "group"),
    [
        ("Counterspell", "HARD"),
        ("Essence Scatter", "NARROWED"),
        ("Negate", "NARROWED"),
        ("Mana Leak", "SOFT"),
        ("Cryptic Command", "MODAL"),
        ("Hope-Ender Coatl", "PERMANENT"),
        # an enters trigger with a mode: PERMANENT comes before MODAL
        ("Ertai Resurrected", "PERMANENT"),
        ("Remand", "RETURNING"),
        ("Frost Titan", "OTHER"),
        ("Stifle", "OTHER"),
    ],
)
def test_a_cards_group(name, group):
    assert counter_group(test_card(name)) == group


# ── the chance: no delivered share; an "unless" is no condition ────────────────


def test_an_unless_of_the_countered_spells_controller_is_no_condition():
    """Mana Leak's link says another player decides (CR 118.12a); the SOFT
    shares hold the payments made, so no condition value on top."""
    card = test_card("Mana Leak")
    (link,) = card_countering_links(card)
    assert link.opponent_decides
    assert link.unless_cost == "Mana"
    got = spells_stopped(card, LIMITED)
    assert got.measured.status == CARRIED
    assert "the one condition value" not in got.measured.why


def test_a_condition_reads_the_one_condition_value_and_a_cast_elsewhere_none():
    """Mechanics only: Absorb (not measured; HARD mv 3's cell, carried) with its
    link turned conditional, or cast elsewhere."""
    card = test_card("Absorb")
    (link,) = card_countering_links(card)
    curve = counter_impact.curve_of(card, "HARD", 3)
    assert curve.kind == "cell"
    plain, _ = link_parts(link, curve, "HARD", LIMITED)
    held, _ = link_parts(
        dataclasses.replace(link, conditional=True), curve, "HARD", LIMITED
    )
    gone, _ = link_parts(
        dataclasses.replace(link, cast_elsewhere=True), curve, "HARD", LIMITED
    )
    assert held.value == pytest.approx(plain.value * LIMITED.conditional)
    assert held.status == CARRIED
    assert gone.value == 0


def test_a_conditional_counter_on_its_own_curve_takes_no_condition_value():
    """The review of C1, G: "Counter target spell unless its controller pays
    {2}. If a Dragon was beheld, counter that spell unless its controller pays
    {4} instead." The "instead" link is conditional;
    on the card's own curve its casts already hold how often the condition
    held, so it reads its curve times the share, no 0.70 (0.483905 by hand)."""
    card = test_card("Dispelling Exhale")
    links = [link for link in card_countering_links(card) if link.conditional]
    assert links
    curve = counter_impact.curve_of(card, "SOFT", 2)
    assert curve.kind == "own"
    for link in links:
        measured, _ = link_parts(link, curve, "SOFT", LIMITED)
        assert 0.483905 - _TOL < measured.value < 0.483905 + _TOL
        assert "the one condition value" not in measured.why


def test_a_conditional_counter_on_the_pool_takes_the_condition_value():
    """ "Choose one — • Counter target spell if it's blue. …": a conditional
    counter mode, not measured, on MODAL's pooled curve: the pool's
    opponent-turn casts 0.539380 x 0.554307 x the one condition value 0.70 =
    0.209288 by hand."""
    got = spells_stopped(test_card("Pyroblast"), LIMITED)
    assert got.curve == "pooled"
    assert 0.209288 - _TOL < got.measured.value < 0.209288 + _TOL
    assert "the one condition value" in got.measured.why


# ── the code holds no number of its own, and nothing reads the number ─────────


def test_the_code_holds_no_input_number_of_its_own():
    tree = ast.parse(inspect.getsource(counter_impact))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


def test_nothing_reads_the_number():
    """Read by nothing on the swap loop's path: the families registry reads it for
    the proof kit's coverage rows and the value readout (``deck-tune --values``)."""
    root = pathlib.Path(inspect.getfile(counter_impact)).parents[2]
    readers = sorted(
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if path.name != "counter_impact.py"
        and (
            "counter_impact" in (text := path.read_text(encoding="utf-8"))
            or "counter_input" in text
        )
    )
    # what a payment buys: a counter held in play stops as often as it is given up
    # (``paid``: the readout's loss, never the swap loop's); the
    # coverage classes read this module's WORDS, never a figure (the quick pass's Q0);
    # what the countered spell's controller does beside ("manifests dread"): as often as
    # a spell is countered (``share_that_counters``; the Treasures it gives that player,
    # ``mana_use.used_by_them``); a token that holds a counter is a body no longer once
    # it is given up for it (``token_given_up``)
    assert readers == [
        "_analysis/links/ability_classes.py",
        "_analysis/links/draw_impact.py",
        "_analysis/links/families.py",
        "_analysis/links/impact.py",
        "_analysis/links/made_body_impact.py",
        "_analysis/links/mana_use.py",
        "_analysis/links/mill_impact.py",
        "_analysis/links/paid.py",
        "_analysis/links/token_body_impact.py",
    ]
