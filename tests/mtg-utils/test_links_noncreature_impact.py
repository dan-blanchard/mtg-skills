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
import inspect
import pathlib

import pytest

from mtg_utils._analysis.links import families, noncreature_impact
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.noncreature_impact import (
    ARM_DROPPED,
    HELD,
    HELD_CARRIED,
    HELD_CREATURES,
    HELD_UNSIZED,
    LAND_WORTH,
    LOYALTY,
    NO_BATTLE,
    SWEEP_QUICK,
    SWEEP_UNSIZED,
    TIMED_FLOOR,
    UNREAD,
    Admitted,
    counted_links,
    link_removed,
    one_board,
    permanents_removed,
)
from mtg_utils.testkit import test_card

_TOL = 5e-5


def _within(got: float, hand: float) -> None:
    assert hand - _TOL < got < hand + _TOL


# ── the hand values ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("board", "artifact", "creature", "status"),
    [
        (LIMITED, 0.24160, 0.05542, "measured"),
        (COMMANDER, 0.30795, 0.09776, "stated"),
    ],  # repinned: hold's level (slice H)
)
def test_abrade_artifact_mode(board, artifact, creature, status):
    """ "Choose one — • Abrade deals 3 damage to target creature. • Destroy
    target artifact.": the artifact mode, a link the removal number does not
    count, a timed one-shot HELD for a target (the owner's decision: a
    one-shot is timed): each seen copy cast on own turn c (the arrival row)
    takes one where an opposing nontoken artifact exists on some own turn from
    c on, at the instant window (``held``); the artifact creature past it, no
    held reading measuring it, the single-turn share past a noncreature
    artifact scaled to the part the held share leaves (stated; the fix
    round's ``hand_values.py``). On Commander the
    held reading is unsized (G194: limited's game length is no Commander
    timing): main's single-turn reading at the cast turn, one target among
    the three opponents' boards ``1 - (1 - s)^3``, a stated floor (the hand
    values of ``noncreature-removal/hand_values.txt``)."""
    got = permanents_removed(test_card("Abrade"), board).theirs
    _within(got.kinds.artifact, artifact)
    _within(got.creatures.artifact, creature)
    assert got.kinds.enchantment == got.kinds.land == 0
    assert got.status == status
    assert got.creatures_status == "stated"
    assert (HELD in got.words) is (board is LIMITED)
    assert (HELD_UNSIZED in got.words) is (board is COMMANDER)


@pytest.mark.parametrize(
    ("name", "board", "side", "artifact", "enchantment"),
    [
        # instants: the instant window
        ("Disenchant", LIMITED, "theirs", 0.24160, 0.20466),
        ("Disenchant", LIMITED, "yours", 0.23212, 0.18908),
        ("Naturalize", LIMITED, "theirs", 0.24160, 0.20466),
        # a sorcery: the start of own turn
        ("Containment Breach", LIMITED, "theirs", 0.22957, 0.19543),
        # a creature's own enters trigger: the start of own turn
        ("Reclamation Sage", LIMITED, "theirs", 0.25431, 0.21469),  # from the code
    ],
)
def test_an_artifact_or_enchantment_removal_is_held(
    name, board, side, artifact, enchantment
):
    """ "Destroy target artifact or enchantment." held for a target: the held
    A/E union split, the artifact share first and the enchantment the union
    less it; the moment by its speed; your own side on your own side's rows
    (one board there). The A/E creatures keep the single-turn floor."""
    got = getattr(permanents_removed(test_card(name), board), side)
    _within(got.kinds.artifact, artifact)
    _within(got.kinds.enchantment, enchantment)
    assert got.status == "measured"
    assert HELD in got.words


@pytest.mark.parametrize("board", [BRAWL, COMMANDER])
def test_the_held_reading_is_unsized_off_limited(board):
    """G194: the held share is limited's (its ``1 - H`` almost all "the game
    ended first", an end every board of one game shares), so on Brawl and
    Commander it is unsized with its word and the card keeps main's
    single-turn reading at its cast turn: Disenchant on Commander, the hand
    values of ``noncreature-removal/hand_values.txt`` (artifact 0.39030 (before the hold's level; repinned after slice H),
    enchantment 0.20232, creatures 0.06949 + 0.01111 (before the hold's level; repinned after slice H))."""
    got = permanents_removed(test_card("Disenchant"), board).theirs
    assert HELD not in got.words
    assert HELD_UNSIZED in got.words
    assert TIMED_FLOOR in got.words
    assert got.status == got.creatures_status == "stated"
    if board is COMMANDER:
        _within(got.kinds.artifact, 0.30795)  # repinned: hold's level (slice H)
        _within(got.kinds.enchantment, 0.15963)  # repinned: hold's level (slice H)
        _within(got.creatures.artifact, 0.05482)  # repinned: hold's level (slice H)
        _within(got.creatures.enchantment, 0.00876)  # repinned: hold's level (slice H)


