"""The count of noncreature removals (ADR-0070's amendment "the count of
noncreature removals"; the design ``drafts/design-removal-leftovers-and-tapped-lands.md``
PART A, slice A1): the opposing artifacts, enchantments, planeswalkers, battles
and lands a card removes over a game, per seen copy, in events by kind. Real
cards only (``mtg_utils.testkit``); every value through the public
``permanents_removed`` on the real boards, inside a two-sided range around a
value computed by hand from the data files alone
(``~/mtg/tuner-work/cause-graph/impact/noncreature-removal/hand_values.py``,
``hand_values.txt``: each one-shot's arrival row, ``data/arrival.json``, summed
over own turns 1..20 (the boards' reach) times the supply's share or mean at the start of that turn,
``data/noncreature_supply.json``)."""

from __future__ import annotations

import ast
import importlib.util
import inspect
import pathlib
import sys

import pytest

from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import noncreature_impact
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.noncreature_impact import (
    ARM_DROPPED,
    LAND_WORTH,
    LOYALTY,
    NO_BATTLE,
    SPLIT,
    SWEEP_UNSIZED,
    TIMED_FLOOR,
    UNREAD,
    Admitted,
    counted_links,
    one_board,
    permanents_removed,
)
from mtg_utils._proof_kit import dump as kit_dump
from mtg_utils.testkit import test_card

_TOL = 5e-5


def _within(got: float, hand: float) -> None:
    assert hand - _TOL < got < hand + _TOL


# ── the hand values ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("board", "artifact", "creature", "status"),
    [(LIMITED, 0.14270, 0.06445, "stated"), (COMMANDER, 0.39030, 0.12391, "stated")],
)
def test_abrade_artifact_mode(board, artifact, creature, status):
    """ "Choose one — • Abrade deals 3 damage to target creature. • Destroy
    target artifact.": the artifact mode, a link the removal number does not
    count, takes the share with an opposing nontoken artifact at each cast
    turn, and the artifact creature past it (the run's union), which no
    other number counts. On Commander one target is aimed among the three
    opponents' boards: each share ``s`` read as ``1 - (1 - s)^3``, as the
    removal number reads a timed kill over several opponents."""
    got = permanents_removed(test_card("Abrade"), board).theirs
    _within(got.kinds.artifact, artifact)
    _within(got.creatures.artifact, creature)
    assert got.kinds.enchantment == got.kinds.land == 0
    # a one-shot read at its ordinary cast turn, not held for a target: a
    # stated floor (the owner's decision: a one-shot is timed; CR 601.2c, a
    # spell's targets are announced as it is cast)
    assert got.status == status
    assert TIMED_FLOOR in got.words


def test_disenchant_splits_one_target_over_the_kinds():
    """ "Destroy target artifact or enchantment.": one permanent a cast, the
    A/E union's share split artifact first; the A/E creatures past the union
    by independence (stated)."""
    got = permanents_removed(test_card("Disenchant"), LIMITED).theirs
    _within(got.kinds.artifact, 0.14270)
    _within(got.kinds.enchantment, 0.12261)
    _within(got.creatures.artifact, 0.05671)
    _within(got.creatures.enchantment, 0.01130)
    assert got.status == "stated"
    assert SPLIT in got.words


@pytest.mark.parametrize(
    ("board", "artifact", "creature"),
    [(LIMITED, 0.18893, 0.11023), (COMMANDER, 0.0, 0.0)],
)
def test_farewell_takes_a_mode_whole(board, artifact, creature):
    """ "Choose one or more — • Exile all artifacts. • Exile all creatures. •
    Exile all enchantments. …": the modes of one ability are the removal
    number's alternatives (the best, not the sum); the artifact mode (with its
    artifact creatures, 0.299 on limited) beats the enchantment mode (0.236),
    taken whole. A sweep reads the mean count on limited; on Commander it is
    unsized: the counts do not carry (the run's carry marks), and the owner's
    rule reads no figure where it was not measured."""
    got = permanents_removed(test_card("Farewell"), board).theirs
    _within(got.kinds.artifact, artifact)
    _within(got.creatures.artifact, creature)
    assert got.kinds.enchantment == 0
    if board is COMMANDER:
        assert got.kinds.total == got.creatures.total == 0
        assert SWEEP_UNSIZED in got.words


@pytest.mark.parametrize(
    ("board", "walkers"), [(LIMITED, 0.00321), (COMMANDER, 0.01150)]
)
def test_sheoldreds_edict_each_opponent_gives_up_a_walker(board, walkers):
    """ "• Each opponent sacrifices a planeswalker.": the share with a
    planeswalker on each opponent's board (three on Commander)."""
    got = permanents_removed(test_card("Sheoldred's Edict"), board).theirs
    _within(got.kinds.planeswalker, walkers)
    assert got.kinds.total == got.kinds.planeswalker


