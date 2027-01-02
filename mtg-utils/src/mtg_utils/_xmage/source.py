"""One card file of XMage's as text: every ability it gives the card, as an expression
tree.

``read_card(text, name)`` gives a :class:`CardFile`: its :class:`Ability` rows, each
with the comment that stands over it (XMage's writers put the printed sentence there)
and its face, and the statements that were not read. Nothing is compiled and nothing is
run.

The Java itself is read by ``java.py``. What cannot be read is SAID, never dropped: an
expression is an ``Unread`` node, a statement goes to ``CardFile.left``, and whatever a
left statement names (``for (Effect e : ability.getEffects())`` names ``ability``) is
marked ``.UNREAD``, so no reader above takes that ability for a whole one.
"""

from __future__ import annotations

import os
import re
import unicodedata
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path

from mtg_utils._xmage.java import (
    BLOCKS,
    UNREAD,
    Env,
    Node,
    Unread,
    Value,
    class_body,
    expression,
    is_comment,
    is_name,
    show,
    split_at,
    statements,
    tokens_of,
)

ENV = "MTG_SKILLS_XMAGE"
CARDS = "Mage.Sets/src/mage/cards"
LIBRARY = "Mage/src/main/java/mage"
#: How a card file reaches its second face, and its first.
SECOND_FACE = frozenset(("getSpellCard", "getRightHalfCard", "getSecondCardFace"))
FIRST_FACE = "getLeftHalfCard"
#: The card's own line (types, colours, size): no ability, and read from our card data.
CARD_LINE = frozenset(
    [
        "addSubType",
        "addSuperType",
        "color",
        "finalizeAdventure",
        "finalizeDFC",
        "finalizeOmen",
        "flipCardTypes",
        "frameColor",
        "getColor",
        "getSubtype",
        "getSuperType",
        "loyalty",
        "maxLevel",
        "nightCard",
        "power",
        "setMaxLevelCounters",
        "setPT",
        "setStartingDefense",
        "setStartingLoyalty",
        "spellCard",
        "subtype",
        "supertype",
        "toughness",
    ]
)


class NothingReadError(Exception):
    """There was nothing to look at (no XMage folder, no card data, no such piece): the
    message is the line printed, and the command ends 2."""


@dataclass
class Ability:
    """``node``: its constructor, or None for the ability of the face's spell;
    ``parts``: what the file adds to a spell, in order; ``text``: the comments over
    it."""

    face: int
    node: Value | None
    text: list[str] = field(default_factory=list)
    parts: list[tuple[str, Value | None]] = field(default_factory=list)

    def __repr__(self) -> str:
        head = "SPELL" if self.node is None else show(self.node)
        return head + "".join(f" +{how}:{show(what)}" for how, what in self.parts)


@dataclass
class CardFile:
    """``own``: the classes the file declares for itself beside the card."""

    name: str
    abilities: list[Ability]
    left: list[str]
    own: frozenset[str]


# -- XMage's folder --------------------------------------------------------------


def home() -> Path:
    """XMage's folder (``$MTG_SKILLS_XMAGE``), or :class:`NothingReadError`."""
    given = os.environ.get(ENV)
    root = (
        Path(given).expanduser()
        if given
        else Path.home() / "mtg" / "tuner-work" / "engines" / "xmage" / "mage"
    )
    if not (root / CARDS).is_dir():
        raise NothingReadError(
            f"no XMage text at {root} (set ${ENV}), NOTHING was compared"
        )
    return root


def card_key(name: str) -> str:
    """A card's name as XMage names its file, in small letters."""
    plain = unicodedata.normalize("NFKD", name.replace("Æ", "Ae").replace("æ", "ae"))
    return re.sub(r"[^a-z0-9]", "", plain.encode("ascii", "ignore").decode().lower())


def card_files(root: Path) -> dict[str, Path]:
    """:func:`card_key` -> the card's file."""
    return {p.stem.lower(): p for p in sorted((root / CARDS).glob("*/*.java"))}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


# -- a card's abilities --------------------------------------------------------------