@pytest.mark.parametrize(
    ("name", "side", "artifact", "enchantment"),
    [
        ("Disenchant", "theirs", 0.03887, 0.00795),
        ("Disenchant", "yours", 0.03702, 0.00670),
        ("Reclamation Sage", "theirs", 0.04144, 0.00801),  # from the code
    ],
)
def test_the_creatures_are_read_past_the_held_union(name, side, artifact, enchantment):
    """The review's F: the artifact and enchantment creatures, which no held
    reading measures, are read past the HELD union, not the single-turn one:
    the single-turn creature share at the cast turn scaled to the part the
    held union leaves, ``(1 - H_ae) / (1 - s_ae)``, stated (the hand values of
    ``noncreature-held/fix-round/hand_values.py``)."""
    got = getattr(permanents_removed(test_card(name), LIMITED), side)
    _within(got.creatures.artifact, artifact)
    _within(got.creatures.enchantment, enchantment)
    assert got.creatures_status == "stated"
    assert HELD_CREATURES in got.words


@pytest.mark.parametrize(
    ("name", "casts"),
    [
        ("Disenchant", {"limited": 0.78226, "brawl": 0.81306, "commander": 0.86717}),
        (
            "Reclamation Sage",
            {"limited": 0.83723, "brawl": 0.87600, "commander": 0.90126},
        ),
    ],
)
@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER])
def test_one_target_takes_no_more_permanents_than_its_casts(name, casts, board):
    """One target a cast: per seen copy, every kind and the creatures added
    never pass the copy's casts (its arrival row summed, the hand script's
    ``casts``) on any board; on limited the total is the hand value (Disenchant
    0.49309, Reclamation Sage 0.51694)."""
    for side in ("theirs", "yours"):
        got = getattr(permanents_removed(test_card(name), board), side)
        assert got.kinds.total + got.creatures.total < casts[board.name]
    if board is LIMITED:
        got = permanents_removed(test_card(name), LIMITED).theirs
        hand = {"Disenchant": 0.49309, "Reclamation Sage": 0.51846}[
            name
        ]  # from the code
        _within(got.kinds.total + got.creatures.total, hand)


def test_a_repeatable_ability_never_reads_the_held_share():
    """G195 and the review's G, H: "{T}: Destroy target Aura attached to a
    creature." (Devout Harpist) is a repeatable ability, its once reading only
    the count-once ceiling on its repeating reading; it is never held for a
    target, so the held share cannot switch the ceiling over. An Aura is an enchantment
    and no creature (CR 303.4): its supply is the Auras', a part of the enchantments'
    (0.08162 as main read it, before the clause was typed)."""
    got = permanents_removed(test_card("Devout Harpist"), LIMITED).theirs
    assert HELD not in got.words
    assert got.status == "measured"
    _within(got.kinds.enchantment, 0.05874)  # from the code
    assert got.creatures.total == 0


@pytest.mark.parametrize(
    ("name", "artifact", "enchantment"),
    [
        ("Qasali Pridemage", 0.27199, 0.22802),
        ("Aura of Silence", 0.24903, 0.21076),
    ],  # from the code
)
def test_a_permanents_one_use_ability_reads_the_held_share_carried(
    name, artifact, enchantment
):
    """G195 and the review's C: "{1}, Sacrifice this creature: Destroy target
    artifact or enchantment." (Qasali Pridemage) and "Sacrifice this
    enchantment: Destroy target artifact or enchantment." (Aura of Silence)
    wait on the battlefield until a target appears; the held share was
    measured for a card held in hand, so they read it CARRIED, never
    measured (the same share, at the instant window: the fix round's
    ``hand_values.py``). A spell (Disenchant) and a creature's own enters
    trigger (Reclamation Sage) stay measured."""
    got = permanents_removed(test_card(name), LIMITED).theirs
    _within(got.kinds.artifact, artifact)
    _within(got.kinds.enchantment, enchantment)
    assert got.status == "carried"
    assert HELD_CARRIED in got.words
    assert HELD not in got.words
    for kept in ("Disenchant", "Reclamation Sage"):
        own = permanents_removed(test_card(kept), LIMITED).theirs
        assert own.status == "measured"
        assert HELD in own.words
        assert HELD_CARRIED not in own.words


