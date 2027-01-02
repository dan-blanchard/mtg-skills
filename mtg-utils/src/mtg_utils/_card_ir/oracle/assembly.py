"""What was read, laid beside phase's own bodies (phase: ``oracle_effect/assembly.rs``).

A parked body gives its place in the chain and its fragment. The sentences the fragment
stands in are read whole; the instructions in front of the fragment and behind it are
phase's own bodies already, and each has to be the instruction read there. What stands
in the fragment is written in the parked body's place. Nothing is written where a word
is left, where a neighbour disagrees, or where the body holds a duration, a limit, a
player or a number of targets that was not read.

A sentence phase typed itself is written over in ONE field, or in the few that say one
thing together, by a rule that names them in ``WRITES_OVER`` and only where nothing else
differs."""

from __future__ import annotations

import copy
import itertools
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field, replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle import doc, oracle_replacement
from mtg_utils._card_ir.oracle.context import (
    EXILED,
    FIRST_GROUP,
    PARENT,
    SELF,
    UNTOLD,
    Named,
    ParseContext,
    acted_on,
    chosen_player,
    paid_as,
    picks_a_card,
)
from mtg_utils._card_ir.oracle.oracle_condition import (
    INSTEAD,
    Condition,
    Denied,
    YouDid,
    both,
    condition,
    for_an_activation,
    instead,
    lower,
    spoken_of,
    zone_asked,
)
from mtg_utils._card_ir.oracle.oracle_effect.body import AT_REST
from mtg_utils._card_ir.oracle.oracle_effect.imperative import (
    CLOAKED_OF_THEM,
    MANA_COST,
    cloaked,
    later,
    who_acts,
)
from mtg_utils._card_ir.oracle.oracle_effect.sequence import (
    AND_THE_REST,
    KEPT_AND_BURIED,
    LOOKED_AT,
    TAKEN_FROM_THEM,
    THE_REST,
    Clause,
    Sentence,
    sentence,
)
from mtg_utils._card_ir.oracle.oracle_effect.subject import changes_of
from mtg_utils._card_ir.oracle.oracle_effect.token import of_those_tokens
from mtg_utils._card_ir.oracle.oracle_effect.zone_change import (
    CHOSEN_AND_THE_REST,
    ONE_A_PAIR,
    TWO_AT_MOST,
    one_and_the_other,
)
from mtg_utils._card_ir.oracle.oracle_nom import (
    ABILITY_WORD,
    ARTICLE,
    DURATION,
    fixed,
    lit,
    say,
    whole,
)
from mtg_utils._card_ir.oracle.oracle_static import asked_of_its_cast
from mtg_utils._card_ir.oracle.oracle_trigger import (
    AT_THE_NEXT,
    EVENT_WORD,
    WHEN_YOU_NEXT,
    event_end,
    named_by,
)
from mtg_utils._card_ir.oracle.walk import Place, links, parked, places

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
    and whether that condition is the trigger's own. ``in_front``: what the "if" at the
    sentence's head asks, where an "unless" behind asks more. ``instead``: it is done in
    the place of the instruction before."""

    clause: Clause
    opens: bool
    condition: dict | None
    guard_at: int | None
    of_the_trigger: bool = False
    asked: Condition | None = None
    in_front: dict | None = None
    instead: bool = False


def _sacrifices(node: object) -> bool:
    """Whether a cost, or an instruction, holds a sacrifice."""
    if isinstance(node, list):
        return any(map(_sacrifices, node))
    if not isinstance(node, dict):
        return False
    return node.get("type") == "Sacrifice" or any(map(_sacrifices, node.values()))


_DEFINED = comb.tag("X is ")


def _pays_x(place: Place) -> bool:
    """Whether the cost has an {X} in it."""
    held = _under(place.cost, "shards")
    return any("X" in shards for shards in held if isinstance(shards, list))


def _tells_x(place: Place) -> bool:
    """Whether the words say what X is ("X is the number of ...", "where X is"), so that
    it is no X that was paid (CR 107.3a)."""
    said = [place.words[slice(*span)] for span in doc.sentences(place.words)]
    where = comb.find_word(("where",)).run(place.words)
    return where is not None or any(map(_DEFINED.run, said))


def _context(place: Place, chain: list[dict], until: int) -> ParseContext:
    """What the event and the bodies in front of ``until`` named."""
    behind = ParseContext(event=UNTOLD, chose=True)
    told = behind if place.behind else named_by(place.trig)
    done = [body.get("effect") for body in chain[:until]]
    paid = _sacrifices(place.cost) and not _sacrifices(done)
    took = None if place.behind else paid_as(place.cost)
    took = None if took == "sacrificed" and not paid else took
    told = replace(told, group=place.group, sacrificed=paid, paid=took)
    asked = (place.trig or {}).get("condition") or {}
    was = asked.get("card_type") if asked.get("type") == "WasType" else None
    told = replace(told, printed=place.printed, was=was)
    tells = _tells_x(place)
    told = replace(told, paid_x=_pays_x(place) and not tells, tells_x=tells)
    for body in chain[:until]:
        who = chosen_player(body)
        chose = who is not None or body.get("declares_chosen_group") is not None
        told = told.after(acted_on(body), chose=chose, who=who).having_done(body)
    return told


def _start_word(place: Place) -> comb.Parser:
    """An ability word, or the keyword that stands for a visit's event (CR 702.159a)."""
    visit = (place.trig or {}).get("mode") == "VisitAttraction"
    return comb.tag("Visit — ") if visit else ABILITY_WORD


def _start(place: Place, span: doc.Span) -> int | None:
    """Where the instructions of an ability's first sentence begin, past its ability
    word: behind the event's comma, behind the cost's colon, or at once. ``None`` where
    an event stands in front that no node of phase's holds ("At the beginning of the
    next end step, ...")."""
    word = _start_word(place).run(place.words[slice(*span)])
    if word is not None:
        span = (span[1] - len(word[1]), span[1])
    waits = WHEN_YOU_NEXT.run(place.words[slice(*span)]) is not None
    if waits and place.trig is None and place.head.get("cost") is None:
        return span[0]  # a trigger the instruction makes, and not one it is under
    if EVENT_WORD.run(place.words[slice(*span)]) is not None:
        held = place.trig is not None or place.behind
        return event_end(place.words, span) if held else None
    if place.head.get("cost") is not None:
        return doc.after_the_cost(place.words, span)
    return span[0]


def _past_its_word(place: Place, span: doc.Span) -> doc.Span:
    """``span`` without the ability word in front of it: of a line of its own that is
    done instead of the ability's first instruction (CR 614.15)."""
    word = ABILITY_WORD.run(place.words[slice(*span)])
    return span if word is None else (span[1] - len(word[1]), span[1])


def _reads(place: Place, ctx: ParseContext, at: doc.Span) -> list[_Read] | None:
    """The instructions of every sentence ``at`` touches."""
    out: list[_Read] = []
    for i, span in enumerate(doc.sentences(place.words)):
        if span[1] <= at[0] or span[0] >= at[1]:
            continue
        start = _start(place, span) if i == 0 else _past_its_word(place, span)[0]
        if start is None:
            return None
        read = sentence(ctx, place.words[: span[1]], start)
        if read is None:
            return None
        if read.instead and i == 0:
            return None  # nothing stands in front that it could take the place of
        intervening = i == 0 and place.trig is not None
        layer = "trigger" if intervening else "instruction"
        held = lower(read.guard, layer, read.before) if read.guard else None
        if read.guard and held is None:
            return None
        for n, clause in enumerate(read.clauses):
            first = n == 0
            guard_at = read.start if first and held else None
            own = intervening and guard_at is not None
            under = both(held if first else None, clause.only_if)
            if own and under != held:
                return None  # one asked of the event, the other as it resolves
            front = held if first else None
            done = _Read(clause, first, under, guard_at, own, read.guard, front)
            if read.instead and first and under is not None:
                done = replace(done, condition=instead(under), instead=True)
            out.append(done)
        ctx = _behind(ctx, read)
    return out


def _behind(ctx: ParseContext, read: Sentence) -> ParseContext:
    """What stands named behind ``read``: of two sentences one of which is followed,
    the object both name."""
    if not read.instead or read.after.last == ctx.last:
        return read.after
    return replace(read.after, last=UNTOLD, hit=None)


def _agrees(body: dict, read: _Read) -> bool:
    """Whether phase's own ``body`` is the instruction read at its place."""
    typed = (body.get("effect") or {}).get("type")
    return typed in ("Unimplemented", read.clause.body.effect["type"])


def _fields(read: _Read) -> dict:
    said = read.clause.body.fields()
    if read.condition and not read.of_the_trigger:
        said["condition"] = read.condition
    return said


def _bounds_a_set(body: dict, read: _Read) -> bool:
    """Whether the number of targets phase kept beside the words it parked is what the
    instruction says itself of the set it chooses ("any number of")."""
    held, effect = body.get("multi_target"), read.clause.body.effect
    return held is not None and held == {n: effect.get(n, "") for n in ("min", "max")}


def _narrows(scope: object, said: object) -> bool:
    """Whether ``said`` is "each player" with what phase left unread behind it."""
    relation = said.get("relation") if isinstance(said, dict) else None
    return scope is not None and relation == scope


