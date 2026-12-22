"""The chance that you have a kind (batch B8): a boost under a condition that asks
you to have it, and a boost on one creature of it. The hand figures:
``~/mtg/tuner-work/cause-graph/impact/reach-and-when/hand3.py``."""

import hashlib
from dataclasses import replace
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import having
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import BRAWL, LIMITED

KINDS = files("mtg_utils").joinpath("data/kinds_held.json")
KINDS_SHA256 = "1ac9138abed5ddfa372f33736a47596768728968c31bee7c9bc1bfda5c1346ac"


def _asking(name):
    card = testkit.test_card(name)
    return card, next(lk for lk in bo.card_boost_links(card) if lk.asks)


def test_the_kinds_file_is_the_scripts():
    assert hashlib.sha256(KINDS.read_bytes()).hexdigest() == KINDS_SHA256


@pytest.mark.parametrize(
    ("name", "asks"),
    [
        ("Drover of the Mighty", ("Subtype:Dinosaur", 1, False)),
        ("Barrow Naughty", ("Subtype:Faerie", 1, True)),
        ("Dáin's Company", ("Subtype:Dwarf", 1, True)),
        ("Gaelicat", ("Type:Artifact", 2, False)),
        ("Greymond, Avacyn's Stalwart", ("Subtype:Human", 4, False)),
        ("Wingrattle Scarecrow", ("Creature & HasColor:Blue", 1, False)),
        ("Jetmir, Nexus of Revels", ("Creature", 3, False)),
        ("Inventor's Apprentice", ("Type:Artifact", 1, False)),
    ],
)
def test_what_a_condition_asks_you_to_have(name, asks):
    assert _asking(name)[1].asks == asks


@pytest.mark.parametrize(
    ("name", "board", "want"),
    [
        ("Drover of the Mighty", LIMITED, 0.5262),
        ("Drover of the Mighty", BRAWL, 0.0546),
        # a Human asking for four Humans is one of them: three others
        ("Greymond, Avacyn's Stalwart", LIMITED, 0.2147),
        ("Wingrattle Scarecrow", LIMITED, 0.3697),
        ("Jetmir, Nexus of Revels", LIMITED, 3.7857),
        ("Jetmir, Nexus of Revels", BRAWL, 2.6186),
        ("Gaelicat", LIMITED, 0.9684),
        ("Gravblade Heavy", LIMITED, 2.9899),
        ("Gravblade Heavy", BRAWL, 1.4905),
        # "another": its own copies are no answer
        ("Barrow Naughty", LIMITED, 0.0885),
        ("Barrow Naughty", BRAWL, 0.01834),
        ("Dáin's Company", LIMITED, 0.1075),
    ],
)
def test_a_boost_while_you_have_a_kind(name, board, want):
    """Its reading as if it held, at the chance worked by hand; never above it."""
    card = testkit.test_card(name)
    links = [lk for lk in bo.card_boost_links(card) if lk.asks]
    parts = [bi.link_boosted(lk, card, board) for lk in links]
    assert sum(p.value for p in parts) == pytest.approx(want, rel=0.002)
    for link, part in zip(links, parts, strict=True):
        if part.value:  # a link of the card may be unsized whatever its condition
            assert part.status == qp.QUICK
            assert part.value < bi.link_boosted(qp.lifted(link), card, board).value


def test_more_of_a_kind_is_never_likelier():
    card = testkit.test_card("Jetmir, Nexus of Revels")
    links = [lk for lk in bo.card_boost_links(card) if lk.asks]
    held = [bi.holding(lk, card, LIMITED) for lk in links]
    assert [lk.asks[1] for lk in links] == [3, 6, 9]
    assert held == sorted(held, reverse=True)
    assert held[0] == pytest.approx(0.5424, abs=0.001)


def test_on_limited_a_kind_is_counted():
    """Own turn 5, over the decks of the sets that play it: a Dwarf is out on 11.3%
    of turns and two on 2.9%; two artifacts on 20.8% (a share read as independent
    creatures said 14.6%, 1.0% and, over all sets, far less)."""
    for kind, least, want in (
        ("Subtype:Dwarf", 1, 0.1128),
        ("Subtype:Dwarf", 2, 0.0288),
        ("Type:Artifact", 2, 0.2075),
    ):
        got = having.chance(kind, least, LIMITED, 5, out=True, itself=False)
        assert got == pytest.approx(want, abs=1e-4), (kind, least)


