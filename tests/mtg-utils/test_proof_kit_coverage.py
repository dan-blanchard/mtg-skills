"""The coverage rows and their classification (``proof-kit coverage``, ADR-0072).

The rows are the coverage worker's (``_proof_kit/workers/coverage.py``), built here on
real cards from the testkit's snapshot, the same per-card function the worker runs over
the whole pool; the classification and the query are the kit's pure functions
(``_proof_kit/coverage.py``).
"""

from __future__ import annotations

import gzip
import importlib.util
import json
import sys
from functools import cache
from pathlib import Path

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import enters, families
from mtg_utils._proof_kit import coverage as cv
from mtg_utils._proof_kit import dump as kit_dump


@cache
def _worker():
    """The coverage worker as a module (its guard runs only as a script)."""
    path = kit_dump.HERE / "workers" / "coverage.py"
    spec = importlib.util.spec_from_file_location("proof_kit_coverage_worker", path)
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _row(name: str) -> dict:
    return _worker().card_row(testkit.test_card(name))


def _abilities(name: str, rules: cv.Rules = cv.Rules()) -> list[cv.Ability]:  # noqa: B008
    return cv.classify(_row(name), rules)


def _kw_rows(ab: list[cv.Ability]) -> list[cv.Ability]:
    """The keyword rows (the body's own row apart)."""
    return [a for a in ab if a.unit == -1 and a.keyword != ac.BODY]


def _subs(name: str, rules: cv.Rules = cv.Rules()) -> list[str]:  # noqa: B008
    return sorted(a.sub for a in _abilities(name, rules))


# ── the rows ─────────────────────────────────────────────────────────────────────
def test_a_unit_row_carries_its_own_links_and_their_numbers():
    row = _row("Llanowar Elves")
    (unit,) = row["units"]
    assert unit["face"] == "Llanowar Elves"
    assert (unit["origin"], unit["effects"], unit["costs"]) == (
        "ability",
        ["Mana"],
        ["Tap"],
    )
    (link,) = unit["links"]
    assert link["family"] == "mana"
    assert link["role"] == "effect"
    assert link["state"] == "sized"
    assert link["value"] > 0


def test_a_family_with_no_number_says_so():
    """A family with links and no number reads "no number": the registry's own
    row with no ``counted`` (the enters family has a number since slice A1)."""
    w = families  # the registry's module (it moved out of the worker)
    fam = w.Family(
        "enters-bare", built=lambda card, _side: enters.card_enter_links(card)
    )
    pairs = w.link_rows(fam, testkit.test_card("Glen Elendra Archmage"))
    assert pairs
    assert {row["state"] for _link, row in pairs} == {"no number"}
    assert all(row["value"] is None for _link, row in pairs)


def test_an_enter_link_the_quick_pass_reads_is_sized_at_quick_pass():
    """Persist's return (the card returning itself) is read by the quick pass's
    row Q4.2 (batch Q4): sized, its input quick pass (counted apart)."""
    row = _row("Glen Elendra Archmage")
    enters = [lk for u in row["units"] for lk in u["links"] if lk["family"] == "enters"]
    assert enters
    assert {(lk["state"], lk["input"]) for lk in enters} == {("sized", "quick pass")}
    assert all(lk["value"] > 0 for lk in enters)


def test_a_one_shot_reanimation_is_sized_on_brawl():
    """Reanimate's put (slice A1): sized on the census's Brawl board at its
    presence (points), its input stated (the kind mix limited's, read low)."""
    row = _row("Reanimate")
    (link,) = [
        lk for u in row["units"] for lk in u["links"] if lk["family"] == "enters"
    ]
    assert link["state"] == "sized"
    assert (
        6.01 < link["value"] < 6.09
    )  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
    assert link["input"] == "stated"
    # each input with its own status, the worst first (the review's point 2)
    assert link["inputs"] == (
        "stated: the delivered share (0.95, the owner's G6); the kind mix measured"
        " on limited, stated, read low, elsewhere; the supply measured on limited,"
        " carried elsewhere; each arrival's worth carried"
    )


def test_a_noncreature_put_reads_the_quick_pass():
    """Argivian Restoration's put (an artifact card): no measured supply of its
    type; the quick pass's row Q4.8 reads the noncreature cards' own mean, so it
    is sized at quick pass, counted apart."""
    row = _row("Argivian Restoration")
    (link,) = [
        lk for u in row["units"] for lk in u["links"] if lk["family"] == "enters"
    ]
    assert link["state"] == "sized"
    assert link["value"] > 0
    assert link["input"] == "quick pass"


# invariant: a counter whose target's kind no file counts keeps its word
def test_a_counter_link_reads_0_with_its_word():
    """The counter number (slice C1) counts every counter link; "{U}, Sacrifice
    this creature: Counter target spell that targets an artifact or creature you
    control." is held in play, its target's kind counted by no file (row S2.2 reads
    the kinds one is): unsized with its word (a 0 is never covered)."""
    row = _row("Fugitive Droid")
    counter = [
        lk for u in row["units"] for lk in u["links"] if lk["family"] == "countering"
    ]
    assert counter
    assert {(lk["state"], lk["value"]) for lk in counter} == {("unsized", 0)}
    assert {lk["why"] for lk in counter} == {
        "unsized: a counter used after its permanent's cast (C3)"
    }


def test_the_registry_is_one_row_a_family():
    """The registry is the neutral module's (``_analysis.links.families``), the one
    the worker's ``card_row`` reads."""
    w = families
    assert _worker().card_row is families.card_row
    names = [f.name for f in w.FAMILIES]
    assert names == [
        "leave", "draw", "mana", "body", "life", "countering", "enters", "cost", "boost",
        "graveyard", "protection", "taps", "token body", "made body", "mill", "locks",
        "taken",
        "effect_events",
    ]  # fmt: skip
    assert len(set(names)) == len(names)
    # a new family is one row: its link function alone gives "no number" links
    fam = w.Family(
        "enters-again", built=lambda card, _side: enters.card_enter_links(card)
    )
    pairs = w.link_rows(fam, testkit.test_card("Glen Elendra Archmage"))
    assert pairs
    assert {row["state"] for _link, row in pairs} == {"no number"}