def _accounts_for(body: dict, read: _Read, *, this_turn: bool) -> bool:
    """Whether everything the parked ``body`` says of itself was read. ``this_turn``:
    phase took the last words of an amount for how long the instruction lasts."""
    said, untold = _fields(read), read.clause.untold
    before = {} if untold is None else untold.fields()
    if read.in_front is not None and body.get("condition") == read.in_front:
        said["condition"] = read.in_front
    if _narrows(body.get("player_scope"), said.get("player_scope")):
        said["player_scope"] = body["player_scope"]
    held = {k: v for k, v in body.items() if k not in _NOT_THE_WORDS and v}
    if this_turn and held.get("duration") == "UntilEndOfTurn":
        held.pop("duration")
    if _bounds_a_set(body, read):
        held.pop("multi_target")
    if _numbers_nothing(body):
        held.pop("declares_chosen_group")
    return all(value in (said.get(k), before.get(k)) for k, value in held.items())


def _numbers_nothing(body: dict) -> bool:
    """Whether phase numbered a choice in the words it parked that no body behind them
    names: "that permanent or player" is the target chosen before."""
    number = body.get("declares_chosen_group")
    return number is not None and not _speaks_of(body.get("sub_ability"), number)


def _of_an_amount(place: Place, read: _Read, end: int) -> bool:
    """Whether a "this turn" right behind the fragment, which ends at ``end``, or its
    last words, is the amount's of ``read``: "the damage dealt to you this turn"."""
    before = place.words[:end].removesuffix(" this turn")
    behind = comb.tag(" this turn").run(place.words[len(before) :])
    return (
        behind is not None
        and read.clause.body.duration is None
        and len(place.words) - len(behind[1]) <= read.clause.end
    )


def _when_you_do(reads: list[_Read]) -> list[_Read]:
    """``reads`` with "when you do" said of each instruction of its sentence, as phase
    has it: together they are one ability (CR 603.12)."""
    out: list[_Read] = []
    for read in reads:
        before = out[-1].condition if out and not read.opens else None
        joins = before == {"type": "WhenYouDo"} and read.condition is None
        out.append(replace(read, condition=before) if joins else read)
    return out


def _new(read: _Read, then: dict | None) -> dict:
    hangs = {"sub_link": _NEXT_SENTENCE} if read.opens and not read.instead else {}
    effect = {"effect": read.clause.body.effect, "sub_ability": then}
    return {**AT_REST, **effect, **_fields(read), **hangs}


def chained(reads: list[_Read], then: dict | None = None) -> dict | None:
    """``reads`` as phase chains them, ``then`` behind the last."""
    for read in reversed(reads):
        then = _new(read, then)
    return then


def done_instead(words: str) -> dict | None:
    """What ``words`` say is done to the card itself in place of its event: "remove a
    +1/+1 counter from it instead. If you do, untap it."."""
    place, its_own = Place({}, words, own=True), ParseContext(event=Named(SELF))
    reads = _reads(place, replace(its_own, replaces=True), (0, len(words)))
    if not reads or reads[0].clause.body.optional:
        return None  # "you may ... instead" phase has by the replacement's own mode
    return chained([replace(reads[0], opens=False), *reads[1:]])


def instructions_of(place: Place) -> dict | None:
    """Every instruction ``place`` says, as phase chains them, where phase has none."""
    reads = _reads(place, _context(place, [], 0), (0, len(place.words)))
    if not reads or any(read.of_the_trigger or read.instead for read in reads):
        return None
    return chained([replace(reads[0], opens=False), *reads[1:]])


def _not_so_long(place: Place, read: _Read) -> None:
    """Phase took the amount's own "this turn" for how long the whole sentence lasts
    and wrote it on the ability's head, an instruction that is over at once."""
    head = place.head
    at_once = (head.get("effect") or {}).get("type") in ("Destroy", "ExileTop")
    if at_once and read.clause.body.duration is None:
        head["duration"] = None


def _cut_off(place: Place, chain: list[dict], i: int, read: _Read) -> int:
    """How many bodies right behind the parked ``chain[i]`` hold the rest of the one
    instruction ``read``, parked too: phase cut it in two at a full stop."""
    n = 0
    for body in chain[i + 1 :]:
        stands = doc.standing_at(parked(body) or "", place.words)
        if stands is None or not _bare(body) or stands[1] > read.clause.end:
            break
        n += 1
    return n


def _write(place: Place, body: dict, inside: list[_Read], follows: dict | None) -> None:
    """``inside`` in the place of the parked ``body``, in front of ``follows``."""
    first, *more = inside
    if first.clause.told_at is not None and place.head.get("duration"):
        _not_so_long(place, first)
    trig = place.trig if body is place.head else None
    if first.of_the_trigger and trig is not None:
        trig["condition"] = first.condition
        asked = zone_asked(first.asked)
        if asked not in (None, "Battlefield"):
            # it triggers where its card is asked to be (CR 113.6k)
            trig["trigger_zones"] = [asked]
    if first.clause.body.optional and trig is not None:
        trig["optional"] = True
    if _bounds_a_set(body, first):
        body["multi_target"] = None
    if first.clause.body.declares is None and _numbers_nothing(body):
        body.pop("declares_chosen_group")
    body["effect"] = first.clause.body.effect
    if first.clause.body.duration is None and body.get("duration"):
        body["duration"] = None  # the amount's own "this turn"
    body.update(_fields(first))
    if first.instead:
        body.pop("sub_link", None)  # phase hangs it on the instruction it is for
    body["sub_ability"] = chained(more, follows)
    if trig is not None and _pays_on_the_trigger(body):
        trig["unless_pay"] = body.pop("unless_pay")


def _pays_as_read(place: Place, body: dict, read: _Read) -> bool:
    """Whether what phase kept on the trigger, of what a player may do against the
    ``body`` it parked, is what was read."""
    kept = (place.trig or {}).get("unless_pay") if body is place.head else None
    return not kept or kept == read.clause.body.unless_pay


def _pays_on_the_trigger(body: dict) -> bool:
    """Whether phase has what a player does against ``body``, the head of a trigger's
    ability, on the trigger: where that is one instruction, done once, and the player is
    not found by its target."""
    paid = body.get("unless_pay")
    alone = not body.get("sub_ability") and not body.get("player_scope")
    by = (paid or {}).get("payer", {}).get("type")
    return bool(paid) and alone and by != "ParentTargetController"


def _asks(body: dict) -> bool:
    return body.get("condition") is not None


def _guard_stands(place: Place, body: dict, read: _Read, at: doc.Span) -> bool:
    """Whether the condition of ``read`` can go where it belongs: nothing stands there
    where the fragment holds its words, the same condition where phase read them."""
    held = (place.trig or {}) if read.of_the_trigger else body
    if read.guard_at is None and not read.of_the_trigger:
        return True
    typed = held.get("condition")
    parked_too = read.guard_at is not None and read.guard_at >= at[0]
    if not parked_too and typed is None and body is place.head:
        # phase took the "if" off the instruction it parked, and kept it nowhere
        return read.of_the_trigger and not any(_asks(b) for b in links(place.head))
    if parked_too:
        return typed is None or (read.instead and typed == read.condition)
    return typed in (read.condition, read.in_front)


def _of_its_own_instruction(reads: list[_Read], n: int, at: doc.Span) -> doc.Span:
    """Where the instruction ``n`` stands if the fragment is the sentence's "where X is
    ..." alone, which phase keeps of each instruction it had no X for; else ``at``."""
    if at[0] != reads[-1].clause.told_at or n >= len(reads):
        return at
    return reads[n].clause.start, reads[n].clause.end


def type_parked(place: Place, chain: list[dict], i: int) -> bool:
    """The parked body ``i`` of ``chain``, typed from its printed sentence."""
    stands = doc.standing_at(parked(chain[i]) or "", place.words)
    if stands is None and chain[i].get("multi_target"):
        told = parked(chain[i]) or ""
        stands = doc.standing_around_its_number(told, place.words)
    if stands is None:
        return False
    stands = _past_its_word(place, stands) if i else stands
    for first in range(i, -1, -1):
        reads = _reads(place, _context(place, chain, first), stands)
        if not reads:
            continue
        at = _of_its_own_instruction(reads, i - first, stands)
        front = [r for r in reads if r.clause.end <= at[0]]
        if len(front) != i - first or not _hangs(place, chain, at, first):
            continue
        told = _when_you_do(reads)
        inside = [r for r in told if r.clause.end > at[0] and r.clause.start < at[1]]
        after = reads[len(front) + len(inside) :]
        last = i + (_cut_off(place, chain, i, inside[-1]) if inside else 0)
        behind = chain[last + 1 : last + 1 + len(after)]
        follows = chain[last + 1 + len(after) : last + 2 + len(after)]
        own = place.trig is None or first == 0 or not reads[0].of_the_trigger
        return (
            bool(inside)
            and _takes_a_place(chain, first, reads)
            and _begins(place, inside[0], at[0], _context(place, chain, first))
            and own
            and len(behind) == len(after)
            and all(map(_agrees, chain[first:i], front))
            and all(map(_agrees, behind, after))
            and all(map(_opens, follows))
            and _accounts_for(
                chain[i], inside[0], this_turn=_of_an_amount(place, inside[0], at[1])
            )
            and _pays_as_read(place, chain[i], inside[0])
            and all(
                _guard_stands(place, chain[first + n], read, at)
                for n, read in enumerate(reads[: len(front) + 1])
            )
            and _done(place, chain[i], inside, chain[last].get("sub_ability"))
        )
    return False


