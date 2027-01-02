"""THE LEARNED LINES of one card (decisions 159 to 170): each line with no worth of its
own yet, its kind, group, side and measure, and the AMOUNT the refit reads, per seen
copy. The refit's export calls it; nothing else does.

The amount is the turns in force (the turns the card is out, times the board's one
condition value where the line states a condition), one a card, or the family's own
events.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, NamedTuple, cast

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import (
    copy_again,
    deaths,
    energy,
    face_down,
    gates,
    having,
    lock_impact,
    own_counts,
    token_learned,
)
from mtg_utils._analysis.links import effect_events_impact as ei
from mtg_utils._analysis.links import faces as fc
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.boosts import WORN, _unit_asks, of_a_solved_case
from mtg_utils._analysis.links.choices import option_of
from mtg_utils._analysis.links.creature_body import body_of
from mtg_utils._analysis.links.deaths import _narrowing, card_meets_narrowing
from mtg_utils._analysis.links.impact import (
    Board,
    _face_colours,
    printed_value,
    stays_as,
)
from mtg_utils._analysis.links.life_impact import reading, uses
from mtg_utils._analysis.links.own_casts import are_read
from mtg_utils._analysis.links.token_counts import gives_kind
from mtg_utils._analysis.links.ways import as_cast, at_its_casts, counted_ask
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    double_triggers_cause,
    filter_core_types,
    filter_predicates,
    iter_cost_leaves,
    iter_typed_nodes,
    static_affected,
    static_mode_tag,
)
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Sequence

    from mtg_utils._analysis.links.boosts import BoostLink
    from mtg_utils._analysis.links.choices import Option
    from mtg_utils._analysis.links.life import LifeLink
    from mtg_utils._analysis.links.mana import ManaLink
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree


#: The statics that say something of creatures already out, and a creature type's
#: prefix in a narrowing (:func:`_one_of_its_kind`).
_SAID_OF_CREATURES = frozenset({"CantBeBlockedByMoreThan", "DoubleTriggers"})
_KIND, _COUNTERS = "Subtype:", "Counters:"
#: phase's cause of a doubled trigger that is a dungeon's room.
_A_ROOM = "RoomEntered"
#: The words of a share a line's amount takes for something that must be there.
COUNTED_KIND = (
    "stated: what it speaks of is there as often as in the average deck (LOW in a deck"
    " built for it)"
)
UNCOUNTED_KIND = (
    "stated: nobody counts what it speaks of: there at the one condition value (HIGH)"
)
BACK_NO_CREATURE = "back-no-creature"
#: "You have no maximum hand size", of the card itself or of an emblem.
NO_MAXIMUM = "N15"
#: The kinds of a restriction on the card itself, and the modes that take its blocks.
_OWN_BARS = frozenset({"N1", "static:BlockRestriction/self"})
_NO_BLOCKS = frozenset({"CantBlock", "BlockRestriction"})
#: phase's instruction that gives energy.
_ENERGY_GIVEN = "GainEnergy"
#: The kind of an opposing permanent tapped or kept tapped.
_TAPS = "taps"


@dataclass(frozen=True)
class LearnedLine:
    kind: str
    group: str
    side: str
    measure: str
    amount: float
    #: The option of a choice the whole line is ("choose Mardu or Jeskai": Windcrag
    #: Siege), or the one its event stands in ("tap or untap target permanent"), at its
    #: full amount beside the other's (decision 122); ``None`` for a line that holds
    #: whatever is chosen.
    option: Option | None = None
    #: The stated share its amount takes, and which way that errs; ``""`` for none.
    word: str = ""
    #: What :attr:`amount` counts: its family's unit of measure (a permanent tapped and
    #: an untap step it skips are two: no reader adds them), else :attr:`measure`.
    unit: str = ""
    #: The option the whole line is where its event stands in a choice of its own inside
    #: it ("when this is turned face up, you may tap or untap ...": cast face down, one
    #: of its two castings, and then one of the two).
    within: Option | None = None


class _Amount(NamedTuple):
    """One amount of a line, with its :attr:`LearnedLine.option`, ``word`` and
    ``unit``."""

    amount: float
    option: Option | None = None
    word: str = ""
    unit: str = ""


def _unit_of(card: dict, a: ac.Ability) -> tuple[ConceptTree, AbilityUnit] | None:
    """The ability's unit and the tree of its face, ``None`` where it has none."""
    tree = next((t for t in trees_for(dict(card)) if t.name == a.face), None)
    if tree is None or not 0 <= a.unit < len(tree.units):
        return None
    return tree, tree.units[a.unit]


