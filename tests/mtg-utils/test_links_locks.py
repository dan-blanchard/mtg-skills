"""The locks family and its count (``links.locks``, ``links.lock_impact``): ADR-0070's
amendment "the quick pass: locked and blanked creatures".

Each value is checked on a real card through the public entry
(``lock_impact.creatures_locked``) on the real boards, inside a two-sided range around
a hand value from ``impact/quick-pass/locks/hand.py`` (which does not call this code):
an Aura's lock or blank is one event a cast held for a target (the share of seen copies
cast x ``Board.timed_takes``, 1 with no narrowing), its turns the Aura's own turns out
after the cast.
"""

from __future__ import annotations

import ast
import inspect
import pathlib

import pytest

from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import lock_impact as lki
from mtg_utils._analysis.links import locks as lk
from mtg_utils.testkit import test_card

#: The range around a hand value: 1% either side (the hand values are the code's to
#: five places; a neighbouring wrong reading, a second mana value's cast share or
#: turns out without the wait, is several percent away).
_REL = 0.01

_BOARDS = {"limited": im.LIMITED, "brawl": im.BRAWL, "commander": im.COMMANDER}


def _between(value: float, hand: float) -> bool:
    return hand * (1 - _REL) <= value <= hand * (1 + _REL)


def _locked(name: str, board: str) -> lki.Locked:
    return lki.creatures_locked(test_card(name), _BOARDS[board])


@pytest.mark.parametrize(
    ("name", "board", "attack", "block", "blanked", "turns"),
    [
        # Pacifism: "can't attack or block", two statics: both units, one event
        ("Pacifism", "limited", 0.82996, 0.82996, 0.0, 2.33439),
        ("Pacifism", "brawl", 0.78276, 0.78276, 0.0, 2.27290),
        ("Pacifism", "commander", 0.81714, 0.81714, 0.0, 2.92228),
        # a blank with a set body (a 0/2 Toy): blanked alone, the body unread
        ("Unable to Scream", "limited", 0.0, 0.0, 0.88057, 2.23620),
        ("Unable to Scream", "brawl", 0.0, 0.0, 0.82167, 2.61245),
        ("Unable to Scream", "commander", 0.0, 0.0, 0.84613, 3.20781),
        # one "can't attack or block" static: both units from one link
        ("Faith's Fetters", "limited", 0.68881, 0.68881, 0.0, 1.57310),
        ("Faith's Fetters", "brawl", 0.57926, 0.57926, 0.0, 1.38001),
        ("Faith's Fetters", "commander", 0.64529, 0.64529, 0.0, 1.99108),
        # a blank that leaves it attacking (a 3/3 Elk): never kept from attacking
        ("Kenrith's Transformation", "limited", 0.0, 0.0, 0.82996, 2.33439),
        # an Aura on an opponent's creature only
        ("Honest Work", "limited", 0.0, 0.0, 0.88057, 2.23620),
        # an Aura that ends itself by its own counters is not an opponent's choice
        ("Heliod's Punishment", "limited", 0.82996, 0.82996, 0.82996, 2.33439),
        # a blank that leaves it a creature, its exile a SEPARATE paid ability: the lock
        # counts on the .452 of its .76 casts whose creature is not one of the .416
        # exiled (.82996 and 2.33439 of them all)
        ("Utter Insignificance", "limited", 0.0, 0.0, 0.3751, 1.0550),
        # a SHRINK on the bearer is no boost of yours: a lock, on the .533 of its casts
        # whose creature the -1/-1 does not kill (.88057 and 2.23620 of them all)
        ("Clawing Torment", "limited", 0.0, 0.4693, 0.0, 1.1917),
    ],
)
# invariant: these locks stay; Imprisoned left the rows (a removal now)
def test_an_aura_lock_is_one_event_a_cast(name, board, attack, block, blanked, turns):
    got = _locked(name, board)
    for value, hand in (
        (got.attack, attack),
        (got.block, block),
        (got.blanked, blanked),
        (got.turns, turns),
    ):
        assert _between(value, hand) if hand else value == 0
    assert got.status == ("stated" if board == "limited" else lki.QUICK)


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Ghostly Prison", lki.TAX),
        # whom it holds no share of the board counts
        ("Eriette of the Charmed Apple", lki.GROUP_STATIC),
        ("Bedlam", lki.SYMMETRIC),
        ("Glacial Chasm", lki.OWN_LOCK),
        ("Onakke Oathkeeper", lki.CONDITION),
        # a steal by designation (the monarch controls it): a steal, not a lock
        ("Fealty to the Realm", lki.STOLEN),
        # an Aura that boosts its bearer is one for your own creature
        ("Vow of Duty", lki.BOOSTS_BEARER),
        ("Vow of Lightning", lki.BOOSTS_BEARER),
        # a blank that also ends it being a creature: the removal number's event
        ("Minimus Containment", lki.ENDS_CREATURE),
        ("Imprisoned in the Moon", lki.ENDS_CREATURE),
        ("Sugar Coat", lki.ENDS_CREATURE),
        # the opponent may pay to destroy the Aura
        ("Detention Vortex", lki.OPPONENT_DECIDES),
        ("Nils, Discipline Enforcer", lki.TAX),
        ("Toxicrene", lki.LANDS_LOCKED),
    ],
)
# invariant: a bestowed lock has left the list (``test_links_popular_gaps``)
def test_an_unsized_link_reads_nothing_with_its_word(name, word):
    got = _locked(name, "limited")
    assert (got.attack, got.block, got.blanked, got.turns) == (0, 0, 0, 0)
    assert got.status == ""
    assert word in {w for w, _what in got.left}


