"""One ability of XMage's as records of ours, or as drafts of them with HOLES.

Mostly one record; a Saga is one a chapter and one more. Effects in order are phase's
``sub_ability`` chain (here the list ``links``), and what XMage puts inside an effect
("if you do") comes behind it. An effect on a target takes the ability's target, and a
second one on the same target phase's ``ParentTarget``; how many targets is
``multi_target``; a duration stands on the body, "you may" on the ability.

:func:`translate` gives the whole ability or raises ``Unmapped``. :func:`draft` goes on
past what is missing and leaves a hole there that says so. Neither ever fills one in.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from mtg_utils._xmage import ours, pieces
from mtg_utils._xmage.java import (
    UNREAD,
    Node,
    Value,
    name_of,
    show,
)
from mtg_utils._xmage.pieces import (
    WORDING,
    Condition,
    Effect,
    Head,
    Kind,
    Pointer,
    Static,
    Target,
    Unmapped,
)
from mtg_utils._xmage.pieces.costs import as_it_happens
from mtg_utils._xmage.pieces.effects import joined, one_who
from mtg_utils._xmage.pieces.heads import choice, placed
from mtg_utils._xmage.source import (
    Ability,
    nodes,
)

pieces.load()

#: The calls on an ability that the walk takes up, whatever its head.
ADDED = (
    "addEffect",
    "addMode",
    "addTarget",
    "getModes",
    "setMaxModes",
    "setMinModes",
    "withInterveningIf",
    "withTriggerCondition",
)
#: The list of an instruction that holds whole abilities, by their kind (an emblem).
HELD: dict[Kind, str] = {"triggers": "triggers", "static_abilities": "statics"}
POINTED = "setTargetPointer"
#: How phase says that an instruction is carried out whatever became of the one before.
ALL_THE_SAME = "SequentialSibling"


@dataclass
class Hole:
    """What a draft leaves open. ``node``: the construction nobody mapped."""

    node: Value
    why: str

    def form(self) -> dict:
        """No form of phase's, and none that looks like one."""
        return {"HOLE": show(self.node)[:200], "why": self.why}


@dataclass
class Record:
    """``head``: the ability's own fields; ``links``: its instructions in order."""

    kind: Kind
    head: dict
    links: list[dict]
    holes: list[Hole] = field(default_factory=list)


def chain(links: Sequence[dict]) -> dict:
    """Instructions in order as phase nests them."""
    body: dict = {}
    for link in reversed(links):
        body = {"kind": "Spell", **link} | ({"sub_ability": body} if body else {})
    return body


def phase_form(one: Record) -> dict:
    """A record in the form its list has in phase's data."""
    body = chain(one.links)
    match one.kind:
        case "triggers" | "replacements":
            whole = {**one.head, "execute": body}
        case "abilities":
            whole = {**body, "kind": "Activated", **one.head}
        case _:  # a spell has no head, a static ability no body
            whole = {**one.head, **body}
    return {key: part for key, part in whole.items() if not ours.empty(part)}


@dataclass
class _Read:
    """An effect as its piece gives it, or the hole there. ``which``: the place of the
    target it is pointed at, None where nothing says it; ``whose``: its own name."""

    effect: Effect | dict
    which: int | None
    whose: str


