"""General Java as text: its words, its expressions as trees, its statements, a class's
constructors and fields. Nothing here knows a card (``source.py`` does).

What this cannot read is SAID, never dropped: an expression becomes an :class:`Unread`
node with its first words, and a statement it does not know is one whole.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

#: The mark on a piece that a statement nobody read also names.
UNREAD = "UNREAD"

TOKEN = re.compile(
    r"//[^\n]*|/\*.*?\*/"
    r'|"(?:\\.|[^"\\])*"'
    r"|'(?:\\.|[^'\\])+'"
    r"|\d+|[A-Za-z_$][\w$]*"
    r"|->|::|==|!=|<=|>=|&&|\|\||\+\+|--|\+=|-=|\S",
    re.DOTALL,
)
CLOSERS = {"(": ")", "{": "}", "[": "]"}
#: Words that open a statement which runs, or not, by what the game looks like.
BLOCKS = frozenset(
    ("if", "else", "for", "while", "do", "switch", "try", "catch", "finally")
)
VISIBLE = frozenset(("public", "private", "protected"))

type Value = Node | int | str
type Env = dict[str, Value]


class Wording(str):
    """A text put together from parts of which one is no plain string: words alone."""

    __slots__ = ()


class Node:
    """One expression: ``name(args).call(args)...``; ``new`` where it is constructed."""

    __slots__ = ("args", "calls", "name", "new")

    def __init__(
        self, name: str, args: Sequence[Value] = (), *, new: bool = False
    ) -> None:
        self.name = name
        self.args: list[Value] = list(args)
        self.calls: list[tuple[str, list[Value]]] = []
        self.new = new

    def copy(self) -> Node:
        twin = Node(self.name, self.args, new=self.new)
        twin.calls = list(self.calls)
        return twin

    def __repr__(self) -> str:
        return show(self)


class Unread(Node):
    """An expression this reader does not know, with its first words."""

    __slots__ = ()

    def __init__(self, tokens: Sequence[str], why: str = "") -> None:
        words = " ".join(tokens[:12]) + (" ..." if len(tokens) > 12 else "")
        super().__init__(UNREAD, [f"{why} {words}".strip()])


def name_of(value: object) -> str:
    return value.name if isinstance(value, Node) else repr(value)


def show(value: object, _within: tuple[int, ...] = ()) -> str:
    """The tree as one line. An ability that names itself ends there."""
    if not isinstance(value, Node):
        return repr(str(value)) if isinstance(value, str) else str(value)
    if id(value) in _within:
        return f"{value.name}<itself>"
    within = (*_within, id(value))

    def listed(values: Sequence[Value]) -> str:
        return f"({', '.join(show(v, within) for v in values)})"

    head = value.name + (listed(value.args) if value.args or value.new else "")
    return head + "".join(f".{name}{listed(args)}" for name, args in value.calls)


@dataclass
class Constructor:
    names: list[str]
    types: list[str]
    body: list[str]


@dataclass
class ClassBody:
    """One class: its constructors but the copying one, and its fields and ``static``
    blocks as statements, in order."""

    constructors: list[Constructor]
    fields: list[list[str]]
    parent: str | None


# -- tokens ------------------------------------------------------------------------


def tokens_of(text: str) -> list[str]:
    """The words of a file. A comment behind code on the same line is about that code
    alone and is dropped: it is no sentence over the next ability."""
    out = []
    for found in TOKEN.finditer(text):
        token = found.group()
        if is_comment(token):
            line = text[text.rfind("\n", 0, found.start()) + 1 : found.start()]
            if line.strip():
                continue
        out.append(token)
    return out


def is_comment(token: str) -> bool:
    return token[0] == "/" and token[:2] in ("//", "/*")


def is_name(token: str) -> bool:
    return token[0].isalpha() or token[0] in "_$"


def closing(tokens: Sequence[str], at: int) -> int:
    """Where the bracket that opens at ``at`` closes."""
    opens, closes, depth = tokens[at], CLOSERS[tokens[at]], 0
    for i in range(at, len(tokens)):
        if tokens[i] == opens:
            depth += 1
        elif tokens[i] == closes:
            depth -= 1
            if not depth:
                return i
    raise ValueError(f"a {opens} that never closes")


def generic_end(tokens: Sequence[str], at: int) -> int | None:
    """Where the ``<...>`` that opens at ``at`` ends; None when it is a comparison."""
    depth = 0
    for i in range(at, min(len(tokens), at + 40)):
        token = tokens[i]
        if token == "<":
            depth += 1
        elif token == ">":
            depth -= 1
            if not depth:
                return i
        elif token not in (",", "?", ".", "[", "]") and not is_name(token):
            return None
    return None


def split_at(tokens: Sequence[str], mark: str) -> list[list[str]]:
    """``tokens`` cut at each ``mark`` outside every bracket."""
    parts: list[list[str]] = [[]]
    i = 0
    while i < len(tokens):
        token, end = tokens[i], i
        if token in CLOSERS:
            end = closing(tokens, i)
        elif token == "<" and parts[-1] and parts[-1][-1][:1].isupper():
            end = generic_end(tokens, i) or i
        if token == mark:
            parts.append([])
        else:
            parts[-1] += tokens[i : end + 1]
        i = end + 1
    return parts if parts != [[]] else []


# -- expressions ---------------------------------------------------------------------


def expression(tokens: Sequence[str], env: Env, *, statement: bool = False) -> Value:
    """The value of one expression. ``statement``: it stands by itself, so a call on a
    variable changes that variable's own node."""
    if not tokens:
        return Unread(tokens, "nothing")
    if "+" in tokens[1:] and len(sum_of := split_at(tokens, "+")) > 1:
        return _sum(tokens, sum_of, env)
    first = tokens[0]
    if first == "+" and len(tokens) > 1:
        return expression(tokens[1:], env)
    if first == "-" and len(tokens) > 1:
        value = expression(tokens[1:], env)
        return -value if isinstance(value, int) else Unread(tokens)
    if first == "(":
        end = closing(tokens, 0)
        behind = tokens[end + 1] if end + 1 < len(tokens) else ""
        if behind and (is_name(behind) or behind[0] in '("'):
            return expression(tokens[end + 1 :], env)  # a cast
        node, i = expression(tokens[1:end], env), end + 1
    elif first == "new":
        node, i = _construction(tokens, env)
    elif first.isdigit():
        node, i = int(first), 1
    elif first[0] == '"':
        node, i = first[1:-1].replace('\\"', '"'), 1
    elif is_name(first):
        node, i = _named(tokens, env, statement=statement)
    else:
        return Unread(tokens)
    return _calls(tokens, i, node, env)


