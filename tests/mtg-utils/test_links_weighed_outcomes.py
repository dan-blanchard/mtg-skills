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
from mtg_utils._analysis.links import labels, legacy
from mtg_utils._analysis.links import mana_impact as mana
from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.deaths import DeathLink
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, impact
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._analysis.links.outcomes import Branch, combine, never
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
        chance *= removal.outcomes_chance(link, board, mana.WEIGHED)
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
        # Commander board: 2.805, 2.805 (the creature not harmed is yours; typed
        # since phase v0.148.0, one creature's before) and 4.252; 0.45 x 2.805 +
        # 0.5 x 2.805 + 0.05 x 4.252 = 1.262 + 1.403 + 0.213 = 2.877.
        ("Thunderwave", 2.877, 0.01),
        # "[0]: Roll a six-sided die. (...) 4 or 5 — Comet deals damage equal to
        # the number of loyalty counters on him to a creature or player": two
        # faces of six, its one removal row's reading 0.763: 0.763 / 3 = 0.254 (before the hold's level; repinned after slice H).
        # Every turn it is out, 2.156 on Commander, a third of them: .719 x a creature of
        # toughness 5 or less there among three opponents' on .98 of its turns = .70
        # (the 6's two further uses unread, LOW)
        ("Comet, Stellar Pup", 0.70, 0.02),
        # "1—9 | Choose an opponent. That player sacrifices a creature of their
        # choice. 10—19 | Each opponent sacrifices a creature of their choice.
        # 20 | Each opponent sacrifices a creature with the greatest power":
        # rows read 0.865, 1.884 and 1.884 (three opponents); 0.45 x 0.865 +
        # 0.5 x 1.884 + 0.05 x 1.884 = 0.389 + 0.942 + 0.094 = 1.425 (before the hold's level; repinned after slice H).
        ("Myrkul's Edict", 1.125, 0.01),  # repinned: hold's level (slice H)
        # "1—9 | Each player sacrifices a permanent of their choice. 10—19 |
        # Each opponent sacrifices a permanent of their choice. 20 | Each
        # opponent sacrifices two permanents of their choice": 0.450, 0.450
        # and 0.723; 0.45 x 0.450 + 0.5 x 0.450 + 0.05 x 0.723 = 0.2025 + (before the hold's level; repinned after slice H)
        # 0.225 + 0.036 = 0.464 (before the hold's level; repinned after slice H).
        ("Earth-Cult Elemental", 0.292, 0.01),  # repinned: hold's level (slice H)
        # "1—9 | Return it to its owner's hand. 10—19 | Its owner puts it on
        # their choice of the top or bottom of their library. 20 | Gain control
        # of it": the two leaving rows each 0.790, 0.95 x 0.790 = 0.750 (before the hold's level; repinned after slice H).
        # row 1-9 returns it to hand (away .512 of its turns), row 10-19 lets its owner
        # choose top or bottom (a sorcery's, .65): .628 x (.45 x .512 + .5 x .65) = .349
        ("Power of Persuasion", 0.349, 0.01),
    ],
)
def test_die_rows_in_the_removal_number(name, want, tol):
    _within(impact(test_card(name), COMMANDER, "theirs")[0], want, tol)


