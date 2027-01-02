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
TABLE_SHA256 = "0ee09062808e61abb3325c7c3cfba131c8a030e0a2ee25b7dc841ee0fc795bf1"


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
        ("Óin the Brave", "artifacts", "enduring story", "want"),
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
        ("Fireball", "mana for X", "", "want"),
        ("Starfighter Pilot", "tapped creatures", "", "want"),
        ("Monastery Swiftspear", "noncreature spells", "", "want"),
        ("Lord Skitter's Blessing", "equipped or enchanted", "one attached", "want"),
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
        ("Bonehoard", "equipped or enchanted", "one attached", "supply"),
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
    assert w.WORKS_THERE not in {x.thing for x in w.card_supply_links(wolf)}


@pytest.mark.parametrize(
    ("name", "on_yours", "you_get"),
    [
        ("Izzet Generatorium", False, True),
        ("Aether Refinery", False, True),
        ("Winding Constrictor", True, True),
        ("Hardened Scales", True, False),
    ],
)
def test_more_counters_for_you_want_no_counters_on_yours(name, on_yours, you_get):
    """ "If you would get one or more {E}": a counter of a player, on no permanent (CR
    107.14)."""
    assert (("+1/+1 counters", "want") in {(k, r) for k, _, r in stands_in(name)}) == (
        on_yours
    )
    bettered = {
        x.event for x in w.card_want_links(test_card(name)) if x.form == w.HELPS
    }
    assert (w.COUNTERS_YOU_GET in bettered) == you_get
    assert (w.COUNTERS in bettered) == on_yours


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


#: phase's own type words the table names and the module hands on
HANDED_THINGS = {
    "Food",
    "Treasure",
    "Lander",
    "Saga",
    "Adventure",
    "Clue",
    "Role",
    "Mount",
    "Lesson",
    "Room",
    "Enchantment",
    "Assassin",
    "Mercenary",
    "Pirate",
    "Rogue",
    "Warlock",
}


def test_every_row_of_the_table_names_what_the_module_knows():
    table = w.fit_kinds()
    assert len({k["kind"] for k in table["kinds"]}) == 38
    literals = {
        node.value
        for node in ast.walk(ast.parse(Path(w.__file__).read_text(encoding="utf-8")))
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }
    # the events ``reads.trigger_def_event`` spells and the module hands on
    handed_on = {"attacks", "deals_damage", "discarded", "becomes_target"}
    handed_on |= {"fullyunlock", "turnfaceup", "becomes_blocked"}
    handed_on |= {"tapsformana"}  # a tap of your artifact token for mana
    for kind in table["kinds"]:
        assert kind["supplies"]
        for row in kind["wants"]:
            assert set(row.get("forms", ())) <= set(w.FORMS)
            assert row.get("about", w.OTHERS) in (w.OTHERS, w.ITSELF, w.BEARER)
            assert set(row["events"]) <= literals | handed_on
        for row in kind["supplies"]:
            assert row["how"] in w.HOWS
            assert set(row.get("things", ())) <= literals | HANDED_THINGS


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


# invariant: who may read the lists is held here, in the test, and in no module
def test_nothing_the_tuner_decides_by_reads_the_wants():
    """No other number, lane, label, row or coverage meter imports them: the linked
    pairs' count (``links/pairs.py``) and the fit number, whose ``usual(card)`` is a sum
    over a card's own lists (``links/fit.py``, read by the value readout alone:
    ``test_links_fit``). The marks of a card's own counts (``links/own_counts.py``) may:
    they say who sets a line off for the program that writes the counts, and a number
    takes the mark from the file (the test below)."""
    readers = {
        path.name
        for path in SRC.rglob("*.py")
        if _reads_the_wants(path, path.read_text(encoding="utf-8"))
    }
    assert readers <= {"pairs.py", "fit.py", "own_counts.py"}