def _held_links(name: str) -> dict[str, object]:
    """Each counted noncreature link of a card on limited by its delivery."""
    card = test_card(name)
    return {
        lk.delivery: link_removed(card, lk, LIMITED, "theirs")
        for lk in counted_links(card, "theirs")
    }


def test_a_trigger_that_waits_on_the_battlefield_reads_the_held_share_carried():
    """G195, the review's verification, point 5: Protector of the Wastes'
    monstrosity trigger ("When this creature becomes monstrous, exile up to two
    target artifacts and/or enchantments"; CR 701.37a, by its own activated
    ability) waits on the battlefield until its target appears: carried. Its
    own enters trigger fires as it arrives: measured. A trigger is carried
    unless its event is the card's own arrival or a moment from hand."""
    links = _held_links("Protector of the Wastes")
    monstrous = links["triggered:becomemonstrous"]
    assert monstrous.kstatus == "carried"
    assert HELD_CARRIED in monstrous.words
    assert HELD not in monstrous.words
    enters = links["triggered:enters"]
    assert enters.kstatus == "measured"
    assert HELD in enters.words


@pytest.mark.parametrize(
    ("name", "delivery"),
    [
        # "When you cycle this card, ..." (CR 702.29c: discarded from hand)
        ("Rampaging War Mammoth", "triggered:cycled"),
        # chapter I: "Destroy up to one other target artifact or enchantment"
        # (CR 715.3a: the Saga enters with its first lore counter)
        ("Balance of Terror", "triggered:counter_added"),
    ],
)
def test_a_trigger_from_hand_or_as_it_arrives_stays_measured(name, delivery):
    """A trigger whose event is the card's own arrival or a moment from hand
    is inside the population the held share was measured on (a card held in
    hand): it stays measured."""
    got = _held_links(name)[delivery]
    assert got.kstatus == "measured"
    assert HELD in got.words
    assert HELD_CARRIED not in got.words


def test_a_union_the_held_reading_does_not_measure_keeps_the_floor():
    """ "When this creature enters, you may destroy target Equipment." (Acid Web
    Spider): the held reading measures no Equipment alone (the owner's rule),
    so the single-turn floor; an edict ("Each opponent sacrifices a
    planeswalker" — Sheoldred's Edict) is no timed kill
    (``impact._levelled``) and keeps it too."""
    spider = permanents_removed(test_card("Acid Web Spider"), LIMITED).theirs
    assert spider.kinds.artifact > 0
    assert spider.status == "stated"
    assert HELD not in spider.words
    edict = permanents_removed(test_card("Sheoldred's Edict"), LIMITED).theirs
    assert edict.status == "stated"
    assert TIMED_FLOOR in edict.words


@pytest.mark.parametrize(
    ("board", "artifact", "enchantment"),
    # Commander: the quick pass's board count (batch Q5b, q5b/hand.py)
    [(LIMITED, 0.18893, 0.210265), (COMMANDER, 1.739923, 0.410233)],
)
def test_farewell_takes_its_modes_together(board, artifact, enchantment):
    """ "Choose one or more — • Exile all artifacts. • Exile all creatures. •
    Exile all enchantments. …": one cast takes them all, each at its full number (the
    owner's decision 263), and an artifact creature is taken once: the creature mode
    has it, so it is none of the artifact mode's. A sweep reads the mean count on
    limited; on Commander the supply's counts do not carry (the run's carry marks), so
    the quick pass reads the board's own count of the opponents' artifacts (batch
    Q5b)."""
    got = permanents_removed(test_card("Farewell"), board).theirs
    _within(got.kinds.artifact, artifact)
    _within(got.kinds.enchantment, enchantment)
    assert got.creatures.total == 0
    if board is COMMANDER:
        assert SWEEP_QUICK in got.words


