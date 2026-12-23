"""Every row of ``misread_abilities.json`` and ``reworded_clauses.json`` moves a figure of
its card, or its line is opened, or it stands here with what it does instead.

A row that puts a condition in the tree no number reads leaves the card with the figure it
had while the line is called read (four of ``road-parser``'s rows did). So each card is
read twice, with the row and without it, and the figures are laid side by side."""

from mtg_utils import testkit
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir import reworded_clauses as rc
from mtg_utils._card_ir import trees

#: Rows older than this test that move no figure. It may only shrink.
OLDER = frozenset(
    {
        ("Aether Refinery", "abilities"),
        ("Chandra, Bold Pyromancer", "abilities"),
        ("Chandra, Flame's Fury", "abilities"),
        ("Crashing Wave", "abilities"),
        ("Dancing Sword", "triggers"),
        ("Discerning Financier", "abilities"),
        ("Emrakul, the World Anew", "abilities"),
        ("Fall of Cair Andros", "triggers"),
        ("Gideon of the Trials", "abilities"),
        ("Gríma Wormtongue", "abilities"),
        ("Holy Frazzle-Cannon", "triggers"),
        ("Kami of Jealous Thirst", "abilities"),
        ("Lethal Throwdown", "abilities"),
        ("Nadu, Winged Wisdom", "static_abilities"),
        ("Outlaw Stitcher", "triggers"),
        ("Pia Nalaar, Chief Mechanic", "triggers"),
        ("Rampaging Aetherhood", "triggers"),
        ("Rescue from the Underworld", "abilities"),
        ("Rise and Shine", "abilities"),
        ("Shatterskull Charger", "triggers"),
        ("Shivan Sand-Mage", "triggers"),
        ("Soul of Emancipation", "triggers"),
        ("Territorial Aetherkite", "triggers"),
        ("The Lord of Pain", "triggers"),
        ("Tom, Bert, and William", "triggers"),
        ("Urborg Lhurgoyf", "abilities"),
        ("Venerable Warsinger", "triggers"),
        ("Éowyn, Lady of Rohan", "triggers"),
    }
)

#: The rows since, each with what it does to a line whose figures stand.
MOVES_NO_FIGURE = {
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
        "Kaya, Spirits' Justice",
        "triggers",
    ): "a link of its own, under the card's best one",
    ("Mordenkainen", "abilities"): "a link of its own, under the card's best one",
    (
        "Nethergoyf",
        "abilities",
    ): "an escape cost in the tree; still a static no family reads",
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
    ("Ochre Jelly", "triggers"): "the delayed copy is typed; no family reads it",
    (
        "Plague of Vermin",
        "abilities",
    ): "LOW: each player pays once, the repeat is left out",
    ("Rogue Class", "triggers"): "the exiled card is typed; no family reads it",
    (
        "Sphinx's Tutelage",
        "triggers",
    ): "LOW: the first two cards, the repeat is left out",
    (
        "Surge of Salvation",
        "abilities",
    ): "whose the damage prevented is: yours, not everyone's; prevention has no number",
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
