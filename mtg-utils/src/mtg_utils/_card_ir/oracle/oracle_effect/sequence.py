"""One printed sentence, read whole (phase: ``oracle_effect/sequence.rs`` and
``clause_shell.rs``).

``[Then] [if <condition>,] [for each opponent,] <instruction>[, then | and
<instruction>]... [if <condition>][, where X is <amount>].`` Each instruction is read
with what the one before it acted on, and keeps where it stands, so that it can be laid
beside phase's own bodies. "<instruction> or <instruction>" is one, a choice, and stands
alone or beside a "then": "draw a card and gain 2 life or discard a card" does not tell
what the choice is between, nor "draw a card or gain 2 life if ..." what is under the
condition."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import ParseContext, chosen_player
from mtg_utils._card_ir.oracle.oracle_condition import (
    Condition,
    YouDid,
    condition,
    lower,
    spoken_of,
    zone_asked,
)
from mtg_utils._card_ir.oracle.oracle_effect import instruction
from mtg_utils._card_ir.oracle.oracle_effect.body import Body
from mtg_utils._card_ir.oracle.oracle_effect.imperative import (
    OF_EACH,
    delayed,
    either_of,
    for_each,
)
from mtg_utils._card_ir.oracle.oracle_nom import X, one_of, say
from mtg_utils._card_ir.oracle.oracle_target import already_named


@dataclass(frozen=True)
class Clause:
    """One instruction, where it stands and the "if" behind it."""

    start: int
    end: int
    body: Body
    only_if: dict | None = None


@dataclass(frozen=True)
class Sentence:
    """The condition in front (read, not yet written: its place says how), where it
    stands, the instructions, and what they named."""

    guard: Condition | None
    start: int
    clauses: tuple[Clause, ...]
    before: ParseContext
    after: ParseContext


#: "When you do, ": what was given a choice was done (phase: ``WhenYouDo``), a trigger
#: of its own that chooses its targets then (CR 603.12).
_WHEN_YOU_DO = comb.value(YouDid(at_once=False), comb.tag("when you do, "))
#: What a delayed trigger waits for, by phase's condition for it.
_LEAVES = one_of(
    {"dies": "WhenDies", "leaves the battlefield": "WhenLeavesPlayFiltered"}
)


def _delayed(ctx: ParseContext, words: str) -> tuple[Body, str] | None:
    """ "When that creature dies this turn, <instruction>": one instruction."""
    event = say("when", already_named(ctx), _LEAVES, "this turn,").run(words)
    if event is None or event[1][:1] != " ":
        return None
    (thing, waits), rest = event
    then = instruction(replace(ctx, last=thing.named(), guard=None)).run(rest[1:])
    made = None if then is None else delayed(thing, waits, then[0])
    return None if then is None or made is None else (made, then[1])


_JOINT = comb.alt(*(comb.tag(j) for j in (", then ", ", and ", " and ", ", ")))
_OPENING = comb.opt(comb.tag("then "))

#: Of which players the one target each is chosen, by phase's ``PlayerCount``, and the
#: least of them: "any number" may be none (CR 107.1c).
_PER_PLAYER = comb.seq(
    comb.tag("for "),
    one_of(
        {
            "each opponent": ("Opponent", 1),
            "each player": ("All", 1),
            "any number of opponents": ("Opponent", 0),
        }
    ),
    comb.tag(", "),
).map(lambda read: read[1])


# ── Where X is an amount ─────────────────────────────────────────────────────

#: The amounts "where X is <amount>" may say, each an arm of ``oracle_quantity``'s: none
#: is read yet, and such a sentence stays unread.
AMOUNTS: tuple[Callable[[ParseContext], comb.Parser[dict]], ...] = ()
_WHERE_X = comb.tag(", where X is ")


def _with_x(node: object, amount: dict) -> object:
    """``node`` with ``amount`` in the place of each X."""
    if node == X:
        return amount
    if isinstance(node, list):
        return [_with_x(held, amount) for held in node]
    if isinstance(node, dict):
        return {name: _with_x(held, amount) for name, held in node.items()}
    return node


def _counts_x(clause: Clause) -> bool:
    """Whether the X of ``clause`` is how much, or how many, its instruction does."""
    own = {name: held for name, held in clause.body.effect.items() if held != X}
    return _with_x(own, {}) == own


def _where_x_is(
    ctx: ParseContext, clauses: list[Clause], rest: str
) -> tuple[list[Clause], str] | None:
    """The clauses with their X said, and what is left. Nothing where one of the two
    stands without the other: an X that nobody tells is not an amount of ours, but for
    the one that was paid, where it is an instruction's own number: phase writes that
    as it stands, and the X of a boost in two other forms."""
    unsaid = [c for c in clauses if _with_x(c.body.effect, {}) != c.body.effect]
    amounts = comb.alt(*(arm(ctx) for arm in AMOUNTS))
    read = comb.seq(_WHERE_X, amounts).run(rest)
    if read is None or not unsaid:
        told = not unsaid or (ctx.paid_x and all(map(_counts_x, unsaid)))
        return (clauses, rest) if told else None
    (_where, amount), left = read
    said = []
    for clause in clauses:
        effect = _with_x(clause.body.effect, amount)
        body = replace(clause.body, effect=effect)
        said.append(replace(clause, body=body))
    said[-1] = replace(said[-1], end=clauses[-1].end + len(rest) - len(left))
    return said, left


def _instruction(ctx: ParseContext, words: str) -> tuple[Body, str] | None:
    """One instruction, or a choice of two."""
    read = instruction(ctx).run(words)
    either = None if read is None else comb.tag(" or ").run(read[1])
    if read is None or either is None:
        return read
    second = instruction(ctx).run(either[1])
    chosen = None if second is None else either_of(ctx, read[0], second[0])
    return None if chosen is None or second is None else (chosen, second[1])


def _declared(body: Body) -> dict | None:
    """The player an instruction chose, as phase names them behind it."""
    return chosen_player({"effect": body.effect, **body.fields()})


def _is_a_choice(body: Body) -> bool:
    return body.effect["type"] == "ChooseOneOf"


def _tells_apart(joint: tuple[str, str] | None) -> bool:
    """Whether a choice ends, or begins, at ``joint``."""
    return joint is None or joint[0] == ", then "


def sentence(ctx: ParseContext, words: str, at: int = 0) -> Sentence | None:
    """``words`` from ``at`` to its full stop, every word of them, or nothing."""
    size, ctx = len(words), replace(ctx, actor=None)
    opened = _OPENING.run(words[at:])
    rest = opened[1] if opened else words[at:]
    start, before = size - len(rest), ctx
    guarded = comb.seq(comb.tag("if "), condition(ctx), comb.tag(", ")).run(rest)
    guard = None
    if (did := _WHEN_YOU_DO.run(rest)) is not None:
        guard, rest = did
    elif guarded is not None:
        (_if, guard, _comma), rest = guarded
        ctx = ctx.guarded(spoken_of(guard))
        ctx = replace(ctx, stands=zone_asked(guard) or ctx.stands)
    head_at, each = size - len(rest), _PER_PLAYER.run(rest)
    if each is not None:
        ctx, rest = replace(ctx, player=OF_EACH), each[1]
    clauses: list[Clause] = []
    joined = None
    waits = None if each or guard else _delayed(ctx, rest)
    while True:
        read = waits or _instruction(ctx, rest)
        if read is None:
            return None
        if each is not None:
            one = for_each(read[0], *each[0])
            if one is None:
                return None
            ctx, read = replace(ctx, player=None), (one, read[1])
        # "for each opponent, " says how many targets: it is part of its instruction
        begins = size - len(rest) if clauses or each is None else head_at
        at_words = (begins, size - len(read[1]))
        clauses.append(Clause(*at_words, read[0]))
        if read[0].also is not None:
            clauses.append(Clause(*at_words, read[0].also))
        ctx, rest = (
            ctx.after(
                read[0].acted_on,
                read[0].actor,
                chose=read[0].declares is not None,
                who=_declared(read[0]),
            ),
            read[1],
        )
        if read[0].effect["type"] == "ChangeZone":
            ctx = replace(ctx, stands=None)
        joint = None if waits or _WHERE_X.run(rest) else _JOINT.run(rest)
        if _is_a_choice(read[0]) and not all(map(_tells_apart, (joined, joint))):
            return None
        if joint is None:
            break
        joined, rest = joint, joint[1]
    behind = comb.seq(comb.tag(" if "), condition(ctx)).run(rest)
    if behind is not None and guard is None:
        (_if, asks), rest = behind
        node, last = lower(asks, "instruction", ctx), clauses[-1]
        if node is None or _is_a_choice(last.body):
            return None
        clauses[-1] = Clause(last.start, size - len(rest), last.body, node)
    told = _where_x_is(ctx, clauses, rest)
    if told is None or told[1] not in ("", "."):
        return None
    clauses = told[0]
    return Sentence(guard, start, tuple(clauses), before, ctx)
