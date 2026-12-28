"""Which parser a printed line goes to, and the nodes phase wrote for it (phase:
``parser/oracle_dispatch.rs``).

A LINE of a face that is no instruction, no trigger and no activated ability is a static
ability or a replacement. Phase writes it in the card's own list, one node or several,
or parks it whole among the abilities. Our grammar reads the whole printed line and
gives the nodes that belong to it. Beside the ones phase wrote for that very line, a
rule of ``assembly.WRITES_OVER`` may write what it names (:func:`beside_lines`); in the
place of a parked line they are put as phase would have (:func:`type_parked_lines`).

A TRIGGER'S HEAD, its event with whom it is of, is read apart from what follows it: the
event phase left as words is typed (:func:`type_the_events`), and a rule that names the
trigger writes a field of one phase typed (:func:`beside_events`). The body stays.

Whose line a node is, its place tells and not what it says: phase gives a node the line
it is from, with the card's name as "~" and the reminder text gone, and where the card
prints that line once, whole, the node is of that line. A line printed twice, or of
which phase kept a part, is left as it is.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from itertools import pairwise

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle import (
    doc,
    oracle_cost,
    oracle_replacement,
    oracle_static,
)
from mtg_utils._card_ir.oracle.assembly import (
    TRIGGER,
    Beside,
    Difference,
    WriteOver,
    all_said,
    differences,
    instructions_of,
    of_words,
)
from mtg_utils._card_ir.oracle.context import PARENT, SELF, TRIGGERING, ParseContext
from mtg_utils._card_ir.oracle.oracle_condition import (
    IS_SOLVED,
    ONLY_IF_SOLVED,
    both,
    of_class_level,
)
from mtg_utils._card_ir.oracle.oracle_nom import (
    ABILITY_WORD,
    GRANTER,
    one_of,
    say,
    whole,
)
from mtg_utils._card_ir.oracle.oracle_static import Nodes
from mtg_utils._card_ir.oracle.oracle_trigger import event_end, event_of, triggers
from mtg_utils._card_ir.oracle.walk import Place, links, parked

#: The lists of a card its lines stand in, but for the instructions and the triggers.
LISTS = (oracle_static.STATIC, oracle_replacement.REPLACEMENT)
_AS_IT_ENTERS = say("as ~ enters", ",")


def _is_a_choice(body: dict) -> bool:
    return body["effect"]["type"] == "TargetOnly"


def _as_it_enters(_ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "As ~ enters, discard your hand.", "As ~ enters, if it was kicked, mill four
    cards.": what is done as it enters, no trigger (CR 614.1c)."""

    def go(s: str) -> tuple[Nodes, str] | None:
        read = _AS_IT_ENTERS.run(s)
        if read is None:
            return None
        rest = read[1].strip()
        asked = oracle_replacement.IF_KICKED.run(rest)
        kicked, rest = asked or (None, rest)
        does = instructions_of(Place({}, rest.strip(), own=True))
        if does is None or any(map(_is_a_choice, links(does))):
            return None  # what is chosen as it enters phase writes in forms apart
        enters = oracle_replacement.replacing(
            "Moved",
            execute=does,
            valid_card=SELF,
            condition=kicked,
            destination_zone="Battlefield",
        )
        return ((oracle_replacement.REPLACEMENT, enters),), ""

    return comb.Parser(go)


#: How often and when an ability may be activated, behind its instructions.
_ACTIVATE = say(
    "activate only",
    one_of(
        {
            "as a sorcery": {"type": "AsSorcery"},
            "once each turn": {"type": "OnlyOnceEachTurn"},
        }
    ),
).map(lambda read: read[0])


def of_an_ability(words: str) -> dict | None:
    """The activated ability ``words`` are, from its cost to its last limit, as phase
    has one that an object hands out."""
    read = oracle_cost.IN_FRONT.run(words)
    if read is None:
        return None
    cost, limits, spans = read[0], [], doc.sentences(words)
    while spans and (only := whole(_ACTIVATE, words[slice(*spans[-1])])) is not None:
        limits.insert(0, only)
        spans.pop()
    if not spans:
        return None
    said = words[: spans[-1][1]]
    does = instructions_of(Place({"cost": cost}, said, cost=cost, own=True))
    if does is None:
        return None
    ability = {**does, "kind": "Activated", "cost": cost, "description": words}
    if does["effect"]["type"] == "Mana":
        ability["is_mana_ability"] = True  # it has no target (CR 605.1a)
    return {**ability, **({"activation_restrictions": limits} if limits else {})}


