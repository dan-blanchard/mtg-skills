"""The options of a choice (``links.choices``; the owner's decisions 122 and 125; ADR-0070's
amendment "a choice counts as its best option"): each mode of a modal spell or ability (CR
700.2a, 700.2b) and each loyalty ability of a walker (CR 606.3) is marked on the links as the
option it is, keeps its full number, and is read alone by ``value_readout.option_readouts``.
No family's own figure for a whole card moves for a mark.

Hand values (``impact/best-option/hand.py``): C(mv) is a seen copy's casts (the sum over the
arrival turns of the share times ``reaches``): C(3) = 0.76276 on limited, 0.59496 on Brawl."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.card_reads import part_of, whole
from mtg_utils._analysis.links import choices as ch
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.deaths import ability_key, card_leave_links
from mtg_utils._card_ir.trees import trees_for

SNAPSHOT = Path(__file__).parents[1] / "fixtures" / "card_snapshot.json"
BOARDS = (im.LIMITED, im.BRAWL)


def _printed(name: str) -> list[tuple[str, int, int]]:
    """Each choice ``name`` prints: its last part, how many a use takes, how many."""
    return list(
        dict.fromkeys(
            (option.choice.rpartition("|")[2], option.chosen, option.printed)
            for option in ch.card_options(testkit.test_card(name))
        )
    )


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Mardu Charm", [("modes", 1, 3)]),
        ("Prismari Command", [("modes", 2, 4)]),
        # every mode a use may take: they all happen
        ("Farewell", [("modes", 4, 4)]),
        ("Black Market Connections", [("0", 3, 3)]),
        # a further mode is paid for: an escalate cost, a spree's, an entwine cost
        ("Collective Brutality", [("modes", 1, 3)]),
        ("Final Showdown", [("modes", 1, 3)]),
        ("Tooth and Nail", [("modes", 1, 2)]),
        # a condition raises the count: the count without it
        ("Akroma's Will", [("modes", 1, 2)]),
        # a mode that may repeat counts as one of them; the removal links read it as
        # often as a cast may choose it, every other family once
        ("Fiery Confluence", [("modes", 1, 3)]),
        # another player chooses (CR 700.2e): its controller takes none
        ("Fatal Lore", [("modes", 0, 2)]),
        # a modal activated ability, a modal trigger
        ("Umezawa's Jitte", [("0", 1, 3)]),
        ("Shambling Ghast", [("0", 1, 2)]),
        ("Chandra, Torch of Defiance", [("loyalty", 1, 2), ("2", 1, 1), ("3", 1, 1)]),
        # chance, no choice (its links read each mode at a third)
        ("Outlaws' Merriment", []),
        # two effects of one spell, no modes
        ("Lightning Helix", []),
    ],
)
def test_what_a_card_chooses_is_read_from_the_tree(
    name: str, expected: list[tuple[str, int, int]]
) -> None:
    assert sorted(_printed(name)) == sorted(expected)


def _options(name: str, board: im.Board) -> dict[tuple[str, int] | None, dict]:
    """(choice, option) -> {"family/part": figure} of ``name`` on ``board``."""
    return {
        (o.option.choice.rpartition("|")[2], o.option.option) if o.option else None: {
            f"{fam.family}/{f.part}": f for fam in o.families for f in fam.figures
        }
        for o in vr.option_readouts(testkit.test_card(name), board)
    }


#: (card, option, "family/part", hand value on limited, on Brawl).
BY_HAND = [
    # 4 damage to a creature: C(3) x 0.8928 / 0.8488 (a creature there it can kill)
    ("Mardu Charm", ("modes", 0), "removal/theirs", 0.6810, 0.5050),
    # two Warriors: C(3) x 2
    ("Mardu Charm", ("modes", 1), "tokens/yours", 1.5255, 1.1899),
    # 2 damage to any target: C(3) x 2 x 0.95
    ("Prismari Command", ("modes", 0), "life/aimed", 1.4492, 1.1304),
    # a Treasure: C(3)
    ("Prismari Command", ("modes", 2), "mana/made", 0.7628, 0.5950),
    # her +1's 2 damage to each opponent: T(4) x 2 x 0.95
    (
        "Chandra, Torch of Defiance",
        ("loyalty", 0),
        "life/theirs",
        3.7195,
        2.5463,
    ),  # from the code
    # her other +1: T(4) x 2; and her -7's emblem, used once
    (
        "Chandra, Torch of Defiance",
        ("loyalty", 1),
        "mana/made",
        3.9152,
        2.6803,
    ),  # from the code
    (
        "Chandra, Torch of Defiance",
        ("3", 0),
        "life/aimed",
        0.2251,
        0.1257,
    ),  # from the code
    # a modal trigger's modes: a one-drop with a trigger on its own death leaves 1.145
    # times as often as its cost's others (counted): .4820 x 1.145, .4542 x 1.145
    ("Shambling Ghast", ("0", 1), "mana/made", 0.5530, 0.5200),  # from the code
]


@pytest.mark.parametrize(("name", "option", "figure", "limited", "brawl"), BY_HAND)
def test_each_option_reads_its_full_number_by_hand(
    name: str, option: tuple[str, int], figure: str, limited: float, brawl: float
) -> None:
    for board, hand in ((im.LIMITED, limited), (im.BRAWL, brawl)):
        got = _options(name, board)[option][figure].value
        assert hand * 0.999 <= got <= hand * 1.001, (name, figure, board.name)


def test_an_options_figures_are_no_other_options() -> None:
    """Mardu Charm's three modes land in three families, and nothing of the
    card happens whatever is chosen; Shambling Ghast's body does."""
    charm = _options("Mardu Charm", im.LIMITED)
    assert charm[None] == {}
    families = [{k.partition("/")[0] for k in charm["modes", i]} for i in range(3)]
    # its first strike is the two Warriors' alone: a boost of the tokens' mode
    tokens = {"tokens", "creature tokens' bodies", "boosts"}
    assert families == [{"removal"}, tokens, {"card draw"}]
    ghast = _options("Shambling Ghast", im.LIMITED)
    assert set(ghast[None]) == {"creature body/yours"}
    assert not any("creature body" in k for i in (0, 1) for k in ghast["0", i])


