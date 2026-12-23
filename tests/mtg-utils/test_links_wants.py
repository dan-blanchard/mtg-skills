"""What a card wants and supplies (``links/wants.py``), on real cards: the pairing
test's lists, both ways (ADR-0073's amendment "the wants and the supplies")."""

import ast
import hashlib
from pathlib import Path

import pytest

from mtg_utils._analysis.links import wants as w
from mtg_utils.testkit import test_card

SRC = Path(w.__file__).parents[2]
TABLE = SRC / "data" / "fit_kinds.json"
#: sha256 of data/fit_kinds.json, written by hand (its ``written_by``)
TABLE_SHA256 = "9b310d715e893b8b2bb7c44fdf7a1a6ab8345c72ceff008c94163078c2ab806e"


def stands_in(name):
    return {(e.kind, e.list, e.role) for e in w.kind_lists(test_card(name))}


@pytest.mark.parametrize(
    ("name", "kind", "listed", "role"),
    [
        ("Healer's Hawk", "life gained", "", "supply"),
        ("Dazzling Angel", "life gained", "", "supply"),
        ("Ajani's Pridemate", "life gained", "", "want"),
        ("Foolish Fate", "life gained", "", "want"),
        ("Tangled Skyline", "life gained", "", "supply"),
        ("Dwynen's Elite", "a creature kind", "Elf", "want"),
        ("Dwynen's Elite", "a creature kind", "Warrior", "supply"),
        ("Llanowar Elves", "a creature kind", "Elf", "supply"),
        ("Llanowar Elves", "mana for X", "", "supply"),
        ("Take Out the Trash", "a creature kind", "Raccoon", "want"),
        ("Outlaws' Merriment", "a creature kind", "Human", "supply"),
        ("Thraben Inspector", "artifacts", "", "supply"),
        ("Terrapact Intimidator", "artifacts", "", "supply"),
        ("Óin the Brave", "artifacts", "", "want"),
        ("Hand That Feeds", "graveyard counted", "cards", "want"),
        ("Gnarlwood Dryad", "graveyard counted", "cards", "want"),
        ("Huskburster Swarm", "graveyard counted", "creature cards", "want"),
        (
            "Frantic Firebolt",
            "graveyard counted",
            "instants and sorceries",
            "want",
        ),
        ("Murder", "graveyard counted", "instants and sorceries", "supply"),
        ("Tablet of Discovery", "instants and sorceries", "", "want"),
        ("Glorious Anthem", "go wide", "", "want"),
        ("Village Rites", "sacrifice a creature", "", "want"),
        ("Young Wolf", "sacrifice a creature", "", "supply"),
        ("Vengeful Bloodwitch", "its own death", "", "want"),
        ("Feign Death", "its own death", "", "supply"),
        ("Badgermole Cub", "its own death", "", "supply"),
        ("Fireball", "mana for X", "", "want"),
        ("Starfighter Pilot", "tapped creatures", "", "want"),
        ("Monastery Swiftspear", "noncreature spells", "", "want"),
        ("Lord Skitter's Blessing", "equipped or enchanted", "", "want"),
        ("Dead Weight", "equipped or enchanted", "", "supply"),
        ("Unable to Scream", "equipped or enchanted", "", "supply"),
        ("Alpharael, Stonechosen", "the same legendary twice", "*", "want"),
        ("Alpharael, Stonechosen", "the same legendary twice", "*", "supply"),
        # mills its own library as it enters and as it dies
        ("Stitcher's Supplier", "graveyard counted", "cards", "supply"),
        # sacrifices a creature of yours, whose card then lies there
        ("Village Rites", "graveyard counted", "creature cards", "supply"),
        ("Murder", "instants and sorceries", "", "supply"),
        ("Murder", "noncreature spells", "", "supply"),
        # its size is the number of your creatures
        ("Crusader of Odric", "creatures there", "", "want"),
        # a creature with no text
        ("Grizzly Bears", "creatures there", "", "supply"),
        # two Soldier tokens
        ("Raise the Alarm", "go wide", "", "supply"),
        # pumps itself by sacrificing an artifact
        ("Atog", "sacrifice an artifact", "", "want"),
        # its Clue
        ("Thraben Inspector", "sacrifice an artifact", "", "supply"),
        # draws by tapping a Wizard of yours
        ("Azami, Lady of Scrolls", "tapped creatures", "", "supply"),
        # an Equipment
        ("Bonehoard", "equipped or enchanted", "", "supply"),
    ],
)
def test_a_card_stands_in_the_list(name, kind, listed, role):
    assert (kind, name if listed == "*" else listed, role) in stands_in(name)


