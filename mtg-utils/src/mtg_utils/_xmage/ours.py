"""Our side of a card XMage has: its records as they stand corrected, its printed
paragraphs, and which of both an ability of XMage's belongs to.

An ability is tied to a printed paragraph by the comment XMage's writers put over it,
and a record to a paragraph by its ``description``: both by the words alone
(:func:`like`). That is a way to FIND two readings of one sentence, never a reading
itself.
"""

from __future__ import annotations

import json
import re
import tempfile
from collections import Counter, defaultdict
from collections.abc import Callable, Collection, Iterable, Iterator, Sequence
from functools import lru_cache
from pathlib import Path

from mtg_utils._xmage.source import (
    Ability,
    NothingReadError,
    card_key,
)

#: The lists of a face record that hold what the card does.
LISTS = ("abilities", "triggers", "static_abilities", "replacements")
#: Under this the comment and the paragraph are not about the same sentence.
SAME_SENTENCE = 0.5
#: Fields of a record that say nothing about the game, left out where one is printed.
QUIET = frozenset(
    ("description", "sub_link", "target_choice_timing", "target_prompt", "type")
)
#: A chapter's number as a Saga prints it, at its place.
ROMAN = ("", "I", "II", "III", "IV", "V", "VI", "VII", "VIII")
PRINTED_SELF = re.compile(
    r"\bthis (?:artifact|aura|card|creature|enchantment|equipment|land|permanent|saga"
    r"|spell|token|vehicle)\b"
)


def correct(record: dict) -> dict:
    from mtg_utils._card_ir.trees import corrected_record

    return corrected_record(record)


class Records:
    """phase's face records by the name XMage gives a card's file, each corrected on
    first use the way production corrects it. ``blobs``: one JSON list of faces a
    card."""

    def __init__(
        self, blobs: Iterable[bytes], correct: Callable[[dict], dict] = correct
    ) -> None:
        self._correct = correct
        self._done: dict[int, dict] = {}
        self._cards: defaultdict[str, list[list[dict]]] = defaultdict(list)
        for blob in blobs:
            faces = json.loads(blob)
            keys = [card_key(face["name"]) for face in faces]
            whole = {"".join(keys), "".join(reversed(keys))} if len(keys) > 1 else set()
            for key in {*keys, *whole}:
                self._cards[key].append(faces)
        for cards in self._cards.values():
            cards.sort(key=len)

    @classmethod
    def load(cls) -> Records:
        """The records of the phase release this tree pins, from the card cache."""
        from mtg_utils import _phase
        from mtg_utils._card_ir.trees import _record_blobs

        path = _phase._card_data_path()  # noqa: SLF001 — asked first: no download
        if not path.is_file():
            raise NothingReadError(f"no card data at {path}, NOTHING was compared")
        return cls(_record_blobs(path).values())

    @classmethod
    def of_tree(
        cls, root: Path, repo: Path, src: str | Path, keys: Collection[str]
    ) -> Records:
        """The records of the cards named, as the CODE of a worktree or a commit
        corrects them: a probe run in the slice kit's closed environment (``root``: its
        work root)."""
        from mtg_utils._slice_kit import isolation

        with tempfile.NamedTemporaryFile(
            "w", suffix=".json", dir=isolation.scratch_dir(root)
        ) as names:
            json.dump(sorted(keys), names)
            names.flush()
            ran = isolation.run_probe(
                root, repo, src, "xmage_records_probe.py", [names.name], capture=True
            )
        lines = ran.stdout.splitlines()
        if ran.returncode or not lines:
            why = (ran.stderr.strip().splitlines() or ["it printed no card"])[-1]
            raise NothingReadError(f"no records of {src}: {why}, NOTHING was compared")
        return cls(map(str.encode, lines), correct=lambda record: record)

    def raw(self, key: str, face: int) -> dict | None:
        """The record of a card file's face as phase wrote it. A split card's file is
        named by both halves, and phase keeps a card's faces in no order of their
        own."""
        cards = [c for c in self._cards.get(key, []) if len(c) >= face]
        if not cards:
            return None
        first = next(
            (r for r in cards[0] if card_key(r["name"]) == key),
            next((r for r in cards[0] if key.startswith(card_key(r["name"]))), None),
        )
        if first is None or face == 1:
            return first
        return next((r for r in cards[0] if r is not first), None)

    def face(self, key: str, face: int) -> dict | None:
        """The same record, corrected."""
        raw = self.raw(key, face)
        if raw is None:
            return None
        if id(raw) not in self._done:
            self._done[id(raw)] = self._correct(raw)
        return self._done[id(raw)]


# -- words -----------------------------------------------------------------------------


@lru_cache(maxsize=200_000)
def _words(text: str) -> Counter[str]:
    return Counter(re.findall(r"[a-z0-9+/~]+", re.sub(r"\(.*?\)", "", text)))


def like(one: str, other: str) -> float:
    """How many of their words two texts share, 0 to 1; reminder text left out."""
    a, b = _words(one.lower()), _words(other.lower())
    return 2 * (a & b).total() / max(1, a.total() + b.total())


def unnamed(text: str, name: str) -> str:
    """A text with the card's own name, or "this creature", as ``~``."""
    for self_name in (name, name.split(",", maxsplit=1)[0]):
        text = text.replace(self_name, "~")
    return PRINTED_SELF.sub("~", text.lower()).replace(" the battlefield", "")


