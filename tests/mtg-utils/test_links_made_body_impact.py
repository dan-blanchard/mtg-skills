"""Bodies made that are no token (the quick pass, batch A5; ADR-0070's amendment "the
quick pass: bodies no number read"): an earthbend's land creature and a face-down 2/2,
read as one more creature of their band arriving with the card, quick pass.
The hand values are ``impact/quick-pass/a5/hand.py``'s (the pinned files read
directly, the body's size from the printed text): ``n x delivered_share x sum_a A(a)
r_k(a)``. A range of 3% each side excludes the delivered share dropped (x 1/0.95) and
the neighbouring band."""

import ast
import inspect
import pathlib

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import bodies as bl
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import made_body_impact as mb
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import BOARDS, bodies
from mtg_utils._proof_kit import coverage as cv

#: (card, board) -> the value by hand (points of win chance per seen copy), each body
#: at its own size: the curve by size, 2026-12-24
HAND = {
    ("Badgermole Cub", "limited"): 9.356016,
    ("Badgermole Cub", "brawl"): 8.406851,
    ("Badgermole Cub", "commander"): 8.139610,
    ("Toph, the Blind Bandit", "limited"): 9.997977,
    ("Toph, the Blind Bandit", "brawl"): 8.244816,
    ("Toph, the Blind Bandit", "commander"): 8.327326,
    ("Bumi, Unleashed", "limited"): 11.154719,
    ("Bumi, Unleashed", "brawl"): 8.050591,
    ("Bumi, Unleashed", "commander"): 8.828424,
    ("Manifest Dread", "limited"): 9.022475,
    ("Manifest Dread", "brawl"): 7.347692,
    ("Manifest Dread", "commander"): 7.788874,
}


@pytest.mark.parametrize(("name", "board"), list(HAND))
def test_a_made_body_reads_its_hand_value_at_quick_pass(name, board):
    got = mb.made_bodies(testkit.test_card(name), BOARDS[board])
    hand = HAND[(name, board)]
    assert hand * 0.97 < got.value < hand * 1.03, (name, board, got.value, hand)
    assert got.status == qp.QUICK


@pytest.mark.parametrize(
    ("name", "kind", "counters"),
    [
        ("Badgermole Cub", bl.EARTHBEND, 1),
        ("Bumi, Unleashed", bl.EARTHBEND, 4),
        ("Manifest Dread", bl.FACE_DOWN, 0),
        ("Toph, the Blind Bandit", bl.EARTHBEND, 2),
    ],
)
def test_the_link_carries_the_kind_and_the_earthbends_counters(name, kind, counters):
    (link,) = bl.card_made_body_links(testkit.test_card(name))
    assert (link.kind, link.counters, link.count) == (kind, counters, 1)


@pytest.mark.parametrize(
    "name",
    ["Whisperwood Elemental", "Abhorrent Oculus", "Etrata, Deadly Fugitive"],
)
def test_a_body_made_later_than_the_arrival_reads_its_uses(name):
    """Batch B3 (row B3.4): each use the shared machinery expects, a body from its own
    turn (the hand figures: ``test_links_bodies_made_locked``)."""
    got = mb.made_bodies(testkit.test_card(name), BOARDS["limited"])
    assert got.value > 0
    assert (got.left, got.rows) == ((), ("A5.2", mb.LATER_ROW))