def _whole_line_is(card: dict, a: ac.Ability) -> Option | None:
    """:attr:`LearnedLine.option` of an ability of ``card`` that is one as a whole."""
    found = _unit_of(card, a)
    return option_of(*found) if found else None


def _inside(inner: Option | None, outer: Option | None) -> bool:
    """Whether an event's own option is of another choice than the whole line's."""
    return bool(inner and outer and inner.choice != outer.choice)


def _gives_energy_in(card: dict, a: ac.Ability) -> Option | None:
    """:attr:`LearnedLine.option` of the energy an ability gives: the mode it stands in,
    ``None`` where more than one gives some."""
    found = _unit_of(card, a)
    if found is None:
        return None
    _tree, unit = found
    given = [c.node for c in unit.effects if tag_of(c.node) == _ENERGY_GIVEN]
    modes = {option_of(*found, node=node) for node in given}
    return modes.pop() if len(modes) == 1 else None


def _asked_once(card: dict, board: Board, link: BoostLink, held: float) -> _Amount:
    """The uses over a game of one boost link, by its line's own count where it has one
    (G769), at the share of them its condition still takes: none where that count holds
    it, else ``held``, the one condition value, of every use the line would have without
    it, so that it is taken off once. An Equipment the card itself wears is there
    ``seldom``; one of yours it moves (``BoostLink.moves_kind``) as often as the average
    deck has one, but where that count holds it as its target or the card makes it."""
    link, met = own_counts.on(card, link, board), 1.0
    if link.conditional:  # (a count in the uses' place has lifted it)
        link, met = qp.lifted(link), held
    read = reading(cast("LifeLink", link), card, board)
    each = uses(read, printed_value(card), board, stays_as(card))
    each = own_counts.level(link, each, lambda _turn: met)
    if link.moves == WORN:
        met *= qp.step("seldom")
    kind, word = link.moves_kind, ""
    if kind and not (
        own_counts.aimed(card, link) or gives_kind(card, kind.removeprefix(_KIND))
    ):
        out = "Creature" in str(card.get("type_line"))
        there = [
            having.chance(kind, 1, board, turn, out=out, itself=False)
            for turn, _count in each
        ]
        shares = [share for share in there if share is not None]
        if len(shares) == len(each):
            each = tuple((t, n * s) for (t, n), s in zip(each, shares, strict=True))
            word = COUNTED_KIND
    return _Amount(met * sum(count for _turn, count in each), link.option, word)


def _boost_uses(
    card: dict, board: Board, a: ac.Ability, kind: str, held: float
) -> tuple[_Amount, ...]:
    """The uses over a game of the ability's boost links whose word files ``kind``, the
    most of each option they stand in."""
    boosts = next(f for f in fm.FAMILIES if f.name == "boost")
    most: dict[Option | None, _Amount] = {}
    for link, got in fm.link_rows(boosts, card, board):
        if link.unit != f"{a.face}|{a.unit}":
            continue
        if ac.NO_VALUE_LINKS.get(got["why"]) != kind:
            continue
        one = _asked_once(card, board, link, held)
        known = most.get(one.option)
        if one.amount and (known is None or one.amount > known.amount):
            most[one.option] = one
    return tuple(most.values())


def _mana_uses(link: ManaLink, card: dict, board: Board) -> float:
    """The uses over a game of one mana link, its condition lifted where it states one
    (the caller's one condition value reads it)."""
    read = qp.lifted(link) if link.conditional else link
    return sum(count for _turn, count in mi.card_use_turns(read, card, board))


