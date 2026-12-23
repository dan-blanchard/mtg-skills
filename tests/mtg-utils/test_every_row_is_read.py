"""Every row of ``misread_abilities.json`` and ``reworded_clauses.json`` moves a figure of
its card, or its line is opened, or it stands here with what it does instead.

A row that puts a condition in the tree no number reads leaves the card with the figure it
had while the line is called read (four of ``road-parser``'s rows did). So each card is
read twice, with the row and without it, and the figures are laid side by side.

The signals too: a lane asks what a card says, so a row that says less than its card, or
another thing, is for the numbers alone (``numbers``)."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.opened import near
from mtg_utils._analysis.signals import extract_signals
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir import reworded_clauses as rc
from mtg_utils._card_ir import trees

#: Rows older than this test that move no figure. It may only shrink.
OLDER = frozenset(
    {
        ("Chandra, Bold Pyromancer", "abilities"),
        ("Chandra, Flame's Fury", "abilities"),
        ("Crashing Wave", "abilities"),
        ("Dancing Sword", "triggers"),
        ("Discerning Financier", "abilities"),
        ("Emrakul, the World Anew", "abilities"),
        ("Gideon of the Trials", "abilities"),
        ("Gríma Wormtongue", "abilities"),
        ("Holy Frazzle-Cannon", "triggers"),
        ("Lethal Throwdown", "abilities"),
        ("Nadu, Winged Wisdom", "static_abilities"),
        ("Outlaw Stitcher", "triggers"),
        ("Pia Nalaar, Chief Mechanic", "triggers"),
        ("Rampaging Aetherhood", "triggers"),
        ("Rescue from the Underworld", "abilities"),
        ("Rise and Shine", "abilities"),
        ("Shatterskull Charger", "triggers"),
        ("Shivan Sand-Mage", "triggers"),
        ("The Lord of Pain", "triggers"),
        ("Urborg Lhurgoyf", "abilities"),
        ("Venerable Warsinger", "triggers"),
        ("Éowyn, Lady of Rohan", "triggers"),
    }
)

#: The rows since, each with what it does to a line whose figures stand.
MOVES_NO_FIGURE = {
    (
        "Dog Umbra",
        "static_abilities",
    ): "the lock is read from the parked words too; the row types whom each half binds",
    (
        "Mage's Attendant",
        "triggers",
    ): "the Wizard's counter is on a link; a counter used later waits for its number",
    (
        "Abstruse Appropriation",
        "abilities",
    ): "the mana that casts the exiled card: the permission stays silent",
    (
        "Anzrag's Rampage",
        "abilities",
    ): "which cards are put in: those exiled this way; the return to hand stays silent",
    (
        "Bitter Work",
        "triggers",
    ): "the event is named; its rate is still the pooled one, and the link's word says so",
    (
        "Ivy, Gleeful Spellthief",
        "triggers",
    ): "the copy is an effect of the line, unsized with its word",
    (
        "Nethergoyf",
        "abilities",
    ): "an escape cost in the tree; still a static no family reads",
    (
        "Ninja Teen",
        "abilities",
    ): "the line that gives those cards sneak is learned under the same kind",
    (
        "Nissa's Pilgrimage",
        "abilities",
    ): "LOW: the third Forest is a link, not added to the one before it",
    (
        "Nita, Forum Conciliator",
        "abilities",
    ): "the exile afterwards is typed; the permission stays silent",
    (
        "Niv-Mizzet Reborn",
        "triggers",
    ): "the cards taken are a link, unsized with its word",
    ("Rogue Class", "triggers"): "the exiled card is typed; no family reads it",
    (
        "Sphinx's Tutelage",
        "triggers",
    ): "LOW: the first two cards, the repeat is left out",
}


def _printed(name: str) -> str:
    """The snapshot's name of the card that has a face ``name``."""
    names = [rec["name"] for rec in testkit.snapshot_records()]
    return name if name in names else next(n for n in names if name in n.split(" // "))


def _figures(card: dict) -> dict[tuple[str, str, str], float]:
    out = {
        (fam.family, fig.part, fig.unit): round(fig.value, 5)
        for fam in card_readout(card, LIMITED).families
        for fig in fam.figures
        if fig.value
    }
    for line in learned_lines(card, LIMITED):
        out["learned", line.kind, str(line.side)] = round(line.amount or 0, 5)
    return out