class _Walk:
    """The way into one record. ``leave_holes``: what is missing leaves one."""

    def __init__(self, *, leave_holes: bool) -> None:
        self.leave_holes = leave_holes
        self.holes: list[Hole] = []
        self.targets: list[Target] = []
        self.handed: Target | None = None
        self.taken: set[int] = set()

    def missing(self, value: Value, why: str) -> dict:
        if not self.leave_holes:
            raise Unmapped(why)
        self.holes.append(Hole(value, why))
        return self.holes[-1].form()

    def used[M](self, value: Value, wanted: type[M]) -> M | dict:
        """What a piece gives where ``wanted`` is asked for, else the hole there."""
        try:
            return pieces.use(value, wanted)
        except Unmapped as exc:
            return self.missing(value, str(exc))

    def records(
        self, head: Head, parts: Sequence[tuple[str, Value | None]], whose: str
    ) -> list[Record]:
        """What ``head`` and the ``parts`` added to it are in our form. ``whose``: the
        ability's own name."""
        effects = list(head.effects)
        self.handed = head.handed or self.handed
        modes: list[Value] = []
        choose = {"setMinModes": 1, "setMaxModes": 1}
        for value in head.targets:
            self.targets.append(self.target(value))
        for how, value in parts:
            if how == "addEffect" and value is not None:
                effects.append(value)
            elif how == "addTarget" and value is not None:
                self.targets.append(self.target(value))
            elif how == "addMode" and value is not None:
                modes.append(value)
            elif how in choose and isinstance(value, int):
                choose[how] = value
            elif how == "getModes":
                pass  # the way to the two above
            elif how == "withInterveningIf" and value is not None:
                self.hangs(head, value, {"condition": self.asked(value)})
            elif how == "withTriggerCondition" and value is not None:
                self.hangs(head, value, as_it_happens(self.asked(value)))
            else:
                self.missing(how if value is None else value, f"ability.{how}")
        if head.kind == "static_abilities":
            return self.statics(head, effects)
        links = self.chained(effects, asked=bool(head.fields.get("optional")))
        if len(self.taken) < len(self.targets):
            if not self.holes:
                self.missing(whose, "a target no effect takes")
            head.fields["TARGETS"] = [target.filter for target in self.targets]
        if modes:
            bodies = [chain(links), *map(self.mode, modes)]
            links = [choice(bodies, choose["setMinModes"], choose["setMaxModes"])]
        elif choose != {"setMinModes": 1, "setMaxModes": 1}:
            self.missing(whose, "a choice, and no mode")
        return [Record(head.kind, head.fields, links, self.holes)]

    def another(self) -> _Walk:
        """A walk into an ability or a mode inside this one: its own targets, and the
        same list of holes."""
        walk = _Walk(leave_holes=self.leave_holes)
        walk.holes = self.holes
        return walk

    def mode(self, value: Value) -> dict:
        """One of several modes, each with its own targets."""
        said = self.used(value, Head)
        if isinstance(said, dict):
            return said
        walk = self.another()
        walk.handed = self.handed
        (one,) = walk.records(said, [], name_of(value))
        return chain(one.links)

    def asked(self, value: Value) -> dict:
        condition = self.used(value, Condition)
        return condition if isinstance(condition, dict) else condition.form

    def hangs(self, head: Head, value: Value, more: dict) -> None:
        """What the head hangs on, once: a record has one place for it."""
        for key, part in more.items():
            twice = not ours.empty(head.fields.get(key))
            head.fields[key] = self.missing(value, f"two: {key}") if twice else part

    def target(self, value: Value) -> Target:
        target = self.used(value, Target)
        return Target(target) if isinstance(target, dict) else target

    def chained(
        self, effects: Sequence[Value | Effect], *, asked: bool = False
    ) -> list[dict]:
        """Effects in order as instructions. XMage carries each out whatever became of
        the one before: said where that one may not happen. ``asked``: one "you may" is
        over them all."""
        out: list[dict] = []
        for effect in self.effects(effects):
            links = self.links(effect)
            unsure = any("optional" in link or "condition" in link for link in out)
            if links and unsure and not asked:
                links[0]["sub_link"] = ALL_THE_SAME
            out += links
        return out

    def effects(
        self, values: Sequence[Value | Effect], which: int | None = None
    ) -> list[_Read]:
        """Effects in order as their pieces give them. Two that change the same things
        for the same time are ONE ("gets +2/+2 and gains flying"), as ours are.
        ``which``: the target that the effect around them is pointed at. XMage hands it
        to each of them, whatever they say themselves (``DoIfCostPaid.applyEffects``,
        ``ConditionalOneShotEffect.apply``)."""
        out: list[_Read] = []
        for value in values:
            one = self.read(value)
            one.which = one.which if which is None else which
            last = out[-1] if out else None
            both = None
            if last and last.which == one.which:
                both = joined(last.effect, one.effect)
            if last and both:
                last.effect = both
            else:
                out.append(one)
        return out

    def read(self, value: Value | Effect) -> _Read:
        if isinstance(value, Effect):
            return _Read(value, None, "")
        value, which = self.pointed(value)
        return _Read(self.used(value, Effect), which, name_of(value))

    def links(self, one: _Read) -> list[dict]:
        """The instructions one effect is: its own, and behind it those inside it."""
        effect = one.effect
        if isinstance(effect, dict):
            return [{"effect": effect}]
        out: list[dict] = []
        if effect.effect is not None:
            link: dict = {"effect": dict(effect.effect)}
            if effect.aims:
                link |= self.aimed(link["effect"], one.which, one.whose)
            out.append(link | effect.link)
        if one.which is not None and not (effect.aims or effect.inner):
            self.missing(one.whose, f"{one.whose}.{POINTED} on no target")
        inner = self.inside(effect.inner, one.which)
        if inner and inner[0].keys() & effect.on_inner.keys():
            inner = [{"effect": self.missing(one.whose, "two conditions")}]
        if inner:
            inner[0] |= effect.on_inner
        if effect.otherwise:
            instead = chain(self.inside(effect.otherwise, one.which))
            inner[0]["else_ability"] = instead
        if effect.within:
            out[0]["effect"][effect.within] = chain(inner)
            return out
        for value in effect.holds:
            self.hold(out[0]["effect"], value)
        return out + inner

    def hold(self, effect: dict, value: Value) -> None:
        """Put a whole ability into the list of ``effect`` for its kind."""
        name = name_of(value)
        head = self.used(value, Head)
        if isinstance(head, dict):
            effect.setdefault("HELD", []).append(head)
            return
        for one in self.another().records(head, added_to(value), name):
            if one.kind not in HELD:
                self.missing(value, f"{name} inside an effect")
                continue
            whole = phase_form(one)
            whole.pop("kind", None)
            effect.setdefault(HELD[one.kind], []).append(whole)

    def inside(self, values: Sequence[Value | Effect], which: int | None) -> list[dict]:
        """The instructions of the effects inside one that is pointed at ``which``."""
        each = self.effects(values, which)
        return [link for part in each for link in self.links(part)]

    def pointed(self, value: Value) -> tuple[Value, int | None]:
        """An effect without the call that says which target it acts on, and that
        target's place among the ability's."""
        calls = value.calls if isinstance(value, Node) else []
        said = [arg for how, args in calls if how == POINTED for arg in args]
        if not said or not isinstance(value, Node):
            return value, None
        pointer = self.used(said[0], Pointer)
        bare = value.copy()
        bare.calls = [call for call in calls if call[0] != POINTED]
        return bare, pointer.place if isinstance(pointer, Pointer) else 0

    def aimed(self, effect: dict, pointed: int | None, whose: str) -> dict:
        """Put the target into ``effect``; given is how many there are. Where nothing
        says which, it is the first."""
        if self.handed:
            held = effect.get("static_abilities")
            if held:  # a change says itself whom it is for
                held = [one | {"affected": self.handed.filter} for one in held]
                effect["static_abilities"] = held
            else:
                effect["target"] = self.handed.filter
            return {}
        which = pointed or 0
        if which >= len(self.targets):
            why = "an effect on a target, and no target"
            effect["target"] = self.missing(whose, why)
            return {}
        seen = which in self.taken
        self.taken.add(which)
        target = self.targets[which]
        effect["target"] = target.again if seen else target.filter
        out = {} if seen or target.multi is None else {"multi_target": target.multi}
        if effect["type"] == "DealDamage" and "amount" not in effect:
            if target.dealt is not None:
                effect["amount"] = target.dealt
                out["distribute"] = {"type": "Damage"}
            elif not self.holes:  # else the target's own hole says why
                effect["amount"] = self.missing(whose, "divided, and no number")
        return out

    def statics(self, head: Head, effects: Sequence[Value | Effect]) -> list[Record]:
        """What a static ability says itself, or each of its effects. Those that change
        the same things are one definition of ours ("gets +1/+1 and has flying"). The
        zones it works in, if not the battlefield, are said of each."""
        where = head.fields.pop("active_zones", None)
        out = [Record(head.kind, head.fields, [])] if head.fields else []
        for effect in effects:
            value = str(effect) if isinstance(effect, Effect) else effect
            said = self.used(value, Static)
            one = dict(said.definition) if isinstance(said, Static) else {"HOLE": said}
            if where:
                one["active_zones"] = where
            grows = one.get("modifications", [])
            for other in out:
                who = False
                if grows and _rest(other.head) == _rest(one):
                    who = one_who(other.head.get("affected"), one.get("affected"))
                if who is not False:
                    other.head["affected"] = who
                    other.head["modifications"] = [
                        *other.head["modifications"],
                        *grows,
                    ]
                    break
            else:
                out.append(Record(head.kind, one, []))
        out[0].holes = self.holes
        return out


