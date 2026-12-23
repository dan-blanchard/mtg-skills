"""THE FIT NUMBER: what a deck's cards are worth TOGETHER, in points of win chance on
limited (ADR-0073's amendment "the fit number").

A card's value is its strength plus its fit, what it adds to THIS deck. Fit has two
parts, both learned from real games, each less what a card's strength already holds:

- THE PAIRS (:func:`pairs_fit`): the linked pairs (``links.pairs``) at their kind's
  size (``data/fit_worths.json``), list by list: ``r x [further x q2 x pairs +
  (first - further) x payoffs x the chance that a payoff and a supplier are seen]``.
  The line taken off is the sum over the copies of what each USUALLY finds
  (:func:`usual`): the pairs a payoff (a supplier) of its list has in the real decks
  that hold one (``data/fit_average_deck.json``).
- THE SHAPE (:func:`shape_fit`): what the next land, mana value, creature, removal or
  card draw is worth given those already seen (``data/fit_shape.json``), against the
  average deck; its line is what a card of those groups usually adds.

The average of the practice sets' real decks reads 0 in every kind and in shape. A
CARD'S fit (:func:`deck_fit`) is the change when one copy gives its place to the average
card: cards' fits DO NOT ADD UP to the deck's (a pair is lost with either of its cards).
Sized on LIMITED alone, for the deck sizes the games were played
with; anywhere else the pairs are named and nothing is sized (the owner's decision 233).
Read by the value readout alone: nothing the tuner decides by comes from here.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cache
from importlib import resources
from itertools import pairwise
from math import comb
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.pairs import linked_pairs
from mtg_utils._analysis.links.wants import CHANGELING, SUPPLY, WANT, kind_lists

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, Sequence

    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.pairs import LinkedPairs

#: The row of a kind whose lists are types, keywords or names: any one of them.
EACH_LIST = "each list"
#: The groups beside the mana values, in the shape file's order (after land, 1 to 6).
CREATURE, REMOVAL, DRAW = "creature", "removal", "card draw"
_BESIDE = (CREATURE, REMOVAL, DRAW)
#: The players whose draw is yours (a card "draws" for the shape as the test read it).
_YOU_DRAW = frozenset({"yours", "each", "chosen"})
#: Removal as the shape's games read it (:func:`_counts_as_removal`): the routes, what
#: a link has to name, whose, and the zone that did not count.
_TAKEN_BY = frozenset({"damage", "destroy", "fight", "move", "sacrifice"})
_GIVEN_UP = "sacrifice"
_NAMED = frozenset({"Creature", "Permanent"})
_NOT_ONLY_YOURS = frozenset({"theirs", "either"})
_COST, _LIBRARY = "cost", "library"
#: The board whose games the sizes come from.
_SIZED = "limited"
#: Why a deck reads no size.
NOT_LIMITED = (
    "points are known for limited decks alone; here the cards that work together "
    "are only named"
)
NOT_THIS_SIZE = (
    "points are known for decks of {} to {} cards alone; here the cards that work "
    "together are only named"
)


def _read(name: str) -> dict[str, Any]:
    path = resources.files("mtg_utils") / "data" / name
    return json.loads(path.read_text(encoding="utf-8"))


@cache
def fit_worths() -> dict[str, Any]:
    """The sizes of the kinds of pairing."""
    return _read("fit_worths.json")


@cache
def fit_average_deck() -> dict[str, Any]:
    """The average deck's wants, supplies and pairs, list by list."""
    return _read("fit_average_deck.json")


@cache
def fit_shape() -> dict[str, Any]:
    """The shape's cells, the hand rule and the reference deck."""
    return _read("fit_shape.json")


@cache
def fit_words(kind: str, listed: str) -> dict[str, Any]:
    """How a kind's list is said in plain words (``data/fit_words.json``)."""
    lists = _read("fit_words.json")["kinds"][kind]
    return lists.get(listed) or lists[""]


# ── the pairs ─────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class ListLine:
    """What one copy usually finds in its list, in linked pairs and in the first
    partner's chances: a payoff's, then a supplier's."""

    payoff: float
    payoff_first: float
    supplier: float
    supplier_first: float


