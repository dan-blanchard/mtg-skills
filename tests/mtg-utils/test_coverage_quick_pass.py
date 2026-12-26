"""The quick pass, batch Q0 (ADR-0073's amendment "the quick pass: the status and the
no-value list's new kinds"; the owner's decisions 74, 75, 78, 84, 85 and 88): the
fourth status QUICK PASS, the zero answers and double listings (the Z design's (a) and
(e) rows), the E filing faults (the E design's batch D) and the no-value list's new
kinds, each class read through the coverage query's public path on real cards. No
number of any family moves."""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import counter_impact as cn
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._proof_kit import coverage as cv


def _row(name: str) -> dict:
    return families.card_row(testkit.test_card(name))


def _abilities(name: str) -> list[cv.Ability]:
    return cv.classify(_row(name))


def _unit(name: str, face: str, unit: int) -> cv.Ability:
    (got,) = [
        a
        for a in _abilities(name)
        if a.face == face
        and a.unit == unit
        and a.keyword in ("", ac.BODY)
        and a.keyword != ac.BODY
    ]
    return got


def _keyword(name: str, keyword: str) -> list[cv.Ability]:
    return [a for a in _abilities(name) if a.unit == -1 and a.keyword == keyword]


def _key(key: str) -> str:
    return f"{key} {ac.NAMES[key]}"


# ── part 1: the QUICK PASS status ────────────────────────────────────────────────
def test_quick_pass_is_the_worst_status():
    """G258: a fourth status ranked worse than stated (decision 25: a number's status
    is its worst input)."""
    assert families.worst_status(["measured", "stated", families.QUICK]) == (
        families.QUICK
    )
    assert families.RANK[families.QUICK] > families.RANK["stated"]
    assert ac.WORST[0] == ac.QUICK == "quick pass"


def _quick_rows() -> dict[str, dict]:
    link = {
        "family": "draw", "side": None, "verb": "Draw", "role": "effect",
        "value": 1.0, "state": "sized", "why": "", "once": "", "input": ac.QUICK,
    }  # fmt: skip
    unit = {
        "face": "q", "tree": 0, "unit": 0, "is_face": True, "origin": "ability",
        "kind": "Spell", "event": "", "mode": "", "repl_event": "", "ability": "",
        "zone": "", "effects": ["Draw"], "statics": [], "costs": [], "deep": ["Draw"],
        "affected": "", "moves": [], "cr": "", "built": False, "parked": [],
        "conditions": 0, "waits": [], "links": [link],
    }  # fmt: skip
    return {
        "q": {
            "name": "q", "land": False, "trees": 1, "units": [unit], "keywords": [],
            "unplaced": [], "conditions_unplaced": 0, "errors": {},
        }
    }  # fmt: skip


def test_a_quick_pass_reading_is_counted_apart_on_its_own_line():
    rows = _quick_rows()
    lines = "\n".join(cv.headline(cv.Census.of(rows, cv.whole_bulk(rows))))
    assert "stated 0 (0.0%), unknown 0 (0.0%), quick pass 1 (100.0%)" in lines
    assert (
        "Covered by a quick-pass reading (the owner's decisions 74 and 75; counted "
        "apart, upgradable): nonland 1 (100.0%), lands 0 (0.0%)"
    ) in lines


def test_the_readout_marks_a_quick_pass_reading():
    assert vr.MARKS[families.QUICK] == "q"
    assert "q quick pass" in vr.LEGEND[1]


#: the modules that may name the status: the registry, the classes, the table and
#: the numbers its rows read (batch Q1); a new reader joins this list in its slice
QUICK_READERS = frozenset(
    {
        "families.py",
        # a put creature's body (rows AB)
        "arriving_bodies.py",
        "ability_classes.py",
        "quick_pass.py",
        "boost_impact.py",
        "ability_boost_impact.py",
        "trick_impact.py",
        "protection_impact.py",
        "save_impact.py",
        "mana_use.py",
        # the quick pass's counter rows (batch Q5)
        "counter_impact.py",
        "cost_impact.py",
        "mana_impact.py",
        "noncreature_impact.py",
        # the generic events family: every sized part QUICK PASS (decision 82)
        "effect_events_impact.py",
        # the three status orders G291.9 brought to the rank (blink, mill, tap)
        "blink_impact.py",
        "mill_impact.py",
        # the made bodies' number (batch A5)
        "made_body_impact.py",
        "tap_impact.py",
        # a kept part of a quick-pass figure (G289)
        "uncounterable_impact.py",
        # the draws batch: an opponent's cards lost
        "draw_impact.py",
        # the arrivals batch (Q4)
        "arrivals_impact.py",
        # the locks family: its parts' status on Brawl and Commander
        "lock_impact.py",
        # an amount of life the card counts (rows LA.1, LA.2)
        "life_impact.py",
    }
)


