"""The protection number, slice P1 (ADR-0070's amendment "the protection number: a
body's own keyword"; ``links.protection_impact``): a lasting protective keyword on a
creature card's own body is worth the body's presence on the stay it keeps, less its
presence as built, on M-P1's cause shares (``data/protection_inputs.json``); the
busy turns' split and the redirected answer apart, the answers stopped beside.

Hand values: ``~/mtg/tuner-work/cause-graph/impact/protection-number-p1/plan/hand.py``
(``hand.txt``), computed from ``stay_ends.json`` and ``body_presence.json`` with each
card's facts typed from its text, not by this code. Ranges: 1% either side."""

from __future__ import annotations

import ast
import hashlib
import inspect
import pathlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import save_impact as si
from mtg_utils.testkit import test_card

LIMITED = im.BOARDS["limited"]
BRAWL = im.BOARDS["brawl"]
COMMANDER = im.BOARDS["commander"]


def _between(value: float, hand: float) -> bool:
    lo, hi = sorted((hand * 0.99, hand * 1.01))
    return lo <= value <= hi


def _link(name: str, verb: str) -> pr.ProtectionLink:
    (got,) = [
        x
        for x in pr.card_protection_links(test_card(name))
        if x.verb == verb and x.protects == "self"
    ]
    return got


# ── the sized cards: (card, board) -> hand (yours, split, redirected, stops) ──────
def test_an_indestructible_creature_keeps_its_destroyed_and_combat_departures():
    """Toski, Bearer of Secrets ({3}{G} 1/1, "Indestructible"): CR 702.12b, destroy
    and lethal damage, combat's included, stopped; exile, bounce, edicts and -X/-X
    not. Neither small, mana value 4. Its extra turns (turn 5 on limited: kept
    0.3323 - built 0.2848) read a 1/1's rent, own turn by own turn: 2.4987. Its "This
    spell can't be countered" adds p_c(creature, 3-4) 0.0123812 x its body's 5.5856 =
    0.0692 to the points (slice P4): 2.5679. Brawl and Commander
    read their own cast timing and limited's worth per cast (the owner's decision 94,
    ``body_presence.profiles``): the kept stay and its stops move with the arrival."""
    card = test_card("Toski, Bearer of Secrets")
    hand = {
        LIMITED: (2.5679, 0.1287, -0.5396, 0.3602, pi.MEASURED),
        BRAWL: (2.0958, 0.1073, -0.3353, 0.2881, pi.CARRIED),
        COMMANDER: (2.0788, 0.1057, -0.3982, 0.2898, pi.CARRIED),
    }
    for board, (yours, split, redirected, stops, status) in hand.items():
        got = pi.protected(card, board)
        assert _between(got.yours, yours)
        assert _between(got.split, split)
        assert _between(got.redirected, redirected)
        assert _between(got.stops, stops)
        assert got.status == status
        assert pi.COMBAT_READ in got.marks
        assert pi.TOKEN_OUT in got.marks
    assert dict(pi.protected(card, LIMITED).inputs)[pi.SPLIT] == pi.STATED


def test_a_hexproof_creature_keeps_its_aimed_departures():
    """Carnage Tyrant ({4}{G}{G} 7/6, "Trample, hexproof"): CR 702.11b, every
    answer an opponent aims at it stopped, no sweep, edict or combat. Neither large,
    mana value 6; trample's rent rides on the kept stay. Excluded: the token row
    kept 1.8250, the shares one step late 2.0354, one step early 1.4774. Its "This
    spell can't be countered" adds its body's kept points (slice P4): 2.3186 + 0.1805."""
    card = test_card("Carnage Tyrant")
    hand = (
        (LIMITED, 2.4990, 0.2198, -2.1635, 0.1215),  # the curve by size, 2026-12-24
        # Commander's own cast timing, limited's worth per cast (decision 94)
        (COMMANDER, 2.1842, 0.1920, -1.7979, 0.1063),
    )
    for board, yours, split, redirected, stops in hand:
        got = pi.protected(card, board)
        assert _between(got.yours, yours)
        assert _between(got.split, split)
        assert _between(got.redirected, redirected)
        assert _between(got.stops, stops)
        assert pi.COMBAT_READ not in got.marks