def _hands_out(ctx: ParseContext) -> comb.Parser[Nodes]:
    """ "Equipped creature gets +2/+1 and has "<cost>: <instructions>"": its last quote
    ends the line."""

    def go(s: str) -> tuple[Nodes, str] | None:
        read = comb.seq(oracle_static.with_an_ability(ctx), comb.tag(' "')).run(s)
        if read is None or read[1][-1:] != '"':
            return None
        (nodes, _opens), quoted = read
        ability = of_an_ability(quoted[:-1])
        if ability is None:
            return None
        return nodes(ability), ""

    return comb.Parser(go)


#: A line behind its ability word, which has no rules meaning (CR 207.2c).
_LINE = comb.preceded(
    comb.opt(ABILITY_WORD),
    comb.alt(
        *(
            arm(ParseContext())
            for arm in (
                _hands_out,  # in front: "can't attack or block" is a line of its own
                *oracle_static.ARMS,
                *oracle_replacement.ARMS,
                oracle_cost.keyword_line,
                _as_it_enters,
            )
        )
    ),
)


@dataclass(frozen=True)
class Line:
    """A printed line: its number on the face, its ``words`` as phase has them, and the
    nodes phase wrote for it, each with its list."""

    at: int
    words: str
    nodes: list[tuple[str, dict]] = field(repr=False)


def read_line(words: str) -> Nodes | None:
    """The nodes the line ``words`` belongs to, every word of it read, or nothing."""
    return whole(_LINE, words)


#: In front of what a Case has or does once it is solved: a keyword ability, no ability
#: word (CR 702.169a).
_SOLVED = comb.tag("Solved — ")
_IN_FRONT = comb.alt(ABILITY_WORD, _SOLVED)


def _past_its_word(line: str) -> str:
    word = _IN_FRONT.run(line)
    return line if word is None else word[1]


def _of(rec: dict, words: str) -> int | None:
    """The number of the one printed line that says ``words``, all of it: phase leaves
    out the ability word in front of some."""
    printed = str(rec.get("oracle_text") or "")
    spans = doc.lines(printed)
    said = [
        n
        for n, span in enumerate(spans)
        if doc.says_the_line(words, printed[slice(*span)])
        or doc.says_the_line(words, _past_its_word(printed[slice(*span)]))
    ]
    return said[0] if len(said) == 1 else None


def _held(rec: dict) -> Iterator[tuple[str, dict]]:
    for name in LISTS:
        for node in rec.get(name) or ():
            yield name, node


def lines(rec: dict, rules: tuple[WriteOver, ...] | None = None) -> Iterator[Line]:
    """Each line of ``rec`` that has nodes of its own, and holds a word of ``rules``
    where there are any."""
    held: dict[str, list[tuple[str, dict]]] = {}
    for name, node in _held(rec):
        words = node.get("description")
        if isinstance(words, str) and words:
            held.setdefault(words, []).append((name, node))
    for words, nodes in held.items():
        spoken = rules is None or of_words(rules, words)
        if spoken and (at := _of(rec, words)) is not None:
            yield Line(at, words, nodes)


def compared(line: Line, read: Nodes) -> list[Difference]:
    """Where phase's nodes for ``line`` are not what was read: one for one in each list,
    or, where they are not as many, the whole of them."""
    out: list[Difference] = []
    for name in LISTS:
        ours = [node for where, node in read if where == name]
        theirs = [node for where, node in line.nodes if where == name]
        if len(ours) != len(theirs):
            return [Difference({}, (name,), "nodes", ours, theirs)]
        for a, b in zip(ours, theirs, strict=True):
            out += differences(a, b, name)
    return out


def beside_lines(rec: dict, rules: tuple[WriteOver, ...]) -> Iterator[Beside]:
    """Each line of ``rec`` that holds words of ``rules`` and that is read whole, beside
    what phase typed for it."""
    for line in lines(rec, rules):
        read = read_line(line.words)
        if read is not None:
            own = of_words(rules, line.words)
            yield Beside(line.words, own, compared(line, read))


# ── A line phase parked whole ────────────────────────────────────────────────


