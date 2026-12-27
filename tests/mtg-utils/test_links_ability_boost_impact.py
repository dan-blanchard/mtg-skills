"""The boost number for a one-turn boost delivered by an ability (slice B5,
``links.ability_boost_impact``; ADR-0070's amendment "the boost number: one-turn boosts
delivered by abilities"): its inputs file pinned (``data/ability_boost_rates.json``,
written by ``~/mtg/tuner-work/cause-graph/impact/boost-number-b5/plan/make_inputs.py``
from the M-T2 rates run); the unit facts the run's population reads
(``BoostLink.sorcery_speed``, ``other_cost``, ``loyalty_ability``, ``gates``); each row
on a real card through the public entry, inside a two-sided range around the hand value
(``impact/boost-number-b5/plan/hand.py`` -> ``hand.txt``: the data files and the board
read by hand, never the number's code); every one-turn ability link the run leaves out
reading nothing with its word; the time base's ceiling."""

from __future__ import annotations

import ast
import hashlib
import inspect
from dataclasses import replace
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import families
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import trick_impact as tr

# (limited as its kinds are read, no card's own counts: ``test_links_own_uses_boosts``)
LIMITED = replace(im.BOARDS["limited"], own_counts=False)
BRAWL, COMMANDER = im.BOARDS["brawl"], im.BOARDS["commander"]
BOOST = next(f for f in families.FAMILIES if f.name == "boost")


def _between(value: float, hand: float) -> bool:
    """Inside 0.5% either side of the hand value (a negative one too)."""
    lo, hi = sorted((hand * 0.995, hand * 1.005))
    return lo < value < hi


def _read(name: str, board: im.Board) -> ab.AbilityBoosts:
    return ab.ability_boosts(testkit.test_card(name), board)


def _sized(name: str, board: im.Board) -> bi.Part:
    return next(p for p in _read(name, board).parts if p.value)


def _figures(name: str, board: im.Board) -> dict[str, families.Figure]:
    return {f.part: f for f in BOOST.read(testkit.test_card(name), board, None)}


# ── the inputs file ────────────────────────────────────────────────────────────────
def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/ability_boost_rates.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "c2094f650d38fb65a99afa3bac266229fc137a6ce33c3280c5d1b583c28205e0"
    )


def test_the_input_says_what_it_is():
    data = ab.ability_boost_rates()
    meta = data["meta"]
    assert meta["boards"] == {
        "limited": "measured",
        "brawl": "carried",
        "commander": "carried",
    }
    assert len(meta["sets"]) == 26
    digests = {s["name"]: s["sha256"] for s in meta["sources"]}
    # the re-derived run (rulings digest, "THE ABILITY-BOOST RATES (M-T2 rates)")
    assert digests["rates"] == (
        "cdc07d2d80d73314e15885700879306e10d30a7b474ea6fd1a4272185397bb20"
    )
    assert digests["report"] == (
        "31cfdc2dff4fdc5b023a60a4eecc0d7e315988ef2184d9f765c3ba134073da1e"
    )
    # KA6 (T1) and the ruling on KA7b, item 4 (T2.group): read as floors
    assert meta["lower_bound_rows"] == ["T1", "T2.group"]
    assert data["read"]["half_round"] == {
        "turn": {"own": 0.5, "opp": 0.5},
        "next turn": {"own": 1.0, "opp": 0.5},
    }


def test_three_cells_against_the_run_json():
    """Three cells of the run's ``rows`` (its full floats) and an arrival rate."""
    data = ab.ability_boost_rates()
    rows = data["rows"]
    assert rows["A1|2|instant"]["own"]["rate"] == 0.15998371266901615
    assert rows["K.trig|attacks"]["own"]["rate"] == 0.33952239482850954
    assert rows["T2.group"]["own"]["use_turns"] == 88341
    assert rows["L|*"]["thin"] is True
    assert round(data["arrival"]["T2.group"]["per_arrival"], 4) == 0.1645


# ── the unit facts the run's population reads ─────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "field", "value"),
    [
        ("Zookeeper Mechan", "sorcery_speed", True),
        ("Knight of Dusk's Shadow", "sorcery_speed", False),
        ("Psychic Frog", "other_cost", True),
        ("Knight of Dusk's Shadow", "other_cost", False),
        ("Elspeth, Storm Slayer", "loyalty_ability", True),
        ("Thrashing Frontliner", "gates", ("attack_target_filter",)),
        ("Dauntless Veteran", "gates", ()),
    ],
)
def test_a_one_turn_link_carries_its_units_facts(name, field, value):
    links = [
        lk
        for lk in bo.card_boost_links(testkit.test_card(name))
        if lk.held in bo.ONE_TURN
    ]
    assert links
    assert all(getattr(lk, field) == value for lk in links)