@pytest.mark.parametrize(
    ("name", "want", "tol"),
    [
        # "roll a 20-sided die. 1-6 | Add {R}{R}{R}{R}. 7-14 | Add
        # {R}{R}{R}{R}{R}. 15-20 | Add {R}{R}{R}{R}{R}{R}." Rows 2.524, 3.154 (before the hold's level; repinned after slice H) and
        # 3.785 on Commander: 0.3 x 2.524 + 0.4 x 3.154 (before the hold's level; repinned after slice H) + 0.3 x 3.785 = 0.757 +
        # 1.262 + 1.136 = 3.154 (before the hold's level; repinned after slice H) (main read row 15-20's 3.785).
        ('"Name Sticker" Goblin', 2.398, 0.01),  # repinned: hold's level (slice H)
        # "Whenever this creature attacks, roll a d20. 1—9 | Create a Treasure
        # token. 10—19 | Create two Treasure tokens. 20 | Create three": 0.712,
        # 1.424 and 2.135; 0.45 x 0.712 + 0.5 x 1.424 + 0.05 x 2.135 = 0.320 + (before the hold's level; repinned after slice H)
        # 0.712 + 0.107 = 1.139 (before the hold's level; repinned after slice H).
        ("Hoarding Ogre", 0.808, 0.01),  # repinned: hold's level (slice H)
        # "1—9 | You may put a land card from among those cards onto the
        # battlefield": 9 faces of 20 of the row's 3.211, 1.445 (before the hold's level; repinned after slice H).
        # Every upkeep, 1.99 on Commander, x .45 x the 4.22 turns a land put then taps:
        # 3.78 (HIGH: one of the four cards is a land on .87 of them, 3.29)
        ("Journey to the Lost City", 3.78, 0.02),
        # "2—9 | Create five Treasure tokens": 8 faces of 20 of 0.834, 0.334 (before the hold's level; repinned after slice H).
        ("Treasure Chest", 0.258, 0.01),  # repinned: hold's level (slice H)
    ],
)
def test_die_rows_in_the_mana_number(name, want, tol):
    _within(mana_made(test_card(name), COMMANDER), want, tol)


def test_comet_is_in_the_commander_removal_row():
    """Comet, Stellar Pup's 0.70 is over Commander's removal line (half a plain kill
    spell): its [0] is used each turn it is out, five damage on a third of them. It was
    under the line only while a counted amount came once a game (0.197)."""
    assert labels.removes_for_a_row(test_card("Comet, Stellar Pup"), COMMANDER)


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
    number keeps its reading, 4.298 (before the hold's level; repinned after slice H) on Commander (held: weighing it would read
    0.5 x 4.298 (before the hold's level; repinned after slice H) = 2.149 where the text gives about 0.5 x 4.298 + 0.05 x two
    lands' worth)."""
    card = test_card("Druid of the Emerald Grove")
    (search,) = [link for link in card_mana_links(card) if link.kind == "land"]
    assert search.branch == ()
    _within(mana_made(card, COMMANDER), 3.051, 0.01)  # repinned: hold's level (slice H)


def test_a_card_that_moves_itself_from_the_graveyard_leaves_nothing():
    """Loathsome Troll: "{3}{G}: Roll a d20. Activate only if this card is in
    your graveyard. 1—9 | Put this card on top of your library. 10—19 |
    Return this card to your hand.": no creature of yours leaves the
    battlefield."""
    assert impact(test_card("Loathsome Troll"), COMMANDER, "yours")[0] == 0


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
        # counter on it": the "if" is the step's player's option, the
        # controller's own on their own upkeep (the owner's ruling G61), and
        # the exile, which takes the artifact, comes once: whole, 3.283 (before the hold's level; repinned after slice H) (held
        # at the one condition value before, 0.70 x 3.283 (before the hold's level; repinned after slice H) = 2.298; weighed at
        # the rest of it, 0.30 x 3.283 (before the hold's level; repinned after slice H) = 0.985).
        ("Fraying Line", "theirs", 2.540, 0.01),  # repinned: hold's level (slice H)
        # "When this creature enters, draw a card if a creature died this turn.
        # Otherwise, each player sacrifices a creature of their choice": 1.374
        # at the value, 1.374 / 0.7 x 0.3 = 0.589 (before the hold's level; repinned after slice H).
        ("Gravelighter", "theirs", 0.817, 0.01),  # a creature died: .45 on a cast
    ],
)
def test_otherwise_arms_in_the_removal_number(name, side, want, tol):
    _within(impact(test_card(name), COMMANDER, side)[0], want, tol)


