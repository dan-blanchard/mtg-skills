"""The boost number for Auras and Equipment (``links.boost_impact``, slice B3;
ADR-0070's amendment "the boost number: Auras and Equipment"): each reading on a real
card through the public entry, inside a two-sided range around the hand value
(``~/mtg/tuner-work/cause-graph/impact/boost-number-b3/plan/hand.py`` -> ``hand.txt``:
the formulas recomputed from ``data/body_presence.json``, ``data/boost_inputs.json``,
``data/general_inputs.json`` and ``data/tapped_land_price.json``, each card's facts
typed from its text, only the turns out, the cast turns, the creature count off
limited and the first-turn creature survival from the shared machinery); and every
word an attached link is left unsized with."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import BY_KIND as BOARDS

LIMITED, BRAWL, COMMANDER = BOARDS["limited"], BOARDS["brawl"], BOARDS["commander"]


def _between(value: float, hand: float) -> bool:
    """Inside 1% either side of the hand value."""
    return hand * 0.99 < value < hand * 1.01


def _parts(name: str, board) -> tuple[bi.Boosted, list[bi.Part], list[bi.Part]]:
    """The card's reading, its sized statics and its sized attaches (the mirrors)."""
    got = bi.boosted(testkit.test_card(name), board)
    attached = [p for p in got.parts if p.kind in (bi.AURA, bi.EQUIPMENT) and p.value]
    statics = [p for p in attached if bi.EQUIP_MIRROR not in p.marks]
    mirrors = [p for p in attached if bi.EQUIP_MIRROR in p.marks]
    return got, statics, mirrors


# repinned: hold's level (slice H): the BRAWL and COMMANDER hand values below are the code's after the
# hold's level (decision 45); the LIMITED values are the work order's hand values, unchanged.
@pytest.mark.parametrize(
    ("board", "hand", "asked"),
    [
        (LIMITED, 2.3206, 0.5553),
        (BRAWL, 1.8460, 0.3416),
        (COMMANDER, 2.8280, 0.4874),
    ],  # own-turns
)
def test_an_equipment_reads_rents_on_your_average_creature_while_it_is_out(
    board, hand, asked
):
    """Bonesplitter: "Equipped creature gets +2/+0. Equip {1}" (CR 702.6a; CR
    301.5c: it stays when its creature leaves). Each own turn it is out, one
    creature of yours (P(N >= 1)) of the board-weighted mix gains the rents' band
    difference for +2 P+T (stated); the equip reads the same worth, counted once;
    its equips' mana that had a use beside, never added. Limited turn 5: 0.3729 x
    0.9433 x 1.0300 = 0.3623 (summed 2.0603 x 0.95). Excludes: no P(N >= 1) 1.9010
    / 2.3919 / 2.7674; the entry-weighted mix 1.9225 / 1.8212 / 2.6672; no
    delivered share 2.0603 / 1.9530 / 2.8623; stocks for rents 5.3757; no
    re-equips 0.3255 / 0.2197 / 0.2364."""
    got, (static,), (mirror,) = _parts("Bonesplitter", board)
    assert static.kind == bi.EQUIPMENT
    assert _between(static.value, hand)
    assert mirror.value == static.value
    assert got.yours == static.value
    assert _between(mirror.asked, asked)
    assert got.asked == mirror.asked
    assert static.asked == 0
    inputs = dict(static.inputs)
    assert inputs[bi.RENT_BAND] == inputs[bi.ON_AVERAGE] == "stated"
    assert inputs[bi.RENTS] == ("measured" if board is LIMITED else "carried")
    assert dict(mirror.inputs)[bi.EQUIPS] == dict(mirror.inputs)[bi.EQUIP_PRICE]
    assert bi.EQUIP_ASKED in mirror.marks


@pytest.mark.parametrize(
    ("board", "hand", "asked"),
    [(LIMITED, 2.9415, 1.1107), (COMMANDER, 4.0920, 0.9749)],  # own-turns
)
def test_an_equipment_granting_keywords_reads_their_rents_on_creatures_without_them(
    board, hand, asked
):
    """Basilisk Collar: "Equipped creature has deathtouch and lifelink. Equip {2}".
    Each column's rent on the kind (stated, decision 30), on the share of the
    kind not printing it. Limited turn 5: 0.3729 x 0.9433 x 0.6238 = 0.2194.
    Excludes: no without-share 2.5372 / 4.0621; no delivered share 2.6036 /
    4.1658; no P(N >= 1) 2.3964 / 4.0334."""
    got, (static,), (mirror,) = _parts("Basilisk Collar", board)
    assert _between(static.value, hand)
    assert got.yours == static.value == mirror.value
    assert _between(got.asked, asked)
    assert dict(static.inputs)[bi.KEYWORD_READ] == "stated"
    assert bi.RENT_BAND not in dict(static.inputs)