# ── the rows, by hand ──────────────────────────────────────────────────────────────
# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize(
    ("name", "board", "hand", "mana"),
    [
        (
            "Knight of Dusk's Shadow",
            LIMITED,
            0.203537,
            0.721379,
        ),  # trigger-rates-2  ; the step on the same creature, 2026-12-25
        (
            "Knight of Dusk's Shadow",
            BRAWL,
            0.185358,
            0.687785,
        ),  # trigger-rates-2  ; the step on the same creature, 2026-12-25
        (
            "Knight of Dusk's Shadow",
            COMMANDER,
            0.171247,
            0.601466,
        ),  # trigger-rates-2  ; the step on the same creature, 2026-12-25
        (
            "Heir to Dragonfire",
            LIMITED,
            0.083258,
            0.314077,
        ),  # trigger-rates-2  ; the step on the same creature, 2026-12-25
    ],
)
def test_a_self_pump_stacks_its_uses(name, board, hand, mana):
    """A1. Knight of Dusk's Shadow (2/2, {1}{B}: +1/+1; band 2 of the uses, its own
    cell): k uses stack on its body (0.66 / 0.22 / 0.09 / 0.03), half a round a
    use-turn, the arrival turn's uses beside; the mana at the seam's forced share. Heir
    to Dragonfire ({R}: +1/+0; band 1 of the uses thin: its row over the bands)."""
    got = _read(name, board)
    assert _between(got.yours, hand)
    assert _between(got.asked, mana)


# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize(
    ("name", "board", "hand", "mana"),
    [
        (
            "Zookeeper Mechan",
            LIMITED,
            0.199727,
            1.519294,
        ),  # trigger-rates-2  ; the step on the same creature, 2026-12-25
        (
            "Purphoros, God of the Forge",
            LIMITED,
            0.111302,  # the step on the same creature, 2026-12-25
            0.332539,
        ),  # own-turns  ; from the code  ; from the code
        (
            "Purphoros, God of the Forge",
            BRAWL,
            0.090387,
            0.305024,
        ),  # own-turns  ; the step on the same creature, 2026-12-25
        (
            "Purphoros, God of the Forge",
            COMMANDER,
            0.102964,
            0.304284,
        ),  # own-turns  ; the step on the same creature, 2026-12-25
        (
            "Poison Dart Frog",
            LIMITED,
            0.081846,
            0.252499,
        ),  # trigger-rates-2  ; the step on the same creature, 2026-12-25
        (
            "Psychic Frog",
            LIMITED,
            0.144006,
            0.0,
        ),  # own-turns  ; the step on the same creature, 2026-12-25
    ],
)
def test_an_activated_boost_reads_its_rows_rate(name, board, hand, mana):
    """A2 (Zookeeper Mechan, a sorcery-speed +4/+0 on one of yours: its own speed's
    cell, no opponent's-turn use; excludes the instant-speed row, 0.0784); A3
    (Purphoros, {2}{R}: your creatures +1/+0, on a creature card's own ability: E[N
    | N >= 1]; excludes P(N >= 1) E[N | N >= 1], 0.1941); K.act (Poison Dart Frog,
    a reach body gaining deathtouch: the keyword's rent on reach); A.cost (Psychic
    Frog, exile three cards: gains flying, its body to the flying kind; no mana)."""
    got = _read(name, board)
    assert _between(got.yours, hand)
    assert got.asked == pytest.approx(mana, rel=0.005, abs=1e-12)


# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        (
            "Dauntless Veteran",
            LIMITED,
            0.696493,
        ),  # own-turns  ; the step on the same creature, 2026-12-25
        (
            "Dauntless Veteran",
            BRAWL,
            0.601718,
        ),  # own-turns  ; the step on the same creature, 2026-12-25
        (
            "Dauntless Veteran",
            COMMANDER,
            0.638013,
        ),  # own-turns  ; the step on the same creature, 2026-12-25
        (
            "Oliphaunt",
            LIMITED,
            0.209172,
        ),  # own-turns  ; from the code  ; the step on the same creature, 2026-12-25
    ],
)
def test_an_attack_trigger_reads_its_fire_rate(name, board, hand):
    """T2.group (Dauntless Veteran: your creatures +1/+1 on its attack; excludes no
    arrival term, 1.0834), T2.one (Oliphaunt: another of yours +2/+0 and trample,
    kbar fresh creatures, P(N >= 2 | N >= 1)). A trigger asks no mana. (K.trig's card,
    Kagha, Shadow Archdruid, reads MIXED since the count of mills: the test below.)"""
    got = _read(name, board)
    assert _between(got.yours, hand)
    assert got.asked == 0.0


# invariant: the kinds' reading, no card's own counts
def test_a_mill_beside_the_boost_leaves_the_boost_its_figure():
    """Kagha, Shadow Archdruid ("Whenever Kagha attacks, it gains deathtouch until end
    of turn. Mill two cards."): since the count of mills (ADR-0070, "the mill events")
    its attack trigger holds another family's link beside the boost; row B6.6 reads
    the boost alone again, at the figure it had before that slice (quick pass)."""
    for board, was in (
        (LIMITED, 0.2430),  # the step on the same creature, 2026-12-25
        (BRAWL, 0.2194),  # the step on the same creature, 2026-12-25
        (COMMANDER, 0.2225),  # the step on the same creature, 2026-12-25
    ):  # from the code
        got = _read("Kagha, Shadow Archdruid", board)
        assert got.yours == pytest.approx(was, abs=1e-4)
        assert got.status == "quick pass"


# invariant: the kinds' reading, no card's own counts
def test_a_group_trigger_is_a_lower_bound():
    """The ruling on KA7b, item 4: T2.group's rate is a floor, marked."""
    assert ab.LOWER_BOUND in _sized("Dauntless Veteran", LIMITED).marks
    assert ab.LOWER_BOUND not in _sized("Purphoros, God of the Forge", LIMITED).marks


# invariant: the kinds' reading, no card's own counts
def test_a_sorcery_speed_ability_reads_no_opponents_turn(monkeypatch):
    """CR 602.5d: a sorcery-speed unit reads ``s_opp`` 0 whatever its cell says (the
    ruling on KA7a): every sorcery cell given its own-turn rate on the opponent's
    turns leaves it unchanged (the run's own A2 sorcery cell reads 4 such use-turns
    of 170,501, so the real data cannot show it)."""
    card = testkit.test_card("Zookeeper Mechan")
    before = ab.ability_boosts(card, LIMITED).yours
    data = ab.ability_boost_rates()
    rows = dict(data["rows"])
    for key in [k for k in rows if k.endswith("|sorcery")]:
        rows[key] = {**rows[key], "opp": {**rows[key]["own"]}}
    monkeypatch.setattr(ab, "ability_boost_rates", lambda: {**data, "rows": rows})
    assert ab.ability_boosts(card, LIMITED).yours == pytest.approx(before, rel=1e-12)
    assert ab.SORCERY in _sized("Zookeeper Mechan", LIMITED).marks


# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize(
    ("board", "status"),
    [(LIMITED, "measured"), (BRAWL, "carried"), (COMMANDER, "carried")],
)
def test_the_rate_is_measured_on_limited_and_carried_elsewhere(board, status):
    """Decision 65: Brawl and Commander read their own turns out, the use rate
    carried; every sized part stated."""
    part = _sized("Purphoros, God of the Forge", board)
    assert dict(part.inputs)[ab.USE_RATE] == status
    assert part.status == "stated"


# ── the card and the readout ─────────────────────────────────────────────────────────
# invariant: the kinds' reading, no card's own counts
def test_a_units_links_read_one_worth_and_one_mana():
    """Shifting Ceratops ({G}: your choice of reach, trample or haste): two one-turn
    links of one unit read the unit's worth; the card counts it and its mana once."""
    got = _read("Shifting Ceratops", LIMITED)
    sized = [p for p in got.parts if p.value]
    assert len(sized) == 2
    assert sized[0].value == sized[1].value
    assert got.yours == pytest.approx(sized[0].value, rel=1e-12)
    # packet-boosts-1: its haste mode is read, an arrival turn's use paid apart
    (hasty,) = (p for p in got.parts if p.life)
    assert got.life == pytest.approx(hasty.life, rel=1e-12)
    assert got.asked == pytest.approx(sized[0].asked + hasty.asked, rel=1e-12)