def _events(
    card: dict, board: Board, row: dict, a: ac.Ability, kind: str
) -> tuple[_Amount, ...]:
    """The amounts of one events kind of an ability, one a unit of measure and option
    of a choice (two modes of one line are never added), each with that option."""
    if kind == "N9":  # the uses of the card's combat-only mana: its attacks
        attacks = sum(
            _mana_uses(link, card, board)
            for link in mi.card_mana_links(card)
            if link.lasts == "combat"
        )
        return (_Amount(attacks * (row["condition"] if a.conditional else 1.0)),)
    if kind == "narrow-mana":  # the uses of the ability's own mana: one {T} a turn
        mine = {
            u["ability"]
            for u in row["units"]
            if (u["face"], u["unit"]) == (a.face, a.unit)
        }
        made = max(
            (
                _mana_uses(link, card, board)
                for link in mi.card_mana_links(card)
                if str(link.ability or "").replace("|alt:", "|") in mine
                and mu.card_link_word(link, card) in (mu.ABILITIES, mu.NO_ROW)
            ),
            default=0.0,
        )
        return (_Amount(made * (row["condition"] if a.conditional else 1.0)),)
    rows = [
        lk
        for u in row["units" if a.unit >= 0 else "keywords"]
        if u["face"] == a.face
        and (u["unit"] == a.unit if a.unit >= 0 else u["keyword"] == a.keyword)
        for lk in u["links"]
    ]
    events = ac.learned_table()["events"]
    said = _stated_of(card, board, a)
    words: dict[tuple[str, Option | None], dict[str, None]] = {}
    measured: dict[str, str] = {}
    apart: dict[tuple[str, Option | None], float] = {}
    for lk in rows:
        if lk.get("worth") is not False:
            continue
        for name, unit, amount in lk["learned"]:
            if events.get(name) != kind:
                continue
            at = unit, lk.get("option")
            held = apart.get(at, 0.0)
            measured[unit] = unit.removeprefix(f"{lk['family']}:{lk['verb']}:")
            if lk["family"] == fm.EFFECT_EVENTS:
                words.setdefault(at, {}).update(said.get((lk["verb"], at[1]), {}))
            # what one effect confers is one event, however many links say it ("lose
            # first strike and double strike"), as the family counts it
            conferred = str(lk["verb"]).startswith(ei.CONFERS)
            apart[at] = max(held, amount) if conferred else held + amount
    if not apart:
        # filed by a boost link's word: its uses (beside a figure too)
        used = _boost_uses(card, board, a, kind, float(row["condition"]))
        # no more often than another event of the same line
        most = [n for lk in rows for _one, _unit, n in lk.get("learned") or ()]
        capped = (one._replace(amount=min(one.amount, *most)) for one in used)
        used = tuple(capped) if most else used
        return used or ((_Amount(0.0),) if a.cls == ac.W else ())
    return tuple(
        _Amount(amount, at[1], "; ".join(words.get(at, ())), measured[at[0]])
        for at, amount in apart.items()
    )


def _stated_of(
    card: dict, board: Board, a: ac.Ability
) -> dict[tuple[str, Option | None], dict[str, None]]:
    """The stated readings in the events of an ability's own effects, by effect and
    option (``effect_events_impact.link_events``)."""
    said: dict[tuple[str, Option | None], dict[str, None]] = {}
    for link in fm.effect_event_links(card):
        if link.unit == f"{a.face}|{a.unit}":
            words = sorted(ei.link_events(card, link, board).words)
            said.setdefault((link.verb, link.option), {}).update(dict.fromkeys(words))
    return said


def _open_price(unit: AbilityUnit) -> bool:
    """Whether the ability asks energy as it resolves in an amount it does not print
    ("you may pay any amount of {E}", "unless you pay energy equal to ...")."""
    return not deaths.energy_asked(unit) and any(
        tag_of(node) == "PayEnergy" for node in unit.iter_typed()
    )


def _to_stay(unit: AbilityUnit) -> bool:
    """Whether the ability is a step's own price ("sacrifice it unless you pay {E}")."""
    price = getattr(getattr(unit.node, "unless_pay", None), "cost", None)
    return unit.origin == "trigger" and tag_of(price) == "PayEnergy"


