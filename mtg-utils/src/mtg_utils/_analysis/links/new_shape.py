"""A card that is another creature for good once something has happened (the second
round's leftovers, rows R2B.G2.o3 and R2B.G9.o3 of ``data/quick_pass.json``; QUICK
PASS). (One that enters as its controller's choice of bodies IS that body:
``own_sizes.chosen``.) Read by the tree's typed shape alone, on the card's own BODY
(``animated.presence`` calls this module): a base size set for good is no raise of the
printed one (CR 613.4b), so the boost family leaves it.

A STEP is one ability, trigger or static that sets the card's base power and toughness
(or its keywords) with no end. Its share by own turn:

- PAID: an activated ability, by the uses of its own line where they are counted
  (``back_face.times_paid``), else on the paid curve of cards turned over
  (``back_face.turned``) at ALL the mana it takes: a step that asks "if this is a
  Detective" also asks the mana of the step that makes it one. A price nobody counts
  (evidence) weighs the condition value once.
- NO SPELL: "at your end step, if you haven't cast a spell from your hand this turn":
  from the turn after the cast's own, each turn's counted chance of no spell.
- SOLVED: a Case's solved ability; each end step the row's ladder step.
- HOST DEAD: "when equipped creature dies": the share of first bearers that have left
  while the Equipment stands, the bonus it then no longer gives not charged.

A creature gains what its new rents bring over its old ones; a card that was no
creature is one more creature from the turn it became one (``back_face.from_then_on``'s
way). This module holds no number but 0 and 1.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import holds
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.boosts import solves
from mtg_utils._analysis.links.cost_impact import casts_on
from mtg_utils._analysis.links.creature_body import (
    CreatureBody,
    _front_tree,
    card_body,
)
from mtg_utils._analysis.links.impact import printed_value, stays_as
from mtg_utils._analysis.links.mana_impact import tapped_price_on
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    list_field,
    normalised_keyword_name,
    since_your_last_turn,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

PAID = "paid"
NO_SPELL = "no spell cast"
SOLVED = "solved"
HOST_DEAD = "its bearer died"
#: The rows, by a step's kind.
ROWS = {
    PAID: "R2B.G9.o3",
    NO_SPELL: "R2B.G2.o3",
    SOLVED: "R2B.G2.o3",
    HOST_DEAD: "R2B.G2.o3",
}
_SET = {"SetPower": "power", "SetToughness": "toughness"}
#: Modifications a body has no figure for, whose own effect is a name or a type.
_NAMES = frozenset(
    {
        "AddType",
        "AddSubtype",
        "AddSupertype",
        "RemoveAllSubtypes",
        "SetTextName",
        "SetColor",
    }
)
_MANA = "Mana"
_EVIDENCE = "CollectEvidence"


@dataclass(frozen=True)
class Step:
    """One change of the card's body: its ``kind`` (how its share grows), the ``mana``
    all of it takes, the ``prices`` nobody counts, the ``unit`` that says it and the
    ``mods`` it makes."""

    kind: str
    unit: int
    mods: tuple[object, ...]
    mana: int = 0
    prices: int = 0


def _mods(node: object) -> list[object]:
    """The modifications of the card itself that ``node`` (a static or an effect)
    makes, with no end."""
    statics = list_field(node, "static_abilities") or (
        [node] if list_field(node, "modifications") else []
    )
    return [
        mod
        for one in statics
        if tag_of(getattr(one, "affected", None)) == "SelfRef"
        for mod in list_field(one, "modifications")
    ]


def _shapes(mods: list[object]) -> bool:
    """Whether they set the card's base power and toughness."""
    return set(_SET) <= {str(tag_of(mod)) for mod in mods}


def _lasting(unit: AbilityUnit) -> list[object]:
    """What a trigger's or an ability's own effects make of the card for good."""
    root = getattr(unit.node, "execute", None) or unit.node
    if getattr(root, "duration", None) != "Permanent":
        return []
    return [
        mod
        for c in unit.effects
        if tag_of(c.node) == "GenericEffect"
        for mod in _mods(c.node)
    ]


