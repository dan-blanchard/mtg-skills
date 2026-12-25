"""Lines whose effect nobody answered for (round 2's packet effects-2): a body that
enters tapped with stun counters or on the opponent's turn alone, a meld, dash, statics
on cards outside the battlefield, damage by toughness, a land's type, a named search,
damage changed for a while, a pump beside a protective keyword. Each through the public
entry on real cards; a range is a hand figure a tenth either way, worked from the
board's pinned rents and casts. Tonberry's, the Crab's and Graf Rats' were worked before
the code ran, the others from the same inputs after it."""

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import ambush_impact as am
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.creature_body import TappedEntry, card_body
from mtg_utils._analysis.links.effect_events import card_effect_event_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card


def _rows(name):
    return ac.classify(fm.card_row(test_card(name)))


def _figure(name, family, part):
    card = test_card(name)
    got = next(f for f in fm.FAMILIES if f.name == family).read(card, LIMITED, None)
    return next(f.value for f in got if f.part == part)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # 11.31 untapped, less .87 x half of 3.2, less .68 x 3.5 for its one stun round
        ("Tonberry", 6.75, 8.25),
        # 8.30, less .594 x .825 x half of 7.1
        (
            "Horned Loch-Whale // Lagoon Breach",
            7.99,
            9.75,
        ),  # the curve by size, 2026-12-24
    ],
)
def test_a_body_that_enters_tapped_and_stays_so(name, low, high):
    got = bp.presence(test_card(name), LIMITED)
    assert low <= got.value <= high
    assert got.status == "quick pass"
    assert any("R2T.tapped" in mark for mark in got.marks)


def test_the_crab_cast_for_less_loses_its_first_block_on_their_turn():
    # 9.36 as cast (its cost cut read by the readout), less .615 x .67 x half of 7.1
    read = vr.card_readout(test_card("Eddymurk Crab"), LIMITED)
    (body,) = [f for f in read.families if f.family == "creature body"]
    assert 7.1 <= body.figures[0].value <= 8.7


def test_each_stun_counter_costs_a_round_and_x_takes_them_off():
    faerie = card_body(test_card("Sleep-Cursed Faerie"))
    assert faerie.tapped_entry == TappedEntry(stun=3)
    trudge = card_body(test_card("Slumbering Trudge"))
    assert trudge.tapped_entry == TappedEntry(stun=3, stun_x=-1)
    # three counters with one mana spent, none once three more are there to pay
    card = test_card("Slumbering Trudge")
    early = bp._stays_tapped(card, trudge.tapped_entry, LIMITED, 1, 3)
    late = bp._stays_tapped(card, trudge.tapped_entry, LIMITED, 6, 1)
    assert early >= 0.9
    assert late == 0


def test_a_plain_tapped_entry_keeps_its_own_row():
    got = bp.presence(test_card("Diminished Returner"), LIMITED)
    assert any("B5.2" in mark for mark in got.marks)
    assert not any("R2T.tapped" in mark for mark in got.marks)


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_a_body_tapped_on_their_turn_ambushes_nothing(board):
    got = am.ambush(test_card("Horned Loch-Whale // Lagoon Breach"), board)
    assert (got.life, got.kills) == (0, 0)
    assert got.word == am.ENTERS_TAPPED_THERE


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .871 cast x .029, once a game however often its trigger comes
        ("Graf Rats", 0.0227, 0.0278),
        # .789 x .029
        ("Gisela, the Broken Blade", 0.0206, 0.0252),
        # .789 x .029 x the condition value for {3}{B}{G}
        ("Vanille, Cheerful l'Cie", 0.0144, 0.0176),
    ],
)
def test_a_meld_waits_for_the_one_other_card(name, low, high):
    assert low <= _figure(name, "effect_events", "Meld: yours") <= high


@pytest.mark.parametrize(
    ("name", "unit", "kind"),
    [
        ("Goblin Heelcutter", -1, "another cast"),
        ("Zurgo Bellstriker", -1, "another cast"),
        ("Iroh, Grand Lotus", 0, "static:GraveyardCastPermission"),
        ("Ninja Teen", 4, "static:GraveyardCastPermission"),
        ("Six", 1, "static:GraveyardCastPermission"),
        ("Underworld Breach", 1, "static:GraveyardCastPermission"),
        ("The Necrobloom", 1, "static:Continuous/AddKeyword/dredge"),
        ("Lorehold, the Historian", 1, "static:Continuous/AddKeyword/hand"),
        ("Tannuk, Steadfast Second", 1, "static:Continuous/AddKeyword/hand"),
        ("Fearless Swashbuckler", 1, "static:Continuous/AddKeyword/vehicles"),
        ("Mu Yanling, Wind Rider", 2, "static:Continuous/AddKeyword/vehicles"),
        ("Astor, Bearer of Blades", 1, "static:AlternativeKeywordCost"),
        ("Astor, Bearer of Blades", 2, "static:AlternativeKeywordCost"),
        ("Streetwise Negotiator", 1, "static:Continuous/AssignDamageFromToughness"),
        ("Tapestry Warden", 0, "static:Continuous/AssignDamageFromToughness"),
        ("Bedrock Tortoise", 1, "static:Continuous/AssignDamageFromToughness"),
        ("High Alert", 1, "static:Continuous/AssignDamageFromToughness"),
        ("Pixie Illusionist", 0, "GenericEffect/SetChosenBasicLandType"),
        ("Ancient Vendetta", 0, "SearchLibrary/named"),
        ("Stain the Mind", 0, "SearchLibrary/named"),
        ("The Rise of Sozin // Fire Lord Sozin", 1, "SearchLibrary/named"),
        ("Taii Wakeen, Perfect Shot", 0, "CreateDamageReplacement"),
        ("Lightning, Army of One", 0, "CreateDamageReplacement"),
        ("Graf Rats", 0, "Meld"),
    ],
)
def test_the_line_is_learned_under_its_kind(name, unit, kind):
    rows = [a for a in _rows(name) if a.unit == unit and kind in a.kinds]
    assert rows
    assert all(not a.silent for a in rows)


def test_a_creature_s_own_keyword_static_is_no_kind_of_these():
    # near misses: creatures of yours on the battlefield are the boosts'
    kinds = {
        k for a in _rows("Tannuk, Steadfast Second") if a.unit == 0 for k in a.kinds
    }
    assert not any("AddKeyword" in k for k in kinds)


def test_the_named_search_is_theirs_and_one_event():
    (link,) = card_effect_event_links(test_card("Ancient Vendetta"))
    assert (link.verb, link.side, link.count) == ("SearchLibrary/named", "theirs", 1)


def test_a_pump_beside_a_protective_keyword_is_read_alone():
    # the trick run's row for a raise of 3 or 4: .088 killed, .35 damage a seen copy;
    # the creature kept is the save's
    got = tr.tricks(test_card("Crumb and Get It"), LIMITED)
    assert (
        0.079
        <= _figure("Crumb and Get It", "boost", "theirs, killed by a trick")
        <= 0.097
    )
    assert (
        0.317
        <= _figure("Crumb and Get It", "boost", "theirs, a trick's damage")
        <= 0.387
    )
    assert got.status == "quick pass"
    assert tr.tricks(test_card("Shore Up"), LIMITED).kept == 0
