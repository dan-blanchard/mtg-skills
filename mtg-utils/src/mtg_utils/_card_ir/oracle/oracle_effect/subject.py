"""An object and what it gets or gains (phase: ``oracle_effect/subject.rs``)."""

from __future__ import annotations

from dataclasses import replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle import doc
from mtg_utils._card_ir.oracle.context import PARENT, SELF, UNTOLD, ParseContext
from mtg_utils._card_ir.oracle.oracle_effect.body import (
    AT_REST,
    CONTROLLER,
    Arm,
    Body,
    on,
)
from mtg_utils._card_ir.oracle.oracle_nom import (
    ALL_OF,
    ARTICLE,
    COLOR,
    DURATION,
    HAS,
    KEYWORD,
    KEYWORDS,
    PERMANENT_TYPES,
    SUBTYPE,
    X,
    fixed,
    lit,
    map_opt,
    one_of,
    only_behind,
    say,
    separated,
)
from mtg_utils._card_ir.oracle.oracle_target import (
    Thing,
    bare_group,
    filters,
    group,
    joined,
    one_thing,
)

_SIGN = comb.alt(comb.value(1, comb.tag("+")), comb.value(-1, comb.tag("-")))


def _digits(s: str) -> tuple[int, str] | None:
    """A number in figures, up to two of them."""
    end = next((i for i, c in enumerate(s) if not c.isdigit()), len(s))
    return (int(s[:end]), s[end:]) if 0 < end < 3 else None


_SIDE = comb.alt(
    comb.seq(_SIGN, comb.Parser(_digits)).map(lambda read: read[0] * read[1]),
    comb.value(X, comb.tag("+X")),
    comb.value({"type": "Multiply", "factor": -1, "inner": X}, comb.tag("-X")),
)
#: "+2/+1", "-1/-1": a change of size (phase ``parse_pt_modifier``).
SIZE_CHANGE = comb.seq(_SIDE, comb.tag("/"), _SIDE).map(lambda r: (r[0], r[2]))

GETS = comb.alt(lit("gets"), lit("get"))
_GAINS = comb.alt(lit("gains"), lit("gain"))


def _by(kind: str, side: int | dict) -> list[dict]:
    """A side of a change of size; one of an amount is never below 0 (CR 107.1b), and
    phase leaves out the one that stays as it is beside it."""
    if isinstance(side, dict):
        return [{"type": f"AddDynamic{kind}", "value": _counted(side)}]
    return [{"type": f"Add{kind}", "value": side}]


def _counted(amount: dict) -> dict:
    """An amount that is never below 0; of a loss, the amount that is lost."""
    if amount["type"] == "Multiply":
        return {**amount, "inner": _counted(amount["inner"])}
    return {"type": "ClampMin", "inner": amount, "minimum": 0}


def changed(size: tuple | None, keywords: list[str]) -> list[dict]:
    power, toughness = size or (0, 0)
    sized = [*_by("Power", power), *_by("Toughness", toughness)]
    if isinstance(power, dict) or isinstance(toughness, dict):
        sized = [change for change in sized if change["value"] != 0]
    held = [{"type": "AddKeyword", "keyword": k} for k in keywords]
    return [*(sized if size else []), *held]


def changes_of(effect: dict) -> list[dict]:
    """What an effect for a while changes, as the one static ability of it says that:
    nothing where it has another number of them, or its size is counted."""
    if effect["type"] in ("Pump", "PumpAll"):
        size = tuple(effect[side].get("value") for side in ("power", "toughness"))
        return changed(size, []) if all(isinstance(n, int) for n in size) else []
    statics = effect.get("static_abilities") or ()
    return statics[0]["modifications"] if len(statics) == 1 else []


def _side(side: int | dict) -> dict:
    """A side as a pump of one size alone holds it."""
    if isinstance(side, dict):
        return {"type": "Quantity", "value": _counted(side)}
    return fixed(side)