def _subtype(mod: object) -> str:
    return (
        str(getattr(mod, "subtype", "")).lower() if tag_of(mod) == "AddSubtype" else ""
    )


def _asked_kind(unit: AbilityUnit) -> str | None:
    """The creature type an ability asks its own card to be ("if Kellan is a
    Detective"), ``""`` where it asks nothing, ``None`` for another condition."""
    condition = getattr(unit.node, "condition", None)
    if condition is None or tag_of(condition) is None:
        return ""
    if tag_of(condition) != "SourceMatchesFilter":
        return None
    kinds = list_field(getattr(condition, "filter", None), "type_filters")
    words = [getattr(kind, "inner", None) for kind in kinds]
    return words[0].lower() if len(words) == 1 and isinstance(words[0], str) else None


def _price(unit: AbilityUnit) -> tuple[int, int] | None:
    """(mana, prices nobody counts) of a cost of mana and evidence alone."""
    leaves = bf._cost_leaves(unit)  # noqa: SLF001
    kinds = [str(tag_of(leaf)) for leaf in leaves]
    if _MANA not in kinds or set(kinds) - {_MANA, _EVIDENCE}:
        return None
    return bf._asks(unit).mana, kinds.count(_EVIDENCE)  # noqa: SLF001


def _paid(tree: ConceptTree) -> list[Step]:
    """The abilities that set its body for good, each with what the steps before it
    ask."""
    printed = {word.lower() for word in tree.card_subtypes}
    before: dict[str, tuple[int, int]] = dict.fromkeys(printed, (0, 0))
    out: list[Step] = []
    for index, unit in enumerate(tree.units):
        if unit.origin != "ability":
            continue
        mods, price, asks = _lasting(unit), _price(unit), _asked_kind(unit)
        if not mods or price is None or asks is None:
            continue
        came = before.get(asks) if asks else (0, 0)
        if came is None:
            continue
        mana, prices = price[0] + came[0], price[1] + came[1]
        for kind in filter(None, map(_subtype, mods)):
            before.setdefault(kind, (mana, prices))
        if _shapes(mods):
            out.append(Step(PAID, index, tuple(mods), mana, prices))
    return out


def _no_spell(unit: AbilityUnit) -> bool:
    """ "At the beginning of your end step, if you haven't cast a spell from your hand
    this turn and this isn't a creature"."""
    node = unit.node
    condition = getattr(node, "condition", None)
    asks = list_field(condition, "conditions") or [condition]
    counted = [one for one in asks if tag_of(one) == "QuantityComparison"]
    others = [one for one in asks if tag_of(one) not in ("QuantityComparison", "Not")]
    if len(counted) != 1 or others or getattr(node, "phase", None) != "End":
        return False
    qty = getattr(getattr(counted[0], "lhs", None), "qty", None)
    return (
        tag_of(qty) == "SpellsCast"
        and not since_your_last_turn(qty)
        and getattr(qty, "scope", None) == "Controller"
        and getattr(counted[0], "comparator", None) == "EQ"
        and getattr(getattr(counted[0], "rhs", None), "value", None) == 0
    )


def _host_died(unit: AbilityUnit) -> bool:
    node = unit.node
    return (
        tag_of(getattr(node, "valid_card", None)) == "AttachedTo"
        and getattr(node, "origin", None) == "Battlefield"
        and getattr(node, "destination", None) == "Graveyard"
    )