def test_a_mode_taken_by_every_use_takes_no_share_of_the_casts() -> None:
    """A modal sweep reads on a SHARE of the casts for the whole card: the measured share
    that takes it (``Board.modal_sweep_share``). Read for its own option, each use takes
    it: the full number. A modal pump reads its full number for both: the modes of one
    choice are compared, never divided by how many there are."""
    for board in BOARDS:
        (all_of, _worst) = im.impact(testkit.test_card("Slagstorm"), board, "theirs")
        alone = _options("Slagstorm", board)["modes", 0]["removal/theirs"].value
        assert alone * board.modal_sweep_share == pytest.approx(all_of)
        assert board.modal_sweep_share < 1
        charm = testkit.test_card("Fatehold Charm")
        (boosts,) = [
            f for f in vr.card_readout(charm, board).families if f.family == "boosts"
        ]
        pump = _options("Fatehold Charm", board)["modes", 2]
        for figure in boosts.figures:
            got = pump[f"boosts/{figure.part}"]
            assert got.value == pytest.approx(figure.value)
            assert got.status == figure.status == fm.QUICK


@pytest.mark.parametrize("name", ["Lightning Helix", "Mind Stone", "Scavenging Ooze"])
def test_a_card_with_no_choice_is_its_own_figures(name: str) -> None:
    card = testkit.test_card(name)
    for board in BOARDS:
        (only,) = vr.option_readouts(card, board)
        assert only.option is None
        figured = [f for f in vr.card_readout(card, board).families if f.figures]
        assert [f for f in only.families if f.figures] == figured


