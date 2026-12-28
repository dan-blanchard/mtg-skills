"""The words of a cost, in front of its colon or behind "by" (phase:
``oracle_cost.rs``).

A cost of which phase typed one part and left another as words is read whole, from the
ability's first word to its colon, or it stays: the parts phase typed must be in what
was read, with nothing said against them."""

from __future__ import annotations

from collections.abc import Iterator

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import GRANTING, SELF, ParseContext
from mtg_utils._card_ir.oracle.oracle_effect.imperative import MANA_COST
from mtg_utils._card_ir.oracle.oracle_nom import (
    GENERIC_MANA,
    GRANTER,
    NUMBER,
    fixed,
    one_of,
    say,
    separated,
)
from mtg_utils._card_ir.oracle.oracle_target import Filter, one_of_a_kind, so_many

_YARD = "Graveyard"


# ── Cards of your graveyard ──────────────────────────────────────────────────


def _capital(s: str) -> tuple[str, str] | None:
    """A word of a name that opens with a capital."""
    read = comb.word().run(s)
    return read if read and not s[:1].isspace() and read[0][:1].isupper() else None


#: A card's name, whose small words stand between two with a capital.
_NAME = separated(
    comb.Parser(_capital),
    *(f" {small} " for small in ("of the", "of", "the", "and the", "and", "to", "in")),
    " ",
)


def _named(read: list) -> dict:
    """Phase has a name in small letters."""
    ((words, joints),) = read
    rest = zip(joints, words[1:], strict=True)
    said = words[0] + "".join(joint + word for joint, word in rest)
    return {"type": "Named", "name": said.lower()}


_NAMED = say("named", _NAME).map(_named)


def _paid(kind: str, /, **held: object) -> dict:
    """A part of a cost: phase's ``AbilityCost``."""
    return {"type": kind, **held}


def _exiles(count: int, whom: dict) -> dict:
    return _paid("Exile", count=count, zone=_YARD, filter=whom)


def _others(s: str) -> tuple[dict, str] | None:
    """ "two other cards", "two other cards named ...": of your graveyard, and the card
    itself not among them."""
    read = say(NUMBER, "other cards", comb.opt(_NAMED)).run(s)
    if read is None:
        return None
    (many, named), rest = read
    there = ({"type": "Another"}, {"type": "InZone", "zone": _YARD})
    whom = Filter(("Card",), "You", (*there, *([named] if named else ())))
    return _exiles(many, whom.node()), rest


#: "this card and two other cards": every one of a list is in the zone said behind it.
_CARDS = separated(
    comb.alt(one_of({"this card": _exiles(1, SELF)}), comb.Parser(_others)), " and "
).map(lambda read: read[0])
_COST = comb.seq(say("Exile", _CARDS, "from your graveyard"), comb.tag(": ")).map(
    lambda read: read[0][0]
)


# ── The whole cost of an ability handed out ──────────────────────────────────

#: What it takes of the object that has the ability, or of what handed it out.
_WHOSE = one_of({"~": SELF, GRANTER: GRANTING})
_PART = comb.alt(
    MANA_COST,
    comb.value(_paid("Tap"), comb.tag("{T}")),
    say("sacrifice", _WHOSE).map(lambda r: _paid("Sacrifice", target=r[0], count=1)),
    # the object that has it is what the Equipment is on: phase's "unattach from"
    say("unattach", GRANTER).map(
        lambda _read: _paid("UnattachFrom", filter=GRANTING, count=1)
    ),
)


def _all_of(read: tuple[list[dict], list[str]]) -> dict:
    parts, _commas = read
    return parts[0] if len(parts) == 1 else _paid("Composite", costs=parts)


#: "{1}, {T}, Unattach <what handed it out>: ".
IN_FRONT = comb.seq(separated(_PART, ", ").map(_all_of), comb.tag(": ")).map(
    lambda read: read[0]
)


# ── Another cost than the mana ───────────────────────────────────────────────

_BESIDE_THE_MANA = comb.alt(
    say("sacrificing", so_many(ParseContext())).map(
        lambda read: _paid("Sacrifice", target=read[0][1].node, count=read[0][0])
    ),
    say("exiling", comb.Parser(_others), "from your graveyard").map(
        lambda read: read[0]
    ),
)


def by_paying(s: str) -> tuple[dict, str] | None:
    """ "by paying {2}{W}", "by paying {B}{B} and sacrificing two creatures"."""
    mana = say("by paying", MANA_COST).run(s)
    if mana is None:
        return None
    beside = comb.preceded(comb.tag(" and "), _BESIDE_THE_MANA).run(mana[1])
    if beside is None:
        return mana[0][0], mana[1]
    return _paid("Composite", costs=[mana[0][0], beside[0]]), beside[1]


# ── An ability that costs less for some targets ──────────────────────────────

#: The tag of an equip ability (CR 702.6a).
EQUIP = {"type": "Equip"}


def _less(read: list) -> dict:
    mana, thing = read
    asks = {"type": "SpellTargetsFilter", "filter": thing.node}
    return {"amount_per": mana, "count": fixed(1), "condition": asks}


#: "costs {2} less to activate if it targets a colorless creature".
LESS_FOR_SOME = say(
    "costs",
    GENERIC_MANA,
    "less to activate",
    "if it targets",
    one_of_a_kind(ParseContext()),
).map(_less)


# ── A cost phase left a part of as words ─────────────────────────────────────


def _left_as_words(rec: dict) -> Iterator[dict]:
    """The abilities of ``rec`` with a part of their cost left as words."""
    for ability in rec.get("abilities") or ():
        parts = (ability.get("cost") or {}).get("costs") or ()
        if any(part.get("type") == "Unimplemented" for part in parts):
            yield ability


def leaves_a_cost(rec: dict) -> bool:
    return any(True for _ability in _left_as_words(rec))


def _holds(typed: dict, read: list[dict]) -> bool:
    """Whether the part ``typed`` is one of those ``read``, but for what it says none
    of."""
    said = {field: held for field, held in typed.items() if held is not None}
    return any({**part, **said} == part for part in read)


def type_the_costs(rec: dict) -> bool:
    """Each cost phase left a part of as words that is read whole."""
    done = False
    for ability in _left_as_words(rec):
        cost, read = ability["cost"], _COST.run(str(ability.get("description") or ""))
        typed = [part for part in cost["costs"] if part.get("type") != "Unimplemented"]
        if read is None or cost.get("type") != "Composite":
            continue
        if all(_holds(part, read[0]) for part in typed):
            ability["cost"] = {**cost, "costs": read[0]}
            done = True
    return done
