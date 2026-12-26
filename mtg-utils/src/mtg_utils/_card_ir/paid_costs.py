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

A card with more ways than two (:func:`cast_way`) is read the same way: a set of its
modes, each at a cost of its own (spree, CR 702.172a; tiered, CR 702.183a; escalate, CR
702.120a; entwine, CR 702.42a), the others doing nothing in their places; one, the other
or both of two kickers; a cost paid N times, each count of the payments answered N
(multikicker, CR 702.33c; squad, CR 702.157a); overload's "each" for "target" (CR
702.96a); the text without the words in square brackets (cleave, CR 702.148a), which
phase writes beside the printed one.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Iterable

#: The two ways of a card with one optional additional cost.
PLAIN = "plain"
PAID = "paid"
WAYS = (PLAIN, PAID)
#: A card cast from its owner's graveyard (its second cast): every "if this spell was
#: cast from a graveyard" holds.
FROM_THE_YARD = "from the graveyard"
#: A card with more ways than two (:func:`cast_way`): which of its modes are taken
#: ("modes:0+2"), which of its two kickers are paid ("kicks:0+1", "kicks:" none), how
#: often a cost that may be paid any number of times is ("times:3"), or its overload
#: cost in place of its own ("each:0", "each:1"), or its cleave cost ("words:0",
#: "words:1").
MODES = "modes"
KICKS = "kicks"
TIMES = "times"
EACH = "each"
WORDS = "words"
#: Which arm of "sacrifice a creature or pay {3}{B}" is paid ("arm:1").
ARMS = "arm"
#: phase's names of a card's two kickers, in printed order.
_KICKER = {"First": 0, "Second": 1}
#: phase's counts of the payments made (CR 702.33c, 702.157a, 702.56a).
_PAYMENTS = frozenset({"KickerCount", "AdditionalCostPaymentCountFor"})
#: An instruction aimed at one object, as phase writes it on every such object: what
#: "each" for "target" makes of it (CR 702.96a), with what that form holds besides.
_ON_EACH: dict[str, tuple[str, tuple[str, ...]]] = {
    "Destroy": ("DestroyAll", ("target", "cant_regenerate")),
    "Bounce": ("BounceAll", ("target",)),
    "DealDamage": ("DamageAll", ("amount", "target")),
    "ChangeZone": ("ChangeZoneAll", ("origin", "destination", "target")),
    "PutCounter": ("PutCounterAll", ("counter_type", "count", "target")),
    "Counter": ("CounterAll", ("target",)),
}
#: The keywords whose cost is paid in place of the card's own and changes its text, as
#: phase names them.
_OTHER_TEXT = frozenset({"Overload", "Cleave"})
#: Between a card's oracle id and the way it is read on (:func:`way_id`).
_MARK = "#way:"
#: Ends an id that names lines taken out of the card's trees, each ``<tree>.<unit>``
#: (``links.opened.as_read``).
HIDDEN = "#without:"
#: phase's count of a cost that takes any number (its u32 maximum); since v0.148.0 some
#: costs say it in a word ("X", "any-number").
ANY_NUMBER = 0xFFFF_FFFF

_ASKED = frozenset({"AdditionalCostPaid", "CastViaKicker"})
_INSTEAD = "AdditionalCostPaidInstead"
_NEXT = "SequentialSibling"
#: phase's name of a static that changes a cost.
_CUT = "ModifyCost"
_NOTHING: dict[str, Any] = {"type": "NoOp"}
#: What a promised gift hands over.
_GIFT = "GiftDelivery"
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


def cost_count(cost: dict) -> int:
    """How many ``cost`` asks for: its number, :data:`ANY_NUMBER` where its payer
    chooses ("exile X cards from your graveyard", CR 107.3a; "any number of"), 0 where
    it names none. The one reader of a cost record's count: phase writes a number, a
    word or a quantity."""
    many = cost.get("count")
    if isinstance(many, dict) and many.get("type") == "Fixed":
        many = many.get("value")
    if many is None:
        return 0
    return many if isinstance(many, int) else ANY_NUMBER


def way_id(oid: str, way: str) -> str:
    """The id the trees and records of ``oid`` read on ``way`` answer to."""
    own, mark, taken = oid.partition(HIDDEN)
    return f"{own}{_MARK}{way}{mark}{taken}"


def split_id(oid: str) -> tuple[str, str]:
    """The card's own oracle id and the way, ``""`` for the card as printed."""
    own, _, way = oid.partition(HIDDEN)[0].partition(_MARK)
    return own, way


def cast_way(kind: str, picks: Iterable[int]) -> str:
    """The way of ``kind`` (:data:`MODES` and its kin) that takes ``picks``."""
    return f"{kind}:{'+'.join(map(str, picks))}"


