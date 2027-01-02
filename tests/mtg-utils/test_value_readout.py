"""The value readout (``_analysis/value_readout.py``, ``deck-tune --values``; ADR-0073's
amendment "the value readout"): what every family's number says about a card, each
figure in its own unit, side by side, never added up; read on real cards from the
testkit through the families' public entries."""

from __future__ import annotations

import dataclasses
import json

import pytest

from mtg_utils import combo_search, testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import arrivals_impact as ar
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import graveyard_impact as gi
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import noncreature_impact as nc
from mtg_utils._analysis.links import paid
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.mana import TAPPED_ENTRY
from mtg_utils._analysis.links.prices import OPEN
from mtg_utils._tuner import TuneParams, tune
from mtg_utils.hydrated_deck import HydratedDeck

COMMANDER = im.BOARDS["commander"]


def _read(name: str, board: im.Board = COMMANDER) -> vr.CardReadout:
    return vr.card_readout(testkit.test_card(name), board)


def _family(r: vr.CardReadout, label: str) -> vr.FamilyReadout:
    (got,) = [fr for fr in r.families if fr.family == label]
    return got


def _parts(fr: vr.FamilyReadout) -> dict[str, fm.Figure]:
    return {f.part: f for f in fr.figures}


# ── each family's figures, in its own unit ───────────────────────────────────────
def test_a_removal_spell_reads_the_removal_number_by_side():
    """Murder: the removal number's two sides, each its own figure, each the public
    entry's own value; no status recorded for it (the backlog)."""
    card = testkit.test_card("Murder")
    r = _read("Murder")
    parts = _parts(_family(r, "removal"))
    # its own side is what it could take aimed at your own, never a loss
    assert set(parts) == {"theirs", fm.AIMED_AT_YOUR_OWN}
    sides = {"theirs": "theirs", fm.AIMED_AT_YOUR_OWN: "yours"}
    for part, fig in parts.items():
        assert fig.value == im.impact(card, COMMANDER, sides[part])[0]
        assert fig.unit == fm.CREATURES_REMOVED
        assert fig.status == fm.UNRECORDED
    assert r.coverage == "covered"
    assert r.not_read == ()


@pytest.mark.parametrize(
    ("name", "own"),
    [
        # "Exile target creature.": its own side only if you aim it at your own
        ("Swords to Plowshares", fm.AIMED_AT_YOUR_OWN),
        # "{U}, Sacrifice this creature: ...": a loss of your own creature
        ("Glen Elendra Archmage", fm.pa.PAID),
    ],
)
def test_the_removal_numbers_own_side_says_whether_it_is_a_loss(name, own):
    parts = _parts(_family(_read(name), "removal"))
    assert own in parts
    assert {"yours", fm.pa.PAID, fm.AIMED_AT_YOUR_OWN} & set(parts) == {own}


@pytest.mark.parametrize(
    ("board", "status"), [(COMMANDER, "carried"), (LIMITED, "measured")]
)
def test_a_mana_rock_reads_mana_that_had_a_use_and_mana_made_apart(board, status):
    """Arcane Signet: the extra mana that had a use (``mana_use.mana_with_a_use``: the
    share measured on limited, carried to Commander), and mana MADE beside it, INFO,
    in its own unit, never added (the owner's decision 3); no tapped entry."""
    card = testkit.test_card("Arcane Signet")
    used, made = _family(_read("Arcane Signet", board), "mana").figures
    assert (used.part, used.unit, used.status) == (
        "had a use",
        fm.MANA_WITH_A_USE,
        status,
    )
    assert used.value == mu.mana_with_a_use(card, board).yours
    assert (made.part, made.unit, made.status) == ("made", fm.MANA_MADE, fm.UNRECORDED)
    assert made.words == (fm.MADE_INFO,)
    assert made.value == mi.mana_made(card, board)
    # a third or less of what it makes had a use
    assert 0 < used.value < made.value / 2


