"""What an agent looked up, and which cards and rules a text names.

A look-up counts when one of the look-up programs ran and showed the thing: the hook
reads the answer (or the file it was sent to) as the step ends.
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterable
from pathlib import Path

from .config import parsed
from .shell import Command, with_scripts

MOST_TEXT = 20_000
_READ = 2_000_000

_HEADING = re.compile(
    r"^(?:#{2,3} |name: )(?P<a>[^\n]+?)(?: {2}\(\w+\))?$"
    r"|^ {2}(?P<b>\S[^\n]*?): (?:no rulings|\d+ ruling)",
    re.MULTILINE,
)
_RULE = re.compile(
    r"^\s*(?:CR )?([1-9]\d\d(?:\.\d+[a-z]?)?)(?=[.\s|:\]])|\[([1-9]\d\d\.\d+[a-z]?)\]",
    re.MULTILINE,
)
_NUMBER = re.compile(r"[1-9]\d\d(?:\.\d+[a-z]?)?")
_FAILED = re.compile(r"NO SUCH CARD|Traceback|^error:|not found|REFUSED", re.MULTILINE)
_QUOTED = re.compile(r"'((?:[^']|'')+)'")
_CITED = re.compile(
    r"\b(?:CR|[Rr]ules?)\s+((?:[1-9]\d\d\.\d+[a-z]*(?:\s*(?:,|/|and|or|to|-|;)\s*)?)+)"
)
_EXACT_RULE = re.compile(r"[1-9]\d\d\.\d+[a-z]?(?![a-z])")
_BARE = re.compile(r"(?<![\w.])[1-9]\d\d\.\d+[a-jm-np-rt-w](?![\w.]*\w)")
_RULES_FILE = re.compile(r"comprehensive-rules-\d+\.txt$")


def key(name: str) -> str:
    """How two spellings of a name are compared."""
    return " ".join(name.replace("\u2019", "'").casefold().split()).strip(" .,;:`\"'")


def faces(name: str) -> list[str]:
    """A name and, for a two-faced one, each face."""
    return [name, *name.split(" // ")] if " // " in name else [name]


def _kind(command: Command) -> str | None:
    """Which look-up a command is, if it is one."""
    words = command.words
    name = command.name
    if name in ("rulings-lookup", "rules-lookup"):
        return name
    if name in ("slice-kit", "proof-kit", "card.sh") and (
        name == "card.sh" or words[1:2] == ["card"]
    ):
        return "card"
    for w in words[:6]:
        end = w.rsplit("/", 1)[-1]
        if end == "read_cards.py":
            return "card"
        if end == "rules_db.py" and "sql" in words:
            return "rules_db"
    if name in ("grep", "sed", "awk", "rg") and _RULES_FILE.search(words[-1]):
        return "rules file"
    return None


def _asked(command: Command, kind: str) -> tuple[list[str], list[str]]:
    """The names and the numbers a look-up was asked for."""
    cards: list[str] = []
    rules: list[str] = []
    words = [a for alt in command.alts[1:] for a in alt]
    if kind in ("card", "rulings-lookup"):
        for k, w in enumerate(words):
            before = words[k - 1] if k else ""
            if w.startswith("-") or before in ("--board", "--family", "--root"):
                continue
            if "/" in w.replace(" // ", "") or w == "card":
                continue
            cards.append(w)
    elif kind == "rules_db":
        for w in words:
            cards += [q.replace("''", "'") for q in _QUOTED.findall(w)]
    elif kind == "rules-lookup":
        rules += [w for w in words if _NUMBER.fullmatch(w)]
    return cards, rules


def _tail(path: str | None) -> str:
    """The start of a file, or nothing."""
    if not path:
        return ""
    try:
        with Path(path).open("rb") as f:
            return f.read(_READ).decode("utf-8", "replace")
    except OSError:
        return ""


def read(event: dict) -> list[tuple[str, list[str], list[str], str]]:
    """The look-ups of one finished shell step: program, cards, rules, its text."""
    got: list[tuple[str, list[str], list[str], str]] = []
    response = event.get("tool_response") or {}
    shown = ""
    if isinstance(response, dict):
        shown = str(response.get("stdout") or "")
        shown += _tail(response.get("persistedOutputPath"))
    all_commands = with_scripts(parsed(event))
    for command in all_commands:
        kind = _kind(command)
        if kind is None:
            continue
        # `card ... > cards.txt`: the answer went to a file, by itself or down a pipe
        text = shown
        for other in all_commands:
            if other is command or _comes_from(other, command):
                text += "".join(_tail(command.path(w)) for w in other.writes)
                if other.name == "tee":
                    text += "".join(_tail(other.path(w)) for w in other.words[1:])
        if not text.strip():
            continue
        cards, rules = _asked(command, kind)
        bad = _FAILED.search(text)
        # the lines that say so name the card too: only the others show one
        text = "\n".join(ln for ln in text.split("\n") if not _FAILED.search(ln))
        flat = key(text)
        cards = [c for c in cards if not bad or key(c.split(" // ")[0]) in flat]
        rules = [r for r in rules if not bad or r in text]
        if kind == "rules_db":
            cards = [c for c in cards if key(c) in flat]
        cards += [m["a"] or m["b"] for m in _HEADING.finditer(text)]
        rules += [a or b for a, b in _RULE.findall(text)]
        got.append(
            (
                kind,
                sorted({key(f) for c in cards for f in faces(c)}),
                sorted(set(rules)),
                text[:MOST_TEXT],
            )
        )
    return got


def _comes_from(command: Command, first: Command) -> bool:
    fed = command.fed
    while fed is not None:
        if fed is first:
            return True
        fed = fed.fed
    return False


def cited(text: str, *, bare: bool = False) -> set[str]:
    """The rule numbers a text cites: ``CR 702.19b``, and those in a row after it.
    ``bare``: those with a letter too where no ``CR`` stands before them, as a ruling
    writes them (a unit's letter, ``125.5s`` or ``300.4k``, is none)."""
    got = {n for run in _CITED.findall(text) for n in _EXACT_RULE.findall(run)}
    return got | set(_BARE.findall(text)) if bare else got


def numbers(text: str) -> list[str]:
    """Every rule number of a list."""
    return _NUMBER.findall(text)


def rule_known(number: str, looked: Iterable[str]) -> bool:
    """A rule was looked up by its number, or with a part of it or the whole of it."""
    return any(
        number == n
        or (number.startswith(n) and not number[len(n)].isdigit())
        or (n.startswith(number) and not n[len(number)].isdigit())
        for n in looked
        if n
    )


_FIRST = re.compile(r"\w+")
_WORD = re.compile(r"[A-Z][\w'-]+")
#: Before a word that begins a sentence, a heading, a list item or a quoted phrase a
#: capital says nothing.
_STARTS = re.compile(r"(?:^|[.:;!?|(\[/\"“*`>#]|\n|- )\s*$")
#: Beside another word with a capital it is a piece of a longer name.
_PART = re.compile(
    r"(?:[A-Z\x00][\w'\x00-]* (?:of |the |of the )?|\x00)\x01"
    r"|\x01(?: (?:of |the )*[A-Z\x00]|\x00)"
)

BASICS = frozenset(["plains", "island", "swamp", "mountain", "forest", "wastes"])


def names_in(text: str, names: Iterable[str]) -> list[str]:
    """The cards of ``names`` that stand in a text, longest first, none inside another.

    A name of one word counts only where its capital means something: in the middle of
    a sentence. ``Counter`` and ``Shock`` begin too many of them.
    """
    flat = text.replace("\u2019", "'")
    held = flat
    found: list[str] = []
    singles: set[str] = set()
    there = set(_FIRST.findall(flat))
    likely = [n for n in names if (m := _FIRST.search(n)) and m.group() in there]
    for name in sorted(likely, key=len, reverse=True):
        if " " not in name:
            singles.add(name)
        elif name in held:
            at = re.compile(rf"(?<![\w-]){re.escape(name)}(?![\w-])")
            if at.search(held):
                found.append(name)
                held = at.sub(lambda m: "\x00" * len(m.group()), held)
    for word in _WORD.finditer(held):
        name = word.group()
        name = name.removesuffix("'s")
        if name in singles and name not in found and name.casefold() not in BASICS:
            before = held[max(0, word.start() - 24) : word.start()]
            after = held[word.end() : word.end() + 12]
            if not (_STARTS.search(before) or _PART.search(before + "\x01" + after)):
                found.append(name)
    return found


def pool(path: str) -> list[str] | None:
    """The pool's card names, one a line; ``None`` where the file is not there."""
    if not os.path.exists(path):  # noqa: PTH110
        return None
    names = Path(path).read_text(encoding="utf-8").splitlines()
    return [n for n in names if n]