# ── the classification ──────────────────────────────────────────────────────────
def test_a_card_whose_every_ability_has_a_number_is_covered():
    ab = _abilities("Llanowar Elves")
    assert [(a.cls, a.families) for a in ab] == [(cv.A, "mana"), (cv.A, ac.PRESENCE)]
    assert cv.card_class(ab) == "covered"


def test_a_parked_clause_is_counted_wherever_it_sits():
    """Academy Loremaster's draw link and a parked clause share one unit: the unit is
    A, the parser's share still counts the clause (the check's pattern 2), and the
    clause keeps the card from counting as fully covered."""
    ab = _abilities("Academy Loremaster")
    assert any(a.cls == cv.A and a.parked for a in ab)
    assert cv.card_class(ab) == "partly"
    cen = cv.Census(
        {"x": ab}, {"x": cv.card_class(ab)}, {"x": cv.PoolCard(1.0, land=False)}
    )
    assert cv.parser_share(cen)[0].startswith("parked clause wherever it sits: 1 cards")


def test_a_link_covers_only_the_unit_it_was_built_from():
    """Fiery Temper's damage link is its spell's; the madness cast trigger is covered
    by the cost link built from it (row B2.2), never by a link elsewhere."""
    ab = _abilities("Fiery Temper")
    by_unit = {a.unit: a for a in ab}
    assert by_unit[0].cls == cv.A
    assert (by_unit[1].cls, by_unit[1].input) == (cv.A, "quick pass")
    assert by_unit[0].input != "quick pass"
    assert cv.card_class(ab) == "covered"


# invariant: a payment alone never covers its ability
def test_a_payment_link_is_no_reading_of_the_effect():
    """Fugitive Droid's leave link is its cost (sacrifice it): class A needs a
    link reading the ability's own effect (the check's pattern 1). The census's rules
    took any link on the unit."""
    ours = {a.unit: a for a in _abilities("Fugitive Droid")}
    theirs = {a.unit: a for a in _abilities("Fugitive Droid", cv.Rules.census())}
    # its countering link, counted 0 with its word in slice C1
    assert ours[0].cls == cv.Z
    assert theirs[0].cls == cv.A


def test_a_wait_on_the_card_itself_is_no_payoff_wait():
    """Persist's return is the card's own effect, not a plan wait (the check's
    pattern 4)."""
    census = {a.unit: a for a in _abilities("Glen Elendra Archmage", cv.Rules.census())}
    assert census[1].sub == "B2 wait"
    ours = {a.unit: a for a in _abilities("Glen Elendra Archmage")}
    # its enters link, read by the quick pass since batch Q4 (row Q4.2): its own
    # effect, counted apart at its input
    assert (ours[1].cls, ours[1].input) == (cv.A, "quick pass")


def test_a_keyword_its_own_unit_carries_is_counted_once():
    """Persist's unit (phase's "CR 702.79a") carries the keyword: no keyword row."""
    ab = _abilities("Glen Elendra Archmage")
    assert [a.keyword or a.group for a in _kw_rows(ab)] == ["Flying"]
    # changeling: the static phase built for it is the one ability
    assert (
        _subs("Changeling Outcast").count("U3 changeling: needs a plan-value reading")
        == 1
    )
    # kicker: its cost line is the one ability
    assert _subs("Aether Figment").count("N2 kicker or additional-cost line") == 1


def test_a_keyword_phase_lists_twice_is_one_ability():
    row = _row("Akroma, Angel of Fury")
    assert any(k["dup"] for k in row["keywords"])
    # one row a keyword: a covered row names it in ``keyword`` (its group is "A"),
    # an unread one in its group ("keyword:<name>")
    names = [a.keyword or a.group for a in _kw_rows(cv.classify(row))]
    assert len(names) == len(set(names))


def test_cant_be_countered_is_counted_by_the_protection_number():
    """Slice p4-ward: "This spell can't be countered" (Toski's static) is the protection
    family's link and its number counts it (the countered share): the unit is class A
    with the protection family among its counting families."""
    ab = _abilities("Toski, Bearer of Secrets")
    assert not any(a.sub.startswith("U4") for a in ab)
    assert any(a.cls == cv.A and "protection" in a.families for a in ab)
    assert not any(a.cls == cv.Z for a in ab)


@pytest.mark.parametrize(
    ("name", "sub"),
    [("Changeling Outcast", "U3 changeling: needs a plan-value reading")],
)
def test_a_line_that_needs_a_reading_is_uncovered_in_a_class_of_its_own(name, sub):
    ab = _abilities(name)
    assert sub in [a.sub for a in ab]
    assert all(a.cls == cv.U for a in ab if a.sub == sub)
    assert cv.card_class(ab) != "covered"


@pytest.mark.parametrize(
    ("name", "sub"),
    [
        ("Toski, Bearer of Secrets", "N1 restriction on the card itself"),
        ("Aether Figment", "N2 kicker or additional-cost line"),
        ("Teferi's Protection", "N3 a spell's own exile line"),
        ("Fiery Temper", "N4 madness's discard replacement"),
        ("Pacifism", "N5 an Aura's Enchant line"),
        ("Cavern of Souls", "N6 as it enters, choose"),
    ],
)
def test_a_no_value_line(name, sub):
    """The owner's six (2026-12-15 and, the last two, 2026-12-16)."""
    assert sub in _subs(name)


def test_a_no_value_line_leaves_the_card_covered():
    """Wall of Omens: its draw is numbered, its defender on the no-value list."""
    assert cv.card_class(_abilities("Wall of Omens")) == "covered"


def test_evasion_is_no_restriction_on_the_card():
    """ "Can't be blocked" is evasion (the check's pattern 5), whatever its words."""
    subs = _subs("Changeling Outcast")
    assert "N1 restriction on the card itself" in subs  # can't block
    assert "E a static no family reads" not in subs  # read by the body (B5b.1)
    assert subs.count("A") == 2  # the body and "can't be blocked"


