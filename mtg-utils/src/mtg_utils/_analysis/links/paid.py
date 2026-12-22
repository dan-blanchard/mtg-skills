"""PAID AS OFTEN AS USED: what an ability gives up of yours, and how often (ADR-0070's
amendment "one use, one payment").

A PAYMENT is a permanent or a card of your own given up for what follows: a cost ("{1},
Sacrifice this creature: ...", an additional cost of a spell; CR 118.1, 601.2h, 602.2b)
or an action an "if you do" waits on (CR 118.12). It is made once a use, so its count
reads the uses the numbers give what it buys, never more: the smaller of the payment's
own reading and the most uses any family counts, times what one use gives up.

The most, never the sum: an ability that buys two things pays once. The OPTIONS of a
choice are the exception: a use buys one of them, so their uses add (HIGH where one use
may take two), and the payment's own reading still bounds them. Where nothing the
ability buys has a number, or one of the numbers hands over no uses
(``families.Family.used``), the payment keeps its own rate and says so
(:data:`OWN_RATE`). It is a LOSS, one figure apart from every other of yours
(:data:`PAID`), never netted against what it buys.

The readers that WANT the permanent gone (a sacrifice or death theme's page, a death
need: ``impact.impact`` with no ``counted``) read the ability's own rate: there the
death is one more thing it buys, by the deck's own payoff."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board

#: The part a payment's figure stands under, before its kind.
PAID = "yours: paid"
#: The words of a payment's figure: what it was paid for, or that it keeps its own rate.
PAID_FOR = "paid for"
OWN_RATE = "paid at the ability's own rate: no number counts how often it is used"

_YOURS = frozenset({"yours", "self"})
_NOTHING = float("inf")


class Bought(NamedTuple):
    """What an ability's payment buys: the most uses a family's number counts
    (``None``: no number, or one that hands over none) and the families' labels."""

    uses: float | None
    what: tuple[str, ...]


def is_payment(link: DeathLink) -> bool:
    """Whether a leave link is a permanent of yours given up as a price: a cost, or what
    an "if you do" waits on (``DeathLink.paid_on_resolution``)."""
    return link.whose in _YOURS and (link.role == "cost" or link.paid_on_resolution)


def _pays(link: Any) -> bool:  # noqa: ANN401 - any family's link
    """Whether an effect link is itself something you give up (a discard of yours)."""
    return getattr(link, "route", "") == "discard" and link.whose == "yours"


def bought(card: dict, link: Any, board: Board) -> Bought:  # noqa: ANN401
    """What the ability of ``link``, a payment, buys on ``board``, over the registry's
    families (:class:`Bought`): the links of the payment's own unit, or of its ability's
    key where a family's link names no unit."""
    from mtg_utils._analysis.links import families as fa

    row = fa.by_name("leave" if hasattr(link, "role") else "draw")
    unit, known, what = row.unit(link), True, []
    most: dict[Any, float] = {}
    for fam in fa.FAMILIES:
        if fam.counted is None or fam.value is None:
            continue
        for side in ("theirs",) if fam.name == "leave" else fam.sides:
            for got in fam.counted(card, side):
                at = fam.unit(got)
                mine = at == unit if at else getattr(got, "ability", "") == link.ability
                if not mine or fam.role(got) == "cost" or _pays(got):
                    continue
                if not fam.value(card, got, side, board, lambda _status: None):
                    continue
                what.append(fam.label or fam.name)
                used = fa.times_used(fam, card, got, side, board)
                known = known and used is not None
                option = getattr(got, "option", None)
                most[option] = max(most.get(option, 0.0), used or 0.0)
    # a use buys ONE of a choice's options, so their uses add; the rest it buys together
    beside = most.pop(None, 0.0)
    uses = max(beside, sum(most.values()))
    return Bought(uses if what and known else None, tuple(dict.fromkeys(what)))


def price(link: DeathLink) -> int:
    """How many permanents one use of a payment gives up where the link's own reading
    counts one a use: a price of N creatures (``DeathLink.sacrifices``). A link with
    an ``amount`` already reads it, and one that is no payment is one."""
    if not is_payment(link) or link.amount is not None:
        return 1
    return link.sacrifices or 1


def counted(card: dict, board: Board) -> Callable[[DeathLink, float], float]:
    """What a link of ``card``'s gives up over a game, of its ``own`` reading: a
    payment's at most one a use of what it buys (module notes), then as many
    permanents as one use gives up (:func:`price`); any other link's as it is."""

    def read(link: DeathLink, own: float) -> float:
        if not is_payment(link):
            return own
        uses = bought(card, link, board).uses
        most = _NOTHING if uses is None else uses * (link.amount or 1)
        return min(own, most) * price(link)

    return read


def share(card: dict, link: Any, board: Board, own: float) -> float:  # noqa: ANN401
    """The share of a payment's ``own`` uses that what it buys counts."""
    uses = bought(card, link, board).uses
    return 1.0 if uses is None or own <= uses else uses / own


def of_a_discard(card: dict, board: Board) -> Callable[[Any, float], float]:
    """:func:`share` of ``card``'s optional discards (``draw_impact.Paid``)."""
    return lambda link, own: share(card, link, board, own)


def words(card: dict, links: list[DeathLink], board: Board) -> tuple[str, ...]:
    """The words of a payments' figure: what each was paid for, or its own rate."""
    out = []
    for link in links:
        got = bought(card, link, board)
        if got.what:
            out.append(f"{PAID_FOR}: {', '.join(got.what)}")
        if got.uses is None:
            out.append(OWN_RATE)
    return tuple(dict.fromkeys(out))