@pytest.mark.parametrize(
    ("name", "word", "status"),
    [
        ("Dark Ritual", mu.POOLED, "measured"),
        ("Big Score", mu.HELD, "stated"),
    ],
)
def test_a_ritual_and_a_treasure_read_mana_that_had_a_use_with_their_marks(
    name, word, status
):
    """Slice M2 (ADR-0070's amendment "mana that had a use: tokens and rituals"): a
    ritual's figure carries the pooled share's mark and its status (measured on
    limited); a Treasure maker's the stock's, stated. Mana made beside, INFO, more."""
    card = testkit.test_card(name)
    used, made = _family(_read(name, LIMITED), "mana").figures
    assert (used.part, used.unit, used.status) == (
        "had a use",
        fm.MANA_WITH_A_USE,
        status,
    )
    assert word in used.words
    assert used.value == mu.mana_with_a_use(card, LIMITED).yours > 0
    assert (made.part, made.unit) == ("made", fm.MANA_MADE)
    assert made.words == (fm.MADE_INFO,)
    assert made.value == mi.mana_made(card, LIMITED) > used.value


@pytest.mark.parametrize(
    ("name", "words"),
    [
        ("Beastcaller Savant", (mu.KIND_SHARE,)),
        ("Thran Spider", (mu.KIND_SHARE, mu.ABILITY_PART)),
    ],
)
@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
def test_restricted_mana_reads_its_figure_marked_stated(name, words, board):
    """Slice M4 (ADR-0070's amendment "mana that had a use: restricted mana"): mana
    spent only on creature spells (Beastcaller Savant) or a Powerstone's artifact
    spells and abilities (Thran Spider) reads the unrestricted share times its kind's
    share of your casts, stated, with its words; mana made beside, INFO, more."""
    card = testkit.test_card(name)
    used, made = _family(_read(name, board), "mana").figures
    assert (used.part, used.unit, used.status) == (
        "had a use",
        fm.MANA_WITH_A_USE,
        "stated",
    )
    assert set(words) <= set(used.words)
    assert used.value == mu.mana_with_a_use(card, board).yours > 0
    assert made.value == mi.mana_made(card, board) > used.value


@pytest.mark.parametrize(
    ("name", "board", "status"),
    [
        ("Azorius Guildgate", COMMANDER, "carried"),
        ("Azorius Guildgate", LIMITED, "carried"),
        ("Spirebluff Canal", COMMANDER, "carried"),
        ("Spirebluff Canal", LIMITED, "measured"),
    ],
)
def test_a_tapped_land_reads_mana_that_had_a_use_negative(name, board, status):
    """A tapped entry's price as played, negative, in mana that had a use, with the
    price's own status: Azorius Guildgate's is carried on every board (its turn 1
    reads the measured turn-1 cell, carried); Spirebluff Canal, a fast land with no tapped drop on
    turn 1, keeps the price's (measured on limited, carried to Commander). No mana
    made (a land's own mana is the land drop, zero by the mana number's definition)."""
    card = testkit.test_card(name)
    r = _read(name, board)
    fr = _family(r, "mana")
    (fig,) = fr.figures
    tapped = [lk for lk in mi.counted_links(card) if lk.kind == TAPPED_ENTRY]
    assert (fig.part, fig.unit, fig.status) == (
        "tapped entry",
        fm.MANA_WITH_A_USE,
        status,
    )
    assert fig.value == mi.tapped_entries_price(tapped, card, board)
    assert fig.value < 0
    assert fm.LAND_DROP in fr.left
    assert r.coverage == "covered (the land drop)"


def test_a_symmetric_sweep_keeps_its_parts_apart():
    """Wrath of God: the opponents' creatures and yours, two figures (the owner's
    decision 11), never netted; Rest in Peace's graveyards likewise."""
    wrath = _parts(_family(_read("Wrath of God"), "removal"))
    assert wrath["theirs"].value > 0
    assert wrath["yours"].value > 0  # a loss: a sweep takes yours, no aim
    card = testkit.test_card("Rest in Peace")
    rip = _parts(_family(_read("Rest in Peace"), "graveyard"))
    got = gi.graveyard_cards_moved(card, COMMANDER)
    assert (rip["theirs"].value, rip["yours"].value) == (got.theirs, got.yours)
    assert {f.unit for f in rip.values()} == {fm.GRAVEYARD_CARDS}


