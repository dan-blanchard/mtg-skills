"""One printed sentence, read whole (phase: ``oracle_effect/sequence.rs`` and
``clause_shell.rs``).

``[Then] [if <condition>,] [for each opponent, | for each of those <kind>,]
<instruction>[ for each <thing>][, then | and <instruction>]...
[if <condition> | unless <condition> | unless <player> <does something>][, where X is
<amount>].`` Or it takes the place of the one before it: ``if <condition>, instead
<instruction>``, ``if <condition>, <instruction> instead``, ``<instruction> instead if
<condition>``. Each instruction is read with what the one before it acted on, and keeps
where it stands, so that it can be laid beside phase's own bodies.
"<instruction> or <instruction>" is one, a choice, and stands alone or beside a "then":
"draw a card and gain 2 life or discard a card" does not tell what the choice is
between, nor "draw a card or gain 2 life if ..." what is under the condition."""

from __future__ import annotations

from dataclasses import dataclass, replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle import doc
from mtg_utils._card_ir.oracle.context import (
    DEEDS,
    MOVES,
    ON_A_TARGET,
    PARENT,
    TRIGGERING,
    UNTOLD,
    Named,
    ParseContext,
    chosen_player,
)
from mtg_utils._card_ir.oracle.oracle_condition import (
    Condition,
    WasA,
    YouDid,
    condition,
    denied,
    had_of,
    lower,
    spoken_of,
    zone_asked,
)
from mtg_utils._card_ir.oracle.oracle_effect import instruction
from mtg_utils._card_ir.oracle.oracle_effect.body import AT_REST, Body
from mtg_utils._card_ir.oracle.oracle_effect.imperative import (
    OF_EACH,
    chooses_no_target,
    damage_again,
    delayed,
    either_of,
    for_each,
    for_each_who_kept,
    later,
    leaves_this_turn,
    unless_paid,
)
from mtg_utils._card_ir.oracle.oracle_effect.token import entering_with
from mtg_utils._card_ir.oracle.oracle_nom import (
    ARTICLE,
    COLORS,
    NUMBER,
    X,
    fixed,
    lit,
    one_of,
    say,
)
from mtg_utils._card_ir.oracle.oracle_quantity import (
    OF_X,
    amount,
    counted,
    multiplied,
    those,
)
from mtg_utils._card_ir.oracle.oracle_target import (
    KINDS_OF_CARD,
    a_second_target,
    already_named,
    filters,
    joined,
)
from mtg_utils._card_ir.oracle.oracle_trigger import AT_THE_NEXT, WHEN_YOU_NEXT


@dataclass(frozen=True)
class Clause:
    """One instruction, where it stands and the "if" behind it. ``untold``: it with its
    X, where the sentence says behind it what that is."""

    start: int
    end: int
    body: Body
    only_if: dict | None = None
    told_at: int | None = None
    untold: Body | None = None


@dataclass(frozen=True)
class Sentence:
    """The condition in front (read, not yet written: its place says how), where it
    stands, the instructions, and what they named. ``instead``: they are done in the
    place of the instruction before, under the condition in front or behind."""

    guard: Condition | None
    start: int
    clauses: tuple[Clause, ...]
    before: ParseContext
    after: ParseContext
    instead: bool = False


#: "When you do, ": what was given a choice was done (phase: ``WhenYouDo``), a trigger
#: of its own that chooses its targets then (CR 603.12).
_WHEN_YOU_DO = comb.value(YouDid(at_once=False), comb.tag("when you do, "))
#: What a delayed trigger waits for, by phase's condition for it.
_LEAVES = one_of(
    {"dies": "WhenDies", "leaves the battlefield": "WhenLeavesPlayFiltered"}
)


def _when_it_leaves(ctx: ParseContext) -> comb.Parser[tuple[dict, ParseContext]]:
    """ "When that creature dies this turn,": phase's condition, and what the event
    names."""

    def waits(read: list) -> tuple[dict, ParseContext]:
        thing, how = read
        return leaves_this_turn(thing, how), replace(
            ctx, last=thing.named(), guard=None
        )

    return say("when", already_named(ctx), _LEAVES, "this turn,").map(waits)