def test_flash_and_enters_tapped_are_no_longer_no_value():
    """The owner: timing permissions and "enters tapped" need numbers (2026-12-15)."""
    row = {
        "name": "t",
        "trees": 1,
        "units": [],
        "keywords": [{"face": "t", "keyword": "Flash", "dup": False, "links": []}],
    }
    assert [a.cls for a in cv.classify(row)] == [cv.E]
    assert [a.cls for a in cv.classify(row, cv.Rules.census())] == [cv.N]


# ── the query ────────────────────────────────────────────────────────────────────
def _synthetic_unit(face: str, i: int, links: list[dict], **kw) -> dict:
    base = {
        "face": face, "tree": 0, "unit": i, "is_face": True, "origin": "ability",
        "kind": "Spell", "event": "", "mode": "", "repl_event": "", "ability": "",
        "zone": "", "effects": ["Draw"], "statics": [], "costs": [], "deep": ["Draw"],
        "affected": "", "moves": [], "cr": "", "built": False, "parked": [],
        "conditions": 0, "waits": [], "links": links,
    }  # fmt: skip
    return {**base, **kw}


def _link(family: str, value: float | None, role: str = "effect") -> dict:
    state = "no number" if value is None else ("sized" if value else "unsized")
    return {
        "family": family, "side": None, "verb": "Draw", "role": role, "value": value,
        "state": state, "why": "" if value else "0", "once": "", "input": "",
    }  # fmt: skip


def _card(name: str, *units: dict, land: bool = False) -> dict:
    return {
        "name": name, "land": land, "trees": 1, "units": list(units), "keywords": [],
        "unplaced": [], "conditions_unplaced": 0, "errors": {},
    }  # fmt: skip


def _rows() -> dict[str, dict]:
    return {
        "covered": _card(
            "covered", _synthetic_unit("covered", 0, [_link("draw", 1.0)])
        ),
        "partly": _card(
            "partly",
            _synthetic_unit("partly", 0, [_link("draw", 1.0)]),
            _synthetic_unit("partly", 1, [], effects=["Pump"], deep=["Pump"]),
        ),
        "unread": _card(
            "unread", _synthetic_unit("unread", 0, [], effects=["Pump"], deep=["Pump"])
        ),
        "land": _card(
            "land", _synthetic_unit("land", 0, [_link("mana", 1.0)]), land=True
        ),
    }


def test_the_headline_weighs_the_pool():
    pool = {
        "covered": cv.PoolCard(0.5, land=False),
        "partly": cv.PoolCard(0.3, land=False),
        "unread": cv.PoolCard(0.2, land=False),
        "land": cv.PoolCard(1.0, land=True),
    }
    lines = "\n".join(cv.report(_rows(), pool))
    assert (
        "| nonland, cards (3) | 33.3% (1) | 0.0% (0) | 33.3% (1) | 33.3% (1) | 0.0% (0) |"
        in lines
    )
    assert "| nonland, play-weighted | 50.0% | 0.0% | 30.0% | 20.0% | 0.0% |" in lines
    assert "| lands, cards (1) | 100.0% (1)" in lines
    # the work list: Pump keeps both cards from covered, each alone
    assert "| 1 | effect:Pump | 2 | 2 | 0.500 | 2 (0.500) |" in lines


def test_with_no_pool_it_reports_the_whole_bulk():
    lines = "\n".join(cv.report(_rows(), None))
    assert "the whole bulk" in lines
    assert "| nonland, cards (3) |" in lines


def test_a_diff_names_the_cards_that_changed_class():
    rows = _rows()
    pool = cv.whole_bulk(rows)
    later = json.loads(json.dumps(rows))
    later["unread"]["units"][0]["links"] = [_link("draw", 2.0)]
    lines = "\n".join(cv.diff(cv.Census.of(rows, pool), cv.Census.of(later, pool)))
    assert "| unread | covered | 1 |" in lines


def test_a_stated_number_is_counted_apart():
    rows = {
        "c": _card(
            "c", _synthetic_unit("c", 0, [{**_link("draw", 1.0), "input": "stated"}])
        )
    }
    pool = cv.whole_bulk(rows)
    lines = "\n".join(cv.headline(cv.Census.of(rows, pool)))
    assert "- nonland: measured 0 (0.0%), carried 0 (0.0%), stated 1 (100.0%)" in lines


def test_the_attribution_splits_corrections_from_families():
    rows = _rows()
    # a countering link alone: no number, so the corrected reading leaves it L
    rows["partly"]["units"][1]["links"] = [_link("countering", None)]
    out = "\n".join(cv.attribute(rows, cv.whole_bulk(rows), {"covered": "covered"}))
    assert "### (a) the check's corrections" in out
    assert "### (b) the families landed since" in out


@pytest.mark.parametrize("suffix", [".jsonl", ".csv"])
def test_the_pool_is_read_from_jsonl_or_csv(tmp_path, suffix):
    p = tmp_path / f"pool{suffix}"
    if suffix == ".jsonl":
        p.write_text(
            json.dumps(
                {
                    "name": "x",
                    "play_weight": 0.25,
                    "is_land": False,
                    "card_class": "covered (C only)",
                }
            )
            + "\n"
        )
    else:
        p.write_text(
            "name,play_weight,is_land,card_class\nx,0.25,false,covered (C only)\n"
        )
    pool, old = cv.read_pool(p)
    assert pool == {"x": cv.PoolCard(0.25, land=False)}
    assert old == {"x": "covered (counted elsewhere only)"}


def test_rows_are_read_from_a_dump(tmp_path):
    with gzip.open(tmp_path / cv.ROWS, "wt") as fh:
        fh.write(json.dumps(_rows()["covered"]) + "\n")
    assert list(cv.read_rows(tmp_path)) == ["covered"]
    with pytest.raises(FileNotFoundError, match="coverage-rows"):
        cv.read_rows(tmp_path / "nothing")


def test_the_keyword_sections_name_every_keyword_once():
    names = [cv.norm(v) for v in ac.KEYWORD_SECTIONS.values()]
    assert len(names) == len(set(names))
    assert ac.KEYWORD_SECTIONS[ac.section("702.79a")] == "Persist"