def _begins(place: Place, read: _Read, at: int, ctx: ParseContext) -> bool:
    """Whether a fragment that begins at ``at`` holds ``read`` from its first word, or
    from its verb where phase took off who does it, or how long it lasts; or is its
    "where X is ..." alone, where phase let go of the instruction in front of it."""
    if at in (read.guard_at, read.clause.start, read.clause.told_at):
        return True
    front = place.words[read.clause.start : at].removesuffix(" ")
    if _puts_of_that_kind(read) and front[-1:] == ",":
        return True  # "for each kind of counter ...," is phase's ``repeat_for``
    said = comb.alt(who_acts(ctx), comb.seq(DURATION, lit(",")))
    return whole(said, front) is not None


def _puts_of_that_kind(read: _Read) -> bool:
    body = read.clause.body
    return body.of_that_kind or bool(body.also and body.also.of_that_kind)


def _opens(body: dict) -> bool:
    """Whether ``body`` is the first of a later sentence: phase says so, but for what is
    done "instead", which it hangs on the instruction before."""
    asks = (body.get("condition") or {}).get("type")
    apart = asks in INSTEAD or _says_otherwise(body)
    return body.get("sub_link") == _NEXT_SENTENCE or apart


def _takes_a_place(chain: list[dict], first: int, reads: list[_Read]) -> bool:
    """Whether an "instead" of ``reads`` has the one instruction it takes the place of
    right in front of it, read and under no condition: the only one of its sentence, or
    the only one of its kind there ("draw a card and ~ deals 2 damage to any target. If
    ..., it deals 4 damage instead")."""
    if not reads[0].instead:
        return not any(read.instead for read in reads)
    if first == 0:
        return False
    begins = next((n for n in range(first - 1, 0, -1) if _opens(chain[n])), 0)
    kinds = [(body.get("effect") or {}).get("type") for body in chain[begins:first]]
    *others, one = [kind for kind in kinds if kind != "TargetOnly"] or [None]
    again = reads[0].clause.body.effect["type"]
    alone = not others or (one == again and again not in others)
    asked = (chain[first - 1].get("condition") or {}).get("type")
    return alone and one not in (None, "Unimplemented") and asked in (None, "WhenYouDo")


def _hangs(place: Place, chain: list[dict], at: doc.Span, first: int) -> bool:
    """Whether ``chain[first]`` opens the sentence at ``at`` as the words do: the first
    sentence of an ability is its head's, a later one hangs beside the one before, and
    each sentence in front is one that a body opens: none was left out unread."""
    in_front = [s for s in doc.sentences(place.words) if s[1] <= at[0]]
    if first == 0:
        return not in_front or place.behind
    opened = [b for b in chain[1:first] if _opens(b)]
    hangs = _opens(chain[first])
    in_front = _past_the_pick(place, chain[:first], in_front)
    return hangs and (place.behind or len(in_front) == len(opened) + 1)


_PICKS = say("You choose", ARTICLE)


def _past_the_pick(
    place: Place, bodies: Iterable[dict], spans: list[doc.Span]
) -> list[doc.Span]:
    """``spans`` without "You choose a nonland card from it.", which phase has in the
    revealing of the hand itself."""
    if not any(map(picks_a_card, bodies)):
        return spans
    return [s for s in spans if not _PICKS.run(place.words[slice(*s)])]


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


def _done(place: Place, body: dict, inside: list[_Read], follows: dict | None) -> bool:
    if _goes_on_to_the_returned(chained(inside, follows)):
        return False
    _write(place, body, inside, follows)
    return True


def type_every_parked(place: Place) -> bool:
    """Each parked body of ``place`` that can be read."""
    done, i = False, 0
    while i < len(chain := list(links(place.head))):
        if parked(chain[i]) is not None:
            # a player phase numbered as it let go of the instruction keeps the number
            here = replace(place, group=_chosen_here([chain[i]]) or place.group)
            read = any(rule(here, chain, i) for rule in _OF_A_PARKED)
            done = read or done
        i += 1
    return done


def _took_nothing(look: dict) -> bool:
    """Whether a look at your own library is typed and nothing taken of it."""
    whose = [look.get(name, {}).get("type") for name in ("player", "filter")]
    return (
        look["type"] == "Dig"
        and whose == ["Controller", "Any"]
        and look.get("keep_count") == 0
        and not look.get("destination")
    )


def _goes_to_the_bottom(rest: dict) -> bool:
    down = rest.get("position", {}).get("type") == "Bottom"
    return down and rest["type"] == "PutAtLibraryPosition"


def _bare(body: dict) -> bool:
    """Whether ``body`` opens its sentence and says nothing beside its effect."""
    said = [name for name in body if name not in _NOT_THE_WORDS and body[name]]
    return not said and body.get("sub_link") == _NEXT_SENTENCE


def _before_the_rest(place: Place, chain: list[dict], i: int) -> int | None:
    """Which sentence the parked body ``i`` is, where it is one between an instruction
    and what becomes of the rest of the cards, and phase left both bare."""
    stands = doc.standing_at(parked(chain[i]) or "", place.words)
    if stands is None or not 0 < i < len(chain) - 1:
        return None
    if not _goes_to_the_bottom(chain[i + 1]["effect"]):
        return None
    if not _bare(chain[i]) or not _bare(chain[i + 1]):
        return None
    spans = doc.sentences(place.words)
    n = next((n for n, span in enumerate(spans) if span[0] == stands[0]), 0)
    return n if 0 < n < len(spans) - 1 else None


def _said_of[T](place: Place, parser: comb.Parser[T], at: doc.Span) -> T | None:
    """What ``parser`` makes of the whole sentence ``at``."""
    return whole(parser, place.words[slice(*at)].removesuffix("."))


def take_of_a_look(place: Place, chain: list[dict], i: int) -> bool:
    """ "Look at the top five cards of your library. You may reveal a land or
    double-faced card from among them and put it into your hand. Put the rest on the
    bottom of your library in a random order.": the take is parked between the two
    sentences phase typed, and phase has the three as one ``Dig``."""
    n = _before_the_rest(place, chain, i)
    if n is None or not _took_nothing(look := chain[i - 1]["effect"]):
        return False
    spans = doc.sentences(place.words)
    start = _start(place, spans[0]) if n == 1 else spans[n - 1][0]
    if start is None:
        return False
    before = _said_of(place, LOOKED_AT, (start, spans[n - 1][1]))
    taken = _said_of(place, TAKEN_FROM_THEM, spans[n])
    behind = _said_of(place, THE_REST, spans[n + 1])
    if taken is None or behind is None or look["count"] != fixed(before or 0):
        return False
    look.update(taken, **behind)
    chain[i - 1]["sub_ability"] = chain[i + 1].get("sub_ability")
    return True


def leaves_the_kept_out(body: dict) -> bool:
    """Whether phase typed a look and where the rest goes, and nothing of what is kept:
    it writes how many are, one of them too."""
    effect = body["effect"]
    held = effect["type"] == "Dig" and bool(effect.get("rest_destination"))
    return held and effect.get("keep_count") is None and not effect.get("destination")


def _in_three(place: Place, span: doc.Span) -> list[doc.Span] | None:
    """The parts of ``<look>, <take>, and <what becomes of the rest>``: three
    instructions in one sentence, as a hideaway and many a look print them."""
    start = _start(place, span)
    if start is None:
        return None
    match doc.commas(place.words, (start, span[1])):
        case [take, rest]:
            return [(start, take - 2), (take, rest - 2), (rest, span[1])]
    return None


def cloak_of_a_look(place: Place) -> bool:
    """ "Look at the top five cards of your library, cloak two of them, and put the rest
    on the bottom of your library in a random order." Phase has the look and the rest;
    the ones cloaked stay on the library, and are cloaked from there."""
    body = place.head
    if not leaves_the_kept_out(body) or body.get("sub_ability"):
        return False
    match doc.sentences(place.words):
        case [span] if parts := _in_three(place, span):
            look_, take_, rest_ = parts
        case _:
            return False
    many = _said_of(place, LOOKED_AT, look_)
    kept = _said_of(place, CLOAKED_OF_THEM, take_)
    rest = _said_of(place, AND_THE_REST, rest_)
    if many is None or kept is None or rest is None:
        return False
    look = body["effect"]
    said = {**look, "count": fixed(many), **rest}
    whose = [look.get(name, {}).get("type") for name in ("player", "filter")]
    if said != look or whose != ["Controller", "Any"] or kept >= many:
        return False
    look.update(destination="Library", keep_count=kept)
    body["sub_ability"] = {**AT_REST, "effect": cloaked(kept), "sub_ability": None}
    return True


_COMMA = comb.tag(", ")
_YOU_MAY_PAY = say("you may pay", MANA_COST).map(lambda read: read[0])
#: "At the beginning of the next end step, you may pay {3}{B}": when, and what.
_MAY_PAY_LATER = comb.seq(AT_THE_NEXT, _COMMA, _YOU_MAY_PAY).map(lambda read: read[::2])


