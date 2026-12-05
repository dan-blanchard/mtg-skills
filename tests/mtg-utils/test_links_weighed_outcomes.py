"""Either/or outcomes S4 to S7: the removal and mana numbers weigh a die's rows,
an "otherwise", a vote and a coin flip (ADR-0070's amendment "either/or
outcomes: dice, "otherwise", votes and coin flips, weighed").

Machinery tests on fictional links, each failing when its kind's read is
disabled (taken out of ``impact.WEIGHED`` / ``mana_impact.WEIGHED``), and real
cards (ADR-0056) through the public entries on the real boards. Each real
card's expected value is worked from its text: its links' readings before the
weighing (the pieces the number keeps: each row's or arm's own worth), times
the arm's chance by the rules, the arms of one roll added; the range around it
is narrower than its move."""

from __future__ import annotations

from dataclasses import dataclass, replace

import pytest

from mtg_utils._analysis.links import impact as removal
from mtg_utils._analysis.links import labels
from mtg_utils._analysis.links import mana_impact as mana
from mtg_utils._analysis.links.deaths import DeathLink
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, impact
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._analysis.links.outcomes import Branch, arm_chance
from mtg_utils.testkit import test_card

_BOARDS = (LIMITED, BRAWL, COMMANDER)
_CARD = {"name": "Imaginary Dicer", "type_line": "Sorcery", "cmc": 3}


def _death(*branch: Branch, verb: str, ability: str = "spell") -> DeathLink:
    """A fictional destroy of an opponent's creature by the fictional card's
    ``ability``, in the outcomes ``branch``; ``verb`` names it."""
    return DeathLink(
        card=_CARD["name"],
        route="destroy",
        rule="",
        certain=True,
        whose="theirs",
        reach="one",
        role="effect",
        delivery="spell",
        repeatable=False,
        verb=verb,
        ability=f"{_CARD['name']}|{ability}",
        branch=branch,
    )


def _removal(monkeypatch, worths: dict[DeathLink, float], board=COMMANDER) -> float:
    """``impact.impact`` of the fictional card on the opponents' side, its
    counted links ``worths``' keys, each read at its literal worth times the
    number's own chance of a use (``impact._chance``)."""

    def links(_card, **_kwargs):
        return list(worths)

    def worth(_card, link, board, _side, **_kwargs):
        return worths[link] * removal._chance(link, board)

    monkeypatch.setattr(removal, "counted_links", links)
    monkeypatch.setattr(removal, "card_link_impact", worth)
    # the cap on the creatures ever there is far above every sum below
    assert removal._ever(_CARD, board, "theirs") > 3.0
    return removal.impact(_CARD, board, "theirs")[0]


@dataclass(frozen=True)
class _Mana:
    """A fictional mana link: what the mana number's weighing reads of one."""

    verb: str
    branch: tuple[Branch, ...] = ()
    ability: str = f"{_CARD['name']}|spell"
    conditional: bool = False


def _mana(monkeypatch, worths: dict[_Mana, float]) -> float:
    """``mana_impact.mana_impact`` of the fictional card, its counted links
    ``worths``' keys, each read at its literal worth times its weighed arm's
    chance (as ``link_mana`` reads it), no land taken."""

    def links(_card, **_kwargs):
        return list(worths)

    def worth(link, _card, board, **_kwargs):
        chance = board.conditional if link.conditional else 1.0
        for one in removal.weighed_outcomes(link, mana.WEIGHED):
            chance *= arm_chance(one, value=board.conditional)
        return worths[link] * chance

    monkeypatch.setattr(mana, "counted_links", links)
    monkeypatch.setattr(mana, "link_mana", worth)
    monkeypatch.setattr(mana, "land_losses", lambda *_a, **_k: 0.0)
    return mana.mana_impact(_CARD, COMMANDER)[0]


def _within(got: float, want: float, tol: float) -> None:
    assert want - tol <= got <= want + tol, (got, want)


# ── S4: a die's rows ───────────────────────────────────────────────────────────

_ROLL = (_CARD["name"], "ability", 0, ("effect",))


def _row(arm: int, share: float, arms: int = 3) -> Branch:
    """Row ``arm`` of the fictional d20's results table, ``share`` of its
    faces (CR 706.1a: twenty equally likely outcomes; 706.3a)."""
    return Branch(_ROLL, "die", str(arm), arms, share, own=False)