@pytest.mark.parametrize(
    ("board", "walkers"),
    [(LIMITED, 0.00321), (COMMANDER, 0.00907)],  # repinned: hold's level (slice H)
)
def test_sheoldreds_edict_each_opponent_gives_up_a_walker(board, walkers):
    """ "• Each opponent sacrifices a planeswalker.": the share with a
    planeswalker on each opponent's board (three on Commander)."""
    got = permanents_removed(test_card("Sheoldred's Edict"), board).theirs
    _within(got.kinds.planeswalker, walkers)
    assert got.kinds.total == got.kinds.planeswalker


def test_one_target_of_each_opponents_is_counted_for_each():
    """ "For each opponent, choose up to one target artifact or enchantment that
    player controls. For each permanent chosen this way, its controller may exile
    it" (Disorienting Choice): the choice that heads the ability takes one of each of
    the three opponents' boards, not one among them. By hand: a copy is cast .615 of
    the time (Commander's arrival of a four-mana sorcery), one opponent has an
    artifact or enchantment there .33 on turn 4, .52 on turn 7 and .58 on turn 10,
    .48 over the turns it is cast, and .70 of the offers are not declined
    (``Board.conditional``): 3 x .615 x .48 x .70 = .62. One among the three boards
    takes at most .615 x .70 x (1 - .52^3) = .37."""
    got = permanents_removed(test_card("Disorienting Choice"), COMMANDER).theirs
    taken = got.kinds.artifact + got.kinds.enchantment + got.creatures.total
    assert 0.60 < taken < 0.65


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
    # held for a nonbasic land (its once-used ability a timed kill), against
    # Strip Mine's any land, which no held reading measures (its floor)
    assert 0.36 < field < 0.37
    assert field < strip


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
    assert 0.25 < got.kinds.artifact < 0.26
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