class Reader:
    """What the statements of one class do to its variables, and the abilities they
    add."""

    def __init__(self) -> None:
        self.env: Env = {}
        self.left: list[str] = []
        self.abilities: list[Ability] = []
        self.spells: dict[int, Ability] = {}
        self.note: list[str] = []
        self.said: dict[int, tuple[Node, list[str]]] = {}
        self.parts: dict[str, list[str]] = {}

    def leave(self, tokens: Sequence[str], *, face: int = 1) -> None:
        """A statement nobody reads: said, and whatever it names is marked: a number or
        a text is not known any more from here on. A variable that is a part of an
        ability names the ability ("spend only red mana on X", Crimson Hellkite)."""
        self.left.append(" ".join(tokens[:8]))
        tokens = [*tokens, *(t for name in tokens for t in self.parts.get(name, []))]
        for token in dict.fromkeys(tokens):
            value = self.env.get(token)
            if isinstance(value, int | str):
                self.env[token] = Unread([token], "changed, or not:")
            elif isinstance(value, Node) and not isinstance(value, Unread):
                value.calls.append((UNREAD, []))
        if "getSpellAbility" in tokens:
            self.spell(face).parts.append((UNREAD, None))

    def assign(self, tokens: list[str]) -> bool:
        """``Type name = value;``: into the variables. ``Type name;`` says nothing
        yet."""
        if all(is_name(t) for t in tokens):
            return True
        sides = split_at(tokens, "=")
        if len(sides) != 2 or not sides[0]:
            return False
        name, value = sides[0][-1], sides[1]
        self.env[name] = expression(value, self.env)
        whose = [t for t in value if t in self.env or t == "getSpellAbility"]
        self.parts[name] = whose[:1] if any(t.startswith("get") for t in value) else []
        return True

    def field(self, tokens: list[str]) -> None:
        if is_comment(tokens[0]) or self.assign(tokens):
            return
        if tokens[0] in self.env and "." in tokens[:2]:
            self.change(tokens)
        else:
            self.leave(tokens)

    def change(self, tokens: list[str]) -> None:
        """``filter.add(...);``: the call goes onto the variable's own node."""
        if isinstance(expression(tokens, self.env, statement=True), Unread):
            self.leave(tokens)

    def spell(self, face: int) -> Ability:
        """The ability of the face's spell, with the comment that stands over it now."""
        if face not in self.spells:
            self.spells[face] = Ability(face, None)
            self.abilities.append(self.spells[face])
        self.hear(self.spells[face].text)
        return self.spells[face]

    def hear(self, text: list[str]) -> None:
        """Put the comment that stands here behind what was said of an ability
        before."""
        if self.note and self.note != text[-len(self.note) :]:
            text += self.note

    def words_of(self, value: Value | None) -> list[str]:
        """Every comment over the statements that made ``value``, this one's too."""
        if not isinstance(value, Node):
            return list(self.note)
        _node, text = self.said.setdefault(id(value), (value, []))
        self.hear(text)
        return text

    def add(self, face: int, args: list[Value], tokens: list[str]) -> None:
        """``addAbility(ability)``."""
        if not args or not all(map(_watcher, args[1:])):
            self.leave(tokens, face=face)
            return
        self.abilities.append(Ability(face, args[0], self.words_of(args[0])))

    def card_statement(self, tokens: list[str]) -> None:
        """One statement of the card's constructor."""
        if tokens[0] == "super":
            return
        if self.assign(tokens):
            self.words_of(self.env.get(split_at(tokens, "=")[0][-1]))
            return
        if tokens[0] in BLOCKS:
            self.leave(tokens)
            return
        if tokens[0] in self.env:
            self.words_of(self.env[tokens[0]])
            self.change(tokens)
            return
        value = expression(tokens, self.env, statement=True)
        if not isinstance(value, Node) or isinstance(value, Unread):
            self.leave(tokens)
            return
        calls = list(value.calls)
        if value.name != "this":
            owner = value.name.removeprefix("this.")
            if owner.split(".")[0] in CARD_LINE:
                return
            calls.insert(0, (owner, value.args))
        face = 1
        while calls and (calls[0][0] in SECOND_FACE or calls[0][0] == FIRST_FACE):
            face = 1 if calls.pop(0)[0] == FIRST_FACE else 2
        how, args = calls[0] if calls else ("", [])
        if how == "addAbility" and len(calls) == 1:
            self.add(face, args, tokens)
        elif how == "getSpellAbility" and len(calls) > 1:
            spell = self.spell(face)
            for name, given in calls[1:]:
                spell.parts += [(name, x) for x in given] or [(name, None)]
        elif how not in CARD_LINE:
            self.leave(tokens, face=face)


def _watcher(value: Value) -> bool:
    """``new XWatcher()`` or ``X.createWatcher()``: it only counts, for the ability."""
    return isinstance(value, Node) and any(
        name.endswith("Watcher") for name in (value.name, *(n for n, _ in value.calls))
    )


def read_card(text: str, name: str) -> CardFile:
    """The card file ``name`` (its class) as its abilities."""
    tokens = tokens_of(text)
    body = class_body(tokens, name)
    own = {b for a, b in pairwise(tokens) if a in ("class", "enum")} - {name}
    reader = Reader()
    if body is None or not body.constructors:
        return CardFile(name, [], ["no constructor"], frozenset(own))
    for statement in body.fields:
        if statement:
            reader.field(statement)
    fresh = True
    for statement in statements(body.constructors[0].body):
        if is_comment(statement[0]):
            line = statement[0].strip("/* \n")
            reader.note = [line] if fresh else [*reader.note, line]
            fresh = False
        else:
            fresh = True
            reader.card_statement(statement)
    return CardFile(name, reader.abilities, reader.left, frozenset(own))


def read_file(path: Path) -> CardFile:
    return read_card(read_text(path), path.stem)


# -- looking at a tree ---------------------------------------------------------------


def nodes(
    value: Value | Ability | None,
    _within: tuple[int, ...] = (),
    *,
    skip: Callable[[str], bool] = lambda _call: False,
) -> Iterator[Node]:
    """Every node of a tree, but those inside a call that ``skip`` names."""
    if isinstance(value, Ability):
        yield from nodes(value.node, skip=skip)
        for how, what in value.parts:
            if not skip(how):
                yield from nodes(what, skip=skip)
    elif isinstance(value, Node) and id(value) not in _within:
        within = (*_within, id(value))
        yield value
        for inner in value.args:
            yield from nodes(inner, within, skip=skip)
        for how, args in value.calls:
            if not skip(how):
                for inner in args:
                    yield from nodes(inner, within, skip=skip)


def pieces_of(value: Value | Ability | None) -> set[str]:
    """The names of XMage's shared pieces a tree uses: what it constructs, its constants
    and its one-of-a-kind abilities; ``UNREAD`` where a part was not read."""
    found = set()
    for node in nodes(value):
        if any(name == UNREAD for name, _args in node.calls):
            found.add(UNREAD)
        if (node.new and not node.name.endswith("[]")) or (
            node.name[:1].isupper() and not node.name.isupper()
        ):
            found.add(node.name)
        elif node.name == UNREAD:
            found.add(UNREAD)
    if isinstance(value, Ability) and any(how == UNREAD for how, _ in value.parts):
        found.add(UNREAD)
    return found
