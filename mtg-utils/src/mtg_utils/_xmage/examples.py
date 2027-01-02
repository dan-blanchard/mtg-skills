"""``xmage-kit examples <piece>``: every card whose XMage file uses a piece, with the
printed paragraph, XMage's tree and OUR record of that paragraph. It needs no mapping of
the piece, so it works for every one of XMage's classes: a rule writer reads what
XMage's writers took the sentence to mean, and the form our records already have for it
on other cards.
"""

from __future__ import annotations

import difflib
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from mtg_utils._xmage import ours
from mtg_utils._xmage.java import (
    show,
)
from mtg_utils._xmage.source import (
    Ability,
    NothingReadError,
    card_files,
    pieces_of,
    read_card,
    read_text,
)


@dataclass
class Example:
    """One ability with the piece. ``likeness``: of XMage's comment to the paragraph."""

    card: str
    ability: Ability
    likeness: float
    paragraph: str
    entries: list[dict]

    @property
    def found(self) -> bool:
        return self.likeness >= ours.SAME_SENTENCE

    @property
    def unread(self) -> bool:
        return any(map(ours.unread, self.entries))


def using(root: Path, piece: str) -> Iterator[tuple[str, Ability]]:
    """Every ability that uses ``piece``, with the key of its card's file."""
    word = piece.rpartition(".")[2]
    for key, path in card_files(root).items():
        text = read_text(path)
        if word in text:
            for ability in read_card(text, path.stem).abilities:
                if piece in pieces_of(ability):
                    yield key, ability


def examples(root: Path, records: ours.Records, piece: str) -> Iterator[Example]:
    """The abilities of ``piece`` on the cards we have a record of, in the files'
    order."""
    for key, ability in using(root, piece):
        record = records.raw(key, ability.face)
        if record is None:
            continue
        likeness, paragraph = ours.paragraph_of(ability, record)
        found: list[dict] = []
        if likeness >= ours.SAME_SENTENCE:
            corrected = records.face(key, ability.face) or record
            found = ours.entries_of(ability, paragraph, corrected)
        yield Example(record["name"], ability, likeness, paragraph, found)


def near(root: Path, piece: str) -> list[str]:
    """Names of pieces that look like one no card uses."""
    library = {path.stem for path in (root / "Mage").rglob("*.java")}
    return difflib.get_close_matches(piece, library, n=4, cutoff=0.7)


def cut(text: str, width: int) -> str:
    return text if not width or len(text) <= width else text[:width] + " ..."


def lines(example: Example, width: int) -> Iterator[str]:
    if example.found:
        printed = example.paragraph
        entries = [cut(ours.form(e), width) for e in example.entries]
    else:
        said = " ".join(example.ability.text) or "no comment"
        printed = f"NO PARAGRAPH FOUND for XMage's words: {said}"
        entries = []
    yield f"{example.card} [{example.likeness:.2f}] " + printed.replace("\n", " / ")
    yield f"   XMage  {cut(show(example.ability), width)}"
    for entry in entries or ["no record of this paragraph"]:
        yield f"   ours   {entry}"


def report(
    root: Path,
    records: ours.Records,
    piece: str,
    *,
    limit: int,
    unread: bool,
    shapes: bool,
    width: int,
) -> Iterator[str]:
    """What the command prints."""
    found = list(examples(root, records, piece))
    if not found:
        near_by = ", ".join(near(root, piece)) or "none like it"
        raise NothingReadError(
            f"NOTHING found: no card we have a record of uses {piece} ({near_by})"
        )
    wanted = [e for e in found if e.unread] if unread else found
    if shapes:
        yield from forms(wanted, limit=limit, width=width)
    else:
        for example in wanted[: limit or None]:
            yield from lines(example, width)
    cards = len({e.card for e in found})
    yield (
        f"{cards} cards use {piece}, in {len(found)} abilities: "
        f"{sum(e.unread for e in found)} we leave unread, "
        f"{sum(not e.found for e in found)} with no printed paragraph found, "
        f"{sum(e.found and not e.entries for e in found)} with no record of theirs"
    )


def forms(found: list[Example], *, limit: int, width: int) -> Iterator[str]:
    """Our records grouped by form, the most frequent first."""
    groups: defaultdict[str, list[str]] = defaultdict(list)
    for example in found:
        if example.entries:
            groups[ours.shape(example.entries)].append(example.card)
    ranked = sorted(groups.items(), key=lambda group: -len(group[1]))
    for form, cards in ranked[: limit or None]:
        yield f"{len(cards):4} {cut(form, width)}"
        yield f"     {' | '.join(cards[:3])}"
    yield f"{len(ranked)} forms of ours"