def _rest(definition: dict) -> dict:
    """A static ability but for what it changes and for whom."""
    said = ("affected", "modifications")
    return {key: part for key, part in definition.items() if key not in said}


def added_to(value: Value) -> list[tuple[str, Value | None]]:
    """What is added to an ability by calls on it, in order."""
    calls = value.calls if isinstance(value, Node) else []
    return [(how, x) for how, args in calls if how in ADDED for x in args or [None]]


def _walked(ability: Ability, *, leave_holes: bool) -> list[Record]:
    """An ability's own head and each of the heads beside it, in turn."""
    node = ability.node
    first = _Walk(leave_holes=leave_holes)
    if node is None:
        parts = [(how, x) for how, x in ability.parts if how not in WORDING]
        return first.records(Head("spell", []), parts, "a spell")
    head = first.used(node, Head)
    if isinstance(head, dict):  # behind a hole still the effects it was made with
        args = node.args if isinstance(node, Node) else []
        known = [a for a in args if name_of(a).endswith("Effect")]
        head = Head("unknown", known, {"HOLE": head})
    added = added_to(node)
    out = first.records(head, added, name_of(node))
    for other in head.also:
        walk = _Walk(leave_holes=leave_holes)
        out += walk.records(other, added if head.alike else [], name_of(node))
    return out