@cache
def usual_row(kind: str, listed: str) -> ListLine:
    """The usual partners of a copy in ``listed``: the average deck's pairs over its
    copies on that side. A list no practice deck held on a side finds none there. A
    card of every creature type has a row of its own (``Changeling``): what it feeds
    over all the types its decks want."""
    rows = fit_average_deck()["kinds"].get(kind, {})
    row = rows.get(listed) or rows.get(EACH_LIST)
    if row is None:
        return ListLine(0, 0, 0, 0)
    wants, supplies = row["wants"], row["supplies"]
    return ListLine(
        row["pairs"] / wants if wants else 0,
        row["first"] / wants if wants else 0,
        row["fed"] / supplies if supplies else 0,
        row["last"] / supplies if supplies else 0,
    )


def both_seen(suppliers: int) -> float:
    """The chance that a payoff and at least one of its ``suppliers`` are seen."""
    chances = fit_worths()["payoff_and_a_supplier_seen"]
    return chances[min(suppliers, len(chances) - 1)]


@cache
def _worth(kind: str) -> tuple[float, float]:
    """Points a linked pair in the deck, and points more for a payoff's first."""
    table = fit_worths()
    row = table["kinds"][kind]
    each = table["r"] * table["q2"] * row["further"]
    return each, table["r"] * (row["first"] - row["further"])


@cache
def average_fit(kind: str) -> float:
    """What brings the average of the real decks to 0: their pairs, which the two
    lines (the payoffs' and the suppliers') took off twice."""
    each, first = _worth(kind)
    rows = fit_average_deck()["kinds"].get(kind, {}).values()
    return sum(each * row["fed"] + first * row["last"] for row in rows)


@cache
def _place_worth(kind: str, listed: str, role: str) -> float:
    """A copy's usual partners on one side of one list, in points."""
    each, first = _worth(kind)
    line = usual_row(kind, listed)
    if role == WANT:
        return each * line.payoff + first * line.payoff_first
    return each * line.supplier + first * line.supplier_first


def usual(card: dict) -> dict[str, float]:
    """What one copy of the card USUALLY finds, in points by kind of pairing: the sum
    over the lists it stands in (``wants.kind_lists``). It is the pairs' line and
    nothing else, and it knows no deck. THE ONE FUNCTION of that line: fit takes it
    off, and a strength that holds the card's usual partners adds this same figure, so
    that a value (strength + fit) does not rest on where the line lies."""
    out: defaultdict[str, float] = defaultdict(float)
    places = kind_lists(card)
    every = {entry.kind for entry in places if entry.list == CHANGELING}
    for entry in places:
        if entry.kind in every and entry.role == SUPPLY and entry.list != CHANGELING:
            continue  # its printed type is one of every type: the one row holds it
        out[entry.kind] += _place_worth(entry.kind, entry.list, entry.role)
    return dict(out)


def pairs_worth(kind: str, wants: int, supplies: int, pairs: int) -> float:
    """One list's pairs in points, nothing taken off. Pure arithmetic over counts."""
    each, first = _worth(kind)
    return each * pairs + first * wants * both_seen(supplies)


def pairs_line(cards: Iterable[dict]) -> dict[str, float]:
    """What the cards' strengths already hold of their usual partners, by kind: the sum
    of :func:`usual` over the copies."""
    out: defaultdict[str, float] = defaultdict(float)
    for card in cards:
        for kind, points in usual(card).items():
            out[kind] += points
    return dict(out)


def pairs_fit(
    lists: Mapping[str, Iterable[tuple[str, int, int, int]]],
    line: Mapping[str, float],
) -> dict[str, float]:
    """The pairs' part of a deck's fit by kind: ``lists`` holds, a kind, its ``(list,
    copies that want, copies that supply, pairs)``, and ``line`` what the copies usually
    find (:func:`pairs_line`; a judge that counted each card's own line passes that)."""
    return {
        kind: average_fit(kind)
        + sum(
            pairs_worth(kind, wants, supplies, pairs)
            for _, wants, supplies, pairs in held
        )
        - line.get(kind, 0)
        for kind, held in lists.items()
    }


# ── the shape ─────────────────────────────────────────────────────────────────────
Groups = tuple[float, ...]


def _counts_as_removal(link: DeathLink) -> bool:
    """Whether a link is removal as the games' cells were learned: an effect that deals
    damage to, fights, destroys, exiles or returns to hand a creature or any permanent
    that need not be yours, or has another player sacrifice. A smaller toughness, a
    card put into the library and an answer to artifacts alone counted as none there,
    so ``labels.is_removal`` is NOT this. The program that made that class, and how far
    this reading is from it in points a deck: ``data/fit_shape.json``'s ``meta``."""
    return (
        link.route in _TAKEN_BY
        and link.whose in _NOT_ONLY_YOURS
        and link.role != _COST
        and link.to != _LIBRARY
        and (link.route == _GIVEN_UP or not _NAMED.isdisjoint(link.types))
    )


