"""Two guards on the link classes (the stacks that broke twice, digest G346).

1. The shared unit facts: every link class built through ``boosts._with_use_facts``
   holds every key that walk passes by name (``replace(link, **keys)``). A key added
   to ``boosts._unit_facts`` while another batch added a class built from it raised
   ``TypeError: ... unexpected keyword argument`` (``watch_subtype`` on
   ``EffectEventLink``, then on ``LockLink``). Both sides are derived: the keys are
   recorded from the walk's own ``replace`` calls on real cards, the classes are the
   dataclasses of every module that takes the walk.
2. The quick pass's reads: every link object handed to ``quick_pass.admits`` or
   ``row_for`` carries the two fields ``admits`` reads (``condition`` and
   ``condition_reads``); a class without them was admitted whatever its condition
   said (digest G346). Every row read without a link is on an allowlist that may only
   shrink.
"""

import dataclasses
import importlib
import pkgutil
import re
import sys
from pathlib import Path

from mtg_utils import testkit
from mtg_utils._analysis.links import boosts, families, made_body_impact
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import BOARDS

# ── one: the shared unit facts ─────────────────────────────────────────────────

#: the five classes built through ``boosts._with_use_facts`` today; the derivation
#: must find at least these, so it cannot go silently empty
_FACT_CLASSES = {
    "BoostLink",
    "TapLink",
    "MillLink",
    "LockLink",
    "EffectEventLink",
}

#: real cards covering every family's unit kinds: triggers, activated abilities,
#: statics, spells, auras, equipment, creatures (all in the card snapshot)
_CARDS = (
    "Scavenging Ooze",
    "Mite Overseer",
    "Noble Hierarch",
    "Paradise Druid",
    "Bedrock Tortoise",
    "Yavimaya Bloomsage // Channel",
    "Bolt Bend",
    "Burning-Tree Emissary",
    "Vandalblast",
    "Green Sun's Zenith",
    "Sneak Attack",
    "Luminous Broodmoth",
    "Badgermole Cub",
    "Manifest Dread",
    "Daybreak Charger",
    "History of Benalia",
    "Kamahl, Heart of Krosa",
    "Fatehold Charm",
    "Charge",
    "Negate",
    "Memory Lapse",
    "Monastery Swiftspear",
    "Fortress Kin-Guard",
    "Blackblade Reforged",
    "The Great Henge",
    "Basandra, Battle Seraph",
    "Kutzil, Malamet Exemplar",
    "Choice of Fortunes",
    "Frenzied Baloth",
    "Mana Crypt",
    "Avacyn, Angel of Hope",
    "Glorious Anthem",
    "Luminarch Aspirant",
    "Archon of Emeria",
    "Bind the Monster",
    "Faith's Fetters",
    "Ghostly Prison",
    "Acolyte of Affliction",
    "Consider",
    "Breach the Multiverse",
)


def _fact_classes() -> dict[str, type]:
    """Every dataclass of every module under ``_analysis.links`` that is, or imports,
    the shared walk ``boosts._with_use_facts``."""
    out: dict[str, type] = {}
    pkg = importlib.import_module("mtg_utils._analysis.links")
    for info in pkgutil.iter_modules(pkg.__path__):
        mod = importlib.import_module(f"{pkg.__name__}.{info.name}")
        if getattr(mod, "_with_use_facts", None) is not boosts._with_use_facts:
            continue
        for obj in vars(mod).values():
            if (
                isinstance(obj, type)
                and dataclasses.is_dataclass(obj)
                and obj.__module__ == mod.__name__
                and not obj.__name__.startswith("_")
                and obj.__name__ != "LeftOut"
            ):
                out[obj.__name__] = obj
    return out


def test_the_derivation_finds_the_five_classes():
    assert set(_fact_classes()) >= _FACT_CLASSES


def test_every_class_built_from_the_shared_facts_holds_every_key(monkeypatch):
    """The keys ``_with_use_facts`` passes by name are recorded from its own
    ``replace`` calls over real cards (plus the names it filters, and the keys
    ``_unit_facts`` carries), then checked against every class's fields; and every
    family's links are built for the cards, with no exception."""
    keys: set[str] = set()
    real = boosts.replace

    def record(obj, **changes):
        if sys._getframe(1).f_code.co_name == "_with_use_facts":
            keys.update(changes)
        return real(obj, **changes)

    monkeypatch.setattr(boosts, "replace", record)
    cards = [testkit.test_card(n) for n in _CARDS]
    for card in cards:
        for fam in families.FAMILIES:
            for side in fam.sides:
                fam.built(card, side)
    keys |= set(boosts._USE_FIELDS)
    assert {"watch_subtype", "watch_narrowed", "gates", "unpriced"} <= keys
    classes = _fact_classes()
    for name, cls in classes.items():
        have = {f.name for f in dataclasses.fields(cls)}
        assert not keys - have, (name, sorted(keys - have))


