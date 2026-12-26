"""The leave links say whose they are, and the no-value list's two new lines (slice LW).

The leave family's word for a built link neither the removal number nor the count of
noncreature removals counts (``families._leave_left``, from the link's own facts), and
the coverage classes that read the rows (``ability_classes``): the card turning to its
other face (N7, the owner's decision 62) and the card ending its own stay (N1, a
restriction on the card itself, decision 63) on the no-value list where the unit types
nothing but that move; mobilize's keyword carried by its own attack trigger (CR
702.181a); a Siege's intrinsic exile a rule of its type (CR 310.12b). Real cards from the
testkit's snapshot, through the coverage row every full dump writes
(``families.card_row``).
"""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import blink_impact as bk
from mtg_utils._analysis.links import families
from mtg_utils._card_ir.parked_marks import PRISMATIC_RIDER, READ_BESIDE
from mtg_utils._proof_kit import coverage as cv

FABLE = "Fable of the Mirror-Breaker // Reflection of Kiki-Jiki"


def _row(name: str) -> dict:
    return families.card_row(testkit.test_card(name))


def _holders(row: dict) -> list[dict]:
    return [*row["units"], *row["keywords"]]


def _leave_words(name: str, *, role: str = "effect") -> set[tuple[str, str, str]]:
    """(the unit or keyword, side, word) of each unsized leave link of ``role``."""
    return {
        (str(h.get("unit", h.get("keyword"))), lk["side"], lk["why"])
        for h in _holders(_row(name))
        for lk in h["links"]
        if lk["family"] == "leave" and lk["state"] == "unsized" and lk["role"] == role
    }


def _ability(name: str, face: str, unit: int) -> cv.Ability:
    (got,) = [
        a
        for a in cv.classify(_row(name))
        if a.face == face and a.unit == unit and not a.keyword
    ]
    return got


# ── (i) the words, one per kind (each fails on the base: there every one read
# "not counted") ──────────────────────────────────────────────────────────────────
# invariant: what no number counts says whose it is, on the base too; the damage of
# a size nobody knows is another card's since a damage of X has its figure
@pytest.mark.parametrize(
    ("name", "unit", "side", "word"),
    [
        # nc reads the link and cannot size it: its own word (Cmc:LE:1)
        (
            "Molten Collapse",
            "1",
            "theirs",
            "unsized: a narrowing the supply cannot read",
        ),
        # nc's route loyalty: damage to a planeswalker, of a size nobody counts (Caves)
        (
            "Calamitous Cave-In",
            "0",
            "theirs",
            "unsized: damage of a size nobody knows to a planeswalker",
        ),
        # tokens_only: a copy token's end-step sacrifice (the token count's)
        (
            "Chrome Dome",
            "0",
            "yours",
            "not counted: the cleanup of the card's own tokens (the token count's)",
        ),
        # whose self, transformed: chapter III (CR 712.11a)
        (FABLE, "2", "yours", "not counted: the card turning to its other face"),
        # a blink of yours, the count of blinks reads it on your side: its other side
        # takes that number's word, never "not counted: a blink (no number yet)"
        # (no played card carries that word or the return-to-hand one any more)
        ("Cloudshift", "0", "theirs", bk.OTHER_SIDE),
        ("Angelic Destiny", "0", "theirs", bk.OTHER_SIDE),
        # an opponent's creature alone blinked: the blink number's tempo word
        ("Mystifying Maze", "1", "yours", bk.TEMPO),
        # whose self: the upkeep "sacrifice unless you pay"
        ("Static Prison", "1", "yours", "not counted: the card's own end"),
        # whose yours: the lands given up
        ("Scapeshift", "0", "yours", "not counted: a permanent of yours given up"),
        # whose theirs, on the yours side: Vandalblast's single-target mode
        ("Vandalblast", "0", "yours", "not counted: takes nothing on this side"),
    ],
)
def test_a_leave_link_no_number_counts_says_whose_it_is(name, unit, side, word):
    assert (unit, side, word) in _leave_words(name)


# invariant: the last resort's word is the base's on purpose (an either-side sacrifice
# naming no type matches none of the kinds)
def test_a_leave_link_of_no_kind_keeps_the_last_resort_word():
    assert ("0", "yours", "not counted") in _leave_words("Stick Together")


def test_every_leave_word_but_the_last_resort_names_its_kind():
    """The registry's words keep the prefix the coverage table sorts under."""
    words = (
        families.OWN_TOKENS_CLEANED_UP,
        families.A_BLINK,
        families.BACK_TO_HAND,
        families.YOURS_GIVEN_UP,
        families.NOTHING_ON_THIS_SIDE,
        ac.TURNS_TO_ITS_OTHER_FACE,
        ac.ITS_OWN_END,
    )
    assert all(w.startswith(families.NOT_COUNTED + ": ") for w in words)
    assert len(set(words)) == len(words)


