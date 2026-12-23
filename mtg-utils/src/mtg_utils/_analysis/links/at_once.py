"""A PRICE THAT NEEDS SEVERAL THINGS AT ONCE (ADR-0070's amendment "a use needs its
price at once"): "Sacrifice three other creatures: ..." is paid on a turn you HAVE
three others, not as often as a game's creatures divided by three (CR 118.3: a cost is
paid in full or not at all).

The FACT is a supply of the link's cost (``DeathLink.spends``) whose name says what
must be there (:func:`spend`): your creatures, artifacts, nonland permanents, a counted
kind of noncreature permanent (Food, Treasure), or "waterbend", the mana your untapped
artifacts and creatures may pay one each (CR 701.67a). A price of ONE is none of these
and reads as it did; what the card's own text makes keeps its delay
(``supplies.Refill``).

The READING (:func:`most`): the uses a game can pay, turn by turn while the copy is
out. On each own turn a use comes at the family's own rate times the share of boards
that hold the whole price, and the uses so far of the copies still out never pass the
whole prices the best board so far held (a use gives its N up: the next needs N more;
a copy that left took its own uses). A use that comes once comes on the first turn its
price is there. A narrower kind with no count of its own (three Rats) is held to the
wider one it is part of (three creatures): HIGH, the quick pass's row AO.1
(:data:`NARROWER_KIND`). A kind no file counts by number (Blood, any four tokens, two
enchantments) reads nothing (:data:`NO_COUNT`), and so does a kind ANOTHER ability of
the card makes (:data:`OWN_MAKING`; Samwise Gamgee's Foods: the average deck's count is
a figure for something else; :func:`unread`). Two cases keep the board's count: a price
of PLAIN CREATURES (the average deck has them; LOW for a card that makes more), and a
card whose own entering makes its whole price (Breya's two Thopters: a certain supply
is a delay).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from mtg_utils._analysis._subtypes import LAND_SUBTYPES
from mtg_utils._card_ir.creature_types import CREATURE_TYPES
from mtg_utils._card_ir.crosswalk.reads import (
    cost_mana_value,
    filter_controller,
    filter_predicates,
    iter_cost_leaves,
    list_field,
    or_arms,
    tag_of,
)
from mtg_utils._card_ir.mirror.runtime import MirrorVariant

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from mtg_utils._analysis.links.impact import Board, Stays

    type Spread = tuple[tuple[int, float], ...]
    type Weights = tuple[tuple[int, tuple[tuple[int, float], ...]], ...]

#: What a supply of this module opens with (``DeathLink.spends``).
AT_ONCE = "at once:"
WATERBEND = AT_ONCE + "waterbend"
#: The price names "other" ones: the card asking is none of them.
OTHERS = ":others"
_CREATURE, _ARTIFACT, _NONLAND = "Creature", "Artifact", "Nonland"
#: The price names a narrower kind of creature or artifact than the one counted.
NARROWER = ":narrower"
#: A kind no file counts by number.
UNCOUNTED = "uncounted"
#: A kind another ability of the card makes (``deaths.several``).
OWN = AT_ONCE + "own"
#: The words of a price of several that reads nothing.
OWN_MAKING = "a price the card's own other ability makes: its own supply is unread"
NO_COUNT = "a price of several no file counts by number"
#: The quick pass's row (HIGH): a narrower kind held to the wider one's count.
NARROWER_KIND = "a price of a narrower kind, held to the wider kind's count"
_WIDE = {"Creature": _CREATURE, "Artifact": _ARTIFACT, "Permanent": _NONLAND}


def _words(words: object) -> Iterator[str]:
    """The kinds one filter's type words name, an "and/or" of kinds opened."""
    for word in words if isinstance(words, (list, tuple)) else ():
        if isinstance(word, str):
            yield word
        elif isinstance(word, MirrorVariant) and word.key == "Subtype":
            yield f"Subtype:{word.inner}"
        elif isinstance(word, MirrorVariant) and word.key == "AnyOf":
            yield from _words(word.inner)