def shape_groups(card: dict) -> tuple[int, ...]:
    """The groups a card counts in, as places in the shape file's order: land alone,
    or its mana value (1 to 6) with creature, removal and card draw beside."""
    types = str(card.get("type_line") or "").partition(" // ")[0]
    if "Land" in types:
        return (0,)
    top = len(fit_shape()["reference"]) - len(_BESIDE) - 1
    value = min(top, max(1, int(card.get("cmc") or 0)))
    held = {
        CREATURE: "Creature" in types,
        REMOVAL: any(map(_counts_as_removal, card_leave_links(card))),
        DRAW: any(
            link.route == "draw" and link.whose in _YOU_DRAW
            for link in card_draw_links(card)
        ),
    }
    return (value, *(top + n + 1 for n, name in enumerate(_BESIDE) if held[name]))


def group_counts(cards: Iterable[dict]) -> Groups:
    """A deck's copies in each group."""
    held = Counter(g for card in cards for g in shape_groups(card))
    return tuple(held[g] for g in range(len(fit_shape()["reference"])))


def _band(value: int, tops: list[int]) -> int:
    return sum(value > top for top in tops)


@cache
def _drawn(pool: int, held: int, seen: int, found: int) -> float:
    """The chance that ``seen`` of ``pool`` cards hold ``found`` of ``held``."""
    if not 0 <= found <= held or not 0 <= seen - found <= pool - held:
        return 0
    return comb(held, found) * comb(pool - held, seen - found) / comb(pool, seen)


@cache
def _seen_of(pool: int, held: int, seen: int) -> float:
    """The mean of the ``held`` cards seen, the most counted at the file's figure."""
    most = fit_shape()["most_other"]
    return sum(
        min(most, n) * _drawn(pool, held, seen, n)
        for n in range(1, min(held, seen) + 1)
    )


@cache
def _hands(deck: int, lands: int) -> tuple[float, ...]:
    """The chance of each number of lands in Arena's opening hand."""
    file = fit_shape()
    hand, rule = file["hand"], file["hand_rule"]

    def weight(gap: float) -> float:
        for (low, at_low), (high, at_high) in pairwise(rule):
            if gap <= high:
                return at_low + (at_high - at_low) * (gap - low) / (high - low)
        return rule[-1][1]

    fair = [
        _drawn(deck, lands, hand, n) * weight(abs(n - hand * lands / deck))
        for n in range(hand + 1)
    ]
    return tuple(p / sum(fair) for p in fair)


@cache
def _states(deck: int, lands: int) -> tuple[tuple[int, int, float], ...]:
    """``(cards seen, lands seen, the chance a game stands there and goes on)``."""
    file = fit_shape()
    now = dict(enumerate(_hands(deck, lands)))
    out = []
    for seen in range(file["hand"], deck - file["unseen"]):
        after: defaultdict[int, float] = defaultdict(float)
        on = file["goes_on"].get(str(seen), ())
        for held, chance in now.items():
            going = chance * on[held] if held < len(on) else 0
            if not going or held > lands:
                continue
            out.append((seen, held, going))
            land = (lands - held) / (deck - seen)
            after[held + 1] += going * land
            after[held] += going * (1 - land)
        now = after
    return tuple(out)


def _average_next(group: int, found: int, seen: int) -> float:
    """The chance that the average deck's next card is one more of ``group``."""
    file = fit_shape()
    left = file["deck"] - seen
    return max(0, file["reference"][group] - found) / left if left > 0 else 0


def _at_least(pool: int, held: float, seen: int, wanted: int) -> float:
    """The chance of ``wanted`` or more of ``held`` cards, read between whole counts."""
    low = int(held)

    def whole(n: int) -> float:
        return 1 - sum(_drawn(pool, n, seen, x) for x in range(wanted))

    return whole(low) + (held - low) * (whole(low + 1) - whole(low))


@cache
def _group_cell(deck: int, lands: int, group: int, held: int) -> float:
    """What ``held`` cards of one group are worth in hand and draw, by themselves."""
    file, spells = fit_shape(), deck - lands
    average = file["reference"]
    others, total = file["deck"] - int(average[0]), 0.0
    for n, chance in enumerate(_hands(deck, lands)):
        cells = file["hand_groups"][_band(n, file["land_bands"])][group - 1]
        for k, points in enumerate(cells):
            free = file["hand"] - n
            total += chance * points * _at_least(spells, held, free, k + 1)
            total -= chance * points * _at_least(others, average[group], free, k + 1)
    for seen, n, going in _states(deck, lands):
        cells = file["step_groups"][_band(seen, file["card_bands"])]
        points = cells[_band(n, file["land_bands"])][group - 1]
        for x in range(min(seen - n, held) + 1):
            more = (held - x) / (deck - seen) - _average_next(group, x, seen)
            here = _drawn(spells, held, seen - n, x)
            total += going * here * more * points[min(x, len(points) - 1)]
    return total