def _sum(tokens: Sequence[str], parts: list[list[str]], env: Env) -> Value:
    values = [expression(part, env) for part in parts]
    if all(isinstance(v, int) for v in values):
        return sum(v for v in values if isinstance(v, int))
    if not any(isinstance(v, str) for v in values) or any(
        isinstance(v, Unread) for v in values
    ):
        return Unread(tokens)
    text = "".join(str(v) for v in values)
    plain = all(isinstance(v, str | int) for v in values)
    worded = any(isinstance(v, Wording) for v in values)
    return text if plain and not worded else Wording(text)


def _construction(tokens: Sequence[str], env: Env) -> tuple[Value, int]:
    """``new Name<...>(...)`` or ``new Name[]{...}``, and where it ends."""
    name, i = tokens[1], 2
    while i + 1 < len(tokens) and tokens[i] == ".":
        name, i = tokens[i + 1], i + 2
    if i < len(tokens) and tokens[i] == "<":
        i = (generic_end(tokens, i) or i) + 1
    if i < len(tokens) and tokens[i] == "(":
        end = closing(tokens, i)
        node = Node(name, _arguments(tokens[i + 1 : end], env), new=True)
        i = end + 1
        if i < len(tokens) and tokens[i] == "{":
            return Unread(tokens, "a class without a name:"), len(tokens)
        return node, i
    node = Node(f"{name}[]", new=True)
    while i < len(tokens) and tokens[i] in ("[", "{"):
        end = closing(tokens, i)
        if tokens[i] == "{":
            node.args += _arguments(tokens[i + 1 : end], env)
        i = end + 1
    return node, i


def _named(tokens: Sequence[str], env: Env, *, statement: bool) -> tuple[Value, int]:
    """A call, a variable or a constant, and where it ends."""
    first = tokens[0]
    if len(tokens) > 1 and tokens[1] == "(":
        end = closing(tokens, 1)
        return Node(first, _arguments(tokens[2:end], env)), end + 1
    value = env.get(first, Node(first))
    asked = len(tokens) > 2 and tokens[1] == "." and tokens[2].startswith("get")
    if isinstance(value, Node) and asked and not statement:
        value = value.copy()  # `filter.getMessage()` asks, and changes nothing
    return value, 1