def _when_you_next(ctx: ParseContext) -> comb.Parser[tuple[dict, ParseContext]]:
    """ "When you next activate an exhaust ability this turn,": the same."""

    def waits(read: tuple[dict, str]) -> tuple[dict, ParseContext]:
        when, kind = read
        named = Named(TRIGGERING, frozenset({kind}))
        return when, ParseContext(event=named, group=ctx.group)

    return WHEN_YOU_NEXT.map(waits)


def _delayed(ctx: ParseContext, words: str) -> tuple[Body, str] | None:
    """What is done when an event of this turn comes: one instruction."""
    event = comb.alt(_when_it_leaves(ctx), _when_you_next(ctx)).run(words)
    if event is None or event[1][:1] != " ":
        return None
    (waits, about), rest = event
    then = instruction(about).run(rest[1:])
    made = None if then is None else delayed(waits, then[0])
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


def _said_x(body: Body, amount: dict) -> Body:
    """``body`` with ``amount`` for its X: how much it does, or on how many targets."""
    effect = _with_x(body.effect, amount)
    return replace(body, effect=effect, multi_target=_with_x(body.multi_target, amount))


def _counts_x(clause: Clause) -> bool:
    """Whether the X of ``clause`` is how much its instruction does ("X", "X plus 1"),
    or on how many targets."""
    of_x = {name: held for name, held in clause.body.effect.items() if _is_x(held)}
    own = {n: held for n, held in clause.body.effect.items() if n not in of_x}
    return _with_x(own, {}) == own


def _is_x(held: object) -> bool:
    more = isinstance(held, dict) and held.get("type") == "Offset"
    return held == X or (more and held["inner"] == X)


def _where_x_is(
    ctx: ParseContext, clauses: list[Clause], rest: str
) -> tuple[list[Clause], str] | None:
    """The clauses with their X said, and what is left. Nothing where one of the two
    stands without the other: an X that nobody tells is not an amount of ours, but for
    the one that was paid, where it is an instruction's own number: phase writes that
    as it stands, and the X of a boost in two other forms."""
    unsaid = [c for c in clauses if _said_x(c.body, {}) != c.body]
    read = comb.seq(_WHERE_X, amount(ctx, OF_X)).run(rest)
    if read is None or not unsaid:
        told = not unsaid or (ctx.paid_x and all(map(_counts_x, unsaid)))
        return (clauses, rest) if told else None
    (_where, counts), left = read
    said = []
    for clause in clauses:
        told_of = _said_x(clause.body, counts)
        said.append(replace(clause, body=told_of, untold=clause.body))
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


# ── A second target of one verb ──────────────────────────────────────────────


def _beside_the_target(
    ctx: ParseContext, first: Body, rest: str
) -> tuple[Body, str] | None:
    """ "Destroy target creature" with " and up to one other target creature" behind it,
    no verb of its own: the same done to it, an instruction beside the first. Nothing
    where the first says more than what it does to its target, or an amount ("deals 3
    damage"), which may be said for all of them at once."""
    second = comb.seq(comb.tag(" and "), a_second_target(ctx)).run(rest)
    alone = Body(first.effect, multi_target=first.multi_target)
    chosen = (first.effect.get("target") or {}).get("type") in ("Typed", "Or")
    chosen = chosen and first.effect["type"] in ON_A_TARGET
    if second is None or not chosen or alone.fields() != first.fields():
        return None
    (_and, thing), left = second
    effect = {**first.effect, "target": thing.node}
    return Body(effect, multi_target=thing.multi, acted_on=UNTOLD, listed=True), left


# ── "Unless" ─────────────────────────────────────────────────────────────────


