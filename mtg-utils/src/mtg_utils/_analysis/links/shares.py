"""The counts of a card's lines are SHARES OF THE SAME COPIES (ADR-0070's amendment
"the counted lines of a card add"): a copy is cast or thrown away for its cycling, a
permanent is given up once, and is tapped once a turn (CR 107.5). So on a board that
reads own counts (``own_counts``):

- two counted lines ADD: neither is the other's alternative (:func:`sum_keys`, which
  ``impact.best_by_ability`` adds over), on two faces of a card that turns over too;
- a line WITHOUT a count that takes the same thing of the copy as counted ones gets AT
  MOST THE REST (:func:`rest`): its ``own_use`` is marked ``own_counts.REST`` and read
  as a ceiling. Of two such lines the better one stands, as everywhere;
- what the lines of one permanent take is written up (:func:`accounts`): what it was
  cast, its ends and what is still out; the turns it could tap and what taps it.

What a line takes of a copy (:func:`takes`):

- :data:`HAND`: the card itself, out of the hand (cycling, channel): what the casts and
  the other such lines leave of a copy seen;
- :data:`END`: the permanent, once: what the casts leave after the other ends and the
  copies still out as the game ends (``own_counts.still_out``);
- :data:`TAP`: the permanent's one tap a turn: the turns it is out and could tap, less
  those another line tapped it on.

A mana ability is hardly ever logged, so ``mana_impact`` reads its uses by the same
:func:`rest` of its permanent.

This module holds no number but 0 and 1."""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis.links import own_counts
from mtg_utils._analysis.links.deaths import ability_key, summoning_sick
from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree, tag_of
from mtg_utils._card_ir.crosswalk.reads import ability_cost, iter_cost_leaves, memo_on
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board

HAND, END, TAP = "hand", "ends", "tap"
#: The key the uses of a card from the hand that get the rest share.
_THE_REST_FROM_HAND = "rest:hand"
#: The keys under which abilities of a face are alternatives (``impact.sum_key``).
_SHARED = ("use", "ends", "alt:", "hand:")


# ── What a line takes of a copy ──────────────────────────────────────────────


def takes(tree: ConceptTree, index: int) -> str:
    """What a use of the unit takes of its card's one copy: :data:`HAND`, :data:`END`,
    :data:`TAP`, or ``""`` for nothing another line needs. A card plotted or foretold
    (CR 702.170a, 702.143a) is cast later, so that takes nothing: only one discarded for
    its own ability is gone. Nor does what returns the permanent to its owner's hand end
    it: it is cast, and returned, again."""
    unit = tree.units[index]
    if unit.origin != "ability" or unit.kind != "Activated":
        return ""
    cost = getattr(unit.node, "cost", None)
    key = ability_key(tree, index, unit).rpartition("|")[2]
    if key.startswith("hand:"):
        thrown = any(tag_of(leaf) == "Discard" for leaf in iter_cost_leaves(cost))
        return HAND if thrown and ability_cost(cost).spends_itself else ""
    if key == "ends" and not _comes_back(unit):
        return END
    if key.startswith("graveyard:"):
        return ""
    return TAP if ability_cost(cost).tap else ""


def _comes_back(unit: AbilityUnit) -> bool:
    """Whether the ability returns its own permanent to the hand, as its cost or by what
    it does."""
    paid = iter_cost_leaves(getattr(unit.node, "cost", None))
    return any(
        tag_of(node) in ("ReturnToHand", "Bounce")
        and "SelfRef"
        in (tag_of(getattr(node, name, None)) for name in ("target", "filter"))
        for node in (*paid, *(effect.node for effect in unit.effects))
    )


class Line(NamedTuple):
    """An ability of a card that takes something of its copy, with its count."""

    tree: ConceptTree
    index: int
    takes: str
    counted: own_counts.Use | None

    @property
    def unit(self) -> AbilityUnit:
        return self.tree.units[self.index]

    @property
    def taps(self) -> bool:
        return ability_cost(getattr(self.unit.node, "cost", None)).tap

    @property
    def by_turn(self) -> tuple[float, ...]:
        """The uses paid for, by own turn, whatever became of a "you may" in what they
        do; none where the line has no count."""
        return () if self.counted is None else tuple(self.counted.uses)

    @property
    def uses(self) -> float:
        return math.fsum(self.by_turn)