def test_a_bodys_keyword_rents_ride_on_the_protected_stay():
    """Avacyn, Angel of Hope (8/8 flying, vigilance, indestructible; "Other
    permanents you control have indestructible."): flying large, vigilance's rent
    on the kept stay; her grant to the others is the grants' slice, 0 with its word.
    Sylvan Caryatid (0/3 defender, hexproof): defender's rent kept. Her grant to
    the others is its own part (slice P2, ``test_links_protection_grants.py``):
    2.3247 on limited, added to hers."""
    avacyn = test_card("Avacyn, Angel of Hope")
    got = pi.protected(avacyn, LIMITED)
    assert _between(got.yours, 4.4051 + 2.3409)
    assert _between(got.split, 0.3464 + 0.1009)
    assert _between(got.redirected, -2.1635)
    assert _between(got.stops, 0.1636 + 0.2535)
    assert got.words == ()
    by_unit = {p.unit.rpartition("|")[2]: p.value for p in got.parts}
    assert _between(by_unit["kw:Indestructible"], 4.4051)
    assert _between(by_unit["0"], 2.3409)
    caryatid = pi.protected(test_card("Sylvan Caryatid"), LIMITED)
    assert _between(caryatid.yours, 1.2414)
    assert _between(caryatid.redirected, -1.1135)


def test_shroud_reads_as_hexproof_with_its_cost_marked():
    """Wall of Denial (0/8 defender, flying, shroud): CR 702.18a, every aimed
    answer; M-P1's aimed answers are all an opponent's, so its shares are
    hexproof's; that it blocks your own targets is a cost, unsized, marked."""
    wall = test_card("Wall of Denial")
    got = pi.protected(wall, LIMITED)
    assert _between(
        got.yours, 3.0435
    )  # defender's rent at toughness 4, as the body is read
    assert _between(got.split, 0.3163)  # the same
    assert _between(got.redirected, -2.8232)  # the same
    assert pi.SHROUD_COST in got.marks
    shroud = pi.shares((_link("Wall of Denial", "shroud"),), "flying large", "split")
    hexproof = pi.shares(
        (_link("Carnage Tyrant", "hexproof"),), "flying large", "split"
    )
    assert shroud == hexproof


def test_two_keywords_take_the_union_of_their_causes_once():
    """The design's 2.1: a body with hexproof and indestructible takes the union of
    their causes, once (Carnage Tyrant's hexproof link and Toski's indestructible
    link, on neither small): the shared aimed destroy and damage counted once."""
    hexproof = _link("Carnage Tyrant", "hexproof")
    indestructible = _link("Toski, Bearer of Secrets", "indestructible")
    union = pi.shares((hexproof, indestructible), "neither small", "attributed")
    hand = (0.793643, 0.778508, 0.777601, 0.772756, 0.768312, 0.766102, 0.762143)
    assert union == pytest.approx(hand, abs=1e-6)
    alone = [
        pi.shares((x,), "neither small", "attributed")
        for x in (hexproof, indestructible)
    ]
    assert all(u < h + i for u, h, i in zip(union, *alone, strict=True))


def test_a_rising_step_of_the_stay_has_no_departure_to_stop():
    """Where the stay table rises from one step to the next (its share is of the
    games still going), there is no departure: nothing is stopped there. Toski on
    limited with every departure stopped: 0.613162 answers stopped (hand.py's
    RISING line); the unclamped reading 0.612911."""
    got = pi.kept_stay(test_card("Toski, Bearer of Secrets"), LIMITED, (1.0,) * 7)
    assert got.stops == pytest.approx(0.6205247, rel=1e-6)  # from the code