def _unless(ctx: ParseContext, rest: str) -> tuple[dict, str] | None:
    """The condition under which an instruction with "unless ..." behind it is followed:
    that what stands there is not so."""
    read = comb.seq(comb.tag(" unless "), condition(ctx)).run(rest)
    node = read and lower(denied(read[0][1]), "instruction", ctx)
    return (node, read[1]) if read and node else None


# ── What is taken of the cards looked at ─────────────────────────────────────

#: Three sentences phase has as one ``Dig``: how many cards are looked at, which of them
#: you may take, what becomes of the rest.
LOOKED_AT = say("look at", "the top", NUMBER, "cards", "of your library").map(
    lambda read: read[0]
)
#: Phase's number for as many as there are.
_ANY_NUMBER = 2**32 - 1
_HOW_MANY = comb.alt(
    comb.value((1, ("it", "that card")), ARTICLE),
    say("up to", NUMBER).map(lambda read: (read[0], ("them",))),
    comb.value((_ANY_NUMBER, ("them", "the revealed cards")), lit("any number of")),
)
#: On a card whose name opens with "You" phase takes the word for the card's own name.
_YOU_MAY = comb.alt(lit("you may"), lit("~ may"))


def _taken(s: str) -> tuple[dict, str] | None:
    """ "You may reveal a creature card from among them and put it into your hand"."""
    reveals = say(_YOU_MAY, "reveal", _HOW_MANY, KINDS_OF_CARD, "from among them")
    read = reveals.run(s)
    if read is None or read[1][:1] != " ":
        return None
    (_you_may, (many, called), kinds), rest = read
    put = say("and put", comb.alt(*map(lit, called)), "into your hand").run(rest[1:])
    kept = {"destination": "Hand", "keep_count": many, "up_to": True}
    return put and ({**kept, "filter": kinds, "reveal": True}, put[1])


TAKEN_FROM_THEM: comb.Parser[dict] = comb.Parser(_taken)


_INTO = one_of({"into your hand": "Hand", "into your graveyard": "Graveyard"})


def _kept(read: list) -> tuple[dict, bool]:
    many, _of_them, to, other, rest = read
    kept = {"destination": to, "keep_count": many, "rest_destination": rest}
    return kept, other


#: "Put one [of them] into your hand and the other into your graveyard": what the one
#: ``Dig`` holds of it, and whether "the other" says that a single one is left.
KEPT_AND_BURIED = say(
    "put",
    NUMBER,
    comb.opt(comb.alt(lit("of them"), lit("of those cards"))),
    _INTO,
    "and the",
    one_of({"other": True, "rest": False}),
    _INTO,
).map(_kept)
_ORDER = say("in", one_of({"a random": "random", "any": "player_choice"}), "order")
THE_REST = say("put the rest", "on the bottom", "of your library", _ORDER).map(
    lambda read: {"rest_destination": "Library", "rest_order": read[0][0]}
)

#: The same as the last part of one sentence: "..., and put the rest ...".
AND_THE_REST = say(comb.alt(lit("and"), lit("then")), THE_REST).map(
    lambda read: read[1]
)


def _instruction(ctx: ParseContext, words: str) -> tuple[Body, str] | None:
    """One instruction, or a choice of two."""
    read = instruction(ctx).run(words)
    either = None if read is None else comb.tag(" or ").run(read[1])
    if read is None or either is None:
        return read
    second = instruction(ctx).run(either[1])
    chosen = None if second is None else either_of(ctx, read[0], second[0])
    return None if chosen is None or second is None else (chosen, second[1])


#: The players an instruction chose, named again, and what some of them did not do.
_THOSE = one_of({"those opponents": None, "those players": None})
_NOT_DONE = one_of({deed.lower(): deed for deed in DEEDS})


