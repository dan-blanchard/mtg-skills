"""What was read, laid beside phase's own bodies (phase: ``oracle_effect/assembly.rs``).

A parked body gives its place in the chain and its fragment. The sentences the fragment
stands in are read whole; the instructions in front of the fragment and behind it are
phase's own bodies already, and each has to be the instruction read there. What stands
in the fragment is written in the parked body's place. Nothing is written where a word
is left, where a neighbour disagrees, or where the body holds a duration, a limit, a
player or a number of targets that was not read."""

from __future__ import annotations

from dataclasses import dataclass, replace

from mtg_utils._card_ir.oracle import doc
from mtg_utils._card_ir.oracle.context import (
    UNTOLD,
    ParseContext,
    acted_on,
)
from mtg_utils._card_ir.oracle.oracle_condition import lower
from mtg_utils._card_ir.oracle.oracle_effect.imperative import who_acts
from mtg_utils._card_ir.oracle.oracle_effect.sequence import (
    Clause,
    sentence,
)
from mtg_utils._card_ir.oracle.oracle_nom import whole
from mtg_utils._card_ir.oracle.oracle_trigger import (
    EVENT_WORD,
    event_end,
    named_by,
)
from mtg_utils._card_ir.oracle.walk import Place, links, parked

#: A body's fields that no instruction's words say: what kind of body it is, how it was
#: paid for and when it may be, how it hangs on the one before.
_NOT_THE_WORDS = frozenset(
    {
        "kind",
        "effect",
        "sub_ability",
        "description",
        "cost",
        "sub_link",
        "target_choice_timing",
        "activation_restrictions",
        "activation_zone",
        "consumes_source",
        "ability_tag",
        "sorcery_speed",
        "is_mana_ability",
    }
)
_NEXT_SENTENCE = "SequentialSibling"


@dataclass(frozen=True)
class _Read:
    """One instruction, first in its sentence or not, with the condition it is under
    and whether that condition is the trigger's own."""

    clause: Clause
    opens: bool
    condition: dict | None
    guard_at: int | None
    of_the_trigger: bool = False


def _context(place: Place, chain: list[dict], until: int) -> ParseContext:
    """What the event and the bodies in front of ``until`` named."""
    behind = ParseContext(event=UNTOLD, chose=True)
    told = behind if place.behind else named_by(place.trig)
    told = replace(told, group=place.group)
    for body in chain[:until]:
        chose = body.get("declares_chosen_group") is not None
        told = told.after(acted_on(body), chose=chose)
    return told


def _start(place: Place, span: doc.Span) -> int | None:
    """Where the instructions of an ability's first sentence begin: behind the event's
    comma, behind the cost's colon, or at once. ``None`` where an event stands in front
    that no node of phase's holds ("At the beginning of the next end step, ...")."""
    if EVENT_WORD.run(place.words[slice(*span)]) is not None:
        held = place.trig is not None or place.behind
        return event_end(place.words, span) if held else None
    if place.head.get("cost") is not None:
        return doc.after_the_cost(place.words, span)
    return span[0]


def _reads(place: Place, ctx: ParseContext, at: doc.Span) -> list[_Read] | None:
    """The instructions of every sentence ``at`` touches."""
    out: list[_Read] = []
    for i, span in enumerate(doc.sentences(place.words)):
        if span[1] <= at[0] or span[0] >= at[1]:
            continue
        start = _start(place, span) if i == 0 else span[0]
        if start is None:
            return None
        read = sentence(ctx, place.words[: span[1]], start)
        if read is None:
            return None
        intervening = i == 0 and place.trig is not None
        layer = "trigger" if intervening else "instruction"
        held = lower(read.guard, layer, read.before) if read.guard else None
        if read.guard and held is None:
            return None
        for n, clause in enumerate(read.clauses):
            first = n == 0
            node = held if first and held else clause.only_if
            guard_at = read.start if first and held else None
            own = intervening and guard_at is not None
            out.append(_Read(clause, first, node, guard_at, own))
        ctx = read.after
    return out


def _agrees(body: dict, read: _Read) -> bool:
    """Whether phase's own ``body`` is the instruction read at its place."""
    typed = (body.get("effect") or {}).get("type")
    return typed in ("Unimplemented", read.clause.body.effect["type"])


def _fields(read: _Read) -> dict:
    said = read.clause.body.fields()
    if read.condition and not read.of_the_trigger:
        said["condition"] = read.condition
    return said


def _accounts_for(body: dict, read: _Read) -> bool:
    """Whether everything the parked ``body`` says of itself was read."""
    said = _fields(read)
    held = {k: v for k, v in body.items() if k not in _NOT_THE_WORDS and v}
    return all(said.get(name) == value for name, value in held.items())


#: A body with every field at rest, as phase writes one.
_AT_REST = {
    "kind": "Spell",
    "cost": None,
    "duration": None,
    "description": None,
    "target_prompt": None,
    "condition": None,
    "optional_targeting": False,
    "optional": False,
    "forward_result": False,
}


def _new(read: _Read, then: dict | None) -> dict:
    hangs = {"sub_link": _NEXT_SENTENCE} if read.opens else {}
    effect = {"effect": read.clause.body.effect, "sub_ability": then}
    return {**_AT_REST, **effect, **_fields(read), **hangs}


