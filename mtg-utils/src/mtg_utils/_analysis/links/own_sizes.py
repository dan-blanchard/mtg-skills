"""What a body's own size counts that no table holds, by own turn (QUICK PASS, row
:data:`ROW`), and the body a creature becomes by a choice as it enters.

The greatest mana value among the cards in your graveyard (the cards there by turn,
their mana values as your casts' until then), with the cards the card's own arrival
mills; the card types among them; the cards the card itself has exiled, so many a
round (its graveyard number's on limited, elsewhere its ability's most), never more
than the graveyards held; and ONE for a count no file holds (the greatest of your
artifacts' mana values, cards you own in exile, a kind of creature the card itself is):
the least it is once it counts at all."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._card_ir.crosswalk.reads import list_field, tag_of

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._card_ir.crosswalk.core import ConceptTree

ROW = "R2T.G1.w3"
#: A body its controller chooses as it enters.
CHOICE_ROW = "R2T.S3.w3"
#: Every key of this module starts so.
OWN = "size:"
_ONE = f"{OWN}one"
_TYPES = f"{OWN}types:"
_GREATEST = f"{OWN}greatest:"
_EXILED = f"{OWN}exiled:"
_CREATURE_VALUE = f"{OWN}creature value"
#: The greatest mana value of a kind of permanent the card itself is: its own at least.
_OWN_VALUE = f"{OWN}own value"
_GRAVEYARD = "Graveyard"
#: The mana values ``own_cast_rates.json`` counts casts of at the least.
_AT_LEAST = "mv_ge"


def _zones(filt: object) -> set[str]:
    return {
        str(getattr(p, "zone", None))
        for p in list_field(filt, "properties")
        if tag_of(p) == "InZone"
    }


def key_of(tree: ConceptTree, value: object) -> tuple[int, int, str] | None:
    """A size's count as ``creature_body._quantity`` gives one (one for each, no fixed
    part, the key), ``None`` for a count this module doesn't read."""
    inner, more = value, 0
    if tag_of(value) == "Offset":
        inner, more = getattr(value, "inner", None), int(getattr(value, "offset", 0))
    qty = getattr(inner, "qty", None)
    source = getattr(qty, "source", None)
    key = ""
    if (
        tag_of(qty) == "PropertyAggregate"
        and str(getattr(qty, "function", "")) == "Max"
    ):
        filt = getattr(source, "filter", None)
        buried = _zones(filt) == {_GRAVEYARD}
        whole = list_field(filt, "type_filters") == ["Card"]
        key = f"{_GREATEST}{_mills(tree)}" if buried and whole else _ONE
        kinds = list_field(filt, "type_filters")
        if not _zones(filt) and getattr(filt, "controller", None) == "You":
            if kinds == ["Permanent"] or any(tree.is_type(str(k)) for k in kinds):
                key = _OWN_VALUE
            elif kinds == ["Creature"]:
                key = _CREATURE_VALUE
    elif tag_of(qty) == "DistinctCardTypes":
        if getattr(source, "zone", None) == _GRAVEYARD:
            alone = getattr(source, "scope", None) == "Controller"
            key = f"{_TYPES}{'yours' if alone else 'every'}"
    elif tag_of(qty) == "CardsExiledBySource":
        exiles = _exiles(tree)
        key = f"{_EXILED}{exiles}" if exiles else ""
    elif tag_of(qty) == "ObjectCount":
        filt = getattr(qty, "filter", None)
        exiled = _zones(filt) == {"Exile"}
        key = _ONE if exiled or _of_its_own_kind(tree, filt) else ""
    return (1, more, key) if key else None


def _of_its_own_kind(tree: ConceptTree, filt: object) -> bool:
    """Whether a count of your permanents names a subtype the card itself is, among
    several of which one is no creature type ("Spirits and/or enchantments"): creature
    types alone are counted (``boosts._count_key``)."""
    named = {
        str(getattr(kind, "inner", ""))
        for word in list_field(filt, "type_filters")
        for kind in getattr(word, "inner", ()) or ()
        if getattr(word, "key", "") == "AnyOf"
    }
    return getattr(filt, "controller", None) == "You" and bool(
        named & set(tree.card_subtypes)
    )


def _mills(tree: ConceptTree) -> int:
    """The cards the card's own arrival puts into your graveyard."""
    return sum(
        int(getattr(getattr(c.node, "count", None), "value", 0) or 0)
        for unit in tree.units
        if unit.trigger_event == "enters"
        for c in unit.effects
        if tag_of(c.node) == "Mill"
    )


def _exiles(tree: ConceptTree) -> int:
    """The cards one use of the card's own tap ability exiles from a graveyard."""
    for unit in tree.units:
        for c in unit.effects:
            if (
                tag_of(c.node) == "ChangeZone"
                and getattr(c.node, "origin", None) == _GRAVEYARD
                and getattr(c.node, "destination", None) == "Exile"
            ):
                most = getattr(getattr(unit.node, "multi_target", None), "max", None)
                return int(getattr(most, "value", 0) or 1)
    return 0


def at_its_pace(key: str, card: dict) -> str:
    """``key`` with the cards ``card`` exiles a round it is out, where it counts
    those: what its graveyard number moves over the rounds a copy is out, on limited,
    whose logs hold how often such an ability is used (one figure for the line and for
    the size it makes). Any other key as it is."""
    from mtg_utils._analysis.links import impact, ways
    from mtg_utils._analysis.links.graveyard_impact import graveyard_cards_moved

    if not key.startswith(_EXILED):
        return key
    board = ways.as_cast(card, impact.BOARDS["limited"])
    moved = graveyard_cards_moved(card, board)
    rounds = impact.turns_out(impact.printed_value(card), board, impact.stays_as(card))
    return f"{key}:{(moved.theirs + moved.yours) / rounds}" if rounds else key