def static(
    mode: str | dict, affected: dict, changes: list[dict], says: str | None
) -> dict:
    """Phase's record of a static ability of no condition."""
    return {
        "mode": mode,
        "affected": affected,
        "modifications": changes,
        "condition": None,
        "affected_zone": None,
        "effect_zone": None,
        "active_zones": [],
        "characteristic_defining": False,
        "description": says,
    }


def _lasting(thing: Thing, changes: list[dict], duration: str) -> Body:
    """``changes`` to ``thing`` for a while, as phase holds them in one static."""
    aimed = thing.said == "target" or thing.node == PARENT
    whom = PARENT if aimed else thing.node
    effect = {
        "type": "GenericEffect",
        "static_abilities": [static("Continuous", whom, changes, None)],
        "duration": duration,
        "target": thing.node if aimed else None,
    }
    return on(thing, effect, duration=duration)


def _boost(thing: Thing, size: tuple | None, keywords: list, lasts: str) -> Body:
    if keywords or size is None:
        return _lasting(thing, changed(size, keywords), lasts)
    kind = "Pump" if thing.said != "group" and not thing.bearer else "PumpAll"
    power, toughness = (_side(n) for n in size)
    held = {"power": power, "toughness": toughness, "target": thing.node}
    return on(thing, {"type": kind, **held}, duration=lasts)


def _whom(ctx: ParseContext) -> comb.Parser[Thing]:
    who = comb.alt(one_thing(ctx), group(ctx), bare_group(ctx))
    # "two target creatures each get": the word "each" is not read
    return map_opt(who, lambda t: None if t.said == "target" and not t.one else t)


def _for_a_while(who: comb.Parser[Thing], what: comb.Parser) -> comb.Parser[Body]:
    """``<whom> <what> <how long>``, how long behind or in front."""
    behind = say(who, what, DURATION).map(lambda r: r[1](r[0], r[2]))
    front = say(DURATION, ",", who, what).map(lambda r: r[2](r[1], r[0]))
    return comb.alt(behind, front)


_SIZE = say(GETS, SIZE_CHANGE).map(lambda r: (r[1], []))
_KEYWORDS = say(_GAINS, KEYWORDS).map(lambda r: (None, r[1]))
_CHANGE = comb.alt(
    say(GETS, SIZE_CHANGE, "and", _GAINS, KEYWORDS).map(lambda r: (r[1], r[3])),
    say(_GAINS, KEYWORDS, "and", GETS, SIZE_CHANGE).map(lambda r: (r[3], r[1])),
    _SIZE,
    _KEYWORDS,
)


def gets_or_gains(ctx: ParseContext) -> comb.Parser[Body]:
    """ "<object> gets +N/+N [and gains <keywords>] until end of turn", and the two
    verbs of the one subject the other way round."""
    what = _CHANGE.map(
        lambda changed: lambda thing, lasts: _boost(thing, *changed, lasts)
    )
    return _for_a_while(_whom(ctx), what)


# ── Two objects that get the same ────────────────────────────────────────────

_BOTH = comb.alt(lit("both"), lit("each"))
#: "gain your choice of first strike or lifelink": the keywords to choose from.
_CHOICE = say(_GAINS, "your choice of", separated(KEYWORD, ", or ", ", ", " or ")).map(
    lambda read: read[1][0]
)


def _may_hold(thing: Thing, *, another: bool = False) -> bool:
    """Whether ``thing`` is a group that may hold the object named beside it; with
    ``another``, one that says "other" does not."""
    others = (prop["type"] == "Another" for prop in thing.node.get("properties") or ())
    return thing.said == "group" and not (another and any(others))


def _both(ctx: ParseContext) -> comb.Parser[tuple[Thing, Thing]]:
    """ "~ and up to one other target creature you control". Of "~ and creatures you
    control" the card would be told twice, and each gets it once: not read."""

    def pair(s: str) -> tuple[tuple[Thing, Thing], str] | None:
        first = say(_whom(ctx), "and").run(s)
        if first is None or _may_hold(first[0][0]):
            return None
        ((one,), rest) = first
        second = _whom(ctx.after(one.named())).run(rest[1:])
        if second is None or _may_hold(second[0], another=True):
            return None
        return (one, second[0]), second[1]

    return comb.Parser(pair)