def paragraphs(record: dict) -> list[str]:
    """The printed paragraphs; the bullets of a choice belong to the line over them."""
    out: list[str] = []
    for line in (record.get("oracle_text") or "").split("\n"):
        if line.startswith("•") and out:
            out[-1] += f"\n{line}"
        elif line:
            out.append(line)
    return out


def paragraph_of(ability: Ability, record: dict) -> tuple[float, str]:
    """The printed paragraph an ability of XMage's stands for, and how like its comment.
    A spell's paragraphs are one ability: all that a comment over it is about."""
    name = record["name"]
    said = unnamed(" ".join(ability.text), name)
    lines = paragraphs(record)
    if ability.node is None and len(lines) > 1:
        words = [said, *(unnamed(text, name) for text in ability.text)]
        about = [
            line
            for line in lines
            if max(like(unnamed(line, name), w) for w in words) >= SAME_SENTENCE
        ]
        lines += ["\n".join(about)] if len(about) > 1 else []
    return max(
        ((like(unnamed(line, name), said), line) for line in lines),
        key=lambda found: found[0],
        default=(0.0, ""),
    )


def text_of(entry: dict, record: dict) -> str:
    """The printed words an entry of ours stands for: its description (else the clauses
    of it left unread), a chapter's own paragraph, and the modes behind a choice."""
    text = entry.get("description") or " ".join(clauses(entry))
    chapter = text.removeprefix("Chapter ")
    if chapter != text:
        for line in paragraphs(record):
            heads, dash, _what = line.partition(" — ")
            if dash and chapter in map(_number, heads.split(", ")):
                return line
    modal = (entry.get("execute") or entry).get("modal") or {}
    return "\n".join([text, *(modal.get("mode_descriptions") or [])])


def _number(roman: str) -> str:
    return str(ROMAN.index(roman)) if roman in ROMAN else ""


def parked(paragraph: str, record: dict) -> list[dict]:
    """The clauses of a printed paragraph that are left unread apart from any ability:
    phase puts such a one among a SPELL's instructions, on a permanent's record too. It
    belongs to the paragraph that holds it, else to the nearest."""
    name = record["name"]
    out = []
    for entry in record.get("abilities") or []:
        if entry.get("kind") == "Spell" and unread(entry):
            text = unnamed(text_of(entry, record), name).strip(" .")
            near = {
                line: 1.0 if text and text in words else like(words, text)
                for line in paragraphs(record)
                if (words := unnamed(line, name))
            }
            if near.get(paragraph, 0.0) >= max(SAME_SENTENCE, *near.values()):
                out.append(entry)
    return out


def entries_of(ability: Ability, paragraph: str, record: dict) -> list[dict]:
    """Our records of an ability: for a spell all of the spell's, else every entry as
    near to the printed paragraph as the nearest, and the clauses of it that stand
    unread elsewhere."""
    if ability.node is None:
        return [e for e in record.get("abilities") or [] if e.get("kind") == "Spell"]
    name = record["name"]
    words = unnamed(paragraph, name)
    apart = parked(paragraph, record)
    scored = [
        (like(unnamed(text_of(entry, record), name), words), entry)
        for entry in [*(e for e in entries(record) if e.get("kind") != "Spell"), *apart]
    ]
    best = max((score for score, _entry in scored), default=0.0)
    near = [e for score, e in scored if score == best and score >= SAME_SENTENCE]
    return near + [entry for entry in apart if entry not in near]


# -- looking at a record ---------------------------------------------------------------


def entries(record: dict) -> Iterator[dict]:
    for part in LISTS:
        yield from record.get(part) or []


def empty(value: object) -> bool:
    """A resting value: a slot of phase's nothing was said about."""
    return value is None or value is False or value in ([], {}, "")


def unread(value: object) -> bool:
    """Whether a record holds a clause neither phase nor our parser reads."""
    if isinstance(value, dict):
        return (
            value.get("type") in ("Unimplemented", "Unrecognized")
            or value.get("mode") == "Unknown"
            or any(map(unread, value.values()))
        )
    return isinstance(value, list) and any(map(unread, value))


def clauses(value: object) -> list[str]:
    """The words of each clause a record leaves unread, without what phase says of its
    own try ("... line failed static parser: ")."""
    if isinstance(value, list):
        return [words for part in value for words in clauses(part)]
    if not isinstance(value, dict):
        return []
    within = [words for part in value.values() for words in clauses(part)]
    if value.get("type") not in ("Unimplemented", "Unrecognized"):
        return within
    words = value.get("description") or value.get("text") or "a clause without words"
    return [str(words).rpartition(" parser: ")[2], *within]


def form(value: object) -> str:
    """A record as one short line: ``Draw{count=Fixed{value=2}, target=Controller}``."""
    if isinstance(value, dict):
        kind = value.get("type")
        quiet = () if kind == "Unimplemented" else QUIET
        inner = [
            f"{key}={form(part)}"
            for key, part in value.items()
            if key != "type" and key not in quiet and not empty(part)
        ]
        body = "{" + ", ".join(inner) + "}" if inner or not kind else ""
        return f"{kind or ''}{body}"
    if isinstance(value, list):
        return "[" + ", ".join(map(form, value)) + "]"
    return str(value)


def shape(entry: Sequence[dict]) -> str:
    """:func:`form` with every number as ``#``: the same form on two cards."""
    return re.sub(r"(?<==)-?\d+", "#", " + ".join(map(form, entry)))