def _spent(card: dict, board: Board, tree: ConceptTree, unit: AbilityUnit) -> float:
    """The energy a seen copy's own uses of one ability pay: the counted curve's uses
    where one reads it, else the ability's own uses; none where nothing pays it. An
    ability that gives energy and asks an open amount of it as it resolves spends what
    it gives (Aether Spike: the counter is worth what is paid; CR 107.14); an "unless
    you pay {E}" is paid each time it asks (Static Prison)."""
    asked = deaths.energy_asked(unit)
    if _open_price(unit) or _to_stay(unit):
        each = asked or deaths.energy_given(unit)
        return each * ei.unit_uses(card, tree.name, tree.units.index(unit), board)
    if not asked:
        return 0.0
    mana_value, stays = printed_value(card), stays_as(card)
    curve = energy.counted(tree.oracle_id, asked) or deaths.energy_curve(tree, unit)
    if curve:
        turns = im.energy_turns(curve, mana_value, board, stays)
        return asked * sum(n for _turn, n in turns)
    its_own = own_counts.use(card, f"{tree.name}|{tree.units.index(unit)}")
    if its_own is not None and its_own.accepted is not None and are_read(board):
        # "you may pay {E}{E}{E}", as often as its card's own log saw it paid
        return asked * sum(its_own.uses) * its_own.accepted
    leaves = [leaf for cost in unit.costs for leaf in iter_cost_leaves(cost.node)]
    refills = [deaths.own_refill(tree, leaf) for leaf in leaves]
    if unit.origin == "trigger" or any(r is not None and r.never for r in refills):
        return 0.0
    return asked * ei.unit_uses(card, tree.name, tree.units.index(unit), board)


def energy_left(card: dict, board: Board, face: str, index: int) -> float:
    """The energy the ability ``index`` gives a seen copy that the card's own uses do
    not pay (CR 107.14): what its lines give (the ability's uses times the fixed
    amount) less what the card's uses pay, never below 0, shared among the lines that
    give by what each gives."""
    trees = trees_for(dict(card))
    given = {
        (tree.name, i): ei.unit_uses(card, tree.name, i, board) * amount
        for tree in trees
        for i, unit in enumerate(tree.units)
        if (amount := deaths.energy_given(unit))
    }
    total = sum(given.values())
    if not total:
        return 0.0
    spent = sum(_spent(card, board, tree, u) for tree in trees for u in tree.units)
    return max(total - spent, 0.0) * given.get((face, index), 0.0) / total


def _as_it_is_cast(card: dict, board: Board, a: ac.Ability) -> float | None:
    """PER CAST: the counted chance that what a line of the card's own cast asks you to
    have ("if you control a creature with power 4 or greater, you may cast this as if
    it had flash") is there on the turn it is cast; ``None`` where none is counted."""
    tree = next((t for t in trees_for(dict(card)) if t.name == a.face), None)
    if tree is None or not 0 <= a.unit < len(tree.units):
        return None
    unit = tree.units[a.unit]
    asked = _unit_asks(unit, unit.effects[0].node) if unit.effects else None
    if asked is None:
        return None
    kind, least, _others = asked
    return (
        at_its_casts((kind, least), card, board) if counted_ask(kind, least) else None
    )


def _condition_met(
    card: dict, board: Board, row: dict, a: ac.Ability
) -> tuple[float, str]:
    """The share of a line's turns on which its condition holds: an enduring story, a
    state of the board, a Class's level or your speed by turn
    (``gates.while_it_stands``), a Case's being solved (``boost_impact.case_solved``),
    any other the row's one value; and the word of a stated one."""
    if not a.conditional:
        return 1.0, ""
    tree = next((t for t in trees_for(card) if t.name == a.face), None)
    if tree is None or not 0 <= a.unit < len(tree.units):
        return float(row["condition"]), ""
    unit, word = tree.units[a.unit], ""
    if of_a_solved_case(unit):
        there, word = bi.case_solved(card, board, tree)
    else:
        there = gates.while_it_stands(card, tree, unit, board)
    turns = bp.weights(card, board)
    if there is None or not (out := sum(weight for _turn, weight in turns)):
        return float(row["condition"]), ""
    return sum(weight * there(turn) for turn, weight in turns) / out, word