def _settled(records: list[Record]) -> list[Record]:
    """Each record with every part in the form of its place."""
    for one in records:
        one.head, one.links = placed(one.kind, one.head, one.links)
    return records


def translate(
    ability: Ability, *, proven: bool = False, trusted: str | None = None
) -> list[Record]:
    """The whole ability (resolved by ``Library.resolved``) as records of ours, or
    ``Unmapped`` with the name of the first thing missing. ``proven``: a piece that no
    card proves yet counts as missing, but for the one ``trusted``."""
    for node in nodes(ability, skip=WORDING.__contains__):
        if any(how == UNREAD for how, _args in node.calls):
            raise Unmapped(f"UNREAD: a statement about {node.name}")
        if proven and node.name in pieces.UNPROVEN - {trusted}:
            raise Unmapped(f"{node.name} (unproven)")
    return _settled(_walked(ability, leave_holes=False))


def draft(ability: Ability) -> list[Record]:
    """The same with a hole wherever something is missing."""
    return _settled(_walked(ability, leave_holes=True))


def empty(ability: Ability) -> bool:
    """A spell to which the file adds no effect, target or mode: no ability at all."""
    adds = ("addEffect", "addMode", "addTarget")
    if ability.node is not None:
        return False
    effects = [name_of(x) for how, x in ability.parts if how == "addEffect"]
    if effects and all(name == "AttachEffect" for name in effects):
        # an Aura's own spell: our record has no ability for it
        return not any(how == "addMode" for how, _ in ability.parts)
    return not any(how in adds for how, _ in ability.parts)
