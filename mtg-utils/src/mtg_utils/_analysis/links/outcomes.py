"""Exclusive outcomes of one ability, shared by the link families.

Some abilities have outcomes of which only one happens: a die's results table
(CR 706.3a: each row "means "If the result was in this range, [effect].""), a
coin flip's win or loss (CR 705.2), a vote's choices (CR 701.38a), a mode
chosen at random, or an "instead" (CR 614.1a: a replacement effect) or
"otherwise" that swaps one effect for another. The owner's ruling R13 of
2026-12-02 weighs such outcomes by their chances and never adds them; the
ruling "a ruling reaches its reason" carries it to every number (ADR-0070's
amendment "either/or outcomes: the shared fact and the shared weighing").

* :class:`Branch` — one outcome a link sits in, read off its terms record
  (``terms.Outcome``) by the one conversion ``legacy.branches``: the
  card-draw, mana and leave links carry them as their ``branch`` fact
  (``DrawLink.branch``, ``ManaLink.branch``, ``DeathLink.branch``),
  outermost first.
* :func:`other_arm` — whether two links sit in different arms of one group
  (each arm its own link: ``deaths``' restated "it", ``mana``'s searches);
  :func:`decides` — whether a search takes its outcomes from the put that
  decides where its cards go (``draws``, ``mana``).
* :func:`arm_chance` — the chance one link in an outcome is worth, by its
  kind; :func:`combine` — links that resolve together, their outcomes'
  arms added at those chances (or the best, or the smaller, where no chance
  is read), the links in no outcome combined by the family's ``together``.

The card-draw number weighs them (``links.draw_impact``, ``together``
:func:`add`); the removal and mana numbers weigh the kinds each reads
(``impact.WEIGHED``, ``mana_impact.WEIGHED``: ``impact.outcomes_weighed``,
``together`` max, the best of the links that resolve together; a mode chosen
at random since either/or outcomes' S3, a die's rows since S4, an "otherwise"
since S5, a vote since S6, a coin flip since S7), each arm's chance already
in its link's worth (``reads_its_share``).

This module imports no link module and not the record (``links.terms``): the
numbers that will weigh outcomes import it, and reach the record only through
the link modules (``test_links_terms``' import-graph test). So the conversion
from the record lives with the families' other record reads, in
``links.legacy``.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Sequence
from typing import NamedTuple, Protocol

from mtg_utils._analysis.links import card_kinds as ck

#: A group's name: the terms record's key (``terms.TermsKey``, a named tuple
#: of these: the face, the unit's origin and index, the field path).
GroupKey = tuple[str, str, int, tuple[str | int, ...]]


class Branch(NamedTuple):
    """One exclusive outcome of an ability a link sits in (its terms record's
    :class:`terms.Outcome`, over the shared read ``reads.effect_arms``): links
    in different arms of one group never resolve together."""

    #: The group: the terms record's key (``terms.TermsKey``, a
    #: :data:`GroupKey`: the face, the unit's origin and index, the field
    #: path) of the node the outcomes branch at (the roll, the flip, the vote,
    #: the instruction an "instead" or "otherwise" hangs on), so a group is
    #: one across the links of every family and unique across a card's
    #: abilities. An "if you win" written as a condition, whose group the
    #: record does not type, takes its ability's key. A key by position,
    #: never an ``id()``, and no ``Terms`` object: plain strings and numbers,
    #: a value a link fact (and a persisted sidecar) may hold.
    group: GroupKey | None
    #: ``die`` | ``flip`` | ``won`` | ``vote`` | ``labels`` | ``random`` |
    #: ``instead`` | ``otherwise`` | ``if_not`` (``terms.OutcomeKind``).
    kind: str
    #: Which outcome: a row's, choice's or mode's index, ``win_effect`` /
    #: ``lose_effect``, ``taken`` / ``rest``, ``won``.
    arm: str
    #: How many outcomes the group has.
    arms: int
    #: The outcome's chance by the rules where the tree fixes it (a plain
    #: die's row, CR 706.1a; a coin flip, each flip, CR 705.1; a mode at random),
    #: else ``None``.
    share: float | None
    #: For ``instead`` / ``otherwise``: whether its condition is the
    #: controller's own (``reads.condition_owned``).
    own: bool
    #: How many times the outcome is drawn, the arm it gives resolving each
    #: time: several coin flips at once (``reads.flip_count``), else 1.
    times: int = 1
    #: For ``instead`` / ``otherwise`` / ``if_not``: whether the arm its
    #: condition gives is settled on every use the number counts (``True``
    #: always, ``False`` never: a cast from the hand, a free decline of your
    #: own), ``None`` a condition (``reads.ExclusiveArm.held``).
    held: bool | None = None
    #: For a vote (and friend or foe): who votes or labels (``terms.Voters``:
    #: ``each_player``, ``opponents``, ``controller``), else ``""``.
    voters: str = ""
    #: For a vote (and friend or foe): the card's tie rule
    #: (``terms.TieRule``: ``arm`` where a tie goes to one outcome, ``each_tied``
    #: where every tied outcome happens, ``none``), else ``""``.
    tie_rule: str = ""
    #: For a vote whose tie rule names an outcome: that outcome's arm.
    tie_arm: str | None = None
    #: For an ``instead``: what its condition asks the target to be, as narrowing
    #: tokens (``deaths._narrowing``), where it asks about the target.
    narrows: tuple[str, ...] = ()
    #: For the ``rest`` of an ``otherwise``: the card types its condition asks of the
    #: card just looked at off a library ("If it's a land card, ... Otherwise, put it
    #: into your hand"), whose chance is a deck's own (:func:`arm_value`).
    asks: tuple[str, ...] = ()
    #: How often its condition holds, where a file counts it (``gates.settled``).
    counted: float | None = None


def other_arm(one: Sequence[Branch], two: Sequence[Branch]) -> bool:
    """Whether two links sit in different arms of one group of exclusive
    outcomes (each its ``branch``): only one of them resolves, so neither
    restates the other ("instead" is a replacement effect: the event it
    replaces never happens, CR 614.1a, 614.6; Galvanic Blast's "deals 4
    damage instead" is a way of its own beside its 2 damage)."""
    arms = {head.group: head.arm for head in one}
    return any(head.group in arms and arms[head.group] != head.arm for head in two)


def decides(search: Sequence[Branch], put: Sequence[Branch]) -> bool:
    """Whether a search takes its outcomes from the put that decides where its
    cards go (``search`` and ``put`` each its ``branch``): where the put sits
    in exclusive outcomes and the search in none ("Any opponent may have you
    put that card into your hand. If no player does, …" — Distant Memories),
    or the put in another arm of a group the search sits in ("then shuffle
    and put that card on top. If you control a Dragon, put that card onto the
    battlefield tapped instead" — Embermouth Sentinel: the record files the
    search with the put on top, its land arrives by the put onto the
    battlefield)."""
    return bool(put) and (not search or other_arm(search, put))


# ── the shared weighing ────────────────────────────────────────────────────────

#: The origin a link's ``instruction`` has in a spell with no modes
#: (``terms.place_of``): its lines are one use, whatever units phase makes of them.
LINE = "line"
#: The exclusive outcomes a condition picks between (:attr:`Branch.kind`): the
#: arm its condition gives (``taken``) and the rest.
CONDITIONED: frozenset[str] = frozenset({"instead", "otherwise", "if_not"})


class Branched(Protocol):
    """A link of any family: what :func:`combine` reads of it."""

    @property
    def branch(self) -> tuple[Branch, ...]: ...


def taken(branch: tuple[Branch, ...]) -> Branch | None:
    """The innermost "instead", "otherwise" or "if you don't" whose arm its
    condition gives (``taken``) a link sits in, its condition one the use
    counted does not settle (:attr:`Branch.held` ``None``), else ``None``. A
    link in it reads the condition's value with its own condition, once (the
    card-draw number's ``delivered_share``), so :func:`arm_chance` gives that
    arm 1."""
    for one in reversed(branch):
        if one.kind in CONDITIONED and one.arm == "taken":
            return one if one.held is None else None
    return None


def arm_value(branch: Branch, value: float) -> float:
    """The chance of the arm an "instead", "otherwise" or "if you don't"
    condition gives: the one condition ``value``, or where the arm is settled
    on every use counted (:attr:`Branch.held`: a condition on the zone the
    card was cast from, which the cast counted, from the hand, meets always or
    never; an "if you don't" that is the controller's free choice of
    outcome) 1 or 0. One that asks what the card looked at is (:attr:`Branch.asks`)
    has the share of a deck's cards that are."""
    if branch.asks:
        return ck.off_the_top(branch.asks)
    if branch.held is None:
        return value
    return 1.0 if branch.held else 0.0


def weighed(branch: Branch, *, reads_its_own_doing: bool) -> bool:
    """Whether a link in the arm of a conditioned outcome its condition does
    not give (``rest``) is weighed by the rest of the condition's value: yes,
    save in an "if you don't" a link that already reads the doing it asks
    about at a value of its own (``reads_its_own_doing``, each family's: card
    draw's another player's decision, a play at its window's share, a dig's
    keep), counted at that value, not weighed twice."""
    return branch.kind != "if_not" or not reads_its_own_doing


def arm_chance(
    branch: Branch, *, value: float, reads_its_own_doing: bool = False
) -> float:
    """The chance a link in the outcome ``branch`` names is worth, as its
    group adds its arms (:func:`combine`; the owner's ruling R13 of
    2026-12-02): in a conditioned outcome, the arm its condition gives 1 (its
    condition is read with the link's own: :func:`taken`) and the rest the
    rest of that arm's chance (:func:`arm_value`, unless :func:`weighed` says
    the link reads it itself); a die's row, a coin flip's outcome or a mode
    chosen at random its share by the rules (:attr:`Branch.share`: CR
    706.1a, 705.1), each time it is drawn (:attr:`Branch.times`, the flips
    drawn at once, R16, :func:`combine` multiplies in). A group whose arms
    are not added (friend or foe, a vote, outcomes no chance is read for)
    weighs none: :func:`combine` takes the best or the smaller, so a link in
    one reads 1 (a die with a modifier or several dice, R13's "the smaller
    outcome", no share). An "if you don't" whose first arm another family counts reads
    what that arm leaves (``gates.missed``, set as :attr:`Branch.counted`)."""
    if branch.kind == "if_not" and branch.arm == "taken" and branch.counted is not None:
        return branch.counted
    if branch.kind in CONDITIONED:
        if (
            branch.arm == "taken"
            or free_decline(branch)
            or not weighed(branch, reads_its_own_doing=reads_its_own_doing)
        ):
            return 1.0
        return 1 - arm_value(branch, value)
    return 1.0 if branch.share is None else branch.share


def free_decline(branch: Branch) -> bool:
    """Whether ``branch`` is an "if you don't" after the controller's own
    free option (:attr:`Branch.held` ``True``: ``reads.free_decline``): which
    outcome comes is the controller's free choice, read as the outcome best
    for the thing counted (the owner's ruling FREE-DECLINE of 2026-12-02, "An
    "if you don't" after the controller's own free option is no condition";
    the glossary's "Free choice": "declining an option. The number reads the
    outcome that is best for the thing it counts"): each arm whole, the best
    of them taken (:func:`_group`), never the two added."""
    return branch.kind == "if_not" and branch.held is True


def turned_down(link: object) -> bool:
    """Whether ``link`` is what comes where ANOTHER player turns an offer down ("Target
    opponent may sacrifice a permanent. If they don't, they lose 2 life and you draw a
    card"): the condition it waits for is their choice itself, one question (CR 608.2d),
    never the choice and then the condition."""
    offers = getattr(link, "opponent_decides", False)
    arms = getattr(link, "branch", ())
    return offers and any((a.kind, a.arm) == ("if_not", "taken") for a in arms)


def forced_arm(branch: Branch, opponents: int | None) -> str | None:
    """The outcome of a vote its controller forces on a board of one opponent
    (the owner's vote ruling, the seventh grilling: "on a two-player board it
    reads the outcome the controller can force with their own vote and the
    card's stated tie rule, and the smaller outcome where the card states
    none"): where each player votes (CR 701.38a: "each player, starting with
    a specified player and proceeding in turn order, chooses one of those
    choices") and the card names the outcome a tie gives, the controller's
    vote for it gives it, whatever the other player votes (the same vote is
    more votes, the other a tie). ``None`` on a board of more opponents, for
    a vote the controller has no vote in or whose tie rule names no one
    outcome, and for every other kind: :func:`combine` takes the smaller."""
    if branch.kind != "vote" or opponents != 1:
        return None
    if branch.voters == "each_player" and branch.tie_rule == "arm":
        return branch.tie_arm
    return None


def never(
    branch: Branch, opponents: int | None, arms_with: Collection[str] = ()
) -> bool:
    """Whether the outcome ``branch`` names is read as never coming on a board
    of ``opponents`` opponents: a vote's outcome other than the one its
    controller forces (:func:`forced_arm`: on a board of one opponent, their
    own vote and the card's tie rule), and every outcome of a vote the
    controller forces none of (on a board of more opponents the side they
    outvote: the vote ruling's smaller outcome, :func:`_group`), save where
    each of the vote's outcomes is among ``arms_with``, the arms of its group
    a link of the same reading sits in: then whichever outcome comes carries
    one, and none is never (the coordinator's ruling G76 of 2026-12-06, under
    the owner's delegation: "For a row's label, a vote's arm is "never" only
    where the outcome the rulings read does not remove"). The one test the
    numbers' weighing and the rows' labels both read (the owner's ruling G64
    of 2026-12-06: "A row's label follows the either/or rulings where they
    read an outcome as never happening"; ``labels.removes_for_a_row``). A
    coin flip's, a die's, a mode chosen at random and a label the controller
    gives do happen: never ``False``."""
    if branch.kind != "vote":
        return False
    forced = forced_arm(branch, opponents)
    if forced is not None:
        return branch.arm != forced
    return len(set(arms_with)) < branch.arms


def _never(_link: object) -> bool:
    return False


def add(parts: list[float]) -> float:
    """``parts`` added one after another from 0.0, as card draw always added
    them: Python's ``sum`` of floats compensates its rounding (Python 3.12),
    which moves a number in its last digit (Cryptic Annelid's three scries)."""
    total = 0.0
    for part in parts:
        total += part
    return total


def combine[L: Branched](
    items: Sequence[tuple[float, L]],
    *,
    value: float,
    together: Callable[[list[float]], float] = add,
    reads_its_own_doing: Callable[[L], bool] = _never,
    found: Callable[[L], float] = _never,
    reads_its_share: Callable[[L], bool] = _never,
    opponents: int | None = None,
    depth: int = 0,
) -> float:
    """The worth of links that resolve together, each ``(worth, link)``,
    their exclusive outcomes (``branch``, outermost first) weighed by
    chance, never added (the owner's ruling R13 of 2026-12-02): the links in
    no outcome at ``depth`` and each group of outcomes there (:func:`_group`)
    combined by ``together`` (card draw adds them: :func:`add`), each arm the
    same way one level in. ``value`` is the one condition value;
    ``opponents`` the board's, which a vote is read against
    (:func:`forced_arm`); the hooks are a family's: a link that reads the
    doing an "if you don't" asks about at a value of its own
    (:func:`weighed`), one read as found, so the "if you don't" asking about
    it gives nothing (card draw's dig), and one whose worth already carries
    its arm's chance (the removal and mana numbers', read in
    ``impact._chance`` and ``mana_impact.link_mana``), so its arm is added at
    no chance again."""
    parts: list[float] = []
    groups: dict[GroupKey | None, dict[str, list[tuple[float, L]]]] = {}
    for got, link in items:
        if len(link.branch) <= depth:
            parts.append(got)
            continue
        one = link.branch[depth]
        groups.setdefault(one.group, {}).setdefault(one.arm, []).append((got, link))
    for arms in groups.values():
        parts.append(
            _group(
                arms,
                value=value,
                together=together,
                reads_its_own_doing=reads_its_own_doing,
                found=found,
                reads_its_share=reads_its_share,
                opponents=opponents,
                depth=depth,
            )
        )
    return together(parts) if parts else 0.0


def _group[L: Branched](
    arms: dict[str, list[tuple[float, L]]],
    *,
    value: float,
    together: Callable[[list[float]], float],
    reads_its_own_doing: Callable[[L], bool],
    found: Callable[[L], float],
    reads_its_share: Callable[[L], bool],
    opponents: int | None,
    depth: int,
) -> float:
    """One group of exclusive outcomes, its links by arm (an arm with no
    counted link worth nothing): an "if you don't" after the controller's own
    free option the better arm (:func:`free_decline`); an "instead",
    "otherwise" or "if you don't" its two arms added, the links of an arm
    that share an :func:`arm_chance` combined and then taken at it, and an
    "if you don't" after a link read as found that link's arm alone (after one
    found by chance, its own arm as often as that misses); a die's
    rows, a coin flip's win and loss and a mode chosen at random added, each
    arm at its links' :func:`arm_chance` (at none again where its links read
    their share themselves, ``reads_its_share``), times the draws
    (:attr:`Branch.times`); friend or foe the controller's own choice, the
    best label for them, as a spell's modes (R16); a vote, and outcomes no
    chance is read for (a die with a modifier, several dice, flips until a
    loss), the smaller (stated)."""

    def inner(pairs: list[tuple[float, L]]) -> float:
        return combine(
            pairs,
            value=value,
            together=together,
            reads_its_own_doing=reads_its_own_doing,
            found=found,
            reads_its_share=reads_its_share,
            opponents=opponents,
            depth=depth + 1,
        )

    heads = {name: pairs[0][1].branch[depth] for name, pairs in arms.items()}
    head = next(iter(heads.values()))
    if head.kind in CONDITIONED:
        rest = arms.get("rest", [])
        finds = max((float(found(link)) for _got, link in rest), default=0.0)
        if head.kind == "if_not" and finds:
            # as often as the card was not there: never, where it is read as found
            missed = (1 - finds) / arm_value(head, value)
            return inner(rest) + missed * inner(arms.get("taken", []))
        if free_decline(head):
            # the controller's own choice of outcome: the best for the thing
            # counted, each arm whole (an arm with no link worth nothing)
            values = [inner(pairs) for pairs in arms.values()]
            return max(values) if len(values) >= head.arms else max(*values, 0.0)
        # the links that share a chance are combined first, then weighed at
        # it (:func:`arm_chance`): card draw's sums before the weighing moved
        # here, in their order (a link at a time moves Once and Future's
        # number in its last digit)
        kept: list[tuple[float, L]] = []
        rated: list[tuple[float, L]] = []
        for pair in rest:
            own = reads_its_own_doing(pair[1])
            # a link whose worth already carries the rest of the condition's
            # value (the removal and mana numbers': ``reads_its_share``) is
            # taken as it is, never weighed twice
            rate = weighed(head, reads_its_own_doing=own) and not reads_its_share(
                pair[1]
            )
            (rated if rate else kept).append(pair)
        weight = 1 - arm_value(head, value)
        return inner(arms.get("taken", [])) + inner(kept) + weight * inner(rated)
    if head.kind != "vote" and all(h.share is not None for h in heads.values()):
        return head.times * sum(
            (
                1.0
                if all(reads_its_share(link) for _got, link in pairs)
                else arm_chance(heads[name], value=value)
            )
            * inner(pairs)
            for name, pairs in arms.items()
        )
    if forced_arm(head, opponents) is not None:
        # one opponent: the outcome the controller's own vote forces, every
        # other one never coming (:func:`never`)
        return inner(
            [
                pair
                for name, pairs in arms.items()
                if not never(heads[name], opponents)
                for pair in pairs
            ]
        )
    values = [inner(pairs) for pairs in arms.values()]
    complete = len(values) >= head.arms
    if head.kind == "labels":
        largest = max(values)
        return largest if complete else max(largest, 0.0)
    smallest = min(values)
    return smallest if complete else min(smallest, 0.0)
