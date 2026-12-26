"""The protection number, slice P2 (ADR-0070's amendment "the protection number:
grants to others"; ``links.protection_impact``): a lasting hexproof, shroud or
indestructible grant to a group of your creatures, an Equipment's creature or an
Aura's creature, on M-P1's cause shares, the boost static paired by unit; an equip's
mirror counted once; the equips' mana in one family only.

Hand values: ``~/mtg/tuner-work/cause-graph/impact/protection-number-p2/plan/hand.py``
(``hand.txt``), computed from ``protection_inputs.json``, ``boost_inputs.json``,
``body_presence.json``, ``general_inputs.json`` and ``tapped_land_price.json`` with
each card's facts typed from its text, not by this code. Ranges: 1% either side."""

from __future__ import annotations

import dataclasses

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils.testkit import test_card

LIMITED = im.BOARDS["limited"]
BRAWL = im.BOARDS["brawl"]
COMMANDER = im.BOARDS["commander"]
FIELDS = ("yours", "split", "redirected", "stops", "second", "asked")


def _between(value: float, hand: float) -> bool:
    lo, hi = sorted((hand * 0.99, hand * 1.01))
    return lo <= value <= hi


def _check(got: pi.Protected, hand: tuple[float, ...]) -> None:
    values = (got.yours, got.split, got.redirected, got.stops, got.second, got.asked)
    for field, value, expected in zip(FIELDS, values, hand, strict=True):
        assert _between(value, expected), (field, value, expected)


def _grants(name: str) -> list[pr.ProtectionLink]:
    return [
        x
        for x in pr.card_protection_links(test_card(name))
        if x.protects in ("group", "attached", "chosen")
    ]


# ── a group of yours: (card, board) -> hand (yours, split, redirected, stops,
# second, asked) ────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        ("Asceticism", LIMITED, (2.5362, 0.2096, 0.0, 0.2533, 1.5141, 0.0)),
        ("Asceticism", BRAWL, (1.6329, 0.1350, 0.0, 0.1592, 0.9631, 0.0)),
        ("Asceticism", COMMANDER, (3.6363, 0.3005, 0.0, 0.3733, 2.1880, 0.0)),
        (
            "Avacyn, Angel of Hope",
            LIMITED,
            (6.7460, 0.4473, -2.1635, 0.4201, 3.6838, 0.0),
        ),
    ],
    ids=["asceticism-L", "asceticism-B", "asceticism-C", "avacyn-L"],
)
def test_a_group_grant_keeps_your_creatures_departures_once_a_turn(name, board, hand):
    """Asceticism ({3}{G}{G} enchantment, "Creatures you control have hexproof"):
    each own turn it is out, every creature of yours (P(N>=1) E[N|N>=1], the
    entry-weighted mix) keeps its stopped departures at its kind's stock from the
    next own turn (g(u)); the group's redirect unsized (0, its mark). Avacyn (her
    own indestructible, 4.4051 / 0.3464 / -2.1635 / 0.1636, plus "Other
    permanents you control have indestructible": the others, E[N-1|N>=1]).
    Excluded on limited: the token row left out (offer 2(b)) Asceticism 2.7001,
    Avacyn's grant 2.5006; Avacyn's grant on every creature of yours 3.3921; a
    kept creature counted from the same turn (no g) 3.1357; the second order added."""
    got = pi.protected(test_card(name), board)
    _check(got, hand)
    assert got.status == pi.STATED
    assert {pi.CREATURES_ONLY, pi.GROUP_REDIRECT, pi.TOKENS_IN} <= set(got.marks)


@pytest.mark.parametrize(
    ("board", "hand"),
    [(LIMITED, 2.3247), (BRAWL, 1.2595), (COMMANDER, 2.6346)],
    ids=["limited", "brawl", "commander"],
)
def test_a_creatures_grant_to_the_others_is_a_part_of_its_own(board, hand):
    """Avacyn, Angel of Hope: her grant's link reads the grant's points alone (its
    unit's), on each board's own timing (the source's turns out, the count) with
    limited's shares and stocks carried; her own keyword's part stays P1's."""
    card = test_card("Avacyn, Angel of Hope")
    (grant,) = _grants("Avacyn, Angel of Hope")
    assert _between(pi.link_protected(grant, card, board).value, hand)
    (own,) = [x for x in pr.card_protection_links(card) if x.protects == "self"]
    assert _between(
        pi.link_protected(own, card, LIMITED).value, 4.4051
    )  # the curve by size, 2026-12-24