# ── two: what the quick pass reads ─────────────────────────────────────────────

#: The rows of the road's second round (``R2`` and a family's letter: "R2B.G1"): each is
#: its family's own reading, by id, of a link it already holds, and the family reads the
#: link's condition; which reading fits which card is the round's reviews' to say.
_SECOND_ROUND = re.compile(r"R2[A-Z]\.")


#: rows read by id or by word with no link, as the review of the quick-pass
#: conditions listed them: the arrivals' Q4 rows, the made bodies' A5 rows, the
#: boosts' by-rule rows Q2.1 to Q2.8, the cost cut's Q5.6. May only shrink. A1.1
#: (prowess's rule row), Q5.3 (the cost cut's fixed row) and Q6.1 (the counted
#: boosts' row) are also read by id, found when this guard first ran; the review's
#: table did not list them. B10.1 (a counted-kill ambush's life kept) is read by id.
_READ_WITHOUT_A_LINK = frozenset(
    {
        "EV.1",  # the opponents' half: the draw link's own uses, its condition in them
        # slice `read-tenth-A`: the draw and mill families' own readings of a link
        # they already hold, named by row id or word; no link goes to the table
        "SL.1",
        "RK.1",
        "RM.1",
        "LP.1",
        "LP.2",
        "LR.1",
        # slice `shapes-4`: a warped cast's one turn, an Aura put back, a trick's
        # lifelink: each on uses its link already holds
        "SC.warp.h5",
        "BA.back.h5",
        "TR.life.h5",
        # slice `boost-narrowings`: their own calls read the narrowing, the choice or
        # the price, and no condition value
        "B8.2",
        "B8.4",  # a share of your creatures (a counter on them): no condition of a link
        "NB.1",
        "NB.2",
        "NB.3",
        "NB.4",
        "NB.5",
        "NB.6",
        "NB.7",
        # a Room's second door (an unlock rate) and the chosen colour's share: no
        # `lift`; the number that reads them marks the part (`qp.marked`), as the
        # NB rows are
        "R7.1",
        "R7.2",
        # slice `road-draws`: a count, an arm or an empty hand of a draw link already
        # held (a DrawLink has no `condition_reads`: `delivered_share` reads its
        # condition, the arm at the one condition value)
        "R2.1",
        "R2.3",
        "R2.4",
        # KC.1: the share of nonland cards for an explore's or a connive's counter, on
        # a boost link already held (seen once the snapshot holds River Herald Scout)
        "KC.1",
        # a made token's body, copy and own boost: read by the token link
        "TK.1",
        # the words rows (ADR-0070, "the unread words of life, mana, cost and
        # protection"): each is the family's own reading of a word, which takes the
        # condition itself (the one condition value in the row or in that reading)
        "WW.1",
        "WW.2",
        "WW.3",
        "WW.4",
        "WW.5",
        "WW.6",
        "WW.7",
        "WW.8",
        "WW.9",
        "TK.2",
        "TK.3",
        "TK.4",
        "TK.5",
        "TK.6",  # a sneaked spell's tokens: the counted share of casts, no condition value
        "TK.7",  # tokens put in attacking: the counted blocks of such an arrival
        "B5.6",  # a sneaked creature: its own counted share of casts
        # a put asked in a way the supply holds no cell for: a condition the card does
        # not bring is refused by the link's own field (``own_condition``)
        "S3.1",
        # a put creature's body (``arriving_bodies``): each row read by id
        "AB.1",
        "CN.2",
        "CN.3",
        "AB.2",
        "AB.3",
        "AB.4",
        "AB.5",
        "AB.6",
        "AB.7",
        "AB.8",
        "AB.9",
        "AB.10",
        # the creatures taken: read by the row's id, no link handed over
        "CT.1",
        "CT.2",
        # spells cast from a graveyard and counted mills: read by the row's id
        "CG.1",
        # slice misreads-2: a take from the milled cards, counters on the token just
        # made: read on the link's own fields, no condition admitted
        "MT.1",
        "LK.1",
        "BT.1",
        # a loyalty ability's uses by the rules of its cost: read by its rule, no word
        # a card shows since the cost is on the link
        "TL.1",
        # an animated land's attack trigger and a choice among keywords, marked by id
        "R8.1",
        "R8.4",
        "CM.1",
        # an amount of life the card counts: a factor of 1 on the life link's own reading
        "LA.1",
        "LA.2",
        "LA.3",
        # a turned card's body (``back_face``): the body presence reads no link
        "BB.1",
        "BB.2",
        "BB.3",
        "BB.4",
        "BB.5",
        "BB.6",
        "BB.7",
        # and one counted on its own card
        "C3E.stays",
        "C3E.again",
        # a prepared spell (``faces``): the spell's own links on their own turns
        "PS.1",
        # what a permanent becomes (``animated``): the body presence reads no link
        # bodies: a permanent made a creature, a Vehicle woken another way, a crafted
        # back, another size on your turn (read by the kind of body, no condition)
        "BC.1",
        "R6.1",
        "R6.2",
        "R6.3",
        "R6.4",
        "BC.2",
        "BC.3",
        "BC.4",
        "BC.5",
        "BF.1",
        "BF.2",
        "BF.3",
        "R8.2",
        *(f"Q4.{i}" for i in range(1, 9)),
        "A5.1",
        "A5.2",
        *(f"R1.{i}" for i in range(1, 4)),
        "OK.1",
        "Q1.1",
        *(f"Q2.{i}" for i in range(1, 9)),
        "Q5.6",
        "A1.1",
        # one-turn boosts, slice B6: each read by its own number's function
        "B6.1",
        "B6.2",
        "B6.3",
        "B6.4",
        "B6.5",
        "B6.6",
        "B6.7",
        "B6.8",
        "B6.9",
        "B6.10",
        "B6.11",
        "B6b.1",
        "B6b.2",
        "B6b.3",
        "B6b.4",
        "B6b.5",
        "B6b.6",
        "Q5.3",
        "Q6.1",
        # the bodies' rows, found by id (``body_presence.quick_rows``)
        *("B1.1", "B1.2", "B1.3", "B1.4", "B1.5"),
        *("BD.1", "BD.2"),
        # the made bodies' and the locks' rows of batch B3, read by id as A5's are
        *(f"B3.{i}" for i in range(1, 8)),
        "SF.1",
        "SF.2",
        "B10.1",
        *("B5.1", "B5.2"),
        # a condition that asks you to have a kind: read by id (``having_part``)
        "B8.1",
        # attackers, picks in a state, a haste on the arrival turn: read by id too
        *(f"B8.{i}" for i in range(5, 10)),
        # a loss of power on a creature of theirs, found by id (``boost_impact.shrinks``)
        "B4.8",
        # the better of a bestow card's two castings, found by its word
        "B4.7",
        # the body's evasion and untap rows, found by id (``body_presence``)
        *("B5b.1", "B5b.2", "B5b.3"),
        # a use that asks energy: the rule's row by id (``boost_impact``,
        # ``ability_boost_impact``), the one-event row by its word (``families``)
        *("EN1.1", "EN1.2", "EN1.3"),
        # a fact of the leave link, no condition: read by id (``families._leave_value``)
        "EX.1",
        # a counted size, a fact of the leave link: read by id (``families._leave_value``)
        "R3.2",
        # a size of 1, a fact of the leave link too: read by id (the same)
        "R3.3",
        # a Role that grows its creature: found by its word (``boost_impact``)
        "R8.3",
        # an attached line's kind of bearer: read by id (``boost_impact``)
        "FM.2",
        # "the chosen type": read by id (``boost_impact.CHOSEN_ROW``)
        "CN.1",
        # a pump before its spell's bite (its condition counted or admitted:
        # ``trick_impact._given``), the attacker a removal frees, a creature token's
        # mana and the mana an opponent gets (the mana family's own reading, its
        # condition with it): read by id
        *("W1.bite", "W1.freed", "W1.spawn", "W1.theirs"),
        # your own creature in the fight a spell starts: read by the spell's speed and what
        # it gives, by id (``fight_impact``)
        *("FI.1", "FI.2", "FI.3"),
        # a spell that pumps every creature of yours: read by what it gives and to whom,
        # by id (``trick_impact._of_all``)
        *(f"PA.{i}" for i in range(1, 9)),
        "PA.9",  # what a sorcery gives one creature, by id (``trick_impact._read``)
        # the stand-ins of a pump by what it gives (test_links_what_a_pump_gives.py)
        *(f"PG.{i}" for i in range(1, 7)),
        # which of two modes is the better one: read by id once each mode's own links are
        # read (``trick_impact._rank``)
        "B6.13",
        # a power lowered beside a card drawn: read by its facts, by id
        # (``trick_impact._lowered``)
        "W3.lowered",
        # a keyword on a creature its spell also keeps from combat damage: read by its
        # facts, by id (``trick_impact.keeps_it_whole``)
        "W3.unharmed",
        # a boost bought by one payment: read past its price's word, by id
        # (``ability_boost_impact._with_the_rest``)
        "W3.beside",
        "W3.own_tap",  # one untapped creature of yours: ``tap_impact.is_own_price``
        "W5.handed_tap",  # a tap handed to a creature of yours: ``TapLink.handed``
        "W5.own_line",  # what the line has just done: ``BoostLink.line_asks``
        # how large a counted body is: the direction alone, by ``MadeBodyLink.counts``
        *("W5.spare_damage", "W5.swept"),
        "W3.given",
        # a free cast: read by the link's own facts, by id (``cost_impact._free_cast``)
        "FC.1",
        # a creature card back for one turn: read by the enter link's own facts, and what
        # it waits for is the reading (``arrivals_impact.one_turn_return``)
        *("W8.1", "W8.2"),
        # a save brought by a cycling: its condition asked first, by id
        # (``save_impact._cycled_cell``)
        "W7.cycled",
        # yours out of the spell's own sweep: read by its kicks, by id
        # (``save_impact.from_its_sweep``)
        "W7.sweep",
        # haste as a creature arrives: its condition answered before the row is asked
        # (``boost_impact.haste_part``), a static's by its own word
        *("W7.enters", "W7.worn", "W7.given_up"),
        # a sorcery's keyword beside its counter: its condition asked first, by id
        # (``ability_boost_impact.spell_keyword``)
        "W7.keyword",
    },
)