def test_a_dies_rows_are_added_at_the_faces_each_covers(monkeypatch):
    """A d20's rows 1—9, 10—19 and 20, each a destroy worth 0.4, 0.8 and 2.0
    a use: 9/20 x 0.4 + 10/20 x 0.8 + 1/20 x 2.0 = 0.18 + 0.4 + 0.1 = 0.68,
    never the best row's 2.0 as if it always came up."""
    worths = {
        _death(_row(i, share), verb=f"row {i}"): worth
        for i, (share, worth) in enumerate(((0.45, 0.4), (0.5, 0.8), (0.05, 2.0)))
    }
    assert _removal(monkeypatch, worths) == pytest.approx(0.68)


def test_a_die_row_beside_a_link_in_no_row_keeps_the_better(monkeypatch):
    """Beside the rows (0.68 together), a destroy of the same ability in no
    row (1.0 a use, as "Choose target creature, then roll" would be) resolves
    with whichever row comes up: the better of the two, 1.0."""
    worths = {
        _death(_row(i, share), verb=f"row {i}"): worth
        for i, (share, worth) in enumerate(((0.45, 0.4), (0.5, 0.8), (0.05, 2.0)))
    }
    worths[_death(verb="apart")] = 1.0
    assert _removal(monkeypatch, worths) == pytest.approx(1.0)


def test_a_dies_mana_rows_are_added_at_their_faces(monkeypatch):
    """Mana rows 1—6, 7—14 and 15—20 of a d20 worth 4, 5 and 6 mana:
    6/20 x 4 + 8/20 x 5 + 6/20 x 6 = 1.2 + 2.0 + 1.8 = 5.0, never the best's 6."""
    worths = {
        _Mana(f"row {i}", (_row(i, share),)): worth
        for i, (share, worth) in enumerate(((0.3, 4.0), (0.4, 5.0), (0.3, 6.0)))
    }
    assert _mana(monkeypatch, worths) == pytest.approx(5.0)


@pytest.mark.parametrize(
    ("name", "want", "tol"),
    [
        # "Roll a d20. 1—9 | Thunderwave deals 3 damage to each creature.
        # 10—19 | You may choose a creature. Thunderwave deals 3 damage to each
        # creature not chosen this way. 20 | Thunderwave deals 6 damage to each
        # creature your opponents control." Each row's own reading on the
        # Commander board (the number before S4 took the best, row 20's
        # 5.817): 3.837, 1.284 and 5.817; 0.45 x 3.837 + 0.5 x 1.284 + 0.05 x
        # 5.817 = 1.727 + 0.642 + 0.291 = 2.659.
        ("Thunderwave", 2.659, 0.01),
        # "[0]: Roll a six-sided die. (...) 4 or 5 — Comet deals damage equal to
        # the number of loyalty counters on him to a creature or player": two
        # faces of six, its one removal row's reading 0.763: 0.763 / 3 = 0.254.
        ("Comet, Stellar Pup", 0.254, 0.01),
        # "1—9 | Choose an opponent. That player sacrifices a creature of their
        # choice. 10—19 | Each opponent sacrifices a creature of their choice.
        # 20 | Each opponent sacrifices a creature with the greatest power":
        # rows read 0.865, 1.884 and 1.884 (three opponents); 0.45 x 0.865 +
        # 0.5 x 1.884 + 0.05 x 1.884 = 0.389 + 0.942 + 0.094 = 1.425.
        ("Myrkul's Edict", 1.425, 0.01),
        # "1—9 | Each player sacrifices a permanent of their choice. 10—19 |
        # Each opponent sacrifices a permanent of their choice. 20 | Each
        # opponent sacrifices two permanents of their choice": 0.450, 0.450
        # and 0.723; 0.45 x 0.450 + 0.5 x 0.450 + 0.05 x 0.723 = 0.2025 +
        # 0.225 + 0.036 = 0.464.
        ("Earth-Cult Elemental", 0.464, 0.01),
        # "1—9 | Return it to its owner's hand. 10—19 | Its owner puts it on
        # their choice of the top or bottom of their library. 20 | Gain control
        # of it": the two leaving rows each 0.790, 0.95 x 0.790 = 0.750.
        ("Power of Persuasion", 0.750, 0.01),
    ],
)
def test_die_rows_in_the_removal_number(name, want, tol):
    _within(impact(test_card(name), COMMANDER, "theirs")[0], want, tol)