def test_a_link_reading_a_keyword_covers_its_row():
    """Cyclonic Rift's overload (CR 702.96a: the spell with "each" for "target") is a
    way to cast it: the keyword is counted by the spell's lines on those casts."""
    ab = _abilities("Cyclonic Rift")
    assert [a.key for a in ab if a.unit == -1] == ["N2e"]
    assert cv.card_class(ab) == "covered"


def test_a_keyword_whose_unit_is_its_one_instruction_is_counted_once():
    """Amphin Mutineer's encore: its unit's one instruction is the keyword, and the
    keyword's links go to that unit."""
    ab = _abilities("Amphin Mutineer")
    assert not _kw_rows(ab)
    # its links (encore's own sacrifice of the tokens it made) are on that unit
    assert {a.unit: a for a in ab}[0].cls in (cv.A, cv.Z)


def test_four_printed_cascades_are_one_ability():
    assert [a.group for a in _kw_rows(_abilities("Apex Devastator"))].count("A") == 1


def test_an_additional_cost_link_reads_no_effect():
    """Natural Order's sacrifice is its additional cost: no reading of its search;
    the search itself is read by the quick pass (row Q4.1), so its ability is
    counted by the enters link alone, at quick pass."""
    ours = {a.unit: a for a in _abilities("Natural Order")}
    theirs = {a.unit: a for a in _abilities("Natural Order", cv.Rules.census())}
    assert (ours[0].cls, ours[0].families, ours[0].input) == (
        cv.A,
        "enters",
        "quick pass",
    )
    assert theirs[0].cls == cv.A


def test_a_spell_sets_no_restriction_on_itself():
    """An instant's "can't attack" static is a rule it sets for the game."""
    assert not [a for a in _abilities("Illusionist's Gambit") if a.cls == cv.N]


def test_a_pending_family_is_its_own_line_with_what_its_number_would_cover():
    rows = _rows()
    rows["unread"]["units"][0]["links"] = [_link("countering", None)]
    pool = cv.whole_bulk(rows)
    lines = "\n".join(cv.pending(cv.Census.of(rows, pool)))
    assert "nonland, countering: has facts, no number yet: 1 cards" in lines
    assert "1 of them (33.3%) fully covered once it has a number" in lines


def test_the_summary_is_one_screen_with_what_changed():
    rows = _rows()
    later = json.loads(json.dumps(rows))
    later["unread"]["units"][0]["links"] = [_link("draw", 2.0)]
    out = "\n".join(cv.summary(later, None, rows))
    assert "## Coverage" in out
    assert "## The work list's top ten" in out
    assert "- nonland: 1 cards changed class (33.33% of play weight); covered +1" in out
    assert "| unread | covered | 1 |" in out  # the from-to table with its top cards


def test_a_land_lost_to_the_owner_s_enters_tapped_decision_is_named():
    """Hallowed Fountain: the census's rules put its "enters tapped" on the no-value
    list; the owner took it off."""
    row = _row("Hallowed Fountain")
    # the census's row: its replacement had no link yet (the tapped entry's
    # link came with ADR-0070's amendment "the price of a land entering tapped")
    for unit in row["units"]:
        if unit["origin"] == "replacement":
            unit["links"] = []
    rows = {"Hallowed Fountain": row}
    pool = {"Hallowed Fountain": cv.PoolCard(1.0, land=True)}
    legacy = cv.Census.of(rows, pool, cv.Rules.census())
    now = cv.Census.of(rows, pool)
    out = "\n".join(cv.lands_lost(legacy, now))
    assert "enters tapped and its kin" in out
    assert "Hallowed Fountain" in out


# invariant: the blink slice moved Cloudshift's blink into a number (now covered)
def test_a_link_its_number_does_not_count_is_no_coverage():
    """Stick Together's sacrifice ("each player chooses a party ... then sacrifices
    the rest") has a link the removal number does not count: the ability is Z,
    uncovered, never A."""
    ab = _abilities("Stick Together")
    assert [a.cls for a in ab] == [cv.Z]
    assert cv.card_class(ab) == "unread"
    assert [a.cls for a in _abilities("Stick Together", cv.Rules.census())] == [cv.A]


def test_a_blink_of_your_own_is_counted_by_the_count_of_blinks():
    """Cloudshift's blink of your own creature, once "not counted", is sized by the
    count of blinks (ADR-0070, "the count of blinks"): the ability is A."""
    ab = _abilities("Cloudshift")
    assert [a.cls for a in ab] == [cv.A]


def test_a_tap_of_an_opposing_creature_is_counted_by_the_count_of_taps():
    """Gideon's Lawkeeper's "{W}, {T}: Tap target creature", read by no number
    before, is sized by the count of taps (ADR-0070, "the count of taps"): the
    ability is A, in the taps family."""
    (tap,) = [a for a in _abilities("Gideon's Lawkeeper") if a.unit == 0]
    assert (tap.cls, tap.families) == (cv.A, "taps")


def test_a_mill_is_counted_by_the_count_of_mills():
    """Millstone's "{2}, {T}: Target player mills two cards", read by no number
    before, is sized by the count of mills (ADR-0070, "the mill events"): the
    ability is A, in the mill family."""
    (mill,) = [a for a in _abilities("Millstone") if a.unit == 0]
    assert (mill.cls, mill.families) == (cv.A, "mill")


def test_a_land_s_own_mana_is_the_land_drop_its_own_class():
    """Hallowed Fountain's mana reads 0 by the mana number's definition (mana beyond
    the land drop): class G, told by the mana link's own facts, never A."""
    ab = _abilities("Hallowed Fountain")
    assert {a.cls for a in ab if a.unit in (0, 1)} == {cv.G}
    row = _row("Hallowed Fountain")
    tap_units = [u for u in row["units"] if u["origin"] != "replacement"]
    assert {lk["why"] for u in tap_units for lk in u["links"]} == {ac.LAND_DROP}