def _moves_a_figure(row: dict, monkeypatch) -> bool:
    name = _printed(row["card"])
    card, records = testkit.test_card(name), testkit.test_phase_records(name)
    found = rc._row_of
    read = []
    for out in (None, row):
        with monkeypatch.context() as patch:
            patch.setattr(
                rc,
                "_row_of",
                lambda field, ability, out=out: (
                    None if (got := found(field, ability)) is out else got
                ),
            )
            # a card of its own, so that no memo of the other reading answers
            oid = f"{row['card']}, {row['field']}, {'whole' if out is None else 'less'}"
            trees.seed_records(oid, records)
            trees.seed_trees(oid, trees.build_trees(oid, records))
            read.append(_figures({**card, "oracle_id": oid}))
    return read[0] != read[1]


def _is_open(row: dict) -> bool:
    return any(
        rc.reading(ability) in rc.open_rows()
        for rec in testkit.test_phase_records(_printed(row["card"]))
        for ability in rec.get(row["field"]) or ()
        if rc._row_of(row["field"], ability) is row
    )


def test_every_row_moves_a_figure_or_says_why_not(monkeypatch):
    still = {
        (row["card"], row["field"])
        for row in (*rc.misread_rows(), *rc.reworded_rows())
        if not _is_open(row) and not _moves_a_figure(row, monkeypatch)
    }
    assert still == OLDER | set(MOVES_NO_FIGURE)


#: The signals a row takes off its card, each with why the card is better read without.
TAKES_A_SIGNAL = {
    (
        "Dark Salvation",
        "scaling_pump",
    ): "its shrink is removal, and its Zombies are read",
    ("Dark Salvation", "subtype_ref"): "the Zombies it makes are read as made",
    ("Flourishing Bloom-Kin", "permanent_etb"): "the Forest it finds is ramp's",
    ("Ms. Marvel, Kamala Khan", "draw_for_each"): "one card; the hand sizes its power",
    (
        "Ochre Jelly",
        "token_copy_makers",
    ): "a copy, no longer of itself; its counters are",
    ("Officious Interrogation", "per_target_payoff"): "LOW: the players past the first",
    ("Rise and Shine", "counter_distribute"): "one target's; overload is a keyword",
    ("Shatterskull Charger", "end_step_triggers"): "it returns itself: self_recurring",
    ("Sonar Strike", "direct_damage"): "its damage is a creature's alone",
}

ROWED = sorted({row["card"] for row in (*rc.misread_rows(), *rc.reworded_rows())})


def _signals(name: str, monkeypatch, *, rows: bool) -> set[tuple[str, str, str]]:
    """What the lanes read of the card, with its rows or as phase reads it."""
    name = _printed(name)
    card, records = testkit.test_card(name), testkit.test_phase_records(name)
    with monkeypatch.context() as patch:
        if not rows:
            patch.setattr(rc, "_row_of", lambda *_asked: None)
        oid = f"{name}, signals, {rows}"
        trees.seed_records(oid, records)
        trees.seed_trees(oid, trees.build_trees(oid, records))
        found = extract_signals({**card, "oracle_id": oid})
    return {(s.key, s.scope, s.subject) for s in found}


def test_no_row_takes_a_signal_away(monkeypatch):
    """Iron Man Armor said as "a 2/2" lost its artifacts to every deck of them."""
    lost = {
        (name, key)
        for name in ROWED
        for key, _scope, _subject in _signals(name, monkeypatch, rows=False)
        - _signals(name, monkeypatch, rows=True)
    }
    assert lost == set(TAKES_A_SIGNAL)


STAND_INS = sorted(
    {r["card"] for r in (*rc.misread_rows(), *rc.reworded_rows()) if r.get("numbers")}
)


@pytest.mark.parametrize("name", STAND_INS)
def test_a_row_that_stands_in_is_the_numbers_alone(name, monkeypatch):
    """The lanes read phase's own ability, and the numbers the row."""
    said, phases = (_signals(name, monkeypatch, rows=rows) for rows in (True, False))
    plain = [
        row
        for row in (*rc.misread_rows(), *rc.reworded_rows())
        if row["card"] == name and not row.get("numbers")
    ]
    assert plain or said == phases
    card = testkit.test_card(_printed(name))
    testkit.test_card_ir(_printed(name))  # its records and trees
    read = near(card)
    assert read is not card
    assert near(read) is read
    assert trees.trees_for(read) != trees.trees_for(card)
