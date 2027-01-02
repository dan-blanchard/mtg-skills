"""What XMage's shared classes say in OUR records' form: one small function a class.

A PIECE is a function under ``@piece("ClassName")``. It takes the node of one
construction and gives ONE of the kinds below: an :class:`Amount`, a :class:`Filter`, a
:class:`Predicate`, a :class:`Target`, a :class:`Pointer`, a :class:`Cost`, a
:class:`Condition`, an :class:`Effect`, a :class:`Static` or a :class:`Head`. Whoever
needs one asks for it by its kind (:func:`use`), so a number in a cost's place is
refused. Each was written from XMage's constructors and checked against the PRINTED card
(``docs/xmage-kit.md``, "A piece's proof").

NEVER A GUESS. :class:`Unmapped` says what is missing: a class nobody mapped, an
argument left over, a call on no closed list, a constant not in a table. The ability is
then skipped and counted under that name, or a draft shows a hole there.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field
from typing import Literal

from mtg_utils._xmage.java import (
    Node,
    Unread,
    Value,
    name_of,
)

#: The list of a record an ability stands in; "unknown" only in a draft.
type Kind = Literal[
    "spell",
    "triggers",
    "abilities",
    "static_abilities",
    "replacements",
    "keywords",
    "unknown",
]

#: Calls that set words, pictures or a hint to the player: no meaning of the card's.
WORDING = frozenset(
    (
        "addHint",
        "concatBy",
        "setAbilityWord",
        "setLockedFilter",
        "setModeTag",
        "setOutcome",
        "setRuleAtTheTop",
        "setRuleVisible",
        "setText",
        "setTriggerPhrase",
        "withChooseHint",
        "withConditionTextAtEnd",
        "withFlavorWord",
        "withRuleTextReplacement",
        "withTargetDescription",
    )
)


#: What the name of a fault of our own begins with.
BROKEN = "BROKEN"


class Unmapped(Exception):  # noqa: N818
    """What is missing, in XMage's own name for it."""


@dataclass
class Amount:
    """A number, fixed or counted: ``form`` as an instruction holds it."""

    form: dict


@dataclass
class Predicate:
    """What narrows a filter: more kinds, whose, or a property."""

    types: list[str | dict] = field(default_factory=list)
    controller: str | None = None
    properties: list[dict] = field(default_factory=list)


#: What is said where no kind is.
ANY_KIND = ("Permanent", "Card")


@dataclass
class Filter:
    """Which objects. ``either``: one of these kinds, beside all of ``types``.
    ``cards``: they are cards outside the battlefield."""

    types: list[str | dict]
    controller: str | None = None
    properties: list[dict] = field(default_factory=list)
    either: list[str | dict] = field(default_factory=list)
    cards: bool = False

    def narrow(self, by: Predicate) -> None:
        """Add what ``by`` asks for. A narrower kind leaves "permanent" or "card"
        nothing to say; "nonland" does not, and a "Dragon permanent card" is no
        "Dragon card" (Bladewing the Risen)."""
        if any("Non" not in kind for kind in by.types):
            subtypes = not any(isinstance(kind, str) for kind in by.types)
            unsaid = ("Card",) if self.cards and subtypes else ANY_KIND
            self.types = [kind for kind in self.types if kind not in unsaid]
        self.types += [kind for kind in by.types if kind not in self.types]
        self.controller = by.controller or self.controller
        self.properties += by.properties


@dataclass
class Target:
    """``filter``: what may be chosen; ``multi``: how many, None for one; ``again``:
    how a later instruction names what was chosen; ``dealt``: a number divided among
    the targets."""

    filter: dict
    multi: dict | None = None
    again: dict = field(default_factory=lambda: {"type": "ParentTarget"})
    dealt: dict | None = None


@dataclass
class Pointer:
    """Which of the ability's targets an effect acts on, by its ``place`` from 0."""

    place: int


@dataclass
class Cost:
    """What is paid."""

    form: dict


@dataclass
class Condition:
    """What has to be so."""

    form: dict


@dataclass
class Effect:
    """One instruction, and what hangs on it.

    ``aims``: it acts on the ability's target, which goes into its ``target``.
    ``link``: the instruction's other fields (a duration, "you may", a condition).
    ``inner``: the effects XMage puts inside this one, as nodes: each becomes an
    instruction behind it, and may aim at the same target; one that hangs on something
    itself ("instead") is an ``Effect`` there. ``on_inner``: what the first of them says
    beside its own ("if you do"). ``otherwise``: what happens where that is not so.
    ``within``: the field of ``effect`` that holds them instead, where phase has an
    ability in an instruction. ``holds``: whole abilities it makes, each into the list
    of ``effect`` for its kind (an emblem). A wrapper that is no instruction itself has
    no ``effect``."""

    effect: dict | None
    aims: bool = False
    link: dict = field(default_factory=dict)
    inner: Sequence[Value | Effect] = ()
    on_inner: dict = field(default_factory=dict)
    otherwise: Sequence[Value | Effect] = ()
    within: str = ""
    holds: Sequence[Value] = ()


