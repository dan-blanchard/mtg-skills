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
  terms record's payment: no link, so no number);
* EVERYONE'S — every graveyard's ("exile all graveyards", "each player"), per player.

A one-card link moves one card (the most, for "up to N"), never more than the
graveyard holds on its turn; a whole-graveyard link the graveyard's accumulated size
on its turn: the board's measured flow of cards reaching a graveyard a round
(``Board.graveyard_per_turn``) summed over your turns so far. A continuing
replacement (CR 614.6: Rest in Peace, Leyline of the Void) counts the cards that would
have reached the graveyards it covers each round it is out. How often a link is used
is the life number's machinery (``life_impact.uses`` over ``impact.use_turns`` and
``impact.paced``, the count-once ceiling ``life_impact.reading``, its chance
``life_impact.chance``); a card's links are summed by the shared rule
(``impact.best_by_ability``).

The graveyard input is MEASURED for YOUR graveyard (E25 on limited by turn; E24 on
Brawl and Commander, fit) and CARRIED where it is read for an opponent's or every
player's: your graveyard's rate read for theirs (:func:`input_status`).

Nothing reads this number yet.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, NamedTuple, cast

from mtg_utils._analysis.links.graveyard_moves import (
    GraveyardLink,
    card_graveyard_links,
)
from mtg_utils._analysis.links.impact import (
    Board,
    _figure,
    best_by_ability,
    printed_value,
    stays_as,
    turn_weights,
)
from mtg_utils._analysis.links.life_impact import chance, reading, uses

if TYPE_CHECKING:
    from collections.abc import Iterable

    from mtg_utils._analysis.links.life import LifeLink


class Cards(NamedTuple):
    """Cards moved out of graveyards or kept from them, by whose graveyard:
    :attr:`theirs` (added over the opponents reached), :attr:`yours`,
    :attr:`everyone` (per player)."""

    theirs: float = 0.0
    yours: float = 0.0
    everyone: float = 0.0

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
        return self.theirs + self.yours + self.everyone


@dataclass(frozen=True)
class GraveyardMoved:
    """A card's cards moved over a game, per seen copy (:class:`Cards`' parts),
    the most opponents one counted use reaches, and the links counted 0 with
    why."""

    theirs: float = 0.0
    yours: float = 0.0
    everyone: float = 0.0
    reach: int = 0
    left: tuple[tuple[str, str], ...] = ()


#: Why a link counts 0: the card's own fate, no graveyard's.
NO_SIDE = "unsized: a graveyard the link names no side for"
#: Why a replacement counts 0: it catches a kind of card the board has no flow
#: for (a colour, an instant or sorcery card, a token).
NO_FLOW = "unsized: a replacement of a kind of card no board flow measures"

#: The narrowing tokens that only say the object is a card (no kind).
_OF_A_CARD: frozenset[str] = frozenset({"RepresentedByCard"})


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
#: graveyard's aimed at one), your own, every player's.
_SIDES: dict[str, str] = {
    "theirs": "theirs",
    "target_player": "theirs",
    "any": "theirs",
    "yours": "yours",
    "each": "everyone",
    "all": "everyone",
}


def _side(link: GraveyardLink) -> str:
    return _SIDES.get(link.zone_whose, "")


def reach(link: GraveyardLink, board: Board) -> int:
    """The opponents one use reaches: every one where it names each opponent
    (``per_player``), else one; none for your own graveyard."""
    side = _side(link)
    if side == "theirs":
        return board.opponents if link.per_player else 1
    return 0


def graveyard_size(board: Board, turn: int) -> float:
    """The cards in one player's graveyard on your own turn ``turn``: the board's
    measured flow of cards reaching a graveyard a round
    (``Board.graveyard_per_turn``) over your turns so far."""
    return sum(board.on_turn(board.graveyard_per_turn, k) for k in range(1, turn + 1))


def input_status(link: GraveyardLink) -> str:
    """How the graveyard input stands for ``link`` on every board: ``measured``
    for your own graveyard (E25 on limited, E24 on Brawl and Commander),
    ``carried`` where your graveyard's rate is read for an opponent's or every
    player's."""
    return "measured" if _side(link) == "yours" else "carried"