def _arguments(tokens: Sequence[str], env: Env) -> list[Value]:
    return [expression(part, env) for part in split_at(tokens, ",") if part]


def _calls(tokens: Sequence[str], i: int, node: Value, env: Env) -> Value:
    """``node`` with the calls and the constants that hang on it from ``i`` on."""
    while i + 1 < len(tokens) and tokens[i] in (".", "::"):
        dot, member = tokens[i], tokens[i + 1]
        i += 2
        if dot == "." and i < len(tokens) and tokens[i] == "(":
            end = closing(tokens, i)
            args = _arguments(tokens[i + 1 : end], env)
            i = end + 1
            if not isinstance(node, Node):
                return Unread(tokens)
            if member == "copy" and not args:
                node = node.copy()
            elif member != "getInstance" or args:
                node.calls.append((member, args))
        elif member != "instance":
            owner = node.name if isinstance(node, Node) else repr(node)
            node = Node(f"{owner}{dot}{member}")
    return Unread(tokens) if i < len(tokens) else node


# -- statements ----------------------------------------------------------------------


def statements(tokens: Sequence[str]) -> Iterator[list[str]]:
    """The statements in order. A comment is one of its own; ``if (...) {...}`` and the
    like is ONE, from its first word on."""
    now: list[str] = []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if is_comment(token):
            if not now:
                yield [token]
            i += 1
        elif not now and token in BLOCKS:
            end = _block_end(tokens, i)
            yield [t for t in tokens[i:end] if not is_comment(t)]
            i = end
        elif not now and token in "{}":
            i += 1  # a bare block: its statements stand
        elif token in CLOSERS:
            end = closing(tokens, i) + 1
            now += [t for t in tokens[i:end] if not is_comment(t)]
            i = end
        elif token == ";":
            if now:
                yield now
            now = []
            i += 1
        else:
            now.append(token)
            i += 1


def _block_end(tokens: Sequence[str], i: int) -> int:
    """Where a statement ends that runs, or not, by what the game looks like. XMage
    writes each with braces: without them all that is left is taken as a part of it."""
    i += 1
    if i < len(tokens) and tokens[i] == "(":
        i = closing(tokens, i) + 1
    if i < len(tokens) and tokens[i] == "{":
        return closing(tokens, i) + 1
    return len(tokens)


def class_body(tokens: Sequence[str], name: str) -> ClassBody | None:
    """The class ``name`` of a file's words, or None."""
    at = next(
        (
            i
            for i in range(len(tokens) - 1)
            if tokens[i] in ("class", "enum") and tokens[i + 1] == name
        ),
        None,
    )
    if at is None:
        return None
    opens = at
    while opens < len(tokens) and tokens[opens] != "{":
        opens += 1
    if opens == len(tokens):
        return None
    head = list(tokens[at:opens])
    parent = head[head.index("extends") + 1] if "extends" in head else None
    body = ClassBody([], [], parent)
    now: list[str] = []
    i, end = opens + 1, closing(tokens, opens)
    while i < end:
        token = tokens[i]
        if is_comment(token):
            i += 1
        elif token == name and tokens[i + 1] == "(" and (not now or now[-1] in VISIBLE):
            i, now = _constructor(tokens, i + 1, name, body), []
        elif token == "{" and "=" not in now:
            stop = closing(tokens, i)
            if now in ([], ["static"]):
                body.fields += statements(tokens[i + 1 : stop])
            i, now = stop + 1, []
        elif token in CLOSERS:
            stop = closing(tokens, i) + 1
            now += tokens[i:stop]
            i = stop
        elif token == ";":
            body.fields.append(now)
            i, now = i + 1, []
        else:
            now.append(token)
            i += 1
    return body


def _constructor(tokens: Sequence[str], at: int, name: str, body: ClassBody) -> int:
    """Put the constructor whose parameters open at ``at`` into ``body``; its end."""
    end = closing(tokens, at)
    params = [
        [t for t in p if t != "final"] for p in split_at(tokens[at + 1 : end], ",")
    ]
    opens = end
    while tokens[opens] != "{":
        opens += 1
    stop = closing(tokens, opens)
    names, types = [p[-1] for p in params if p], ["".join(p[:-1]) for p in params if p]
    if types != [name]:
        body.constructors.append(
            Constructor(names, types, list(tokens[opens + 1 : stop]))
        )
    return stop + 1
