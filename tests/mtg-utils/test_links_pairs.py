"""A deck's linked pairs (``links/pairs.py``), by hand on real cards (ADR-0073's
amendment "the linked pairs a deck holds")."""

import ast
from pathlib import Path

import pytest

from mtg_utils._analysis.links import pairs as p
from mtg_utils._analysis.links import wants as w
from mtg_utils.testkit import snapshot_records, test_card

SRC = Path(p.__file__).parents[2]
MODULE = "mtg_utils._analysis.links.pairs"
LIFE = "life gained"
TYPES = "a creature kind"
CLASH = "the same legendary twice"


def deck(*names):
    return [test_card(name) for name in names]


def test_two_payoffs_and_five_suppliers_are_ten_pairs():
    got = p.linked_pairs(
        deck(
            "Ajani's Pridemate",
            "Foolish Fate",
            "Healer's Hawk",
            "Healer's Hawk",
            "Dazzling Angel",
            "Tangled Skyline",
            "Tangled Skyline",
        )
    )[LIFE]
    assert (got.pairs, got.wants, got.supplies) == (10, 2, 5)
    (listed,) = {row[1] for row in got.names}
    assert got.names == (
        (w.WANT, listed, "Ajani's Pridemate", 1),
        (w.WANT, listed, "Foolish Fate", 1),
        (w.SUPPLY, listed, "Dazzling Angel", 1),
        (w.SUPPLY, listed, "Healer's Hawk", 2),
        (w.SUPPLY, listed, "Tangled Skyline", 2),
    )


@pytest.mark.parametrize(("copies", "pairs"), [(1, 0), (2, 2), (3, 6)])
def test_copies_of_one_legendary_name_clash(copies, pairs):
    # each copy wants and supplies, and pairs with every copy but itself
    got = p.linked_pairs(deck(*["Alpharael, Stonechosen"] * copies))[CLASH]
    assert (got.pairs, got.wants, got.supplies) == (pairs, copies, copies)


def test_names_add_up_and_a_two_faced_card_is_named_by_its_front():
    got = p.linked_pairs(
        deck(*["Alpharael, Stonechosen"] * 2, *["Aang, Swift Savior"] * 2)
    )[CLASH]
    assert got.pairs == 4
    aang = "Aang, Swift Savior"
    assert (w.WANT, aang, aang, 2) in got.names


def test_one_name_spelled_two_ways_is_one_name(monkeypatch):
    # machinery: a deck list may spell one copy by its front face and one in full
    monkeypatch.setattr(
        p,
        "kind_lists",
        lambda card: (
            w.KindEntry(CLASH, card["name"], w.WANT),
            w.KindEntry(CLASH, card["name"], w.SUPPLY),
        ),
    )
    spelled = [{"name": "Made-up Hero"}, {"name": "Made-up Hero // Made-up Villain"}]
    assert p.linked_pairs(spelled)[CLASH].pairs == 2


def test_copies_of_one_payoff_never_pair_with_each_other():
    # an Elf that wants another Elf: the lists hold it as a want alone, so W x S
    got = p.linked_pairs(deck("Dwynen's Elite", "Dwynen's Elite"))[TYPES]
    assert (got.pairs, got.wants) == (0, 2)


def test_only_the_cards_that_feed_a_payoff_here_are_named():
    # the Hawk is a Bird nobody wants: it supplies some list, and feeds nobody
    got = p.linked_pairs(deck("Dwynen's Elite", "Llanowar Elves", "Healer's Hawk"))
    assert got[TYPES].names == (
        (w.WANT, "Elf", "Dwynen's Elite", 1),
        (w.SUPPLY, "Elf", "Llanowar Elves", 1),
    )
    assert got[TYPES].supplies > 1


def test_a_changeling_supplies_whether_or_not_a_type_is_wanted(monkeypatch):
    got = p.linked_pairs(deck("Woodland Changeling"))[TYPES]
    assert (got.pairs, got.supplies, got.names) == (0, 1, ())
    # machinery: every real one prints a type besides, which is a list of its own
    every = w.KindEntry(TYPES, w.CHANGELING, w.SUPPLY)
    monkeypatch.setattr(p, "kind_lists", lambda _card: (every,))
    assert p.linked_pairs([{"name": "Made-up Shifter"}])[TYPES].supplies == 1


def test_a_deck_with_no_payoff_has_no_pairs():
    got = p.linked_pairs(deck("Healer's Hawk", "Healer's Hawk", "Grizzly Bears"))
    assert [k for k, v in got.items() if v.pairs] == []
    assert got[LIFE].supplies == 2


def test_every_kind_of_the_table_is_read_and_an_empty_deck_holds_none():
    got = p.linked_pairs([])
    assert list(got) == list(dict.fromkeys(k["kind"] for k in w.fit_kinds()["kinds"]))
    assert {(v.pairs, v.wants, v.supplies, v.names) for v in got.values()} == {
        (0, 0, 0, ())
    }