@pytest.mark.parametrize(
    ("name", "kind", "role"),
    [
        ("Healer's Hawk", "life gained", "want"),
        ("Dwynen's Elite", "go wide", "want"),
        ("Llanowar Elves", "a creature kind", "want"),
        # a legendary, a Saga: the storied want is on artifacts, no legendary list
        ("Óin the Brave", "artifacts", "supply"),
        # "if two or more nonland permanents left": the void counts no graveyard
        ("Alpharael, Stonechosen", "graveyard counted", "want"),
        # the opponents' graveyards
        ("Consuming Aberration", "graveyard counted", "want"),
        ("Bloodchief Ascension", "graveyard counted", "want"),
        # a type for creature cards wherever they are: no count of a graveyard
        ("Leyline of Transformation", "graveyard counted", "want"),
        ("Huskburster Swarm", "creatures there", "want"),
        # bargain is a kind of its own, no outlet (CR 702.166a)
        ("Torch the Tower", "sacrifice an artifact", "want"),
        # an opponent's casts
        ("The Queen of Dale", "noncreature spells", "want"),
        # a copy of an ability is a copy of no spell
        ("Mirror-Shield Hoplite", "instants and sorceries", "want"),
        # an Aura that locks or removes
        ("Pacifism", "equipped or enchanted", "supply"),
        ("Sheltered by Ghosts", "equipped or enchanted", "supply"),
        # its own bearer's colour
        ("Ray of Frost", "equipped or enchanted", "want"),
        # the life goes to the exiled creature's controller
        ("Swords to Plowshares", "life gained", "supply"),
        # no creature type: it destroys an artifact and makes nothing
        ("Shatter", "a creature kind", "supply"),
        # an artifact to destroy, not one of yours to have
        ("Shatter", "artifacts", "want"),
        ("Grizzly Bears", "instants and sorceries", "supply"),
        ("Grizzly Bears", "noncreature spells", "supply"),
        # a token maker that is no creature itself
        ("Raise the Alarm", "creatures there", "supply"),
        ("Grizzly Bears", "go wide", "supply"),
        ("Grizzly Bears", "sacrifice a creature", "supply"),
        ("Grizzly Bears", "sacrifice an artifact", "supply"),
        ("Torch the Tower", "sacrifice a creature", "want"),
        # another nontoken creature's death, not its own
        ("Harvester of Souls", "its own death", "want"),
        # the targeted player sacrifices, not you by name
        ("Diabolic Edict", "its own death", "supply"),
        # "X" in its text is its devotion, not an X you pay
        ("Gray Merchant of Asphodel", "mana for X", "want"),
        ("Grizzly Bears", "mana for X", "supply"),
        # taps an opponent's creature
        ("Frost Lynx", "tapped creatures", "want"),
        # sacrifices, taps nothing
        ("Village Rites", "tapped creatures", "supply"),
        ("Grizzly Bears", "the same legendary twice", "supply"),
        ("Grizzly Bears", "the same legendary twice", "want"),
        # "if you control no Snakes" asks for none of them
        ("Ophiomancer", "a creature kind", "want"),
        # a party is a group, never four lists of one type each (CR 700.8)
        ("Thwart the Grave", "a creature kind", "want"),
    ],
)
def test_a_card_does_not_stand_in_the_list(name, kind, role):
    # invariant: a base without the module fails every test here on the import
    entries = stands_in(name)
    assert entries
    assert (kind, role) not in {(k, r) for k, _, r in entries}


@pytest.mark.parametrize(
    ("name", "kind", "listed", "role"),
    [
        # an instant or sorcery of mana value three is no cheap card to discard
        ("Divination", "graveyard counted", "cards", "supply"),
        # the opponents mill, not you
        ("Ruin Crab", "graveyard counted", "cards", "supply"),
        ("Grizzly Bears", "graveyard counted", "creature cards", "supply"),
        ("Grizzly Bears", "graveyard counted", "instants and sorceries", "supply"),
        ("Stitcher's Supplier", "graveyard counted", "creature cards", "want"),
    ],
)
def test_a_card_stands_in_no_such_list(name, kind, listed, role):
    # invariant: a base without the module fails every test here on the import
    entries = stands_in(name)
    assert entries
    assert (kind, listed, role) not in entries