def test_fraying_line_stays_in_every_wipe_row():
    """One exile of the opposing creatures without a rope counter, read whole
    (the owner's ruling G61): 3.936 creatures a use on Commander, over the
    line of 2; 1.288 and 1.088 on limited and Brawl, over 0.75 (held at the
    one condition value before: 2.755, 0.902 and 0.762; weighed at the rest
    of it, 1.181, 0.386 and 0.326, it would leave every wipe row)."""
    card = test_card("Fraying Line")
    for board in _BOARDS:
        assert labels.sweeps_for_a_row(card, board), board.name


def test_both_otherwise_arms_in_the_mana_number():
    """Brood Birthing: "If you control an Eldrazi Spawn, create three 0/1
    colorless Eldrazi Spawn creature tokens. They have "Sacrifice this token:
    Add {C}." Otherwise, create one of those tokens." Three Spawn at the one
    condition value read 1.821 on Commander, one Spawn 0.607 at it, so 0.867
    alone: 1.821 + 0.3 x 0.867 = 2.081 (before the hold's level; repinned after slice H) (main read the three alone)."""
    _within(
        mana_made(test_card("Brood Birthing"), COMMANDER), 1.642, 0.005
    )  # repinned: hold's level (slice H)


def test_a_land_its_searcher_picks_keeps_its_reading():
    """Archdruid's Charm: "Put it onto the battlefield tapped if it's a land
    card. Otherwise, put it into your hand." Which card is found is the
    searcher's own pick (CR 701.23a), a free choice: the land arm is taken
    with no condition (``mana._decided_facts``), so weighing the "otherwise"
    gives it in full and the hand arm, which makes no mana, nothing: 3.851 (before the hold's level; repinned after slice H) on
    Commander, as before."""
    _within(
        mana_made(test_card("Archdruid's Charm"), COMMANDER), 3.063, 0.002
    )  # repinned: hold's level (slice H)


# ── S6: votes ─────────────────────────────────────────────────────────────────

_VOTE = (_CARD["name"], "ability", 0, ("effect", "vote"))


def _choice(arm: str, tie: str = "1") -> Branch:
    """A choice of the fictional card's vote ("Will of the council — Starting
    with you, each player votes for [0] or [1]. (...) If [1] gets more votes
    or the vote is tied, ..."): each player votes, a tie gives ``tie``."""
    return Branch(
        _VOTE,
        "vote",
        arm,
        2,
        None,
        own=False,
        voters="each_player",
        tie_rule="arm",
        tie_arm=tie,
    )


def test_a_vote_reads_its_smaller_outcome_among_several_opponents(monkeypatch):
    """Commander (three opponents): a vote whose choices destroy worth 0.5
    and 1.2 a use reads the smaller, 0.5 (the vote ruling), never the
    better as if the vote always went the controller's way."""
    worths = {
        _death(_choice("0"), verb="first"): 0.5,
        _death(_choice("1"), verb="second"): 1.2,
    }
    assert COMMANDER.opponents == 3
    assert _removal(monkeypatch, worths) == pytest.approx(0.5)


def test_a_vote_against_one_opponent_reads_what_its_controller_forces(monkeypatch):
    """One opponent: the controller votes for the choice a tie gives (the
    second) and gets it whatever the other player votes (the vote ruling:
    the outcome "the controller can force with their own vote and the card's
    stated tie rule"): 0.5 for the tie's choice, though the other reads 1.2;
    with the tie giving the first choice, 1.2."""
    assert LIMITED.opponents == 1
    worths = {
        _death(_choice("0"), verb="first"): 1.2,
        _death(_choice("1"), verb="second"): 0.5,
    }
    assert _removal(monkeypatch, worths, LIMITED) == pytest.approx(0.5)
    other = {
        _death(_choice("0", tie="0"), verb="first"): 1.2,
        _death(_choice("1", tie="0"), verb="second"): 0.5,
    }
    assert _removal(monkeypatch, other, LIMITED) == pytest.approx(1.2)


