"""A card's phase record with its optional additional cost PAID, or not paid: one card
printed once, cast in two ways (the owner's decision 167, "each way to cast is a card of
its own"; CR 702.33a: kicker is "You may pay an additional [cost] as you cast this
spell"; an additional cost may be optional, CR 118.8b, and never changes the spell's
mana cost, CR 118.8d).

:func:`settled` answers every "if it was kicked" of a face record, by phase's typed
conditions and never its words (the cost itself stays in the record, so its unit keeps
its place, and nothing asks for it any more), so the trees built from it
(``trees.trees_for`` on :func:`way_id`) hold what the card does on that way alone, and
every family of links and every number reads them as any other card's:

- ``AdditionalCostPaid`` and ``CastViaKicker`` hold on the paid way (the instruction
  stays, its condition met) and fail on the plain one (its ``else_ability`` stands in
  its place, else the instruction and what continues it is gone and the next sentence,
  phase's ``SequentialSibling``, follows on);
- ``AdditionalCostPaidInstead`` puts its instruction in the place of the one above it,
  aimed as that one was where it is aimed by it (``ParentTarget``), or is gone;
- inside ``Not``, ``And`` and ``Or`` the leaf is answered and the rest kept.

A trigger or a replacement whose condition fails keeps its place and does nothing
(phase's ``NoOp``), so a card's units have the same places on both ways. A condition
that asks for two payments, a limit on modes ("choose any number instead") and a line
phase leaves unread are not answered: both ways hold them as the card does.
"""

from __future__ import annotations

from typing import Any

#: The two ways of a card with one optional additional cost.
PLAIN = "plain"
PAID = "paid"
WAYS = (PLAIN, PAID)
#: Between a card's oracle id and the way it is read on (:func:`way_id`).
_MARK = "#way:"

_ASKED = frozenset({"AdditionalCostPaid", "CastViaKicker"})
_INSTEAD = "AdditionalCostPaidInstead"
_NEXT = "SequentialSibling"
_NOTHING: dict[str, Any] = {"type": "NoOp"}
#: An instruction phase holds with nothing it does.
_LEFT = frozenset({"NoOp", "Unimplemented"})
#: A node whose condition is met.
_MET: dict[str, Any] = {"condition": None, "else_ability": None}
#: What an ability holds beside its effect that says how it is carried out.
_INSTRUCTIONS = (
    "condition",
    "sub_ability",
    "else_ability",
    "multi_target",
    "distribute",
    "duration",
)


def way_id(oid: str, way: str) -> str:
    """The id the trees and records of ``oid`` read on ``way`` answer to."""
    return f"{oid}{_MARK}{way}"


def split_id(oid: str) -> tuple[str, str]:
    """The card's own oracle id and the way, ``""`` for the card as printed."""
    own, _, way = oid.partition(_MARK)
    return own, way


def _answer(cond: Any, way: str) -> Any:  # noqa: ANN401 - a raw phase record
    """``cond`` with the payment's question answered: ``True``, ``False``, or what is
    still asked."""
    kind = cond.get("type") if isinstance(cond, dict) else None
    if kind in _ASKED:
        # a cost paid once is not paid twice ("if it was kicked twice")
        return cond if (cond.get("min_count") or 1) > 1 else way == PAID
    if kind == "Not":
        inner = _answer(cond.get("condition"), way)
        return not inner if isinstance(inner, bool) else {**cond, "condition": inner}
    if kind in ("And", "Or"):
        ends = kind == "Or"
        left = []
        for part in cond.get("conditions") or ():
            got = _answer(part, way)
            if got is ends:
                return ends
            if not isinstance(got, bool):
                left.append(got)
        if not left:
            return not ends
        return left[0] if len(left) == 1 else {**cond, "conditions": left}
    return cond


def _asks_instead(node: dict) -> bool:
    return (node.get("condition") or {}).get("type") == _INSTEAD


def _unread(node: dict) -> bool:
    return (node.get("effect") or {}).get("type") in _LEFT


def _bare(node: dict, *names: str) -> dict:
    return {k: v for k, v in node.items() if k not in names}


def _after(node: dict) -> dict | None:
    """The next sentence after ``node``: what only continues it goes with it."""
    sub = node.get("sub_ability")
    while isinstance(sub, dict) and sub.get("sub_link") != _NEXT:
        sub = sub.get("sub_ability")
    return sub