def test_a_creature_that_brings_itself_back_is_not_used_from_the_graveyard():
    """Undying returns it by its own death (CR 702.93a): no use of the card from
    the graveyard."""
    wolf = test_card("Young Wolf")
    wants = w.card_want_links(wolf)
    assert (w.DIES, w.ITSELF) in {(x.event, x.about) for x in wants}
    assert w.RETURNS not in {x.form for x in wants}
    assert w.COMES_BACK not in {x.thing for x in w.card_supply_links(wolf)}


def test_a_land_stands_in_no_list():
    assert not stands_in("Evolving Wilds")


def test_the_facts_a_link_carries():
    hand = [
        x
        for x in w.card_want_links(test_card("Hand That Feeds"))
        if x.event == w.GRAVEYARD
    ]
    assert {(x.form, x.thing, x.whose) for x in hand} == {(w.IF, w.CARD, w.YOURS)}
    trash = w.card_want_links(test_card("Take Out the Trash"))
    assert (w.IF, w.HAVE, "Raccoon", w.YOURS) in {
        (x.form, x.event, x.thing, x.whose) for x in trash
    }
    pilot = w.card_want_links(test_card("Starfighter Pilot"))
    assert (w.WATCH, w.BECOMES_TAPPED, w.ITSELF) in {
        (x.form, x.event, x.about) for x in pilot
    }
    aberration = w.card_want_links(test_card("Consuming Aberration"))
    assert {x.whose for x in aberration if x.event == w.GRAVEYARD} == {w.THEIRS}


def test_a_changeling_supplies_every_type():
    # CR 702.73a
    assert ("a creature kind", w.CHANGELING, "supply") in stands_in(
        "Woodland Changeling"
    )


def test_every_row_of_the_table_names_what_the_module_knows():
    table = w.fit_kinds()
    assert len({k["kind"] for k in table["kinds"]}) == 15
    literals = {
        node.value
        for node in ast.walk(ast.parse(Path(w.__file__).read_text(encoding="utf-8")))
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }
    # the events ``reads.trigger_def_event`` spells and the module hands on
    handed_on = {"attacks", "deals_damage", "discarded", "becomes_target"}
    for kind in table["kinds"]:
        assert kind["supplies"]
        for row in kind["wants"]:
            assert set(row.get("forms", ())) <= set(w.FORMS)
            assert row.get("about", w.OTHERS) in (w.OTHERS, w.ITSELF, w.BEARER)
            assert set(row["events"]) <= literals | handed_on
        for row in kind["supplies"]:
            assert row["how"] in w.HOWS
            assert set(row.get("things", ())) <= literals | {"Food", "Treasure"}


def test_the_table_is_pinned():
    # invariant: a base without the table fails every test here on the import
    assert hashlib.sha256(TABLE.read_bytes()).hexdigest() == TABLE_SHA256
    assert w.fit_kinds()["written_by"]


MODULE = "mtg_utils._analysis.links.wants"
#: the one place the module is named as a string: the persisted reads' key
NAMED_IN = ("card_reads.py", MODULE)


def _reads_the_wants(path: Path, source: str) -> bool:
    """Whether a module of ``mtg_utils`` imports the wants, in any form, or names
    the module in a string."""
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
            if "links.wants" in node.value and (path.name, node.value) != NAMED_IN:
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
        "import mtg_utils._analysis.links.wants",
        "from mtg_utils._analysis.links import waits, wants",
        "from mtg_utils._analysis.links.wants import kind_lists",
        "from .wants import kind_lists",
        "from . import wants",
        "from ..links import wants",
        'importlib.import_module("mtg_utils._analysis.links.wants")',
    ],
)
def test_every_form_of_import_is_seen(source):
    # invariant: machinery of the test below
    assert _reads_the_wants(SRC / "_analysis" / "links" / "made_up.py", source)


def test_nothing_reads_the_wants():
    """Facts only: no number, lane, label, row or coverage meter imports them; the
    linked pairs' count alone does (``links/pairs.py``, itself read by nothing)."""
    # invariant: true on a base without the module
    readers = {
        path.name
        for path in SRC.rglob("*.py")
        if _reads_the_wants(path, path.read_text(encoding="utf-8"))
    }
    assert readers <= {"pairs.py"}