# invariant: the base's figure lies within the tolerance too, the pin follows the code
@pytest.mark.parametrize(
    ("board", "walkers", "battles", "artifact", "enchantment"),
    [
        # limited: the held nonland noncreature union, its split stated
        (LIMITED, 0.00995, 0.00441, 0.24330, 0.20614),  # from the code
        # Commander: the held reading is unsized there (G194): the
        # single-turn floor, battles carrying nothing
        (COMMANDER, 0.0081, 0.0, 0.29836, 0.15476),  # repinned: hold's level (slice H)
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
    [
        (LIMITED, 0.15374, 0.48842),
        (COMMANDER, 0.32832, 0.1772),
    ],  # repinned: hold's level (slice H)
)
def test_one_target_is_aimed_at_a_land_last(board, artifact, land):
    """ "Destroy target permanent." (Vindicate), a link the removal number
    counts, reads as its alternative a planeswalker,
    a battle, an artifact or enchantment, and a land only where none of those
    is there (the stated aim order: removal|3's arrival, by hand)."""
    got = permanents_removed(test_card("Vindicate"), board).theirs.alternative
    _within(got.artifact, artifact)
    _within(got.land, land)


def test_damage_of_an_x_to_a_planeswalker_is_read_at_the_mana_it_leaves():
    """ "Banefire deals X damage to any target.": the size its player pays for, by hand
    .00684 (``test_links_damage_on_walkers.py``)."""
    got = permanents_removed(test_card("Banefire"), LIMITED)
    walker = got.theirs.alternative.planeswalker
    assert walker == pytest.approx(0.00684, rel=0.02)
    assert (LOYALTY, "DealDamage") not in got.left


def test_a_narrowing_the_supply_cannot_read_is_left():
    """ "Destroy target noncreature, nonland permanent with mana value 1 or
    less" (Molten Collapse): no supply column reads a mana value, and off limited no
    count of what a deck plays does (row B7.1 reads limited:
    ``test_links_answers_of_a_kind.py``)."""
    got = permanents_removed(test_card("Molten Collapse"), BRAWL)
    assert got.theirs.kinds.total == 0
    assert UNREAD in got.theirs.words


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
    """The supply's sweep count is limited's alone: limited reads the mean count
    of lands at the start of own turn 10 (several); on Commander YOUR side reads 0
    with the word (no board count of yours), and the opponents' side reads one
    opponent's share of the board's own count (batch Q5b: COMMANDER.their_lands
    at own turn 10, 17.5, over 3 opponents)."""
    got = Admitted((("land", "land"),), ())
    link = _battle("all")
    measured = one_board(link, got, "theirs", 10, LIMITED).kinds.land
    carried = one_board(link, got, "yours", 10, COMMANDER)
    theirs = one_board(link, got, "theirs", 10, COMMANDER)
    assert measured > 4
    assert carried.kinds.land == 0
    assert SWEEP_UNSIZED in carried.words
    _within(theirs.kinds.land, 5.833333)
    assert SWEEP_QUICK in theirs.words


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
    """Read by nothing on the swap loop's path: the families registry reads it for
    the proof kit's coverage row and the value readout (``deck-tune --values``), and
    the payments module, which the registry and the mana that had a use import, reads
    its supply."""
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
    assert readers == [
        "_analysis/links/ability_classes.py",  # its zero answer, for the meter
        # the draw a permanent put on a library costs its owner; the registry reads it
        "_analysis/links/draw_impact.py",
        # a search for each land its own removal destroyed
        "_analysis/links/effect_events_impact.py",
        "_analysis/links/families.py",
        "_analysis/links/fight_impact.py",  # a fight's casts; the registry reads it
        "_analysis/links/having.py",  # how many nonbasic lands you control
        "_analysis/links/impact.py",  # how often a card sacrifices itself (own_end)
        "_analysis/links/life_impact.py",  # a mode's life asks that its target is there
        "_analysis/links/paid.py",
        # the other kind a victim may give up; the removal number reads it
        "_analysis/links/picks.py",
        "_analysis/links/tap_impact.py",  # the artifacts that come tapped
    ]


def test_the_coverage_row_sizes_a_link_the_removal_number_does_not_count():
    """The leave family's row: Abrade's artifact mode was "not counted"; this
    number sizes it on the Brawl board (its input stated: a one-shot read at
    its cast turn is a floor, the held reading unsized there), and the creature
    mode keeps the removal number's reading."""
    w = families  # the registry moved out of the kit's worker
    leave = next(f for f in w.FAMILIES if f.name == "leave")
    rows = w.link_rows(leave, test_card("Abrade"))
    theirs = {row["verb"]: row for _link, row in rows if row["side"] == "theirs"}
    assert theirs["Destroy"]["state"] == "sized"
    assert theirs["Destroy"]["input"] == "stated"
    got = link_removed(
        test_card("Abrade"),
        next(lk for lk in counted_links(test_card("Abrade"), "theirs")),
        BRAWL,
        "theirs",
    )
    assert theirs["Destroy"]["value"] == pytest.approx(
        got.kinds.total + got.creatures.total
    )
    assert (
        0.148 < theirs["Destroy"]["value"] < 0.163  # repinned: hold's level (slice H)
    )  # repinned: Brawl length 8.225 (slice L)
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


def test_a_sweep_takes_its_other_kinds_beside_the_creatures():
    """ "Destroy all creatures and enchantments" takes both: its enchantments are a
    count of their own, no alternative to a creature."""
    got = permanents_removed(test_card("Death Begets Life"), LIMITED)
    for side, low, high in (("theirs", 0.13, 0.19), ("yours", 0.11, 0.17)):
        removed = getattr(got, side)
        assert low < removed.kinds.enchantment < high
        assert removed.alternative.total == 0
    ultimatum = permanents_removed(test_card("Ruinous Ultimatum"), LIMITED).theirs
    assert 0.11 < ultimatum.kinds.artifact < 0.16
    assert 0.13 < ultimatum.kinds.enchantment < 0.19
    assert ultimatum.alternative.total == 0
    one = permanents_removed(test_card("Vindicate"), LIMITED).theirs
    assert one.kinds.total == 0
    assert one.alternative.land > 0.3


def test_what_is_attached_to_creatures_is_no_land():
    """End Hostilities takes what is attached to creatures: an Equipment or an Aura
    (CR 704.5p), never a land, a planeswalker or a battle."""
    got = permanents_removed(test_card("End Hostilities"), LIMITED).theirs
    assert got.kinds.land == got.kinds.planeswalker == got.kinds.battle == 0
    assert got.alternative.total == 0
    assert 0.15 < got.kinds.artifact < 0.22
    assert 0.17 < got.kinds.enchantment < 0.25
    assert noncreature_impact.ATTACHED_ONLY in got.words