def _per_use(link: GraveyardLink, turn: int, board: Board) -> float:
    """The cards one use moves from one graveyard on your turn ``turn``: a whole
    graveyard its size, else its number (the most, for "up to N"), never more
    than the graveyard holds."""
    size = graveyard_size(board, turn)
    if link.reach == "all":
        return size
    return min(float(link.amount or 1), size)


def link_cards(link: GraveyardLink, turn: int, board: Board) -> Cards:
    """The cards one use of ``link`` on your turn ``turn`` moves, by side, before
    the chance it happens."""
    side = _side(link)
    got = _per_use(link, turn, board)
    if side == "yours":
        return Cards(yours=got)
    if side == "everyone":
        return Cards(everyone=got)
    if side == "theirs":
        return Cards(theirs=got * reach(link, board))
    return Cards()


def _replacement(link: GraveyardLink, card: dict, board: Board) -> Cards:
    """A continuing replacement (CR 614.6): the cards that would have reached the
    graveyards it covers, each round the card is out (``impact.turn_weights``)
    at the board's flow a round, THEIRS over the opponents, EVERYONE'S per
    player; times the one condition value where the record holds one
    (no delivered share: a static is no resolving effect)."""
    total = Cards()
    flows = _flow(link, board)
    if flows is None:
        return total
    for turn, weight in turn_weights(printed_value(card), board, stays_as(card)):
        flow = board.on_turn(flows, turn)
        side = _side(link)
        if side == "theirs":
            total += Cards(theirs=flow * reach(link, board) * weight)
        elif side == "everyone":
            total += Cards(everyone=flow * weight)
        elif side == "yours":
            total += Cards(yours=flow * weight)
    if link.conditional or link.opponent_decides:
        # the one condition value (``data/general_inputs.json``'s ``condition``)
        return total.times(float(_figure("condition", "value")))
    return total


def _as_life(link: GraveyardLink) -> LifeLink:
    """``link`` as the life number's machinery reads a link: the use facts every
    family's link carries, by name (``life_impact.uses``, ``reading``,
    ``chance``)."""
    return cast("LifeLink", link)


def link_moved(link: GraveyardLink, card: dict, board: Board) -> Cards:
    """The cards ``link`` moves over a game for ``card``'s controller: a
    replacement by :func:`_replacement`; any other at its counted reading
    (``life_impact.reading``: the count-once ceiling), each use
    (``life_impact.uses``) at :func:`link_cards` on its turn, times
    ``life_impact.chance``."""
    if link.event == "never_reaches":
        return _replacement(link, card, board)
    read = cast("GraveyardLink", reading(_as_life(link), card, board))
    total = Cards()
    for turn, count in uses(_as_life(read), printed_value(card), board, stays_as(card)):
        total += link_cards(read, turn, board).times(count)
    return total.times(chance(_as_life(read)))


def counted_links(card: dict) -> list[GraveyardLink]:
    return list(card_graveyard_links(card))


def _by_unit(
    scored: list[tuple[Cards, GraveyardLink]],
) -> list[tuple[Cards, GraveyardLink]]:
    """Links of one ability unit added (separate instructions), the best of its
    modes by :attr:`Cards.worth`."""
    units: dict[str, dict[int | None, list[tuple[Cards, GraveyardLink]]]] = {}
    for got, link in scored:
        units.setdefault(link.unit or link.ability, {}).setdefault(
            link.mode, []
        ).append((got, link))
    out: list[tuple[Cards, GraveyardLink]] = []
    for modes in units.values():
        best: tuple[Cards, GraveyardLink] | None = None
        for pairs in modes.values():
            got = _total(g for g, _link in pairs)
            if best is None or got.worth > best[0].worth:
                best = (got, pairs[0][1])
        if best is not None:
            out.append(best)
    return out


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
        if link.event == "never_reaches" and _flow(link, board) is None:
            left.append((NO_FLOW, link.verb))
            continue
        scored.append((link_moved(link, card, board), link))
    total = best_by_ability(
        _by_unit(scored),
        board.event_rate,
        zero=Cards(),
        plus=Cards.__add__,
        total=_total,
        times=Cards.times,
        worth=_worth,
        floor=False,
    )
    counted = [link for link in links if _side(link)]
    return GraveyardMoved(
        *total,
        reach=max((reach(link, board) for link in counted), default=0),
        left=tuple(left),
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
