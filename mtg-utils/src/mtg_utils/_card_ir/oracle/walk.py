"""Every place of a record where instructions stand, and so where phase parks one: an
ability, a trigger's, a mode's, an "otherwise", a delayed trigger's, a granted
ability's or trigger's, a token's own."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field, replace

from mtg_utils._card_ir.oracle import doc
from mtg_utils._card_ir.oracle.context import FIRST_GROUP

FIELDS = ("abilities", "triggers", "static_abilities", "replacements")


@dataclass(frozen=True)
class Place:
    """The head of one chain of bodies, the printed ``words`` it is read from and the
    trigger it belongs to. ``behind``: other words of the same ability stand in front
    of it ("Otherwise, ...", a delayed trigger's event). ``group``: the number a player
    chosen here gets (``next_group``). ``cost``: what was paid for it, an ability's cost
    or a spell's mana with its additional one. ``own``: whether ``words`` are this
    place's own. Phase writes cycling, unearth and other keywords' abilities without
    any, and what stands here then is the card's whole text, or that of the ability
    around it. ``printed``: all the card's words."""

    head: dict = field(repr=False)
    words: str
    trig: dict | None = None
    behind: bool = False
    group: int = FIRST_GROUP
    cost: dict | None = None
    own: bool = False
    printed: str = ""


def links(head: object) -> Iterator[dict]:
    """``head`` and each body of its ``sub_ability`` chain."""
    while isinstance(head, dict):
        yield head
        head = head.get("sub_ability")


def parked(body: dict) -> str | None:
    """The words of ``body``'s instruction where phase parks it."""
    effect = body.get("effect") or {}
    words = effect.get("description")
    held = effect.get("type") == "Unimplemented" and isinstance(words, str)
    return words if held else None


def _groups(node: object) -> Iterator[int]:
    if isinstance(node, list):
        for held in node:
            yield from _groups(held)
    elif isinstance(node, dict):
        said = node.get("declares_chosen_group")
        if isinstance(said, int) and said >= FIRST_GROUP:  # below it: an object chosen
            yield said
        for held in node.values():
            yield from _groups(held)


def next_group(rec: dict) -> int:
    """The first number no chosen player of ``rec`` has: phase counts them card by
    card."""
    return max(_groups([rec.get(name) for name in FIELDS]), default=FIRST_GROUP - 1) + 1


def _is_body(node: dict) -> bool:
    return isinstance(node.get("effect"), dict) and "sub_ability" in node


def _under(node: object, words: str, cost: dict | None = None) -> Iterator[Place]:
    if isinstance(node, list):
        for held in node:
            yield from _under(held, words)
    if not isinstance(node, dict):
        return
    said = node.get("description")
    own = isinstance(said, str) and bool(said)
    words = str(said) if own else words
    if isinstance(node.get("execute"), dict):
        yield from _chain(node["execute"], words, node, behind=False, own=own)
        rest = {k: v for k, v in node.items() if k != "execute"}
        yield from _under([*rest.values()], words)
    elif _is_body(node):
        delayed = node.get("kind") != "Activated" and said is None
        paid = node.get("cost") or cost
        yield from _chain(node, words, None, behind=delayed, cost=paid, own=own)
    elif node.get("type") == "Vote":
        yield from _of_a_vote(node, words)
    else:
        for held in node.values():
            yield from _under(held, words)


def _of_a_vote(node: dict, words: str) -> Iterator[Place]:
    """What each choice of a vote does, in the words behind "If <choice> gets more
    votes,", which phase says by the choice itself."""
    does = node.get("per_choice_effect") or []
    said = doc.voted_for(words, [str(name) for name in node.get("choices") or ()])
    for body, its_own in zip(does, said, strict=False):
        if its_own is None or not _is_body(body):
            yield from _under(body, words)
        else:
            yield from _chain(body, its_own, None, behind=False, own=True)


def _chain(
    head: dict,
    words: str,
    trig: dict | None,
    *,
    behind: bool,
    cost: dict | None = None,
    own: bool = False,
) -> Iterator[Place]:
    if own:
        words = " ".join((words, *_lines_behind(head, words)))
    yield Place(head, words, trig, behind, cost=cost, own=own)
    for body in links(head):
        yield from _under(body.get("effect", {}), words)
        other = body.get("else_ability")
        if isinstance(other, dict):
            said = doc.otherwise(words) if own else None
            yield from _chain(
                other,
                said or words,
                None,
                behind=True,
                cost=cost,
                own=said is not None,
            )
        said = (body.get("modal") or {}).get("mode_descriptions") or ()
        modes = body.get("mode_abilities") or ()
        for mode, printed in zip(modes, said, strict=False):
            if isinstance(mode, dict):
                yield from _chain(
                    mode, str(printed), None, behind=False, cost=cost, own=True
                )


def _lines_behind(head: dict, words: str) -> Iterator[str]:
    """The printed lines of their own that phase hangs on an instruction of ``head`` and
    parks whole: "<ability word> — If <condition>, instead ~ deals ..."."""
    for body in links(head):
        said = body.get("description")
        if not isinstance(said, str) or said != parked(body):
            continue
        if doc.standing_at(said, words) is None:
            yield said


def places(rec: dict) -> Iterator[Place]:
    """Each place of ``rec``, with all the card's words beside its own."""
    words = str(rec.get("oracle_text") or "")
    for place in _places(rec, words):
        yield replace(place, printed=words)


def _places(rec: dict, words: str) -> Iterator[Place]:
    for name in FIELDS:
        for node in rec.get(name) or ():
            spell = name == "abilities" and node.get("kind") == "Spell"
            paid = {"mana": rec.get("mana_cost"), "more": rec.get("additional_cost")}
            if spell and (mode := _mode(rec, node)) is not None:
                yield from _chain(node, mode, None, behind=False, cost=paid, own=True)
                continue
            if spell and (line := _left_over(rec, node)) is not None:
                yield from _chain(node, line, None, behind=False, cost=paid, own=True)
                continue
            if (said := _chapter(node, words)) is not None:
                yield from _chain(node["execute"], said, None, behind=False, own=True)
                continue
            yield from _under(node, words, paid if spell else None)


def _chapter(node: dict, words: str) -> str | None:
    """The words of the chapter ability ``node`` is: phase has its number alone. No
    event stands in front of them, and none names an object."""
    number, body = node.get("saga_chapter"), node.get("execute")
    held = isinstance(number, int) and isinstance(body, dict)
    return doc.chapter(words, number) if held else None


def _mode(rec: dict, node: dict) -> str | None:
    """The words of the mode ``node`` is of a modal spell: phase has them on the card,
    in the order of its abilities, and none on the ability."""
    said = (rec.get("modal") or {}).get("mode_descriptions") or ()
    modes = rec.get("abilities") or ()
    if len(said) != len(modes) or node.get("description"):
        return None
    own = (w for w, mode in zip(said, modes, strict=True) if mode is node)
    return next((doc.past_its_name(str(w)) for w in own), None)


def _left_over(rec: dict, node: dict) -> str | None:
    """The words of the one printed line that no node of ``rec`` holds, where ``node``
    is the one ability phase gives no words and parks nothing of: phase has none for a
    line about damage that can't be prevented, or is."""
    held = [held for name in FIELDS for held in rec.get(name) or ()]
    without = [other for other in held if not other.get("description")]
    if len(without) != 1 or without[0] is not node or any(map(parked, links(node))):
        return None
    printed = str(rec.get("oracle_text") or "")
    lines = [printed[slice(*span)] for span in doc.lines(printed)]
    said = [str(other["description"]) for other in held if other is not node]
    left = [line for line in lines if not any(doc.says_the_line(w, line) for w in said)]
    return left[0] if len(left) == 1 else None
