"""XMage's own small classes, read from their files: a token's card line and abilities,
an emblem's abilities, the filters with a name, and the parameters a piece is made with.

They are read, not mapped by hand: 820 token classes need one reader, not 820 rows. The
reading stays in XMage's words (``CREATURE``, ``FlyingAbility``); what they are in our
records is said in ``pieces/``. A statement this reader does not know is in ``left``,
and a class with one is never used as if it were whole.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

from mtg_utils._xmage.java import (
    ClassBody,
    Constructor,
    Node,
    Unread,
    Value,
    class_body,
    expression,
    is_comment,
    split_at,
    statements,
    tokens_of,
)
from mtg_utils._xmage.source import (
    LIBRARY,
    Ability,
    Reader,
    read_text,
)

TOKENS = "game/permanent/token"
EMBLEMS = "game/command/emblems"
STATIC_FILTERS = "filter/StaticFilters.java"
#: A card line's lists, by the field that holds them.
LINE = {"cardType": "types", "subtype": "subtypes", "supertype": "supertypes"}
SIZE = ("power", "toughness")
#: What only says which picture is shown.
PICTURE = frozenset(
    [
        "availableImageSetCodes",
        "setCardNumber",
        "setExpansionSetCode",
        "setImageNumber",
        "setOriginalExpansionSetCode",
        "setSourceObjectAndInitImage",
        "setTokenDescriptor",
        "setTokenType",
        "setUsesVariousArt",
    ]
)


@dataclass
class Declared:
    """One class of XMage's as it is made with the arguments given."""

    name: str
    title: Value | None = None
    types: list[str] = field(default_factory=list)
    subtypes: list[str] = field(default_factory=list)
    supertypes: list[str] = field(default_factory=list)
    colors: list[str] = field(default_factory=list)
    power: Value | None = None
    toughness: Value | None = None
    abilities: list[Value] = field(default_factory=list)
    left: list[str] = field(default_factory=list)


class MadeNode(Node):
    """A construction of a token's or an emblem's class, with what the class makes."""

    __slots__ = ("declared", "folder")

    def __init__(self, node: Node, declared: Declared, folder: str) -> None:
        super().__init__(node.name, node.args, new=True)
        self.calls = list(node.calls)
        self.declared = declared
        self.folder = folder


class _Maker(Reader):
    """Runs over the statements of a constructor the way :class:`Reader` does over a
    card's."""

    def __init__(self, name: str) -> None:
        super().__init__()
        self.declared = Declared(name, left=self.left)

    def make(self, body: ClassBody, args: Sequence[Value]) -> None:
        fit = [c for c in body.constructors if len(c.names) == len(args)]
        if len(fit) != 1:
            self.left.append(f"{len(fit)} constructors with {len(args)} arguments")
            return
        self.env.update(zip(fit[0].names, args, strict=True))
        for statement in statements(fit[0].body):
            if not is_comment(statement[0]):
                self.statement(statement, body)

    def statement(self, tokens: list[str], body: ClassBody) -> None:
        if tokens[:2] == ["this", "("]:
            value = expression(tokens, self.env)
            self.make(body, value.args if isinstance(value, Node) else [])
        elif tokens[0] == "super":
            value = expression(tokens, self.env)
            if isinstance(value, Node) and value.args:
                self.declared.title = value.args[0]
        elif (owner := self.owned(tokens)) and owner not in (*SIZE, *PICTURE):
            self.leave(tokens)
        elif self.assign(tokens):
            return
        elif tokens[0] in self.env:
            self.change(tokens)
        elif not self.line(expression(tokens, self.env, statement=True)):
            self.leave(tokens)

    def line(self, value: Value) -> bool:
        """One statement about the card line or an ability; False: not known."""
        if not isinstance(value, Node):
            return False
        name, calls = value.name.removeprefix("this."), list(value.calls)
        if name == "this" and calls:
            name, args = calls.pop(0)
        else:
            args = value.args
        if name == "getAbilities" and calls and not args:
            name, args = calls.pop(0)
            name = "addAbility" if name == "add" else name
        if name in PICTURE:
            return True
        if name == "addAbility" and not calls:
            self.declared.abilities += args[:1]
            return len(args) == 1
        if len(calls) != 1 or args:
            return False
        how, given = calls[0]
        if name == "color" and how.startswith("set"):
            self.declared.colors.append(how.removeprefix("set"))
            return [getattr(g, "name", None) for g in given] == ["true"]
        if name in LINE and how == "add":
            constants = [getattr(g, "name", "") for g in given]
            getattr(self.declared, LINE[name]).extend(
                c.partition(".")[2] for c in constants
            )
            return all(c.count(".") == 1 for c in constants)
        return False

    def owned(self, tokens: list[str]) -> str:
        """The field of its own that a statement sets (``manaCost = ...``), else ''."""
        sides = split_at(tokens, "=")
        if len(sides) != 2 or (len(sides[0]) > 1 and sides[0][:2] != ["this", "."]):
            return ""
        name = sides[0][-1]
        return "" if name in self.env else name

    def finish(self) -> Declared:
        for side in SIZE:
            value = self.env.get(side)
            if isinstance(value, Node) and value.name == "MageInt" and value.args:
                setattr(self.declared, side, value.args[0])
        return self.declared