def test_a_saga_s_lore_counter_is_its_type_s_rule():
    """CR 715.3a: the lore counter a Saga enters with is the Saga's intrinsic ability,
    class R; its chapters are the abilities."""
    ab = _abilities("Fable of the Mirror-Breaker // Reflection of Kiki-Jiki")
    assert [a.cls for a in ab].count(cv.R) == 1


def test_an_alternative_cost_no_keyword_names_is_a_row():
    """Force of Negation's pitch cost: a casting option, uncovered."""
    groups = [a.group for a in _abilities("Force of Negation")]
    assert "casting option: AlternativeCost" in groups


def test_a_keyword_phase_builds_unmarked_is_counted_once():
    """Agonasaur Rex's cycling unit names its keyword in its tags: no keyword row."""
    assert "keyword:Cycling" not in [a.group for a in _abilities("Agonasaur Rex")]


def test_an_ability_s_input_is_its_worst_link_s():
    """A covered ability resting on a measured and an unknown sized link is unknown;
    taking the best would count unknown as measured (the review's probe)."""
    links = [
        {**_link("draw", 1.0), "input": "measured"},
        {**_link("leave", 1.0), "input": ""},
    ]
    rows = {"c": _card("c", _synthetic_unit("c", 0, links))}
    (a,) = cv.classify(rows["c"])
    assert a.input == "unknown"
    assert cv.covered_input([a]) == "unknown"


def test_a_fetch_land_is_the_land_drop():
    """The coordinator's G185: a fetch land's land search, whose same use gives up a
    land (``lands_lost``), reads 0 by the mana number's definition: the land drop."""
    ab = _abilities("Misty Rainforest")
    assert [a.cls for a in ab] == [cv.G]
    assert cv.card_class(ab) == "covered (the land drop)"


def test_partner_with_is_counted_once():
    """Partner with's own trigger (a search for the named partner) carries the
    keyword: no keyword row beside it."""
    groups = [a.group for a in _abilities("Alisaie Leveilleur")]
    assert not [g for g in groups if g.lower().startswith("keyword:partner")]


# invariant: the example moved off Cloudshift, whose blink a number now counts
def test_the_uncounted_links_are_listed_by_family_and_word():
    """Stick Together's sacrifice: the removal number does not count it."""
    rows = {"Stick Together": _row("Stick Together")}
    pool = {"Stick Together": cv.PoolCard(1.0, land=False)}
    out = "\n".join(cv.uncounted(cv.Census.of(rows, pool)))
    assert "| leave: not counted | 1 | 100.00% | Stick Together |" in out


def test_the_land_drop_is_only_an_ability_whose_every_link_is_it():
    """Field of Ruin's second ability destroys a land and fetches: its land search is
    the land drop (the reviewer's verification, item 2); its destroy, "not counted"
    by the removal number, is sized by the count of noncreature removals (a nonbasic
    land an opponent controls), so the ability is covered by a number (A)."""
    ab = {a.unit: a for a in _abilities("Field of Ruin")}
    assert ab[0].cls == cv.G
    assert ab[1].cls == cv.A


def test_a_choice_with_a_nested_instruction_is_no_bare_choice():
    """N6 excuses a replacement typing nothing but the choice; one that also types a
    payment and a tap ("choose; you may pay 2 life, if you don't it enters tapped")
    is not excused."""
    bare = _synthetic_unit(
        "t", 0, [], origin="replacement", kind="replacement", effects=["Choose"],
        deep=["Choose", "Mandatory", "SelfRef"],
    )  # fmt: skip
    nested = {**bare, "deep": [*bare["deep"], "PayLife", "SetTapState", "Tap"]}
    assert [a.sub for a in cv.classify(_card("t", bare))] == ["N6 as it enters, choose"]
    assert [a.cls for a in cv.classify(_card("t", nested))] == [cv.E]


def test_a_creature_s_body_is_a_row_of_its_own():
    """A vanilla creature (Grizzly Bears) is one body row, covered by the body
    number; its input is the number's status (carried off limited)."""
    ab = _abilities("Grizzly Bears")
    assert [(a.cls, a.families, a.input) for a in ab] == [
        (cv.A, ac.PRESENCE, "carried")
    ]
    assert cv.card_class(ab) == "covered"


def test_the_body_reads_flying_and_reach():
    """Serra Angel's Flying row is read by the body's kind (slice 1)."""
    rows = {a.keyword: a for a in _abilities("Serra Angel") if a.unit == -1}
    assert rows["Flying"].cls == cv.A
    assert rows["Flying"].families == ac.PRESENCE
    assert {a.keyword: a for a in _abilities("Giant Spider")}["Reach"].cls == cv.A


def _kw(name: str) -> dict[str, cv.Ability]:
    return {a.keyword: a for a in _kw_rows(_abilities(name))}


def test_a_measured_keyword_is_covered_by_the_body_number():
    """Body slice 2: Colossal Dreadmaw's Trample row is priced by the body number
    (``body_presence.keyword_columns``), its input stated (a six-drop is out in
    trample's "no rate offered" bands 7-12, read at their cautious end); Serra
    Angel's Vigilance likewise; the card is covered."""
    trample = _kw("Colossal Dreadmaw")["Trample"]
    assert (trample.cls, trample.families, trample.input) == (
        cv.A,
        ac.PRESENCE,
        "stated",
    )
    assert _kw("Serra Angel")["Vigilance"].families == ac.PRESENCE
    assert cv.card_class(_abilities("Colossal Dreadmaw")) == "covered"


def test_printed_lifelink_is_the_body_number_s_and_a_granted_one_is_not():
    """The owner's "measured figure alone": Vampire Nighthawk's printed Lifelink row
    is the body number's (every lifelink band held, so its input is the body's own:
    carried off limited); Alabaster Mage, which grants lifelink with an activated
    ability and prints none, has no keyword row for it and its ability's row is no
    presence row (the life family keeps a granted lifelink)."""
    lifelink = _kw("Vampire Nighthawk")["Lifelink"]
    assert (lifelink.cls, lifelink.families, lifelink.input) == (
        cv.A,
        ac.PRESENCE,
        "carried",
    )
    mage = _abilities("Alabaster Mage")
    assert "Lifelink" not in {a.keyword for a in mage}
    assert all(a.families != ac.PRESENCE for a in mage if a.unit >= 0)


