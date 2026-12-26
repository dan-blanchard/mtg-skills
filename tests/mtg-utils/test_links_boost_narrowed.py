"""The boost number on a NARROWED group a card prints (``links.boost_impact``, slice B7a;
ADR-0070's amendment "the boost number: narrowed groups a card prints"): a colour, a printed
keyword, a power or toughness bound, artifact creatures, legendary or not, a union of types, a
complement, read at the AVERAGE deck's share of your creatures that match (the owner's decision
77), re-cut from the creature-mix run (``data/boost_inputs.json`` ``narrow.printed``). Each
reading on a real card through the public entry, inside a two-sided range around the hand value
(``~/mtg/tuner-work/cause-graph/impact/narrowed-boosts/plan2/hand.py`` -> ``hand.txt``: the
formula recomputed from the data files, each card's facts typed from its text, only the turns
out and, off limited, the creature count from the shared machinery). Brawl and Commander carry
limited's share and mix (decision 65)."""

from __future__ import annotations

import dataclasses

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links.impact import BOARDS

LIMITED, BRAWL, COMMANDER = BOARDS["limited"], BOARDS["brawl"], BOARDS["commander"]


def _between(value: float, hand: float, tol: float = 0.002) -> bool:
    """Inside ``tol`` (a share of the hand value) either side of it."""
    return hand * (1 - tol) < value < hand * (1 + tol)


def _group_link(name: str) -> bo.BoostLink:
    (link,) = [
        lk
        for lk in bo.card_boost_links(testkit.test_card(name))
        if lk.who == "group" and lk.narrowed
    ]
    return link


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.872925),
        (BRAWL, 0.485902),
        (COMMANDER, 0.931690),
    ],  # the step on the same creature, 2026-12-25
)
def test_an_artifact_creature_anthem_reads_the_average_decks_artifact_share(
    board, hand
):
    """Tempered Steel ("Artifact creatures you control get +2/+2."): an enchantment,
    so P(N >= 1) E[N | N >= 1] creatures of yours times the artifact share (0.0920 at
    own turn 5), each a turn of two points of each on the artifact creatures' own mix,
    times the delivered share; stated."""
    got = bi.boosted(testkit.test_card("Tempered Steel"), board)
    assert _between(got.yours, hand)
    assert got.status == bi.STATED


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.917786),
        (BRAWL, 0.606699),
        (COMMANDER, 1.079388),
    ],  # the step on the same creature, 2026-12-25
)
def test_a_colour_anthem_reads_the_colours_share_and_its_own_mix(board, hand):
    """Honor of the Pure ("White creatures you control get +1/+1."): the white share
    (0.2059 at own turn 5) and the white creatures' own mix. Excludes: the general mix
    (1.261017 / 0.849024 / 1.513435), the whole group (8.92 / 5.89 / 11.05)."""
    got = bi.boosted(testkit.test_card("Honor of the Pure"), board)
    assert _between(got.yours, hand)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.031046),
        (BRAWL, 0.024746),
        (COMMANDER, 0.026435),
    ],  # from the code; the step on the same creature, 2026-12-25
)
def test_a_keyword_grant_to_a_narrowed_group_leaves_out_its_own_creature(board, hand):
    """Kwende, Pride of Femeref (a 2/2 with double strike; "Creatures you control with
    first strike have double strike."): double strike is not first strike (CR 702.4b
    names them apart), so its own creature is not in the group: E[N - 1 | N >= 1] times
    the first-strike share (0.0066 at own turn 5). A first striker already assigns combat
    damage in the first step (CR 702.4b), so the grant adds the second: the DIFFERENCE of
    double strike's and first strike's rents on the share of each kind without double
    strike (all creatures', stated). Excludes: the full double-strike rent (0.038684 /
    0.031759 / 0.038024), E[N | N >= 1] s, today's reading (0.058343 / 0.049722 /
    0.056551)."""
    got = bi.boosted(testkit.test_card("Kwende, Pride of Femeref"), board)
    assert _between(got.yours, hand)
    part = next(p for p in got.parts if p.value)
    assert (bi.NARROWED_KEYWORD_SHARE, bi.STATED) in part.inputs


