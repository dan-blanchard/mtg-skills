"""One printed sentence, read whole (phase: ``oracle_effect/sequence.rs`` and
``clause_shell.rs``).

``[Then] [if <condition>,] <instruction>[, then | and <instruction>]... [if
<condition>].`` Each instruction is read with what the one before it acted on, and
keeps where it stands, so that it can be laid beside phase's own bodies."""

from __future__ import annotations

from dataclasses import dataclass, replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import ParseContext
from mtg_utils._card_ir.oracle.oracle_condition import (
    Condition,
    condition,
    lower,
    spoken_of,
)
from mtg_utils._card_ir.oracle.oracle_effect import instruction
from mtg_utils._card_ir.oracle.oracle_effect.body import Body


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


_JOINT = comb.alt(*(comb.tag(j) for j in (", then ", ", and ", " and ", ", ")))
_OPENING = comb.opt(comb.tag("then "))


def sentence(ctx: ParseContext, words: str, at: int = 0) -> Sentence | None:
    """``words`` from ``at`` to its full stop, every word of them, or nothing."""
    size, ctx = len(words), replace(ctx, actor=None)
    opened = _OPENING.run(words[at:])
    rest = opened[1] if opened else words[at:]
    start, before = size - len(rest), ctx
    guarded = comb.seq(comb.tag("if "), condition(ctx), comb.tag(", ")).run(rest)
    guard = None
    if guarded is not None:
        (_if, guard, _comma), rest = guarded
        ctx = ctx.guarded(spoken_of(guard))
    clauses: list[Clause] = []
    while True:
        read = instruction(ctx).run(rest)
        if read is None:
            return None
        clauses.append(Clause(size - len(rest), size - len(read[1]), read[0]))
        ctx, rest = (
            ctx.after(
                read[0].acted_on,
                read[0].actor,
                chose=read[0].declares is not None,
            ),
            read[1],
        )
        joint = _JOINT.run(rest)
        if joint is None:
            break
        rest = joint[1]
    behind = comb.seq(comb.tag(" if "), condition(ctx)).run(rest)
    if behind is not None and guard is None:
        node = lower(behind[0][1], "instruction", ctx)
        if node is None:
            return None
        last = clauses[-1]
        clauses[-1] = Clause(last.start, size - len(behind[1]), last.body, node)
        rest = behind[1]
    if rest not in ("", "."):
        return None
    return Sentence(guard, start, tuple(clauses), before, ctx)