# ── an Equipment's creature ─────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        ("Swiftfoot Boots", LIMITED, (1.5944, 0.1319, -1.3022, 0.1456, 0.9167, 0.0)),
        ("Swiftfoot Boots", BRAWL, (1.1297, 0.0935, -0.7522, 0.1030, 0.6449, 0.0)),
        (
            "Swiftfoot Boots",
            COMMANDER,
            (1.7578, 0.1452, -1.3396, 0.1669, 1.0405, 0.0),
        ),
        ("Lightning Greaves", LIMITED, (1.5944, 0.1319, -1.3022, 0.1456, 0.9167, 0.0)),
        ("Hammer of Nazahn", LIMITED, (1.9301, 0.0831, -0.5961, 0.1945, 3.0571, 0.0)),
    ],
    ids=["boots-L", "boots-B", "boots-C", "greaves-L", "hammer-L"],
)
def test_an_equipment_protects_your_average_creature_with_one_out(name, board, hand):
    """Swiftfoot Boots ({2}, "Equipped creature has hexproof and haste.", Equip
    {1}): each own turn it is out with a creature of yours out (P(N>=1)), your
    average creature (the board-weighted mix) keeps its stopped departures at its
    kind's stock from the next own turn; the redirected answer on the board's own
    spread by turn; the equips' mana that had a use (G221.1). Lightning Greaves
    (shroud, Equip {0}: asks nothing) reads hexproof's shares (M-P1's aimed
    answers are all an opponent's). Hammer of Nazahn (+2/+0 and indestructible,
    Equip {4}) and the Boots (haste): their equips' mana is the boost family's. Excluded (Boots, limited):
    the entry-weighted mix 1.5272; no g 1.9030; the second order added 2.5110; the
    redirect on a pooled spread -1.1907."""
    got = pi.protected(test_card(name), board)
    _check(got, hand)
    assert got.status == pi.STATED
    assert (pi.EQUIPPED, pi.STATED) in got.inputs


def test_shroud_marks_its_cost_and_the_equips_mana_its_family():
    """Lightning Greaves: shroud's cost marked; an equip of {0} asks no mana and
    the boost family prices none: neither mark of a family's mana. Hammer of
    Nazahn: the boost number prices its equips' mana, so this one says so."""
    greaves = pi.protected(test_card("Lightning Greaves"), LIMITED)
    assert pi.SHROUD_COST in greaves.marks
    assert pi.EQUIPS_BOOSTS not in greaves.marks
    assert bi.EQUIP_ASKED not in greaves.marks
    hammer = pi.protected(test_card("Hammer of Nazahn"), LIMITED)
    assert pi.EQUIPS_BOOSTS in hammer.marks
    assert pi.COMBAT_READ in hammer.marks


@pytest.mark.parametrize(
    ("name", "protection", "boosts"),
    [("Swiftfoot Boots", 0.0, 0.6087), ("Hammer of Nazahn", 0.0, 1.7199)],
    ids=["boots", "hammer"],
)
def test_the_equips_mana_is_counted_in_one_family_only(name, protection, boosts):
    """An Equipment's equips' mana that had a use is counted once: by the
    protection number where the boost number prices none, by the boost number where
    its statics are sized (Hammer of Nazahn's +2/+0; Swiftfoot Boots' haste, on what
    arrives that turn), never by both (G221.1)."""
    card = test_card(name)
    for board in (LIMITED, COMMANDER):
        got, boost = pi.protected(card, board).asked, bi.boosted(card, board).asked
        assert not (got and boost)
    assert _between(pi.protected(card, LIMITED).asked, protection)
    assert _between(bi.boosted(card, LIMITED).asked, boosts)