def _chosen(ctx: ParseContext, things: tuple, keywords: list, lasts: str) -> Body:
    """One choice for all of ``things`` (CR 608.2d), the target among them picked in
    front of it: a branch a keyword, and in it an instruction a thing."""
    aimed = [thing for thing in things if thing.said == "target"]
    branches = []
    for keyword in keywords:
        branch: dict | None = None
        for thing in reversed(things):
            gains = _lasting(thing, changed(None, [keyword]), lasts)
            effect = {**gains.effect, "target": None}
            held = {"effect": effect, "sub_ability": branch, "duration": lasts}
            branch = {**AT_REST, **held}
        branches.append(branch)
    effect = {"type": "ChooseOneOf", "chooser": CONTROLLER, "branches": branches}
    choice = Body(effect, acted_on=UNTOLD)
    if not aimed:
        return replace(choice, duration=lasts)
    picked = on(aimed[0], {"type": "TargetOnly", "target": aimed[0].node})
    return replace(picked, duration=lasts, declares=ctx.at, also=choice)


def both_for_a_while(ctx: ParseContext) -> comb.Parser[Body]:
    """ "~ and another target creature each get +1/+0 until end of turn", "~ and up to
    one other target creature you control both gain your choice of first strike or
    lifelink until end of turn"."""

    def alike(read: list) -> Body | None:
        (one, other), _each, change, lasts = read
        if isinstance(change, tuple):
            first, second = (_boost(thing, *change, lasts) for thing in (one, other))
            return replace(first, also=second, acted_on=UNTOLD)
        two_targets = one.said == other.said == "target"
        return None if two_targets else _chosen(ctx, (one, other), change, lasts)

    what = comb.alt(_CHANGE, _CHOICE)
    return map_opt(say(_both(ctx), _BOTH, what, DURATION), alike)


# ── A base size ──────────────────────────────────────────────────────────────

_BASE = comb.alt(
    comb.value((X, X), lit("X/X")),
    comb.seq(comb.Parser(_digits), comb.tag("/"), comb.Parser(_digits)).map(
        lambda read: (read[0], read[2])
    ),
)


def _set_to(kind: str, side: int | dict) -> dict:
    dynamic = "Dynamic" if isinstance(side, dict) else ""
    return {"type": f"Set{kind}{dynamic}", "value": side}


def has_base_size(ctx: ParseContext) -> comb.Parser[Body]:
    """ "<object> has base power and toughness X/X until end of turn"."""
    what = say(HAS, "base power and toughness", _BASE).map(
        lambda read: (
            lambda thing, lasts: replace(
                _lasting(
                    thing,
                    [_set_to("Power", read[1][0]), _set_to("Toughness", read[1][1])],
                    lasts,
                ),
                onset="WithEntry",
            )
        )
    )
    return _for_a_while(_whom(ctx), what)


#: The two before the one, which would leave the second without its "until end of turn".
def is_of_one_type(ctx: ParseContext) -> comb.Parser[Body]:
    """ "It's an enchantment.", "They're an artifact.": of the card that died as a
    creature and was just returned, which is that and no creature from the moment it is
    there."""
    if not ctx.back or ctx.was is None:
        return comb.alt()
    itself = lit("they're") if ctx.they_are else lit("it's")

    def body(read: list) -> Body | None:
        _itself, _an, kind = read
        if kind == ctx.was:
            return None
        effect = {"type": "Animate", "types": [kind], "remove_types": [ctx.was]}
        nobody = {"power": None, "toughness": None, "target": {"type": "None"}}
        return Body({**effect, **nobody}, duration="Permanent", onset="WithEntry")

    return map_opt(say(comb.value(None, itself), ARTICLE, _TYPE), body)