def levels(
    key: str, mana_value: float, board: Board, turn: int
) -> tuple[tuple[int, float], ...]:
    """How many ``key`` counts on own turn ``turn``, as (number, share)."""
    from mtg_utils._analysis.links import body_presence as bp

    if key == _ONE:
        return ((1, 1.0),)
    if key == _OWN_VALUE:
        return bp.split_levels(mana_value)
    if key == _CREATURE_VALUE:  # LOW: the greatest of several is more than their mean
        return bp.split_levels(board.mean_power(board.mana_value_at_most))
    if key.startswith(_TYPES):
        there = _types_there(key.removeprefix(_TYPES), board, turn)
        return bp.split_levels(there)
    if key.startswith(_GREATEST):
        return _greatest(int(key.removeprefix(_GREATEST)), board, turn)
    held = bp.buried(f"{_BURIED}every:all", board, turn)
    rounds = 1 + _age(mana_value, board, turn)
    most, _, counted = key.removeprefix(_EXILED).partition(":")
    each = float(counted) if counted and board.own_counts else int(most)
    return bp.split_levels(min(held, each * rounds))


_BURIED = "grave:"
_SPELLS = ("Instant", "Sorcery")


def _types_there(whose: str, board: Board, turn: int) -> float:
    """The card types among the cards in whose graveyard: each kind the file holds
    there with one card or more (Poisson's), instants and sorceries half the spells
    each, and the other permanents one type."""
    from mtg_utils._analysis.links import body_presence as bp

    def mean(kind: str) -> float:
        return bp.buried(f"{_BURIED}{whose}:{kind}", board, turn)

    halves = [mean("spells") / len(_SPELLS) for _type in _SPELLS]
    others = max(0.0, mean("noncreature") - mean("spells"))
    there = (mean("creature"), mean("land"), *halves, others)
    return math.fsum(1 - math.exp(-each) for each in there)


def _greatest(milled: int, board: Board, turn: int) -> tuple[tuple[int, float], ...]:
    """The greatest mana value among the cards in your graveyard: the chance one of
    each mana value or more is there (Poisson's), a card there as costly as your casts
    so far. Of the cards its own arrival mills, half (a kicker's)."""
    from mtg_utils._analysis.links import body_presence as bp
    from mtg_utils._analysis.links.cost_impact import own_cast_rates_input, own_casts

    every = f"{_BURIED}yours:all"
    cards = bp.buried(every, board, turn) + milled * qp.step("even")
    cards -= bp.buried(f"{_BURIED}yours:land", board, turn)
    before = range(1, turn + 1)
    cast = math.fsum(own_casts("all", t) for t in before)

    def reached(least: int) -> float:
        kind = "all" if least == 1 else f"{_AT_LEAST}{least}"
        share = math.fsum(own_casts(kind, t) for t in before) / cast
        return 1 - math.exp(-cards * share)

    counted = [k for k in own_cast_rates_input()["meta"]["kinds"] if _AT_LEAST in k]
    top = max(int(k.removeprefix(_AT_LEAST)) for k in counted)
    bars = [1.0, *(reached(n) for n in range(1, top + 1)), 0.0]
    return tuple((n, bars[n] - bars[n + 1]) for n in range(len(bars) - 1))


def _age(mana_value: float, board: Board, turn: int) -> float:
    """How many own turns ago a card of ``mana_value`` out on ``turn`` came, on
    average."""
    casts = [
        (t, share * board.reaches[t])
        for t, share in board.arrival.turns(mana_value, board.reaches)
        if t <= turn
    ]
    whole = math.fsum(share for _t, share in casts)
    return math.fsum((turn - t) * share for t, share in casts) / whole if whole else 0


# ── a body chosen as it enters ────────────────────────────────────────────────


def chosen(
    tree: ConceptTree,
) -> tuple[tuple[int, int], frozenset[str], tuple[int, ...]] | None:
    """(size, keywords, the units that say so) of the body a creature becomes by its
    controller's choice as it enters ("your choice of a 3/3 creature with flying, a
    2/5 creature with vigilance, or a 0/12 creature with defender"): one that attacks,
    the greatest power among those; ``None`` where it offers no such choice."""
    found = []
    for index, unit in enumerate(tree.units):
        node = unit.node
        if (
            tag_of(getattr(node, "affected", None)) != "SelfRef"
            or tag_of(getattr(node, "condition", None)) != "ChosenLabelIs"
        ):
            continue
        mods = list_field(node, "modifications")
        sides = {str(tag_of(m)): getattr(m, "value", None) for m in mods}
        words = frozenset(
            str(getattr(m, "keyword", "")).lower()
            for m in mods
            if tag_of(m) == "AddKeyword"
        )
        size = (int(sides.get("SetPower") or 0), int(sides.get("SetToughness") or 0))
        if "SetToughness" in sides:
            found.append((index, size, words))
    if not found[1:]:
        return None
    _index, size, words = max(
        found, key=lambda f: ("defender" not in f[2], f[1], "flying" in f[2])
    )
    return size, words, tuple(index for index, _size, _words in found)