def _is_asked_too_soon(delay: dict, then: dict) -> dict | None:
    """The payment ``delay`` leaves to you for later, where ``then`` asks at once
    whether you paid."""
    waits, asked = delay["effect"], then.get("condition")
    later_ = waits.get("effect") if waits["type"] == "CreateDelayedTrigger" else None
    if not later_ or later_["effect"]["type"] != "PayCost" or not later_["optional"]:
        return None
    asks = (YouDid(), Denied(YouDid()))
    nodes = [lower(paid, "instruction", ParseContext()) for paid in asks]
    alone = not later_.get("sub_ability") and not then.get("sub_ability")
    return later_ if alone and asked in nodes else None


def asks_too_soon(place: Place) -> bool:
    """Whether phase asks in ``place`` for a payment that is made later."""
    pairs = itertools.pairwise(links(place.head))
    return any(_is_asked_too_soon(*two) is not None for two in pairs)


def ask_in_the_delay(place: Place) -> bool:
    """ "At the beginning of the next end step, you may pay {3}{B}. If you don't, return
    that card to the battlefield under its owner's control.": the second is done where
    the payment is asked, later. Phase has it stand beside the delayed trigger, where
    nothing was asked yet."""
    chain = [*links(place.head)]
    pays = _is_asked_too_soon(*chain[-2:]) if len(chain) > 1 else None
    if pays is None:
        return False
    *before, delay, then = chain
    if any(body.get("optional") for body in before):
        return False
    match doc.sentences(place.words):
        case [*_, asks, behind]:
            waits = _said_of(place, _MAY_PAY_LATER, asks)
            reads = _reads(place, _context(place, chain, len(before)), behind)
        case _:
            return False
    if waits is None or reads is None or len(reads) != 1:
        return False
    when, cost = waits
    said = (delay["effect"]["condition"], pays["effect"]["cost"])
    if said != (when, cost) or not _is_that_one(then, reads[0]):
        return False
    delay["sub_ability"], pays["sub_ability"] = None, then
    return True


def _is_that_one(body: dict, read: _Read) -> bool:
    """Whether phase's ``body`` is ``read``, word for word."""
    held = {**body["effect"], **read.clause.body.effect}
    return held == body["effect"] and body.get("condition") == read.condition


def _comes_back_at_once(look: dict, then: dict) -> bool:
    """Whether phase buried all the cards looked at and has the one kept come back."""
    effect = then.get("effect") or {}
    where = (effect.get("type"), effect.get("origin"), effect.get("destination"))
    back = where == ("ChangeZone", "Graveyard", "Hand") and _bare(then)
    return back and _took_nothing(look["effect"]) and effect.get("target") == PARENT


def buries_a_look(place: Place) -> int | None:
    """The number of the look in ``place`` that phase cut from what is kept of it."""
    chain = [*links(place.head)]
    pairs = enumerate(itertools.pairwise(chain))
    return next((i for i, two in pairs if _comes_back_at_once(*two)), None)


def keep_of_a_look(place: Place) -> bool:
    """ "Look at the top two cards of your library. Put one into your hand and the other
    into your graveyard.": phase has the three as one ``Dig`` behind "one of them", and
    without "of them" a look that takes nothing and a card back from the graveyard."""
    at, spans = buries_a_look(place), doc.sentences(place.words)
    if at is None or not place.own:
        return False
    chain = [*links(place.head)]
    for n, (first, second) in enumerate(itertools.pairwise(spans)):
        start = _start(place, first) if n == 0 else first[0]
        many = start is not None and _said_of(place, LOOKED_AT, (start, first[1]))
        kept = _said_of(place, KEPT_AND_BURIED, second)
        if not many or kept is None or chain[at]["effect"]["count"] != fixed(many):
            continue
        said, one_is_left = kept
        if one_is_left and many != said["keep_count"] + 1:
            return False
        chain[at]["effect"].update(said)
        chain[at]["sub_ability"] = chain[at + 1].get("sub_ability")
        return True
    return False


#: That what was not played is still there.
_IF_UNPLAYED = comb.alt(
    say("if any of", "those cards", "remain exiled"),
    say("if you haven't", "played it"),
)
_THOSE_TOKENS = lit("Those tokens have")


def _played_from_exile(body: dict) -> dict | None:
    """The cards ``body`` lets a player play from exile, as phase's node."""
    effect = body.get("effect") or {}
    permission = (effect.get("permission") or {}).get("type")
    cards = effect.get("target")
    whole = isinstance(cards, dict) and cards.get("type") == "TrackedSet"
    return cards if permission == "PlayFromExile" and whole else None


def _later_if_unplayed(words: str) -> tuple[dict, str] | None:
    """ "At the beginning of the next end step, if any of those cards remain exiled, put
    ...": when, and the words of what is done then."""
    waits = comb.seq(AT_THE_NEXT, _COMMA).run(words)
    asked = waits and comb.seq(_IF_UNPLAYED, _COMMA).run(waits[1])
    return (waits[0][0], asked[1]) if waits and asked else None


def _nothing_without_them(reads: tuple[Clause, ...]) -> bool:
    """Whether nothing is done where no card was left: what stands behind the first
    instruction is done as many times as cards were moved."""
    counts = (read.body.effect.get("count") for read in reads[1:])
    many = (held.get("qty") for held in counts if isinstance(held, dict))
    of_them = [qty for qty in many if qty and qty.get("destination") == "Graveyard"]
    return len(of_them) == len(reads) - 1


def bury_the_unplayed(place: Place, chain: list[dict], i: int) -> bool:
    """ "At the beginning of the next end step, if any of those cards remain exiled, put
    them into your graveyard, then create a token for each card put into your graveyard
    this way.": phase parks it without its words, behind the instruction that lets the
    cards be played. What is said of "those tokens" behind it is done with them."""
    wordless = i > 0 and not parked(chain[i])
    cards = _played_from_exile(chain[i - 1]) if wordless else None
    spans = doc.sentences(place.words)
    opens = (
        (n, _later_if_unplayed(place.words[slice(*at)])) for n, at in enumerate(spans)
    )
    said = [(n, read) for n, read in opens if read is not None]
    if cards is None or len(said) != 1:
        return False
    ((n, (when, rest)),) = said
    end = spans[n][1]
    ctx = ParseContext(unplayed=cards)
    read = sentence(ctx, place.words[:end], end - len(rest))
    if read is None or read.guard or not _nothing_without_them(read.clauses):
        return False
    first = read.clauses[0].body.effect
    if first.get("target") != cards or any(c.only_if for c in read.clauses):
        return False
    then, behind = chain[i].get("sub_ability"), None
    of_tokens = place.words[slice(*spans[n + 1])] if n + 1 < len(spans) else ""
    if then is not None and _THOSE_TOKENS.run(of_tokens) is not None:
        if then["effect"]["type"] != "GenericEffect":
            return False
        behind, then = {**then, "sub_ability": None}, then.get("sub_ability")
        behind = of_those_tokens(behind)
    done = chained(
        [_Read(c, opens=False, condition=None, guard_at=None) for c in read.clauses],
        behind,
    )
    if done is None:
        return False
    chain[i].update(effect=later(when, done, of_a_set=True), sub_ability=then)
    return True


def _waits(body: dict) -> dict:
    """The body a delayed trigger does, of ``body``; nothing of any other."""
    effect = body.get("effect") or {}
    delayed = effect.get("type") == "CreateDelayedTrigger"
    return effect.get("effect") or {} if delayed else {}


def return_both_later(rec: dict, place: Place) -> bool:
    """ "Return that card and the sacrificed card to the battlefield under your control
    at the beginning of your next upkeep.": phase makes two delayed triggers of the one,
    and parks what the second returns."""
    chain = [*links(place.head)]
    for i, (body, behind) in enumerate(itertools.pairwise(chain)):
        told = parked(_waits(behind))
        at = doc.standing_at(told, place.words) if told and _waits(body) else None
        if at is None or parked(_waits(body)) is not None:
            continue
        spent = _sacrifices((rec.get("additional_cost") or {}).get("data"))
        ctx = replace(_context(place, chain, i), sacrificed=spent)
        reads = _reads(place, ctx, at)
        if not reads or len(reads) != 1:
            continue
        said = reads[0].clause.body.effect
        when = (said.get("condition"), body["effect"]["condition"])
        if when[0] != when[1] or behind["effect"]["condition"] != when[1]:
            continue
        both = _waits({"effect": said})
        if not _same({**both, "sub_ability": None}, _waits(body)):
            continue
        body["effect"], body["sub_ability"] = said, behind.get("sub_ability")
        return True
    return False


def card_a_pair(place: Place, chain: list[dict], i: int) -> bool:
    """ "Reveal the top ten cards of your library. For each color pair, choose a card
    that's exactly those colors from among them. Put the chosen cards into your hand and
    the rest on the bottom of your library in a random order.": the choice is parked,
    and of the sentence behind it phase keeps where the rest goes."""
    n = _before_the_rest(place, chain, i)
    if n is None:
        return False
    shown = chain[i - 1]["effect"]
    if (shown["type"], shown.get("player")) != ("RevealTop", {"type": "Controller"}):
        return False
    spans = doc.sentences(place.words)
    taken = _said_of(place, ONE_A_PAIR, spans[n])
    rest = _said_of(place, CHOSEN_AND_THE_REST, spans[n + 1])
    if taken is None or rest is None:
        return False
    chain[i + 1]["effect"], then = rest, chain[i + 1]
    first, *more = taken
    for effect in reversed(more):
        chooses = effect["type"] == first["type"]
        hangs = {"sub_link": _NEXT_SENTENCE} if chooses else {}
        then = {**AT_REST, "effect": effect, "sub_ability": then, **hangs}
    chain[i].update(effect=first, sub_ability=then)
    return True