def _for_those_who_kept(ctx: ParseContext, words: str) -> tuple[Body, str] | None:
    """ "for each of those opponents who didn't discard a card with mana value 4 or
    greater, draw a card"."""
    if ctx.told is None:
        return None
    kinds_of_it = filters(ctx, moved=ctx.told[0] == "Discard")
    card = say(ARTICLE, kinds_of_it).map(lambda read: read[-1][0])
    front = say("for each of", _THOSE, "who didn't", _NOT_DONE, card).run(words)
    comma = front and comb.tag(", ").run(front[1])
    read = comma and _instruction(ctx, comma[1])
    if not front or not read or front[0][1] != ctx.told[0]:
        return None
    _those, _deed, kinds = front[0]
    one = for_each_who_kept(read[0], ctx.told, joined(kinds))
    return None if one is None else (one, read[1])


def _for_each_color(ctx: ParseContext, words: str) -> tuple[Body, str] | None:
    """ "for each color, return up to one target card of that color ...": a target for
    each of the five colors (CR 105.1), one instruction each, as phase has a list of
    targets ("destroy target artifact, target creature, ..." - Decimate)."""
    colors = comb.tag("for each color, ").run(words)
    if colors is None:
        return None
    reads = [_instruction(replace(ctx, color=color), colors[1]) for color in COLORS]
    found = [read for read in reads if read is not None]
    if len(found) != len(COLORS):
        return None
    (first, rest), *more = found
    one = first.multi_target == {"min": 0, "max": fixed(1)} and first.also is None
    if not one or not _names_a_color(first):
        return None  # "put a counter on a Dragon of that color": one instruction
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


_INSTEAD_IN_FRONT = comb.tag("instead ")
_INSTEAD_BEHIND = comb.tag(" instead")


def _again(ctx: ParseContext, words: str, *, told: bool) -> tuple[Body, str] | None:
    """The damage said again with no word of whom, where "instead" stands in front
    (``told``) or right behind it."""
    read = damage_again(ctx).run(words)
    behind = read is not None and _INSTEAD_BEHIND.run(read[1]) is not None
    return read if told or behind else None


#: How many instructions one verb of two objects makes.
NUMBER_OF_BOTH = 2


def _later_both(when: dict, one: Body, other: Body) -> Body:
    """Both done as one delayed trigger (CR 603.7a), which says the two one after the
    other."""
    then: dict | None = None
    for body in (other, one):
        then = {**AT_REST, "effect": body.effect, "sub_ability": then, **body.fields()}
    return Body(later(when, then or {}), acted_on=UNTOLD)


def _later_on(when: dict, bodies: list[Body], last: Body) -> Body | None:
    """What is done "at the beginning of the next end step": the one instruction the
    sentence has, or the two that one verb makes. Of two joined by "and", whether both
    wait is not said. One card that goes somewhere later is left: phase tells which by
    the set handed on or by what was named, and not alike for the same words."""
    if last.also is not None and len(bodies) == NUMBER_OF_BOTH:
        return _later_both(when, *bodies)
    if len(bodies) != 1 or last.effect["type"] in MOVES:
        return None
    return delayed(when, last)