# invariant: the kinds' reading, no card's own counts
def test_the_readout_adds_the_ability_part_to_the_counters_and_keeps_its_mana_apart():
    """Psychic Frog: its +1/+1 counter (B1, 1.383473) and its flying (B5) are
    separate abilities, added; Zookeeper Mechan's abilities' mana is the boost
    family's alone: the mana family's own figure (its mana ability) does not hold
    it."""
    frog = _figures("Psychic Frog", LIMITED)
    assert _between(frog["yours"].value, 1.383473 + 0.144006)
    assert frog["abilities' mana"].value == 0.0
    mech = _figures("Zookeeper Mechan", LIMITED)
    assert _between(mech["abilities' mana"].value, -1.519294)
    assert mech["abilities' mana"].status == "stated"
    mana = next(f for f in families.FAMILIES if f.name == "mana")
    had = {
        f.part: f.value
        for f in mana.read(testkit.test_card("Zookeeper Mechan"), LIMITED, None)
    }
    assert _between(had["had a use"], 0.806240)


# invariant: the kinds' reading, no card's own counts
def test_the_registry_counts_an_ability_link_and_says_its_inputs():
    card = testkit.test_card("Knight of Dusk's Shadow")
    (link,) = [lk for lk in bo.card_boost_links(card) if ab.ability_link(lk, card)]
    noted: list[str] = []
    value = BOOST.value(card, link, None, LIMITED, noted.append)
    assert _between(
        value, 0.203537
    )  # own-turns  ; the step on the same creature, 2026-12-25
    assert noted == ["stated"]
    assert BOOST.why(card, link, LIMITED) == ""
    assert "measured: the ability's use-turns per round out" in BOOST.note(
        card, link, LIMITED
    )


# ── the words: what it leaves at 0 ────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Agonasaur Rex", ab.EVENT),
        ("Odric, Lunarch Marshal", bo.PROTECTION_WORD),
        ("Myr Battlesphere", bi.X_WORD),
        ("Undulating Witness", ab.KEEPS_ITS_SIZE),
        ("Massacre Wurm", bo.SHRINK_WORD),
        ("Diamond Faerie", bi.NO_CELL),
        ("Dreadhorde Invasion", ab.NONCREATURE),
        # a land that becomes a creature (a creature's own base power is a boost now)
        ("Treetop Village", ab.ANIMATION),
        ("Duskana, the Rage Mother", bi.NARROWED_PICK),
    ],
)
# invariant: Diamond Faerie's Snow narrowing has no cell on the base or after slice B7a;
# Goreclaw's power-4 group, this row before, is sized by B7a; the uses by rule and the
# thin cells (batch Q2) are sized now: their cards' rows moved to the word behind
# (Craterhoof's count, Captain Lannery Storm's Treasure, Odric's protection) or to
# test_links_quick_pass_boosts.py (Balmor, Elspeth, Lightfoot Rogue; Thrashing
# Frontliner reads row Q1.3 over its thin T1 cell)
def test_a_one_turn_ability_link_the_run_left_out_reads_nothing_with_its_word(
    name, word
):
    card = testkit.test_card(name)
    links = [
        lk
        for lk in bo.card_boost_links(card)
        if tr.one_turn(lk) and BOOST.why(card, lk, LIMITED) == word
    ]
    assert links
    assert all(
        BOOST.value(card, lk, None, LIMITED, lambda _s: None) == 0.0 for lk in links
    )
    assert _read(name, LIMITED).yours == 0.0


# invariant: the kinds' reading, no card's own counts
def test_mixed_sees_a_leave_link_on_the_pumps_own_unit():
    """Fault 1 of the review: a sacrifice cost on the pump's ability is a leave link
    whose unit the registry reads from its index (``fam.unit``), not from a ``unit``
    field; Body Dropper (a sacrifice cost on its pump: one unit, two
    families) is MIXED, its boost read alone as a quick reading; a plain pump sizes."""
    card = testkit.test_card("Body Dropper")
    link = next(lk for lk in bo.card_boost_links(card) if tr.one_turn(lk))
    assert "leave" in tr.other_families(card, frozenset({link.card}), link.unit)
    assert ab.ability_word(link, card) == ab.MIXED
    assert _read("Body Dropper", LIMITED).status == "quick pass"
    assert _read("Knight of Dusk's Shadow", LIMITED).yours > 0.0