def _says_otherwise(body: dict) -> bool:
    """Whether phase parked the word "Otherwise" alone, between the two instructions it
    lost the condition of."""
    return whole(lit("Otherwise"), parked(body) or "") is not None


def if_not(place: Place, chain: list[dict], i: int) -> bool:
    """ "If an opponent protects it, remove a defense counter from it. Otherwise, put a
    defense counter on it.": where phase reads no condition it has both instructions one
    behind the other, the word parked between them. The condition goes on the first,
    the second to its ``else_ability``, and what a later sentence says behind both."""
    spans = doc.sentences(place.words)
    n = next((n for n, at in enumerate(spans) if _is_otherwise(place, at)), 0)
    if not _says_otherwise(chain[i]) or n == 0 or i == 0:
        return False
    first = next((k for k in range(i - 1, 0, -1) if _opens(chain[k])), 0)
    stop = next((k for k in range(i + 2, len(chain)) if _opens(chain[k])), len(chain))
    ctx, at = _context(place, chain, first), spans[n - 1]
    start = _start(place, at) if n == 1 else at[0]
    if start is None or not _hangs(place, chain, at, first):
        return False
    read, so = sentence(ctx, place.words[: at[1]], start), _reads(place, ctx, at)
    if read is None or not so or so[0].condition is None or so[0].of_the_trigger:
        return False
    spoken = None if read.guard is None else spoken_of(read.guard)
    behind = len(place.words) - len(otherwise_of(place))
    second = sentence(read.before.guarded(spoken), place.words[: spans[n][1]], behind)
    asks = second is None or second.guard or any(c.only_if for c in second.clauses)
    if second is None or asks or second.instead or so[0].instead:
        return False
    if_so, else_ = chain[first:i], chain[i + 1 : stop]
    not_so = [_Read(c, k == 0, c.only_if, None) for k, c in enumerate(second.clauses)]
    held = if_so[0].get("condition")
    if held not in (None, so[0].condition) or if_so[0].get("else_ability"):
        return False
    if not (_is_as_read(if_so, so) and _is_as_read(else_, not_so, "target")):
        return False
    then = chain[stop] if stop < len(chain) else None
    for body, read_ in zip(else_, not_so, strict=True):
        body["effect"] = read_.clause.body.effect
        # phase says so of every body that adds mana, and none of an ability that is a
        # mana ability (CR 605.1a) stands behind an "otherwise"
        body.pop("is_mana_ability", None)
    else_[0].pop("sub_link", None)
    else_[-1]["sub_ability"] = copy.deepcopy(then)
    if_so[-1]["sub_ability"] = then
    if_so[0].update(condition=so[0].condition, else_ability=else_[0])
    return True


def otherwise_of(place: Place) -> str:
    """The words behind the one "Otherwise, " of ``place``, to their end."""
    return doc.otherwise(place.words) or ""


def _is_otherwise(place: Place, at: doc.Span) -> bool:
    """Whether the sentence ``at`` is the one of its ability that opens so."""
    behind = otherwise_of(place)
    opens = len(place.words) - len(behind) - len("Otherwise, ")
    return bool(behind) and opens == at[0]


def _is_as_read(bodies: list[dict], reads: list[_Read], but_for: str = "") -> bool:
    """Whether phase has ``bodies`` as we read them, no more and no less, their
    condition apart; ``but_for``: and one field of the effect, which phase may have lost
    with the condition."""
    return len(bodies) == len(reads) and all(
        _agrees(body, read)
        and all(body.get(k) == v for k, v in read.clause.body.fields().items())
        and _accounts_for({**body, "condition": None}, read, this_turn=False)
        and _same(
            _but_for(but_for, read.clause.body.effect),
            _but_for(but_for, body["effect"]),
        )
        for body, read in zip(bodies, reads, strict=True)
    )


def _but_for(field: str, effect: dict) -> dict:
    return {**effect, field: None}


#: How a parked body is read: alone, or with the typed ones beside it.
_OF_A_PARKED = (
    type_parked,
    take_of_a_look,
    card_a_pair,
    if_not,
    bury_the_unplayed,
)


# ── A sentence phase typed itself, and typed wrongly in the field a rule names ───


@dataclass(frozen=True)
class Field:
    """One field of phase's own typed node and what may be written there.

    ``node``: phase's node by its ``type`` or by the field it stands in, ``BODY`` an
    instruction's own fields, ``TRIGGER`` the trigger's. ``writes``: the form that
    belongs in its ``field``, or ``MOVED``. ``over``: the forms phase wrongly has in
    its place, which it REPLACES: phase's value IS one of them, and says the same as
    ours by every field the two share (whose, how many, which). With none named, or
    ``DROPPED`` beside them, it ADDS: phase dropped the part, and a field that holds
    anything else in its place is left as it is."""

    node: str
    field: str
    writes: str
    over: tuple[str, ...] = ()


@dataclass(frozen=True)
class WriteOver:
    """What a rule may write over phase's own typed node: a line a sentence pattern.

    ``words``: words of the rule's own, each a word or a few that stand together, in
    small letters alone ("opponents" for "opponent's"); a sentence that holds none of
    them is not looked at. ``node``, ``field``, ``writes``,
    ``over``: its ONE field (``Field``). ``beside``: the other fields that say one thing
    together with it ("for each opponent": how many targets, and whose). The line writes
    all of them or none. ``noted``: what it writes is told in a note in brackets behind
    a token the card makes; a card without one is not looked at."""

    words: tuple[str | tuple[str, ...], ...]
    node: str
    field: str
    writes: str
    over: tuple[str, ...] = ()
    beside: tuple[Field, ...] = ()
    noted: bool = False

    @property
    def parts(self) -> tuple[Field, ...]:
        """Every field the line names."""
        own = Field(self.node, self.field, self.writes, self.over)
        return (own, *self.beside)


#: The nodes that phase gives no ``type``.
BODY, TRIGGER = "body", "trigger"
#: In ``Field.over``: nothing stands in the field, phase dropped the part.
DROPPED = "dropped"
#: In ``Field.writes``: nothing belongs in the field, for another field of the line says
#: now, value for value, what phase said here.
MOVED = "moved"
#: In ``Field.writes``: nothing belongs in the field, for phase took words of another of
#: the line's fields for it: "put there this turn" for how long the instruction lasts.
TAKEN = "taken"
#: In ``Field.writes``: any form the field holds. An "if" that phase dropped is the same
#: fault whatever it asks.
ANYTHING = "anything"
#: How a repeat is timed: it leaves with a repeat that has moved.
_REPEAT, _TIMING = "repeat_for", "repeat_timing"