@pytest.mark.parametrize(
    ("name", "want", "tol"),
    [
        # "roll a 20-sided die. 1-6 | Add {R}{R}{R}{R}. 7-14 | Add
        # {R}{R}{R}{R}{R}. 15-20 | Add {R}{R}{R}{R}{R}{R}." Rows 2.524, 3.154 and
        # 3.785 on Commander: 0.3 x 2.524 + 0.4 x 3.154 + 0.3 x 3.785 = 0.757 +
        # 1.262 + 1.136 = 3.154 (main read row 15-20's 3.785).
        ('"Name Sticker" Goblin', 3.154, 0.01),
        # "Whenever this creature attacks, roll a d20. 1—9 | Create a Treasure
        # token. 10—19 | Create two Treasure tokens. 20 | Create three": 0.712,
        # 1.424 and 2.135; 0.45 x 0.712 + 0.5 x 1.424 + 0.05 x 2.135 = 0.320 +
        # 0.712 + 0.107 = 1.139.
        ("Hoarding Ogre", 1.139, 0.01),
        # "1—9 | You may put a land card from among those cards onto the
        # battlefield": 9 faces of 20 of the row's 3.211, 1.445.
        ("Journey to the Lost City", 1.445, 0.01),
        # "2—9 | Create five Treasure tokens": 8 faces of 20 of 0.834, 0.334.
        ("Treasure Chest", 0.334, 0.01),
    ],
)
def test_die_rows_in_the_mana_number(name, want, tol):
    _within(mana_made(test_card(name), COMMANDER), want, tol)


def test_comet_leaves_the_commander_removal_row():
    """Comet, Stellar Pup's 0.254 is under Commander's removal line (half a
    plain kill spell); it was in at 0.763."""
    assert not labels.removes_for_a_row(test_card("Comet, Stellar Pup"), COMMANDER)


def test_myrkuls_edict_leaves_the_commander_wipe_row_by_its_use():
    """The wipe row asks one use of the ability, its rows weighed together:
    the edict row takes 1.0 creature a use and each opponent's 2.178 on
    Commander (three opponents, each with a creature most turns), 0.45 x 1.0
    + 0.5 x 2.178 + 0.05 x 2.178 = 1.648, under the line of 2; read row by
    row, the 10—19 row's 2.178 alone was over it."""
    card = test_card("Myrkul's Edict")
    assert not labels.sweeps_for_a_row(card, COMMANDER)
    assert labels.removes_for_a_row(card, COMMANDER)


def test_a_search_whose_lands_arrive_in_two_rows_keeps_its_reading():
    """Druid of the Emerald Grove: "search your library for up to two basic land
    cards and reveal them, then roll a d20. 9 or less | Put those cards into
    your hand (...) 10—19 | Put one of those cards onto the battlefield tapped
    and the other into your hand (...) 20+ | Put those cards onto the
    battlefield tapped". The search's one link stands for the 10—19 row's
    land alone (the 20+ row's two have no link), so it takes no row and the
    number keeps its reading, 4.298 on Commander (held: weighing it would read
    0.5 x 4.298 = 2.149 where the text gives about 0.5 x 4.298 + 0.05 x two
    lands' worth)."""
    card = test_card("Druid of the Emerald Grove")
    (search,) = [link for link in card_mana_links(card) if link.kind == "land"]
    assert search.branch == ()
    _within(mana_made(card, COMMANDER), 4.298, 0.01)


def test_a_card_that_moves_itself_reads_no_rows_chance():
    """Loathsome Troll: "{3}{G}: Roll a d20. Activate only if this card is in
    your graveyard. 1—9 | Put this card on top of your library. 10—19 |
    Return this card to your hand." A link of the card itself reads the whole
    card a use and no chance of the use (its conditions are not read
    either), so its rows keep the best: 0.518 of your creatures on
    Commander, as before."""
    _within(impact(test_card("Loathsome Troll"), COMMANDER, "yours")[0], 0.518, 0.005)


# ── S5: "otherwise" ───────────────────────────────────────────────────────────

_IF = (_CARD["name"], "ability", 0, ())


def _otherwise(arm: str) -> Branch:
    """The fictional ability's "If [condition], [taken]. Otherwise, [rest]."
    (the record's ``otherwise`` outcome)."""
    return Branch(_IF, "otherwise", arm, 2, None, own=False)