# invariant: only the table and the numbers its rows read take the status (batch Q0
# added it unused; batch Q1 relaxed this pin to the table's readers)
# invariant: holds on the base; the list names the new number beside the others
def test_only_the_quick_pass_tables_readers_use_the_status():
    here = Path(ac.__file__).parent
    for path in sorted(here.glob("*.py")):
        # (the four per-number status orders hold the constant, G281.6)
        if path.name in QUICK_READERS:
            continue
        tree = ast.parse(path.read_text())
        strings = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)}
        names = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        assert "quick pass" not in strings, path.name
        assert "QUICK" not in names, path.name


# ── part 2: the zero answers and the double listings (the Z design's Q0) ─────────
# invariant: a row left the table; the rest holds on the base
@pytest.mark.parametrize(
    ("name", "word", "card_class"),
    [
        ("Blazing Rootwalla", bi.NO_CROSSING, "covered"),
        ("Crop Rotation", mu.SWAP, "covered"),
        # the copy it makes is silent (``answers``): the line counts, the card is open
        ("Splinter Twin", ac.OWN_TOKENS_CLEANED_UP, "partly"),
        ("Chromatic Lantern", mu.NO_NET, "covered"),
        ("Prophetic Prism", mu.NO_NET, "covered"),
    ],
)
def test_a_zero_answer_alone_is_counted(name, word, card_class):
    """Every link of the unit reads 0 as its number's own answer: class A, sub
    "A-zero: <word>", number 0, input stated (on main: Z with the word)."""
    ab = _abilities(name)
    (got,) = [a for a in ab if a.sub == f"{ac.ZERO}: {word}"]
    assert (got.cls, got.number, got.input) == (cv.A, 0.0, "stated")
    assert cv.card_class(ab) == card_class


def test_a_mana_ability_with_no_net_mana_says_so():
    """Abundant Growth's {T} grant to a land that taps for one already, and Prophetic
    Prism's filter ({1}, {T}: one mana): the mana number's word, never a bare 0."""
    for name in ("Abundant Growth", "Prophetic Prism"):
        whys = {
            lk["why"]
            for u in _row(name)["units"]
            for lk in u["links"]
            if lk["family"] == "mana"
        }
        assert mu.NO_NET in whys
        assert "0" not in whys


def test_an_ambush_whose_kill_another_number_counts_is_not_a_zero_answer():
    """G281.1: M-F's row K keeps a life-kept part of its own: read, as a quick pass."""
    (got,) = _keyword("Orcish Bowmasters", "Flash")
    assert (got.cls, got.input) == (cv.A, "quick pass")
    assert not got.sub.startswith(ac.ZERO)


def test_a_zero_answer_beside_another_word_is_no_reason():
    """Vandalblast's overload is a way of its own to cast it: the keyword is counted by
    the spell's own lines, read on the casts that pay it."""
    (got,) = _keyword("Vandalblast", "Overload")
    assert got.key == "N2e"
    assert not got.owed


def test_a_ward_counter_beside_its_protection_link_is_no_reason():
    """The counter family's "protection: the protection family's" beside the
    protection family's ward link is dropped; a ward paid in life is read at a mana
    ward's share (row B9.5)."""
    (got,) = _keyword("Hexing Squelcher", "Ward")
    assert got.cls == cv.A
    assert got.input == qp.QUICK
    assert not [r for r in got.reasons if cn.PROTECTION in r]


def test_a_sized_ward_beside_its_counter_link_is_counted():
    """Roaming Throne's ward {2} holds the ward tax's figure (decision 87), and the
    counter family's "protection: the protection family's" beside it is no reason."""
    (got,) = _keyword("Roaming Throne", "Ward")
    assert got.cls == cv.A
    assert not [r for r in got.reasons if cn.PROTECTION in r]