@pytest.mark.parametrize(
    ("name", "points"), [("Vow of Duty", 3.268), ("Vow of Lightning", 3.449)]
)
def test_an_aura_that_boosts_its_bearer_keeps_its_boosts_figure(name, points):
    """The locks family reads no figure of it (the word is the test above); the
    boosts family's number of the same Aura stands."""
    assert abs(bi.boosted(test_card(name), im.LIMITED).yours - points) < 0.05
    assert not lk.card_lock_links(test_card(name))[0].stolen


def test_a_steal_by_designation_is_stolen():
    (link,) = lk.card_lock_links(test_card("Fealty to the Realm"))
    assert link.stolen
    assert not any(x.stolen for x in lk.card_lock_links(test_card("Pacifism")))


def test_a_cant_attack_you_group_static_binds_the_opponents_alone():
    (link,) = lk.card_lock_links(test_card("Sandwurm Convergence"))
    assert (link.held, link.side) == (lk.STATIC, "theirs")
    # those that fly as it comes: .15 of theirs (1.4 to 3.6 by turn), .56 casts
    board = _BOARDS["limited"]
    got = lki.creatures_locked(test_card("Sandwurm Convergence"), board)
    assert 0.1 < got.attack < 0.35
    assert got.turns == got.block == 0


def test_either_sides_lock_is_counted_on_theirs_and_yours_is_apart():
    """The owner's "keep own-target uses": Pacifism's link keeps both sides, the
    number counts the opponents' and leaves yours with its word; an Aura that
    enchants only an opponent's creature leaves nothing of yours."""
    assert lki.OWN_LOCK in {w for w, _what in _locked("Pacifism", "limited").left}
    assert not _locked("Honest Work", "limited").left