def _kind(word: str) -> str:
    """What the board holds of a type word: its own count, else the wider kind's."""
    name = word.removeprefix("Subtype:")
    if name == word:
        return _WIDE.get(word, UNCOUNTED)
    return _CREATURE if name.lower() in CREATURE_TYPES else word


def _named(filt: object) -> str:
    """The supply a sacrifice's filter names, ``""`` for lands (their own supply)."""
    kinds: set[str] = set()
    others = narrower = False
    for arm in or_arms(filt):
        words = list(_words(list_field(arm, "type_filters")))
        if any(
            w == "Land" or w.removeprefix("Subtype:").lower() in LAND_SUBTYPES
            for w in words
        ):
            return ""
        kinds |= {_kind(w) for w in words} or {UNCOUNTED}
        predicates = set(filter_predicates(arm))
        others = others or "Another" in predicates
        narrower = narrower or (
            bool(kinds & {_CREATURE, _ARTIFACT})
            and (
                bool(predicates - {"Another"})
                or any(_kind(w) == _CREATURE != w for w in words)
            )
        )
    named = AT_ONCE + "+".join(sorted(kinds))
    return named + (NARROWER if narrower else "") + (OTHERS if others else "")


def spend(leaf: object) -> tuple[str, int] | None:
    """What one activation cost leaf needs at once: ``(supply, how many)``."""
    from mtg_utils._analysis.links.supplies import cost_count

    tag = tag_of(leaf)
    if tag == "Waterbend":
        asked = cost_mana_value(getattr(leaf, "cost", None)) or 0
        return (WATERBEND, asked) if asked else None
    if tag != "Sacrifice":
        return None
    filt, count = getattr(leaf, "target", None), cost_count(getattr(leaf, "count", 1))
    if count is None or count <= 1 or filter_controller(filt) == "Opponent":
        return None
    named = _named(filt)
    return (named, count) if named else None


def spends(
    cost: object, own: Callable[[object], object], makes: Callable[[object], bool]
) -> tuple[tuple[str, int], ...]:
    """Every price of several of an activation cost, but a leaf the card's own text
    pays for (``own``: ``deaths.own_refill``); a kind another ability of the card makes
    (``makes``) is :data:`OWN`."""
    found = (
        (OWN if makes(leaf) else one[0], one[1])
        for leaf in iter_cost_leaves(cost)
        if own(leaf) is None and (one := spend(leaf)) is not None
    )
    return tuple(found)


def _asked(link: object) -> tuple[str, ...]:
    """The supplies of this module a link's cost names (a cost change's ``spends`` is
    a word, no supplies: none)."""
    spends = getattr(link, "spends", ())
    if not isinstance(spends, tuple):
        return ()
    return tuple(kind for kind, _each in spends if kind.startswith(AT_ONCE))


def unread(link: object, board: Board) -> str:
    """The word of a link whose price of several reads nothing, else ``""``."""
    asked = _asked(link)
    if OWN in asked:
        return OWN_MAKING
    counted = (held(k, board, 1, creature=False) for k in asked if k != WATERBEND)
    return "" if all(counted) else NO_COUNT


def narrower(link: object) -> bool:
    """Whether a link's price names a narrower kind than the one counted."""
    return any(NARROWER in kind for kind in _asked(link))