def test_an_answer_is_stopped_only_when_every_kind_it_can_be_is():
    """An aimed answer of unknown verb (``aimed_mixed``) is stopped by an aim shield
    and not by indestructible; combat by indestructible and not by hexproof; an
    unattributed departure by nothing."""
    causes = pi.protection_inputs()["causes"]
    hexproof = (_link("Carnage Tyrant", "hexproof"),)
    indestructible = (_link("Toski, Bearer of Secrets", "indestructible"),)
    assert pi.stopped(hexproof, causes["aimed_mixed"])
    assert not pi.stopped(indestructible, causes["aimed_mixed"])
    assert pi.stopped(indestructible, causes["combat"])
    assert not pi.stopped(hexproof, causes["combat"])
    assert not pi.stopped((*hexproof, *indestructible), causes["unattr_all_aimed"])
    assert not pi.stopped((*hexproof, *indestructible), causes["other_died"])


@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
@pytest.mark.parametrize(
    ("name", "word"),
    [
        # Emrakul's quality left this list in slice P4: its "can't be countered"
        # is read
        # a colour named in answer is read (p4-worth-1); a printed one that an ability
        # gives one creature is not
        ("Goblin Wizard", pi.QUALITY),
        # lifted, a noncreature's stay: the quick pass keeps the condition's word
        ("Gideon Blackblade", pi.CONDITIONAL),
        ("Etali, Primal Conqueror // Etali, Primal Sickness", pi.BACK_FACE),
        ("Monica Rambeau // Photon, Living Light", pi.BACK_FACE),
        ("The One Ring", pi.NONCREATURE),
        ("Adanto Vanguard", si.GIVES_UP),
    ],
)
# invariant: a body's own unsized links read 0 with their words as in slice P1 (the
# grants' words are ``test_links_protection_grants.py``'s)
# invariant: every case stands on the base; batch Q1 (the quick pass) moved its
# conditional case to a condition it keeps unread
# invariant: a quality no row's share_of holds (White Knight's black has one now)
def test_a_link_the_number_does_not_size_reads_nothing_with_its_word(name, word, board):
    got = pi.protected(test_card(name), board)
    assert got.yours == got.split == got.redirected == got.stops == 0
    assert word in got.words


def test_the_registry_reads_the_card_and_each_link_alone():
    """The protection row: each link its points alone, the card's figures by part
    (the redirected answer never netted into "yours")."""
    (fam,) = [f for f in fm.FAMILIES if f.name == "protection"]
    rows = fm.link_rows(fam, test_card("Toski, Bearer of Secrets"), LIMITED)
    sized = [r for _l, r in rows if r["state"] == "sized"]
    # its indestructible alone, then its "can't be countered" (slice P4) alone
    assert len(sized) == 2
    assert _between(
        sized[0]["value"], 2.4987
    )  # from the code  ; the curve by size, 2026-12-24
    assert sized[0]["input"] == pi.MEASURED
    assert _between(
        sized[1]["value"], 0.06916
    )  # from the code  ; the curve by size, 2026-12-24
    assert fam.read is not None
    figures = {
        f.part: f
        for f in fam.read(test_card("Toski, Bearer of Secrets"), LIMITED, None)
    }
    assert _between(
        figures["yours"].value, 2.5679
    )  # from the code  ; the curve by size, 2026-12-24
    assert _between(
        figures["redirected"].value, -0.5396
    )  # from the code  ; the curve by size, 2026-12-24
    assert figures["answers stopped"].unit == fm.ANSWERS_STOPPED


# ── the inputs file ─────────────────────────────────────────────────────────────
def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/protection_inputs.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "37d8750f152ff56d8782f08dc82b0e5f29096f6945b3858f9d513b0138b8960a"
    )