def test_the_uncounted_table_lists_a_blink_by_its_word():
    """An opponent's creature alone blinked is still uncounted, under the blink
    number's word (a blink of yours is counted and no longer listed)."""
    rows = {"Mystifying Maze": _row("Mystifying Maze")}
    pool = {"Mystifying Maze": cv.PoolCard(1.0, land=False)}
    out = "\n".join(cv.uncounted(cv.Census.of(rows, pool)))
    assert f"| leave: {bk.TEMPO} |" in out
    assert "Mystifying Maze |" in out


def test_a_counted_blink_carries_no_not_counted_word():
    """Cloudshift's blink is counted on your side; its other side says so, and no
    row of it reads "not counted"."""
    words = {w for _, _, w in _leave_words("Cloudshift")}
    assert words == {bk.OTHER_SIDE}
    assert not any(w.startswith(families.NOT_COUNTED) for w in words)


# ── (ii) mobilize carried by its attack trigger ─────────────────────────────────
@pytest.mark.parametrize("name", ["Zurgo Stormrender", "Dalkovan Packbeasts"])
def test_mobilize_is_carried_by_its_attack_trigger(name):
    """CR 702.181a: the trigger the token count sizes carries the keyword; no keyword
    row of its own is left "not counted"."""
    ab = cv.classify(_row(name))
    assert "Mobilize" not in {a.keyword for a in ab}
    assert cv.card_class(ab) == "covered"


def test_mobilize_carried_leaves_the_card_s_other_rows_alone():
    """Voice of Victory: the keyword row goes, its CantCastDuring static is read on its
    own (the protection family's cast lock, the quick pass's batch A6)."""
    ab = cv.classify(_row("Voice of Victory"))
    assert "Mobilize" not in {a.keyword for a in ab}
    assert not {a.group for a in ab if a.cls == cv.E}
    assert cv.card_class(ab) == "covered"


# ── (iii) a Siege's intrinsic exile ──────────────────────────────────────────────
def test_a_siege_s_exile_is_its_type_s_rule():
    """CR 310.12b: the trigger on the last defense counter's removal is the Siege's
    intrinsic ability, class R (as a Saga's lore counter, CR 715.3a)."""
    got = _ability("Invasion of Alara // Awaken the Maelstrom", "Invasion of Alara", 1)
    assert got.cls == cv.R


# ── L2: the card turning to its other face (N7) ──────────────────────────────────
def test_the_transform_line_is_on_the_no_value_list():
    """Fable's chapter III, "exile this Saga, then return it transformed": N7, and the
    card is covered (its other chapters and the back face are read)."""
    assert _ability(FABLE, "Fable of the Mirror-Breaker", 2).sub == (
        "N7 " + ac.NAMES["N7"]
    )
    assert cv.card_class(cv.classify(_row(FABLE))) == "covered"


def test_a_blink_returning_the_card_untransformed_is_not_the_transform_line():
    """Estrid's Invocation exiles itself and returns as itself (``back`` blink, not
    ``transformed``): never the transform line. That trigger is part of the copy it
    enters as, whose line is open (shapes-4: a copy of an enchantment, unread)."""
    got = _ability("Estrid's Invocation", "Estrid's Invocation", 0)
    assert got.cls == cv.D
    assert not got.sub.startswith("N")


@pytest.mark.parametrize(
    ("name", "face"),
    [
        ("Urabrask // The Great Work", "The Great Work"),
        ("Sheoldred // The True Scriptures", "The True Scriptures"),
    ],
)
def test_a_chapter_behind_a_counted_turning_is_read(name, face):
    """Chapter III of both does something and then turns the card back, so it is more
    than the move (never N7); how often the front turns over is counted on each card
    since the slice counts3-e (before, every line behind it was opened)."""
    got = _ability(name, face, 2)
    assert got.cls == cv.A
    assert got.input == "quick pass"


@pytest.mark.parametrize(
    ("name", "unit"),
    [
        # sacrifices itself, then returns the creature card exiled with it
        ("Sothera, the Supervoid", 1),
        # cumulative upkeep: its own end unless a growing life payment is made
        ("Glacial Chasm", 2),
    ],
)
def test_a_no_value_link_beside_another_is_no_reason(name, unit):
    """The card's own end has no worth of its own (N1): where the line does something
    else too, the reasons it stays open are that other link's alone."""
    got = _ability(name, name, unit)
    assert got.cls == cv.Z
    assert got.reasons
    assert not [r for r in got.reasons if ac.ITS_OWN_END in r]


