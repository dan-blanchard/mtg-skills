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

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle import doc, oracle_replacement, oracle_static
from mtg_utils._card_ir.oracle.assembly import (
    TRIGGER,
    Beside,
    Difference,
    WriteOver,
    all_said,
    differences,
    of_words,
)
from mtg_utils._card_ir.oracle.context import PARENT, TRIGGERING, ParseContext
from mtg_utils._card_ir.oracle.oracle_nom import ABILITY_WORD, whole
from mtg_utils._card_ir.oracle.oracle_static import Nodes
from mtg_utils._card_ir.oracle.oracle_trigger import event_end, event_of, triggers
from mtg_utils._card_ir.oracle.walk import Place, parked

#: The lists of a card its lines stand in, but for the instructions and the triggers.
LISTS = (oracle_static.STATIC, oracle_replacement.REPLACEMENT)
#: A line behind its ability word, which has no rules meaning (CR 207.2c).
_LINE = comb.preceded(
    comb.opt(ABILITY_WORD),
    comb.alt(
        *(
            arm(ParseContext())
            for arm in (*oracle_static.ARMS, *oracle_replacement.ARMS)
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


def _of(rec: dict, words: str) -> int | None:
    """The number of the one printed line that says ``words``, all of it."""
    printed = str(rec.get("oracle_text") or "")
    spans = doc.lines(printed)
    said = [
        n
        for n, span in enumerate(spans)
        if doc.says_the_line(words, printed[slice(*span)])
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
    line: phase goes through the lines in their order."""
    held = rec.setdefault(name, [])
    stands = [_of(rec, str(other.get("description") or "")) for other in held]
    later = (i for i, at in enumerate(stands) if at is not None and at > line.at)
    held.insert(next(later, len(held)), {**node, "description": line.words})


def type_parked_lines(rec: dict) -> bool:
    """Every line phase parked whole that is read whole, as the static ability or the
    replacement it is: each of its nodes in the list phase would have put it in, and the
    parked ability gone."""
    done = False
    for body in list(rec.get("abilities") or ()):
        line = _whole_and_unread(rec, body)
        read = read_line(line.words) if line else None
        if line is None or read is None:
            continue
        for name, node in read:
            _put_in(rec, line, name, node)
        rec["abilities"] = [held for held in rec["abilities"] if held is not body]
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


def type_the_events(rec: dict) -> bool:
    """The event of each trigger phase left without one, where its words are read whole,
    phase filled none of its fields otherwise, and phase's body is what the words behind
    it say of that event. The body stays."""
    done = False
    for trig in filter(_untold, triggers(rec.get("triggers"))):
        words, body = str(trig.get("description") or ""), trig.get("execute")
        said = event_of(words)
        if said is None or trig.get("condition") or not isinstance(body, dict):
            continue
        if _filled_otherwise(trig, said):
            continue
        whole = {**trig, **said}
        differ = all_said(Place(body, words, whole, behind=False, own=True))
        if differ is None or not all(map(_as_of_the_event, differ)):
            continue
        trig.update(said)
        done = True
    return done