def lines_of(card: dict) -> tuple[Line, ...]:
    """The card's abilities that take something of its copy."""
    found = []
    for tree in trees_for(dict(card)):
        for index in range(len(tree.units)):
            if not (what := takes(tree, index)):
                continue
            counted = own_counts.use(card, f"{tree.name}|{index}")
            if counted is not None and counted.mark == own_counts.SILENT:
                counted = None
            found.append(Line(tree, index, what, counted))
    return tuple(found)


# ── What the counted ones leave ──────────────────────────────────────────────


def comes(card: dict) -> float | None:
    """The times a seen copy was cast, its second casts too, ``None`` where nobody
    counted it."""
    own = own_counts.of(card)
    return None if own is None else math.fsum((*own.casts, *own.again))


def _one_faced(card: dict) -> bool:
    """Whether the card is one permanent all along: of a card of two faces the casts and
    the stay are not told apart by face."""
    return len(trees_for(dict(card))) == 1


def rest(
    card: dict, board: Board, tree: ConceptTree, index: int
) -> tuple[float, ...] | None:
    """By own turn, the most uses the unit ``index`` of ``tree``, which takes something
    of ``card``'s copy and has no count, can have beside the counted ones; ``None``
    where no count says anything of it."""
    kept: dict = memo_on(tree, "_xw_the_rest", lambda _tree: {})
    key = (card.get("oracle_id"), board, index)
    if key not in kept:
        kept[key] = _rest(card, takes(tree, index), board, tree, index)
    return kept[key]


def _rest(
    card: dict, what: str, board: Board, tree: ConceptTree, index: int
) -> tuple[float, ...] | None:
    own = own_counts.of(card)
    if own is None:
        return None
    spent = [
        one
        for one in lines_of(card)
        if one.counted and (one.taps if what == TAP else one.takes == what)
    ]
    if what == HAND:
        return _spread(cast("float", left_in_hand(card, spent)), own.casts)
    if not _one_faced(card):
        return None
    if what == TAP:
        return _turns_left(card, board, tree, index, spent) if spent else None
    left = left_to_end(card, spent)
    return None if left is None else _spread(left, own.casts)


def left_in_hand(card: dict, spent: Sequence[Line] | None = None) -> float | None:
    """The copies of ``card`` seen that are neither cast nor thrown away from the hand
    by a counted line, ``None`` where its casts are not counted."""
    own = own_counts.of(card)
    if own is None:
        return None
    if spent is None:
        spent = [one for one in lines_of(card) if one.takes == HAND and one.counted]
    return max(0.0, 1 - math.fsum(own.casts) - math.fsum(one.uses for one in spent))


def left_to_end(card: dict, spent: Sequence[Line] | None = None) -> float | None:
    """The copies of ``card`` that left play by none of its counted ends: what the casts
    leave after those and the copies still out as the game ends; ``None`` where neither
    is counted."""
    if spent is None:
        spent = [one for one in lines_of(card) if one.takes == END and one.counted]
    cast, still = comes(card), own_counts.still_out(card)
    if cast is None or not _one_faced(card) or (still is None and not spent):
        return None
    return max(0.0, cast * (1 - (still or 0)) - math.fsum(one.uses for one in spent))


def taps_beside_mana(card: dict, face: str) -> dict[int, float]:
    """By own turn, how often a seen copy of ``card`` was used by the counted abilities
    of ``face`` that tap the permanent for their price (CR 107.5): what its mana, which
    the log hardly ever lists, does not get."""
    spent: dict[int, float] = {}
    for one in lines_of(card):
        if one.tree.name != face or not one.taps:
            continue
        for turn, count in enumerate(one.by_turn, start=1):
            if count:
                spent[turn] = spent.get(turn, 0.0) + count
    return spent


def _by_turn(spent: Sequence[Line]) -> tuple[float, ...]:
    most = max(len(one.by_turn) for one in spent)
    padded = [(*one.by_turn, *(0.0,) * (most - len(one.by_turn))) for one in spent]
    return tuple(map(math.fsum, zip(*padded, strict=True)))


def _spread(left: float, casts: Sequence[float]) -> tuple[float, ...]:
    """``left`` over the own turns the card is cast on."""
    every = math.fsum(casts)
    if not every:
        return ()
    return tuple(max(0.0, left) * n / every for n in casts)


