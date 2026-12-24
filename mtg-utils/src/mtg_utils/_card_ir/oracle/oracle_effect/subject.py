"""An object and what it gets or gains (phase: ``oracle_effect/subject.rs``)."""

from __future__ import annotations

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import PARENT, ParseContext
from mtg_utils._card_ir.oracle.oracle_effect.body import Arm, Body, on
from mtg_utils._card_ir.oracle.oracle_nom import (
    DURATION,
    KEYWORDS,
    fixed,
    lit,
    map_opt,
    say,
)
from mtg_utils._card_ir.oracle.oracle_target import (
    Thing,
    bare_group,
    group,
    one_thing,
)

_SIGN = comb.alt(comb.value(1, comb.tag("+")), comb.value(-1, comb.tag("-")))


def _digits(s: str) -> tuple[int, str] | None:
    """A number in figures, up to two of them."""
    end = next((i for i, c in enumerate(s) if not c.isdigit()), len(s))
    return (int(s[:end]), s[end:]) if 0 < end < 3 else None


_SIDE = comb.seq(_SIGN, comb.Parser(_digits)).map(lambda read: read[0] * read[1])
#: "+2/+1", "-1/-1": a change of size (phase ``parse_pt_modifier``).
SIZE_CHANGE = comb.seq(_SIDE, comb.tag("/"), _SIDE).map(lambda r: (r[0], r[2]))

_GETS = comb.alt(lit("gets"), lit("get"))
_GAINS = comb.alt(lit("gains"), lit("gain"))


def _changed(size: tuple[int, int] | None, keywords: list[str]) -> list[dict]:
    power, toughness = size or (0, 0)
    sized = [
        {"type": "AddPower", "value": power},
        {"type": "AddToughness", "value": toughness},
    ]
    held = [{"type": "AddKeyword", "keyword": k} for k in keywords]
    return [*(sized if size else []), *held]


def _boost(read: list) -> Body | None:
    thing, (size, keywords), duration = read
    if thing.said == "target" and not thing.one:
        return None  # "two target creatures each get": the word "each" is not read
    if not keywords:
        kind = "Pump" if thing.said != "group" and not thing.bearer else "PumpAll"
        power, toughness = (fixed(n) for n in size)
        held = {"power": power, "toughness": toughness, "target": thing.node}
        return on(thing, {"type": kind, **held}, duration=duration)
    aimed = thing.said == "target" or thing.node == PARENT
    static = {
        "mode": "Continuous",
        "affected": PARENT if aimed else thing.node,
        "modifications": _changed(size, keywords),
        "condition": None,
        "affected_zone": None,
        "effect_zone": None,
        "active_zones": [],
        "characteristic_defining": False,
        "description": None,
    }
    effect = {
        "type": "GenericEffect",
        "static_abilities": [static],
        "duration": duration,
        "target": thing.node if aimed else None,
    }
    return on(thing, effect, duration=duration)


def gets_or_gains(ctx: ParseContext) -> comb.Parser[Body]:
    """ "<object> gets +N/+N [and gains <keywords>] until end of turn"."""
    both = say(_GETS, SIZE_CHANGE, "and", _GAINS, KEYWORDS).map(lambda r: (r[1], r[3]))
    size = say(_GETS, SIZE_CHANGE).map(lambda r: (r[1], []))
    keywords = say(_GAINS, KEYWORDS).map(lambda r: (None, r[1]))
    what = comb.alt(both, size, keywords)
    who: comb.Parser[Thing] = comb.alt(one_thing(ctx), group(ctx), bare_group(ctx))
    return map_opt(say(who, what, DURATION), _boost)


ARMS: tuple[Arm, ...] = (gets_or_gains,)