def test_a_singleton_deck_of_a_hundred_legends_has_no_clash():
    legends = {}
    for record in snapshot_records():
        front, _, _ = record["name"].partition(" // ")
        types = record.get("type_line", "").partition(" // ")[0]
        if "Legendary" in types and "Land" not in types:
            legends.setdefault(front, record["name"])
    cards = deck(*[legends[front] for front in sorted(legends)][:100])
    got = p.linked_pairs(cards)[CLASH]
    assert len(cards) == 100
    assert (got.pairs, got.wants, got.supplies) == (0, 100, 100)


def test_a_changeling_supplies_each_type_the_deck_wants():
    # one want of Elves and one of Raccoons: a pair with each (CR 702.73a)
    got = p.linked_pairs(
        deck("Dwynen's Elite", "Take Out the Trash", "Woodland Changeling")
    )[TYPES]
    assert (got.pairs, got.supplies) == (2, 2)
    fed = {row[1] for row in got.names if row[2] == "Woodland Changeling"}
    assert fed == {"Elf", "Raccoon"}


def test_the_names_stand_in_the_order_of_their_lists_not_of_the_deck():
    # the Raccoons' payoff is the deck's first card; the Elves' list still comes first
    got = p.linked_pairs(
        deck("Take Out the Trash", "Dwynen's Elite", "Woodland Changeling")
    )[TYPES]
    assert [row[1] for row in got.names if row[0] == w.WANT] == ["Elf", "Raccoon"]


def test_a_kinds_pairs_are_summed_over_its_lists():
    # the Elf list: one want, the Elves (1 pair); the Raccoon list: one want, the
    # changeling (1); the changeling also supplies the Elf list (1)
    got = p.linked_pairs(
        deck(
            "Dwynen's Elite",
            "Llanowar Elves",
            "Take Out the Trash",
            "Woodland Changeling",
        )
    )[TYPES]
    assert got.pairs == 3


def test_a_changeling_supplies_no_type_it_wants(monkeypatch):
    # machinery: no real changeling wants a creature type, so the lists are made up
    lists = {
        "Made-up Shifter": (
            w.KindEntry(TYPES, "Elf", w.WANT),
            w.KindEntry(TYPES, w.CHANGELING, w.SUPPLY),
        ),
        "Made-up Chief": (w.KindEntry(TYPES, "Goblin", w.WANT),),
    }
    monkeypatch.setattr(p, "kind_lists", lambda card: lists[card["name"]])
    one = {"name": "Made-up Shifter"}
    # alone it pairs with nothing: its one want is the type it does not supply
    assert p.linked_pairs([one])[TYPES].pairs == 0
    # two copies: still no Elf supplier; the Goblin want counts both
    assert p.linked_pairs([one, one, {"name": "Made-up Chief"}])[TYPES].pairs == 2


def test_every_list_a_card_stands_in_is_counted_wanted_or_not():
    # a Bird nobody wants is a list of one supplier and no pair
    got = p.linked_pairs(deck("Dwynen's Elite", "Llanowar Elves", "Healer's Hawk"))
    lists = {listed: rest for listed, *rest in got[TYPES].lists}
    assert lists["Elf"] == [1, 1, 1]
    assert lists["Bird"] == [0, 1, 0]


def test_the_module_types_no_number_but_0_and_1():
    tree = ast.parse(Path(p.__file__).read_text(encoding="utf-8"))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, int | float)
    }
    assert numbers <= {0, 1}


def _imports_the_pairs(path: Path, source: str) -> bool:
    """Whether a module of ``mtg_utils`` imports the linked pairs, in any form, or
    names the module in a string."""
    package = list(path.relative_to(SRC.parent).parent.parts)
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            named = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = package[: len(package) - node.level + 1] if node.level else []
            base += node.module.split(".") if node.module else []
            named = [".".join(base)]
            named += [".".join([*base, a.name]) for a in node.names]
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if "links.pairs" in node.value:
                return True
            continue
        else:
            continue
        if MODULE in named:
            return True
    return False


@pytest.mark.parametrize(
    "source",
    [
        "import mtg_utils._analysis.links.pairs",
        "from mtg_utils._analysis.links import waits, pairs",
        "from mtg_utils._analysis.links.pairs import linked_pairs",
        "from .pairs import linked_pairs",
        "from . import pairs",
        "from ..links import pairs",
        'importlib.import_module("mtg_utils._analysis.links.pairs")',
    ],
)
def test_every_form_of_import_is_seen(source):
    # invariant: machinery of the test below
    assert _imports_the_pairs(SRC / "_analysis" / "links" / "made_up.py", source)


def test_the_fit_number_alone_reads_the_linked_pairs():
    """Counts only: no lane, label, row, coverage meter or other number does."""
    readers = [
        path.name
        for path in SRC.rglob("*.py")
        if _imports_the_pairs(path, path.read_text(encoding="utf-8"))
    ]
    assert readers == ["fit.py"]