# ── part 3: the E filing faults (the E design's batch D) ─────────────────────────
@pytest.mark.parametrize(
    ("name", "face", "unit", "card_class"),
    [
        ("Etali, Primal Conqueror // Etali, Primal Sickness", "Etali, Primal Conqueror", 0, "partly"),
        ("Growing Rites of Itlimoc // Itlimoc, Cradle of the Sun", "Growing Rites of Itlimoc", 1, "covered"),
    ],
)  # fmt: skip
def test_a_transform_of_itself_is_the_card_turning(name, face, unit, card_class):
    """CR 701.27a: a unit typing only the card's own Transform (whatever optional
    payment it waits on) is N7. How often the first turns over is uncounted, so the lines
    behind it are opened; the second is counted on its own card."""
    assert _unit(name, face, unit).sub == _key("N7")
    assert cv.card_class(_abilities(name)) == card_class


# invariant: a near miss, open on main too (no Transform of itself alone)
def test_a_transform_beside_a_payoff_stays_open():
    """Delver of Secrets' upkeep trigger reveals before it turns: E, never N7."""
    got = _unit("Delver of Secrets // Insectile Aberration", "Delver of Secrets", 0)
    assert got.cls == cv.E


@pytest.mark.parametrize(
    ("name", "face", "units"),
    [
        ("Lurker in the Deep", "Lurker in the Deep", (2, 3)),  # impending, marked
        ("Lotus Bloom", "Lotus Bloom", (1, 2)),  # suspend
        ("Parallax Wave", "Parallax Wave", (3,)),  # fading's fade counters
    ],
)
def test_a_counter_keyword_s_own_counters_are_its_rule(name, face, units):
    """CR 702.62a, 702.63a, 702.176a, 702.32a: the keyword's own counter moves (and
    impending's "isn't a creature") are class R."""
    for unit in units:
        assert _unit(name, face, unit).sub == ac.KEYWORD_RULE
    assert cv.card_class(_abilities("Overlord of the Mistmoors")) == "covered"


# invariant: a near miss, open on main too (no keyword's marker)
def test_a_type_removed_by_no_keyword_stays_open():
    """Heliod, Sun-Crowned's "isn't a creature" (devotion) has no keyword marker: E."""
    assert _unit("Heliod, Sun-Crowned", "Heliod, Sun-Crowned", 2).cls == cv.E


@pytest.mark.parametrize("name", ["God-Eternal Bontu", "God-Eternal Rhonas"])
def test_an_optional_tuck_of_itself_is_an_upside_not_a_restriction(name):
    """G281.5: "you may put it third from the top" after the card's stay has ended is
    an upside: its units stay open, the card not covered."""
    units = [
        a
        for a in _abilities(name)
        if a.face == name and a.unit >= 0 and not a.keyword and a.cls != cv.A
    ]
    assert units
    assert all(not a.sub.startswith("N") for a in units)
    assert cv.card_class(_abilities(name)) != "covered"


@pytest.mark.parametrize(
    "name",
    [
        "Brutal Cathar // Moonrage Brute",
        "Avabruck Caretaker // Hollowhenge Huntmaster",
    ],
)
def test_daybound_and_nightbound_are_the_card_turning(name):
    """CR 702.145a: day/night faces of one card."""
    rows = [*_keyword(name, "Daybound"), *_keyword(name, "Nightbound")]
    assert len(rows) == 2
    assert {a.sub for a in rows} == {_key("N7")}


def test_a_bare_day_night_change_on_a_card_with_no_such_face_stays_open():
    """G281.5: The Celestus turns every daybound card, not its own face: open."""
    got = [
        a
        for a in _abilities("The Celestus")
        if a.unit >= 0 and not a.keyword and "SetDayNight" not in a.sub
    ]
    day = [a for a in _abilities("The Celestus") if a.sub.startswith("N7")]
    assert not day
    assert got