def picks_of(way: str) -> tuple[str, tuple[int, ...]]:
    """A way's kind and what it takes (:func:`cast_way`); a kind alone for the two ways
    of a card with one payment."""
    kind, _, taken = way.partition(":")
    return kind, tuple(int(n) for n in taken.split("+") if n)


def _pays(way: str) -> bool:
    """Whether ``way`` pays any of its card's extra cost."""
    kind, taken = picks_of(way)
    return (
        way in (PAID, FROM_THE_YARD)
        or (kind == KICKS and bool(taken))
        or sum(taken) > 0
    )


def _paid(cond: dict, way: str) -> bool | None:
    """Whether the payment ``cond`` asks about is made on ``way``, ``None`` where the
    way does not say."""
    least = cond.get("min_count") or 1
    kind, taken = picks_of(way)
    if kind == TIMES:
        return sum(taken) >= least
    if kind == KICKS:
        which = _KICKER.get(str(cond.get("variant")))
        return which in taken if which is not None else len(taken) >= least
    # a cost paid once is not paid twice ("if it was kicked twice")
    return None if least > 1 or way not in WAYS else way == PAID


def _asks_the_yard(cond: Any) -> bool:  # noqa: ANN401 - a raw phase record
    return (
        isinstance(cond, dict)
        and cond.get("type") == "WasCast"
        and cond.get("zone") == "Graveyard"
    )


def _not_from_a_hand(cond: Any) -> bool:  # noqa: ANN401 - a raw phase record
    """Whether a condition is "cast from anywhere other than your hand"."""
    asked = cond.get("condition") if isinstance(cond, dict) else None
    return (
        isinstance(asked, dict)
        and (cond.get("type"), asked.get("type")) == ("Not", "WasCast")
        and asked.get("zone") == "Hand"
    )


def turns_from_the_yard(rec: Any) -> bool:  # noqa: ANN401 - a raw phase record
    """Whether the record's card turns over only where it was cast from a graveyard:
    its back face stands on the battlefield on its second cast alone."""
    if isinstance(rec, dict):
        effect = rec.get("effect") or {}
        if _asks_the_yard(rec.get("condition")) and effect.get("enter_transformed"):
            return True
        return any(map(turns_from_the_yard, rec.values()))
    return isinstance(rec, list) and any(map(turns_from_the_yard, rec))


def asks_the_yard(rec: Any) -> bool:  # noqa: ANN401 - a raw phase record
    """Whether the record asks if its card was cast from a graveyard, or from anywhere
    other than a hand."""
    if isinstance(rec, dict):
        asks = _asks_the_yard(rec) or _not_from_a_hand(rec)
        return asks or any(map(asks_the_yard, rec.values()))
    return isinstance(rec, list) and any(map(asks_the_yard, rec))


def _answer(cond: Any, way: str) -> Any:  # noqa: ANN401 - a raw phase record
    """``cond`` with the payment's question answered: ``True``, ``False``, or what is
    still asked."""
    kind = cond.get("type") if isinstance(cond, dict) else None
    if way == FROM_THE_YARD and kind == "WasCast":
        # it was cast, and from there: from no hand
        return cond.get("zone") in (None, "Graveyard")
    if kind in _ASKED:
        held = _paid(cond, way)
        return cond if held is None else held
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


def _asks_instead(node: dict, way: str) -> bool:
    cond = node.get("condition") or {}
    if way == FROM_THE_YARD:
        # "if this spell was cast from a graveyard, create ten of those instead"
        return cond.get("type") == "ConditionInstead" and _asks_the_yard(
            cond.get("inner")
        )
    inner = cond.get("inner") or {}
    # "instead, if ...": phase's own type for the payment's, or its general one
    return cond.get("type") == _INSTEAD or (
        cond.get("type") == "ConditionInstead" and inner.get("type") in _ASKED
    )


def _unread(node: dict) -> bool:
    return (node.get("effect") or {}).get("type") in _LEFT


def _moves_the_found(node: dict, way: str) -> bool:
    """ "If ... cast from a graveyard, put that card onto the battlefield instead": no
    family reads the move of a card just found."""
    kind = (node.get("effect") or {}).get("type")
    return way == FROM_THE_YARD and kind == "ChangeZone"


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
    aim = (effect.get("target") or {}).get("type")
    # a spell has no source that triggered it: "that creature" is the one it aims at
    same = aim == "ParentTarget" or (
        aim == "TriggeringSource" and above.get("kind") == "Spell"
    )
    if same and "target" in was:
        out["effect"] = {**effect, "target": was["target"]}
    out["sub_ability"] = node.get("sub_ability")
    return out