def test_an_equip_mirrors_its_static_counted_once():
    """Swiftfoot Boots' equip (CR 702.6a) carries a mirror of the static's grant
    (``mirrors``: the static's unit): it reads the static's points and the card
    counts them once; both units are covered by a number (G221.1)."""
    card = test_card("Swiftfoot Boots")
    static, mirror = _grants("Swiftfoot Boots")
    assert (static.mirrors, mirror.mirrors) == ("", static.unit)
    assert mirror.unit != static.unit
    assert (mirror.verb, mirror.delivery, mirror.mana) == ("hexproof", "activated", 1)
    for link in (static, mirror):
        assert _between(pi.link_protected(link, card, LIMITED).value, 1.5944)
    assert _between(pi.protected(card, LIMITED).yours, 1.5944)
    row = fm.card_row(card)
    got = [a for a in ac.classify(row) if "protection" in a.families.split(",")]
    assert len(got) == 2
    assert {a.cls for a in got} == {ac.A}


# ── an Aura's creature ──────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        ("Alpha Authority", LIMITED, (1.1688, 0.1086, -1.0632, 0.1127, 0.0, 0.0)),
        ("Alpha Authority", BRAWL, (0.7281, 0.0679, -0.5163, 0.0711, 0.0, 0.0)),
        ("Alpha Authority", COMMANDER, (1.0767, 0.1028, -0.9342, 0.0954, 0.0, 0.0)),
        ("Shielded by Faith", LIMITED, (2.3862, 0.1236, -0.6368, 0.2517, 0.0, 0.0)),
    ],
    ids=["alpha-L", "alpha-B", "alpha-C", "shielded-L"],
)
def test_an_aura_keeps_its_creature_from_its_cast(name, board, hand):
    """Alpha Authority ({1}{G} Aura, "Enchanted creature has hexproof ..."): from
    each cast turn with a creature of yours out, the enchanted creature (your
    average, read as fresh) keeps its stopped departures step by step (P1's step,
    ``kept_step``, on M-P1's hazards) and its rents ride on the kept stay; it
    leaves with its creature (CR 303.4c); no second order. Its boost static is
    either side's: read on yours, marked. Excluded: read as an Equipment (offer
    3(b)) 1.5944."""
    got = pi.protected(test_card(name), board)
    _check(got, hand)
    assert pi.UNDER_READ in got.marks
    assert (pi.FRESH_BEARER, pi.STATED) in got.inputs


def test_an_either_side_aura_is_read_on_yours_and_marked():
    got = pi.protected(test_card("Alpha Authority"), LIMITED)
    assert bi.EITHER in got.marks


# ── the words: a grant the number does not size ─────────────────────────────────
@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Hexing Squelcher", pi.GRANTED_WARD),
        # a Station of 8 or more is a high threshold: the quick pass leaves it OUT with
        # its own word (G291.7)
        ("Inspirit, Flagship Vessel", qp.HIGH_THRESHOLD),
        ("Chance for Glory", pi.SPELL_GRANT),
        ("Sterling Grove", pi.NONCREATURE_GRANT),
        ("Avabruck Caretaker // Hollowhenge Huntmaster", pi.BACK_FACE),
    ],
)
# invariant: every case stands on the base; batch Q1 (the quick pass) moved its
# conditional case to a condition it keeps unread
def test_a_grant_the_number_does_not_size_reads_nothing_with_its_word(
    name, word, board
):
    """Each grant (and an equip's mirror of it) reads 0 with its word: ward on
    others (ward's slice), a quality, umbra armor (no measured cause share), a
    conditional grant, a spell's (its set fixed as it resolves, CR 611.2c), a grant
    to noncreatures, a back face's, a narrowing the mix has no cell for. The
    neighbouring wrong reading, sized as a plain grant, is excluded by the 0."""
    card = test_card(name)
    links = _grants(name)
    assert links
    for link in links:
        part = pi.link_protected(link, card, board)
        assert (part.value, part.word) == (0, word)
    got = pi.protected(card, board)
    assert got.second == got.asked == 0
    assert word in got.words