# ── L3: the card's own end (N1) ──────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "unit", "card_class"),
    [
        # upkeep: sacrifice unless you pay {E}; both {E} its other line gives are what
        # this upkeep spends (``learned._to_stay``)
        ("Static Prison", 1, "covered"),
        ("Mystic Remora", 1, "covered"),  # cumulative upkeep's age counter, 702.24a
        # fading's fade counter (702.32a); its return the exile's own (N23)
        ("Parallax Wave", 2, "covered"),
        ("Necromancy", 1, "partly"),  # the cleanup sacrifice, a delayed trigger
        # Gateway Plaza ("sacrifice it unless you pay {1}") is no end since "lands as
        # played": its player pays, the mana number's price
    ],
)
def test_the_card_s_own_end_is_a_restriction_on_itself(name, unit, card_class):
    face = name.split(" // ")[0]
    assert _ability(name, face, unit).sub == "N1e " + ac.NAMES["N1e"]
    assert cv.card_class(cv.classify(_row(name))) == card_class


def test_an_own_sacrifice_with_a_payoff_in_its_unit_stays_open():
    """Ominous Lockbox: "sacrifice Ominous Lockbox. If you do, copy that spell": the
    copy is in the same unit, so the unit keeps its word (Z), never N1."""
    got = _ability("Ominous Lockbox", "Ominous Lockbox", 1)
    assert got.cls == cv.Z
    assert got.reasons == (f"leave: {ac.ITS_OWN_END}",)


def test_an_own_sacrifice_as_a_cost_never_excuses_its_ability():
    """Ominous Lockbox's "{2}, Sacrifice Ominous Lockbox: Draw a card": the cost row
    carries the word, and no class reads a cost (the ability is its draw's, A)."""
    assert ("0", "yours", ac.ITS_OWN_END) in _leave_words(
        "Ominous Lockbox", role="cost"
    )
    assert _ability("Ominous Lockbox", "Ominous Lockbox", 0).cls == cv.A


def test_a_conjured_card_s_prismatic_rider_is_on_the_no_value_list():
    """Tome of the Infinite, "Conjure a random card from ~'s spellbook into
    your hand. It perpetually gains prismatic": the rider is marked by the
    recovery stage (the owner's decision 71: N17), so the ability is no longer
    one with a parked clause inside and the card is covered."""
    (unit,) = [u for u in _row("Tome of the Infinite")["units"] if u["parked"]]
    assert [p[2] for p in unit["parked"]] == [PRISMATIC_RIDER]
    assert ac.NO_VALUE_CLAUSES[PRISMATIC_RIDER] == "N17"
    assert not _ability(
        "Tome of the Infinite", "Tome of the Infinite", unit["unit"]
    ).parked
    assert cv.card_class(cv.classify(_row("Tome of the Infinite"))) == "covered"


def test_a_duplicate_s_prismatic_rider_is_marked_too():
    """Grave Choice, "conjure a duplicate of it into your hand. That duplicate
    perpetually gains prismatic": the rider's subject is the card the same
    ability conjured (decision 71)."""
    marks = [p[2] for u in _row("Grave Choice")["units"] for p in u["parked"]]
    assert PRISMATIC_RIDER in marks


@pytest.mark.parametrize(
    "name",
    [
        # "It perpetually gains prismatic" after a conjure phase parks
        "Agent of Raffine",
        # "That card perpetually gains prismatic and \"When you cast ...\""
        "Ominous Traveler",
    ],
)
def test_a_prismatic_rider_not_after_a_typed_conjure_stays_parked(name):
    """The mark needs a typed conjure or draft before the rider in its chain,
    and the rider alone: neither card's clause is marked."""
    marks = [p[2:] for u in _row(name)["units"] for p in u["parked"]]
    assert marks
    assert all(m == [] for m in marks)


# invariant: these two marks are answered on the base and here
@pytest.mark.parametrize("name", ["Grisly Sigil", "Waterbending Lesson"])
def test_a_parked_clause_a_read_weighs_leaves_its_card_covered(name):
    """The "Otherwise" between two typed arms and a discard under an "unless" are
    weighed by ``reads.exclusive_arms`` and ``reads.parked_unless_discard``."""
    row = _row(name)
    marks = [p[2:] for u in row["units"] for p in u["parked"]]
    assert marks == [[READ_BESIDE]]
    assert cv.card_class(cv.classify(row)) == "covered"


def test_an_older_dumps_ledger_row_is_no_mark():
    """A dump written while the hand-made ledger stood carries the ledger's own row
    where a mark stands now: the merge gate reads such rows beside today's, and the
    clause is unread. On this card everything else is read, so a mark let through
    would make it covered."""
    row = _row("Malicious Eclipse")
    parked = [p for u in row["units"] for p in u["parked"]]
    assert len(parked) == 1
    assert cv.card_class(cv.classify(row)) == "partly"
    parked[0][2:] = [["Malicious Eclipse", 0, 0, "a kind", "a carrier"]]
    assert cv.card_class(cv.classify(row)) == "partly"


# invariant: a clause no read weighs stays parked, with this mark or without it
def test_a_parked_grant_nothing_reads_stays_parked():
    marks = [p[2:] for u in _row("Blazing Torch")["units"] for p in u["parked"]]
    assert marks == [[]]