#: "If a Saproling was sacrificed this way" of the cost: what the cost paid, never what
#: the instruction before moved. "Target enchanted creature": any that holds an Aura,
#: never the one this card is attached to.
_PAID, _HOLDS = "CostPaidObjectMatchesFilter", "HasAttachment"
#: "That player controls" of a player this ability targets, typed as yours.
_THEIRS = Field("Typed", "controller", "TargetPlayer", ("You",))
#: EVERY RULE THAT WRITES OVER PHASE'S OWN READING. Our grammar has read the whole
#: sentence, and phase's nodes for it differ from what was read in this field alone, or
#: in these fields together. A line under three cards, or of several fields, has laws of
#: its own (``test_oracle_write_over.py``, "A line under three cards").
WRITES_OVER: tuple[WriteOver, ...] = (
    # 3 cards of the pool (2026-12-24)
    WriteOver(
        ("sacrificed",), BODY, "condition", _PAID, (DROPPED, "ZoneChangedThisWay")
    ),
    # 7 cards of the pool (2026-12-24)
    WriteOver(("enchanted",), "Typed", "properties", _HOLDS, ("EnchantedBy",)),
    # "When that creature leaves the battlefield this turn, sacrifice ~", "When that
    # creature dies this turn, destroy ~": typed as the creature, not the card: 4 cards
    # of the pool (2026-12-25)
    WriteOver(
        ("leaves", ("this", "turn")),
        "effect",
        "target",
        "SelfRef",
        ("ParentTarget",),
    ),
    # "For each opponent, choose up to one target creature that player controls": typed
    # as one creature of yours, chosen once for each opponent, where phase has one
    # target for each of them in the same words behind other verbs:
    # 3 cards of the pool (2026-12-25)
    WriteOver(
        ("opponent",),
        **vars(_THEIRS),
        beside=(
            Field("multi_target", "max", "Ref", ("Fixed",)),
            Field(BODY, _REPEAT, MOVED, ("Ref",)),
        ),
    ),
    # "Creatures target player controls can't block this turn. ~ deals 1 damage to each
    # white and/or blue creature that player controls": that player's, as phase has the
    # first sentence: 1 card of the pool (2026-12-25)
    WriteOver((("that", "player", "controls"),), **vars(_THEIRS)),
    # "Whenever another nontoken creature you control dies, ~ endures 2": the card
    # itself, not the creature that died: 1 card of the pool (2026-12-25)
    WriteOver(("endures",), "Endure", "subject", "SelfRef", ("TriggeringSource",)),
    # "Attacking, blocking, or tapped creature", "permanent or suspended card": phase
    # has one of the kinds a target may be, or none: 3 cards of the pool (2026-12-25)
    WriteOver(("tapped", "suspended"), "effect", "target", "Or", ("Typed",)),
    # "Target creature card from a graveyard that was put there this turn": phase drops
    # when the card came, and has the instruction last until end of turn: 1 card of the
    # pool (2026-12-25)
    WriteOver(
        (("put", "there"),),
        "Typed",
        "properties",
        "ZoneChangedThisTurn",
        (DROPPED,),
        (Field(BODY, "duration", TAKEN, ("UntilEndOfTurn",)),),
    ),
    # "Target card in exile that was put there from your graveyard this turn": whose
    # graveyard, dropped, which phase has of "an opponent's graveyard": 1 card of the
    # pool (2026-12-25)
    WriteOver(
        (("an", "opponents", "graveyard"), ("put", "there")),
        "Typed",
        "properties",
        "Owned",
        (DROPPED,),
    ),
    # "Up to six target creature cards with different names": 3 cards of the pool
    # (2026-12-25)
    WriteOver(
        (("with", "different"),), "Typed", "properties", "SharesQuality", (DROPPED,)
    ),
    # "If a source you control with an odd mana value would deal damage": whose damage,
    # dropped, which phase has of "a red source you control": 1 card of the pool
    # (2026-12-26)
    WriteOver(
        (("source", "you", "control"),),
        "replacements",
        "damage_source_filter",
        "Typed",
        (DROPPED,),
    ),
    # "Ferocious — If you control a creature with power 4 or greater, damage can't be
    # prevented this turn": an "if" of which phase kept nothing, so that it is always
    # done: 9 cards of the pool (2026-12-26)
    WriteOver(("if",), BODY, "condition", ANYTHING, (DROPPED,)),
    # "Create a tapped Mutavault token." with the note that tells its abilities (CR
    # 111.11), which phase dropped with the note: 3 cards of the pool (2027-01-01)
    WriteOver(
        ("token",), "effect", "static_abilities", ANYTHING, (DROPPED,), noted=True
    ),
    # The ability a token has in quotes, and its "unless", which phase has of the event:
    # 1 card of the pool (2026-12-27)
    WriteOver(
        ("with",),
        "Token",
        "static_abilities",
        ANYTHING,
        (DROPPED,),
        (Field(TRIGGER, "unless_pay", TAKEN, ("cost",)),),
    ),
    # 5 cards of the pool (2026-12-28)
    WriteOver(("among",), BODY, "multi_target", ANYTHING, (DROPPED,)),
    # "As long as a permanent left the battlefield under your control this turn, if a
    # source you control would deal damage": when it is replaced, dropped, which phase
    # has of a card that enters with counters: 1 card of the pool (2027-01-01)
    WriteOver(
        (("left", "the", "battlefield"),),
        "replacements",
        "condition",
        "OnlyIfQuantity",
        (DROPPED,),
    ),
    # "equipped" and ``EquippedBy`` join it (Dáin Ironfoot, Item Shopkeep, Cloud,
    # Ex-SOLDIER) when the links' boosts have a number for a pick narrowed by
    # ``HasAttachment``: tried 2026-12-25, the first two lose theirs. "Equipped
    # creatures you control" (Resistance Reunited) lacks two parts,
    # ``Typed.properties`` and ``Typed.controller``: a line writes one.
)


@dataclass(frozen=True)
class Difference:
    """A field in which phase's node ``held`` is not what the sentence says: what was
    read (``said``) and what phase typed. ``names``: what a rule may call the node.
    ``picked``: when so many are picked that are no targets, told with how many."""

    held: dict = field(repr=False)
    names: tuple[str, ...]
    field: str
    said: object
    typed: object
    picked: str | None = None


#: When an instruction's object is chosen: a target as the spell is cast (CR 601.2c),
#: what is no target as the instruction is followed (608.2d).
_PICKED = "target_choice_timing"
#: Lists that say several things of one object, in no order.
_SETS = ("type_filters", "properties")
#: Fields of a node that say nothing of what it does.
_ASIDE = frozenset({"description", "printed_clause", "uses_tracked_set"})


def _at_rest(value: object) -> bool:
    return value is None or value is False or value in ("", [], {})


#: The same of an instruction's body, and what its cost says.
_ASIDE_OF_A_BODY = (_NOT_THE_WORDS - {"effect"}) | _ASIDE | {"cost_reduction"}


def _same(said: object, typed: object) -> bool:
    """Whether two values say the same: a field at rest is as good as none, and what a
    list holds stands in no order."""
    if _at_rest(said) or _at_rest(typed):
        return _at_rest(said) and _at_rest(typed)
    if isinstance(said, dict) and isinstance(typed, dict):
        names = {*said, *typed} - _ASIDE
        return all(_same(said.get(name), typed.get(name)) for name in names)
    if isinstance(said, list) and isinstance(typed, list):
        return _apart(said, typed) == ([], [])
    return type(said) is type(typed) and said == typed


def _apart(said: list, typed: list) -> tuple[list, list]:
    """What only ``said`` holds and what only ``typed`` holds."""
    left, more = list(typed), []
    for value in said:
        alike = next((n for n, held in enumerate(left) if _same(value, held)), None)
        if alike is None:
            more.append(value)
        else:
            del left[alike]
    return more, left


def _members(diff: Difference) -> tuple[list, list]:
    """What the sentence says and phase's field lacks, and what stands there that the
    sentence does not say."""
    if isinstance(diff.said, list) and isinstance(diff.typed, list):
        return _apart(diff.said, diff.typed)
    said = [] if _at_rest(diff.said) else [diff.said]
    return said, [] if _at_rest(diff.typed) else [diff.typed]


def _pairs(said: object, typed: object, at: str) -> list[tuple[dict, dict]] | None:
    """The nodes of one kind under a field that are to be compared field by field;
    ``None`` where the field itself differs."""
    if at not in _SETS and isinstance(said, list) and isinstance(typed, list):
        ours, theirs = _apart(said, typed)
    else:
        ours, theirs = [said], [typed]
    if len(ours) != len(theirs):
        return None
    pairs = []
    for a, b in zip(ours, theirs, strict=True):
        if not isinstance(a, dict) or not isinstance(b, dict):
            return None
        if a.get("type") != b.get("type"):
            return None
        pairs.append((a, b))
    return pairs


def differences(said: dict, typed: dict, at: str) -> list[Difference]:
    """Each field in which phase's node ``typed``, which stands ``at`` a field, is not
    ``said``: the deepest node that differs, and never the field it stands in. Of a
    trigger only what the sentence says: the rest of it is its event's."""
    out: list[Difference] = []
    aside = _ASIDE_OF_A_BODY if at == BODY else _ASIDE
    if at != BODY and typed.keys() >= AT_REST.keys():  # the body of a delayed trigger
        aside = _ASIDE_OF_A_BODY - {"cost", "sub_ability"}
    for name in dict.fromkeys((*said, *(() if at == TRIGGER else typed))):
        ours, theirs = said.get(name), typed.get(name)
        if name in aside or _same(ours, theirs):
            continue
        kind = typed.get("type")
        names = (kind, at) if isinstance(kind, str) else (at,)
        pairs = _pairs(ours, theirs, name)
        if pairs is None:
            when = said.get(_PICKED) if name == "multi_target" else None
            out.append(Difference(typed, names, name, ours, theirs, when))
        for a, b in pairs or ():
            out.extend(differences(a, b, name))
    return out


def _is(value: object, form: str) -> bool:
    """Whether ``value`` is of phase's ``form``: by its ``type``, by the key phase tells
    it by, or as a bare word."""
    if isinstance(value, dict):
        named = value.get("type", next(iter(value), None))
        return named == form or (form == ANYTHING and named is not None)
    return isinstance(value, str) and value == form


def _holds(value: object, form: str) -> bool:
    """Whether ``value`` is of ``form``, or holds a node that is."""
    inner = [*value.values()] if isinstance(value, dict) else value
    held = inner if isinstance(inner, list) else []
    return _is(value, form) or any(_holds(node, form) for node in held)


def _under(node: object, name: str) -> Iterator[object]:
    """What ``node`` says by its field ``name``, or the nodes nearest to it that have
    one."""
    if isinstance(node, dict) and name in node:
        yield node[name]
        return
    inner = [*node.values()] if isinstance(node, dict) else node
    for held in inner if isinstance(inner, list) else ():
        yield from _under(held, name)


def _apart_in(said: object, typed: object) -> list[str]:
    """The fields two forms share and do not say the same by: whose, how many, which. A
    wrong form is no reason to write over those. One kind in the place of several says
    nothing by a field it leaves at rest."""
    if not isinstance(typed, dict):
        return []
    aside = _ASIDE | {"type"}
    if _is(said, "Or"):
        aside |= {name for name, held in typed.items() if _at_rest(held)}
    shared = {n: [*_under(said, n)] for n in typed if n not in aside}
    return [
        name
        for name, ours in shared.items()
        if ours and not any(_same(value, typed[name]) for value in ours)
    ]


def _in_its_field(part: Field, diff: Difference) -> bool:
    return part.node in diff.names and part.field == diff.field