def test_reading_a_part_leaves_the_card_as_it_was() -> None:
    """A part is read off the whole card's links, built once: the card's own read before
    and after, and the part's own marks."""
    card = testkit.test_card("Prismari Command")
    before = card_leave_links(card)
    burn = ch.card_options(card)[0]
    mine = card_leave_links(part_of(card, burn))
    assert mine
    assert mine == tuple(link for link in before if link.option == burn)
    assert card_leave_links(part_of(card, None)) == ()
    assert card_leave_links(card) == before
    assert whole(part_of(card, burn)) == card


def test_when_an_option_is_used() -> None:
    """The turns come from the family's own read: a walker's plus ability on each turn
    she is out (T(4) = 1.9544), her minus once; what one use of the minus takes then is
    the chance of a creature it can take, and turns times takes is her number."""
    chandra = testkit.test_card("Chandra, Torch of Defiance")
    uses = {
        (o.option.choice.rpartition("|")[2], o.option.option, use.family): use.turns
        for o in vr.option_readouts(chandra, im.LIMITED)
        if o.option
        for use in o.uses
    }
    plus = uses["loyalty", 0, "life"]
    assert sum(t.uses for t in plus) == pytest.approx(1.9576, rel=1e-3)  # from the code
    assert all(t.takes is None for t in plus)
    minus = uses["2", 0, "removal"]
    assert sum(t.uses for t in minus) < 1
    assert all(0 < (t.takes or 0) < 1 for t in minus)
    (theirs, _link) = im.impact(chandra, im.LIMITED, "theirs")
    # two sides, in the registry's order: the opponents' first
    first = next(
        use.turns
        for o in vr.option_readouts(chandra, im.LIMITED)
        for use in o.uses
        if use.family == "removal"
    )
    assert sum(t.uses * (t.takes or 0) for t in first) == pytest.approx(theirs)


# invariant: every other card's links keep their unit's option
def test_every_link_of_an_option_carries_it() -> None:
    """Across the card snapshot: a link of a unit that IS an option (a spell's mode, a
    loyalty ability) carries that option, in every family, so no family can read one as
    an effect that always happens. A family whose links name no unit (the mana links)
    names the ability key those units share. What a half does to a spell is one option
    past the halves printed (Sink into Stupor)."""
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))["cards"]
    seen: set[str] = set()
    for name in snapshot:
        card = testkit.test_card(name)
        if not ch.card_options(card):
            continue
        units: dict[str, ch.Option] = {}
        keys: dict[str, set[bool]] = {}
        for tree in trees_for(dict(card)):
            for index, unit in enumerate(tree.units):
                option = ch.option_of(tree, unit)
                if option is not None:
                    units[f"{tree.name}|{index}"] = option
                key = ability_key(tree, index, unit)
                keys.setdefault(key, set()).add(option is not None)
        for fam in fm.FAMILIES:
            for link in (lk for side in fam.sides for lk in fam.built(card, side)):
                unit, ability = fam.unit(link), getattr(link, "ability", "")
                if unit in units:
                    held = units[unit]
                    spell = held._replace(option=held.printed - 1)
                    either = {held} | ({spell} & set(ch.card_options(card)))
                    # "you may tap or untap target creature" as it is turned face up
                    # (Granite Witness): one of two inside one way to cast it
                    inside = getattr(link.option, "choice", "") == f"{unit}|either"
                    assert inside or link.option in either, (name, fam.name, ability)
                    seen.add(fam.name)
                elif not unit and keys.get(ability) == {True}:
                    assert link.option in units.values(), (name, fam.name, ability)
                    seen.add(fam.name)
    assert {"leave", "draw", "mana", "life", "boost", "enters", "protection"} <= seen


@pytest.mark.parametrize(
    "name", ["Sink into Stupor // Soporific Springs", "Illusion // Reality"]
)
def test_the_spells_arm_is_one_of_the_options_printed(name: str) -> None:
    """Three of three: a permanent, a spell, the other half."""
    options = ch.card_options(testkit.test_card(name))
    assert sorted(o.option for o in options) == [0, 1, 2]
    assert {o.printed for o in options} == {3}