def held(kind: str, board: Board, turn: int, *, creature: bool) -> Spread:
    """How many of what ``kind`` names you have on own turn ``turn``, the card asking
    left out where the price names others; ``()`` where no file counts it.
    ``creature``: the card asking is a creature that is out."""
    from mtg_utils._analysis.links import how_many, ways

    out: Spread = ((0, 1.0),)
    others = kind.endswith(OTHERS)
    names = kind.removeprefix(AT_ONCE).removesuffix(OTHERS).removesuffix(NARROWER)
    for one in names.split("+"):
        if one == _CREATURE:
            got: Spread = board.spread("yours", turn, out=creature)
            if others and creature:
                got = tuple((n - 1, share) for n, share in got)
        elif one == _ARTIFACT:
            got = ways.count_spread(ways.ARTIFACTS, board, turn, {})
        elif one == _NONLAND:
            got = how_many.levels(
                how_many.NONLAND, board, turn, out=creature, itself=creature
            )
        elif one in how_many.board_counts()["permanents"]:
            key = how_many.PERMANENT + one
            got = how_many.levels(key, board, turn, out=False, itself=False)
        else:
            return ()
        if not got:
            return ()
        out = ways.both(out, got)
    return out


def _helped(asked: int, board: Board, turn: int, *, creature: bool) -> float:
    """The chance that your lands and untapped artifacts and creatures reach ``asked``
    (CR 701.67a: each pays for one)."""
    from mtg_utils._analysis.links import ways

    helpers = held(AT_ONCE + f"{_ARTIFACT}+{_CREATURE}", board, turn, creature=creature)
    return sum(
        share * ways.lands_at_least(max(0, asked - n), board, turn)
        for n, share in helpers
    )


def on_turns(
    link: Any,  # noqa: ANN401 - any family's link
    board: Board,
    uses: tuple[tuple[int, float], ...],
) -> tuple[tuple[int, float], ...]:
    """Uses whose turns are fixed (a face it turned to, an ability that works only from
    the graveyard), each at the chance that the whole price is there on its turn."""

    def there(turn: int) -> float:
        chance = 1.0
        for kind, each in link.spends:
            if kind == WATERBEND:
                chance *= _helped(each, board, turn, creature=False)
            elif kind.startswith(AT_ONCE):
                have = held(kind, board, turn, creature=False)
                chance *= sum(share for n, share in have if n >= each)
        return chance

    return tuple((turn, used * there(round(turn))) for turn, used in uses)


def most(
    link: Any,  # noqa: ANN401 - any family's link (``impact.Paced``)
    board: Board,
    weights: Weights,
    *,
    mana_value: float,
    stays: Stays,
    repeatable: bool,
    profile: tuple[tuple[int, float], ...],
) -> float:
    """The uses a game can pay, per seen copy (the module docstring): infinity where
    the link's cost needs nothing at once."""
    creature = stays == "creature"
    out: dict[int, float] = {}
    for _cast, turns in weights:
        for turn, weight in turns:
            out[turn] = out.get(turn, 0.0) + weight
    rate = {t: used / out[t] for t, used in profile if out.get(t)}

    def there(kind: str, each: int, turn: int, cast: int) -> tuple[float, float]:
        if kind == WATERBEND:
            # the turn it arrives, its own mana is spent
            asked = each + (round(mana_value) if turn == cast else 0)
            chance = _helped(asked, board, turn, creature=creature)
            return chance, chance if not repeatable else float("inf")
        have = held(kind, board, turn, creature=creature)
        chance = sum(share for n, share in have if n >= each)
        return chance, sum(
            share * (n // each if repeatable else n >= each) for n, share in have
        )

    fewest = float("inf")
    for kind, each in link.spends:
        if not kind.startswith(AT_ONCE):
            continue
        total = 0.0
        for cast, turns in weights:
            used = best = out_then = 0.0
            for turn, weight in turns:
                # the uses so far of the copies still out: a copy that left took its own
                used *= min(1.0, weight / out_then) if out_then else 1.0
                chance, prices = there(kind, each, turn, cast)
                best = max(best, prices)
                now = weight * chance * (rate.get(turn, 0.0) if repeatable else 1.0)
                more = min(now, max(0.0, weight * best - used))
                used, total, out_then = used + more, total + more, weight
        fewest = min(fewest, total)
    return fewest