def _at_its_field(part: Field, diff: Difference) -> bool:
    """Whether ``diff`` is in the field of ``part``, and what belongs there of the form
    it writes."""
    missing, _wrong = _members(diff)
    said = any(_holds(value, part.writes) for value in missing)
    return said and _in_its_field(part, diff)


def _left_out(part: Field, diff: Difference) -> bool:
    """Whether the sentence says the form ``part`` writes in what differs, and phase
    has it nowhere there: in the part's own field, or in an instruction, a filter or a
    number of instructions that is another one altogether."""
    if part.writes == ANYTHING and not _at_rest(diff.typed):
        return False  # phase has a form there, and says it its own way
    beside = _holds(diff.said, part.writes) and not _holds(diff.typed, part.writes)
    return beside or _at_its_field(part, diff)


def _has_moved(part: Field, diff: Difference, differ: list[Difference]) -> bool:
    """Whether the sentence says nothing in the field of ``part``, and what phase says
    there is what belongs in another of the fields that ``differ``, value for value. How
    a repeat is timed leaves with the repeat."""
    if diff.field == _TIMING:
        beside = [d for d in differ if d.held is diff.held and d.field == _REPEAT]
        return any(_has_moved(part, repeat, differ) for repeat in beside)
    missing, wrong = _members(diff)
    if missing or len(wrong) != 1 or not _in_its_field(part, diff):
        return False
    named = any(_is(wrong[0], form) for form in part.over)
    return named and any(_same(d.said, wrong[0]) for d in differ)


def _may_write(part: Field, diff: Difference, differ: list[Difference]) -> bool:
    """Whether ``diff``, one of all that ``differ``, is what ``part`` names and no more.
    A part phase dropped is of the form it writes. A form phase has in its place is one
    the part names, one for one, and all else the two forms say is the same."""
    if part.writes == MOVED:
        return _has_moved(part, diff, differ)
    if part.writes == TAKEN:
        missing, wrong = _members(diff)
        named = [form for form in part.over for value in wrong if _is(value, form)]
        return _in_its_field(part, diff) and not missing and len(named) == 1
    if not _at_its_field(part, diff):
        return False
    missing, wrong = _members(diff)
    if not wrong:
        adds = not part.over or any(form == DROPPED for form in part.over)
        return adds and all(_holds(value, part.writes) for value in missing)
    if (len(missing), len(wrong)) != (1, 1):
        return False
    (said,), (typed,) = missing, wrong
    named = _is(said, part.writes) and any(_is(typed, form) for form in part.over)
    return named and not _apart_in(said, typed)


def _fields_of(diff: Difference) -> list[str]:
    """What to call ``diff`` for a reader: its field, and what of it two forms do not
    say the same by."""
    at = f"{diff.names[0]}.{diff.field}"
    both = zip(*_members(diff), strict=False)
    return [at, *(f"{at}.{name}" for pair in both for name in _apart_in(*pair))]


#: The fields phase writes on a node of this name where they say nothing too.
_ALWAYS = {BODY: AT_REST, "replacements": oracle_replacement.AT_REST}


def _put(diff: Difference) -> None:
    """A field of phase's node as the sentence says it: what it held rightly stays where
    it stands. An instruction or a replacement of phase's has no field for what it does
    not say, but for those of ``_ALWAYS``."""
    value = diff.said
    always = next((_ALWAYS[name] for name in diff.names if name in _ALWAYS), None)
    if _at_rest(value) and always is not None and diff.field not in always:
        del diff.held[diff.field]
        return
    if isinstance(value, list) and isinstance(diff.typed, list):
        missing, wrong = _apart(value, diff.typed)
        value = [held for held in diff.typed if held not in wrong] + missing
    diff.held[diff.field] = value
    if diff.picked is not None:
        diff.held[_PICKED] = diff.picked


@dataclass(frozen=True)
class Beside:
    """A sentence that holds the words of ``rules``, read whole beside phase's own nodes
    for it: where they differ, and what one of the rules may write there."""

    words: str
    rules: tuple[WriteOver, ...]
    differ: list[Difference]

    @property
    def to_write(self) -> list[Difference]:
        """The fields of the one rule, wherever the sentence differs in them: nothing
        where it differs in any other, or where one of them is as the words say."""
        for rule in self.rules:
            written = [
                [_may_write(part, diff, self.differ) for diff in self.differ]
                for part in rule.parts
            ]
            if all(map(any, written)) and all(map(any, zip(*written, strict=True))):
                return self.differ
        return []

    @property
    def in_more(self) -> list[str]:
        """The fields that differ where the sentence says what a rule would write and
        phase's part does not: others differ beside it, phase has a form there that no
        rule names, or the part around it is another. Somebody has to read the card."""
        parts = [part for rule in self.rules for part in rule.parts]
        own = any(_left_out(part, d) for part in parts for d in self.differ)
        if self.to_write or not own:
            return []
        return [name for diff in self.differ for name in _fields_of(diff)]


def of_words(rules: tuple[WriteOver, ...], words: str) -> tuple[WriteOver, ...]:
    """The rules of which a word, or a few that belong together, stands in ``words``:
    the others have no work there. ``words`` are gone through once for all of them."""
    begun = [
        ((said,) if isinstance(said, str) else said, rule)
        for rule in rules
        for said in rule.words
    ]
    opens = comb.find_word(few[0] for few, _rule in begun)
    stand: list[WriteOver] = []
    while (found := opens.run(words)) is not None:
        first, words = found
        stand += [
            rule
            for few, rule in begun
            if few[0] == first
            and comb.phrase(*((word,) for word in few[1:])).run(words) is not None
        ]
    return tuple(rule for rule in rules if rule in stand)


#: What is said of a whole ability and stands on no body of it.
_OF_THE_ABILITY = comb.alt(
    lit("activate"), lit("this ability triggers only"), lit("do this only")
)


def _sentences(place: Place) -> list[tuple[doc.Span, int, list[dict]]]:
    """Each sentence of ``place``, how many bodies stand in front of it and the bodies
    phase has for it. Only the first one where phase opens more or fewer sentences than
    are printed: the head's is the first, and which later body is whose is not told.
    Where phase holds all of them for one, they stand there as one as well, all the
    words beside all the bodies.
    None where the words are not the place's own: they are another ability's, or stand
    behind an "Otherwise" or a delayed trigger's event."""
    if not place.own:
        return []
    held: list[list[dict]] = []
    for body in links(place.head):
        if not held or body.get("sub_link") == _NEXT_SENTENCE:
            held.append([])
        held[-1].append(body)
    words = place.words
    spans = doc.sentences(words)
    while spans and _OF_THE_ABILITY.run(words[slice(*spans[-1])]) is not None:
        spans.pop()
    spans = _past_the_pick(place, links(place.head), spans)
    whole = []
    if len(spans) != len(held):
        if len(held) == 1 and spans:
            whole = [((spans[0][0], spans[-1][1]), 0, held[0])]
        spans, held = spans[:1], held[:1]
    fronts = [sum(map(len, held[:n])) for n in range(len(held))]
    return whole + list(zip(spans, fronts, held, strict=False))


def _chosen_here(bodies: list[dict]) -> int | None:
    """Phase's number for the player these bodies choose."""
    said = [body.get("declares_chosen_group") for body in bodies]
    return next((n for n in said if isinstance(n, int) and n >= FIRST_GROUP), None)


def beside(place: Place, rules: tuple[WriteOver, ...]) -> Iterator[Beside]:
    """Each sentence of ``place`` that holds words of ``rules`` and that is read whole,
    beside what phase typed for it."""
    if not of_words(rules, place.words):
        return
    for span, front, bodies in _sentences(place):
        printed = place.words[slice(*span)]
        own = of_words(rules, printed)
        if not own or any(parked(body) for body in bodies):
            continue
        here = replace(place, group=_chosen_here(bodies) or place.group)
        chain = [*links(place.head)]
        reads = _reads(here, _context(here, chain, front), span)
        if reads is None:
            continue
        yield Beside(printed, own, _compared(place, bodies, reads))


# ── Two subjects and one "until end of turn", of which phase has one ─────────────

_CHANGED = ("gets", "get", "gains", "gain")
_OF_THEM = comb.phrase(("of",), ("them",))
_GETS_OR_GAINS = comb.keyword(_CHANGED)


def _change_alike(words: str) -> bool:
    """Whether ``words`` say "both gain" or "each get" of two objects."""
    each = comb.find_word(("both", "each"))
    here = each.run(words)
    while here is not None and _GETS_OR_GAINS.run(here[1].lstrip()) is None:
        here = each.run(here[1])
    return here is not None


_GIVES_UP = comb.phrase(("sacrifices",), ("it",))


def _gives_it_up(behind: str) -> bool:
    """Whether what stands ``behind`` "chooses" says "and sacrifices it"."""
    verb = comb.find_word(("and",))
    here = verb.run(behind)
    while here is not None and _GIVES_UP.run(here[1]) is None:
        here = verb.run(here[1])
    return here is not None


def _of_two(read: tuple[str, str]) -> bool:
    """Whether "one" is "one of them", or "chooses" has what is chosen sacrificed."""
    word, behind = read
    if word == "one":
        return _OF_THEM.run(behind) is not None
    return _gives_it_up(behind)