def test_a_narrowed_group_lists_its_share_and_its_thin_turns_as_inputs():
    """The narrowed share and the thin-turn reading are inputs of their own (F3): limited's
    share measured, Brawl's and Commander's carried; Tempered Steel's cell is never thin,
    Silver-Fur Master's Ninja cell is thin on turn 1 (read 0, stated)."""
    for board, status in (
        (LIMITED, bi.MEASURED),
        (BRAWL, bi.CARRIED),
        (COMMANDER, bi.CARRIED),
    ):
        got = bi.boosted(testkit.test_card("Tempered Steel"), board)
        part = next(p for p in got.parts if p.value)
        assert (bi.NARROWED_SHARE, status) in part.inputs
        assert all(name != bi.THIN_READ_ZERO for name, _s in part.inputs)
    warg = bi.boosted(testkit.test_card("Silver-Fur Master"), LIMITED)
    assert any(
        (bi.THIN_READ_ZERO, bi.STATED) in p.inputs for p in warg.parts if p.value
    )


def test_a_narrowed_group_of_unread_bodies_says_its_size_is_unread():
    """Blossoming Tortoise ("Land creatures you control get +1/+1."): the land creatures'
    printed bodies are 99.8% unread (animated lands have none), so the figure is 0 for
    that reason, not for "no use over a game". Its link, built from Tempered Steel's with
    the Type:Land narrowing (the snapshot has no Tortoise)."""
    card = testkit.test_card("Tempered Steel")
    (link,) = [lk for lk in bo.card_boost_links(card) if lk.who == "group"]
    land = dataclasses.replace(link, narrowed=("Type:Land",), power=1, toughness=1)
    part = bi.link_boosted(land, card, LIMITED)
    assert part.value == 0
    assert part.word == bi.UNREAD_GROUP
    assert bi.UNREAD_GROUP in bi.ALL_WORDS


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER])
def test_henrika_keeps_the_no_cell_word(board):
    """Henrika, Infernal Seer ("flying, deathtouch, and/or lifelink") is typed by the tree
    as flying AND deathtouch, lifelink dropped: the re-cut leaves that narrowing out, so
    the number reads 0 with the no-cell word, never the cell of creatures with both
    keywords (backlog: correct the parse in the correction layer)."""
    got = ab.ability_boosts(
        testkit.test_card("Henrika Domnathi // Henrika, Infernal Seer"), board
    )
    assert got.yours == 0
    assert bi.NO_CELL in got.words
    names = bi.boost_inputs()["names"]
    assert "WithKeyword:Deathtouch & WithKeyword:Flying" not in names


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.405958),
        (COMMANDER, 0.290659),
    ],  # from the code; the step on the same creature, 2026-12-25
)
def test_a_union_of_types_reads_the_union_cell(board, hand):
    """Lovisa Coldeyes (a Human; "Each creature that's a Barbarian, a Warrior, or a
    Berserker gets +2/+2 and has haste."): one cell for the union (a creature of any
    of the three, a changeling among them, CR 702.73a), 0.0619 at own turn 5; a Human
    is none of them, so E[N - 1 | N >= 1] s; haste unread (a mark). Excludes: E[N | N
    >= 1] s (0.544046 / 0.574036), the general mix (0.377794 / 0.406972)."""
    got = bi.boosted(testkit.test_card("Lovisa Coldeyes"), board)
    assert _between(got.yours, hand)
    part = next(p for p in got.parts if p.value)
    assert bi.UNREAD_HASTE in part.marks


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.560308),
        (BRAWL, 1.079462),
    ],  # the step on the same creature, 2026-12-25
)  # from the code
def test_a_complement_reads_the_share_outside_the_type(board, hand):
    """Mikaeus, the Unhallowed ("Other non-Human creatures you control get +1/+1 and
    have undying."): the non-Human share (0.7515 at own turn 5: a changeling is a
    Human, so never non-Human) and its mix; undying has no column (a mark). Excludes:
    the general mix (1.825916 / 1.385715), the whole group (2.179549 / 1.664102)."""
    got = bi.boosted(testkit.test_card("Mikaeus, the Unhallowed"), board)
    assert _between(got.yours, hand)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.579354),
        (COMMANDER, 0.400796),
    ],  # the step on the same creature, 2026-12-25
)
def test_a_type_thin_only_on_its_first_two_turns_reads_the_rest(board, hand):
    """Crucible of Fire ("Dragon creatures you control get +3/+3."): the stored Dragon
    cell is thin on own turns 1 and 2 only, so those turns read 0 and the rest their
    cells (the coordinator's G256), not the word "thin"."""
    got = bi.boosted(testkit.test_card("Crucible of Fire"), board)
    assert _between(got.yours, hand)
    assert bi.THIN not in got.words