# invariant: the kinds' reading, no card's own counts
def test_an_ability_that_sets_base_power_is_an_animation():
    """Fault 2 of the review: "has base power 4 and gains trample" (Turtle-Duck) and
    "has base power and toughness 5/3, gains trample" (Werewolf Pack Leader) set a
    value (CR 613.4b), so the unit is an animation the run left out, whatever the
    keyword it also grants; a plain keyword grant (Narnam Cobra) still sizes."""
    for name in ("Turtle-Duck", "Werewolf Pack Leader"):
        card = testkit.test_card(name)
        links = [lk for lk in bo.card_boost_links(card) if tr.one_turn(lk)]
        assert links
        assert all(lk.sets_base for lk in links)
    cobra = testkit.test_card("Narnam Cobra")
    assert not any(lk.sets_base for lk in bo.card_boost_links(cobra))
    assert _read("Narnam Cobra", LIMITED).yours == pytest.approx(
        0.083472,
        rel=0.005,  # the step on the same creature, 2026-12-25
    )  # own-turns


# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize(
    ("name", "hand", "mana"),
    [
        (
            "Blazing Rootwalla",
            0.1257,
            0.277,
        ),  # the step on the same creature, 2026-12-25
        (
            "Snarling Wolf",
            0.307437,  # the step on the same creature, 2026-12-25
            0.612198,
        ),  # trigger-rates-2  ; from the code  ; from the code
    ],
)
def test_activate_only_once_each_turn_reads_one_use_a_turn(name, hand, mana):
    """Fault 3 of the review (``review-boost-b5/hand_once.txt``, worked by hand to
    4 decimals: Rootwalla 0 and mana 0.2794, Snarling Wolf 0.2967 and mana 0.6162):
    "Activate only once each turn" (a restriction on the ability's use, CR 602.5b) is
    one use a use-turn, k = 1, never the row's stacked k shares (as built before:
    0.1277 / 0.4332, mana 0.4127 / 0.9482); a 1/1's +2/+0 is two points of power for
    half a round at one use, and its mana the review's hand value (0.2794)."""
    card = testkit.test_card(name)
    links = [lk for lk in bo.card_boost_links(card) if tr.one_turn(lk)]
    assert links
    assert all(lk.once_a_turn for lk in links)
    got = _read(name, LIMITED)
    assert got.yours == pytest.approx(hand, abs=0.0005)
    assert got.asked == pytest.approx(mana, abs=0.0005)
    assert not any(
        lk.once_a_turn for lk in bo.card_boost_links(testkit.test_card("Narnam Cobra"))
    )


# ── must not ───────────────────────────────────────────────────────────────────────
# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize(
    ("own", "opp", "held", "share"),
    [(1.0, 0.0, "turn", 0.5), (1.0, 1.0, "turn", 1.0), (1.0, 1.0, "next turn", 1.0)],
)
def test_a_use_every_turn_never_reads_more_than_the_lasting_boost(
    monkeypatch, own, opp, held, share
):
    """G223.1: a pump used on every own turn reads half its lasting reading (the
    anthem's, slice B2, over the same turns out); on every turn of both players, all
    of it; "until your next turn" is capped at all of it."""
    card = testkit.test_card("Purphoros, God of the Forge")
    (link,) = [lk for lk in bo.card_boost_links(card) if ab.ability_link(lk, card)]
    data = ab.ability_boost_rates()
    rows = dict(data["rows"])
    every = {"rate": 0.0, "use_turns": 1, "rounds": 1, "k_pooled": False}
    one = {"k": {"1": 1.0, "2": 0.0, "3": 0.0, "4+": 0.0}, "mean_k_4plus": None}
    rows["A3|3|instant"] = {
        **rows["A3|3|instant"],
        "own": {**every, **one, "rate": own},
        "opp": {**every, **one, "rate": opp},
    }
    none = {"per_arrival": 0.0}
    arrival = {
        row: {**cell, "able": {**cell["able"], **none}} if "able" in cell else cell
        for row, cell in data["arrival"].items()
    }
    pools = {
        name: {cls: {**cell, **none} for cls, cell in pool.items()}
        for name, pool in data["arrival_pools"].items()
    }
    monkeypatch.setattr(
        ab,
        "ability_boost_rates",
        lambda: {**data, "rows": rows, "arrival": arrival, "arrival_pools": pools},
    )
    monkeypatch.setattr(
        ab, "card_boost_links", lambda _card: (replace(link, held=held),)
    )
    got = ab.ability_boosts(card, LIMITED).yours
    out = im.turn_weights(im.printed_value(card), LIMITED, im.stays_as(card))
    lasting = bi._anthem(replace(link, held=bo.STATIC), card, LIMITED, out)
    assert got == pytest.approx(share * lasting, rel=1e-9)