def chained(reads: list[_Read], then: dict | None = None) -> dict | None:
    """``reads`` as phase chains them, ``then`` behind the last."""
    for read in reversed(reads):
        then = _new(read, then)
    return then


def _write(place: Place, body: dict, inside: list[_Read]) -> None:
    first, *more = inside
    trig = place.trig if body is place.head else None
    if first.of_the_trigger and trig is not None:
        trig["condition"] = first.condition
    if first.clause.body.optional and trig is not None:
        trig["optional"] = True
    body["effect"] = first.clause.body.effect
    body.update(_fields(first))
    body["sub_ability"] = chained(more, body.get("sub_ability"))


def _guard_stands(place: Place, body: dict, read: _Read, at: doc.Span) -> bool:
    """Whether the condition of ``read`` can go where it belongs: nothing stands there
    where the fragment holds its words, the same condition where phase read them."""
    held = (place.trig or {}) if read.of_the_trigger else body
    if read.guard_at is None and not read.of_the_trigger:
        return True
    typed = held.get("condition")
    parked_too = read.guard_at is not None and read.guard_at >= at[0]
    return typed is None if parked_too else typed == read.condition


def type_parked(place: Place, chain: list[dict], i: int) -> bool:
    """The parked body ``i`` of ``chain``, typed from its printed sentence."""
    at = doc.standing_at(parked(chain[i]) or "", place.words)
    if at is None:
        return False
    for first in range(i, -1, -1):
        reads = _reads(place, _context(place, chain, first), at)
        if not reads:
            continue
        front = [r for r in reads if r.clause.end <= at[0]]
        if len(front) != i - first:
            continue
        inside = [r for r in reads if r.clause.end > at[0] and r.clause.start < at[1]]
        after = reads[len(front) + len(inside) :]
        behind = chain[i + 1 : i + 1 + len(after)]
        follows = chain[i + 1 + len(after) : i + 2 + len(after)]
        own = place.trig is None or first == 0 or not reads[0].of_the_trigger
        return (
            bool(inside)
            and _begins(place, inside[0], at[0], _context(place, chain, first))
            and own
            and _hangs(place, chain, at, first)
            and len(behind) == len(after)
            and all(map(_agrees, chain[first:i], front))
            and all(map(_agrees, behind, after))
            and all(b.get("sub_link") == _NEXT_SENTENCE for b in follows)
            and _accounts_for(chain[i], inside[0])
            and all(
                _guard_stands(place, chain[first + n], read, at)
                for n, read in enumerate(reads[: len(front) + 1])
            )
            and _done(place, chain[i], inside)
        )
    return False


def _begins(place: Place, read: _Read, at: int, ctx: ParseContext) -> bool:
    """Whether a fragment that begins at ``at`` holds ``read`` from its first word, or
    from its verb where phase took off who does it."""
    if at in (read.guard_at, read.clause.start):
        return True
    front = place.words[read.clause.start : at]
    return whole(who_acts(ctx), front.removesuffix(" ")) is not None


def _hangs(place: Place, chain: list[dict], at: doc.Span, first: int) -> bool:
    """Whether ``chain[first]`` opens the sentence at ``at`` as the words do: the first
    sentence of an ability is its head's, a later one hangs beside the one before, and
    each sentence in front is one that a body opens: none was left out unread."""
    in_front = [s for s in doc.sentences(place.words) if s[1] <= at[0]]
    if first == 0:
        return not in_front or place.behind
    opened = [b for b in chain[1:first] if b.get("sub_link") == _NEXT_SENTENCE]
    hangs = chain[first].get("sub_link") == _NEXT_SENTENCE
    return hangs and (place.behind or len(in_front) == len(opened) + 1)


#: Phase's references to a card an instruction before moved.
_MOVED = ("ParentTarget", "TrackedSet")
#: Every way a later body names such a card.
_OF_THE_MOVED = frozenset({*_MOVED, "ParentTargetController", "TargetMatchesFilter"})


def _names_the_moved(node: object) -> bool:
    if isinstance(node, list):
        return any(map(_names_the_moved, node))
    if not isinstance(node, dict):
        return False
    kind = node.get("type")
    said = isinstance(kind, str) and kind in _OF_THE_MOVED
    return said or any(map(_names_the_moved, node.values()))


def _goes_on_to_the_returned(body: dict | None) -> bool:
    """Whether a card is returned to the battlefield in ``body``'s chain and then acted
    on: phase says that by ``forward_result``, which our parser does not write."""
    back = False
    for link in links(body):
        if back and _names_the_moved({**link, "sub_ability": None}):
            return True
        effect = link.get("effect") or {}
        back = back or (
            effect.get("type") == "ChangeZone"
            and effect.get("destination") == "Battlefield"
            and (effect.get("target") or {}).get("type") in _MOVED
            and not link.get("forward_result")
        )
    return False


def _done(place: Place, body: dict, inside: list[_Read]) -> bool:
    if _goes_on_to_the_returned(chained(inside, body.get("sub_ability"))):
        return False
    _write(place, body, inside)
    return True


def type_every_parked(place: Place) -> bool:
    """Each parked body of ``place`` that can be read."""
    done, i = False, 0
    while i < len(chain := list(links(place.head))):
        if parked(chain[i]) is not None:
            done = type_parked(place, chain, i) or done
        i += 1
    return done
