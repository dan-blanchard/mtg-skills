"""A deck's LINKED PAIRS, by kind of pairing (ADR-0073's amendment "the linked pairs
a deck holds").

A kind of pairing is worth something only when both halves are in the deck. Inside
one list of a kind (one thing wanted: Elves, Bats), over the deck's COPIES, W want,
S supply and B do both, and the list's pairs are ``W x S - B``: a copy never pairs
with itself. A kind's pairs are the sum over its lists. Only the clash has copies on
both sides (two copies of one legendary name, one list a name): ``n`` copies read
``n x (n - 1)``. In every other kind a card that wants is not listed as a supplier
of the same list, so copies of one payoff never pair with each other. A changeling
supplies every creature type the deck wants but a type it wants itself (CR 702.73a).

The lists are ``wants.kind_lists``' alone. Counts only: no worth, no game, hand or
tutor, and not how much one card supplies. The fit number (``links.fit``) sizes them;
nothing the tuner, a lane, a label or the coverage meter reads comes from here.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING

from mtg_utils._analysis.links.wants import (
    BY_NAME,
    CHANGELING,
    SUPPLY,
    WANT,
    fit_kinds,
    kind_lists,
)

if TYPE_CHECKING:
    from collections.abc import Sequence


@dataclass(frozen=True)
class LinkedPairs:
    """One kind of pairing in one deck."""

    kind: str
    pairs: int
    #: the deck's copies that want in some list of the kind
    wants: int
    #: the deck's copies that supply in some list of the kind, whether or not a
    #: payoff here wants that list; a changeling is one whether or not the deck wants
    #: a type
    supplies: int
    #: who feeds whom: ``(side, list, name, copies)`` for every payoff (``want``) and
    #: every supplier (``supply``) of a list the deck wants, by list, side and name
    names: tuple[tuple[str, str, str, int], ...]
    #: ``(list, copies that want, copies that supply, pairs)`` for every list a card
    #: here stands in, wanted or not: what ``links.fit`` sizes
    lists: tuple[tuple[str, int, int, int], ...] = ()


def _front(name: str) -> str:
    """The one spelling of a two-faced card's name: its front face's."""
    return name.partition(" // ")[0]


def linked_pairs(deck: Sequence[dict]) -> dict[str, LinkedPairs]:
    """Every kind of ``data/fit_kinds.json`` with its linked pairs in ``deck``: the
    main deck and the commanders, one record a copy, as ``plan_value.deck_plan`` takes
    it, and never the sideboard (in limited that is the whole unused pool)."""
    kinds = fit_kinds()["kinds"]
    by_name = {k["kind"] for k in kinds if k.get("lists") == BY_NAME}
    #: kind -> side -> list -> the copies (their places in the deck)
    held: dict[str, dict[str, defaultdict[str, set[int]]]] = {
        k["kind"]: {WANT: defaultdict(set), SUPPLY: defaultdict(set)} for k in kinds
    }
    changelings: defaultdict[str, set[int]] = defaultdict(set)
    names: list[str] = []
    for copy, card in enumerate(deck):
        names.append(_front(str(card.get("name") or "")))
        for entry in kind_lists(card):
            if entry.list == CHANGELING:
                changelings[entry.kind].add(copy)
                continue
            listed = _front(entry.list) if entry.kind in by_name else entry.list
            held[entry.kind][entry.role][listed].add(copy)
    out: dict[str, LinkedPairs] = {}
    for kind, sides in held.items():
        wanted, given = sides[WANT], sides[SUPPLY]
        for listed, payoffs in wanted.items():
            given[listed] |= changelings[kind] - payoffs
        rows: list[tuple[str, str, str, int]] = []
        lists: list[tuple[str, int, int, int]] = []
        for listed in sorted({*wanted, *given}):
            want, supply = wanted.get(listed, set()), given.get(listed, set())
            both = len(want) * len(supply) - len(want & supply)
            lists.append((listed, len(want), len(supply), both))
        for listed, payoffs in sorted(wanted.items()):
            suppliers = given[listed]
            for side, group in ((WANT, payoffs), (SUPPLY, suppliers)):
                said = Counter(names[copy] for copy in group)
                rows += [(side, listed, name, n) for name, n in sorted(said.items())]
        payoffs = set().union(*wanted.values())
        suppliers = changelings[kind].union(*given.values())
        out[kind] = LinkedPairs(
            kind,
            sum(n for _, _, _, n in lists),
            len(payoffs),
            len(suppliers),
            tuple(rows),
            tuple(lists),
        )
    return out
