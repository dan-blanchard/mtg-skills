"""``xmage-kit draft <card>``: a card's abilities as records of ours, written from
XMage's file, with a HOLE wherever a piece is not mapped; and for each hole what helps
to fill it: how XMage makes the piece, where its code stands, and the forms OUR records
most often have on the cards that use it. Always a draft: nobody has checked it.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from mtg_utils._xmage import examples, ours, pieces, record
from mtg_utils._xmage.declared import Library
from mtg_utils._xmage.java import (
    name_of,
    show,
)
from mtg_utils._xmage.source import (
    Ability,
    CardFile,
    NothingReadError,
    card_files,
    card_key,
    nodes,
    read_file,
)

HEADING = "DRAFT, checked by nobody"


def piece_of(hole: record.Hole, library: Library) -> str:
    """The class a hole is about: the one its reason names, else its own."""
    for name in re.findall(r"[A-Z]\w+", hole.why):
        if name in library.files:
            return name
    return name_of(hole.node)


@dataclass
class _Found:
    """An ability of XMage's with the printed paragraph it stands for ("" where none is
    like its comment) and our records of that."""

    ability: Ability
    face: dict | None
    paragraph: str
    entries: list[dict]

    @property
    def read_by_us(self) -> bool:
        """Whether a record of ours holds the paragraph, with no clause marked unread. A
        keyword's stands among the keywords, and its name is enough."""
        if self.entries or self.face is None:
            return bool(self.entries) and not any(map(ours.unread, self.entries))
        kinds = self.face.get("keywords") or []
        names = [card_key(k if isinstance(k, str) else next(iter(k))) for k in kinds]
        said = card_key(self.paragraph)
        own = card_key(name_of(self.ability.node).removesuffix("Ability"))
        return own in names or any(said.startswith(name) for name in names)


def _found(ability: Ability, key: str, records: ours.Records) -> _Found:
    face = records.face(key, ability.face)
    if face is not None:
        likeness, paragraph = ours.paragraph_of(ability, face)
        if likeness >= ours.SAME_SENTENCE:
            entries = ours.entries_of(ability, paragraph, face)
            return _Found(ability, face, paragraph, entries)
    return _Found(ability, face, "", [])


@dataclass
class _Drafter:
    """What is looked up for the drafts of one card."""

    root: Path
    records: ours.Records
    library: Library
    read: CardFile
    as_json: bool

    def draft(self, found: _Found) -> Iterator[str]:
        """One ability: what is printed, XMage's tree, our records, the draft."""
        resolved = self.library.resolved(found.ability)
        theirs = record.draft(resolved)
        yield ""
        said = " ".join(found.ability.text)
        yield found.paragraph or f"NO PARAGRAPH FOUND: {said}"
        yield f"  XMage  {show(found.ability)}"
        yield from (f"  ours   {ours.form(entry)}" for entry in found.entries)
        for one in theirs:
            whole = {**record.phase_form(one), "description": found.paragraph}
            yield f"  draft of {one.kind}:"
            yield (
                json.dumps(whole, indent=2, ensure_ascii=False)
                if self.as_json
                else f"  {ours.form(whole)}"
            )
        for name in sorted({x.name for x in nodes(resolved)} & pieces.UNPROVEN):
            yield f"  UNPROVEN: no card shows yet that {name} is mapped right"
        for hole in (hole for one in theirs for hole in one.holes):
            yield from self.hole(hole)

    def hole(self, hole: record.Hole) -> Iterator[str]:
        """What helps to fill one hole."""
        piece = piece_of(hole, self.library)
        yield f"  HOLE {show(hole.node)[:300]}"
        yield f"    why: {hole.why}"
        if piece in self.read.own:
            yield f"    {piece}: a class of this card's own; read it in the card's file"
            return
        if piece not in self.library.files:
            return
        yield f"    {self.library.files[piece].relative_to(self.root)}"
        for line in self.library.constructors(piece):
            yield f"    {line}"
        using = list(examples.examples(self.root, self.records, piece))
        cards = len({e.card for e in using})
        yield f"    {cards} cards use it; our most frequent forms:"
        for line in examples.forms(using, limit=3, width=400):
            yield f"    {line}"


def drafts(
    root: Path, records: ours.Records, card: str, *, every: bool, as_json: bool
) -> Iterator[str]:
    """What the command prints: each ability we leave unread, or every one; those where
    that is not known; and each clause we leave unread that none of them is for."""
    key = card_key(card)
    files = card_files(root)
    path = files.get(key) or files.get(card_key(card.partition(" // ")[0]))
    if path is None:
        raise NothingReadError(f"NOTHING drafted: XMage has no file for {card!r}")
    key, read = path.stem.lower(), read_file(path)
    drafter = _Drafter(root, records, Library(root), read, as_json)
    yield f"{HEADING}: {card}, from {path.relative_to(root)}"
    for line in read.left:
        yield f"NOT READ in XMage's file: {line}"
    found = [_found(a, key, records) for a in read.abilities if not record.empty(a)]
    wanted = [x for x in found if every or not x.read_by_us]
    for one in wanted:
        if every or one.paragraph:
            yield from drafter.draft(one)
    unplaced = [] if every else [x for x in wanted if not x.paragraph]
    if unplaced:
        yield ""
        yield (
            "WHETHER WE READ THESE IS NOT KNOWN (no printed paragraph is like XMage's "
            "comment):"
        )
    for one in unplaced:
        yield from drafter.draft(one)
    drafted = {id(entry) for one in wanted for entry in one.entries}
    lost = [
        clause
        for face in (records.face(key, n) for n in (1, 2))
        for entry in (ours.entries(face) if face else ())
        if id(entry) not in drafted
        for clause in ours.clauses(entry)
    ]
    if lost:
        yield ""
    for clause in lost:
        yield f"UNREAD BY US, and no ability of XMage's was found for it: {clause}"
    if not wanted and not lost:
        yield (
            "no clause of it is marked unread; that is no proof that our records are "
            "right (--all drafts every ability)"
        )
    if not wanted:
        return
    yield ""
    yield "If any of this is ported into our repo, this notice of XMage's goes with it:"
    licence = root / "LICENSE.txt"
    yield licence.read_text().strip() if licence.is_file() else "(no LICENSE.txt there)"