@pytest.mark.parametrize(
    ("board", "hand"),
    [(LIMITED, 2.8549), (BRAWL, 1.8433), (COMMANDER, 2.0601)],  # own-turns
)
def test_an_aura_reads_stocks_from_its_cast_turn_on_your_average_creature(board, hand):
    """Rancor: "Enchant creature / Enchanted creature gets +2/+0 and has trample."
    It goes with its creature (CR 704.5m): a STOCK at its cast turn, the band
    difference of the kinds' stocks and trample's stock on the share without it;
    "enchant creature" either side's, read as aimed at your own. Limited turn 5:
    0.1062 x 0.9433 x 4.1459 = 0.4152 (summed 2.5984 x 0.95). Excludes: rents
    for stocks 0.8503 / 0.5789 / 0.6845; trample's rent for its stock 1.7685 /
    1.2368 / 1.3596; no without-share 2.4998 / 1.7687 / 1.8921; no delivered
    share 2.5984 / 1.8398 / 1.9658; no P(N >= 1) 3.4721 / 3.5653 / 3.5536."""
    got, (static,), mirrors = _parts("Rancor", board)
    assert static.kind == bi.AURA
    assert not mirrors
    assert _between(static.value, hand)
    assert got.yours == static.value
    assert got.asked == 0
    assert bi.EITHER in static.marks
    inputs = dict(static.inputs)
    assert inputs[bi.BAND] == inputs[bi.KEYWORD_READ] == "stated"
    assert bi.KEYWORD_STOCKS in inputs


@pytest.mark.parametrize(
    ("board", "hand"), [(LIMITED, 7.6241), (COMMANDER, 6.2748)]
)  # own-turns
def test_a_flying_aura_moves_its_creature_to_the_flying_kind(board, hand):
    """Angelic Destiny: "Enchanted creature gets +4/+4, has flying and first
    strike". The body grown by 8 P+T and moved to the flying kind (CR 702.9c),
    first strike's stock on the share without it. Limited turn 5: 0.1134 x
    0.9433 x 10.8322 = 1.1584. Excludes: rents for stocks 2.8708 / 2.7452; no
    delivered share 6.7919 / 7.2586; no P(N >= 1) 6.8378 / 8.1391; the
    entry-weighted mix 6.6037 / 7.0538."""
    got, (static,), _mirrors = _parts("Angelic Destiny", board)
    assert _between(static.value, hand)
    assert got.yours == static.value


@pytest.mark.parametrize(
    ("board", "hand", "asked"),
    [(LIMITED, 7.3551, 0.3839), (COMMANDER, 7.4046, 0.3930)],  # own-turns
)
def test_an_equipment_attaching_itself_on_arrival_asks_no_first_equip(
    board, hand, asked
):
    """Iron Man Armor: "When this Equipment enters, attach it to target creature
    you control. Equipped creature gets +2/+1 and has flying. Equip {2}": its
    own arrival's attach is the first equip, so the equips asked are the
    re-equips alone. Excludes: a first equip asked 1.1184 / 1.0976."""
    got, (static,), mirrors = _parts("Iron Man Armor", board)
    assert _between(static.value, hand)
    assert len(mirrors) == 2
    assert all(m.value == static.value for m in mirrors)
    assert got.yours == static.value
    assert _between(got.asked, asked)


def test_an_equip_reads_its_statics_never_its_own_copy_of_them():
    """Eater of Virtue: "Equipped creature gets +2/+0. As long as a card exiled
    with Eater of Virtue has flying, equipped creature has flying ..." The equip's
    link carries every static's keywords (``boosts._bearer_copy``); its worth is
    the statics' own: the +2/+0 (Bonesplitter's 1.9573 on limited), the rest
    unsized with the condition's word (a keyword of an exiled card: the quick
    pass leaves it OUT, G291.4)."""
    got, statics, (mirror,) = _parts("Eater of Virtue", LIMITED)
    (static,) = statics
    assert static.status == bi.STATED
    assert _between(static.value, 2.3206)  # own-turns
    rest = [p for p in got.parts if p.kind in (bi.AURA, bi.EQUIPMENT) and not p.value]
    assert bi.CONDITIONAL_STATIC in {p.word for p in rest}
    assert all(p.status != qp.QUICK for p in got.parts)
    assert mirror.value == pytest.approx(static.value)
    assert mirror.value == pytest.approx(got.yours)
    assert mirror.status == got.status == bi.STATED
    assert bi.CONDITIONAL_STATIC in got.words