def test_a_vote_with_nothing_on_one_choice_reads_nothing_among_several(monkeypatch):
    """Only the first choice destroys (1.2): among three opponents the
    smaller outcome is the second's nothing, 0; against one opponent the
    controller forces the tie's choice, the second, also 0, and with the tie
    on the first, 1.2."""
    assert _removal(monkeypatch, {_death(_choice("0"), verb="first"): 1.2}) == 0.0
    one = {_death(_choice("0"), verb="first"): 1.2}
    assert _removal(monkeypatch, one, LIMITED) == 0.0
    tied = {_death(_choice("0", tie="0"), verb="first"): 1.2}
    assert _removal(monkeypatch, tied, LIMITED) == pytest.approx(1.2)


def test_the_card_draw_number_reads_the_forced_choice_against_one_opponent():
    """The shared weighing card draw calls (``outcomes.combine``, added
    within a unit): draws worth 3 on the tie's choice and nothing on the
    other read 3 against one opponent, 0 against three."""

    class _Draw:
        def __init__(self, arm: str) -> None:
            self.branch = (_choice(arm),)

    items = [(3.0, _Draw("1"))]
    assert combine(items, value=0.7, opponents=1) == pytest.approx(3.0)
    assert combine(items, value=0.7, opponents=3) == 0.0