def test_a_haste_creature_reads_points_and_life_points_apart():
    """Goblin Guide: its body in points of win chance and haste's arrival-turn attack
    in one opponent's life points, two figures in two units."""
    card = testkit.test_card("Goblin Guide")
    fr = _family(_read("Goblin Guide", LIMITED), "creature body")
    by_unit = {f.unit: f for f in fr.figures}
    assert set(by_unit) == {fm.WIN_POINTS, fm.LIFE_POINTS}
    assert by_unit[fm.WIN_POINTS].value == bp.presence(card, LIMITED).value
    attack = bp.arrival_attack(card, LIMITED)
    assert attack is not None
    assert by_unit[fm.LIFE_POINTS].value == attack.life
    assert by_unit[fm.WIN_POINTS].status == by_unit[fm.LIFE_POINTS].status == "measured"


def test_a_narrowed_counterspell_is_unsized_with_its_word():
    """Tale's End (a legendary spell, or an ability): the counter number has no
    figure for it, says why, and the card is unread (Dispel is read by the quick
    pass's row Q5.1 since batch Q5)."""
    r = _read("Tale's End", LIMITED)
    fr = _family(r, "counterspells")
    assert fr.figures == ()
    assert fr.left == ("unsized: narrowed arms (C4)",)
    assert r.coverage == "unread"
    (gap,) = r.not_read
    assert gap.ability == "unit 0"
    assert "narrowed arms" in gap.why


def test_an_ability_no_number_sizes_is_listed():
    """Glen Elendra Archmage: persist's return is read by the quick pass (a card
    returning itself, row Q4.2, its body row AB.1, status quick pass, no word); its
    counter, held in play, by row S2.2: covered. Frontline Medic's, sacrificed to
    counter a spell, is unsized: the one ability no number sizes, partly read."""
    r = _read("Glen Elendra Archmage")
    got = _family(r, "arrivals")
    assert got.left == ()
    assert [(f.part, f.status) for f in got.figures] == [
        ("yours creature", "quick pass"),
        ("yours, the arrivals' presence", "quick pass"),
    ]
    assert (r.coverage, r.not_read) == ("covered", ())
    # a spell its trigger counters is cast as often as it counters: read on limited
    assert _read("Kheru Spellsnatcher", im.BOARDS["limited"]).coverage == "covered"
    medic = _read("Frontline Medic")
    assert medic.coverage == "partly"
    assert ["used after its permanent" in n.why for n in medic.not_read] == [True]


@pytest.mark.parametrize(
    ("name", "said"),
    [
        # "Tap two untapped artifacts and/or creatures you control: ...": a figure
        ("Sunshot Militia", ()),
        # "{2}{W}, Remove two +1/+1 counters from among creatures you control: ..."
        ("Hopeful Initiate", ()),
        # "Remove two +1/+1 counters from this creature: Regenerate it.": a figure too
        ("Experiment One", ()),
        # "{1}{G}, Remove two +1/+1 counters from this creature: Destroy target artifact."
        (
            "District Mascot",
            (f"2 of its own counters removed ({OPEN})",),
        ),
        # a near miss: a mana price and the card's own tap are in the figures
        ("Prodigal Pyromancer", ()),
        # an artifact given up for +2/+2: in the figures; a creature: never paid
        ("Atog", ()),
        (
            "Sepulcher Ghoul",
            (f"a creature of yours given up ({paid.NOTHING_BOUGHT})",),
        ),
    ],
)
def test_a_price_no_figure_holds_is_said(name, said):
    prices = _read(name).prices
    assert len(prices) == len(said)
    for line, words in zip(prices, said, strict=True):
        assert line.startswith("a price no figure holds")
        assert line.endswith(words)


# invariant: an unsized boost shows no figure
def test_a_boost_the_number_does_not_size_shows_no_figure_and_its_word():
    """Mass Hysteria's haste for everyone: the boosts number leaves a lasting haste grant
    unsized (slice B2: the arrival attack, its arriving bodies unmeasured), so it
    shows no figure and its word."""
    assert _family(_read("Mass Hysteria"), "boosts") == vr.FamilyReadout(
        "boosts", (), (bi.HASTE_GRANT,)
    )