@cache
def _next_by_rest(
    deck: int, lands: int, group: int, held: int
) -> tuple[tuple[int, int, int, float], ...]:
    """``(card band, land band, other spells seen, the chance the next card is one of
    ``group`` less the average deck's)``, summed over the states."""
    file, spells = fit_shape(), deck - lands
    out: defaultdict[tuple[int, int, int], float] = defaultdict(float)
    for seen, n, going in _states(deck, lands):
        bands = _band(seen, file["card_bands"]), _band(n, file["land_bands"])
        if not group:
            more = (lands - n) / (deck - seen) - _average_next(0, n, seen)
            out[(*bands, seen - n)] += going * more
            continue
        for x in range(min(seen - n, held) + 1):
            more = (held - x) / (deck - seen) - _average_next(group, x, seen)
            out[(*bands, seen - n - x)] += (
                going * more * _drawn(spells, held, seen - n, x)
            )
    return tuple((*key, value) for key, value in out.items())


@cache
def _beside_cell(
    deck: int, lands: int, pair: tuple[str, str], held: int, other: int
) -> float:
    """What a group's next card is worth by the ``other`` cards of another mana value
    already seen."""
    cells, group = fit_shape()["step_other"], int(pair[0])
    pool = deck - lands - held
    return sum(
        value * cells[i][band][pair[0]][pair[1]] * _seen_of(pool, other, rest)
        for i, band, rest, value in _next_by_rest(deck, lands, group, held)
    )


@cache
def _land_cell(deck: int, lands: int) -> float:
    file = fit_shape()
    average = _hands(file["deck"], int(file["reference"][0]))
    top = len(file["step_lands"][0]) - 1
    hands = zip(file["hand_lands"], _hands(deck, lands), average, strict=False)
    return sum(p * (here - there) for p, here, there in hands) + sum(
        going
        * file["step_lands"][_band(seen, file["card_bands"])][min(n, top)]
        * ((lands - n) / (deck - seen) - _average_next(0, n, seen))
        for seen, n, going in _states(deck, lands)
    )


def shape_worth(counts: Groups, deck: int) -> float:
    """A deck's shape in points against the average deck's, nothing taken off, over
    its group counts alone (:func:`group_counts`). Every cell is remembered, so a
    search that moves one card at a time costs a few look-ups. A count between two whole
    ones (the average card's share) is read on the line between them."""
    file, lands = fit_shape(), int(counts[0])

    def between(cell: Callable[[int], float], held: float) -> float:
        low = int(held)
        part = held - low
        return cell(low) + (part * (cell(low + 1) - cell(low)) if part else 0)

    total = _land_cell(deck, lands)
    for group, held in enumerate(counts[1:], 1):
        total += between(lambda n, g=group: _group_cell(deck, lands, g, n), held)
    for group, others in file["step_other"][0][0].items():
        for other in others:
            own = counts[int(group)] if int(group) else 0
            total += between(
                lambda n, key=(group, other): between(
                    lambda m: _beside_cell(deck, lands, key, n, m), counts[int(key[1])]
                ),
                own,
            )
    return total * (1 + file["mulligans"])


@cache
def _average_card() -> Groups:
    """The average deck's nonland card: its share of each group."""
    average = fit_shape()["reference"]
    return (0, *(n / (fit_shape()["deck"] - average[0]) for n in average[1:]))


def shape_line(counts: Groups) -> float:
    """What the strengths of a deck's spells already hold of the shape: what a card of
    each group usually adds (the file's ``lines``, learned from the by-card lines). A
    land's strength is no number, so a land takes nothing off."""
    lines = fit_shape()["lines"]
    return sum(a * n for a, n in zip(lines, counts[1:], strict=True))


def shape_fit(counts: Groups, deck: int) -> float:
    """The shape's part of a deck's fit: 0 for the average of the real decks."""
    average = fit_shape()["average_fit"]
    return shape_worth(counts, deck) - shape_line(counts) - average