def test_defender_is_priced_by_the_body_number_not_a_no_value_line():
    """Body slice 2 reads defender's measured (negative) rent, so Wall of Omens'
    Defender row is the body number's (the coordinator's registry round), no longer
    the no-value list's "restriction on the card itself"."""
    defender = _kw("Wall of Omens")["Defender"]
    assert (defender.cls, defender.families) == (cv.A, ac.PRESENCE)


def test_haste_is_covered_by_its_arrival_turn_attack():
    """Body slice 4: Goblin Guide's printed Haste is priced by its arrival-turn
    attack (``body_presence.arrival_attack``); since body slice 4b its input is
    its measured arrival rates, carried on the Brawl board the query reads; the
    card is covered. A menace body's input is stated (its blocked share a rule
    over two measured rows: Broadside Bombardiers)."""
    haste = _kw("Goblin Guide")["Haste"]
    assert (haste.cls, haste.families, haste.input) == (cv.A, ac.PRESENCE, "carried")
    assert cv.card_class(_abilities("Goblin Guide")) == "covered"
    menace = _kw("Broadside Bombardiers")["Haste"]
    assert (menace.cls, menace.input) == (cv.A, "stated")


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Bonded Fetch", "defender: it can't attack (CR 702.3b)"),
        ("Cunning Sparkmage", "power 0"),
        (
            "Blackcleave Goblin",
            "infect: its damage to a player is poison counters, not life (CR 702.90b)",
        ),
    ],
)
def test_haste_priced_at_nothing_says_why(name, word):
    """A haste the attack prices at 0 by a rule, or leaves unread (infect's
    damage is no life point), is a Z row with the rule's word."""
    haste = _kw(name)["Haste"]
    assert haste.cls == cv.Z
    assert haste.reasons == (f"presence: haste: {word}",)


def test_a_keyword_on_an_unread_body_is_not_covered():
    """Ball Lightning sacrifices itself at the end step: a drawback body the
    number leaves unread, so its Trample row is Z with the body's reason word;
    its Haste row is covered by the arrival-turn attack, made before the
    sacrifice (the fix round's G190), and says so."""
    rows = _kw("Ball Lightning")
    assert rows["Trample"].cls == cv.Z
    assert rows["Trample"].reasons == ("presence: sacrifices itself",)
    haste = rows["Haste"]
    assert (haste.cls, haste.families, haste.input) == (cv.A, ac.PRESENCE, "carried")
    assert haste.sub == ac.ARRIVAL_ON_UNREAD_BODY


@pytest.mark.parametrize(
    ("name", "word"),
    [
        (
            "Changeling Berserker",
            "sacrifices itself as it enters unless a choice keeps it (champion): unread",
        ),
        ("Liberty Prime, Recharged", "sacrifices itself on its own attack: unread"),
    ],
)
def test_a_haste_whose_sacrifice_comes_first_says_why(name, word):
    """Body slice 4b: a body that sacrifices itself as it enters or on its own
    attack makes no priced attack; its Haste row is Z with that word."""
    haste = _kw(name)["Haste"]
    assert haste.cls == cv.Z
    assert haste.reasons == (f"presence: haste: {word}",)


def test_a_haste_on_a_body_that_attacks_under_a_condition_is_a_quick_reading():
    """Hazoret the Fervent "can't attack or block unless you have one or fewer cards in
    hand": row B1.5 reads the body, and its Haste's arrival attack, at the condition
    value."""
    haste = _kw("Hazoret the Fervent")["Haste"]
    assert (haste.cls, haste.input) == (cv.A, "quick pass")


def test_an_unread_body_is_a_link_no_number_counts():
    """Tarmogoyf's star size: the body number has no reading, Z with its reason word;
    Smuggler's Copter's body and crew are read, net of the creature that crews it."""
    goyf = [a for a in _abilities("Tarmogoyf") if a.keyword == ac.BODY]
    assert [a.cls for a in goyf] == [cv.Z]
    assert goyf[0].reasons[0].startswith("presence: ")
    copter = {a.keyword: a for a in _abilities("Smuggler's Copter")}
    for row in (copter[ac.BODY], copter["Crew"]):
        assert (row.cls, row.families, row.input) == (cv.A, "presence", "quick pass")


def _cost_links(name: str) -> list[dict]:
    row = _row(name)
    units = [lk for u in row["units"] for lk in u["links"]]
    keys = [lk for k in row["keywords"] for lk in k["links"]]
    return [lk for lk in units + keys if lk["family"] == "cost"]


def test_the_cost_number_sizes_a_reduction_and_names_its_input():
    # a colour reducer reads the measured stand-in, its saving per cast carried
    # from every spell's, counted in mana that had a use at made mana's share
    # (decision 114): stated
    (link,) = _cost_links("Ruby Medallion")
    assert link["state"] == "sized"
    assert link["value"] > 0
    assert link["input"] == "stated"
    assert [a.cls for a in _abilities("Ruby Medallion")] == [cv.A]
    # a creature type keeps the carried cast-trigger group: stated
    reducer = next(lk for lk in _cost_links("Goblin Warchief") if lk["value"])
    assert reducer["input"] == "stated"


def test_the_cost_number_sizes_a_tax_on_opponents():
    # "Spells your opponents cast cost {2} more": the opponents' measured casts
    # (Brawl, the query's board: carried), newly sized
    (link,) = _cost_links("God-Pharaoh's Statue")
    assert link["state"] == "sized"
    assert link["value"] > 0
    assert link["input"] == "carried"
    assert cv.A in {a.cls for a in _abilities("God-Pharaoh's Statue")}