def test_the_input_says_what_it_is():
    data = pi.protection_inputs()
    meta = data["meta"]
    assert meta["boards"] == {
        "limited": "measured",
        "brawl": "carried",
        "commander": "carried",
    }
    assert meta["steps"] == ["1", "2", "3", "4", "5", "6", "7+"]
    assert "provisional" in meta["ward"]
    assert [s["path"].rsplit("/", 1)[-1] for s in meta["sources"]] == [
        "stay_ends.json",
        "report.txt",
        "protection_inputs.py",
    ]
    assert meta["sources"][0]["sha256"] == (
        "9aa5c7faf31ba60e04cf3fb7d2475a8e27ccac679743599997496d418d41d981"
    )
    kinds = {k for c in data["causes"].values() for k in c["kinds"]}
    assert kinds <= {k for verb in pr.STOPS.values() for k in verb[0]}


def test_three_cells_against_the_run_json():
    """Each cell's share is the run's own over one less its token row (the run
    json's ``pi`` / ``split_pi``, read by hand)."""
    shares = pi.protection_inputs()["shares"]
    got = shares["neither small"]["1"]["attributed"]["combat"]
    assert got == pytest.approx(0.4430797946360557, abs=1e-12)
    got = shares["flying large"]["3"]["split"]["aimed_damage"]
    assert got == pytest.approx(0.1256405156978968, abs=1e-12)
    got = shares["neither large"]["7+"]["token_left_out"]
    assert got == pytest.approx(0.01966826581497189, abs=1e-12)


# ── the house rules ─────────────────────────────────────────────────────────────
def test_the_code_holds_no_input_number_of_its_own():
    """Every number comes from the data files or the ``Board``: the module's only
    numeric literals are 0 and 1."""
    tree = ast.parse(inspect.getsource(pi))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


def test_nothing_reads_the_number():
    """Read by nothing on the swap loop's path: the families registry reads it for
    the proof kit's coverage rows and the value readout."""
    root = pathlib.Path(inspect.getfile(pi)).parents[2]
    readers = sorted(
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if path.name != "protection_impact.py"
        and "protection_impact" in path.read_text(encoding="utf-8")
    )
    # the one-shot saves (slice P3a) read its first-order worth; the coverage classes
    # read this module's WORDS, never a figure (the quick pass's Q0)
    # a made token's body and own boost (rows TK.1 to TK.3)
    assert readers == [
        "_analysis/links/ability_classes.py",
        "_analysis/links/arriving_bodies.py",
        "_analysis/links/face_down.py",
        "_analysis/links/families.py",
        # the locked body averages its kinds by the same walk of a mix (batch B3)
        "_analysis/links/lock_impact.py",
        "_analysis/links/save_impact.py",
        "_analysis/links/takes_impact.py",
        "_analysis/links/token_body_impact.py",
        # which of two ways a trick is used: a creature's worth beside a life point's
        # (row B6.13), itself read by the number code in ``links/`` alone
        "_analysis/links/trick_impact.py",
    ]


# ── ward (slice P5: the direct figure, quick pass, decision 87) ─────────────────
def test_a_ward_two_creature_stops_that_share_of_its_aimed_departures():
    """Roaming Throne ({4} 4/4, "Ward {2}"): neither large, mana value 4; the
    aimed causes hexproof stops, each at ward 2's 0.024 lost unpaid (CR 702.21a),
    on the kept stay; stated, every board on the carried presence
    (``p4-ward/plan/hand.txt``). The tax: the answers stopped over 0.024 times
    2.29 mana. Excluded: ward 1's share 0.2185, ward 3's 0.1874, hexproof 2.8526."""
    card = test_card("Roaming Throne")
    hand = (
        (LIMITED, 0.057598, 0.003822, 0.364654),  # from the code
        # each board's own cast timing, limited's worth per cast (decision 94)
        (BRAWL, 0.046283, 0.002949, 0.281390),
        (COMMANDER, 0.045837, 0.003007, 0.286919),
    )
    for board, yours, stops, tax in hand:
        got = pi.protected(card, board)
        assert _between(got.yours, yours)
        assert _between(got.stops, stops)
        assert _between(got.tax, tax)
        assert got.status == pi.STATED
        assert dict(got.inputs)[pi.WARD_SHARE] == pi.STATED
        assert not any(m.startswith("thin:") for m in got.marks)
        assert not any(n.startswith("thin:") for n, _s in got.inputs)
    assert pi.WARD_TARGETS in pi.protected(card, COMMANDER).marks