# ── a deck of cards ───────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Partners:
    """Who feeds whom for one card, in one list: ``side`` ``want`` (the names here
    supply what it wants) or ``supply`` (they want what it brings)."""

    kind: str
    list: str
    side: str
    #: the partners' names and copies, the card's own other copies among them
    names: tuple[tuple[str, int], ...]
    #: how many the card usually finds in this list (a card of every creature type:
    #: over all the types); ``None`` where nothing is sized, a count of limited's decks
    usually: float | None


@dataclass(frozen=True)
class CardFit:
    """What one copy of a card adds to this deck, in points of win chance: ``None``
    where nothing is sized."""

    name: str
    points: float | None
    pairs: float | None
    shape: float | None
    #: the pairs' points by kind, the kinds it stands in alone
    kinds: dict[str, float]
    partners: tuple[Partners, ...]


@dataclass(frozen=True)
class DeckFit:
    """A deck's fit: its own points and its cards', which do not add up to them."""

    points: float | None
    pairs: float | None
    shape: float | None
    kinds: dict[str, float]
    pairs_held: dict[str, int]
    cards: tuple[CardFit, ...]
    #: why nothing is sized
    word: str = ""


def _lists(held: Mapping[str, LinkedPairs]) -> dict[str, tuple]:
    return {kind: got.lists for kind, got in held.items()}


def _partners(
    card: dict, held: Mapping[str, LinkedPairs], *, sized: bool
) -> tuple[Partners, ...]:
    """The card's partners in the lists where it has any."""
    name, out = str(card.get("name") or "").partition(" // ")[0], []
    every = {entry.kind for entry in kind_lists(card) if entry.list == CHANGELING}
    for kind, got in held.items():
        rows: defaultdict[tuple[str, str], list[tuple[str, int]]] = defaultdict(list)
        for side, listed, who, copies in got.names:
            rows[listed, side].append((who, copies))
        for (listed, side), group in rows.items():
            own = dict(group).get(name, 0)
            other = SUPPLY if side == WANT else WANT
            if not own or (other == WANT and name in dict(rows[listed, other])):
                continue
            found = [
                (who, copies - 1 if who == name else copies)
                for who, copies in rows.get((listed, other), ())
            ]
            if any(copies for _, copies in found):
                usually = (
                    usual_row(kind, listed).payoff
                    if side == WANT
                    else usual_row(
                        kind, CHANGELING if kind in every else listed
                    ).supplier
                )
                kept = tuple((who, n) for who, n in found if n)
                out.append(
                    Partners(kind, listed, side, kept, usually if sized else None)
                )
    return tuple(out)


def deck_fit(deck: Sequence[dict], board: Board | None) -> DeckFit:
    """The fit of a deck, one record a copy (the main deck and the commanders, as
    ``pairs.linked_pairs`` takes it), and of each distinct nonland card in it."""
    held = linked_pairs(deck)
    low, high = fit_average_deck()["deck_sizes"]
    word = ""
    if board is None or board.name != _SIZED:
        word = NOT_LIMITED
    elif not low <= len(deck) <= high:
        word = NOT_THIS_SIZE.format(low, high)
    places = {str(c.get("name") or ""): n for n, c in enumerate(deck)}
    spells = {name: n for name, n in places.items() if shape_groups(deck[n]) != (0,)}
    named = {n: _partners(deck[at], held, sized=not word) for n, at in spells.items()}
    counted = {kind: got.pairs for kind, got in held.items() if got.pairs}
    if word:
        cards = tuple(CardFit(n, None, None, None, {}, who) for n, who in named.items())
        return DeckFit(None, None, None, {}, counted, cards, word)
    line, groups = pairs_line(deck), group_counts(deck)
    whole = pairs_fit(_lists(held), line)
    shape = shape_fit(groups, len(deck))
    average = _average_card()
    cards = []
    for name, place in spells.items():
        found = usual(deck[place])
        less = {kind: points - found.get(kind, 0) for kind, points in line.items()}
        others = linked_pairs([*deck[:place], *deck[place + 1 :]])
        rest = pairs_fit(_lists(others), less)
        kinds = {k: whole[k] - rest[k] for k in whole if whole[k] != rest[k]}
        own = set(shape_groups(deck[place]))
        without = tuple(n - (g in own) + average[g] for g, n in enumerate(groups))
        place_worth = shape - shape_fit(without, len(deck))
        pairs = sum(kinds.values())
        cards.append(
            CardFit(name, pairs + place_worth, pairs, place_worth, kinds, named[name])
        )
    pairs = sum(whole.values())
    return DeckFit(pairs + shape, pairs, shape, whole, counted, tuple(cards))