@pytest.mark.parametrize(
    ("name", "word"),
    [
        (
            "Blasphemous Act",
            ("its own cost cut by a count: read as an earlier cast (links.ways)"),
        ),
        (
            "Frogmite",
            ("its own cost cut by a count: read as an earlier cast (links.ways)"),
        ),
        (
            "Aura of Silence",
            "unsized: the opponents' casts of this kind are unmeasured",
        ),
    ],
)
def test_a_cost_link_its_number_leaves_at_zero_gives_its_word(name, word):
    # a card's own discount is its arrival (read by links.cast_turn or
    # commander_cost, or unpriced), no mana its number counts; a tax on
    # opponents of two kinds at once has no measured kind: each a Z with its word
    links = _cost_links(name)
    assert [(lk["state"], lk["why"]) for lk in links] == [("unsized", word)]
    reasons = {r for a in _abilities(name) for r in a.reasons}
    # since the quick pass's Q0 a zero answer is counted (A-zero) and the curve
    # cap's word is on the no-value list (N8): neither is a reason
    counted = word in ac.ZERO_ANSWERS or word in ac.NO_VALUE_LINKS
    assert (f"cost: {word}" in reasons) is not counted


# ── a land's tapped entry (ADR-0070's amendment "the price of a land entering
# tapped") ───────────────────────────────────────────────────────────────────────
def _repl(name: str) -> dict:
    (unit,) = [u for u in _row(name)["units"] if u["origin"] == "replacement"]
    return unit


def test_a_lands_tapped_entry_is_a_number_of_its_replacement():
    """The replacement that taps the land as it enters carries a sized mana link
    (its price, negative, read as its size), its input carried (as played, own
    turn 1 reads the measured turn-1 cell, carried:
    ``mana_impact.tapped_entry_status``); the
    land's {T} ability stays the land drop, so the card is covered resting on
    the land drop."""
    (link,) = _repl("Azorius Guildgate")["links"]
    assert (link["family"], link["verb"], link["state"]) == (
        "mana",
        "SetTapState",
        "sized",
    )
    assert link["value"] > 0
    assert link["input"] == "carried"
    classes = sorted(a.cls for a in _abilities("Azorius Guildgate"))
    assert classes == [cv.A, cv.G]
    assert cv.card_class(_abilities("Azorius Guildgate")) == "covered (the land drop)"


def test_a_shock_lands_replacement_is_covered_by_the_life_it_pays():
    """The owner's decision 2: the shock land's mana link reads 0 with its word,
    and the life number counts the 2 life (its input stated: the land-drop
    share is stated); the replacement is A by the life link."""
    links = _repl("Hallowed Fountain")["links"]
    (mana,) = [lk for lk in links if lk["family"] == "mana"]
    (life,) = [lk for lk in links if lk["family"] == "life"]
    assert mana["state"] == "unsized"
    assert mana["why"].startswith("the owner's decision 2")
    assert (life["state"], life["role"], life["input"]) == ("sized", "effect", "stated")
    assert life["value"] > 0
    assert cv.card_class(_abilities("Hallowed Fountain")) == "covered (the land drop)"


def test_a_conditional_lands_tapped_entry_is_sized_as_played():
    (link,) = _repl("Glacial Fortress")["links"]
    assert link["state"] == "sized"
    # a check land has tapped drops on own turn 1, which read its measured
    # turn-1 cell: carried
    assert link["input"] == "carried"


def test_a_kind_with_no_row_is_unsized_as_played():
    (link,) = _repl("Canopy Vista")["links"]
    assert link["state"] == "unsized"
    assert link["why"].startswith("as played: no measured row")


# ── the mana row in mana that had a use (ADR-0070's amendment "mana that had a use:
# rocks, mana creatures and lands put onto the battlefield") ────────────────────────
def _mana_links(name: str) -> list[dict]:
    return [
        lk for u in _row(name)["units"] for lk in u["links"] if lk["family"] == "mana"
    ]


@pytest.mark.parametrize(
    ("name", "status"),
    [
        # turn 1 at k = 2 reads turn 2's cell: stated
        ("Sol Ring", "stated"),
        # measured on limited, carried to the Brawl board
        ("Mind Stone", "carried"),
        ("Llanowar Elves", "carried"),
        ("Rampant Growth", "carried"),
    ],
)
def test_a_rock_or_ramp_link_is_sized_in_mana_that_had_a_use(name, status):
    """The row's value is the link's mana that had a use on the Brawl board
    (``mana_use.link_used``), well under the mana it makes, its input noted."""
    from mtg_utils._analysis.links import mana_impact as mi
    from mtg_utils._analysis.links import mana_use as mu

    card = testkit.test_card(name)
    (link,) = _mana_links(name)
    (built,) = mi.counted_links(card)
    board = families.COVERAGE_BOARD
    assert link["state"] == "sized"
    assert link["value"] == mu.link_used(built, card, board)[0]
    assert 0 < link["value"] < mi.link_mana(built, card, board) / 2
    assert link["input"] == status


@pytest.mark.parametrize(
    ("name", "status"),
    [
        # a ritual's pooled share: measured on limited, carried to the Brawl board
        ("Dark Ritual", "carried"),
        # a Treasure stock: stated
        ("Big Score", "stated"),
        ("Smothering Tithe", "stated"),
        # a permanent with a Treasure's own ability (G200): the same stock, stated
        ("Lotus Petal", "stated"),
    ],
)
def test_a_ritual_or_a_treasure_link_is_sized_in_mana_that_had_a_use(name, status):
    """Slice M2 (ADR-0070's amendment "mana that had a use: tokens and rituals"): the
    row's value is the link's mana that had a use on the Brawl board, under the mana
    it makes, its input noted."""
    from mtg_utils._analysis.links import mana_impact as mi
    from mtg_utils._analysis.links import mana_use as mu

    card = testkit.test_card(name)
    (link,) = _mana_links(name)
    (built,) = mi.counted_links(card)
    board = families.COVERAGE_BOARD
    assert link["state"] == "sized"
    assert link["value"] == mu.link_used(built, card, board)[0]
    assert 0 < link["value"] < mi.link_mana(built, card, board)
    assert link["input"] == status