def test_a_ward_one_creature_reads_ward_ones_thin_figure():
    """Armored Armadillo ({W} 0/4, "Ward {1}"): neither small, mana value 1; ward
    1's 0.085 (both sides pooled, 20 forced casts: thin). Excluded: ward 3's
    0.0836, ward 2's 0.0274, hexproof 1.2354."""
    got = pi.protected(test_card("Armored Armadillo"), LIMITED)
    assert _between(got.yours, 0.155756)  # the curve by size, 2026-12-24
    assert _between(got.stops, 0.011344)
    assert _between(got.tax, 0.109434)
    thin = pi.ward_thin("1", pi.ward_inputs()["ward"]["1"])
    assert thin in got.marks
    assert (thin, pi.STATED) in got.inputs
    assert "20 forced casts" in thin


def test_a_ward_three_creature_says_its_thin_figure_with_its_casts():
    """Ancient Adamantoise (ward {3}): 45 forced casts, from the file's field."""
    got = pi.protected(test_card("Ancient Adamantoise"), LIMITED)
    assert (pi.ward_thin("3", pi.ward_inputs()["ward"]["3"]), pi.STATED) in got.inputs
    assert any("45 forced casts" in name for name, _s in got.inputs)


def test_the_thin_word_reaches_the_registry_and_the_ward_two_card_has_none():
    """The registry's input row and the coverage row carry the thin word
    (``families._protection_inputs``) for Armored Armadillo, not for Roaming
    Throne (ward 2: 389 casts)."""
    (fam,) = [f for f in fm.FAMILIES if f.name == "protection"]
    for name, thin in (("Armored Armadillo", True), ("Roaming Throne", False)):
        rows = fm.link_rows(fam, test_card(name), LIMITED)
        (row,) = [r for _l, r in rows if r["verb"] == "ward"]
        assert row["state"] == "sized"
        assert ("thin:" in row["inputs"]) is thin
        assert pi.WARD_SHARE in row["inputs"]


def test_a_ward_adds_nothing_where_another_keyword_already_stops_the_cause():
    """The ward share counts only what the rest does not stop (``phi_rest +
    ward_drop x (phi_with_ward - phi_rest)``): Carnage Tyrant's aimed answers are
    all stopped already, so a ward beside it moves nothing."""
    hexproof = _link("Carnage Tyrant", "hexproof")
    ward = _link("Roaming Throne", "ward")
    alone = pi.shares((hexproof,), "neither small", "attributed")
    both = pi.shares((hexproof, ward), "neither small", "attributed")
    assert both == pytest.approx(alone, abs=1e-9)


def test_the_ward_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/ward_share.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "df77269b8e588bb285d15a3d5c256ff63b4bcb8c81b6d033cc41a9cf4034bc43"
    )


def test_the_ward_input_says_what_it_is():
    """probe3.txt's three direct readings (G261), by hand: ward 2 yours 0.024 over
    389 forced casts, ward 1 and 3 both sides pooled, thin."""
    data = pi.ward_inputs()
    assert data["meta"]["sources"][0]["sha256"] == (
        "8684593628c62a80d3166afd8fd5b5c202225cc9fd0e0c7b0f9fbe9e038f928c"
    )
    ward = data["ward"]
    assert (ward["2"]["drop"], ward["2"]["forced_casts"], ward["2"]["thin"]) == (
        0.024,
        389,
        False,
    )
    assert (ward["1"]["drop"], ward["1"]["forced_casts"], ward["1"]["thin"]) == (
        0.085,
        20,
        True,
    )
    assert (ward["3"]["drop"], ward["3"]["mana_per_cast"]) == (0.073, 2.8)