def changes_two(words: str) -> bool:
    """Whether ``words`` say twice that something gets or gains, or that two objects do,
    or do something to "one of them", or that what is chosen is sacrificed."""
    if _change_alike(words):
        return True
    either = comb.find_word(("one", "chooses"))
    here = either.run(words)
    while here is not None and not _of_two(here):
        here = either.run(here[1])
    verb = comb.find_word(_CHANGED)
    first = verb.run(words) if here is None else None
    return here is not None or bool(first and verb.run(first[1]))


_ANYTHING = {"type": "Any"}


def _of_the_first(body: dict, one: dict, other: dict) -> bool:
    """Whether phase's one ``body`` is the first of the two effects, or gives the first
    subject what the second gets, or gives what both get to any target."""
    typed = body["effect"]
    if _same(one, typed):
        return True
    if _same({**one, "target": _ANYTHING}, typed):
        return _same({**other, "target": _ANYTHING}, typed)
    whom = [static["affected"] for static in typed.get("static_abilities") or ()]
    gets, second = changes_of(one), changes_of(other)
    held = bool(gets and second) and changes_of(typed) == [*gets, *second]
    return held and whom == [one.get("target")]


def part_the_two(place: Place) -> bool:
    """ "~ gets +1/+0 and creatures you control gain trample until end of turn": phase
    has one body for the two, and gives both to the first or loses the second. "Tap up
    to three target creatures. Put a stun counter on one of them.": it has the counter,
    on all of them, and lost the choice of the one."""
    done, chain = False, [*links(place.head)]
    if not changes_two(place.words):
        return False
    for span, front, bodies in _sentences(place):
        if len(bodies) != 1 or parked(bodies[0]) is not None:
            continue
        reads = _reads(place, _context(place, chain, front), span)
        match reads:
            case [first, second]:
                (body,) = bodies
            case _:
                continue
        one, other = first.clause.body, second.clause.body
        if one.also is not other:
            continue
        chosen = one.effect["type"] == "ChooseFromZone"
        if chosen and not _same(other.effect, body["effect"]):
            continue
        if not chosen and not _of_the_first(body, one.effect, other.effect):
            continue
        at_rest = {**body, "effect": one.effect}
        if _compared(place, [at_rest], [first]):
            continue
        then = _new(second, body.get("sub_ability"))
        body.update(effect=one.effect, sub_ability=then)
        done = True
    return done


# ── Two cards a search found, one here and the other there ───────────────────────


_STAYS_EXILED = say("it", "remains exiled")


def told_of_the_exiled(place: Place) -> list[dict]:
    """The static abilities that phase gives this card and the words the one card just
    exiled."""
    out = []
    for one, then in itertools.pairwise(links(place.head)):
        lasts = then.get("duration")
        asks = lasts.get("ForAsLongAs") if isinstance(lasts, dict) else None
        said = str((asks or {}).get("condition", {}).get("text") or "")
        exiled = one["effect"]["type"] == "ExileTop"
        one_card = exiled and one["effect"]["count"] == fixed(1)
        if one_card and whole(_STAYS_EXILED, said) is not None:
            gives = then["effect"].get("static_abilities") or ()
            out += [held for held in gives if held["affected"] == SELF]
    return out


def give_to_the_exiled(place: Place) -> bool:
    """ "Exile the top card of your library. For as long as it remains exiled, it
    has "You may cast this card from exile as long as ... another spell this turn."":
    phase gives the ability to the card that says so, and counts the exiled card as the
    first of the spells cast."""
    told = told_of_the_exiled(place)
    for held in told:
        held["affected"] = EXILED
        _ask_of_its_cast(held["modifications"])
    return bool(told)


def _ask_of_its_cast(changes: list[dict]) -> None:
    for change in changes:
        gives = change.get("definition") or {}
        asked = whole(comb.Parser(asked_of_its_cast), gives.get("description") or "")
        if asked is not None:
            gives["condition"] = asked


def _finds_two(body: dict) -> bool:
    """Whether ``body`` searches for up to two cards, and says no place for each."""
    effect = body.get("effect") or {}
    if effect.get("type") != "SearchLibrary" or effect.get("split") is not None:
        return False
    return effect["count"] in TWO_AT_MOST


def finds_two(rec: dict) -> bool:
    return any(_finds_two(b) for place in places(rec) for b in links(place.head))


def split_the_found(place: Place) -> bool:
    """ "Search your library for up to two Forest cards and reveal them. Put one of them
    onto the battlefield tapped and the other into your hand, then shuffle.": phase has
    both cards go where the first does."""
    chain, spans = [*links(place.head)], doc.sentences(place.words)
    i = next((i for i, body in enumerate(chain) if _finds_two(body)), len(chain))
    moves = [body["effect"]["type"] for body in chain[i + 1 : i + 4]]
    if not place.own or moves != ["ChangeZone", "ChangeZone", "Shuffle"]:
        return False
    told = [_said_of(place, comb.Parser(one_and_the_other), at) for at in spans[1:]]
    said = [split for split in told if split is not None]
    if len(said) != 1 or chain[i + 2].get("sub_link") != _NEXT_SENTENCE:
        return False
    chain[i]["effect"]["split"] = said[0]
    chain[i]["sub_ability"] = chain[i + 3]
    return True


# ── "Activate only if" ───────────────────────────────────────────────────────────


def limit_the_activation(place: Place) -> bool:
    """ "Activate only if enchanted creature is untapped.": a limit on who activates the
    ability (CR 602.1b), which phase parked as its last instruction."""
    *front, last = links(place.head)
    words = parked(last)
    stands = None if words is None else doc.standing_at(words, place.words)
    if not front or stands is None or place.head.get("kind") != "Activated":
        return False
    ctx = ParseContext()
    told = say("activate only if", condition(ctx))
    at = doc.sentences(place.words)[-1]
    read = whole(told, place.words[slice(*at)]) if stands[0] == at[0] else None
    asked = read and for_an_activation(read[0], ctx)
    if not asked:
        return False
    held = place.head.get("activation_restrictions") or []
    place.head["activation_restrictions"] = [*held, asked]
    front[-1]["sub_ability"] = None
    return True


def all_said(place: Place) -> list[Difference] | None:
    """Where the whole ability of ``place`` is not as its words say, None where one of
    its sentences is not read."""
    held, chain = _sentences(place), [*links(place.head)]
    if sum(len(bodies) for _span, _front, bodies in held) != len(chain):
        return None
    out: list[Difference] = []
    for span, front, bodies in held:
        here = replace(place, group=_chosen_here(bodies) or place.group)
        reads = _reads(here, _context(here, chain, front), span)
        if reads is None:
            return None
        out += _compared(place, bodies, reads)
    return out


def _speaks_of(node: object, number: object) -> bool:
    """Whether ``node`` names the choice phase gave this ``number``: a player or an
    object by its ``group``, an instruction by the choice it reads."""
    if isinstance(node, list):
        return any(_speaks_of(held, number) for held in node)
    if not isinstance(node, dict):
        return False
    named = number in (node.get("group"), node.get("reads_chosen_group"))
    return named or any(_speaks_of(held, number) for held in node.values())


def _is_a_number_alone(place: Place, diff: Difference) -> bool:
    """Whether phase numbered a choice that no body of the ability names: the number
    says nothing of what the card does."""
    numbered = diff.field == "declares_chosen_group" and _at_rest(diff.said)
    return numbered and not _speaks_of(place.head, diff.typed)


def _compared(place: Place, bodies: list[dict], reads: list[_Read]) -> list[Difference]:
    said = [{"effect": read.clause.body.effect, **_fields(read)} for read in reads]
    if len(bodies) != len(reads):
        own = [read.condition for read in reads if read.of_the_trigger]
        alone = [{**body, "sub_ability": None} for body in bodies]
        return [Difference({}, (BODY,), "sub_ability", said + own, alone)]
    out: list[Difference] = []
    for body, read, ours in zip(bodies, reads, said, strict=True):
        if read.of_the_trigger and place.trig is not None:
            out += differences({"condition": read.condition}, place.trig, TRIGGER)
        held = place.trig if body is place.head and place.trig else {}
        if held.get("unless_pay"):
            paid = {"unless_pay": ours.pop("unless_pay", None)}
            out += differences(paid, held, TRIGGER)
        differ = differences(ours, body, BODY)
        out += [d for d in differ if not _is_a_number_alone(place, d)]
    return out + (_kept_on_the_trigger(place, out) if bodies[0] is place.head else [])


def _kept_on_the_trigger(place: Place, here: list[Difference]) -> list[Difference]:
    """The condition phase has on the trigger where a body's of the event's own sentence
    is not what the words say: whether it is that one, which would then stand twice, or
    the event's is not told. A later sentence's "if" is no trigger's (CR 603.4)."""
    kept = (place.trig or {}).get("condition")
    moved = any(d.field == "condition" and d.names == (BODY,) for d in here)
    if not kept or not moved or place.trig is None:
        return []
    return [Difference(place.trig, (TRIGGER,), "condition", None, kept)]


def write_over(place: Place, rules: tuple[WriteOver, ...]) -> bool:
    """What a rule may write of each sentence of ``place``, written."""
    return put_down(beside(place, rules))


def put_down(read: Iterable[Beside]) -> bool:
    """What a rule may write of each sentence or line of ``read``, written."""
    done = False
    for one in read:
        for diff in (fields := one.to_write):
            _put(diff)
        done = done or bool(fields)
    return done