def _ability(node: dict | None, way: str) -> dict | None:
    """One instruction and the chain below it on this way, ``None`` where nothing of it
    is left."""
    if node is None:
        return None
    sub = node.get("sub_ability")
    if isinstance(sub, dict) and _asks_instead(sub, way):
        if _moves_the_found(sub, way):
            # LOW: the plain line is the floor, as the first cast reads it
            return node
        if _pays(way) and _unread(sub):
            # what stands in its place is not read: the plain line is the floor
            node = {**node, "sub_ability": _after(sub)}
        elif _pays(way):
            node = _in_place(node, sub)
        else:
            node = {**node, "sub_ability": sub.get("else_ability") or _after(sub)}
    if _asks_instead(node, way):
        # an "instead" printed first, the plain instruction its "otherwise"
        if not _pays(way):
            return _ability(node.get("else_ability") or _after(node), way)
        node = {**node, **_MET}
    held = _answer(node.get("condition"), way)
    if held is False:
        return _ability(node.get("else_ability") or _after(node), way)
    if way == PLAIN and (node.get("effect") or {}).get("type") == _GIFT:
        # "if this spell's gift cost was paid" (CR 702.174b), which phase leaves unsaid
        # on a spell: the rest of the spell happens either way
        return _ability(node.get("sub_ability"), way)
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


def _counted(node: Any, times: int) -> Any:  # noqa: ANN401 - a raw phase record
    """``node`` with each count of the payments made answered ``times``."""
    if isinstance(node, dict):
        asked = node.get("qty")
        if (
            node.get("type") == "Ref"
            and isinstance(asked, dict)
            and asked.get("type") in _PAYMENTS
        ):
            return {"type": "Fixed", "value": times}
        out = {k: _counted(v, times) for k, v in node.items()}
        inner = out.get("inner")
        if (
            out.get("type") == "Multiply"
            and inner != node.get("inner")
            and isinstance(inner, dict)
            and inner.get("type") == "Fixed"
        ):
            # "2 life for each time it was kicked"
            return {"type": "Fixed", "value": out["factor"] * inner["value"]}
        return out
    if isinstance(node, list):
        return [_counted(v, times) for v in node]
    return node


def _none_made(node: dict) -> bool:
    """Whether the instruction asks for as many as the payments made, and none was: it
    makes, gives or aims at nothing."""
    asked = [
        *(node.get("effect") or {}).values(),
        *(node.get("multi_target") or {}).values(),
    ]
    return any(
        isinstance(n, dict)
        and (_counted(n, 0) != n)
        and _counted(n, 0) == {"type": "Fixed", "value": 0}
        for n in asked
    )


def _nothing_paid(node: Any) -> Any:  # noqa: ANN401 - a raw phase record
    """``node`` on a cast that pays nothing: each instruction counting the payments
    (:func:`_none_made`) does nothing, in its place."""
    if isinstance(node, list):
        return [_nothing_paid(v) for v in node]
    if not isinstance(node, dict):
        return node
    if isinstance(node.get("effect"), dict) and _none_made(node):
        return _unsaid(node, _nothing_paid(_after(node)) or _idle(node))
    return {k: _nothing_paid(v) for k, v in node.items()}


def _only_modes(rec: dict, taken: tuple[int, ...]) -> dict:
    """``rec`` with the modes of ``taken`` alone, the others in their places doing
    nothing. One mode keeps its mark as an option of the choice; several happen on one
    cast, as the lines of a spell that asks for no choice."""
    spells = [i for i, a in enumerate(rec["abilities"]) if a.get("kind") == "Spell"]
    held = {spells[mode] for mode in taken}
    out = dict(rec)
    out["abilities"] = [
        a if i in held or i not in spells else _unsaid(a, _idle(a))
        for i, a in enumerate(rec["abilities"])
    ]
    modal = _bare(rec["modal"], "mode_costs", "entwine_cost")
    one = {**modal, "min_choices": 1, "max_choices": 1}
    out["modal"] = one if len(taken) == 1 else None
    return out


def _granted_to_each(effect: dict) -> dict | None:
    """A grant to its target ("target creature you control gains hexproof") as one to
    each such permanent, ``None`` for another instruction."""
    statics = effect.get("static_abilities") or ()
    if effect.get("type") != "GenericEffect" or not statics:
        return None
    if any((s.get("affected") or {}).get("type") != "ParentTarget" for s in statics):
        return None
    each = [{**s, "affected": effect["target"]} for s in statics]
    return {**effect, "target": None, "static_abilities": each}