def test_a_day_night_change_beside_a_daybound_face_is_the_card_turning():
    """The unit shape of The Celestus's first ability, on a card that has daybound
    faces (``day_night``): N7; without them, open."""
    unit = {
        "face": "f", "unit": 0, "origin": "ability", "kind": "Spell", "mode": "",
        "effects": ["SetDayNight"],
        "statics": [], "costs": [], "deep": ["SetDayNight"], "types": [],
        "affected": "", "cr": "", "moves": [], "parked": [],
    }  # fmt: skip
    assert ac._no_value(unit, ac.DEFAULT, [unit], day_night=True) == (
        cv.N,
        _key("N7"),
    )
    assert ac._no_value(unit, ac.DEFAULT, [unit]) is None


def test_a_mandatory_tuck_of_itself_is_the_card_s_own_end_and_an_optional_one_is_not():
    """The unit shape of a dies-trigger that puts the card itself into its library:
    its own tuck (N1t, learned) when mandatory; open when "you may" (the typed optional flag)."""
    unit = {
        "face": "f", "unit": 0, "origin": "trigger", "kind": "", "mode": "ChangesZone",
        "effects": ["PutAtLibraryPosition"], "statics": [], "costs": [],
        "deep": ["PutAtLibraryPosition", "SelfRef"], "types": [], "affected": "",
        "cr": "", "moves": [], "parked": [], "optional": False,
    }  # fmt: skip
    assert ac._no_value(unit, ac.DEFAULT, [unit]) == (cv.W, _key("N1t"))
    assert ac._no_value({**unit, "optional": True}, ac.DEFAULT, [unit]) is None


def test_specialize_is_not_on_the_no_value_list():
    """G281.5: the specialized faces' abilities have no rows yet."""
    ab = _abilities("Alora, Rogue Companion")
    assert not [a for a in ab if a.sub.startswith("N7")]
    assert _abilities("Lae'zel, Githyanki Warrior")[0].cls == cv.E


@pytest.mark.parametrize("name", ["Waterwind Scout", "Spyglass Siren"])
# invariant: one Map made stays read; the card with a counted number of them has no size now
def test_explore_a_map_token_grants_is_read_by_the_draws_link(name):
    """CR 701.44a: the Map token's explore is read by the draws family's Map link."""
    (got,) = _keyword(name, "Explore")
    assert got.cls == cv.A
    assert cv.card_class(_abilities(name)) == "covered"


def test_explore_of_the_opponent_s_maps_is_their_cards():
    """Get Lost's Maps are the opponent's: a part of theirs, a figure of its own (CR
    701.44a: the land the explore finds goes to a hand, any other card to none). By hand
    .7827 casts x .95 delivered x 2 Maps x .6983 cracked x .425 lands = .441."""
    (got,) = _keyword("Get Lost", "Explore")
    assert got.cls == cv.A
    assert 0.437 < di.theirs_gained(testkit.test_card("Get Lost"), LIMITED) < 0.446


# ── part 4: the no-value list's new kinds ────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "key", "where", "card_class"),
    [
        ("Treasure Cruise", "N8e", "Delve", "covered"),
        ("Dig Through Time", "N8e", "Delve", "covered"),
        # its cut by your creatures' total power is read: the earlier cast
        ("Ghalta, Primal Hunger", "N8e", 0, "covered"),
        ("Azula, On the Hunt", "N9", "Firebending", "covered"),
        # its copy trigger is read by the generic events family (decision 82)
        ("Fire Lord Azula", "N9", "Firebending", "covered"),
        # its twelfth hour counter's payoff waits, so the card is partly read
        ("Midnight Clock", "N10", 1, "covered"),
        ("Astral Cornucopia", "N10", 1, "covered"),
        ("Aether Hub", "N10", 2, "covered (the land drop)"),
        ("Innkeeper's Talent", "N11", 0, "covered"),
        ("Susur Secundi, Void Altar", "N11", "Station", "covered (the land drop)"),
        # its counters read since row CN.1 (the chosen type, slice counts-tail)
        ("Metallic Mimic", "N12", 0, "partly"),
        # its tokens read again, at the counted share of your turns that have a second
        # draw (slice token-count-once); the mana link of the same trigger carries that
        # share since p2-effects-1
        ("Emrakul's Messenger", "N12", "Devoid", "covered"),
        ("Michelangelo, the Heart", "N13", "Partner", "covered"),
        ("Yorion, Sky Nomad", "N13", "Companion", "covered"),
        ("Bloodline Recollector // Ancestral Craving", "N14", 0, "covered"),
        ("Variable Chaser // Arc of Fortune", "N14", 0, "covered"),
        ("Niv-Mizzet, Visionary", "N15", 1, "covered"),
        # its counters by the cards drawn this turn are read (packet-boosts-1)
        ("Proft's Eidetic Memory", "N15", 2, "covered"),
        ("Stalking Leonin", "N16", 1, "partly"),
        ("Medomai's Prophecy", "N16", 1, "partly"),
        # casting the found card free is silent (``answers``)
        ("Beseech the Mirror", "N2", "Bargain", "partly"),
        # casualty's copy is read by the generic events family (decision 82)
        ("Make Disappear", "N2", "Casualty", "covered"),
        ("Spirit Water Revival", "N2", "Waterbend", "covered"),
    ],
)
def test_a_new_no_value_kind_is_in(name, key, where, card_class):
    """The owner's decisions 78, 84 and 85 and the coordinator's kin under his
    existing rule (decision 88): each kind read off the typed tree."""
    ab = _abilities(name)
    face = name.split(" // ")[0]
    if isinstance(where, str):
        got = [a for a in ab if a.unit == -1 and a.keyword == where]
    else:
        got = [a for a in ab if a.face == face and a.unit == where and not a.keyword]
    assert [a.sub for a in got] == [_key(key)]
    assert cv.card_class(ab) == card_class