def _in_place(above: dict, node: dict) -> dict:
    """``node``'s instruction in the place of ``above``'s, aimed as that one was where
    it is aimed by it."""
    out = {**above, **_bare(node, "condition", "else_ability", "sub_link")}
    effect, was = node.get("effect") or {}, above.get("effect") or {}
    if (effect.get("target") or {}).get("type") == "ParentTarget" and "target" in was:
        out["effect"] = {**effect, "target": was["target"]}
    out["sub_ability"] = node.get("sub_ability")
    return out


def _ability(node: dict | None, way: str) -> dict | None:
    """One instruction and the chain below it on this way, ``None`` where nothing of it
    is left."""
    if node is None:
        return None
    sub = node.get("sub_ability")
    if isinstance(sub, dict) and _asks_instead(sub):
        if way == PAID and _unread(sub):
            # what stands in its place is not read: the plain line is the floor
            node = {**node, "sub_ability": _after(sub)}
        elif way == PAID:
            node = _in_place(node, sub)
        else:
            node = {**node, "sub_ability": sub.get("else_ability") or _after(sub)}
    if _asks_instead(node):
        # an "instead" printed first, the plain instruction its "otherwise"
        if way != PAID:
            return _ability(node.get("else_ability") or _after(node), way)
        node = {**node, **_MET}
    held = _answer(node.get("condition"), way)
    if held is False:
        return _ability(node.get("else_ability") or _after(node), way)
    if held is True:
        node = {**node, **_MET}
    elif held is not node.get("condition"):
        node = {**node, "condition": held}
    out = dict(node)
    for name in ("sub_ability", "else_ability"):
        if isinstance(node.get(name), dict):
            out[name] = _ability(node[name], way)
    return out


def _idle(node: object) -> dict:
    """An ability that does nothing, in the place of ``node``."""
    held = node if isinstance(node, dict) else {"kind": "Spell"}
    gone = dict.fromkeys(name for name in _INSTRUCTIONS if name in held)
    return {**held, **gone, "effect": dict(_NOTHING)}


def _event(item: dict, way: str) -> dict:
    """A trigger or a replacement on this way."""
    held = _answer(item.get("condition"), way)
    body = item.get("execute")
    if held is False:
        return {**item, "condition": None, "execute": _idle(body)}
    out = {**item, "condition": None if held is True else held}
    if isinstance(body, dict):
        out["execute"] = _ability(body, way) or _idle(body)
    return out


def _parked(node: object) -> bool:
    """Whether a clause phase leaves unparsed is in ``node``."""
    if isinstance(node, dict):
        kind = node.get("type")
        return kind == "Unimplemented" or any(map(_parked, node.values()))
    return isinstance(node, list) and any(map(_parked, node))


def _unsaid(was: dict, now: dict) -> dict:
    """``now`` without its printed words where an answer changed it: they still ask "if
    it was kicked", which the recovery stage would mark as a condition no node carries
    (``recovery.mark_unread``). A parked clause is read from them: kept there."""
    if now == was or _parked(now):
        return now
    out = {**now, "description": None} if "description" in now else now
    body = out.get("execute")
    if isinstance(body, dict) and "description" in body:
        out = {**out, "execute": {**body, "description": None}}
    return out


def settled(rec: dict, way: str) -> dict:
    """The face record ``rec`` of a card cast on ``way`` (the module docstring)."""
    out = dict(rec)
    if rec.get("abilities"):
        out["abilities"] = [
            _unsaid(a, _ability(a, way) or _idle(a)) for a in rec["abilities"]
        ]
    for name in ("triggers", "replacements"):
        if rec.get(name):
            out[name] = [_unsaid(item, _event(item, way)) for item in rec[name]]
    return out


def still_asks(rec: object) -> bool:
    """Whether a settled record still asks about its own payment (a limit on modes, a
    condition nested where no answer reaches): the cost itself does not count."""
    if isinstance(rec, dict):
        if rec.get("type") in _ASKED or rec.get("type") == _INSTEAD:
            return True
        return any(
            still_asks(v)
            for k, v in rec.items()
            if k not in ("additional_cost", "keywords")
        )
    return isinstance(rec, list) and any(map(still_asks, rec))


__all__ = ["PAID", "PLAIN", "WAYS", "settled", "split_id", "still_asks", "way_id"]