def test_a_chosen_grant_and_a_bearer_with_no_static_read_their_words():
    """The mechanics of two words no snapshot card reads (Iconic Shield is the
    played chosen grant): a lasting grant to a chosen creature is the one-shots'
    slice; an attached grant with no boost static of its unit names no creature."""
    card = test_card("Swiftfoot Boots")
    static, _mirror = _grants("Swiftfoot Boots")
    chosen = dataclasses.replace(static, protects="chosen")
    assert pi.grant_word(chosen, card) == pi.CHOSEN_GRANT
    unpaired = dataclasses.replace(static, unit="no such unit")
    assert pi.grant_word(unpaired, card) == bi.WHOM_UNREAD


def test_a_living_weapons_grant_reads_the_own_bearer_word_and_no_figure():
    """Kaldra Compleat makes its own Germ and attaches to it: the creature its
    attached grants reach is the token it makes, which the tree names no filter for
    (CR 702.92a), so each attached protection link reads ``OWN_BEARER`` and no
    figure, never a sized average creature (the routing through ``bearer_word``)."""
    card = test_card("Kaldra Compleat")
    links = [x for x in _grants("Kaldra Compleat") if x.protects == "attached"]
    assert links
    for link in links:
        part = pi.link_protected(link, card, LIMITED)
        assert (part.value, part.word) == (0, bi.OWN_BEARER)
        assert pi.grant_word(link, card) == bi.OWN_BEARER
    assert pi.protected(card, LIMITED).asked == 0


# ── what must not move ──────────────────────────────────────────────────────────
def test_the_boost_family_reads_the_boots_haste_alone():
    """No points of the boost family's (P2 reads the boost statics, it changes none of
    their numbers): the haste, in life, and its equips' mana."""
    for board, asked in ((LIMITED, 0.6087), (COMMANDER, 0.5007)):
        got = bi.boosted(test_card("Swiftfoot Boots"), board)
        assert got.yours == 0
        assert got.life > 0
        assert _between(got.asked, asked)


# invariant: a body's own keyword (slice P1) reads as before
@pytest.mark.parametrize(
    ("name", "hand"),
    # with "can't be countered" (slice P4) added: 2.3107 + 0.0667, 1.8504 + 0.1377
    [
        ("Toski, Bearer of Secrets", 2.5679),
        ("Carnage Tyrant", 2.4990),
    ],  # from the code  ; the curve by size, 2026-12-24
)
def test_a_bodys_own_keyword_reads_as_before(name, hand):
    got = pi.protected(test_card(name), LIMITED)
    assert _between(got.yours, hand)
    assert got.status == pi.MEASURED
    assert got.second == got.asked == 0


# ── the registry ────────────────────────────────────────────────────────────────
def test_the_registry_reads_the_grants_two_info_figures():
    """The protection row: the mana family's unit added; Swiftfoot Boots' figures
    by part, the second order as INFO, stated, its equips' mana the boosts' (the haste
    beside); a card with no grant holds neither."""
    (fam,) = [f for f in fm.FAMILIES if f.name == "protection"]
    # the one-shot saves' events (slice P3a) beside
    # ward's tax (slice P5), then every unit a kept part can be in (slice P4)
    assert fam.units[:7] == (
        fm.ANSWERS_STOPPED,
        fm.WIN_POINTS,
        fm.MANA_WITH_A_USE,
        fm.CREATURES_KEPT,
        fm.CREATURES_REMOVED,
        fm.LIFE_POINTS,
        fm.MANA_SAVED,
    )
    assert set(fam.units) == set(fm.UNITS)
    assert fam.read is not None
    figures = {f.part: f for f in fam.read(test_card("Swiftfoot Boots"), LIMITED, None)}
    assert _between(figures["yours"].value, 1.5944)
    assert figures["yours"].status == pi.STATED
    assert _between(figures["second order"].value, 0.9167)
    assert figures["second order"].status == pi.STATED
    assert figures["second order"].unit == fm.WIN_POINTS
    assert figures["equips"].value == 0
    assert figures["equips"].unit == fm.MANA_WITH_A_USE
    toski = {
        f.part: f
        for f in fam.read(test_card("Toski, Bearer of Secrets"), LIMITED, None)
    }
    assert toski["second order"].value == toski["equips"].value == 0
    assert toski["second order"].status is None