@dataclass
class Static:
    """An effect that is no instruction: the static ability it makes."""

    definition: dict


@dataclass
class Head:
    """An ability's own fields, and the effects and targets it was made with (an
    :class:`Effect` where XMage's class does it by itself). ``also``: the ability's
    others, where one of XMage's is several of ours (a Saga); ``alike``: what is added
    to the ability is added to each of them. ``handed``: what the event itself hands to
    its effects as their target ("that player"), over any the ability has."""

    kind: Kind
    effects: Sequence[Value | Effect] = ()
    fields: dict = field(default_factory=dict)
    targets: list[Value] = field(default_factory=list)
    also: list[Head] = field(default_factory=list)
    alike: bool = False
    handed: Target | None = None


type Made = (
    Amount
    | Filter
    | Predicate
    | Target
    | Pointer
    | Cost
    | Condition
    | Effect
    | Static
    | Head
)

PIECES: dict[str, Callable[[Node], Made]] = {}
#: Pieces no card proves yet: ``compare`` leaves their abilities out, a draft says so.
UNPROVEN: set[str] = set()
#: Calls that mean something, by the piece that reads them itself.
READS: dict[str, frozenset[str]] = {}


def piece[F: Callable[[Node], Made]](
    name: str, *, reads: Collection[str] = (), unproven: bool = False
) -> Callable[[F], F]:
    """Register the function for XMage's class ``name``. ``reads``: the calls with a
    meaning that the function itself, or the walk over its ability, takes up."""

    def register(function: F) -> F:
        if name in PIECES:
            raise ValueError(f"two pieces for {name}")
        PIECES[name] = function
        READS[name] = frozenset(reads)
        if unproven:
            UNPROVEN.add(name)
        return function

    return register


def known(value: Value) -> Node:
    """A node with a piece of its own, or :class:`Unmapped`."""
    x = node(value)
    if x.name not in PIECES:
        raise Unmapped(x.name)
    return x


def use[M](value: Value, wanted: type[M]) -> M:
    """What a node says in our form, asked for by its kind, or :class:`Unmapped`."""
    said = said_by(value)
    if not isinstance(said, wanted):
        raise Unmapped(f"{name_of(value)} is no {wanted.__name__.lower()}")
    return said


def said_by(value: Value) -> Made:
    """The same of whatever kind it is; :class:`Unmapped` too where the piece itself
    breaks on it, for one card's file may end no other's."""
    x = known(value)
    plain(x, READS[x.name])
    try:
        return PIECES[x.name](x)
    except Unmapped:
        raise
    except Exception as exc:
        raise Unmapped(f"{broken(exc)} in {x.name}") from exc


def broken(exc: Exception) -> str:
    """The name of a fault of our own, for the card to be refused under."""
    return f"{BROKEN} {type(exc).__name__}: {exc}"[:80]


def node(value: Value) -> Node:
    """A node that was read."""
    if isinstance(value, Unread):
        raise Unmapped(f"UNREAD {value.args[0]}"[:60])
    if not isinstance(value, Node):
        raise Unmapped(f"argument {value!r}"[:60])
    return value


def plain(x: Node, but: Collection[str] = ()) -> None:
    """Refuse a node with a call that is neither wording nor in ``but``."""
    for name, _args in x.calls:
        if name not in WORDING and name not in but:
            raise Unmapped(f"{x.name}.{name}")


def wording(value: Value) -> bool:
    """An argument that says nothing of the card's: a text, or the hint for XMage's own
    computer player. A text is NEVER read for its meaning."""
    return isinstance(value, str) or name_of(value).startswith("Outcome.")


def only[R](args: Sequence[Value], *kinds: Callable[[Value], R]) -> list[R | None]:
    """The arguments in order, each read by its kind; None where there is none. ONE LEFT
    OVER IS REFUSED."""
    given = [a for a in args if not wording(a)]
    if len(given) > len(kinds):
        raise Unmapped(f"argument {name_of(node(given[len(kinds)]))}"[:60])
    read: list[R | None] = [kind(a) for kind, a in zip(kinds, given, strict=False)]
    return read + [None] * (len(kinds) - len(read))


def need[R](x: Node, read: R | None, what: str = "argument") -> R:
    """What :func:`only` read, where a piece says nothing without it."""
    if read is None:
        raise Unmapped(f"{x.name} without its {what}")
    return read


def load() -> None:
    """Register every piece (each module's functions register as it is imported)."""
    from mtg_utils._xmage.pieces import (  # noqa: F401
        costs,
        effects,
        heads,
        targets,
        values,
    )
