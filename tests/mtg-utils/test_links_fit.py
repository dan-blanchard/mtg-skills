"""THE FIT NUMBER (``links/fit.py``, ADR-0073's amendment "the fit number") on real
cards. The figures of ``HAND`` and the digests are written by
``impact/fit-number/repin.py``: its arithmetic reads the data files and the pairing
test's own scorer, never this module."""

import ast
import hashlib
import json
from pathlib import Path

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import fit as f
from mtg_utils._analysis.links import wants as w
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils.testkit import test_card

SRC = Path(f.__file__).parents[2]
LIFE, CLASH = "life gained", "the same legendary twice"
TYPES = "a creature kind"
LEGEND = "Alpharael, Stonechosen"
SUPPLIERS = ["Healer's Hawk", "Healer's Hawk", "Dazzling Angel", "Tangled Skyline"]
# <repin>
DIGESTS = {
    "worths": "a94e907f5066289879a6433000ca24cc0946c8df19ffb05e96b2d166bfc0d725",
    "average_deck": "87025fd7bc5cfa6f4b483c2212bf8de1d140c955fd5003722569acebd23813a6",
    "shape": "4e5120d78d422151922a405880039f1607e13e8d06dfb81169fbdf8c8e854d69",
}
HAND = {
    "life 5": [-0.38651, -0.11298, 0.24118],
    "life 1": [-1.62875, -0.86896, 0.58219],
    "legend 1": [0.01619, 0.07035],
    "legend 2": [-0.32186, -0.33804],
    "legend 3": [-1.0683, -0.74644],
    "changeling": [0.57044, -0.19169, 0.67607],
    "shape 16": [[16, 2, 8, 6, 4, 2, 2, 14, 4, 3], -0.17618],
    "shape 17": [[17, 2, 7, 6, 4, 2, 2, 14, 4, 3], -0.27612],
    "shape 18": [[18, 2, 6, 6, 4, 2, 2, 14, 4, 3], -1.36637],
    "deck of 41": -0.30028,
}
# </repin>


def forty(*names):
    """A deck of 40: 17 lands, the names, and bears."""
    bears = 40 - 17 - len(names)
    return [
        test_card(n) for n in [*["Plains"] * 17, *names, *["Grizzly Bears"] * bears]
    ]


def of(fit, name):
    return next(c for c in fit.cards if c.name == name)


