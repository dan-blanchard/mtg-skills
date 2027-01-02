"""The graveyard-moves number: the cards a card moves out of graveyards, or keeps
from them, over a game, per seen copy, in CARDS (``links.graveyard_moves``).

The owner's decision of 2026-12-15 ("THE ZONE MOVES: THREE DECISIONS", item 3):
graveyard hate's number counts the cards it removes from an opponent's graveyard,
events on the measured graveyard supply; its WORTH is stated and counted apart. So
this number is in cards and states no worth.

Its parts, kept apart (:class:`Cards`):

* THEIRS — cards removed from opponents' graveyards (a target player's and any
  graveyard's read as an opponent's: an aimed use), added over the opponents a use
  reaches ("each opponent", the life number's ``reach``);
* YOURS — cards your own effects move out of your graveyard (a cost's exile is the
  terms record's payment: no link, so no number).

Every graveyard's ("exile all graveyards", "each player", a symmetric replacement)
is THEIRS over the opponents PLUS YOURS (the coordinator's G181 on odd offer 2: a
symmetric hate's cost to you in the same units).

A one-card link moves one card (the most, for "up to N"), never more than the
graveyard holds on its turn; a whole-graveyard link the graveyard's accumulated size
on its turn: the board's measured flow of cards reaching a graveyard a round
(``Board.graveyard_per_turn``) summed over your turns so far. A repeating link's uses
deplete the graveyard they take from: a use takes at most what the earlier uses of
the same link left (a whole-graveyard exile empties it; Séance's upkeeps); a Saga's
later chapter exiling the graveyard an earlier chapter of the card exiled takes only
what arrived since (Death in Heaven). A continuing
replacement (CR 614.6: Rest in Peace, Leyline of the Void) counts the cards that would
have reached the graveyards it covers each round it is out. How often a link is used
is the life number's machinery (``life_impact.uses`` over ``impact.use_turns`` and
``impact.paced``, the count-once ceiling ``life_impact.reading``, its chance
``life_impact.chance``); a card's links are summed by the shared rule
(``impact.best_by_ability``), save that an ability that ends the card (sacrifice or
exile it) is ADDED to the others, which come before it (the coordinator's G181 on
odd offer 5: Relic of Progenitus' {T} exile, Soul-Guide Lantern's enters trigger,
Scrabbling Claws), the best one of several such abilities.

The graveyard input is MEASURED for YOUR graveyard (E25 on limited by turn; E24 on
Brawl and Commander, fit) and CARRIED where it is read for an opponent's or every
player's: your graveyard's rate read for theirs (:func:`input_status`); the output
says so (:attr:`GraveyardMoved.status`).

Nothing reads this number yet.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, NamedTuple, cast

from mtg_utils._analysis.card_reads import whole
from mtg_utils._analysis.links import own_counts, taken_together
from mtg_utils._analysis.links.creature_body import GRAVE
from mtg_utils._analysis.links.graveyard_moves import (
    GraveyardLink,
    card_graveyard_links,
)
from mtg_utils._analysis.links.impact import (
    Board,
    _figure,
    arrival_profiles,
    best_by_ability,
    printed_value,
    stays_as,
    sum_key,
    turn_weights,
)
from mtg_utils._analysis.links.life_impact import chance, reading, uses

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from mtg_utils._analysis.links.life import LifeLink


class Cards(NamedTuple):
    """Cards moved out of graveyards or kept from them, by whose graveyard:
    :attr:`theirs` (added over the opponents reached), :attr:`yours`."""

    theirs: float = 0.0
    yours: float = 0.0

    def __add__(self, other: object) -> Cards:  # type: ignore[override]
        if not isinstance(other, Cards):
            return NotImplemented
        return Cards(*(a + b for a, b in zip(self, other, strict=True)))

    def times(self, by: float) -> Cards:
        return Cards(*(a * by for a in self))

    @property
    def worth(self) -> float:
        """The scalar a choice among alternatives is made by (a card's modes, its
        faces): the cards moved, every part (no worth of a card is stated
        here)."""
        return self.theirs + self.yours


@dataclass(frozen=True)
class GraveyardMoved:
    """A card's cards moved over a game, per seen copy (:class:`Cards`' parts),
    the most opponents one counted use reaches, the links counted 0 with why,
    and how the graveyard input stands for the links counted
    (:func:`input_status`: ``measured`` where every one reads your own
    graveyard, ``carried`` where any reads your graveyard's flow for an
    opponent's; empty with none counted)."""

    theirs: float = 0.0
    yours: float = 0.0
    reach: int = 0
    left: tuple[tuple[str, str], ...] = ()
    status: str = ""


#: Why a link counts 0: the card's own fate, no graveyard's.
NO_SIDE = "unsized: a graveyard the link names no side for"
#: Why a replacement counts 0: it catches a kind of card the board has no flow
#: for (a colour, an instant or sorcery card, a token).
NO_FLOW = "unsized: a replacement of a kind of card no board flow measures"

#: Why a link counts 0: another player's own optional exile, the price of
#: something the ability's other effect refuses them (``their_own_cost``: the
#: coordinator's G181 on odd offer 4).
THEIR_COST = "no number: another player's own price (their_own_cost)"

#: The narrowing tokens that only say the object is a card (no kind).
_OF_A_CARD: frozenset[str] = frozenset({"RepresentedByCard"})


#: The cards of a graveyard by kind: the key its mean is counted by, the keys inside
#: that one which are apart, and the core types its cards have.
_LYING: tuple[tuple[str, tuple[str, ...], frozenset[str]], ...] = (
    ("creature", (), frozenset({"Creature"})),
    ("land", (), frozenset({"Land"})),
    (
        "permanent",
        ("creature", "land"),
        frozenset({"Artifact", "Enchantment", "Planeswalker", "Battle"}),
    ),
    ("spells", (), frozenset({"Instant", "Sorcery"})),
)

#: What a price buys that turns its card over (``GraveyardLink.then``).
_TURNS = "Transform"


def _flow(link: GraveyardLink, board: Board) -> tuple[float, ...] | None:
    """The per-round flow a replacement catches: every card reaching a graveyard
    (``Board.graveyard_per_turn``) where it names no kind; a player's creatures
    dying (``Board.your_deaths``) where it names creatures alone ("If a creature
    an opponent controls would die, exile it instead"; a lower bound for "a
    creature card … from anywhere"); ``None`` for any other kind."""
    if not link.what and not set(link.narrowed) - _OF_A_CARD:
        return board.graveyard_per_turn
    if link.what == ("Creature",) and not set(link.narrowed) - _OF_A_CARD:
        return board.your_deaths
    return None


#: The link's side by whose graveyard: an opponent's (a target player's and any
#: graveyard's aimed at one), your own, every player's (``both``: theirs over the
#: opponents plus yours).
_SIDES: dict[str, str] = {
    "theirs": "theirs",
    "target_player": "theirs",
    "any": "theirs",
    "yours": "yours",
    "each": "both",
    "all": "both",
}


def _side(link: GraveyardLink) -> str:
    return _SIDES.get(link.zone_whose, "")


def reach(link: GraveyardLink, board: Board) -> int:
    """The opponents one use reaches: every one where it names each opponent
    (``per_player``) or every player, else one; none for your own graveyard."""
    side = _side(link)
    if side == "both":
        return board.opponents
    if side == "theirs":
        return board.opponents if link.per_player else 1
    return 0


def graveyard_size(board: Board, turn: int, since: int = 0) -> float:
    """The cards in one player's graveyard on your own turn ``turn``: the board's
    measured flow of cards reaching a graveyard a round
    (``Board.graveyard_per_turn``) over your turns so far, or over the last
    ``since`` rounds where it was emptied then."""
    first = max(1, turn - since + 1) if since else 1
    return sum(
        board.on_turn(board.graveyard_per_turn, k) for k in range(first, turn + 1)
    )


def input_status(link: GraveyardLink) -> str:
    """How the graveyard input stands for ``link`` on every board: ``measured``
    for your own graveyard (E25 on limited, E24 on Brawl and Commander),
    ``carried`` where your graveyard's rate is read for an opponent's or every
    player's."""
    return "measured" if _side(link) == "yours" else "carried"


def _values_asked(link: GraveyardLink) -> tuple[int, float]:
    """The least and the most mana value ``link`` takes a card of."""
    least, most = 0, math.inf
    for token in link.narrowed:
        kind, _, rest = token.partition(":")
        how, _, value = rest.partition(":")
        if kind == "Cmc" and value.isdigit():
            least = max(least, int(value)) if how in ("GE", "EQ") else least
            most = min(most, int(value)) if how in ("LE", "EQ") else most
    return least, most


def _creatures_up_to(most: float, turn: int) -> float | None:
    """Of the creature cards in a graveyard as own turn ``turn`` starts, the share of
    mana value ``most`` or less: those that lie there, where small ones come first
    (``graveyard_supply.json``: the chance that one of them is there beside the chance
    that any is, each read as Poisson's); ``None`` where the file has no cell."""
    from mtg_utils._analysis.links.arrivals_impact import supply_cell

    if most == math.inf:
        return 1.0
    cell = supply_cell("yours", turn)
    small = cell["share_le"].get(str(int(most)))
    if small is None or not 0 < cell["share"] < 1:
        return None
    return min(1.0, math.log(1 - small) / math.log(1 - cell["share"]))


def _milled_there(link: GraveyardLink, card: dict) -> int:
    """The cards the card's own lines have milled into that graveyard by the time
    ``link`` takes one: by the same line, or as it came."""
    from mtg_utils._analysis.links import mill_impact
    from mtg_utils._analysis.links.mill import card_mill_links

    mine = _side(link) == "yours"
    sides = mill_impact.YOURS if mine else mill_impact.THEIRS
    return sum(
        one.count or 0
        for one in card_mill_links(card)
        if one.unit == link.unit or one.delivery in ("spell", "triggered:enters")
        if one.side in sides
    )


def _of_its_kind(
    link: GraveyardLink, card: dict, board: Board, turn: int, held: float
) -> float | None:
    """Of the ``held`` cards in a graveyard on own turn ``turn``, how many are of the
    kind ``link`` takes: each kind of card by how many of it lie there
    (``body_presence.buried``), its other core types by what a deck plays, its mana
    value by the creature cards that lie there, else by what a deck plays; and of the
    cards the card itself has milled there (:func:`_milled_there`), as a deck holds
    them. ``None`` for a link that takes any card, on a board nobody counted
    (``card_kinds.stands``), and for a counted use that had to have its card to be used
    at all. A word no file answers (a colour, "that was put there this turn") takes
    nothing off."""
    from mtg_utils._analysis.links import card_kinds
    from mtg_utils._analysis.links.body_presence import buried

    asked = frozenset(link.narrowed) - _OF_A_CARD
    counted = link.own_use is not None and link.targeted and link.reach == "one"
    if counted or not (link.what or asked) or not card_kinds.stands(board):
        return None
    least, most = _values_asked(link)

    def in_a_deck(types: frozenset[str]) -> float:
        return card_kinds.played(
            lambda kinds, mv: bool(kinds & types) and least <= mv <= most
        )

    def of_a_deck(group: frozenset[str], types: frozenset[str]) -> float:
        whole = card_kinds.played(lambda kinds, _mv: bool(kinds & group))
        return in_a_deck(types) / whole if whole else 0.0

    def lying(kind: str) -> float:
        return buried(f"{GRAVE}yours:{kind}", board, max(1, turn - 1))

    there = fits = milled = 0.0
    land = card_kinds.off_the_top((card_kinds.LAND,))
    for kind, inside, group in _LYING:
        many = lying(kind) - sum(map(lying, inside))
        there += many
        every = not link.what or ("Permanent" in link.what and kind != "spells")
        types = group if every else group & frozenset(link.what)
        if not types or any(f"Non:{one}" in asked for one in group):
            continue
        milled += (
            land * (least == 0) if kind == "land" else (1 - land) * in_a_deck(types)
        )
        if kind == "land":
            share = float(least == 0)
        elif kind == "creature" and (up_to := _creatures_up_to(most, turn)) is not None:
            under = _creatures_up_to(least - 1, turn) if least else 0.0
            share = of_a_deck(group, types) if under is None else up_to - under
        else:
            share = of_a_deck(group, types)
        fits += many * max(0.0, share)
    return (held * fits / there if there else 0) + milled * _milled_there(link, card)


def _most(link: GraveyardLink, card: dict, board: Board, turn: int) -> float:
    """The most cards one use of ``link`` takes on own turn ``turn``: its printed
    number; what its text counts ("that many", X: ``how_many.bound_of``), or ONE where
    nobody answers it."""
    from mtg_utils._analysis.links.graveyard_moves import ANY_NUMBER
    from mtg_utils._analysis.links.how_many import bound_of

    if link.amount or not link.most_at:
        return link.amount or 1
    if link.most_at == ANY_NUMBER:
        return math.inf
    return max(1.0, bound_of(link.most_at, link, card, board, turn) or 1)


def _per_use(
    link: GraveyardLink, held: float, asked: float | None, most: float
) -> float:
    """The cards one use moves from one graveyard holding ``held``: a whole
    graveyard all of it, else its number (the most, for "up to N"), never more
    than the graveyard holds. ``asked``: how many there are of the kind it takes
    (:func:`_of_its_kind`), none of them perhaps (Poisson's). ``most``:
    :func:`_most`."""
    from mtg_utils._analysis.links.body_presence import mean_share

    there = held if asked is None else asked
    if link.reach == "all" or math.isinf(most):
        return there
    if asked is None:
        return min(float(most), held)
    return most * mean_share(there, round(most))


def _on_sides(link: GraveyardLink, got: float, board: Board) -> Cards:
    """``got`` cards from one graveyard as the link's sides: theirs over the
    opponents it reaches, yours, or both."""
    side = _side(link)
    if side == "yours":
        return Cards(yours=got)
    if side == "both":
        return Cards(theirs=got * reach(link, board), yours=got)
    if side == "theirs":
        return Cards(theirs=got * reach(link, board))
    return Cards()


def link_cards(
    link: GraveyardLink, card: dict, turn: int, board: Board, since: int = 0
) -> Cards:
    """The cards one use of ``link`` on your turn ``turn`` moves, by side, before
    the chance it happens (the graveyard emptied ``since`` rounds before, where
    given: :func:`graveyard_size`)."""
    held = graveyard_size(board, turn, since)
    asked = _of_its_kind(link, card, board, turn, held)
    most = _most(link, card, board, turn)
    return _on_sides(link, _per_use(link, held, asked, most), board)


def _replacement(link: GraveyardLink, card: dict, board: Board) -> Cards:
    """A continuing replacement (CR 614.6): the cards that would have reached the
    graveyards it covers, each round the card is out (``impact.turn_weights``)
    at the board's flow a round, THEIRS over the opponents plus YOURS for
    every graveyard's; times the one condition value where the record holds one
    (no delivered share: a static is no resolving effect)."""
    total = Cards()
    flows = _flow(link, board)
    if flows is None:
        return total
    for turn, weight in turn_weights(printed_value(card), board, stays_as(card)):
        total += _on_sides(link, board.on_turn(flows, turn) * weight, board)
    if link.conditional or link.opponent_decides:
        # the one condition value (``data/general_inputs.json``'s ``condition``)
        return total.times(float(_figure("condition", "value")))
    return total


def _as_life(link: GraveyardLink) -> LifeLink:
    """``link`` as the life number's machinery reads a link: the use facts every
    family's link carries, by name (``life_impact.uses``, ``reading``,
    ``chance``)."""
    return cast("LifeLink", link)


def _times_turned(card: dict, board: Board) -> float | None:
    """How often a copy of ``card`` turns over, by the counted share of its other face:
    off the board of its front (``impact.Face``) or of the card whole; ``None`` for a
    card whose turning is not read."""
    if (face := board.face) is not None and face.turned:
        out = arrival_profiles(
            printed_value(card), replace(board, face=None), stays_as(card)
        )
        return sum(
            weight * max(0.0, up - (face.turned[cast][turn - cast - 1] if later else 0))
            for cast, weights in out
            for later, ((turn, weight), up) in enumerate(
                zip(weights, face.turned[cast], strict=False)
            )
        )
    from mtg_utils._analysis.links import back_face

    card = whole(card)
    how = back_face.turning(card) or back_face.counted_thing(card)
    if how is None:
        return None
    return sum(new for _turn, new in back_face.turnings(card, how, board))


def _paid_to_turn(link: GraveyardLink, card: dict, board: Board) -> Cards | None:
    """The cards given up, all of them each time, as ``card`` turns over for them ("you
    may pay ... and exile eight cards from your graveyard. If you do, transform"): as
    often as its other face is counted to come. ``None`` for any other link."""
    if _TURNS not in link.then or link.surface:
        return None
    if (times := _times_turned(card, board)) is None:
        return None
    return _on_sides(link, float(link.amount or 1) * times, board)


def link_moved(link: GraveyardLink, card: dict, board: Board, since: int = 0) -> Cards:
    """The cards ``link`` moves over a game for ``card``'s controller: a
    replacement by :func:`_replacement`; any other at its counted reading
    (``life_impact.reading``: the count-once ceiling), each use
    (``life_impact.uses``) at :func:`link_cards` on its turn, times
    ``life_impact.chance``. A repeating link's uses come in the games the card
    is out, so together they take at most what reaches the graveyard there
    (:func:`_held`); a one-shot's uses on different turns are different games,
    so none depletes another. ``since``: a Saga chapter's rounds after an
    earlier chapter emptied the graveyard. A condition a file counts is read turn by
    turn (``gates.by_turn``), any other by ``life_impact.chance``. A line the board
    counts for this card is used as often as it was (``own_counts``)."""
    if link.event == "never_reaches":
        return _replacement(link, card, board)
    if (paid := _paid_to_turn(link, card, board)) is not None:
        return paid
    link, holds_on = own_counts.by_turn(card, link, board)
    read = cast("GraveyardLink", reading(_as_life(link), card, board))
    profile = own_counts.level(
        read,
        uses(_as_life(read), printed_value(card), board, stays_as(card)),
        own_counts.left_of(read, holds_on),
    )
    total = Cards()
    if not read.repeatable or read.delivery == _FROM_THE_GRAVEYARD:
        # a one-shot; or a trigger on the card's own move to a graveyard, whose
        # uses come in no game the card is out (Emrakul, the Aeons Torn)
        for turn, count in profile:
            here = count if link.conditional else count * holds_on(turn)
            total += link_cards(read, card, turn, board, since).times(here)
        return total.times(chance(_as_life(read)))
    for _turn, _count, got in _drained(link, read, profile, holds_on, card, board):
        total += _on_sides(read, got, board)
    return total.times(chance(_as_life(read)))


def _drained(
    link: GraveyardLink,
    read: GraveyardLink,
    profile: Iterable[tuple[int, float]],
    holds_on: Callable[[int], float],
    card: dict,
    board: Board,
) -> list[tuple[int, float, float]]:
    """``(turn, uses, cards)`` of a repeating link: what its uses on each own turn take
    of one graveyard, those of the turns before gone from it."""
    out_of: list[tuple[int, float, float]] = []
    held = _held(card, board)
    taken = 0.0
    for turn, uses_then in sorted(profile):
        count = uses_then if link.conditional else uses_then * holds_on(turn)
        there, out = held(turn)
        left = max(0.0, there - taken)
        # what one of the games the card is out holds, a use taking its whole
        # graveyard or its number of that, and the uses together no more
        # than those games hold
        got = 0.0
        if out > 0:
            # what lay there as a copy left is counted in the sum: no graveyard of a
            # game still on holds more than the board's
            lies = min(left / out, graveyard_size(board, turn))
            asked = _of_its_kind(read, card, board, turn, lies)
            whole = left if asked is None else min(left, asked * out)
            each = _per_use(read, lies, asked, _most(read, card, board, turn))
            got = min(each * count, whole)
        taken += got
        out_of.append((turn, count, got))
    return out_of


def of_one_use(
    link: GraveyardLink, card: dict, board: Board, turn: int, kind: str = ""
) -> float:
    """The cards of ``kind`` (``graveyard_moves.taken_from_grave``) one use of ``link``
    takes out of one graveyard on own turn ``turn``, as :func:`link_moved` counts them:
    a second use of the same copy finds what was put there since."""
    got = link_cards(link, card, turn, board)
    each = max(got.theirs, got.yours)
    if link.repeatable and link.delivery != _FROM_THE_GRAVEYARD:
        ours, holds_on = own_counts.by_turn(card, link, board)
        read = cast("GraveyardLink", reading(_as_life(ours), card, board))
        profile = own_counts.level(
            read,
            uses(_as_life(read), printed_value(card), board, stays_as(card)),
            own_counts.left_of(read, holds_on),
        )
        took = {
            on: cards / count
            for on, count, cards in _drained(ours, read, profile, holds_on, card, board)
            if count
        }
        each = took.get(turn, each)
    if not kind:
        return each
    held = graveyard_size(board, turn)
    whole = _of_its_kind(link, card, board, turn, held)
    what = (*link.narrowed, kind) if kind.startswith("Non:") else link.narrowed
    of_it = link if kind.startswith("Non:") else replace(link, what=(kind,))
    some = _of_its_kind(replace(of_it, narrowed=what), card, board, turn, held)
    there = held if whole is None else whole
    return each * min(1.0, some / there) if some is not None and there else each


def _held(
    card: dict,
    board: Board,
    *,
    before: Callable[[int], float] | None = None,
    flow: Callable[[int], float] | None = None,
) -> Callable[[int], tuple[float, float]]:
    """For the games ``card`` is out, by your turn: the cards that have reached
    one graveyard there so far, as a share of every game (``impact.turn_weights``'
    weight ``w``: what the graveyard held as each copy arrived, plus the board's
    flow each round it is out since), and ``w``. Uses in those games take at
    most this (a use takes at most what the graveyard holds). ``before``: what
    the graveyard held before own turn ``turn``'s round (by default the board's
    flow over the turns before, :func:`graveyard_size`); ``flow``: what reaches
    it in that round (by default ``Board.graveyard_per_turn``). The arrivals
    number's repeating reanimation reads its cap here, on the graveyard supply's
    creature cards."""
    weights = dict(turn_weights(printed_value(card), board, stays_as(card)))
    last = max(weights, default=0)
    cumulative: dict[int, tuple[float, float]] = {}
    there, before_weight = 0.0, 0.0
    for turn in range(1, last + 1):
        weight = weights.get(turn, 0.0)
        arrived = max(0.0, weight - before_weight)
        there += arrived * (
            graveyard_size(board, turn - 1) if before is None else before(turn)
        )
        there += weight * (
            board.on_turn(board.graveyard_per_turn, turn)
            if flow is None
            else flow(turn)
        )
        cumulative[turn] = (there, weight)
        before_weight = weight

    def at(turn: int) -> tuple[float, float]:
        if turn in cumulative:
            return cumulative[turn]
        return (cumulative[last][0], 0.0) if last and turn > last else (0.0, 0.0)

    return at


#: A trigger on the card's own move to a zone.
_FROM_THE_GRAVEYARD = "triggered:changes_zone"


def _chapter_gap(link: GraveyardLink, links: list[GraveyardLink]) -> int:
    """The rounds since an earlier chapter of the card exiled the same whole
    graveyard (a Saga gains a lore counter as each of your precombat main
    phases begins, CR 715.3c), or
    0: Death in Heaven's chapter II takes what arrived since chapter I."""
    if link.reach != "all" or not link.chapter:
        return 0
    earlier = [
        other.chapter
        for other in links
        if other.reach == "all"
        and other.chapter
        and other.chapter < link.chapter
        and other.zone_whose == link.zone_whose
        and other.event == "leaves"
    ]
    return link.chapter - max(earlier) if earlier else 0


def counted_links(card: dict) -> list[GraveyardLink]:
    return list(card_graveyard_links(card))


def _by_unit(
    scored: list[tuple[Cards, GraveyardLink]], card: dict, board: Board
) -> list[tuple[Cards, GraveyardLink]]:
    """Links of one ability unit added (separate instructions), the best of its
    modes by :attr:`Cards.worth`."""
    units: dict[str, dict[int | None, list[tuple[Cards, GraveyardLink]]]] = {}
    for got, link in scored:
        units.setdefault(link.unit or link.ability, {}).setdefault(
            link.mode, []
        ).append((got, link))
    return taken_together.of_each_unit(
        [
            (_total(got for got, _link in pairs), pairs[0][1])
            for modes in units.values()
            for pairs in modes.values()
        ],
        card,
        board,
        worth=_worth,
        plus=Cards.__add__,
        times=Cards.times,
    )


def graveyard_cards_moved(card: dict, board: Board) -> GraveyardMoved:
    """The cards ``card`` is expected to move out of graveyards, or keep from
    them, over a game on ``board``, per seen copy (:class:`GraveyardMoved`):
    each link's cards (:func:`link_moved`), added within its ability unit (the
    best of its modes), then over the card's abilities by the shared summing
    rule (``impact.best_by_ability``: separate abilities added, the best within
    one, the best face)."""
    links = counted_links(card)
    if not links:
        return GraveyardMoved()
    scored: list[tuple[Cards, GraveyardLink]] = []
    left: list[tuple[str, str]] = []
    for link in links:
        if not _side(link):
            left.append((NO_SIDE, link.verb))
            continue
        if link.their_own_cost:
            left.append((THEIR_COST, link.verb))
            continue
        if link.event == "never_reaches" and _flow(link, board) is None:
            left.append((NO_FLOW, link.verb))
            continue
        scored.append((link_moved(link, card, board, _chapter_gap(link, links)), link))
    counted = [link for _got, link in scored]
    statuses = {input_status(link) for link in counted}
    return GraveyardMoved(
        *_summed(
            own_counts.counted_apart(card, _by_unit(scored, card, board), board), board
        ),
        reach=max((reach(link, board) for link in counted), default=0),
        left=tuple(left),
        status=("carried" if "carried" in statuses else "measured") if statuses else "",
    )


def _summed(scored: list[tuple[Cards, GraveyardLink]], board: Board) -> Cards:
    """A card's links summed: the shared rule (``impact.best_by_ability``) over
    the abilities that do not end the card, PLUS the best of those that do
    (``impact.sum_key``'s ``ends``), on each face, the best face. The others come
    before the card ends (the coordinator's G181 on odd offer 5); the shared rule,
    which the other numbers read, takes the better of the two."""
    faces: dict[str, list[tuple[Cards, GraveyardLink]]] = {}
    for got, link in scored:
        faces.setdefault(sum_key(link)[0], []).append((got, link))
    best: Cards | None = None
    for pairs in faces.values():
        ends = [pair for pair in pairs if sum_key(pair[1])[1] == "ends"]
        rest = [pair for pair in pairs if sum_key(pair[1])[1] != "ends"]
        got = _by_rule(rest, board) + _by_rule(ends, board)
        if best is None or got.worth > best.worth:
            best = got
    return best or Cards()


def _by_rule(scored: list[tuple[Cards, GraveyardLink]], board: Board) -> Cards:
    return best_by_ability(
        scored,
        board.event_rate,
        zero=Cards(),
        plus=Cards.__add__,
        total=_total,
        times=Cards.times,
        worth=_worth,
        floor=False,
    )


def _total(values: Iterable[Cards]) -> Cards:
    out = Cards()
    for value in values:
        out += value
    return out


def _worth(cards: Cards) -> float:
    return cards.worth


__all__ = [
    "Cards",
    "GraveyardMoved",
    "graveyard_cards_moved",
    "graveyard_size",
    "input_status",
    "link_cards",
    "link_moved",
    "reach",
]