@pytest.mark.parametrize("board", [LIMITED, COMMANDER])
def test_an_anthem_reads_points_stated_and_no_counters_placed(board):
    """Glorious Anthem: its points of win chance, STATED (the rents' band
    difference, the owner's decision 29); no counters placed."""
    got = bi.boosted(testkit.test_card("Glorious Anthem"), board)
    points, *rest = _family(_read("Glorious Anthem", board), "boosts").figures
    assert (points.part, points.unit, points.status) == (
        "yours",
        fm.WIN_POINTS,
        "stated",
    )
    assert points.value == got.yours > 0
    assert all(not f.value for f in rest)


@pytest.mark.parametrize("board", [LIMITED, COMMANDER])
def test_an_equipment_reads_points_and_its_equips_mana_apart(board):
    """Bonesplitter (slice B3): its points of win chance, STATED, and the mana
    its equips ask that had a use, spent (negative), stated, in the mana
    family's unit, never added to the points."""
    got = bi.boosted(testkit.test_card("Bonesplitter"), board)
    parts = _parts(_family(_read("Bonesplitter", board), "boosts"))
    assert set(parts) == {"yours", "equips"}
    assert (parts["yours"].unit, parts["yours"].status) == (fm.WIN_POINTS, "stated")
    assert parts["yours"].value == got.yours > 0
    assert (parts["equips"].unit, parts["equips"].status) == (
        fm.MANA_WITH_A_USE,
        "stated",
    )
    assert parts["equips"].value == -got.asked < 0


@pytest.mark.parametrize("board", [LIMITED, COMMANDER])
def test_a_counter_maker_reads_points_stated_and_counters_placed_beside(board):
    """Luminarch Aspirant: its counters' points of win chance, STATED (the band
    difference, the owner's decision 29), and the counters placed beside, INFO, in
    their own unit, never added."""
    card = testkit.test_card("Luminarch Aspirant")
    got = bi.boosted(card, board)
    points, placed = _family(_read("Luminarch Aspirant", board), "boosts").figures
    assert (points.part, points.unit, points.status) == (
        "yours",
        fm.WIN_POINTS,
        "stated",
    )
    assert points.value == got.yours > 0
    assert (placed.unit, placed.words) == (fm.COUNTERS_PLACED, (fm.PLACED_INFO,))
    assert placed.value == got.events > 0


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, (0.093017, 0.223461, 0.662425)),
        # recomputed: hold's level (the plan's hand script on the new arrival.json)
        (COMMANDER, (0.086550, 0.207926, 0.616372)),
    ],
)
def test_a_trick_reads_kills_kept_and_damage_apart(board, hand):
    """Giant Growth (slice B4; ``test_links_trick_impact.py``'s hand values): what a
    cast does, per seen copy, in three units never added (the removal family's,
    your creatures kept, the life family's), each STATED (decision 25)."""
    r = _read("Giant Growth", board)
    parts = _parts(_family(r, "boosts"))
    assert {p: (f.unit, f.status) for p, f in parts.items()} == {
        "theirs, killed by a trick": (fm.CREATURES_REMOVED, "stated"),
        "yours, kept by a trick": (fm.CREATURES_KEPT, "stated"),
        "theirs, a trick's damage": (fm.LIFE_POINTS, "stated"),
    }
    names = (
        "theirs, killed by a trick",
        "yours, kept by a trick",
        "theirs, a trick's damage",
    )
    for name, value in zip(names, hand, strict=True):
        assert value * 0.995 < parts[name].value < value * 1.005
    assert r.coverage == "covered"


def test_a_reanimation_reads_arrivals_and_their_presence_apart():
    """Reanimate on limited: one arrival of yours in events, and the arriving
    creature's presence beside it in points of win chance, never added (the owner's
    decision 6); each the arrivals number's own part."""
    card = testkit.test_card("Reanimate")
    got = ar.arrivals(card, LIMITED)
    parts = _parts(_family(_read("Reanimate", LIMITED), "arrivals"))
    assert set(parts) == {"yours creature", "yours, the arrivals' presence"}
    assert parts["yours creature"].value == got.yours_creature.value
    assert parts["yours creature"].unit == fm.ARRIVALS
    presence = parts["yours, the arrivals' presence"]
    assert (presence.value, presence.unit) == (got.presence.value, fm.WIN_POINTS)