def _reached(path: Path, *names: str) -> set[str]:
    """Every name the module's functions ``names`` use, and those that they call."""
    body = ast.parse(path.read_text(encoding="utf-8")).body
    said = {
        node.name: {
            n.id
            for n in ast.walk(node)
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
        }
        for node in body
        if isinstance(node, (ast.FunctionDef, ast.ClassDef))
    }
    reached, more = set(), set(names)
    while more:
        reached |= more
        more = {n for one in more for n in said.get(one, ())} - reached
    return reached


# invariant: true before; it holds what lets the module into the test above
def test_a_number_that_reads_own_counts_reads_no_wants():
    """What a number asks of a card's own counts never comes to the marks' reading of
    the lists; the writing program's calls do."""
    module = SRC / "_analysis" / "links" / "own_counts.py"
    asked = _reached(module, "of", "stay", "use", "on", "level")
    assert {"_use_at", "_of_the_unit", "Use"} <= asked
    assert not asked & {"wants", "mark", "_mark_at", "lines"}
    assert all("wants" in _reached(module, name) for name in ("mark", "lines"))


def _calls_a_writing_call(source: str) -> bool:
    """Whether a module's source names own_counts' ``mark`` or ``lines``."""
    tree = ast.parse(source)
    imports = [n for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
    known = {
        a.asname or a.name
        for node in imports
        for a in node.names
        if a.name == "own_counts"
    }
    return any(
        (node.module or "").endswith("own_counts")
        and any(a.name in ("mark", "lines") for a in node.names)
        for node in imports
    ) or any(
        isinstance(node, ast.Attribute)
        and node.attr in ("mark", "lines")
        and isinstance(node.value, ast.Name)
        and node.value.id in known
        for node in ast.walk(tree)
    )


# invariant: none did; a family that called one would read the wants unseen
def test_no_number_calls_the_writing_programs_calls():
    assert _calls_a_writing_call(
        "from mtg_utils._analysis.links import own_counts as oc\noc.mark(card, unit)"
    )
    assert _calls_a_writing_call("from .own_counts import lines")
    assert not [
        path.name
        for path in SRC.rglob("*.py")
        if path.name != "own_counts.py"
        and _calls_a_writing_call(path.read_text(encoding="utf-8"))
    ]


#: The corrections of the lists (the amendment "the lists corrected, and twenty-three
#: kinds more"), each on a card a lazy reading gets wrong: in, or not in.


@pytest.mark.parametrize(
    ("name", "kind", "listed", "role", "held"),
    [
        ("Bandit's Talent", "graveyard counted", "cards", "supply", False),
        ("Bonebind Orator", "sacrifice a creature", "", "supply", True),
        (
            "Hearth Elemental // Stoke Genius",
            "graveyard counted",
            "cards",
            "want",
            False,
        ),
        (
            "Hearth Elemental // Stoke Genius",
            "graveyard counted",
            "cards with an Adventure",
            "want",
            True,
        ),
        (
            "Callous Sell-Sword // Burn Together",
            "graveyard counted",
            "cards with an Adventure",
            "supply",
            True,
        ),
        (
            "Callous Sell-Sword // Burn Together",
            "sacrifice a creature",
            "",
            "want",
            True,
        ),
        (
            "Sheltered by Ghosts",
            "equipped or enchanted",
            "one attached",
            "supply",
            False,
        ),
        ("Pacifism", "equipped or enchanted", "one attached", "supply", False),
        ("Ledger Shredder", "graveyard counted", "cards", "supply", True),
        ("Topiary Panther", "graveyard counted", "creature cards", "supply", True),
        ("Burglar Rat", "graveyard counted", "cards", "supply", False),
        ("Ruin-Lurker Bat", "graveyard counted", "cards", "want", True),
        ("Tainted Indulgence", "graveyard counted", "cards", "want", True),
        ("Caustic Exhale", "a creature kind", "Dragon", "want", True),
        ("Yip Yip!", "a creature kind", "Ally", "want", True),
        ("Veteran Cathar", "a creature kind", "Human", "want", True),
        ("True-Faith Censer", "a creature kind", "Human", "want", True),
        ("Temperamental Oozewagg", "creatures there", "", "want", False),
        ("Tetsuko Umezawa, Fugitive", "creatures there", "", "want", False),
        ("Laughing Jasper Flint", "creatures there", "", "want", False),
        ("Beza, the Bounding Spring", "creatures there", "", "want", False),
        ("Practiced Offense", "creatures there", "", "want", True),
        ("Practiced Offense", "go wide", "", "want", True),
        ("Contagion Engine", "creatures there", "", "want", False),
        ("Rooftop Nuisance", "instants and sorceries", "", "want", False),
        ("Rooftop Nuisance", "instants and sorceries", "", "supply", True),
        ("Ertha Jo, Frontier Mentor", "instants and sorceries", "", "want", False),
        ("Thalia, Guardian of Thraben", "noncreature spells", "", "want", False),
        ("Paradise Druid", "tapped creatures", "", "want", False),
        ("Anafenza, the Foremost", "tapped creatures", "", "want", True),
        ("Survey Mechan", "life gained", "", "supply", True),
        ("Case of the Uneaten Feast", "life gained", "", "want", True),
        ("Fell Stinger", "sacrifice a creature", "", "want", True),
        ("Famished Worldsire", "sacrifice a creature", "", "want", False),
        ("Sheoldred, Whispering One", "sacrifice a creature", "", "want", False),
        ("Galactic Wayfarer", "mana for X", "", "supply", True),
        ("Skittering Surveyor", "mana for X", "", "supply", False),
        ("Masked Bandits", "mana for X", "", "supply", False),
        # lands that "have {T}: Add one mana of any color": the land drop's own mana
        ("Wrenn and Realmbreaker", "mana for X", "", "supply", False),
        ("Dead Weight", "equipped or enchanted", "Aura", "supply", True),
        ("Dead Weight", "equipped or enchanted", "Equipment", "supply", False),
        ("Tanglespan Lookout", "equipped or enchanted", "Aura", "want", True),
        ("Óin the Brave", "artifacts", "", "want", False),
    ],
)
def test_a_corrected_list(name, kind, listed, role, held):
    assert ((kind, listed, role) in stands_in(name)) is held


ANY_CREATURE = "any creature, by an instant or sorcery"
MANA_SPENT = "mana spent on a spell"


#: The twenty-three kinds more: in on a side, or not in.


@pytest.mark.parametrize(
    ("name", "kind", "listed", "role", "held"),
    [
        ("Emrakul's Messenger", "cards drawn", "", "want", True),
        ("Force Away", "cards drawn", "", "supply", True),
        ("Faerie Mastermind", "cards drawn", "", "want", False),
        ("Llanowar Elves", "creature spells", "", "supply", True),
        ("Murder", "creature spells", "", "supply", False),
        ("Raise the Alarm", "tokens", "", "supply", True),
        ("Llanowar Elves", "tokens", "", "supply", False),
        ("Force Away", "big creatures", "", "want", True),
        ("Trumpeting Carnosaur", "big creatures", "", "supply", True),
        ("Llanowar Elves", "big creatures", "", "supply", False),
        ("Hardened Scales", "+1/+1 counters", "", "want", True),
        ("Trap Essence", "+1/+1 counters", "", "supply", True),
        ("Down, Down to Goblin-town", "+1/+1 counters", "", "want", False),
        ("Healer's Hawk", "a keyword", "Flying", "supply", True),
        ("Llanowar Elves", "a keyword", "Flying", "supply", False),
        ("Tanglespan Lookout", "enchantments", "", "supply", False),
        ("Dead Weight", "enchantments", "", "supply", True),
        ("Hopeless Nightmare", "bargain", "", "supply", True),
        ("Murder", "bargain", "", "supply", False),
        ("Take Out the Trash", "crimes", "", "supply", True),
        ("District Guide", "crimes", "", "supply", False),
        ("Throw from the Saddle", "Mounts", "Mount", "want", True),
        ("Patchwork Banner", "Mounts", "Mount", "supply", False),
        ("Gran-Gran", "Lessons", "", "want", True),
        ("Hellspur Brute", "outlaws", "Outlaw", "want", True),
        ("Gastal Raider", "outlaws", "Outlaw", "supply", True),
        ("Llanowar Elves", "outlaws", "Outlaw", "supply", False),
        ("Force Away", "cards discarded", "", "supply", True),
        ("Burglar Rat", "cards discarded", "", "supply", False),
        ("Emberheart Challenger", "targeted by you", "", "want", True),
        ("Pawpatch Recruit", "targeted by you", "", "want", False),
        ("Essence Scatter", "targeted by you", "", "supply", False),
        ("Akroan Crusader", "targeted by you", "by a spell", "want", True),
        ("Snakeskin Veil", "targeted by you", "by a spell", "supply", True),
        ("Dog Walker", "face-down", "", "supply", True),
        ("Paranormal Analyst", "face-down", "", "want", True),
        ("Llanowar Elves", "face-down", "", "supply", False),
        ("Bill the Pony", "Foods", "Food", "want", True),
        ("Courier of Comestibles", "Foods", "Food", "supply", True),
        ("Cyclops Superconductor", "multicoloured", "", "supply", True),
        ("Eldrazi Repurposer", "multicoloured", "", "supply", False),
        ("Brazen Dwarf", "dice", "", "want", True),
        ("Barbarian Class", "dice", "", "want", True),
        ("Undead Sprinter", "cards leave your graveyard", "", "supply", True),
        ("Practiced Scrollsmith", "cards leave your graveyard", "", "supply", True),
        ("Llanowar Elves", "cards leave your graveyard", "", "supply", False),
        ("Blazing Bomb", "mana spent on a spell", "noncreature", "want", True),
        ("Deem Inferior", "mana spent on a spell", "noncreature", "supply", True),
        ("Smoky Lounge // Misty Salon", "rooms and eerie", "", "want", True),
        ("Eldrazi Repurposer", "graveyard counted", "cards", "supply", False),
        # an end, a rider and a target read anew (G680 and the names read in turn)
        ("Horobi, Death's Wail", "targeted by you", "", "want", False),
        ("Aim High", "targeted by you", "", "supply", True),
        ("Enter the Enigma", "targeted by you", "", "supply", True),
        ("Spontaneous Mutation", "targeted by you", "", "supply", False),
        ("Inkling Mascot", "targeted by you", ANY_CREATURE, "want", True),
        ("Inkling Mascot", "targeted by you", "by a spell", "want", False),
        ("Murder", "targeted by you", ANY_CREATURE, "supply", True),
        ("Essence Scatter", "targeted by you", ANY_CREATURE, "supply", False),
        ("Cooped Up", "crimes", "", "supply", True),
        ("Blade of the Swarm", "crimes", "", "supply", False),
        ("Embereth Veteran", "graveyard counted", "cards", "supply", True),
        ("Resonating Lute", "instants and sorceries", "", "want", True),
        ("Magmablood Archaic", MANA_SPENT, "instants and sorceries", "want", False),
        # a Siege's back is cast (CR 310.12b)
        (
            "Invasion of Lorwyn // Winnowing Forces",
            "creature spells",
            "",
            "supply",
            True,
        ),
    ],
)
def test_a_list_of_the_kinds_that_joined(name, kind, listed, role, held):
    assert ((kind, listed, role) in stands_in(name)) is held


# One card a mend: (name, kind, list, role, stands there).
@pytest.mark.parametrize(
    ("name", "kind", "listed", "role", "there"),
    [
        # a pump only helps: no crime; "target opponent sacrifices" is one (CR 700.13)
        ("Turn Inside Out", "crimes", "", "supply", False),
        ("Devour Flesh", "crimes", "", "supply", True),
        ("Hunted Bonebrute", "crimes", "", "supply", True),
        # a found card is no target
        (
            "Borough Backup",
            "targeted by you",
            "any creature, by an instant or sorcery",
            "supply",
            False,
        ),
        # a Role attached, a fighter of yours, a token's source are targets
        ("Witch's Mark", "targeted by you", "by a spell", "supply", True),
        ("Savage Punch", "targeted by you", "by a spell", "supply", True),
        ("Self-Reflection", "targeted by you", "by a spell", "supply", True),
        # as much mana as it asks
        ("Mardu Devotee", "mana for X", "", "supply", False),
        ("Temporal Cleansing", "a keyword", "Convoke", "supply", True),
        ("Badgermole", "its own death", "", "supply", False),
        # the split's other pile is buried from the library, not taken out of it
        ("Codecracker Hound", "graveyard counted", "cards", "supply", True),
        ("Codecracker Hound", "cards leave your graveyard", "", "supply", False),
        ("Buried Alive", "graveyard counted", "creature cards", "supply", True),
        ("Fortress Kin-Guard", "go wide", "", "supply", True),
        ("Gravedig", "tokens", "", "supply", True),
        ("Warbeast of Gorgoroth", "big creatures", "", "want", True),
        ("Titans' Vanguard", "multicoloured", "", "want", False),
        ("Bloodtithe Harvester", "tokens", "", "want", False),
        ("Illicit Masquerade", "+1/+1 counters", "", "want", False),
        ("Forced Fruition", "cards drawn", "", "supply", False),
        ("Run Over", "Mounts", "Mount", "want", True),
        ("Dragonstorm Globe", "a creature kind", "Dragon", "want", True),
        ("Cache Grab", "a creature kind", "Squirrel", "want", True),
        ("Spell Stutter", "a creature kind", "Faerie", "want", True),
        ("Moonlight Hunt", "a creature kind", "Wolf", "want", True),
        ("Turtle Van", "a creature kind", "Turtle", "want", True),
        ("Pugnacious Hammerskull", "a creature kind", "Dinosaur", "want", True),
        ("Fearless Swashbuckler", "a creature kind", "Pirate", "want", True),
        (
            "Saheeli's Lattice // Mastercraft Raptor",
            "a creature kind",
            "Dinosaur",
            "want",
            True,
        ),
        ("Tattered Ratter", "a creature kind", "Rat", "want", True),
    ],
)
def test_the_lists_after_a_second_reading(name, kind, listed, role, there):
    assert ((kind, listed, role) in stands_in(name)) is there


@pytest.mark.parametrize(
    ("name", "kind", "listed", "role", "there"),
    [
        ("Witch's Mark", "equipped or enchanted", "one attached", "supply", True),
        ("Monstrous Rage", "equipped or enchanted", "one attached", "supply", True),
        ("Spiteful Hexmage", "equipped or enchanted", "one attached", "supply", True),
        ("Diminisher Witch", "equipped or enchanted", "one attached", "supply", False),
        ("Witch's Mark", "equipped or enchanted", "Aura", "supply", True),
        ("Monstrous Rage", "equipped or enchanted", "Aura", "supply", True),
        ("Spiteful Hexmage", "equipped or enchanted", "Aura", "supply", True),
        ("Diminisher Witch", "equipped or enchanted", "Aura", "supply", False),
        ("Dáin Ironfoot", "equipped or enchanted", "Equipment", "supply", True),
        (
            "Iron Hills Blacksmith",
            "equipped or enchanted",
            "one attached",
            "supply",
            True,
        ),
        ("Dead Weight", "equipped or enchanted", "one attached", "supply", False),
        ("Unable to Scream", "equipped or enchanted", "one attached", "supply", False),
        ("Dead Weight", "equipped or enchanted", "Aura", "supply", True),
        ("Watery Grasp", "tap your creatures: convoke", "", "want", False),
        ("Waterbending Lesson", "tap your creatures: convoke", "", "want", False),
        ("Valor's Flagship", "tap your creatures: convoke", "", "want", False),
        ("Krumar Initiate", "mana for X", "", "want", True),
        ("Halo Forager", "mana for X", "", "want", True),
        ("Crashing Wave", "mana for X", "", "want", True),
        ("Sphere of Safety", "mana for X", "", "want", False),
        ("Mayhem Patrol", "its own death", "", "want", True),
        ("Caldaia Strongarm", "its own death", "", "want", True),
        ("Llanowar Elves", "its own death", "", "want", False),
        ("Shire Shirriff", "tokens", "", "want", True),
        ("Hardened Tactician", "tokens", "", "want", True),
        ("Diminisher Witch", "tokens", "", "want", False),
        ("Final Vengeance", "enchantments", "", "want", True),
        ("Popular Egotist", "enchantments", "", "want", True),
        ("Diminisher Witch", "enchantments", "", "want", False),
        ("Kishla Skimmer", "cards leave your graveyard", "", "want", True),
        ("Along the Crooked Way", "cards leave your graveyard", "", "want", True),
        ("Dreadhound", "cards leave your graveyard", "", "want", False),
        ("Hermitic Herbalist", "Lessons", "", "want", True),
        ("Sparring Dummy", "Lessons", "", "want", True),
        ("Serpent of the Pass", "Lessons", "", "want", True),
        ("Master Piandao", "Lessons", "", "want", False),
        ("Molten Note", "go wide", "", "want", True),
        ("Unswerving Sloth", "go wide", "", "want", True),
        ("Nature's Will", "go wide", "", "want", False),
        ("Deep Analysis", "crimes", "", "supply", False),
        ("Mathemagics", "crimes", "", "supply", False),
        ("Sign in Blood", "crimes", "", "supply", True),
        ("Take for a Ride", "crimes", "", "want", True),
        ("Ragamuffin Raptor", "Foods", "Food", "want", False),
        # each event of a trigger that names several; a base power of nothing is no gift
        ("Dreadhound", "graveyard counted", "creature cards", "want", True),
        ("Syr Konrad, the Grim", "graveyard counted", "creature cards", "want", True),
        ("Metamorphic Blast", "crimes", "", "supply", True),
        ("Metamorphic Blast", "targeted by you", "", "supply", False),
    ],
)
def test_the_lists_after_a_blind_check(name, kind, listed, role, there):
    assert ((kind, listed, role) in stands_in(name)) is there


@pytest.mark.parametrize(
    ("name", "kind", "listed", "role", "there"),
    [
        # mana spent over a turn (CR 700.14), and spells of mana value 6 or more
        ("Bakersbane Duo", "mana spent on a spell", "any mv:GE:4", "want", True),
        ("Roughshod Duo", "mana spent on a spell", "any mv:GE:4", "want", True),
        (
            "Imoti, Celebrant of Bounty",
            "mana spent on a spell",
            "any spell",
            "want",
            True,
        ),
        ("Llanowar Elves", "mana spent on a spell", "any spell", "want", False),
        # big creatures: attacked with, the greatest power, "power 4 or greater"
        ("Jolene, Plundering Pugilist", "big creatures", "", "want", True),
        ("Éomer of the Riddermark", "big creatures", "", "want", True),
        ("Ent's Fury", "big creatures", "", "want", True),
        ("Grizzly Bears", "big creatures", "", "want", False),
        # a modified creature (CR 700.9) is a want of counters and of attachments
        ("Temperamental Oozewagg", "+1/+1 counters", "", "want", True),
        (
            "Temperamental Oozewagg",
            "equipped or enchanted",
            "one attached",
            "want",
            True,
        ),
        ("Signature Slam", "equipped or enchanted", "one attached", "want", True),
        ("Murder", "equipped or enchanted", "one attached", "want", False),
        # mana that may only be spent on a kind of spell
        ("Oaken Siren", "artifacts", "", "want", True),
        ("Creeping Peeper", "enchantments", "", "want", True),
        ("Creeping Peeper", "face-down", "", "want", True),
        ("Llanowar Elves", "artifacts", "", "want", False),
        # tokens sacrificed, made, made more of, populated
        ("Mirkwood Bats", "tokens", "", "want", True),
        ("Rosie Cotton of South Lane", "tokens", "", "want", True),
        ("Peregrin Took", "tokens", "", "want", True),
        ("Growing Ranks", "tokens", "", "want", True),
        ("Raise the Alarm", "tokens", "", "want", False),
        # saddling a Mount
        ("Canyon Vaulter", "Mounts", "Mount", "want", True),
        ("Deathless Pilot", "Mounts", "Mount", "want", True),
        ("Grizzly Bears", "Mounts", "Mount", "want", False),
        ("Tin Street Gossip", "face-down", "", "want", True),
        ("Yenna, Redtooth Regent", "enchantments", "", "want", True),
        # a replacement of your life gain or your draw
        ("Knight of Dawn's Light", "life gained", "", "want", True),
        ("Leyline of Hope", "life gained", "", "want", True),
        ("Blood Scrivener", "cards drawn", "", "want", True),
        ("Quantum Riddler", "cards drawn", "", "want", True),
        ("Murder", "cards drawn", "", "want", False),
        # leaving the battlefield for your good is its own death too
        ("Zoo Escapees", "its own death", "", "want", True),
        ("Featherbrained Filcher", "its own death", "", "want", True),
        ("Thought-Knot Seer", "its own death", "", "want", False),
        ("Perigee Beckoner", "its own death", "", "want", False),
        # a land found for the hand or the top is no extra mana
        ("Old Thrush", "mana for X", "", "supply", False),
        ("Compass Gnome", "mana for X", "", "supply", False),
        ("Troop of Ponies", "mana for X", "", "supply", True),
        ("Utopia Sprawl", "equipped or enchanted", "one attached", "supply", False),
        ("Spreading Seas", "equipped or enchanted", "one attached", "supply", False),
        # what an opponent gets or makes is no supply of yours
        ("Unidentified Hovership", "face-down", "", "supply", False),
        ("Fear of Impostors", "go wide", "", "supply", False),
        ("Unwanted Remake", "sacrifice a creature", "", "supply", False),
        # cast from exile is a cast; a target player's loot is yours
        ("Party Thrasher", "noncreature spells", "", "want", True),
        ("Ironheart, Clever Champion", "noncreature spells", "", "want", True),
        ("Depth Defiler", "cards discarded", "", "supply", True),
    ],
)
def test_the_lists_after_a_second_blind_check(name, kind, listed, role, there):
    assert ((kind, listed, role) in stands_in(name)) is there


@pytest.mark.parametrize(
    ("name", "kind", "listed", "role", "there"),
    [
        # a cost that taps yours
        ("Sunshot Militia", "artifacts", "", "want", True),
        ("Sunshot Militia", "tap your creatures: convoke", "", "want", False),
        ("Smuggler's Copter", "tap your creatures: convoke", "", "want", False),
        # an artifact of yours targeted or copied, and no creature would do
        ("Nobody", "artifacts", "", "want", True),
        ("Donatello, Gadget Master", "artifacts", "", "want", True),
        ("Scrollshift", "artifacts", "", "want", False),
        ("Scrollshift", "enchantments", "", "want", False),
        ("Get Out", "enchantments", "", "want", False),
        # what you count sets the price, or a keyword's number
        ("Swallowed by Leviathan", "graveyard counted", "cards", "want", True),
        ("Protect the Negotiators", "go wide", "", "want", True),
        ("Sun Warriors", "go wide", "", "want", True),
        ("Mana Leak", "go wide", "", "want", False),
        # an attack with several
        ("Meddling Youths", "go wide", "", "want", True),
        ("Seasoned Consultant", "creatures there", "", "want", True),
        ("Raging Goblin", "go wide", "", "want", False),
        # +1/+1 counters asked for, not those of what you destroy
        ("Revelation of Power", "+1/+1 counters", "", "want", True),
        ("Ray Fillet, Man Ray", "+1/+1 counters", "", "want", True),
        ("Demon Wall", "+1/+1 counters", "", "want", True),
        ("The Ooze", "+1/+1 counters", "", "want", True),
        ("Obstinate Gargoyle", "+1/+1 counters", "", "want", True),
        ("Lethal Throwdown", "equipped or enchanted", "one attached", "want", True),
        ("Bring Low", "+1/+1 counters", "", "want", False),
        # dice
        ("Pixie Guide", "dice", "", "want", True),
        ("Murder", "dice", "", "want", False),
        # a permanent's leaving for your good
        ("Gollum, Patient Plotter", "its own death", "", "want", True),
        ("Momo, Playful Pet", "its own death", "", "want", True),
        ("Fear of Abduction", "its own death", "", "want", False),
        # big creatures, rooms, tokens
        ("Triumphant Chomp", "big creatures", "", "want", True),
        ("Wild Slash", "big creatures", "", "want", False),
        ("Ghostly Keybearer", "rooms and eerie", "", "want", True),
        ("The Mechanist, Aerial Artisan", "tokens", "", "want", True),
        ("Zurgo, Thunder's Decree", "tokens", "", "want", False),
    ],
)
def test_the_lists_after_a_sweep_of_what_they_leave_out(
    name, kind, listed, role, there
):
    assert ((kind, listed, role) in stands_in(name)) is there


#: Every kind on both its sides, in and out: the rows no other table held.


@pytest.mark.parametrize(
    ("name", "kind", "listed", "role", "there"),
    [
        ("Summon: Fenrir", "creature spells", "", "want", True),
        ("Monastery Swiftspear", "creature spells", "", "want", False),
        # a boost that places no counter
        ("Fake Your Own Death", "+1/+1 counters", "", "supply", False),
        # it asks for fliers; a flier that asks for nothing
        ("Empyrean Eagle", "a keyword", "Flying", "want", True),
        ("Serra Angel", "a keyword", "Flying", "want", False),
        ("Temporal Cleansing", "tap your creatures: convoke", "", "want", True),
        ("Frog Butler", "tap your creatures: convoke", "", "supply", True),
        ("Banishing Light", "tap your creatures: convoke", "", "supply", False),
        # it commits one and asks for none
        ("Murder", "crimes", "", "want", False),
        ("Bulwark Ox", "Mounts", "Mount", "supply", True),
        ("Firebending Lesson", "Lessons", "", "supply", True),
        ("Lightning Strike", "Lessons", "", "supply", False),
        ("Torch the Tower", "bargain", "", "want", True),
        # it sacrifices a creature, no bargain
        ("Witch's Oven", "bargain", "", "want", False),
        # an outlaw itself that asks for crimes
        ("Nimble Brigand", "outlaws", "Outlaw", "want", False),
        ("Fiery Temper", "cards discarded", "", "want", True),
        # it discards one and gains nothing by the discard's being one
        ("Raffine's Informant", "cards discarded", "", "want", False),
        ("Cryptic Coat", "face-down", "", "want", False),
        # tokens of another kind
        ("Young Pyromancer", "Foods", "Food", "supply", False),
        ("Grand Ball Guest", "two permanents a turn", "", "want", True),
        ("Young Pyromancer", "two permanents a turn", "", "want", False),
        ("Frog Butler", "two permanents a turn", "", "supply", True),
        ("Tolarian Terror", "two permanents a turn", "", "supply", False),
        ("Mage Tower Referee", "multicoloured", "", "want", True),
        ("Swarming Goblins", "dice", "", "supply", True),
        # it asks for dice and rolls none
        ("Pixie Guide", "dice", "", "supply", False),
        ("Banishing Light", "rooms and eerie", "", "want", False),
        ("Ticket Booth // Tunnel of Hate", "rooms and eerie", "", "supply", True),
        ("Murder", "rooms and eerie", "", "supply", False),
        # mana value 2, and the list asks for 3
        ("Frog Butler", "mana spent on a spell", "any mv:GE:3", "supply", False),
    ],
)
def test_every_kind_on_both_its_sides(name, kind, listed, role, there):
    assert ((kind, listed, role) in stands_in(name)) is there