def test_a_turn_the_cell_is_thin_on_reaches_nobody():
    """Crucible of Fire at own turn 1: the Dragon cell is thin there: 0 creatures."""
    card = testkit.test_card("Crucible of Fire")
    n, _cell = bi.group_reach(_group_link("Crucible of Fire"), card, LIMITED, 1)
    assert n == 0


def test_a_creature_its_own_filter_names_counts_itself():
    """Steel Overseer, an artifact creature ("{T}: Put a +1/+1 counter on each artifact
    creature you control.", no "other"): a static or an effect applies to whatever its
    text indicates (CR 611.3a), itself among them: 1 + E[N - 1 | N >= 1] s at own turn
    5 = 1 + 1.48110683 x 0.0920189 = 1.13628982. Excludes E[N | N >= 1] s
    (0.22830872)."""
    card = testkit.test_card("Steel Overseer")
    n, _cell = bi.group_reach(_group_link("Steel Overseer"), card, LIMITED, 5)
    assert 1.1362888 < n < 1.1362908


def test_a_printed_group_grant_of_protection_reads_the_same_reach():
    """Sephara, Sky's Blade ("Other creatures you control with flying have
    indestructible."): the protection family's group grant reads the boost family's
    reach (``group_reach``): E[N - 1 | N >= 1] times the flying share at own turn 5,
    1.48110683 x 0.13726383 = 0.20330239, so the grant is sized."""
    card = testkit.test_card("Sephara, Sky's Blade")
    n, _cell = bi.group_reach(_group_link("Sephara, Sky's Blade"), card, LIMITED, 5)
    assert 0.2033014 < n < 0.2033034
    assert pi.protected(card, LIMITED).yours > 0


def test_a_cell_is_named_by_every_token_of_the_narrowing():
    """Gleaming Overseer, a Zombie ("Zombie tokens you control have hexproof and
    menace."): its narrowing is two tokens, read as ONE cell named by both
    (``Subtype:Zombie & Token``), thin on own turns 1 and 2 only. A card is no token
    (CR 111.1), which the own-group read leaves to today's reading: E[N | N >= 1] s at
    own turn 5 = 2.48110683 x 0.00218369 = 0.00541797. Excludes the Zombie cell's
    share alone (0.01598368: 0.03965722)."""
    card = testkit.test_card("Gleaming Overseer")
    link = _group_link("Gleaming Overseer")
    assert link.narrowed == ("Subtype:Zombie", "Token")
    assert bi.unsized_word(link, card) == ""
    n, _cell = bi.group_reach(link, card, LIMITED, 5)
    assert 0.034942 < n < 0.034950
    assert bi.boosted(card, LIMITED).yours > 0


# invariant: these narrowings have no cell before B7a and keep their words after it: a chosen
# colour is outside the printed grammar, the Myr cell is thin past own turn 2
@pytest.mark.parametrize(
    ("name", "word"),
    [("Myr Galvanizer", bi.THIN)],
)
def test_a_narrowing_the_re_cut_leaves_out_keeps_its_word(name, word):
    got = bi.boosted(testkit.test_card(name), LIMITED)
    assert got.yours == 0
    assert word in got.words
