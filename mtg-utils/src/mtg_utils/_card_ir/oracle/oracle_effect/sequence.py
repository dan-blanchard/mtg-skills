"""One printed sentence, read whole (phase: ``oracle_effect/sequence.rs`` and
``clause_shell.rs``).

``[Then] [if <condition>,] [for each opponent, | for each of those <kind>,]
<instruction>[ for each <thing>][, then | and <instruction>]... [if <condition>]
[, where X is <amount>].`` Each instruction is read with what the one before it acted
on, and keeps where it stands, so that it can be laid beside phase's own bodies.
"<instruction> or <instruction>" is one, a choice, and stands alone or beside a "then":
"draw a card and gain 2 life or discard a card" does not tell what the choice is
between, nor "draw a card or gain 2 life if ..." what is under the condition."""

from __future__ import annotations

from dataclasses import dataclass, replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import (
    PARENT,
    UNTOLD,
    ParseContext,
    chosen_player,
)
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
    chooses_no_target,
    delayed,
    either_of,
    for_each,
)
from mtg_utils._card_ir.oracle.oracle_nom import COLORS, X, fixed, one_of, say
from mtg_utils._card_ir.oracle.oracle_quantity import (
    OF_X,
    amount,
    counted,
    multiplied,
    those,
)
from mtg_utils._card_ir.oracle.oracle_target import already_named


@dataclass(frozen=True)
class Clause:
    """One instruction, where it stands and the "if" behind it."""

    start: int
    end: int
    body: Body
    only_if: dict | None = None
    told_at: int | None = None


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

#: The comma stands inside the quote where a quoted ability ends the instruction.
_WHERE_X = comb.seq(comb.opt(comb.tag(",")), comb.tag(" where X is "))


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
    read = comb.seq(_WHERE_X, amount(ctx, OF_X)).run(rest)
    if read is None or not unsaid:
        told = not unsaid or (ctx.paid_x and all(map(_counts_x, unsaid)))
        return (clauses, rest) if told else None
    (_where, counts), left = read
    said = []
    for clause in clauses:
        effect = _with_x(clause.body.effect, counts)
        body = replace(clause.body, effect=effect)
        said.append(replace(clause, body=body))
    ends = clauses[-1].end
    front = ends + len(", ")
    said[-1] = replace(said[-1], end=ends + len(rest) - len(left), told_at=front)
    return said, left


# ── For each of so many ──────────────────────────────────────────────────────


def _for_each_behind(ctx: ParseContext, read: Body, rest: str) -> tuple[Body, str]:
    """``read`` with the "for each <thing>" said behind it, if one is."""
    behind = comb.seq(comb.tag(" for each "), counted(ctx)).run(rest)
    many = None if behind is None else multiplied(read.effect, behind[0][1])
    if behind is None or many is None or read.also is not None:
        return read, rest
    return replace(read, effect=many), behind[1]


def _done_for_each(body: Body, members: dict) -> Body | None:
    """``body`` done once for each of the objects named before. Nothing where it chooses
    targets or players of its own, or is itself done more than once."""
    alone = Body(body.effect, body.duration, body.optional, condition=body.condition)
    on = body.effect.get("attach_to") or body.effect.get("target")
    if alone.fields() != body.fields() or body.also is not None:
        return None
    if on != PARENT and not chooses_no_target(body):
        return None
    return replace(body, repeat_for=members, acted_on=UNTOLD)


def _instruction(ctx: ParseContext, words: str) -> tuple[Body, str] | None:
    """One instruction, or a choice of two."""
    read = instruction(ctx).run(words)
    either = None if read is None else comb.tag(" or ").run(read[1])
    if read is None or either is None:
        return read
    second = instruction(ctx).run(either[1])
    chosen = None if second is None else either_of(ctx, read[0], second[0])
    return None if chosen is None or second is None else (chosen, second[1])


def _for_each_color(ctx: ParseContext, words: str) -> tuple[Body, str] | None:
    """ "[for each color,] return up to one target card of that color ...": a target for
    each of the five colors (CR 105.1), one instruction each, as phase has a list of
    targets ("destroy target artifact, target creature, ..." - Decimate)."""
    reads = [_instruction(replace(ctx, color=color), words) for color in COLORS]
    found = [read for read in reads if read is not None]
    if len(found) != len(COLORS):
        return None
    (first, rest), *more = found
    one = first.multi_target == {"min": 0, "max": fixed(1)} and first.also is None
    if not one or not _names_a_color(first):
        return None  # "put a counter on a Dragon of that color": no target
    whole: Body | None = None
    for body, _rest in reversed(more):
        whole = replace(body, listed=True, also=whole)
    return replace(first, also=whole, acted_on=UNTOLD), rest


def _names_a_color(body: Body) -> bool:
    """Whether the target is "of that color", and not the same one five times."""
    held = body.effect.get("target", {}).get("properties", ())
    return any(prop["type"] == "HasColor" for prop in held)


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
    members = comb.seq(comb.tag("for each "), those(ctx), comb.tag(", ")).run(rest)
    if members is not None:
        kinds = ctx.several.kinds if ctx.several else frozenset()
        ctx, rest = ctx.of_each(kinds), members[1]
    colors = comb.tag("for each color, ").run(rest)
    rest = colors[1] if colors else rest
    clauses: list[Clause] = []
    joined = None
    waits = None if each or members or guard else _delayed(ctx, rest)
    while True:
        by_color = colors is not None and not clauses
        read = waits or (_for_each_color if by_color else _instruction)(ctx, rest)
        if read is None:
            return None
        if each is not None:
            one = for_each(read[0], *each[0])
            if one is None:
                return None
            ctx, read = replace(ctx, player=None), (one, read[1])
        together = joined is not None and joined[0] != ", then "
        if not together:
            read = _for_each_behind(ctx, *read)
        if members is not None:
            one = _done_for_each(read[0], members[0][1])
            if one is None or clauses:
                return None
            read = one, read[1]
        # "for each opponent, " and "for each of those creatures, " are part of their
        # instruction: how many targets it has, or how many times it is done
        headed = not clauses and any(head for head in (each, members, colors))
        at_words = (head_at if headed else size - len(rest), size - len(read[1]))
        done, rest = read
        clauses.append(Clause(*at_words, done))
        also = done.also
        while also is not None:
            clauses.append(Clause(*at_words, also))
            also = also.also

        chose, who = done.declares is not None, _declared(done)
        ctx = ctx.after(done.acted_on, done.actor, chose=chose, who=who)
        ctx = ctx.having_done({"effect": done.effect, **done.fields()})
        if done.effect["type"] == "ChangeZone":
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