def _one_of_its_kind(card: dict, board: Board, a: ac.Ability) -> tuple[float, str]:
    """The share of the card's turns with something there that a static of
    :data:`_SAID_OF_CREATURES` speaks of, where it speaks of one narrowing of your
    permanents ("Boars you control can't be blocked by ...", "a triggered ability of a
    legendary creature you control"), and the word of a stated one: 1 where the card is
    one itself and speaks of itself too, or makes them, and for any other line. What no
    file counts is there at the board's one condition value."""
    found = _unit_of(card, a)
    if found is None:
        return 1.0, ""
    tree, unit = found
    if unit.origin != "static" or static_mode_tag(unit.node) not in _SAID_OF_CREATURES:
        return 1.0, ""
    cause = double_triggers_cause(unit.node)
    if cause is not None and cause[0] == _A_ROOM:
        return board.conditional, UNCOUNTED_KIND
    asked = static_affected(unit.node, unit)
    arms = [n for n in iter_typed_nodes(asked) if tag_of(n) == "Typed"]
    if not arms or any(getattr(n, "controller", None) != "You" for n in arms):
        return 1.0, ""
    kinds = _narrowing(asked)
    if len(kinds) != 1:
        return 1.0, ""
    kind, types = kinds[0], filter_core_types(asked)
    colours = _face_colours(card, tree.name)
    itself = (
        "Another" not in filter_predicates(asked)
        # ("an Ally you control" names no card type)
        and (not types or any(t == "Permanent" or tree.is_type(t) for t in types))
        and card_meets_narrowing(tree, kinds, colours, types=True)
    )
    if itself or gives_kind(card, kind.removeprefix(_KIND)):
        return 1.0, ""
    out = tree.is_type("Creature")
    marked = kind.startswith(_COUNTERS)
    if types == ("Creature",) and not having.is_creature_type(kind):
        kind = f"{having.CREATURE}{having.AND}{kind}"
    total = there = 0.0
    for turn, weight in bp.weights(card, board):
        known = (
            1 - board.none_named("yours", board.with_counter, out=out, turn=turn)
            if marked
            else having.chance(kind, 1, board, turn, out=out, itself=False)
        )
        if known is None:
            return board.conditional, UNCOUNTED_KIND
        total += weight
        there += weight * known
    return (there / total, COUNTED_KIND) if total else (1.0, "")


def _on_its_host(row: dict, a: ac.Ability) -> bool:
    """Whether the line speaks of the one creature the card is laid on."""
    return any(
        ac.HOST in unit["deep"]
        for unit in row["units"]
        if (unit["face"], unit["unit"]) == (a.face, a.unit)
    )


def _weighed_by_the_body(card: dict, row: dict, a: ac.Ability, key: str) -> bool:
    """Whether the line is a bar on the card's own attack or blocks that the body's
    number, where it has one, weighs already ("can't attack unless ...",
    ``creature_body.Unless``; "can't block", ``CreatureBody.cant_block``, with or
    without a condition): one bar is counted once, there."""
    body = row.get("body") or {}
    if key not in _OWN_BARS or a.unit < 0 or not body.get("value"):
        return False
    if body["face"] != a.face:
        return False
    tree = next(t for t in trees_for(dict(card)) if t.name == a.face)
    read, mode = body_of(card, tree), static_mode_tag(tree.units[a.unit].node)
    if mode in _NO_BLOCKS:
        return read.cant_block
    return read.unless is not None and mode == read.unless.mode


def _held_by_the_lock(card: dict, board: Board, a: ac.Ability, key: str) -> bool:
    """Whether the line's taps are what an Aura's priced lock reads its share from
    (``lock_impact.share_reads``): the body it takes is counted whole, there."""
    return (
        key == _TAPS
        and lock_impact.share_reads(card, f"{a.face}|{a.unit}", board)
        and lock_impact.body_locked(card, board).value > 0
    )


def _lock_said_twice(
    card: dict, read: Sequence[ac.Ability], a: ac.Ability, key: str
) -> bool:
    """Whether an earlier line of the face keeps the same creatures from attacking or
    blocking, on the same condition: one lock ("can't attack you or block creatures you
    control", which phase types as two statics)."""
    if key != _LOCKS or a.unit < 0:
        return False
    said = lock_impact.kept_from(card, a.face, a.unit)
    return said is not None and any(
        one.face == a.face
        and 0 <= one.unit < a.unit
        and key in one.kinds
        and lock_impact.kept_from(card, one.face, one.unit) == said
        for one in read
    )


#: The learned kind of a lock.
_LOCKS = "locks"