def _parked_all(body: dict, words: str) -> bool:
    """Whether what phase parked is the whole line, alone or behind a note of phase's
    own: "Static pattern matched but line failed static parser: ~ gets …"."""
    line, held = words.strip(" ."), (parked(body) or "").strip(" .")
    return bool(line) and held[max(len(held) - len(line), 0) :] == line


def _whole_and_unread(rec: dict, body: dict) -> Line | None:
    """The line the ability ``body`` holds, where phase parked all of it and nothing of
    it stands elsewhere: no cost, no second instruction, no node of the line's own."""
    words = body.get("description")
    if not isinstance(words, str) or not _parked_all(body, words):
        return None
    if body.get("cost") or body.get("sub_ability") or body.get("kind") != "Spell":
        return None
    at = _of(rec, words)
    if at is None or any(node.get("description") == words for _n, node in _held(rec)):
        return None
    return Line(at, words, [])


def _put_in(rec: dict, line: Line, name: str, node: dict) -> None:
    """``node`` in the list ``name`` of ``rec``, in front of the first node of a later
    line: phase goes through the lines in their order. A keyword has no words there."""
    if name == "keywords":
        rec.setdefault(name, []).append(node)
        return
    held = rec.setdefault(name, [])
    stands = [_of(rec, str(other.get("description") or "")) for other in held]
    later = (i for i, at in enumerate(stands) if at is not None and at > line.at)
    held.insert(next(later, len(held)), {**node, "description": line.words})


def _called(node: object, name: str) -> object:
    """``node`` with the ``name`` of what hands an ability out in the words it holds."""
    if isinstance(node, dict):
        return {field: _called(held, name) for field, held in node.items()}
    if isinstance(node, list):
        return [_called(held, name) for held in node]
    if not isinstance(node, str):
        return node
    return "".join(name if char == GRANTER else char for char in node)


def _class_level(rec: dict, line: Line) -> int | None:
    """The level of the class level bar in front of ``line``: "{B}: Level 3"."""
    bars = [
        (at, body["effect"].get("level"))
        for body in rec.get("abilities") or ()
        if (body.get("effect") or {}).get("type") == "SetClassLevel"
        and (at := _of(rec, str(body.get("description") or ""))) is not None
        and at < line.at
    ]
    return max(bars)[1] if bars else None


def _from_that_level(read: Nodes, level: int) -> Nodes | None:
    """``read`` from ``level`` of the Class on, asked in front of what the line asks
    itself, as phase has it."""
    if any(name != oracle_static.STATIC for name, _node in read):
        return None
    from_it = of_class_level(level)
    return tuple(
        (name, {**node, "condition": both(from_it, node["condition"])})
        for name, node in read
    )


def _read_as_printed(rec: dict, line: Line) -> Nodes | None:
    """The nodes of ``line``, in whose quotes the card is told apart from the object
    that has the ability there; of a Class, from the level the line stands under."""
    printed = str(rec.get("oracle_text") or "")
    span = doc.lines(printed)[line.at]
    words, name = doc.with_its_granter(line.words, printed[slice(*span)])
    read, level = read_line(words), _class_level(rec, line)
    if read is not None and level is not None:
        read = _from_that_level(read, level)
    if read is None or not name:
        return read
    return tuple(
        (where, {field: _called(held, name) for field, held in node.items()})
        for where, node in read
    )


def type_parked_lines(rec: dict) -> bool:
    """Every line phase parked whole that is read whole, as the static ability or the
    replacement it is: each of its nodes in the list phase would have put it in, and the
    parked ability gone."""
    done = False
    for body in list(rec.get("abilities") or ()):
        line = _whole_and_unread(rec, body)
        read = _read_as_printed(rec, line) if line else None
        if line is None or read is None:
            continue
        for name, node in read:
            _put_in(rec, line, name, node)
        rec["abilities"] = [held for held in rec["abilities"] if held is not body]
        done = True
    return done


#: An ability of the card itself, by the keyword it is (CR 702.6a).
_ITS_EQUIP = comb.tag("~'s equip ability ")


def _said_of_equip(line: dict) -> dict | None:
    """What ``line`` says its card's equip ability costs less by, and when."""
    of = _ITS_EQUIP.run(line["description"])
    return whole(oracle_cost.LESS_FOR_SOME, of[1]) if of else None