def test_a_body_an_opponent_gets_and_one_that_waits_for_a_death():
    """Both read 0 before the road's second round: Reality Shift's 2/2 is the opponents'
    ("Its controller manifests the top two cards"), a figure below 0 on their side alone
    (packet bodies-2); Turn Inside Out's comes only if the creature it names dies this
    turn (CR 603.7), read at the one condition value (packet effects-3)."""
    shift = mb.made_bodies(testkit.test_card("Reality Shift"), BOARDS["limited"])
    assert (shift.value, shift.left) == (0, ())
    assert shift.theirs < 0
    waits = mb.made_bodies(testkit.test_card("Turn Inside Out"), BOARDS["limited"])
    assert waits.value > 0
    assert (waits.theirs, waits.left) == (0, ())


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Shagrat, Loot Bearer", mb.COUNTED),
        ("Expose the Culprit", mb.NO_NEW_BODY),
    ],
)
def test_the_kinds_the_review_took_out_read_zero_with_their_word(  # invariant: F2, F3
    name, word
):
    """The review's F2 ("X times": phase drops the X; the spell's cost holds {X}) and F3
    (cloak of creatures already on the battlefield); its F1, a body beside a counter or
    a removal, is read since the tree names the player: ``test_links_small_arms``."""
    for board in BOARDS.values():
        got = mb.made_bodies(testkit.test_card(name), board)
        assert (got.value, got.status, got.left) == (0, "", (word,)), board


@pytest.mark.parametrize("name", ["Manifest Dread", "Badgermole Cub"])
def test_a_near_card_with_no_removal_in_its_unit_still_reads_a_figure(name):
    got = mb.made_bodies(testkit.test_card(name), BOARDS["limited"])
    assert got.value > 0
    assert got.left == ()


def test_the_back_face_is_the_shared_rule_not_the_tree_index():
    """The Legend of Kyoshi (a transform card): its FRONT face's tree is the second
    the card holds; a Room's second door is no turned face."""
    legend = bl.card_made_body_links(
        testkit.test_card("The Legend of Kyoshi // Avatar Kyoshi")
    )
    assert legend
    assert {lk.card: lk.back_face for lk in legend}["The Legend of Kyoshi"] is False
    room = bl.card_made_body_links(testkit.test_card("Moldering Gym // Weight Room"))
    assert room
    assert not any(lk.back_face for lk in room)


@pytest.mark.parametrize("name", ["Badgermole Cub", "Manifest Dread"])
def test_the_made_body_is_covered_by_a_quick_pass_reading(name):
    row = fm.card_row(testkit.test_card(name))
    links = [
        lk for u in row["units"] for lk in u["links"] if lk["family"] == "made body"
    ]
    assert links
    assert all(lk["input"] == qp.QUICK for lk in links)
    assert any(a.cls == cv.A and a.input == qp.QUICK for a in ac.classify(row))


@pytest.mark.parametrize(
    ("name", "keyword"),
    [
        ("Batterskull", "keyword:LivingWeapon"),
        ("Kaldra Compleat", "keyword:LivingWeapon"),
        ("Mortarpod", "keyword:LivingWeapon"),
    ],
)
def test_the_equipments_token_keyword_is_its_own_trigger(name, keyword):
    """The keyword's row is the Equipment's own token trigger (CR 702.92a, 702.182a,
    702.163a), which the token count reads: no row of its own left open."""
    abilities = ac.classify(fm.card_row(testkit.test_card(name)))
    assert keyword not in {str(a.group) for a in abilities}


# invariant: the token count reads tokens only; a made body is not one of them
@pytest.mark.parametrize("name", ["Badgermole Cub", "Manifest Dread"])
def test_the_token_count_does_not_read_a_made_body(name):
    assert bodies(testkit.test_card(name), BOARDS["limited"]) == 0


def test_the_code_holds_no_input_number_of_its_own():
    tree = ast.parse(inspect.getsource(mb))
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
    number for the proof kit's coverage row and the value readout."""
    root = pathlib.Path(inspect.getfile(mb)).parents[2]
    readers = sorted(
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if path.name != "made_body_impact.py"
        and (
            "made_body_impact" in (text := path.read_text(encoding="utf-8"))
            or "card_made_body_links" in text
        )
    )
    assert readers == [
        "_analysis/links/bodies.py",
        # a land's flying is in its made body: the links alone, never the number
        "_analysis/links/boost_impact.py",
        "_analysis/links/families.py",
        # the share of a count that finds its target, for the count's word alone
        "_analysis/value_readout.py",
    ]