def test_strip_mine_counts_a_land_and_leaves_its_worth():
    """ "{T}, Sacrifice this land: Destroy target land.": any land, its ability
    counted once at the land's arrival; the land's worth in mana is a later
    decision (a word, no value)."""
    got = permanents_removed(test_card("Strip Mine"), LIMITED).theirs
    _within(got.kinds.land, 0.75106)
    assert LAND_WORTH in got.words
    assert got.kinds.total == got.kinds.land


def test_field_of_ruin_reads_a_nonbasic_land():
    """ "Destroy target nonbasic land an opponent controls": the nonbasic
    share, about a third of any land's."""
    field = permanents_removed(test_card("Field of Ruin"), LIMITED).theirs.kinds.land
    strip = permanents_removed(test_card("Strip Mine"), LIMITED).theirs.kinds.land
    assert 0.26 < field < 0.28
    assert field < strip / 2


def test_an_or_arm_whose_narrowing_the_links_drop_is_unsized():
    """ "Destroy target artifact, enchantment, or nonbasic land an opponent
    controls" (Boseiju, Who Endures): the leave link's flattened narrowing
    loses the land arm's "nonbasic" (``DeathLink.arms_dropped``), so the land
    arm is no kind the supply reads (the owner's rule); the artifact and
    enchantment arms stay sized, the link naming which kinds they are. Before
    the hold it read any land, 0.518 a seen copy on limited."""
    from mtg_utils._analysis.links.deaths import card_leave_links

    card = test_card("Boseiju, Who Endures")
    link = next(lk for lk in card_leave_links(card, "another") if not lk.creature)
    assert link.arms_dropped == ("Land",)
    got = permanents_removed(card, LIMITED).theirs
    assert got.kinds.land == 0
    assert 0.12 < got.kinds.artifact < 0.14
    assert ARM_DROPPED in got.words
    # a dropped creature arm is the removal number's: its artifact and
    # enchantment arms stay read (Banishing Slash)
    slash = test_card("Banishing Slash")
    assert any(
        lk.arms_dropped == ("Creature",) for lk in card_leave_links(slash, "another")
    )
    assert permanents_removed(slash, LIMITED).theirs.alternative.artifact > 0.1
    # a link with no dropped arm keeps every kind it names
    assert not any(
        lk.arms_dropped for lk in card_leave_links(test_card("Disenchant"), "another")
    )


# ── the split with the removal number ─────────────────────────────────────────


@pytest.mark.parametrize(
    ("board", "walkers", "battles", "artifact", "enchantment"),
    [
        (LIMITED, 0.00315, 0.01059, 0.14329, 0.12145),
        (COMMANDER, 0.00981, 0.0, 0.36136, 0.18743),
    ],
)
def test_a_target_nonland_permanent_is_the_removal_numbers(
    board, walkers, battles, artifact, enchantment
):
    """ "When this enchantment enters, exile another target nonland permanent.":
    the link can name a creature, so the removal number counts it; here it
    reads ONLY the noncreature supply, as an ALTERNATIVE to that creature
    (never this number's own part, never added to the removal number)."""
    card = test_card("Oblivion Ring")
    got = permanents_removed(card, board).theirs
    assert got.kinds.total == got.creatures.total == 0
    _within(got.alternative.planeswalker, walkers)
    _within(got.alternative.battle, battles)
    _within(got.alternative.artifact, artifact)
    _within(got.alternative.enchantment, enchantment)
    assert im.impact(card, board, "theirs")[0] > 0.5
    # no link is counted by both numbers
    for side in ("theirs", "yours"):
        removal = im.counted_links(card, share=im.side_share(side))
        assert not [lk for lk in counted_links(card, side) if lk in removal]


def test_your_own_side_reads_only_what_can_take_yours():
    """ "Destroy target creature or enchantment an opponent controls" (Feed the
    Swarm): an opponent's alone, so nothing on your own side, its alternative
    there included; "Destroy target land" (Strip Mine) can take your own, read
    on your side as the removal number reads "target creature" there
    (0.70671 of your lands against 0.75106 of theirs on limited)."""
    swarm = permanents_removed(test_card("Feed the Swarm"), LIMITED)
    assert swarm.theirs.alternative.enchantment > 0.1
    assert swarm.yours.alternative.total == swarm.yours.kinds.total == 0
    strip = permanents_removed(test_card("Strip Mine"), LIMITED)
    _within(strip.yours.kinds.land, 0.70671)
    _within(strip.theirs.kinds.land, 0.75106)


@pytest.mark.parametrize(
    ("board", "artifact", "land"),
    [(LIMITED, 0.15374, 0.48842), (COMMANDER, 0.41273, 0.22276)],
)
def test_one_target_is_aimed_at_a_land_last(board, artifact, land):
    """ "Destroy target permanent." (Vindicate), a link the removal number
    counts, reads as its alternative a planeswalker,
    a battle, an artifact or enchantment, and a land only where none of those
    is there (the stated aim order: removal|3's arrival, by hand)."""
    got = permanents_removed(test_card("Vindicate"), board).theirs.alternative
    _within(got.artifact, artifact)
    _within(got.land, land)