def lower_the_equip_cost(rec: dict) -> bool:
    """ "~'s equip ability costs {2} less to activate if it targets a colorless
    creature.": a line about another ability of the card, which phase parked whole. It
    is a part of that ability, as phase has "This ability costs {1} less to activate if
    it targets ..." of the one it stands behind."""
    abilities = rec.get("abilities") or ()
    equips = [a for a in abilities if a.get("ability_tag") == oracle_cost.EQUIP]
    parks = [held for held in abilities if _whole_and_unread(rec, held) is not None]
    told = [(held, less) for held in parks if (less := _said_of_equip(held))]
    if len(equips) != 1 or len(told) != 1 or equips[0].get("cost_reduction"):
        return False
    ((line, less),) = told
    equips[0]["cost_reduction"] = less
    rec["abilities"] = [ability for ability in abilities if ability is not line]
    return True


def lower_its_own_cost(rec: dict) -> bool:
    """ "This ability costs {4}{B} less to activate if you've drawn three or more cards
    this turn." behind an ability's instructions: phase types the generic kind and
    parks one of a color as an instruction. It is the ability's ``cost_reduction``."""
    done = False
    for ability in rec.get("abilities") or ():
        chain = [*links(ability)]
        words = str(ability.get("description") or "")
        for before, body in pairwise(chain):
            told = parked(body)
            if told is None or ability.get("cost_reduction"):
                continue
            if oracle_cost.ITS_OWN_COST.run(told) is None:
                continue
            at = doc.standing_at(told, words)
            less = oracle_cost.less_by_color(ParseContext())
            of = [s for s in doc.sentences(words) if at and s[0] <= at[0] < s[1]]
            read = whole(less, words[slice(*of[0])]) if of else None
            if read:
                ability["cost_reduction"] = read
                before["sub_ability"] = body.get("sub_ability")
                done = True
    return done


def _asks_and_does_nothing(node: dict) -> bool:
    """Whether phase read no more of a line than its "as long as": a static ability of
    the card itself that changes nothing."""
    what = (node.get("mode"), node.get("affected"))
    does = node.get("modifications")
    return what == ("Continuous", SELF) and not does and bool(node.get("condition"))


def leaves_a_static(rec: dict) -> bool:
    return any(map(_asks_and_does_nothing, rec.get("static_abilities") or ()))


def type_the_empty_statics(rec: dict) -> bool:
    """Every such static ability whose line is read whole: what was read in its place,
    where it is one node and it asks what phase had it ask."""
    done = False
    for at, held in enumerate(rec.get("static_abilities") or ()):
        words = held.get("description")
        if not isinstance(words, str) or not _asks_and_does_nothing(held):
            continue
        read = read_line(words)
        if read is None or len(read) != 1 or _of(rec, words) is None:
            continue
        ((where, node),) = read
        if where != oracle_static.STATIC or node["condition"] != held["condition"]:
            continue
        rec["static_abilities"][at] = {**node, "description": words}
        done = True
    return done


# ── A trigger's head ─────────────────────────────────────────────────────────


def _untold(trig: dict) -> bool:
    """Whether phase left the event of ``trig`` as words."""
    return isinstance(trig.get("mode"), dict)


def leaves_an_event(rec: dict) -> bool:
    return any(map(_untold, triggers(rec.get("triggers"))))


def beside_events(rec: dict, rules: tuple[WriteOver, ...]) -> Iterator[Beside]:
    """Each event of ``rec`` that holds words of a rule for a trigger's own field and
    that is read whole, beside the fields phase has for it."""
    of_heads = tuple(rule for rule in rules if rule.node == TRIGGER)
    for trig in triggers(rec.get("triggers")) if of_heads else ():
        words = str(trig.get("description") or "")
        event = words[: event_end(words, (0, len(words)))]
        own, said = of_words(of_heads, event), event_of(words)
        if own and said is not None and not _untold(trig):
            yield Beside(event, own, differences(said, trig, TRIGGER))


def _as_of_the_event(diff: Difference) -> bool:
    """Phase's word for the object of the event and for one chosen before say the same
    where nothing was chosen (phase: ``targeting.rs``, on an untargeted one)."""
    return diff.said == TRIGGERING and diff.typed == PARENT


#: What phase writes beside an event left as words, but for none: any kind of damage.
_AT_REST = {"damage_kind": "Any"}