def _could_tap(
    card: dict, board: Board, tree: ConceptTree, index: int
) -> dict[int, float]:
    """By own turn, how often a seen copy is out and able to pay the line's tap: over
    the stay its number reads, a source of mana's its own."""
    from mtg_utils._analysis.links.impact import printed_value, stays_as, turn_weights
    from mtg_utils._analysis.links.mana_impact import stay_of_a_source
    from mtg_utils._analysis.links.ways import as_cast

    unit = tree.units[index]
    wait = 1 if summoning_sick(tree, unit) else 0
    stays = stay_of_a_source(card) if _makes_mana(unit) else stays_as(card)
    on = as_cast(card, board)
    return dict(turn_weights(printed_value(card), on, stays, wait))


def _makes_mana(unit: AbilityUnit) -> bool:
    return any(tag_of(effect.node) == "Mana" for effect in unit.effects)


def _turns_left(
    card: dict, board: Board, tree: ConceptTree, index: int, spent: Sequence[Line]
) -> tuple[float, ...]:
    could = _could_tap(card, board, tree, index)
    taken = dict(enumerate(_by_turn(spent)))
    last = max(could, default=0)
    return tuple(
        max(0.0, could.get(turn, 0.0) - taken.get(turn - 1, 0.0))
        for turn in range(1, last + 1)
    )


def beside_the_counted[L](
    card: dict, link: L, tree: ConceptTree, index: int, board: Board
) -> L:
    """``link``, of a line without a count, with the rest the card's counts leave it on
    it (``own_use``, marked ``own_counts.REST``; ``own_counts.KIND``, at no use, for a
    creature given up whose uses the log gives no id); ``link`` itself where they say
    nothing of it: a mana ability is read by turn in ``mana_impact``, and a line that
    has a count is no rest, whatever link of it does not read the count (what it hands
    to a token)."""
    if not takes(tree, index) or not own_counts.is_logged(tree.units[index]):
        return link
    counted = [(one.tree.name, one.index) for one in lines_of(card) if one.counted]
    if (tree.name, index) in counted:
        return link
    left, mark = rest(card, board, tree, index), own_counts.REST
    own = own_counts.of(card)
    if own is None:
        return link
    if left is None:
        if takes(tree, index) != END or not tree.is_type("Creature"):
            return link
        # given up, at no rate anybody counted: nothing, and unsized with its word
        left, mark = (), own_counts.KIND
    unit = f"{tree.name}|{index}"
    use = own_counts.Use(left, own.copies, mark, unit=unit)
    return replace(cast("Any", link), own_use=use)


# ── The sum over a card's lines ──────────────────────────────────────────────


def counted_line(link: object) -> str:
    """Which count of its card ``link`` reads (``own_counts.where_read``), by its unit
    and the uses that are the unit's; ``""`` where none does, and for a count that is
    only a lower bound. A reading the count merely caps is no more than was logged, so
    it is a share of the same copies too."""
    own = getattr(link, "own_use", None)
    capped = (own_counts.CEILING, own_counts.PRINTED_ONLY)
    if own is None or not (own.holds or own.mark in capped):
        return ""
    return f"{own.unit}:{own.uses}"


def sum_keys(
    scored: Sequence[tuple[Any, Any]], key_of: Callable[[object], tuple[str, str]]
) -> list[tuple[str, str]]:
    """The face and the key each link of ``scored`` is summed under, ``key_of`` being
    ``impact.sum_key``. A line the log counted is a share of the copies, and so is what
    any other counted line did: it stands under a key of its own, whatever one use of
    either takes, and is nobody's alternative (G769 (3)). So are two events of one line
    ("When enchanted creature becomes tapped or is dealt damage, destroy it"): each
    holds its share of the line's count, and together they are all of it. A use from the
    hand that gets what the casts leave is added to them, the best of several.

    Two stay where they were. What a counted line hands to another permanent, itself
    uncounted (backup, CR 702.165a), is a second reading of the line: on its face an end
    is still weighed against it. The one creature an Aura is on is taken once."""
    keys = [key_of(link) for _got, link in scored]
    marks = [counted_line(link) for _got, link in scored]
    several: dict[str, set[str]] = {}
    handed: set[str] = set()
    for (_got, link), (face, _ability), mark in zip(scored, keys, marks, strict=True):
        if mark:
            several.setdefault(face, set()).add(mark)
        elif str(getattr(link, "delivery", "")) == "granted:activated":
            handed.add(face)

    def key(face: str, ability: str, mark: str, *, rest: bool) -> str:
        alone = len(several.get(face, ())) == 1
        weighed = ability == "ends" and face in handed
        if mark and (not alone or (ability.startswith(_SHARED) and not weighed)):
            return f"counted:{mark}|{ability}"
        return _THE_REST_FROM_HAND if ability.startswith("hand:") and rest else ability

    return [
        (face, key(face, ability, mark, rest=_gets_the_rest(link)))
        for (_got, link), (face, ability), mark in zip(scored, keys, marks, strict=True)
    ]