@pytest.mark.parametrize("name", ["worths", "average_deck", "shape"])
def test_the_files_are_the_scripts_own(name):
    raw = (SRC / "data" / f"fit_{name}.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == DIGESTS[name]


@pytest.mark.parametrize("suppliers", [5, 1])
def test_two_payoffs_and_their_suppliers(suppliers):
    held = [*SUPPLIERS, "Tangled Skyline"][:suppliers]
    got = f.deck_fit(forty("Ajani's Pridemate", "Foolish Fate", *held), LIMITED)
    assert got.pairs_held[LIFE] == 2 * suppliers
    deck, payoff, supplier = HAND[f"life {suppliers}"]
    assert got.kinds[LIFE] == pytest.approx(deck, abs=0.001)
    assert of(got, "Foolish Fate").kinds[LIFE] == pytest.approx(payoff, abs=0.001)
    assert of(got, "Healer's Hawk").kinds[LIFE] == pytest.approx(supplier, abs=0.001)


@pytest.mark.parametrize("copies", [1, 2, 3])
def test_copies_of_one_legend(copies):
    got = f.deck_fit(forty(*[LEGEND] * copies), LIMITED)
    deck, card = HAND[f"legend {copies}"]
    assert got.kinds[CLASH] == pytest.approx(deck, abs=0.001)
    assert of(got, LEGEND).kinds[CLASH] == pytest.approx(card, abs=0.001)


@pytest.mark.parametrize("lands", [16, 17, 18])
def test_the_shape_is_the_pairing_tests_own(lands):
    counts, points = HAND[f"shape {lands}"]
    gap = f.shape_worth(tuple(counts), 40) - f.shape_worth(
        tuple(HAND["shape 17"][0]), 40
    )
    assert gap == pytest.approx(points - HAND["shape 17"][1], abs=0.005)


@pytest.mark.parametrize(
    ("name", "beside"),
    [
        ("Plains", None),
        ("Bala Ged Recovery // Bala Ged Sanctuary", ()),
        ("Grizzly Bears", ("creature",)),
        ("Murder", ("removal",)),
        ("Lightning Bolt", ("removal",)),
        ("Unsummon", ("removal",)),
        ("Diabolic Edict", ("removal",)),
        ("Ravenous Chupacabra", ("creature", "removal")),
        ("Divination", ("card draw",)),
        # none when the cells were learned: -X/-X, the library, artifacts alone, yours
        ("Last Gasp", ()),
        ("Griptide", ()),
        ("Disenchant", ()),
        ("Cloudshift", ()),
    ],
)
def test_the_groups_a_card_counts_in(name, beside):
    card = test_card(name)
    got = f.shape_groups(card)
    if beside is None:
        assert got == (0,)
        return
    assert got[0] == card["cmc"]
    groups = ("creature", "removal", "card draw")
    assert tuple(groups[g - 7] for g in got[1:]) == beside


def test_removal_is_near_the_class_the_shape_was_learned_on():
    gap = f.fit_shape()["meta"]["removal"]
    assert gap["points_a_deck_rms"] < 0.25  # the nearest rule the review found


def test_a_deck_of_41_is_read_as_41():
    held = ["Murder", "Divination", "Ravenous Chupacabra", "Mulldrifter"]
    whole, more = forty(*held), [*forty(*held), test_card("Grizzly Bears")]
    assert f.group_counts(whole) == (17, 0, 19, 2, 1, 1, 0, 21, 2, 2)
    gap = f.deck_fit(more, LIMITED).shape - f.deck_fit(whole, LIMITED).shape
    assert gap == pytest.approx(HAND["deck of 41"], abs=0.005)


def test_a_changeling_pays_one_line_whatever_the_deck_wants():
    line, adds, payoff = HAND["changeling"]
    shifter = "Woodland Changeling"
    assert f.usual(test_card(shifter))[TYPES] == pytest.approx(line, abs=1e-4)
    assert f.usual(test_card("Dwynen's Elite"))[TYPES] > payoff - 1e-4
    deck = forty("Dwynen's Elite", "Take Out the Trash", shifter)
    got = of(f.deck_fit(deck, LIMITED), shifter)
    assert got.kinds[TYPES] == pytest.approx(adds, abs=0.001)
    usually = f.usual_row(TYPES, "Changeling").supplier
    assert {(p.list, p.usually) for p in got.partners if p.kind == TYPES} == {
        ("Elf", usually),
        ("Raccoon", usually),
    }


def test_a_value_does_not_rest_on_where_the_line_lies(monkeypatch):
    """The ruling of 2026-12-23 (G715): a strength holds ``usual(card)`` and fit takes
    that same figure off, so with other usual partners a value moves by one constant."""
    decks = [
        forty("Ajani's Pridemate", "Foolish Fate", *SUPPLIERS),
        forty("Dwynen's Elite", "Take Out the Trash", "Woodland Changeling"),
        forty(LEGEND, LEGEND, "Murder"),
    ]

    def values():
        f.usual_row.cache_clear()
        f._place_worth.cache_clear()
        f.average_fit.cache_clear()
        zero = sum(f.average_fit(kind) for kind in f.fit_worths()["kinds"])
        fits = [f.deck_fit(deck, LIMITED).pairs for deck in decks]
        lines = [sum(sum(f.usual(c).values()) for c in deck) for deck in decks]
        return zero, fits, [a + b for a, b in zip(fits, lines, strict=True)]

    zero, fits, before = values()
    file = json.loads(json.dumps(f.fit_average_deck()))
    for lists in file["kinds"].values():
        for n, row in enumerate(lists.values(), 1):
            for key in ("pairs", "first", "last", "fed"):
                row[key] *= 1 + n
    with monkeypatch.context() as patch:
        patch.setattr(f, "fit_average_deck", lambda: file)
        zero_now, fits_now, after = values()
    values()
    moved = [a - b for a, b in zip(after, before, strict=True)]
    assert moved == pytest.approx([zero_now - zero] * 3, abs=1e-9)
    shifts = [a - b for a, b in zip(fits_now, fits, strict=True)]
    assert max(shifts) - min(shifts) > 0.1  # fit alone does rest on it


def test_a_card_of_no_kind_reads_its_shape_alone():
    # machinery: every real spell supplies some list
    blank = {"name": "Made-up Blank", "type_line": "Creature", "cmc": 3}
    got = f.deck_fit([*forty()[:-1], blank], LIMITED)
    card = of(got, "Made-up Blank")
    assert card.kinds == {}
    assert card.pairs == 0
    assert card.points == card.shape != 0


def test_the_average_deck_reads_nothing_in_every_kind():
    for kind, lists in f.fit_average_deck()["kinds"].items():
        each, first = f._worth(kind)
        left = f.average_fit(kind)
        for listed, row in lists.items():
            left += each * row["pairs"] + first * row["first"]
            left -= row["wants"] * f._place_worth(kind, listed, f.WANT)
            left -= row["supplies"] * f._place_worth(kind, listed, f.SUPPLY)
        assert left == pytest.approx(0, abs=1e-9), kind


def test_the_cards_fits_do_not_add_up_to_the_decks():
    got = f.deck_fit(forty("Ajani's Pridemate", "Foolish Fate", *SUPPLIERS), LIMITED)
    assert abs(sum(c.pairs for c in got.cards) - got.pairs) > 0.1


@pytest.mark.parametrize(
    ("board", "bears", "word"),
    [(BRAWL, 0, "alone"), (COMMANDER, 0, "alone"), (None, 0, "alone"), (LIMITED, 3, "40 to 42")],
)  # fmt: skip
def test_where_nothing_is_sized_the_pairs_are_named(board, bears, word):
    deck = [
        *forty("Ajani's Pridemate", *SUPPLIERS),
        *[test_card("Grizzly Bears")] * bears,
    ]
    got = f.deck_fit(deck, board)
    assert (got.points, of(got, "Ajani's Pridemate").points) == (None, None)
    assert word in got.word
    (life,) = [p for p in of(got, "Ajani's Pridemate").partners if p.kind == LIFE]
    assert life.side == f.WANT
    assert life.usually is None
    assert dict(life.names) == {"Healer's Hawk": 2, "Dazzling Angel": 1, "Tangled Skyline": 1}  # fmt: skip


@pytest.mark.parametrize("board", ["limited", "brawl", ""])
def test_the_readout_names_what_a_card_wants_and_what_it_brings(board):
    deck = forty("Ajani's Pridemate", *SUPPLIERS)
    records = list({c["name"]: c for c in deck}.values())
    block = vr.deck_values(records, board, fit_deck=deck)
    said = block["markdown"]
    sized = board == "limited"
    usual = ", usually 6" if sized else ""
    names = "Healer's Hawk x2, Dazzling Angel, Tangled Skyline"
    whole = f"4 cards here gain life for it{usual} ({names})"
    assert whole in said.replace("Dazzling Angel, Healer's Hawk x2", "Healer's Hawk x2, Dazzling Angel")  # fmt: skip
    assert "it gains life for 1 card here (Ajani's Pridemate)" in said
    assert ("fit +" in said or "fit -" in said) == sized
    assert (block["fit"]["points"] is None) != sized
    assert ("usually" in json.dumps(block["cards"] + [block["fit"]])) == sized
    assert ", usually" in said if sized else ", usually" not in said
    assert "PROVISIONAL" not in said


@pytest.mark.parametrize(
    ("copies", "words"),
    [
        (2, "a second copy is here: you keep one"),
        (3, "3 copies are here: you keep one"),
    ],
)
def test_the_readout_says_a_second_legend_is_a_harm(copies, words):
    deck = forty(*[LEGEND] * copies)
    (card,) = [c for c in f.deck_fit(deck, LIMITED).cards if c.name == LEGEND]
    said = vr.fit_cell(card)
    assert words in said
    assert f"{words} (" not in said  # its own name again says nothing
    assert f"{words}, usually" not in said


def test_every_kind_is_said_in_plain_words():
    """No name of our own table ("go wide", "creatures there") is on the readout."""
    kinds = w.fit_kinds()["kinds"]
    for kind in kinds:
        for listed in ["Elf"] if "lists" in kind else [kind.get("list", "")]:
            for side in (f.WANT, f.SUPPLY):
                for copies in (1, 2):
                    if kind["kind"] == CLASH and side == f.SUPPLY:
                        continue
                    who = (("Made-up Card", copies),)
                    partners = f.Partners(kind["kind"], listed, side, who, None)
                    said = vr._partners_said(partners)
                    assert "{" not in said
                    assert not any(k in said for k in ("go wide", "there", "(cards)"))
    assert list(f._read("fit_words.json")["kinds"]) == list(
        dict.fromkeys(k["kind"] for k in kinds)
    )
    held = f.Partners("a keyword", "DoubleStrike", f.WANT, (("X", 1),), None)
    assert vr._partners_said(held) == "1 card here has double strike for it (X)"


def test_the_module_types_no_number_but_0_and_1():
    tree = ast.parse(Path(f.__file__).read_text(encoding="utf-8"))
    numbers = {
        n.value
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and isinstance(n.value, int | float)
    }
    assert numbers <= {0, 1}


def test_nothing_the_tuner_decides_by_reads_the_fit():
    """The value readout alone imports it, and the tune imports the readout inside its
    ``values`` arm (``test_value_readout`` holds the tune to that)."""
    readers = set()
    for path in SRC.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom):
                names = [f"{node.module}.{a.name}" for a in node.names] + [node.module or ""]  # fmt: skip
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            else:
                continue
            if any(n.endswith("links.fit") for n in names):
                readers.add(path.name)
    assert readers == {"value_readout.py"}