def _each_in_its_words(done: Body, start: int, end: int, size: int) -> list[Clause]:
    """The instruction at ``start``, and behind it what is ``also`` done: in the same
    words, or in its own from where its object begins ("on that creature and each other
    creature")."""
    out, also = [Clause(start, end, done)], done.also
    while also is not None:
        begins = start
        if also.left is not None:
            begins = size - also.left
            out[-1] = replace(out[-1], end=begins - len(" and "))
        out.append(Clause(begins, end, also))
        also = also.also
    return out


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
        ctx = replace(ctx, was=guard.kind if isinstance(guard, WasA) else None)
        ctx = replace(ctx, had=had_of(guard, ctx))
    in_front = None if guarded is None else _INSTEAD_IN_FRONT.run(rest)
    rest = rest if in_front is None else in_front[1]
    head_at, each = size - len(rest), _PER_PLAYER.run(rest)
    if each is not None:
        ctx, rest = replace(ctx, player=OF_EACH), each[1]
    members = comb.seq(comb.tag("for each "), those(ctx), comb.tag(", ")).run(rest)
    if members is not None:
        kinds = ctx.several.kinds if ctx.several else frozenset()
        ctx, rest = ctx.of_each(kinds), members[1]
    colors = _for_each_color(ctx, rest) or _for_those_who_kept(ctx, rest)
    clauses: list[Clause] = []
    joined = None
    waits = None if each or members or guard else _delayed(ctx, rest)
    while True:
        by_color = None if clauses else colors
        read = waits or by_color or _instruction(ctx, rest)
        if read is None and not clauses:
            read = _again(ctx, rest, told=in_front is not None)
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
        clauses += _each_in_its_words(done, *at_words, size)
        beside = None if headed else _beside_the_target(ctx, done, rest)
        if beside is not None:
            done, rest = beside
            clauses.append(Clause(at_words[1] + len(" and "), size - len(rest), done))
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
    waits = comb.preceded(comb.tag(" "), AT_THE_NEXT).run(rest)
    entered = entering_with(ctx, done).run(rest if waits is None else waits[1])
    if entered is not None:
        done, clauses[-1] = entered[0], replace(clauses[-1], body=entered[0])
    if waits is not None:
        one = _later_on(waits[0], [clause.body for clause in clauses], done)
        if one is None:
            return None
        clauses = [Clause(clauses[0].start, 0, one)]
    if waits is not None or entered is not None:
        rest = (entered or waits or ("", rest))[1]
        clauses[-1] = replace(clauses[-1], end=size - len(rest))
    last_word = None if in_front else _INSTEAD_BEHIND.run(rest)
    rest = rest if last_word is None else last_word[1]
    # what is done "instead if ..." was not done before that is asked
    asked_of = ctx if last_word is None else before
    behind = comb.seq(comb.tag(" if "), condition(asked_of)).run(rest)
    if behind is not None and guard is None:
        (_if, asks), rest = behind
        node, last = lower(asks, "instruction", asked_of), clauses[-1]
        if node is None or _is_a_choice(last.body):
            return None
        clauses[-1] = Clause(last.start, size - len(rest), last.body, node)
    elif (escape := unless_paid(ctx, rest)) is not None:
        last, of_one = clauses[-1], joined is None or joined[0] == ", then "
        # "<one> and <another> unless ...": of which is not said
        if headed or done.also or not of_one or _is_a_choice(last.body):
            return None
        if guard is not None and len(clauses) > 1:
            return None
        rest = escape[1]
        paid = replace(last.body, unless_pay=escape[0])
        clauses[-1] = Clause(last.start, size - len(rest), paid)
    elif (escape := _unless(ctx, rest)) is not None:
        node, last = escape[0], clauses[-1]
        # "if you do, <one> and <another> unless ...": of which is not said
        if _is_a_choice(last.body) or (guard is not None and len(clauses) > 1):
            return None
        rest = escape[1]
        clauses[-1] = Clause(last.start, size - len(rest), last.body, node)
    told = _where_x_is(ctx, clauses, rest)
    if told is None:
        return None
    if told[1] not in ("", ".") and not doc.is_a_reminder(told[1]):
        return None
    clauses = told[0]
    instead = in_front is not None or last_word is not None
    if ctx.replaces:
        if last_word is None or guard is not None:
            return None
        instead, ctx = False, replace(ctx, replaces=False)
    if instead and not _has_one_condition(guard, clauses, headed=headed):
        return None
    return Sentence(guard, start, tuple(clauses), before, ctx, instead)


def _has_one_condition(
    guard: Condition | None, clauses: list[Clause], *, headed: bool
) -> bool:
    """Whether what is done "instead" is so under one condition: an "if" in front that
    asks no choice ("if you do" is said of the instruction before, not in its place),
    or one behind the only instruction."""
    if headed or isinstance(guard, YouDid):
        return False
    behind = [clause.only_if for clause in clauses if clause.only_if is not None]
    if guard is not None:
        return not behind
    return len(clauses) == 1 and len(behind) == 1