def _gets_the_rest(link: object) -> bool:
    own = getattr(link, "own_use", None)
    return own is not None and own.mark == own_counts.REST


# ── The account of one permanent ─────────────────────────────────────────────

ONE_COPY, ONE_TAP = "one copy", "one tap"
#: A named share of a copy.
_Share = tuple[str, float]


class Account(NamedTuple):
    """What the lines of a card take of its one copy (``of``: the copy itself, or its
    tap a turn), beside what there is of it."""

    of: str
    #: What there is (a copy seen, its casts, the turns it could tap), and its name.
    has: float
    name: str
    #: What is counted: each line's uses, the casts beside a card thrown away, the
    #: copies still out as the game ends.
    counted: tuple[_Share, ...]
    #: The lines nobody counted, and what they get at most, the better one alone.
    others: tuple[str, ...]

    @property
    def taken(self) -> float:
        return math.fsum(share for _name, share in self.counted)

    @property
    def said(self) -> str:
        """The account in one line, as the value readout prints it."""
        words = f"not counted: best of {len(self.others)}"
        if not self.counted:
            return f"{self.of}: {words}"
        shares = [f"{name} {share:.2f}" for name, share in self.counted]
        if self.others:
            names, left = " or ".join(self.others), max(0.0, self.has - self.taken)
            several = f" ({words})" if self.others[1:] else ""
            shares.append(f"{names} at most {left:.2f}{several}")
        return f"{self.of}: {self.name} {self.has:.2f} = {' + '.join(shares)}"


def _deed(one: Line) -> str:
    """The line in a word or two: the mana it asks and what it does first."""
    mana = ability_cost(getattr(one.unit.node, "cost", None)).mana
    does = next((str(tag_of(effect.node)) for effect in one.unit.effects), "")
    words = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", does).lower()
    return f"{{{mana}}} {words}" if mana else words


def _account(
    of: str, has: float, name: str, lines: Sequence[Line], beside: Sequence[_Share] = ()
) -> Account | None:
    """The account of ``lines`` over the ``has`` there is, some of it taken ``beside``
    them; ``None`` where no line takes any, or one nobody counted has it to itself."""
    counted = tuple((_deed(one), one.uses) for one in lines if one.counted)
    # the mana of a permanent is one number, whichever of its lines makes it
    named = {
        "mana" if _makes_mana(one.unit) else _deed(one): None
        for one in lines
        if not one.counted
    }
    others = tuple(named)
    if not lines or not (counted or beside or others[1:]):
        return None
    return Account(of, has, name, (*counted, *beside), others)


def accounts(card: dict, board: Board) -> tuple[Account, ...]:
    """The accounts of ``card``'s one copy on a board that reads own counts: thrown away
    from the hand beside its casts, given up from the battlefield, tapped. None for a
    card of two faces, whose casts and stay no count tells apart by face."""
    if not board.own_counts or not _one_faced(card):
        return ()
    own, every = own_counts.of(card), lines_of(card)
    thrown = [one for one in every if one.takes == HAND]
    ends = [one for one in every if one.takes == END]
    # a line that ends the card takes its last tap: no choice between the two
    taps = [one for one in every if one.takes == TAP]
    if taps:
        taps += [one for one in ends if one.taps and one.counted]
    casts = () if own is None else (("cast", math.fsum(own.casts)),)
    came, still = comes(card) or 0.0, own_counts.still_out(card)
    out = () if still is None else (("still out", came * still),)
    turns = max(
        (
            math.fsum(_could_tap(card, board, one.tree, one.index).values())
            for one in taps
        ),
        default=0.0,
    )
    found = (
        _account(ONE_COPY, 1.0, "seen", thrown, casts),
        _account(ONE_COPY, came, "cast", ends, out),
        _account(ONE_TAP, turns, "turns it could tap", taps),
    )
    return tuple(one for one in found if one is not None)