@pytest.mark.parametrize("name", ["Exploration", "Explore", "Arboreal Grazer"])
def test_an_extra_land_play_is_sized_on_the_land_lead(name):
    """Slice M3 (ADR-0070's amendment "extra land plays: the land lead"): the row's
    value is the link's mana that had a use on the Brawl board, under the mana it
    makes, its input stated."""
    from mtg_utils._analysis.links import mana_impact as mi
    from mtg_utils._analysis.links import mana_use as mu

    card = testkit.test_card(name)
    (link,) = _mana_links(name)
    (built,) = mi.counted_links(card)
    board = families.COVERAGE_BOARD
    assert link["state"] == "sized"
    assert link["value"] == mu.link_used(built, card, board)[0]
    assert 0 < link["value"] < mi.link_mana(built, card, board)
    assert link["input"] == "stated"


# invariant: the cases still left unsized (the Lander's token has a number now)
@pytest.mark.parametrize(
    ("name", "word"),
    [
        (
            "Basalt Monolith",
            "unsized: one-shot mana a permanent adds: not in the table",
        ),
        (
            "Burgeoning",
            (
                "unsized: a repeating, event-opened or paid land put or extra land "
                "play (an opponent-paced one is slice M3c's): no cell of the land lead"
            ),
        ),
        (
            "Delighted Halfling",
            (
                "unsized: restricted mana: a kind of spell no count of this board's "
                "decks holds"
            ),
        ),
        ("Eldrazi Temple", "a land's own extra mana: slice M5's"),
        ("Ancient Tomb", "a land's own extra mana: slice M5's"),
    ],
)
def test_a_link_the_new_unit_leaves_unsized_is_no_number_even_where_mana_made_sizes_it(
    name, word
):
    """The owner's rule: a link mana that had a use leaves unsized reads 0 with its
    slice's word, though ``mana_made`` sizes it (the honest cost of the unit's
    change)."""
    from mtg_utils._analysis.links import mana_impact as mi

    card = testkit.test_card(name)
    links = _mana_links(name)
    assert word in {lk["why"] for lk in links if lk["state"] == "unsized"}
    assert mi.mana_made(card, families.COVERAGE_BOARD) > 0


# ── the board ────────────────────────────────────────────────────────────────────
def _rows_file(d, board: str, stamped: str | None) -> None:
    row = {"name": "Fictional Card"}
    if stamped:
        row["board"] = stamped
    with gzip.open(d / cv.rows_name(board), "wt") as fh:
        fh.write(json.dumps(row) + "\n")


def test_rows_of_another_board_are_refused(tmp_path):
    _rows_file(tmp_path, "brawl", None)  # rows from before the stamp are Brawl's
    assert list(cv.read_rows(tmp_path)) == ["Fictional Card"]
    with pytest.raises(FileNotFoundError, match="--board limited"):
        cv.read_rows(tmp_path, "limited")
    _rows_file(tmp_path, "limited", "brawl")
    with pytest.raises(cv.BoardError, match="rows of the brawl board"):
        cv.read_rows(tmp_path, "limited")


def test_limited_rows_are_a_second_file_with_their_own_stamp(tmp_path, monkeypatch):
    asked = []

    def worker(_source, _script, args, _log, _cache):
        asked.append(args[1])
        with gzip.open(args[0], "wt") as fh:
            fh.write("{}\n")
        return 0

    monkeypatch.setattr(kit_dump, "run_worker", worker)
    monkeypatch.setattr(kit_dump, "srchash", lambda _source: "S")
    (tmp_path / "DONE").write_text("")
    (tmp_path / "SRCHASH").write_text("S\n")
    for board in ("brawl", "limited", "limited"):
        assert cv.add_rows(tmp_path, tmp_path, tmp_path, board) == 0
    assert asked == ["board=brawl", "board=limited"]  # the third found them made
    assert (tmp_path / "coverage.jsonl.gz").is_file()
    assert (tmp_path / "coverage-limited.jsonl.gz").is_file()
    assert kit_dump.stamp(tmp_path, "COVERHASH-limited").endswith(" limited")
    assert kit_dump.stamp(tmp_path, "COVERHASH").endswith(" brawl")


def test_the_worker_reads_every_number_on_the_board_it_is_given(tmp_path, monkeypatch):
    from mtg_utils._analysis import write_back
    from mtg_utils.card_pool import CardPool

    worker = _worker()
    card = testkit.test_card("Lightning Bolt")
    pool = type("Pool", (), {"by_name": {card["name"]: card}})()
    monkeypatch.setattr(CardPool, "load", classmethod(lambda _cls, _path: pool))
    monkeypatch.setattr(write_back, "detach_all", lambda: None)
    guard = type("Guard", (), {"check_target": staticmethod(lambda _m: None)})
    monkeypatch.setattr(worker, "_kit_guard", guard, raising=False)
    got = {}
    for board in ("brawl", "limited"):
        out = tmp_path / f"{board}.gz"
        worker.main([str(out), f"board={board}"])
        with gzip.open(out, "rt") as fh:
            got[board] = json.loads(fh.read())
        assert got[board]["board"] == board
    assert got["brawl"]["units"] != got["limited"]["units"]


def test_the_command_takes_a_board():
    from mtg_utils.proof_kit import parser

    assert parser().parse_args(["coverage", "d"]).board == "brawl"
    got = parser().parse_args(["coverage-rows", "s", "d", "--board", "limited"])
    assert got.board == "limited"


def test_a_parquet_pool_without_pyarrow_is_read_by_the_duckdb_script(
    tmp_path, monkeypatch
):
    import subprocess

    def run(argv, **_kw):
        assert argv[0] == "duck-pool_rows.py"
        Path(argv[2]).write_text(
            '{"name": "Fictional Card", "play_weight": 0.5, "is_land": false}\n'
        )
        return subprocess.CompletedProcess([], 0, "", "")

    monkeypatch.setitem(sys.modules, "pyarrow", None)
    monkeypatch.setitem(sys.modules, "pyarrow.parquet", None)
    monkeypatch.setitem(sys.modules, "duckdb", None)
    monkeypatch.setattr(cv.duckrun, "command", lambda s: [f"duck-{s}"])
    monkeypatch.setattr(cv.subprocess, "run", run)
    pool, _old = cv.read_pool(tmp_path / "pool.parquet")
    assert pool == {"Fictional Card": cv.PoolCard(0.5, land=False)}