# invariant: a spell's one-turn link keeps the trick number (slice B4)
def test_a_spells_one_turn_link_keeps_the_trick_number():
    card = testkit.test_card("Giant Growth")
    (link,) = [lk for lk in bo.card_boost_links(card) if tr.one_turn(lk)]
    assert not ab.ability_link(link, card)
    assert BOOST.value(card, link, None, LIMITED, lambda _s: None) == pytest.approx(
        0.6624247470305803
    )


def test_the_code_holds_no_input_number_of_its_own():
    """Every figure comes from ``data/ability_boost_rates.json``, the boost number's
    inputs or the board: the module's only numeric literals are 0 and 1."""
    tree = ast.parse(inspect.getsource(ab))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


# ── the arrival uses split by class (trigger-rates-2; G547, G549, G567) ────────────
def _one_turn(name: str) -> tuple[dict, bo.BoostLink]:
    card = testkit.test_card(name)
    link = next(lk for lk in bo.card_boost_links(card) if lk.held in bo.ONE_TURN)
    return card, link


@pytest.mark.parametrize(
    ("name", "row", "cls", "per_arrival", "thin"),
    [
        # a plain "whenever you attack" and exalted: the plain attack pool
        ("Battlesong Berserker", "T2.one", "able", 0.625124, True),
        ("Noble Hierarch", "T2.one", "able", 0.625124, True),
        # an attacker narrowed by a state: its own pool, never the plain one
        ("Item Shopkeep", "K.trig", "able", 0.266094, True),
        ("Reyav, Master Smith", "K.trig", "able", 0.266094, True),
        # a pump of another creature with no {T}: a thin cell reads the activated pool
        ("Zookeeper Mechan", "A2", "able", 0.049217, True),
        # its own body, which cannot attack as it comes: idle
        ("Knight of Dusk's Shadow", "A1", "idle", 0.00374, False),
        ("Debris Field Crusher", "A1", "idle", 0.00374, False),
    ],
)
def test_the_arrival_cell_a_unit_reads(name, row, cls, per_arrival, thin):
    card, link = _one_turn(name)
    cell, marked, got = ab._arrival_cell(link, card, link, (link,), row)
    assert got == cls
    assert marked is thin
    assert _between(cell["per_arrival"], per_arrival)


def test_a_use_that_waits_out_sickness_reads_no_arrival_cell():
    """Goblin Motivator's {T}: no use on the turn it comes (CR 302.6)."""
    card, link = _one_turn("Goblin Motivator")
    assert ab.arrival_class_of(link, card, link, (link,)) == ab.WAITS
    assert ab._arrival_cell(link, card, link, (link,), "A2") is None


def test_the_classes_add_up_to_each_pinned_row():
    """The plan's A1: able, idle, waits and step together are the row, as integers."""
    for name, row in ab.ability_boost_rates()["arrival"].items():
        parts = [row[c] for c in ("able", "idle") if c in row]
        parts += row["info"].values()
        for field in ("arrivals", "use_turns"):
            assert sum(p[field] for p in parts) == row[field], (name, field)


def test_the_two_attack_pools_are_apart():
    pools = ab.ability_boost_rates()["arrival_pools"]
    plain, narrowed = pools["attack"]["able"], pools["attack_narrowed"]["able"]
    assert (plain["use_turns"], plain["arrivals"]) == (106835, 170902)
    assert (narrowed["use_turns"], narrowed["arrivals"]) == (7899, 29685)