def test_the_links_say_what_is_restricted_and_whom():
    pacifism = lk.card_lock_links(test_card("Pacifism"))
    assert sorted(link.what for link in pacifism) == [lk.ATTACK, lk.BLOCK]
    assert {(link.held, link.who, link.side) for link in pacifism} == {
        (lk.ATTACHED, "bearer", "either")
    }
    fetters, rides = lk.card_lock_links(test_card("Faith's Fetters"))
    assert (fetters.what, fetters.rule) == (lk.BOTH, "508.1c")
    assert (rides.what, rides.rule) == (lk.RIDES, "602.5")
    (scream,) = lk.card_lock_links(test_card("Unable to Scream"))
    assert (scream.what, scream.rule) == (lk.ABILITIES, "613.1f")
    (prison,) = lk.card_lock_links(test_card("Ghostly Prison"))
    assert (prison.held, prison.side, prison.tax) == (lk.STATIC, "theirs", True)


def test_the_locks_row_reads_each_part_in_its_own_unit():
    (family,) = [f for f in fm.FAMILIES if f.name == "locks"]
    assert family.read is not None
    figures = family.read(test_card("Pacifism"), im.LIMITED, None)
    assert [f.unit for f in figures] == [
        fm.KEPT_FROM_ATTACKING,
        fm.KEPT_FROM_BLOCKING,
        fm.BLANKED,
        fm.TURNS_LOCKED,
        fm.WIN_POINTS,
    ]
    assert _between(figures[0].value, 0.82996)
    assert figures[2].status is None  # no blank, no status
    card = test_card("Ghostly Prison")
    (link,) = family.counted(card, None)
    assert family.why(card, link, im.LIMITED) == lki.TAX


@pytest.mark.parametrize("module", [lk, lki])
def test_the_code_holds_no_input_number_of_its_own(module):
    tree = ast.parse(inspect.getsource(module))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


def test_nothing_reads_the_number():
    """Read by nothing on the swap loop's path: the families registry reads the
    number and the links for the proof kit's coverage row and the value readout."""
    root = pathlib.Path(inspect.getfile(lki)).parents[2]

    def readers(module: str) -> list[str]:
        imports = (f"import {module} as ", f"links.{module} import")
        return sorted(
            str(path.relative_to(root))
            for path in root.rglob("*.py")
            if path.name != f"{module}.py"
            and any(word in path.read_text(encoding="utf-8") for word in imports)
        )

    assert readers("lock_impact") == [
        # an Aura's boost gives way to a lock that takes more: one cast is one arm
        "_analysis/links/boost_impact.py",
        "_analysis/links/families.py",
        "_analysis/links/takes_impact.py",
    ]
    assert readers("locks") == [
        "_analysis/links/boost_impact.py",
        "_analysis/links/families.py",
        # whose creature an Aura that hobbles goes on (``life._hobbles``)
        "_analysis/links/life.py",
        "_analysis/links/lock_impact.py",
        "_analysis/links/takes.py",
        "_analysis/links/wants.py",
    ]


@pytest.mark.parametrize("board", ["limited", "brawl", "commander"])
def test_an_auras_boost_gives_way_to_its_other_arm_where_the_lock_takes_more(board):
    # Bonds of Faith: "+2/+2 as long as it's a Human. Otherwise, it can't attack or
    # block". One cast goes on a creature of yours or one of theirs: on limited the
    # lock takes 6.39 points, the boost 1.88, so the boost is not counted beside it
    bonds = test_card("Bonds of Faith")
    on = im.BOARDS[board]
    got = bi.boosted(bonds, on)
    assert got.yours == 0
    assert bi.OTHER_ARM_LOCKS in got.words
    assert lki.body_locked(bonds, on).value > 1.9
    (lock, *_more) = lk.card_lock_links(bonds)
    assert lock.option.option == 0
    if board == "limited":
        assert 6.0 < lki.body_locked(bonds, on).value < 6.8


def test_an_aura_whose_two_arms_are_boosts_keeps_the_better():
    # invariant: Burden of Proof prints both arms as boosts and locks nothing with a
    # lock link, so the boost number picks between them itself (2.32)
    got = bi.boosted(test_card("Burden of Proof"), im.LIMITED)
    assert 1.55 < got.yours < 1.91  # the step on the same creature, 2026-12-25
    assert bi.OTHER_ARM_LOCKS not in got.words