def _permission_said_twice(
    row: dict, read: Sequence[ac.Ability], a: ac.Ability, key: str
) -> bool:
    """Whether the line hands cards in your graveyard a way to be cast that another line
    of its face lets you use ("have sneak", then "you may cast creature spells from your
    graveyard using their sneak abilities"): one effect is one learned line, the
    permission's (G703)."""
    if key != _PERMISSION:
        return False
    deep = {u["unit"]: u["deep"] for u in row["units"] if u["face"] == a.face}
    alike = [one.unit for one in read if one.face == a.face and key in one.kinds]
    hands = {unit for unit in alike if _HANDED in deep.get(unit, ())}
    return a.unit in hands and len(hands) < len(alike)


#: phase's change that hands a keyword.
_HANDED = "AddKeyword"
#: The learned kind of a permission to cast cards from your graveyard.
_PERMISSION = "static:GraveyardCastPermission"


def learned_lines(card: dict, board: Board) -> tuple[LearnedLine, ...]:
    """One line per (ability, kind), and one per unit of measure within it; then the
    lines a token copy of the card has again (``copy_again.lines``), each at the share
    of the card's casts that make one."""
    out = list(_lines_of(card, board))
    for alone, way, share in copy_again.lines(card, board):
        on = own_counts.once(card, way)
        out += [
            replace(line, amount=line.amount * share) for line in _lines_of(alone, on)
        ]
    return tuple(out)


def _lines_of(card: dict, board: Board) -> tuple[LearnedLine, ...]:
    """:func:`learned_lines` of the card's own lines."""
    # the row is asked on the plain board: it shares the cast out among the card's ways
    # (a kicker paid on some casts), which a board already read as cast cannot
    row = fm.card_row(card, board)
    board = as_cast(card, board)
    # a card that turns over: each line on its own face's turns (``faces.reads``)
    faces: dict[tuple[str, object], tuple[dict, Board]] = {
        (face.name, face.line): (face.card, face.board)
        for face in fc.reads(card, board)
    }
    faces |= face_down.unit_reads(card, board)
    out = []
    read = ac.classify(row)
    for a in read:
        its_card, its_board = faces.get(
            (a.face, a.unit), faces.get((a.face, None), (card, board))
        )
        in_force = row["in_force_by_face"].get(a.face, row["in_force"])
        option = _whole_line_is(its_card, a)
        for key in a.kinds:
            if _permission_said_twice(row, read, a, key):
                continue
            if _weighed_by_the_body(its_card, row, a, key):
                continue
            if _held_by_the_lock(its_card, its_board, a, key):
                continue
            if _lock_said_twice(its_card, read, a, key):
                continue
            kind = ac.LEARNED[key]
            if key == ac.ENERGY_LEFT:
                left = energy_left(its_card, its_board, a.face, a.unit)
                amounts = (_Amount(left, _gives_energy_in(its_card, a)),)
            elif key in token_learned.kinds_at(its_card, a.unit):
                made = token_learned.amount(its_card, its_board, a.unit, key)
                amounts = (_Amount(made),)
            elif kind.measure == "turns":
                stood, said = _condition_met(its_card, its_board, row, a)
                there, word = _one_of_its_kind(its_card, its_board, a)
                word = word or said
                if key == NO_MAXIMUM and not in_force:
                    # a spell is never out itself: the emblem it leaves stands from its
                    # cast to the end of the game (CR 114.1)
                    in_force = im.turns_out(printed_value(its_card), its_board)
                if kind.on_its_host != 1 and _on_its_host(row, a):
                    there, word = there * kind.on_its_host, kind.host_why
                amounts = (_Amount(in_force * stood * there, word=word),)
            elif key == BACK_NO_CREATURE:
                # it comes back once it has died, and is a creature the first time
                gone = im.leave_turns(
                    printed_value(its_card), its_board, stays_as(its_card)
                )
                amounts = (_Amount(sum(share for _turn, share in gone)),)
            elif kind.measure == "a card":
                held = _as_it_is_cast(its_card, its_board, a) if a.conditional else 1.0
                amounts = (_Amount(row["condition"] if held is None else held),)
            else:
                amounts = _events(its_card, its_board, row, a, key)
            out += [
                LearnedLine(
                    key,
                    kind.group,
                    kind.side,
                    kind.measure,
                    one.amount,
                    one.option or option,
                    one.word,
                    one.unit or kind.measure,
                    option if _inside(one.option, option) else None,
                )
                for one in amounts
            ]
    return tuple(out)