# invariant: the kinds' reading, no card's own counts
@pytest.mark.parametrize(
    ("name", "board", "points"),
    [
        (
            "Battlesong Berserker",
            LIMITED,
            0.448224,
        ),  # from the code  ; the step on the same creature, 2026-12-25
        (
            "Battlesong Berserker",
            BRAWL,
            0.341388,
        ),  # the step on the same creature, 2026-12-25
        (
            "Noble Hierarch",
            LIMITED,
            0.261578,
        ),  # reads-cond-2  ; the step on the same creature, 2026-12-25
        (
            "Noble Hierarch",
            BRAWL,
            0.219656,
        ),  # reads-cond-2  ; the step on the same creature, 2026-12-25
        (
            "Rafiq of the Many",
            LIMITED,
            0.688632,
        ),  # reads-cond-2  ; from the code  ; the step on the same creature, 2026-12-25
        (
            "Rafiq of the Many",
            BRAWL,
            0.516576,
        ),  # reads-cond-2  ; the step on the same creature, 2026-12-25
    ],
)
def test_an_attack_trigger_reads_its_pools_arrival_uses(name, board, points):
    """The figure the code gives; with the row's old pooled cell read in its place it
    gives the base figure (``impact/trigger-rates-2/lin.py``): a change of the arrival
    rate alone."""
    assert _between(sum(p.value for p in _read(name, board).parts), points)


# invariant: the kinds' reading, no card's own counts
def test_an_idle_unit_keeps_its_mana_and_says_so():
    part = _sized("Knight of Dusk's Shadow", LIMITED)
    assert ab.ARRIVAL_IDLE in part.marks


# ── a trigger with a price (G547) ──────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "price"),
    [
        ("Inti, Seneschal of the Sun", "card"),
        ("Moku, Meandering Drummer", "mana"),
        ("Valentin, Dean of the Vein", "mana"),
        ("Kitt Kanto, Mayhem Diva", "tap"),
        ("Riddle Gate Gargoyle", "energy"),
        ("Battlesong Berserker", ""),
    ],
)
def test_a_link_carries_the_price_its_trigger_asks(name, price):
    assert _one_turn(name)[1].price == price


# invariant: the kinds' reading, no card's own counts; Moku left it, whose one payment
# buys two kinds of effect
@pytest.mark.parametrize(
    "name",
    [
        "Valentin, Dean of the Vein",
        "Kitt Kanto, Mayhem Diva",
    ],
)
def test_a_price_nobody_counted_reads_nothing(name):
    parts = _read(name, LIMITED).parts
    assert [(p.value, p.word) for p in parts] == [(0.0, ab.PRICE_WORD)]


# invariant: the kinds' reading, no card's own counts
def test_a_discard_price_is_paid_on_the_counted_share(monkeypatch):
    paid = _sized("Inti, Seneschal of the Sun", LIMITED)
    assert ab.PRICE_PAID in paid.marks
    data = ab.ability_boost_rates()
    share = data["price_paid"]["card"]["share"]
    assert _between(share, 0.8165)
    every = {"card": {**data["price_paid"]["card"], "share": 1.0}}
    monkeypatch.setattr(
        ab, "ability_boost_rates", lambda: {**data, "price_paid": every}
    )
    assert _between(
        _sized("Inti, Seneschal of the Sun", LIMITED).value * share, paid.value
    )


# invariant: the kinds' reading, no card's own counts
def test_a_class_level_is_not_there_as_the_class_comes():
    # Hunter's Talent enters at level 1 (CR 717.2a): its attack trigger has no use on
    # the turn it comes; by hand 0.510 / 0.369, the rounds out alone, at .7: the counted
    # share of them that stand at level 2 is .79 / .76 (wave1-mends)
    from mtg_utils._analysis.links.impact import BRAWL, LIMITED
    from mtg_utils.testkit import test_card

    card = test_card("Hunter's Talent")
    for board, want in (
        (LIMITED, 0.3865),
        (BRAWL, 0.2766),  # the step on the same creature, 2026-12-25
    ):  # the step on the same creature, 2026-12-25
        got = sum(p.value for p in ab.ability_boosts(card, board).parts)
        assert got == pytest.approx(want, rel=0.01)


def test_the_counted_share_is_an_attack_triggers_alone():
    # Inti discards as they attack, Furyblade Vampire at a step (G547 names Inti alone)
    for name, word in (
        ("Inti, Seneschal of the Sun", ""),
        ("Furyblade Vampire", ab.PRICE_WORD),
    ):
        card = testkit.test_card(name)
        links = [lk for lk in bo.card_boost_links(card) if ab.ability_link(lk, card)]
        assert links
        assert {ab.price_word(lk) for lk in links if lk.price} == {word}