def test_an_otherwise_arm_reads_the_rest_of_its_condition(monkeypatch):
    """ "If a creature died this turn, destroy target creature worth 0.6 a use.
    Otherwise, destroy target creature worth 0.5": the arm its condition
    gives reads the one condition value with its link (0.7 x 0.6 = 0.42), the
    other arm the rest of it (0.3 x 0.5 = 0.15), added: 0.57, never the
    better arm's 0.5 alone as if the condition never held."""
    taken = replace(_death(_otherwise("taken"), verb="if"), conditional=True)
    worths = {taken: 0.6, _death(_otherwise("rest"), verb="otherwise"): 0.5}
    assert _removal(monkeypatch, worths) == pytest.approx(0.7 * 0.6 + 0.3 * 0.5)


def test_an_otherwise_arm_alone_reads_the_rest(monkeypatch):
    """With nothing that removes in the arm its condition gives ("draw a card
    if a creature died this turn. Otherwise, each player sacrifices a
    creature" — Gravelighter), the "otherwise" arm alone: 0.3 x 0.8 = 0.24."""
    worths = {_death(_otherwise("rest"), verb="otherwise"): 0.8}
    assert _removal(monkeypatch, worths) == pytest.approx(0.24)


def test_an_otherwise_mana_arm_reads_the_rest(monkeypatch):
    """ "If you control an Eldrazi Spawn, create three (...) Otherwise, create
    one": three mana at the value, one at the rest, 0.7 x 3 + 0.3 x 1 = 2.4,
    never the better arm's 2.1."""
    worths = {
        _Mana("three", (_otherwise("taken"),), conditional=True): 3.0,
        _Mana("one", (_otherwise("rest"),)): 1.0,
    }
    assert _mana(monkeypatch, worths) == pytest.approx(2.4)


@pytest.mark.parametrize(
    ("name", "side", "want", "tol"),
    [
        # "At the beginning of each player's upkeep, that player may pay {2}. If
        # they do, they put a rope counter on a creature they control.
        # Otherwise, exile this artifact and each creature without a rope
        # counter on it": the exile is the "otherwise" arm, read at the one
        # condition value before S5 (2.298 on Commander), now at the rest of
        # it: 2.298 / 0.7 x 0.3 = 0.985 (the trigger repeats each upkeep now
        # no condition holds it to one use, but no use takes more than the
        # creatures ever there).
        ("Fraying Line", "theirs", 0.985, 0.01),
        # "When this creature enters, draw a card if a creature died this turn.
        # Otherwise, each player sacrifices a creature of their choice": 1.374
        # at the value, 1.374 / 0.7 x 0.3 = 0.589.
        ("Gravelighter", "theirs", 0.589, 0.01),
    ],
)
def test_otherwise_arms_in_the_removal_number(name, side, want, tol):
    _within(impact(test_card(name), COMMANDER, side)[0], want, tol)


def test_fraying_line_leaves_every_wipe_row():
    """One upkeep's exile at the rest of the condition: 2.755 creatures a use
    on Commander at the value, 2.755 / 0.7 x 0.3 = 1.181, under the line of 2;
    0.902 and 0.762 on limited and Brawl, 0.386 and 0.326, under 0.75."""
    card = test_card("Fraying Line")
    for board in _BOARDS:
        assert not labels.sweeps_for_a_row(card, board), board.name


def test_both_otherwise_arms_in_the_mana_number():
    """Brood Birthing: "If you control an Eldrazi Spawn, create three 0/1
    colorless Eldrazi Spawn creature tokens. They have "Sacrifice this token:
    Add {C}." Otherwise, create one of those tokens." Three Spawn at the one
    condition value read 1.821 on Commander, one Spawn 0.607 at it, so 0.867
    alone: 1.821 + 0.3 x 0.867 = 2.081 (main read the three alone)."""
    _within(mana_made(test_card("Brood Birthing"), COMMANDER), 2.081, 0.005)


def test_a_land_its_searcher_picks_keeps_its_reading():
    """Archdruid's Charm: "Put it onto the battlefield tapped if it's a land
    card. Otherwise, put it into your hand." Which card is found is the
    searcher's own pick (CR 701.23a), a free choice: the land arm is taken
    with no condition (``mana._decided_facts``), so weighing the "otherwise"
    gives it in full and the hand arm, which makes no mana, nothing: 3.851 on
    Commander, as before."""
    _within(mana_made(test_card("Archdruid's Charm"), COMMANDER), 3.851, 0.002)