@pytest.mark.parametrize(
    ("name", "face", "unit", "cls"),
    [
        # its own cut: mana saved once a cast, quick pass (batch Q5c), never no-value
        ("The Great Henge", "The Great Henge", 2, cv.A),
        (
            "Basalt Monolith",
            "Basalt Monolith",
            0,
            cv.Z,
        ),  # one-shot mana, not combat-only
        ("Gatewatch Beacon", "Gatewatch Beacon", 2, cv.E),  # loyalty: CR 122.1e
        ("Shield Broker", "Shield Broker", None, cv.Z),  # a take, unsized
        ("Omo, Queen of Vesuva", "Omo, Queen of Vesuva", 0, cv.E),
        ("Guidelight Matrix", "Guidelight Matrix", None, cv.E),  # saddles another
        ("Painter's Servant", "Painter's Servant", 0, cv.E),  # every card's colour
        # one more counter each time: learned, never on the old list
        ("Pir, Imaginative Rascal", "Pir, Imaginative Rascal", 1, cv.W),
        ("Jin-Gitaxias, Core Augur", "Jin-Gitaxias, Core Augur", 1, cv.E),
        ("Crystalline Giant", "Crystalline Giant", 0, cv.E),  # a counter it chooses
        # casualty's copy: never N; the generic events family reads it (decision 82)
        ("Make Disappear", "Make Disappear", 1, cv.A),
    ],
)
# invariant: each near miss is open on main too; Q0 must leave it so
def test_a_near_miss_stays_open(name, face, unit, cls):
    """Each kind's near miss keeps its class: never on the no-value list."""
    ab = _abilities(name)
    got = [a for a in ab if a.face == face and not a.keyword and a.unit >= 0]
    if unit is not None:
        got = [a for a in got if a.unit == unit]
    assert got
    assert all(not a.sub.startswith("N") for a in got)
    assert any(a.cls == cls for a in got)


# ── the review's fixes (G281) ────────────────────────────────────────────────────
# B4b: a life gain, an exile and a big creature spell are counted or stated now
# (rows B4.5, B4.6), a watched creature type too (row R1.3)
# invariant: what stays unread, or takes no event count, is so on the base too
@pytest.mark.parametrize("name", ["Arcbound Ravager"])
def test_a_repeating_trigger_read_once_has_its_own_word_and_is_not_a_zero_answer(name):
    """G281.2: the one use crosses no band and the repeats are unread: Z with the
    repeats' word, never a zero answer."""
    assert bi.REPEATS_UNREAD not in ac.ZERO_ANSWERS
    got = [
        a
        for a in _abilities(name)
        if a.cls == cv.Z and any(bi.REPEATS_UNREAD in r for r in a.reasons)
    ]
    assert got
    assert not [a for a in _abilities(name) if a.sub.startswith(ac.ZERO)]