def test_a_noncreature_removal_reads_by_kind_apart_from_creatures():
    """Shatter: the count of noncreature removals by side and kind in its own unit,
    and the artifact creatures it takes in creatures removed; its own side is what
    it could take aimed at your own (a target)."""
    card = testkit.test_card("Shatter")
    got = nc.permanents_removed(card, LIMITED)
    parts = _parts(_family(_read("Shatter", LIMITED), "removal"))
    assert parts["theirs: artifact"].value == got.theirs.kinds.artifact
    assert parts["theirs: artifact"].unit == fm.NONCREATURE_REMOVED
    assert parts["theirs: artifact creature"].unit == fm.CREATURES_REMOVED
    assert f"{fm.AIMED_AT_YOUR_OWN}: artifact" in parts
    assert "theirs" not in parts  # the removal number counts none of its links


def test_the_removal_figure_is_the_removal_number_alone_its_alternatives_apart():
    """Vindicate on Commander: the removal family's "theirs" is exactly the removal
    number's (``impact.impact``), never with the noncreature alternative added; the
    alternative parts are listed apart, each equal to the count of noncreature
    removals' own ``alternative`` of its side and kind."""
    card = testkit.test_card("Vindicate")
    parts = _parts(_family(_read("Vindicate"), "removal"))
    assert parts["theirs"].value == im.impact(card, COMMANDER, "theirs")[0]
    got = nc.permanents_removed(card, COMMANDER)
    want = {
        f"{who}: {kind}, {fm.ALTERNATIVE}": value
        for who, removed in (("theirs", got.theirs), (fm.AIMED_AT_YOUR_OWN, got.yours))
        for kind, value in zip(nc.Kinds._fields, removed.alternative, strict=True)
        if value
    }
    assert want
    alt = {p: f.value for p, f in parts.items() if p.endswith(fm.ALTERNATIVE)}
    assert alt == want


def test_a_kill_of_any_permanent_reads_its_noncreature_supply_as_an_alternative():
    """Vindicate ("Destroy target permanent."): the removal number's creature, and
    beside it what the same use could take of the noncreature supply, each kind a
    part labelled an alternative, never added to the creature (unrecorded: the
    removal number records no status)."""
    parts = _parts(_family(_read("Vindicate", LIMITED), "removal"))
    assert parts["theirs"].status == fm.UNRECORDED
    alt = {p: f for p, f in parts.items() if p.endswith(fm.ALTERNATIVE)}
    assert "theirs: land, alternative to its creature" in alt
    assert {f.unit for f in alt.values()} == {fm.NONCREATURE_REMOVED}


# ── each family's unit, pinned ───────────────────────────────────────────────────
def test_each_family_declares_its_units():
    """One assertion a family: the units its figures are in (a swapped unit fails)."""
    units = {vr._label(f): f.units for f in (*fm.FAMILIES, *fm.CARD_FAMILIES)}
    assert units["removal"] == (
        "creatures removed",
        "permanents removed (noncreature)",
        "permanents of yours re-entered",
        "cards of yours back in hand for re-use",
    )
    assert units["card draw"] == (
        "cards",
        "cards an opponent lost",
        "cards of yours given up",
    )
    assert all(u in fm.UNITS for f in units.values() for u in f)
    assert units["mana"] == ("mana made", "mana that had a use")
    assert units["tokens"] == ("creature tokens",)
    assert units["life"] == ("life points",)
    assert units["counterspells"] == (
        "opposing spells stopped",
        "opposing abilities countered",
    )
    assert units["cost changes"] == (
        "mana saved (from your side)",
        "mana that had a use",
    )
    assert units["graveyard"] == ("cards moved from a graveyard",)
    assert units["creature body"] == (
        "points of win chance",
        "mana that had a use",  # asked to turn a two-faced card
        "life points",
    )
    assert units["flash ambush"] == (
        "creatures removed",
        "your creatures kept",
        "life points",
    )
    assert units["arrivals"] == ("arrivals", "points of win chance")
    assert units["boosts"] == (
        "points of win chance",
        "counters placed",
        "mana that had a use",
        "creatures removed",
        "your creatures kept",
        "life points",
        "power taken for a turn",
    )
    # ward's tax (slice P5), then every unit a kept part can be in (slice P4)
    assert units["protection"][:7] == (
        "answers stopped",
        "points of win chance",
        "mana that had a use",
        "your creatures kept",
        "creatures removed",
        "life points",
        "mana saved (from your side)",
    )
    assert units["taps"] == (
        "opposing permanents tapped",
        "untap steps an opposing permanent skipped",
        "opposing permanents made to enter tapped",
        "creatures of yours tapped as a price",
    )
    assert units["mill"] == ("cards milled",)