_TESTS = Path(__file__).parent


def _example_names() -> list[str]:
    """The table's example cards, and every card a quick-pass test file names."""
    names = {r["example"] for r in qp.table()["rows"]}
    files = [*_TESTS.glob("test_links_quick_pass*.py")]
    files.append(_TESTS / "test_links_arrivals_quick_pass.py")
    for path in files:
        names |= set(re.findall(r'test_card\("([^"]+)"\)', path.read_text()))
    return sorted(names)


# invariant: every link a quick-pass row reads carries its condition; the walked
# list grows with each batch's rows
# invariant: a guard over every object the quick pass reads
# invariant: every object a quick-pass row reads carries its condition's facts
def test_every_object_the_quick_pass_reads_carries_its_condition(monkeypatch):
    links: list[tuple[str, object]] = []
    no_link_rows: set[str] = set()
    now = {"family": ""}
    real_admits, real_row_for = qp.admits, qp.row_for
    real_row, real_mb_row = qp.row, made_body_impact._row

    def admits(link, **kw):
        links.append((now["family"], link))
        return real_admits(link, **kw)

    def row_for(family, word, *given):
        got = real_row_for(family, word, *given)
        links.extend((now["family"], link) for link in given)
        if got is not None and not given:
            no_link_rows.add(got["id"])
        return got

    def row(row_id):
        no_link_rows.add(row_id)
        return real_row(row_id)

    def mb_row(row_id):
        no_link_rows.add(row_id)
        return real_mb_row(row_id)

    monkeypatch.setattr(qp, "admits", admits)
    monkeypatch.setattr(qp, "row_for", row_for)
    monkeypatch.setattr(qp, "row", row)
    monkeypatch.setattr(made_body_impact, "_row", mb_row)

    skipped: list[str] = []
    loaded = 0
    for name in _example_names():
        try:
            card = testkit.test_card(name)
        except KeyError:  # a table example the snapshot lacks (no test names it)
            skipped.append(name)
            continue
        loaded += 1
        for fam in (*families.FAMILIES, *families.CARD_FAMILIES):
            now["family"] = fam.name
            if fam.read is None:
                continue
            for board in BOARDS.values():
                fam.read(card, board, None)

    assert loaded > len(skipped), skipped
    wanted = {
        r["family"]
        for r in qp.table()["rows"]
        if "lift" in r
        and r["id"] not in _READ_WITHOUT_A_LINK
        and not _SECOND_ROUND.match(r["id"])
    }
    seen = {family for family, _ in links}
    assert wanted <= seen, sorted(wanted - seen)
    for family, link in links:
        have = {f.name for f in dataclasses.fields(link)}  # type: ignore[arg-type]
        assert {"condition", "condition_reads"} <= have, (
            family,
            type(link).__name__,
        )
    unlisted = {
        i for i in no_link_rows - _READ_WITHOUT_A_LINK if not _SECOND_ROUND.match(i)
    }
    assert not unlisted, sorted(unlisted)