def _filled_otherwise(trig: dict, said: dict) -> bool:
    """Whether phase filled a field the event ``said`` would write, and with something
    else: one of the two is wrong, and nothing tells which."""
    return any(
        trig.get(name) not in (None, _AT_REST.get(name))
        and differences({name: value}, trig, TRIGGER)
        for name, value in said.items()
        if name != "mode"
    )


def _type_the_whole(trig: dict, said: dict) -> bool:
    """A trigger of which phase has the words alone, its instructions among them."""
    words = str(trig.get("description") or "")
    here = Place({}, words, {**trig, **said}, behind=False, own=True)
    body = instructions_of(here)
    if body is not None:
        trig.update(said, execute=body)
    return body is not None


def type_the_events(rec: dict) -> bool:
    """The event of each trigger phase left without one, where its words are read whole,
    phase filled none of its fields otherwise, and phase's body is what the words behind
    it say of that event. The body stays."""
    done = False
    for trig in filter(_untold, triggers(rec.get("triggers"))):
        words, body = str(trig.get("description") or ""), trig.get("execute")
        said = event_of(words)
        if said is None or trig.get("condition") or _filled_otherwise(trig, said):
            continue
        if not isinstance(body, dict):
            done = _type_the_whole(trig, said) or done
            continue
        whole = {**trig, **said}
        differ = all_said(Place(body, words, whole, behind=False, own=True))
        if differ is None or not all(map(_as_of_the_event, differ)):
            continue
        trig.update(said)
        done = True
    return done


# ── What a Case has once it is solved ────────────────────────────────────────


def _once_solved(name: str, node: dict) -> dict | None:
    """The condition of ``node``, in the list ``name``, once the Case has to be solved
    for it (CR 702.169b, 702.169c); ``None`` where phase has no place for the two."""
    asked = node.get("condition")
    if name != oracle_replacement.REPLACEMENT:
        return both(IS_SOLVED, asked)
    return ONLY_IF_SOLVED if asked is None else None


def _solved_lines(rec: dict) -> dict[int, str]:
    """The printed lines behind "Solved — ", by their number."""
    printed = str(rec.get("oracle_text") or "")
    said = ((n, printed[slice(*span)]) for n, span in enumerate(doc.lines(printed)))
    return {n: line for n, line in said if _SOLVED.run(line) is not None}


def leaves_a_case(rec: dict) -> bool:
    return bool(_solved_lines(rec))


def _is_a_static(body: dict) -> bool:
    """Whether the ability ``body`` is a static one phase read as an instruction and
    gave no words: it costs nothing, waits for nothing and goes on to nothing."""
    effect = body["effect"]
    alone = ("cost", "sub_ability", "condition", "description")
    if effect["type"] != "GenericEffect" or any(map(body.get, alone)):
        return False
    of_itself = [node.get("affected") == SELF for node in effect["static_abilities"]]
    return bool(of_itself) and all(of_itself) and effect.get("duration") == "Permanent"


def _give_the_statics_back(rec: dict, solved: dict[int, str]) -> bool:
    """ "Solved — ~ is a 4/4 Gorgon creature with ...": what the Case is from then on
    (CR 702.169b). Phase has the line's own nodes, inside an instruction."""
    held = [node for name in (*LISTS, "triggers") for node in rec.get(name) or ()]
    told = {
        _of(rec, str(n.get("description") or "")) for n in (*held, *rec["abilities"])
    }
    without = [body for body in rec["abilities"] if _is_a_static(body)]
    left = [n for n in solved if n not in told]
    if len(left) != 1 or len(without) != 1:
        return False
    line = Line(left[0], solved[left[0]], [])
    for node in without[0]["effect"]["static_abilities"]:
        _put_in(rec, line, oracle_static.STATIC, node)
    rec["abilities"] = [body for body in rec["abilities"] if body is not without[0]]
    return True


def gate_the_solved(rec: dict) -> bool:
    """ "Solved — <a static or a triggered ability>": each node of that line is there,
    or triggers, only while the Case is solved. Phase gates an activated one itself (CR
    702.169d) and lets go of the word in front of the others."""
    solved = _solved_lines(rec)
    done = bool(solved) and _give_the_statics_back(rec, solved)
    for name in (*LISTS, "triggers") if solved else ():
        for node in rec.get(name) or ():
            words = str(node.get("description") or "")
            if not words or _of(rec, words) not in solved:
                continue
            asked = _once_solved(name, node)
            if asked is not None:
                node["condition"] = asked
                done = True
    return done