def test_a_protection_grant_reads_its_figures_by_part():
    """Slice P2 sizes a grant to an Equipment's creature: Swiftfoot Boots' points
    (stated), its second order, no word left; its equips' mana that had a use (INFO) is
    one price, beside the haste the same equip gives (a boost's), never in both."""
    boots = _read("Swiftfoot Boots", LIMITED)
    fam = _family(boots, "protection")
    parts = _parts(fam)
    assert fam.left == ()
    assert 1.5944 * 0.99 < parts["yours"].value < 1.5944 * 1.01
    assert parts["yours"].status == "stated"
    assert "equips" not in parts
    equips = _parts(_family(boots, "boosts"))["equips"]
    assert -0.6087 * 1.01 < equips.value < -0.6087 * 0.99


def test_an_indestructible_creature_reads_its_kept_stay_by_part():
    """Toski, Bearer of Secrets (slice P1): the kept stay's points, measured on
    limited and carried on Commander, the split and the redirected answer apart
    (stated), the answers stopped in their own unit."""
    # Commander: its own cast timing, limited's worth per cast (decision 94)
    for board, status, yours in (
        (LIMITED, "measured", 2.5679),  # the curve by size, 2026-12-24
        (COMMANDER, "carried", 2.0788),
    ):
        parts = _parts(_family(_read("Toski, Bearer of Secrets", board), "protection"))
        # its "can't be countered" (slice P4): its kept points in "yours" (2.4987 +
        # 0.0692), its card draw's kept part beside in cards
        assert set(parts) == {
            "yours",
            "split",
            "redirected",
            "answers stopped",
            "kept from a counter: draw: yours",
        }
        assert yours * 0.99 < parts["yours"].value < yours * 1.01
        assert parts["yours"].status == parts["answers stopped"].status == status
        assert parts["split"].status == parts["redirected"].status == "stated"
        assert parts["redirected"].value < 0
        assert parts["answers stopped"].unit == fm.ANSWERS_STOPPED


#: A card a family's number sizes, for each family with a number.
_SIZED = {
    "removal": "Murder",
    "card draw": "Divination",
    "mana": "Arcane Signet",
    "tokens": "Krenko, Mob Boss",
    "arrivals": "Reanimate",
    "life": "Gray Merchant of Asphodel",
    "counterspells": "Essence Scatter",
    "cost changes": "Thalia, Guardian of Thraben",
    "graveyard": "Rest in Peace",
    "creature body": "Goblin Guide",
    "flash ambush": "Spectral Sailor",
    "boosts": "Luminarch Aspirant",
    "protection": "Toski, Bearer of Secrets",
    "taps": "Dispatch",
    "mill": "Glimpse the Unthinkable",
}


@pytest.mark.parametrize(("label", "name"), sorted(_SIZED.items()))
def test_a_family_gives_its_figures_in_its_own_units(label, name):
    (fam,) = [f for f in (*fm.FAMILIES, *fm.CARD_FAMILIES) if vr._label(f) == label]
    figures = _family(_read(name, LIMITED), label).figures
    assert figures
    assert {f.unit for f in figures} <= set(fam.units)