def test_a_one_shot_that_crosses_no_band_is_still_a_zero_answer():
    """A counter put once that crosses no band: the number's own 0."""
    got = [
        a
        for a in _abilities("Blazing Rootwalla")
        if a.sub == f"{ac.ZERO}: {bi.NO_CROSSING}"
    ]
    assert got


def test_a_zero_answer_needs_every_effect_of_the_unit_typed_by_its_links():
    """G281.3: Gwenna's untap: a unit typing an effect no link types is not A-zero."""
    lines = _abilities("Gwenna, Eyes of Gaea")
    assert not [a for a in lines if a.sub.startswith(ac.ZERO)]


@pytest.mark.parametrize(
    ("name", "beside"),
    [
        ("Fin Fang Foom", "CopySpell"),
        ("Kappa Cannoneer", "GenericEffect/AddStaticMode"),
    ],
)
def test_a_raise_of_no_band_leaves_the_effect_beside_it_to_be_learned(name, beside):
    """A counter past the top band is its number's own 0, as alone (p2-boosts-1): the
    copy, or "can't be blocked", is asked for by name and learned beside it."""
    zero = [a for a in _abilities(name) if a.sub.startswith(ac.ZERO)]
    assert [beside in a.kinds and not a.silent for a in zero] == [True]


def test_the_classes_read_only_the_numbers_words():
    """G281.4: ``ability_classes`` reads UPPER_CASE names (and ``no_net``) of the
    number modules it imports, never a number's function."""
    tree = ast.parse(Path(ac.__file__).read_text(encoding="utf-8"))
    aliases = {
        a.asname: a.name
        for n in ast.walk(tree)
        if isinstance(n, ast.ImportFrom) and n.module == "mtg_utils._analysis.links"
        for a in n.names
        if a.asname
    }
    assert aliases
    reads = {
        (n.value.id, n.attr)
        for n in ast.walk(tree)
        if isinstance(n, ast.Attribute)
        and isinstance(n.value, ast.Name)
        and n.value.id in aliases
    }
    assert reads
    bad = {r for r in reads if not r[1].isupper() and r != ("mu", "no_net")}
    assert not bad


def _listed(why: str, family: str) -> dict:
    return {
        "family": family, "side": None, "verb": "X", "role": "effect", "value": None,
        "state": "unsized", "why": why, "once": "", "input": "",
    }  # fmt: skip


def test_two_links_listed_elsewhere_keep_both():
    """The mutual-listing guard of ``_sorted_out``: a link listed elsewhere is dropped
    only beside a link that is not itself listed elsewhere."""
    rules = ac.DEFAULT
    a = _listed(cn.PROTECTION, "counter")
    b = _listed(bo.PROTECTION_WORD, "boost")
    assert ac._sorted_out([a, b], rules) == [a, b]
    other = _listed("a word of its own", "removal")
    assert ac._sorted_out([a, b, other], rules) == [other]


#: every module-level name under ``_analysis/links/`` that ranks statuses: the sites
#: that rank QUICK worst (each pinned below) and the sites left alone with their reason
_RANKING_NAMES = re.compile(
    r"^_?(ORDER|RANK|WORST|worst\w*|worse|weakest|rank|status)$|^_[A-Z_]*(ORDER|RANK)$"
)
#: the sites left as they are, each with the slice that changes it
LEFT_ALONE = {
    ("arrivals_impact", "_ORDER"): "the arrivals batch (Q4) adds QUICK to it (G291.9)",
    ("arrivals_impact", "_worst"): "the arrivals batch (Q4) adds QUICK to it (G291.9)",
    ("boosts", "_worst_how"): "ranks amount kinds (fixed, counted, x), never a status",
    ("trick_impact", "_rank"): "ranks a choice's modes in points, never a status",
    ("noncreature_impact", "_status"): "folds _worse over statuses (pinned there)",
    ("cost_impact", "_rank"): "ranks by _ORDER (pinned through _weakest)",
}


def _ranking_sites() -> set[tuple[str, str]]:
    found = set()
    for path in sorted(Path(ac.__file__).parent.glob("*.py")):
        for node in ast.parse(path.read_text()).body:
            names = (
                [node.name]
                if isinstance(node, ast.FunctionDef)
                else [
                    t.id
                    for t in getattr(node, "targets", [])
                    if isinstance(t, ast.Name)
                ]
                + ([node.target.id] if isinstance(node, ast.AnnAssign) else [])
            )
            found |= {(path.stem, n) for n in names if _RANKING_NAMES.match(n)}
    return found