class Library:
    """XMage's shared classes, each file read when it is asked for."""

    def __init__(self, root: Path) -> None:
        self.root = root / LIBRARY
        self._bodies: dict[str, ClassBody | None] = {}

    @cached_property
    def files(self) -> dict[str, Path]:
        """A class's name -> its file."""
        return {p.stem: p for p in self.root.rglob("*.java")}

    def body(self, name: str) -> ClassBody | None:
        if name not in self._bodies:
            path = self.files.get(name)
            self._bodies[name] = (
                class_body(tokens_of(read_text(path)), name) if path else None
            )
        return self._bodies[name]

    def constructors(self, name: str) -> list[str]:
        """How a piece is made: ``GainLifeEffect(int life)``, one line a constructor."""
        body = self.body(name.partition(".")[0])

        def line(how: Constructor) -> str:
            pairs = zip(how.types, how.names, strict=True)
            return f"{name}({', '.join(f'{kind} {param}' for kind, param in pairs)})"

        return [line(c) for c in body.constructors] if body else []

    def declaration(self, node: Node, folder: str) -> Declared | None:
        """The token or the emblem that ``new Name(...)`` makes, None for another
        class."""
        path = self.files.get(node.name)
        body = self.body(node.name)
        if path is None or body is None or path.parent != self.root / folder:
            return None
        maker = _Maker(node.name)
        for statement in body.fields:
            if statement:
                maker.field(statement)
        maker.make(body, node.args)
        return maker.finish()

    def resolved(self, ability: Ability) -> Ability:
        """The ability with each filter that has a name in full, and each token and
        emblem with what its class makes: all that the pieces then ask for is in it."""
        done: dict[int, Node] = {}

        def whole(value: Value) -> Value:
            if not isinstance(value, Node) or isinstance(value, Unread):
                return value
            if id(value) in done:
                return done[id(value)]
            named = self.static_filters.get(value.name)
            twin = named.copy() if isinstance(named, Node) else value.copy()
            if named is not None:
                twin.calls += value.calls
            for folder in (TOKENS, EMBLEMS) if value.new else ():
                if declared := self.declaration(value, folder):
                    twin = MadeNode(value, declared, folder)
            done[id(value)] = twin
            twin.args = [whole(a) for a in twin.args]
            twin.calls = [(how, [whole(a) for a in args]) for how, args in twin.calls]
            return twin

        node = None if ability.node is None else whole(ability.node)
        parts = [(how, whole(x) if x is not None else x) for how, x in ability.parts]
        return Ability(ability.face, node, ability.text, parts)

    @cached_property
    def static_filters(self) -> dict[str, Value]:
        """``StaticFilters.FILTER_...`` -> the filter it is, with all that was added."""
        path = self.root / STATIC_FILTERS
        body = class_body(tokens_of(read_text(path)), path.stem)
        reader = Reader()
        for statement in body.fields if body else []:
            if statement:
                reader.field(statement)
        return {f"{path.stem}.{name}": value for name, value in reader.env.items()}


def title_of(declared: Declared) -> str:
    """A token's printed name: XMage writes " Token" behind the kinds it is named
    for."""
    return str(declared.title or "").removesuffix(" Token")