def test_a_counterspells_inferred_stops_are_marked_inferred():
    """Essence Scatter on limited: the measured stops measured (its own curve), the
    inferred term apart with its own status, never measured (the review's D)."""
    parts = _parts(_family(_read("Essence Scatter", LIMITED), "counterspells"))
    assert set(parts) == {"measured", "inferred"}
    assert parts["measured"].status == "measured"
    assert parts["inferred"].status == fm.INFERRED
    assert vr.MARKS[fm.INFERRED] in vr.LEGEND[1]


def test_a_lifted_counterspell_shows_its_lower_end_beside_never_counted():
    """Counterspell on Commander (the owner's decision 26): beside each lifted part
    its one-opponent reading, INFO, a part of its own; the coverage row's value is the
    figure's alone. On Brawl (one opponent) the lower end is the figure: none shown."""
    parts = _parts(_family(_read("Counterspell", COMMANDER), "counterspells"))
    assert set(parts) == {
        "measured", "inferred", "measured lower end", "inferred lower end",
    }  # fmt: skip
    lower = parts["measured lower end"]
    assert 0.505545 - 1e-5 < lower.value < 0.505545 + 1e-5
    assert lower.status == parts["measured"].status == "stated"
    assert parts["inferred lower end"].status == fm.INFERRED
    assert lower.words == parts["inferred lower end"].words == (fm.LOWER_END_INFO,)
    row = fm.card_row(testkit.test_card("Counterspell"), COMMANDER)
    values = [lk["value"] for lk in vr._family_rows(row, "countering")]
    assert values == [parts["measured"].value]
    assert any(fm.LOWER_END in line for line in vr.LEGEND)
    brawl = _parts(_family(_read("Counterspell", im.BOARDS["brawl"]), "counterspells"))
    assert set(brawl) == {"measured", "inferred"}


def test_the_legend_explains_the_cost_numbers_sign():
    assert any(
        fm.MANA_SAVED in line and "+ saves you mana" in line for line in vr.LEGEND
    )


# ── nothing adds across units ────────────────────────────────────────────────────
def test_the_records_hold_no_field_that_sums():
    """The record's fields are pinned: a figure has ONE unit, and nothing at the
    family or card level holds a number of its own."""
    assert [f.name for f in dataclasses.fields(fm.Figure)] == [
        "part", "value", "unit", "status", "words",
    ]  # fmt: skip
    assert [f.name for f in dataclasses.fields(vr.FamilyReadout)] == [
        "family", "figures", "left",
    ]  # fmt: skip
    assert [f.name for f in dataclasses.fields(vr.CardReadout)] == [
        "name", "board", "families", "coverage", "not_read", "errors", "gift",
        "prices", "casts", "accounts",
    ]  # fmt: skip


def _numbers_outside_figures(node: object, *, in_figure: bool = False) -> list:
    if isinstance(node, dict):
        figure = "unit" in node and "value" in node
        if figure:
            assert node["unit"] in fm.UNITS
        return [
            x
            for k, v in node.items()
            for x in _numbers_outside_figures(v, in_figure=figure and k == "value")
        ]
    if isinstance(node, list):
        return [x for v in node for x in _numbers_outside_figures(v)]
    if isinstance(node, (int, float)) and not isinstance(node, bool):
        return [] if in_figure else [node]
    return []


@pytest.mark.parametrize(
    "name",
    ["Murder", "Azorius Guildgate", "Wrath of God", "Goblin Guide", "Mind Stone",
     "Thalia, Guardian of Thraben", "Lightning Bolt", "Rest in Peace", "Dispel"],
)  # fmt: skip
def test_every_number_of_a_card_record_is_a_figure_with_its_unit(name):
    record = vr.readout_json(_read(name))
    assert _numbers_outside_figures(record) == []
    assert record["families"]


def test_the_table_has_one_column_a_family_unit():
    hd = _hd()
    block = vr.deck_values(hd.deck_records(), "commander")
    md = block["markdown"]
    head = md.splitlines()[2]
    assert head.startswith("| card | ")
    assert head.endswith(" | not read |")
    columns = head.strip("| ").split(" | ")[1:-1]
    assert "mana: mana made" in columns
    assert "mana: mana that had a use" in columns
    assert all(c.partition(": ")[2] in fm.UNITS for c in columns)
    assert block["deck_line"].startswith(f"Deck ({len(hd.deck_records())} cards): ")
    assert [c["name"] for c in block["cards"]] == [r["name"] for r in hd.deck_records()]