def test_the_asking_cards_own_copies_are_left_out():
    """A second Barrow Naughty is no "another Faerie" of the average deck."""
    everyone, mine = (
        having.chance(
            "Subtype:Faerie", 1, LIMITED, 5, out=True, itself=False, asker=name
        )
        for name in ("", "Barrow Naughty")
    )
    assert (everyone, mine) == pytest.approx((0.1003, 0.0835), abs=1e-4)


def test_off_limited_the_pooled_share_is_read():
    """No count off limited, and never a home set's share: a Dwarf is 1.4% of the
    24 sets' creatures, and two artifacts have no answer."""
    assert having.creature_share("Subtype:Dwarf", 5) == pytest.approx(0.0137, abs=1e-4)
    assert having.creature_share("Subtype:Detective", 5) < 0.05
    for least, answered in ((1, True), (2, False)):
        got = having.chance("Type:Artifact", least, BRAWL, 5, out=True, itself=False)
        assert (got is not None) == answered, least


def test_past_the_largest_count_there_is_no_answer():
    """Seven enchantments were never counted."""
    card, link = _asking("Hallowed Haunting")
    assert link.asks[1] == 7
    assert bi.holding(link, card, LIMITED) is None


def test_a_kind_no_file_answers_has_no_chance():
    """Lands are no land creatures, and a Gate or a Desert is counted by no file."""
    for kind in ("Type:Land", "Subtype:Gate", "HasColor:Red"):
        got = having.chance(kind, 1, LIMITED, 5, out=True, itself=False)
        assert got is None, kind
    card, link = _asking("Gatebreaker Ram")
    assert bi.link_boosted(link, card, LIMITED).word == qp.TYPE_MATCH


def _pick(name):
    card = testkit.test_card(name)
    return card, next(lk for lk in bo.card_boost_links(card) if bi.pick_kind(lk))


@pytest.mark.parametrize(
    ("name", "want"), [("Heart Wolf", 0.0119), ("Enslaved Dwarf", 0.1862)]
)
def test_a_pick_of_a_kind(name, want):
    """ "Target Dwarf creature", "target black creature": the chance there is one,
    on the kind's own mix."""
    card, link = _pick(name)
    part = ab.link_ability_boost(link, card, LIMITED)
    assert part.value == pytest.approx(want, rel=0.01)
    assert (bi.PICK_ROW, qp.QUICK) in part.inputs


def test_a_creature_that_may_pick_itself_always_has_one():
    """Veteran Cathar, a Human: "target Human" is itself at the least."""
    card, link = _pick("Veteran Cathar")
    assert bi.pick_reach(link, card, LIMITED, 5)[0] == 1.0


def test_a_dead_card_is_never_its_own_target():
    """Venerable Knight picks a Knight as it dies (CR 109.2): another one."""
    card, link = _pick("Venerable Knight")
    part = bi.link_boosted(link, card, LIMITED)
    assert part.value == pytest.approx(0.2543, rel=0.01)


@pytest.mark.parametrize(
    "name",
    ["Bejeweled Warg", "Captain Storm, Cosmium Raider", "Venerable Knight"],
)
def test_a_pick_of_a_kind_is_never_above_a_pick_of_any(name):
    card, link = _pick(name)
    read = ab.link_ability_boost if link.held == "turn" else bi.link_boosted
    for board in (LIMITED, BRAWL):
        anyone = read(replace(link, narrowed=()), card, board)
        assert read(link, card, board).value <= anyone.value


def test_a_pick_waiting_on_a_type_stays_unsized():
    """ "Whenever another Bear you control enters": the event's rate is unread."""
    card = testkit.test_card("Ayula, Queen Among Bears")
    words = [
        bi.link_boosted(lk, card, LIMITED).word for lk in bo.card_boost_links(card)
    ]
    assert bi.NARROWED_PICK in words