def _solved(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """A Case's solved ability that says what the Case is, solved by cards put into
    graveyards in one turn (row R2B.G2.o3's seldom step): a static of the solved Case,
    or phase's effect with no end."""
    of_the_case = tag_of(getattr(unit.node, "condition", None)) == holds.IS_SOLVED
    if getattr(unit.node, "entry_onset", None) is None and not of_the_case:
        return False
    return (solves(tree) or ("",))[0] in qp.row(ROWS[SOLVED])["things"]


def steps(tree: ConceptTree) -> tuple[Step, ...]:
    """The changes of its own body ``tree``'s card makes for good, in their order."""
    # a card that is no creature till it pays keeps ``animated``'s reading (row BF.1)
    out = _paid(tree) if tree.is_type("Creature") else []
    for index, unit in enumerate(tree.units):
        if unit.origin == "trigger":
            mods = _lasting(unit)
            kind = (
                NO_SPELL if _no_spell(unit) else HOST_DEAD if _host_died(unit) else ""
            )
        elif unit.origin in ("ability", "static") and tree.card_subtypes:
            mods = _lasting(unit) or _mods(unit.node)
            kind = SOLVED if _solved(tree, unit) else ""
        else:
            continue
        if kind and _shapes(mods):
            out.append(Step(kind, index, tuple(mods)))
    return tuple(out)


def shaped(body: CreatureBody, step: Step) -> CreatureBody | None:
    """``body`` once ``step`` has happened, ``None`` where a part of it is not read."""
    size: dict[str, int] = {}
    keywords = set(body.keywords)
    for mod in step.mods:
        tag = str(tag_of(mod))
        if tag in _SET:
            size[_SET[tag]] = int(getattr(mod, "value", 0))
        elif tag == "AddKeyword":
            word = getattr(mod, "keyword", "")
            keywords.add(normalised_keyword_name(str(getattr(word, "key", word))))
        elif tag not in _NAMES and tag != "GrantStaticAbility":
            return None
    return CreatureBody(
        creature=True,
        power=size["power"],
        toughness=size["toughness"],
        flying=body.flying or "flying" in keywords,
        reach=body.reach or "reach" in keywords,
        keywords=frozenset(keywords),
    )


def _no_spell_chance(turn: int) -> float:
    """The counted chance that no spell of yours is cast on own turn ``turn``: 1 less
    the mean casts without the second ones (a third, seldom, is counted twice)."""
    cast = casts_on("yours", "own", "all", turn)
    shares = bi.event_rates()["events"]["second_spell"]["own"]["share"]
    second = float(shares[min(turn, len(shares)) - 1])
    return min(1.0, max(0.0, 1 - (cast - second)))


def turning(card: dict, step: Step) -> bf.Turning:
    """The paid turning ``step`` is, with the counted uses of its own line."""
    tree = _front_tree(card)
    uses = () if tree is None else bf.times_paid(card, tree, (step.unit,))
    return bf.Turning(bf.PAID, step.mana, chosen=True, uses=uses, stays=stays_as(card))


def share_at(step: Step, card: dict, board: Board) -> Callable[[int, int], float]:
    """The share of copies cast on own turn ``cast`` that ``step`` has changed by the
    end of own turn ``turn``."""
    if step.kind == PAID:
        how = turning(card, step)
        # (its line's own count holds what it was paid with)
        counted = board.own_counts and how.uses
        priced = 1.0 if counted else board.conditional**step.prices
        return lambda cast, turn: (
            priced * bf.turned(how, board, cast, turn, printed_value(card))
        )
    if step.kind == HOST_DEAD:

        def died(cast: int, turn: int) -> float:
            rows = bi._bearer_share(  # noqa: SLF001
                ((cast, 1.0),), board, printed_value(card), None
            )
            alive = {t: there for t, _out, there in rows}
            return 1 - alive.get(turn, 0.0) if turn in alive else 0.0

        return died
    chance = (
        _no_spell_chance if step.kind == NO_SPELL else (lambda _turn: qp.step("seldom"))
    )

    def by_then(cast: int, turn: int) -> float:
        never = 1.0
        # the turn it is cast from your hand has a spell cast from it
        for at in range(cast + (step.kind == NO_SPELL), turn + 1):
            never *= 1 - chance(at)
        return 1 - never

    return by_then


def _one_more(step: Step, body: CreatureBody, card: dict, board: Board) -> float:
    """One more creature from the end of the turn on which ``step`` happens."""
    share = share_at(step, card, board)
    # what flies keeps it in its bare body: its class's stock is its own already
    bare = replace(body, keywords=frozenset())
    usual, total = bp.usual(body), 0.0
    for cast, profile in bp.profiles(card, board):
        words, before = bf.said_over(body, bare, profile, board), 0.0
        for turn, weight in profile:
            now = share(cast, turn)
            new, before = max(0.0, now - before), max(before, now)
            whole_stay = bp.stock_of("yours", usual, turn)
            total += weight * new * whole_stay * words[turn]
    return total


def _changed(chain: list[tuple[Step, CreatureBody]], card: dict, board: Board) -> float:
    """What each step's rents bring a creature card over what it was before it."""
    shares = [share_at(step, card, board) for step, _body in chain]
    total = 0.0
    for cast, profile in bp.profiles(card, board):
        for turn, weight in profile:
            best = bf._points(card_body(card), board, turn)  # noqa: SLF001
            for share, (_step, body) in zip(shares, chain, strict=True):
                now = bf._points(body, board, turn)  # noqa: SLF001
                total += weight * share(cast, turn) * max(0.0, now - best)
                best = max(best, now)
    return total


def bodies(card: dict, tree: ConceptTree) -> list[tuple[Step, CreatureBody]]:
    """Each step of ``tree``'s card with the body it makes; none where one is unread."""
    base = card_body(card)
    out: list[tuple[Step, CreatureBody]] = []
    for step in steps(tree):
        made = shaped(out[-1][1] if out else base, step)
        if made is None or bp.kind_of(made) is None:
            return []
        out.append((step, made))
    kinds = {step.kind for step, _body in out}
    if len(kinds) != 1 or (len(out) > 1 and kinds & {NO_SPELL, SOLVED, HOST_DEAD}):
        return []
    if base.creature and base.unread:
        return []
    return out


def whole(chain: list[tuple[Step, CreatureBody]]) -> tuple[int, ...]:
    """The units the body reads whole: not one that also hands the card an ability."""
    return tuple(
        step.unit
        for step, _body in chain
        if not any(str(tag_of(mod)).startswith("Grant") for mod in step.mods)
    )


def points(card: dict, tree: ConceptTree, board: Board) -> float:
    """What the card's other bodies bring over the one it is printed with, in points of
    win chance a seen copy."""
    chain = bodies(card, tree)
    if not chain:
        return 0
    if card_body(card).creature:
        return _changed(chain, card, board)
    return sum(
        max(0.0, _one_more(step, body, card, board) - _given_up(step, card, board))
        for step, body in chain
    )


def _given_up(step: Step, card: dict, board: Board) -> float:
    """What the Equipment no longer gives once it is a creature ("it isn't an
    Equipment"): its bonus on the share of its turns it has become one."""
    if step.kind != HOST_DEAD:
        return 0
    share, out, gone = share_at(step, card, board), 0.0, 0.0
    for cast, profile in bp.profiles(card, board):
        for turn, weight in profile:
            out += weight
            gone += weight * share(cast, turn)
    return bi.boosted(card, board).yours * gone / out if out else 0


def asked(card: dict, tree: ConceptTree, board: Board) -> float:
    """The mana its paid steps ask over a game: each new share, once, each step's own
    mana."""
    total, before = 0.0, 0
    for step, _body in bodies(card, tree):
        if step.kind != PAID:
            continue
        share, own = share_at(step, card, board), step.mana - before
        before = step.mana
        if (spent := bf.payments(turning(card, step), board)) is not None:
            total += own * spent
            continue
        for cast, profile in bp.profiles(card, board):
            was = 0.0
            for turn, weight in profile:
                now = share(cast, turn)
                total += (
                    weight * max(0.0, now - was) * own * tapped_price_on(turn, "use")
                )
                was = max(was, now)
    return total