def test_a_format_with_no_measured_board_reads_nothing():
    block = vr.deck_values([testkit.test_card("Murder")], "")
    assert block["cards"] == []
    assert "No measured board" in block["note"]


# ── the tune: off by default, a block of its own with the flag ───────────────────
for _n in ("Krenko, Mob Boss", "Goblin Rabblemaster", "Murder", "Arcane Signet",
           "Azorius Guildgate", "Mountain"):  # fmt: skip
    testkit.test_card_ir(_n)


def _hd() -> HydratedDeck:
    names = ["Goblin Rabblemaster", "Murder", "Arcane Signet", "Azorius Guildgate", "Mountain"]  # fmt: skip
    index = {n: testkit.test_card(n) for n in ["Krenko, Mob Boss", *names]}
    deck = {
        "format": "commander",
        "commanders": [{"name": "Krenko, Mob Boss", "quantity": 1}],
        "cards": [{"name": n, "quantity": 1} for n in names],
    }
    return HydratedDeck.from_parsed(deck, by_name=index)


def _no_search(**_kw):
    return []


def test_the_flag_off_leaves_the_tune_as_it_was_and_on_adds_only_values(monkeypatch):
    monkeypatch.setattr(combo_search, "combo_search", lambda _hd: {"combos": []})
    params = TuneParams(max_swaps=0)
    plain = tune(_hd(), search_fn=_no_search, params=params)
    off = tune(_hd(), search_fn=_no_search, params=params, values=False)
    on = tune(_hd(), search_fn=_no_search, params=params, values=True)
    assert "values" not in plain
    assert json.dumps(off, sort_keys=True) == json.dumps(plain, sort_keys=True)
    rest = {k: v for k, v in on.items() if k != "values"}
    assert json.dumps(rest, sort_keys=True) == json.dumps(plain, sort_keys=True)
    assert list(on) == [*plain, "values"]
    assert on["values"]["board"] == "commander"
    assert on["values"]["cards"][0]["name"] == "Krenko, Mob Boss"


# ── the CLI: --values ────────────────────────────────────────────────────────────
def _cli(tmp_path, monkeypatch, *flags):
    from click.testing import CliRunner

    import mtg_utils.deck_tune as deck_tune_mod

    monkeypatch.setattr(combo_search, "combo_search", lambda _hd: {"combos": []})
    monkeypatch.setattr(deck_tune_mod, "_ensure_ir", lambda: None)
    seen: dict = {}

    def spy(_hd, *, params, **kw):
        seen.update(kw, params=params)
        out = {"scorecard": {}}
        if kw.get("values"):
            out["values"] = {"markdown": "THE-TABLE"}
        return out

    monkeypatch.setattr(deck_tune_mod, "tune", spy)
    deck = tmp_path / "deck.json"
    deck.write_text(
        json.dumps(
            {
                "format": "commander",
                "commanders": [{"name": "Krenko, Mob Boss", "quantity": 1}],
                "cards": [{"name": "Mountain", "quantity": 10}],
            }
        )
    )
    hyd = tmp_path / "hyd.json"
    hyd.write_text(
        json.dumps(
            [testkit.test_card("Krenko, Mob Boss"), testkit.test_card("Mountain")]
        )
    )
    res = CliRunner().invoke(
        deck_tune_mod.main, [str(deck), "--bulk-data", str(hyd), *flags]
    )
    assert res.exit_code == 0, res.output
    return seen, res


def test_the_cli_asks_no_values_by_default(tmp_path, monkeypatch):
    seen, res = _cli(tmp_path, monkeypatch)
    assert seen["values"] is False
    assert json.loads(res.stdout) == {"scorecard": {}}
    assert "THE-TABLE" not in res.output


def test_the_cli_values_flag_prints_the_table_beside_one_json_document(
    tmp_path, monkeypatch
):
    seen, res = _cli(tmp_path, monkeypatch, "--values")
    assert seen["values"] is True
    assert json.loads(res.stdout)["values"] == {"markdown": "THE-TABLE"}
    assert "THE-TABLE" in res.stderr