@pytest.mark.parametrize(
    ("name", "want"),
    [
        # "If condemnation gets more votes or the vote is tied, destroy all
        # creatures other than this creature": the sweep reads 1.672 on limited
        # and 1.627 on Brawl, the controller's vote forcing condemnation; on
        # Commander the smaller outcome is grace's, which removes nothing: 0
        # (it read 6.841).
        (
            "Magister of Worth",
            (1.6992, 0.941, 0.0),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # "If carnage gets more votes, sacrifice this artifact and destroy all
        # nonland permanents. If homage gets more votes or the vote is tied,
        # draw a card": the tie gives homage, no removal, and so does the
        # smaller outcome on Commander: 0 everywhere (3.070 on Commander).
        ("Coercive Portal", (0.0, 0.0, 0.0)),
        # "If sickness gets more votes, creatures your opponents control get
        # -2/-2 (...) If psychosis gets more votes or the vote is tied, each
        # opponent discards two cards": 0 everywhere (2.537 on Commander).
        ("Bite of the Black Rose", (0.0, 0.0, 0.0)),
        # "If death gets more votes, each opponent sacrifices a creature of their
        # choice. If torture gets more votes or the vote is tied, each opponent
        # loses 4 life": 0 everywhere (1.884 on Commander).
        ("Tyrant's Choice", (0.0, 0.0, 0.0)),
    ],
)
def test_votes_in_the_removal_number(name, want):
    card = test_card(name)
    for board, value in zip(_BOARDS, want, strict=True):
        _within(impact(card, board, "theirs")[0], value, 0.005)


@pytest.mark.parametrize(
    ("name", "want"),
    [
        # "If time gets more votes, take an extra turn after this one. If
        # knowledge gets more votes or the vote is tied, draw three cards":
        # the three cards read 2.103 on limited and 2.185 on Brawl, which the
        # controller's vote forces against one opponent; the smaller outcome
        # among three is time's, no card: 0 on Commander (0 everywhere before).
        (
            "Plea for Power",
            (2.103, 1.491, 0.0),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # homage's "draw a card" each upkeep: 1.494 and 1.986, 0 on Commander
        (
            "Coercive Portal",
            (1.494, 1.311, 0.0),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # "If return gets more votes, each player returns up to two cards from
        # their graveyard to their hand (...) If embark gets more votes or the
        # vote is tied, each player may discard their hand and draw seven
        # cards": embark forced, 2.778 and 2.825 (1.402 and 1.457 before, the
        # smaller); on Commander the smaller, return's 1.599 (before the hold's level; repinned after slice H), as before.
        (
            "Sail into the West",
            (2.778, 1.856, 1.169),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # guidance's "draw a card": an Elf of the average deck, 0 on Commander
        (
            "Galadriel, Elven-Queen",
            (0.081, 0.074, 0.0),  # another Elf entered this turn: .04, counted
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
def test_votes_in_the_card_draw_number(name, want):
    card = test_card(name)
    for board, value in zip(_BOARDS, want, strict=True):
        _within(cards_gained(card, board), value, 0.005)


def test_votes_leave_the_rows():
    """Bite of the Black Rose and Tyrant's Choice leave the removal row on
    every board, Magister of Worth Commander's; Coercive Portal and Bite of the
    Black Rose leave every wipe row, Magister of Worth and Tyrant's Choice
    Commander's (a use of each reads its vote's outcome)."""
    for name in ("Bite of the Black Rose", "Tyrant's Choice"):
        card = test_card(name)
        assert not any(labels.removes_for_a_row(card, b) for b in _BOARDS), name
    assert not labels.removes_for_a_row(test_card("Magister of Worth"), COMMANDER)
    for name in ("Coercive Portal", "Bite of the Black Rose"):
        card = test_card(name)
        assert not any(labels.sweeps_for_a_row(card, b) for b in _BOARDS), name
    for name in ("Magister of Worth", "Tyrant's Choice"):
        assert not labels.sweeps_for_a_row(test_card(name), COMMANDER), name


def test_a_vote_outcome_the_controller_cannot_bring_about_is_never():
    """``outcomes.never``, the one test the weighing and the rows' labels read
    (the owner's ruling G64 of 2026-12-06): against one opponent the outcome
    the controller's own vote and the tie rule force comes and the other
    never; against more opponents, who outvote the controller, the vote reads
    its smaller outcome and no outcome is the forced one; a coin flip's and a
    die's outcomes happen."""
    assert never(_choice("1"), 1) is False
    assert never(_choice("0"), 1) is True
    assert never(_choice("0"), 3) is True
    assert never(_choice("1"), 3) is True
    flip = Branch(_VOTE, "flip", "win_effect", 2, 0.5, own=False)
    die = Branch(_VOTE, "die", "0", 3, 0.3, own=False)
    assert never(flip, 1) is False
    assert never(die, 3) is False


def test_a_noncreature_removal_only_in_a_never_outcome_leaves_the_removal_row():
    """Coercive Portal: "Will of the council — At the beginning of your upkeep,
    starting with you, each player votes for carnage or homage. If carnage gets
    more votes, sacrifice this artifact and destroy all nonland permanents. If
    homage gets more votes or the vote is tied, draw a card." Its destroy takes
    noncreature permanents, which the removal row counts by the label alone,
    but sits only in carnage, an outcome read as never on every board: against
    one opponent the controller's carnage vote can at best tie, and the tie is
    homage; against more they outvote it (G64; its removal number reads 0 on
    every board already). It counted on every board before."""
    card = test_card("Coercive Portal")
    assert not any(labels.removes_for_a_row(card, board) for board in _BOARDS)
    assert labels.takes_another_permanent(card, removal.side_share("theirs"))


def test_a_never_outcome_adds_no_event_to_the_removal_floor():
    """The interaction row's floor in events (``roles.removals_a_game``) counts
    a card that takes a noncreature permanent as one removal a game only
    where its link sits in no outcome read as never on the board (the shared
    ``outcomes.never``, G64): Coercive Portal's carnage, never on any board,
    adds nothing (it added 1.0 on every board), its removal number being 0."""
    from mtg_utils._analysis.roles import removals_a_game

    card = test_card("Coercive Portal")
    for board in _BOARDS:
        assert removals_a_game(card, board) == 0.0, board.name


# ── S7: coin flips ────────────────────────────────────────────────────────────

_FLIP = (_CARD["name"], "ability", 0, ("effect", "flip"))


def _side(arm: str) -> Branch:
    """The fictional ability's "Flip a coin. If you win the flip, [win].
    If you lose the flip, [lose]." (CR 705.2)."""
    return Branch(_FLIP, "flip", arm, 2, 0.5, own=False)


def test_a_coin_flips_sides_are_added_at_one_half(monkeypatch):
    """A win that destroys 0.8 a use and a loss that destroys 0.4: one half
    each (CR 705.1: "equal likelihood that either side lands face up"; the
    owner's ruling G56), added: 0.4 + 0.2 = 0.6, never the win's 0.8 as if
    the coin always came up the controller's way."""
    worths = {
        _death(_side("win_effect"), verb="win"): 0.8,
        _death(_side("lose_effect"), verb="lose"): 0.4,
    }
    assert _removal(monkeypatch, worths) == pytest.approx(0.6)


def test_a_flip_won_alone_reads_its_half_of_mana(monkeypatch):
    """ "{1}: Flip a coin. If you win the flip, add {C}{C}" read at 2.0 a use:
    1.0."""
    worths = {_Mana("win", (_side("win_effect"),)): 2.0}
    assert _mana(monkeypatch, worths) == pytest.approx(1.0)


def test_a_flip_whose_arms_take_creatures_of_other_sides_is_not_added(monkeypatch):
    """A win that destroys an opponent's creature (0.8) and a loss that
    destroys any creature (0.8), as "You choose target creature an opponent
    controls, and that opponent chooses target creature" reads, the record
    holding no chooser for the loss's target: held, the arms not added, the
    better at its half, 0.4 (added they would read 0.8)."""
    lose = replace(_death(_side("lose_effect"), verb="lose"), whose="either")
    worths = {_death(_side("win_effect"), verb="win"): 0.8, lose: 0.8}
    assert _removal(monkeypatch, worths) == pytest.approx(0.4)


def _held_by_row(rec: tm.Terms, flag: str, **read: object) -> DeathLink:
    """The fictional destroy whose instruction the record ``rec`` holds, its
    ``branch`` and ``conditional`` read as the removal table's row ``flag``
    alone reads them where it holds (``legacy._read_for``, as
    ``legacy.death_facts`` reads every row); ``read`` the rest of what the
    row's predicate reads of the link (its unit)."""
    site = tm.Site(None, None, tm.TermsKey(*_FLIP), rec, None)  # type: ignore[arg-type]
    d = legacy.DeathRead(
        site=site, via=legacy.VIA_INSTRUCTION, root=object(), node=object(), **read
    )
    rows = [dep for dep in legacy.DEATH if dep.flag == flag and dep.applies(d)]
    return replace(
        _death(*legacy.branches(legacy._read_for("branch", rows, d)), verb="win"),
        conditional=tm.conditional(legacy._read_for("conditional", rows, d)),
    )


def _flip_record(*missing: str) -> tm.Terms:
    """The record of the fictional "Flip a coin. If you win the flip, destroy
    target creature." instruction: the flip's win outcome, ``missing`` the
    outcomes the text gives that hold no instruction
    (``terms.Outcome.missing``)."""
    win = tm.Outcome(
        group=tm.TermsKey(*_FLIP),
        kind="flip",
        arm="win_effect",
        arms=2,
        share=0.5,
        times=1,
        own=False,
        held=None,
        voters="",
        tie_rule="",
        tie_arm=None,
        settled_by="chance",
        missing=missing,
    )
    return tm.Terms(
        role="instruction", ability=tm.TermsKey(*_FLIP[:3], ()), outcome=(win,)
    )


def test_a_flip_the_record_holds_in_part_keeps_the_condition_value(monkeypatch):
    """A win that destroys 0.8 a use, in a flip whose loss the text gives and
    the record holds no outcome for ("Otherwise, this Equipment deals 1 damage
    to it" parked after the flip; a loss skipped as the card's own drawback):
    held by row DEATH L5b, read as before either/or outcomes' S7, the flip a
    condition and no outcome: 0.7 x 0.8 = 0.56, not the win's half, 0.4,
    beside a loss the number cannot see. A flip whose text gives the win
    alone ("If you win the flip, destroy that creature") is weighed: 0.4."""
    held = _held_by_row(_flip_record("lose_effect"), "L5b")
    assert held.branch == ()
    assert _removal(monkeypatch, {held: 0.8}) == pytest.approx(0.7 * 0.8)
    whole = _held_by_row(_flip_record(), "L5b")
    assert whole.branch == (_side("win_effect"),)
    assert _removal(monkeypatch, {whole: 0.8}) == pytest.approx(0.4)


@pytest.mark.parametrize(
    ("name", "side", "want", "tol"),
    [
        # "{T}: Flip a coin. If you win the flip, destroy all nonland
        # permanents." Its sweep read each turn it is out at its rate, 4.104
        # opposing creatures on Commander with no chance at all, now at one
        # half: 2.052 (before the hold's level; repinned after slice H). Before, the flip was a condition and the count-once
        # ceiling read min(once, 0.70 x repeating) = 0.70 x 4.104 = 2.872 (its (before the hold's level; repinned after slice H)
        # repeating reading the smaller); a flip's chance is no condition for
        # the ceiling, so the half multiplies the repeating reading.
        ("Boompile", "theirs", 2.206, 0.01),  # repinned: timed as a sweep
        # "When this creature dies, flip a coin. If you lose the flip, it deals
        # 4 damage to each creature and each player": 3.476 at no chance, 1.738 (before the hold's level; repinned after slice H).
        # as often as it leaves: .790 x the 1.135 of a four-drop's own death
        ("Volatile Rig", "theirs", 0.897, 0.01),
        # "Flip a coin. If you win the flip, destroy all creatures with power 2
        # or less. If you lose the flip, destroy all creatures with power 3 or
        # greater": 3.874 and 1.943 at no chance, each a half, added: 1.937 +
        # 0.971 = 2.909 (before the hold's level; repinned after slice H) (main read the better at the value, 0.70 x 3.874 =
        # 2.712).
        ("Puppet's Verdict", "theirs", 2.314, 0.01),  # repinned: hold's level (slice H)
        # "{4}, {T}: Flip a coin. If you win the flip, destroy target creature
        # an opponent controls. If you lose the flip, destroy target creature
        # you control unless you pay {3} and repeat this process." The loss,
        # which phase types, is skipped as the card's own drawback, so the
        # record holds no outcome for it: held (row DEATH L5b), the flip read
        # as before S7, a condition: 0.70 x 0.749 repeating = 0.524 (before the hold's level; repinned after slice H) (weighed it
        # read 0.374).
        ("Crooked Scales", "theirs", 0.405, 0.005),  # repinned: hold's level (slice H)
        # "Flip a coin. If you win the flip, exile the chosen creature.
        # Otherwise, this Equipment deals 1 damage to it": the loss parked
        # after the flip is the flip's other outcome since record fixes, part
        # four, fix 4 (``reads.parked_flip_otherwise``; row DEATH L5b held it
        # before, the exile's 0.70 x 0.803 = 0.562): each side a half, added, (before the hold's level; repinned after slice H)
        # the exile's 0.5 x 0.803 = 0.401 and the 1 damage's 0.5 x 0.508 = (before the hold's level; repinned after slice H)
        # 0.254 (its reading the number's own), 0.656 (before the hold's level; repinned after slice H).
        ("Plasma Caster", "theirs", 0.611, 0.005),  # repinned: hold's level (slice H)
        # "Flip a coin. If you win the flip, Winter Sky deals 1 damage to each
        # creature and each player": 1.378 a half, 0.689 (before the hold's level; repinned after slice H).
        ("Winter Sky", "theirs", 0.582, 0.005),  # repinned: hold's level (slice H)
        # "{T}: You choose target creature an opponent controls, and that
        # opponent chooses target creature. Flip a coin. If you win the flip,
        # destroy the creature you chose. If you lose the flip, destroy the
        # creature your opponent chose." Held: the arms are not added (the
        # record holds no chooser for the loss's target, which the opponent
        # aims), the better at its half: the win's 0.725 repeating, 0.3625 (before the hold's level; repinned after slice H) (the
        # win alone, by the text; added it would read 0.725 and enter the
        # removal row). Your side: the loss, which takes one of yours, 0.742 a
        # half, 0.371 (before the hold's level; repinned after slice H).
        ("Mogg Assassin", "theirs", 0.276, 0.005),  # repinned: hold's level (slice H)
        ("Mogg Assassin", "yours", 0.282, 0.005),  # repinned: hold's level (slice H)
        # "{T}: Flip a coin. If you win the flip, this creature deals 2 damage
        # to any target. If you lose the flip, this creature deals 2 damage to
        # itself": the damage to any target 0.417 a half, 0.209, and the card
        # itself, read whole and at no chance (a link of the card itself reads
        # no chance of the use), 0.607: 0.816 (before the hold's level; repinned after slice H) of your creatures (0.899).
        (
            "Goblin Bangchuckers",
            "yours",
            0.579,
            0.005,
        ),  # repinned: hold's level (slice H)
    ],
)
def test_coin_flips_in_the_removal_number(name, side, want, tol):
    _within(impact(test_card(name), COMMANDER, side)[0], want, tol)


@pytest.mark.parametrize(
    ("name", "want"),
    [
        # a clash (CR 701.30d: no chance is fixed): "If you win, this creature
        # deals 4 damage to each creature blocking it", the one condition value
        # kept (G56, row DEATH L5): 0.70 x 1.232 = 0.862 (before the hold's level; repinned after slice H), as before
        ("Fire Juggler", 0.655),  # repinned: hold's level (slice H)
        # "each player flips a coin. Each player whose coin comes up tails
        # sacrifices a creature of their choice": phase types the flip with no
        # outcome, the clause after it parked; since record fixes, part three,
        # fix 8 (DEATH L16b deleted) one side of each player's coin, a half in
        # place of the one condition value: 1.063 x 0.5 / 0.70 = 0.759 (before the hold's level; repinned after slice H)
        ("Goblin Assassin", 0.514),  # repinned: hold's level (slice H)
    ],
)
def test_a_clash_and_a_parked_flip_in_the_removal_number(name, want):
    _within(impact(test_card(name), COMMANDER, "theirs")[0], want, 0.005)


def test_coin_flips_cross_the_rows():
    """Creepy Doll leaves limited's removal row; Mogg Assassin, held, stays
    out of Commander's; Crooked Scales, held by row DEATH L5b, stays in every
    removal row, as before S7 (weighed, it left limited's and Commander's),
    and Plasma Caster, its lost flip held as an outcome since record fixes,
    part four, fix 4, stays in every one. Boompile's
    sweep of nonland permanents is timed as one of creatures now (removal
    leftovers, reading 3) and enters Brawl's wipe row; Volatile Rig leaves
    Brawl's and Commander's (0.578, 1.968). Puppet's Verdict stays in
    Brawl's: one use is both sweeps, 0.656 + 0.329 = 0.985 (each alone under
    the line)."""
    for name in ("Crooked Scales", "Plasma Caster"):
        card = test_card(name)
        assert all(labels.removes_for_a_row(card, b) for b in _BOARDS), name
    assert not labels.removes_for_a_row(test_card("Creepy Doll"), LIMITED)
    assert not labels.removes_for_a_row(test_card("Mogg Assassin"), COMMANDER)
    assert labels.sweeps_for_a_row(test_card("Boompile"), BRAWL)
    rig = test_card("Volatile Rig")
    assert not labels.sweeps_for_a_row(rig, BRAWL)
    assert not labels.sweeps_for_a_row(rig, COMMANDER)
    assert labels.sweeps_for_a_row(test_card("Puppet's Verdict"), BRAWL)