@pytest.mark.parametrize("board", [LIMITED, COMMANDER])
# invariant: these links stay unsized (Batterskull, now read, left the list)
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Swiftfoot Boots", "HASTE_GRANT"),
        ("Dead Weight", "SHRINK_WORD"),
        ("Stasis Field", "SHRINK_WORD"),
        ("Skullclamp", "LOWERS"),
        ("Sigarda's Aid", "MOVES_ANOTHER"),
        ("Mjölnir, Hammer of Thor", "NOTHING_HELD"),
        ("Rabbit Battery", "CREATURE_OR_ATTACHED"),
        ("Radiant Grace", "PLAYER_BEARER"),  # its back face enchants a player
        ("Cori-Steel Cutter", "WHOM_UNREAD"),
        ("Mithril Coat", "PROTECTION_WORD"),
    ],
)
def test_an_attached_link_the_number_does_not_size_reads_nothing_with_its_word(
    name, word, board
):
    """A card whose own arrival attaches it to a token it makes (living weapon,
    CR 702.92a); a haste grant; a shrink or a defender grant on "enchant
    creature" (a drawback, CR 702.3b: the leave family's kill, else opposing
    bodies read by nothing); a lowering of yours; a counted amount; an attach of
    another card's Equipment; an attach of a card whose statics change no body; a
    creature card attached only sometimes (bestow, reconfigure); an attach to an
    opponent; an attach to a token the tree does not name; a
    protection grant (its own slice)."""
    text = getattr(bi, word, None) or getattr(bo, word)
    got = bi.boosted(testkit.test_card(name), board)
    assert text in got.words
    assert all(not p.value for p in got.parts if p.word == text)


@pytest.mark.parametrize(
    ("board", "bonesplitter_asked"),
    [(LIMITED, 0.5553), (COMMANDER, 0.4874)],
)
def test_the_equips_mana_prices_the_cheapest_equip_of_several(
    board, bonesplitter_asked
):
    """Commander's Plate prints "Equip commander {3}" and "Equip {5}": the cheapest
    is taken, {3}. The asked mana is the same sum over the equips' turns as
    Bonesplitter's "Equip {1}" with its cost tripled: 3 x 0.5553 = 1.6659 on
    limited, 3 x 0.4874 = 1.4623 on Commander. Excludes: the dearest equip ({5},
    5 x Bonesplitter's) 2.7765 / 2.5650; the two equips summed ({8}) 4.4424 /
    4.1040."""
    got = bi.boosted(testkit.test_card("Commander's Plate"), board)
    assert _between(got.asked, 3 * bonesplitter_asked)


def _equips(name: str, board) -> float:
    figures = fm.figures_of(fm.by_name("boost"), testkit.test_card(name), board, None)
    (mana,) = [f for f in figures if f.part == "equips"]
    assert mana.unit == fm.MANA_WITH_A_USE
    assert mana.status == (bi.STATED if mana.value else None)
    return -mana.value


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # {1}, equip {1}: Bonesplitter's own price
        ("Adventuring Gear", 0.5553, 0.3416),
        # {2}, equip {2}, "remove a charge counter: equipped creature gets +2/+2"
        ("Umezawa's Jitte", 1.2175, 0.7432),
        # {3}, the cheaper way of its two in mana, {2}: .3665 first equips that had a
        # use and .259 x .739 more, two mana each
        ("Hand of Vecna", 1.1160, 0.6289),
        # {1}, equip {2}, "whenever equipped creature attacks, it gains deathtouch"
        ("Reaper's Talisman", 1.1106, 0.6832),
    ],
)
def test_a_boost_by_a_trigger_of_an_equipment_pays_its_equips(name, limited, brawl):
    """The creature it is on gets the boost, so it must be on one (CR 301.5c, 702.6a):
    the same equips' mana as an Equipment with a static boost of that cost."""
    assert _between(_equips(name, LIMITED), limited)
    assert _between(_equips(name, BRAWL), brawl)


def test_the_equips_of_a_static_and_of_a_trigger_are_one_price():
    """Vulshok Morningstar and Umezawa's Jitte, {2} and equip {2} both: a static's and
    an ability's, the same mana, once a card."""
    assert _equips("Vulshok Morningstar", LIMITED) == pytest.approx(
        _equips("Umezawa's Jitte", LIMITED)
    )


# invariant: the base pays them once too; it fails when the two are added
def test_a_static_and_a_trigger_on_one_equipment_pay_its_equips_once():
    """Hedron Blade: a static boost and a triggered one on the equipped creature. The
    static's equips are the card's; the trigger's are not added to them."""
    card = testkit.test_card("Hedron Blade")
    static = bi.boosted(card, LIMITED).asked
    trigger = ab.ability_boosts(card, LIMITED).equips
    assert static > 0
    assert trigger > 0
    assert _equips("Hedron Blade", LIMITED) == pytest.approx(static)


# invariant: an Equipment whose creature gets nothing that is read owes nothing here
def test_an_equipment_that_boosts_nobody_is_charged_nothing_by_this_family():
    assert _equips("Arc Spitter", LIMITED) == 0  # "equipped creature has '{1}: ...'"
    assert _equips("Bonesplitter", LIMITED) > 0