def _status_sites():
    """(module, name) -> a callable taking a list of statuses, giving the worst."""
    from mtg_utils._analysis.links import (
        blink_impact,
        mana_impact,
        mill_impact,
        tap_impact,
    )
    from mtg_utils._analysis.links import noncreature_impact as nc
    from mtg_utils._analysis.links import uncounterable_impact as uk

    return {
        ("families", "worst_status"): families.worst_status,
        ("ability_classes", "_worst"): ac._worst,
        ("blink_impact", "_worst"): blink_impact._worst,
        ("mill_impact", "_worst"): mill_impact._worst,
        ("tap_impact", "_worst"): tap_impact._worst,
        ("mana_impact", "_worse"): lambda pair: mana_impact._worse(*pair),
        ("noncreature_impact", "_worse"): lambda pair: nc._worse(*pair),
        ("mana_use", "_worst"): lambda pair: mu._worst(set(pair)),
        ("cost_impact", "_weakest"): ci._weakest,
        # a kept part of a quick-pass figure is a quick-pass part (G289)
        ("uncounterable_impact", "worst"): lambda pair: uk.worst(*pair),
    }


#: the numbers whose own statuses are measured and stated only (no carried)
OWN_STATUSES = {"blink_impact", "mill_impact", "tap_impact"}


#: the constants a site above reads, pinned through it
CONSTANT_SITES = {
    ("families", "RANK"),
    ("ability_classes", "WORST"),
    ("mana_use", "_RANK"),
    ("cost_impact", "_ORDER"),
    ("uncounterable_impact", "_ORDER"),
    ("noncreature_impact", "_RANK"),
}


def test_every_status_order_agrees_with_the_rank():
    """G281.6 and G291.9: every status order under ``_analysis/links/`` places QUICK
    worst, as ``families.RANK``; a site not pinned here (and not left alone with its
    reason) fails the discovery below."""
    ranked = sorted(families.RANK, key=families.RANK.get)
    sites = _status_sites()
    # the three numbers whose own statuses are measured and stated only
    own_statuses = {"measured", "stated", families.QUICK}
    for site, worst in sites.items():
        kinds = own_statuses if site[0] in OWN_STATUSES else set(ranked)
        for lo, hi in [(a, b) for i, a in enumerate(ranked) for b in ranked[i + 1 :]]:
            if {lo, hi} <= kinds:
                for pair in ((lo, hi), (hi, lo)):
                    assert worst(list(pair)) == hi, (site, pair)
    from mtg_utils._analysis.links import mana_impact, mana_use
    from mtg_utils._analysis.links import noncreature_impact as nc

    for mod in (
        ci,
        mana_impact,
        mana_use,
        nc,
        sys.modules["mtg_utils._analysis.links.blink_impact"],
        sys.modules["mtg_utils._analysis.links.uncounterable_impact"],
    ):
        assert mod.QUICK == families.QUICK


# invariant: it looks at every ranking place there is; `_rank` came with this change
def test_no_status_order_under_the_links_escapes_the_pin():
    pinned = {*_status_sites(), *CONSTANT_SITES, *LEFT_ALONE}
    assert _ranking_sites() <= pinned, sorted(_ranking_sites() - pinned)


def test_a_counter_with_a_rule_of_its_own_is_never_a_card_s_fuel():
    """N10's near miss (the owner's decision 84): the unit shape of a card putting a
    counter on itself that another unit reads is fuel only for a kind no rule gives
    meaning to (a +1/+1 counter is a body's, CR 122.1a)."""
    unit = {
        "face": "f", "unit": 0, "effects": ["PutCounter"],
        "deep": ["PutCounter", "SelfRef"], "counters": ["charge"],
    }  # fmt: skip
    reader = {"face": "f", "unit": 1, "deep": ["CountersOn"], "mode": "", "costs": []}
    assert ac._fuel(unit, [unit, reader])
    assert not ac._fuel({**unit, "counters": ["P1P1"]}, [unit, reader])