def test_damage_to_a_planeswalker_is_left_with_its_word():
    """ "Lightning Bolt deals 3 damage to any target.": the planeswalker link
    needs a loyalty the supply does not record."""
    got = permanents_removed(test_card("Lightning Bolt"), LIMITED)
    assert got.theirs.kinds.total == 0
    assert (LOYALTY, "DealDamage") in got.left


def test_a_narrowing_the_supply_cannot_read_is_left():
    """ "Destroy target noncreature, nonland permanent with mana value 1 or
    less" (Molten Collapse): no supply column reads a mana value."""
    got = permanents_removed(test_card("Molten Collapse"), LIMITED)
    assert got.theirs.kinds.total == 0
    assert any(word == UNREAD for word, _verb in got.left)


# ── the boards' carry marks ───────────────────────────────────────────────────


def _battle(reach: str):
    from mtg_utils._analysis.links.deaths import card_leave_links

    link = next(
        lk
        for lk in card_leave_links(test_card("Shatter"), "another")
        if not lk.creature
    )
    return link.__class__(**{**link.__dict__, "reach": reach})


@pytest.mark.parametrize("reach", ["one", "all"])
def test_battles_carry_nothing(reach):
    """A battle is measured on limited (MOM's alone) and carries nothing to
    Brawl or Commander (the run's report, section 4 item 5): mechanics."""
    got = Admitted((("battle", "battle"),), ())
    link = _battle(reach)
    assert one_board(link, got, "theirs", 5, LIMITED).kinds.battle > 0
    carried = one_board(link, got, "theirs", 5, BRAWL)
    assert carried.kinds.battle == 0
    # a sweep on a carried board is unsized before its kinds are read
    assert (NO_BATTLE if reach == "one" else SWEEP_UNSIZED) in carried.words


def test_a_carried_sweep_is_unsized():
    """A sweep's count is limited's alone: limited reads the mean count of
    lands at the start of own turn 10 (several); Brawl and Commander read 0
    with the word, the share with at least one being no count."""
    got = Admitted((("land", "land"),), ())
    link = _battle("all")
    measured = one_board(link, got, "theirs", 10, LIMITED).kinds.land
    carried = one_board(link, got, "theirs", 10, COMMANDER)
    assert measured > 4
    assert carried.kinds.land == 0
    assert SWEEP_UNSIZED in carried.words


# ── the code holds no number of its own, and nothing reads the number ─────────


def test_the_code_holds_no_input_number_of_its_own():
    tree = ast.parse(inspect.getsource(noncreature_impact))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


def test_nothing_reads_the_number():
    """Read by nothing in this slice but the proof kit's coverage row."""
    root = pathlib.Path(inspect.getfile(noncreature_impact)).parents[2]
    readers = sorted(
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if path.name != "noncreature_impact.py"
        and (
            "noncreature_impact" in (text := path.read_text(encoding="utf-8"))
            or "noncreature_supply" in text
        )
    )
    assert readers == ["_proof_kit/workers/coverage.py"]


def _worker():
    path = kit_dump.HERE / "workers" / "coverage.py"
    spec = importlib.util.spec_from_file_location("proof_kit_coverage_nc", path)
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_the_coverage_row_sizes_a_link_the_removal_number_does_not_count():
    """The leave family's row: Abrade's artifact mode was "not counted"; this
    number sizes it on the Brawl board (its input stated: a one-shot read at
    its cast turn is a floor), and the creature
    mode keeps the removal number's reading."""
    w = _worker()
    leave = next(f for f in w.FAMILIES if f.name == "leave")
    rows = w.link_rows(leave, test_card("Abrade"))
    theirs = {row["verb"]: row for _link, row in rows if row["side"] == "theirs"}
    assert theirs["Destroy"]["state"] == "sized"
    assert theirs["Destroy"]["input"] == "stated"
    assert 0.20 < theirs["Destroy"]["value"] < 0.22
    assert theirs["DealDamage"]["state"] == "sized"
    assert theirs["DealDamage"]["value"] == pytest.approx(
        im.card_link_impact(
            test_card("Abrade"),
            next(
                lk
                for lk in im.counted_links(test_card("Abrade"), share="another")
                if lk.verb == "DealDamage"
            ),
            BRAWL,
            "theirs",
        )
    )


def test_a_condition_takes_the_one_condition_value():
    """A use the ability gates on a condition reads the one condition value
    (``impact._chance``, reused): mechanics, on Shatter's link."""
    import dataclasses

    from mtg_utils._analysis.links.noncreature_impact import link_removed

    card = test_card("Shatter")
    link = counted_links(card, "theirs")[0]
    plain = link_removed(card, link, LIMITED, "theirs").kinds.artifact
    gated = link_removed(
        card, dataclasses.replace(link, conditional=True), LIMITED, "theirs"
    ).kinds.artifact
    assert gated == pytest.approx(plain * LIMITED.conditional)
    assert gated < plain