def on_each(rec: dict) -> dict | None:
    """``rec`` with "target" in its text read "each" (CR 702.96a), ``None`` where an
    instruction it aims has no such form of phase's (:data:`_ON_EACH`)."""

    def turned(node: dict) -> dict | None:
        effect = node.get("effect") or {}
        aimed = (effect.get("target") or {}).get("type") in ("Typed", "Or", "And")
        out = dict(node)
        if aimed:
            granted = _granted_to_each(effect)
            form = _ON_EACH.get(str(effect.get("type")))
            if granted is None and form is None:
                return None
            if form is not None:
                name, kept = form
                granted = {k: v for k, v in effect.items() if k in kept}
                granted = {"type": name, **granted}
            out["effect"] = granted
        elif _unread(node) or effect.get("type") == "TargetOnly":
            return None
        if isinstance(node.get("sub_ability"), dict):
            out["sub_ability"] = turned(node["sub_ability"])
            if out["sub_ability"] is None:
                return None
        return out

    abilities = [turned(a) for a in rec.get("abilities") or ()]
    if not abilities or None in abilities:
        return None
    return {**rec, "abilities": abilities}


def without_brackets(rec: dict) -> dict | None:
    """``rec`` cast for its cleave cost: phase's own second reading of it, the words in
    square brackets removed (CR 702.148a); ``None`` where it holds none."""
    other = rec.get("cleave_variant")
    return {**rec, **other} if other else None


def _one_text(rec: dict) -> dict:
    """``rec`` without the keyword whose cost is a way of its own."""
    kept = [
        k
        for k in rec.get("keywords") or ()
        if (next(iter(k)) if isinstance(k, dict) else k) not in _OTHER_TEXT
    ]
    return {**rec, "keywords": kept}


def _limits(node: Any, way: str) -> Any:  # noqa: ANN401 - a raw phase record
    """``node`` with each limit on its modes that asks about the payment answered
    ("choose one. If this spell was kicked, choose both instead", CR 700.2d)."""
    if isinstance(node, list):
        return [_limits(item, way) for item in node]
    if not isinstance(node, dict):
        return node
    out = {k: _limits(v, way) for k, v in node.items()}
    kept = []
    for limit in out.get("constraints") or ():
        asked = isinstance(limit, dict) and limit.get("type") == "ConditionalMaxChoices"
        met = _paid(limit.get("condition") or {}, way) if asked else None
        if met is None:
            kept.append(limit)
        else:
            most = limit["max_choices" if met else "otherwise_max_choices"]
            out["max_choices"] = most
            # "both instead": the paid way takes them all
            every = met and most == out.get("mode_count")
            out["min_choices"] = most if every else out.get("min_choices", 1)
    if "constraints" in out:
        out["constraints"] = kept
    return out


def settled(rec: dict, way: str) -> dict:
    """The face record ``rec`` of a card cast on ``way`` (the module docstring)."""
    kind, taken = picks_of(way)
    if kind == MODES:
        return _only_modes(rec, taken) if rec.get("modal") else rec
    if kind == ARMS:
        return rec  # the arms do the same: only what they are paid with differs
    if kind == EACH:
        return _one_text((on_each(rec) if sum(taken) else None) or rec)
    if kind == WORDS:
        return _one_text((without_brackets(rec) if sum(taken) else None) or rec)
    if kind == TIMES:
        paid = sum(taken)
        rec = {
            k: _counted(v if paid else _nothing_paid(v), paid)
            if k in ("abilities", "triggers", "replacements")
            else v
            for k, v in rec.items()
        }
    out = dict(rec)
    if rec.get("abilities"):
        out["abilities"] = [
            _unsaid(a, _limits(_ability(a, way), way) or _idle(a))
            for a in rec["abilities"]
        ]
    for name in ("triggers", "replacements"):
        if rec.get(name):
            out[name] = [
                _unsaid(item, _limits(_event(item, way), way)) for item in rec[name]
            ]
    return out


def still_asks(rec: object) -> bool:
    """Whether a settled record still asks about its own payment (a limit on modes, a
    condition nested where no answer reaches): the cost itself does not count."""
    if isinstance(rec, dict):
        if rec.get("type") in _ASKED or rec.get("type") == _INSTEAD:
            return True
        if _CUT in str(rec.get("mode")):
            return False  # the mana it takes off is the way's own (``ways.Price.cut``)
        return any(
            still_asks(v)
            for k, v in rec.items()
            if k not in ("additional_cost", "keywords")
        )
    return isinstance(rec, list) and any(map(still_asks, rec))


__all__ = [
    "ARMS",
    "EACH",
    "FROM_THE_YARD",
    "KICKS",
    "MODES",
    "PAID",
    "PLAIN",
    "TIMES",
    "WAYS",
    "WORDS",
    "asks_the_yard",
    "cast_way",
    "on_each",
    "picks_of",
    "settled",
    "split_id",
    "still_asks",
    "turns_from_the_yard",
    "way_id",
    "without_brackets",
]