_ALL_KINDS = lit("all creature types")
_SIZES = comb.seq(comb.Parser(_digits), comb.tag("/"), comb.Parser(_digits))
_COLORED = separated(COLOR, *ALL_OF).map(lambda read: read[0])
#: "With flying and infect", "with vigilance and all creature types".
_KEEPS = comb.preceded(
    comb.tag("with "),
    comb.alt(
        say(KEYWORDS, comb.opt(comb.preceded(lit("and "), _ALL_KINDS))),
        comb.value([[], True], _ALL_KINDS),
    ),
)


_BECOMES = say(
    comb.value(None, lit("~ becomes")),
    ARTICLE,
    _SIZES,
    comb.opt(_COLORED),
    comb.opt(say(SUBTYPE, comb.opt(SUBTYPE)).map(lambda read: [n for n in read if n])),
    comb.opt(lit("artifact")),
    comb.preceded(lit("creature"), comb.opt(comb.preceded(comb.tag(" "), _KEEPS))),
    DURATION,
)
_AND_STILL = comb.preceded(comb.tag(". "), doc.STILL_A_LAND)


def becomes_a_creature(_ctx: ParseContext) -> comb.Parser[Body]:
    """ "~ becomes a 2/1 blue Faerie creature with flying until end of turn. It's still
    a land.": its own size, colors and creature types, and the land beside them."""

    def body(read: list) -> Body | None:
        _it, _a, size, colors, names, artifact, held, lasts, _land = read
        keywords, every = held or ([], None)
        if bool(names) == bool(every):
            return None
        kinds = [*(["Artifact"] if artifact else []), "Creature"]
        cleared = {"type": "RemoveAllSubtypes", "set": "Creature"}
        named = [{"type": "AddSubtype", "subtype": name} for name in names or ()]
        changes = [
            {"type": "SetPower", "value": size[0]},
            {"type": "SetToughness", "value": size[2]},
            *([{"type": "SetColor", "colors": colors}] if colors else []),
            *({"type": "AddKeyword", "keyword": keyword} for keyword in keywords),
            *({"type": "AddType", "core_type": kind} for kind in kinds),
            *([cleared, *named] if named else [{"type": "AddAllCreatureTypes"}]),
            {"type": "AddType", "core_type": "Land"},
        ]
        return _lasting(Thing(SELF, "named"), changes, lasts)

    def go(s: str) -> tuple[Body, str] | None:
        becomes = _BECOMES.run(s)
        and_still = becomes and _AND_STILL.run(becomes[1])
        if becomes is None or and_still is None:
            return None
        made = body([*becomes[0], and_still[0]])
        return None if made is None else (made, and_still[1])

    return comb.Parser(go)


_BUT_BY = comb.value(None, say("can't be blocked", "this turn", "except by"))


def blocked_by_some_alone(ctx: ParseContext) -> comb.Parser[Body]:
    """ "~ can't be blocked this turn except by creatures with haste"."""

    def body(read: tuple[list, tuple]) -> Body | None:
        (thing, _cannot), (kinds, joints) = read
        if " and " in joints or any(kind.controller for kind in kinds):
            return None
        mode = {"CantBeBlockedExceptBy": {"kind": {"Quality": joined(kinds)}}}
        made = _lasting(thing, [{"type": "AddStaticMode", "mode": mode}], _THIS_TURN)
        (one,) = made.effect["static_abilities"]
        return replace(
            made, effect={**made.effect, "static_abilities": [{**one, "mode": mode}]}
        )

    who = comb.alt(one_thing(ctx), bare_group(ctx))
    return map_opt(only_behind(say(who, _BUT_BY), lambda: filters(ctx)), body)


_THIS_TURN = "UntilEndOfTurn"
_TYPE = one_of({kind.lower(): kind for kind in PERMANENT_TYPES})

ARMS: tuple[Arm, ...] = (
    is_of_one_type,
    becomes_a_creature,
    both_for_a_while,
    gets_or_gains,
    has_base_size,
    blocked_by_some_alone,
)
