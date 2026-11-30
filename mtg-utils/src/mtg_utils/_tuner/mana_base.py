"""The mana-base swaps (the 2026-10-30 plan, Phase C): fix the lands first.

The upgrade guides' largest generic add class is lands — a tapped dual or a
Guildgate traded for an untapped dual or an on-plan utility land at the same land
count — and the tune never touched a land (the land count is the land tooling's).
Fixing the mana is usually the biggest buff a precon gets, so these swaps go
first in the tune, within a purse of their own so they never buy true duals on a
budget that has a plan to pay for.

Cuts, in order: a land that enters tapped unconditionally and does nothing but
make mana (read off its trees: a ``tap_untap`` replacement with no condition and
no other unit than its mana abilities and an as-enters colour choice — Guildgates,
Thriving lands, the tapped duals; a bounce land's return trigger and a Temple's
scry keep them out), then a basic beyond the colour demand ``mana_audit`` reads.
Never a land the commander's needs or a main lane count (Yuma's Deserts), a land
that makes a colour the deck would otherwise lack, or any land when the count is
at the band floor (every swap here keeps the count: one land out, one in).

Adds: untapped lands in the deck's identity that make a colour the cut made and
the deck needs (:func:`land_colours`), ranked by colour coverage (two needed
colours over one), then the fewest colours beyond the needed ones, then play-rate,
then price — at most ``LAND_BUDGET_SHARE`` of the budget in all and
``LAND_PRICE_SHARE`` times the even share per land; a land the purse can't pay
for is not offered, whatever it is. With no budget there is no cap.

A fetch land is a candidate by what it can FIND in this deck
(``card_classify.fetch_finds``, the colour-screw measure's read): Polluted Delta
makes blue and black where the deck runs an Island and a Swamp (or a Watery
Grave), and whatever else the lands with those types make; a basic search
(Prismatic Vista) the colours of the deck's basics. Only a colour found in a land
that can enter untapped by it, for no mana, counts: Evolving Wilds, Terramorphic
Expanse, the Panoramas and Fabled Passage put the land onto the battlefield tapped,
so they are tapped lands here and never an add (Fabled Passage untaps it only once
you control four lands, so on the turns a tapped land costs a play it is one), and
Field of Ruin's search asks {2}. A fetch that finds no colour the deck needs is not
offered.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass

from mtg_utils._card_ir.trees import trees_for
from mtg_utils.card_classify import (
    DeckLands,
    enters_tapped_unconditionally,
    extract_price,
    fetch_finds,
    is_basic_land,
    is_land,
    own_land_colors,
)
from mtg_utils.card_search import edhrec_popularity

#: The most of the budget the mana base may take in one tune.
LAND_BUDGET_SHARE = 0.25
#: The most one land may cost, as a multiple of the even share (budget / swaps).
LAND_PRICE_SHARE = 2.0
#: The most of a tune's swaps the mana base may take (two of thirty: a
#: five-colour precon's eleven tapped lands would otherwise take a third of the
#: tune, and every land swap is a card swap the plan's issues don't get).
LAND_SWAP_SHARE = 0.07
#: How many lands' worth of over-supply a colour must show before one of its
#: basics is surplus (one land of slack, so a 2-of-5 colour isn't trimmed to a
#: fraction).
_BASIC_SLACK = 1.0

_COLOR_FOR_BASIC = {
    "Plains": "W",
    "Island": "U",
    "Swamp": "B",
    "Mountain": "R",
    "Forest": "G",
}


def mana_only(record: dict) -> bool:
    """A land whose every unit is a mana ability or an as-enters replacement
    (the tapped clause, a Thriving land's colour choice): nothing the deck would
    keep it for beyond its mana."""
    if not is_land(record):
        return False
    for tree in trees_for(dict(record)):
        for unit in tree.units:
            if unit.origin == "replacement":
                continue
            if unit.origin == "ability" and all(
                c.concept == "ramp" for c in unit.effects
            ):
                continue
            # A gain-land's "you gain 1 life" is no reason to keep it (the
            # guides cut Jungle Hollow and its kin as tapped lands).
            if (
                unit.origin == "trigger"
                and unit.effects
                and all(c.concept == "gain_life" for c in unit.effects)
            ):
                continue
            return False
    return True


def bounces_or_sacrifices(record: dict) -> bool:
    """A land whose enters trigger returns a land or sacrifices itself (the
    Lairs, Karoo bounce lands) is no mana-base upgrade, untapped or not."""
    for tree in trees_for(dict(record)):
        for unit in tree.units:
            if unit.origin == "trigger" and any(
                c.concept in ("bounce", "sacrifice") for c in unit.effects
            ):
                return True
    return False


def produced(record: Mapping) -> frozenset[str]:
    """The colours of mana the land makes (``produced_mana``, colours only)."""
    return frozenset(c for c in (record.get("produced_mana") or ()) if c in "WUBRG")


_ALL_COLOURS = frozenset("WUBRG")


#: The deck a candidate is read against when the caller has none: a
#: commander-identity land then makes every colour, as the pass always read it.
_NO_DECK = DeckLands((), identity=_ALL_COLOURS)


def land_colours(record: dict, deck: DeckLands | None = None) -> frozenset[str]:
    """The colours a candidate land gives the deck untapped, by the reads the
    colour-screw measure and the audit use, narrowed to a land that makes the
    colour on its own (``card_classify.own_land_colors(strict=True)``: basic land
    types, mana abilities with no mana in their cost and no condition but a land
    type the deck runs — a Verge, a Tainted land —, a colour it gives every land;
    not a filter such as Three Tree City or Opal Palace, nor Spire of Industry's
    artifact condition; spend-restricted mana is not among them — Unclaimed
    Territory's creature type, Plaza of Heroes' legendary spells, Maelstrom of
    the Spirit Dragon's Dragons),
    and the colours its land search finds there in a land that can enter
    untapped by it, shared with the deck's other fetches (``card_classify
    .fetch_finds``'s ``untapped_colors``). A colour a fetch finds only in a
    tapped land (Polluted Delta's green from a Haunted Mire) is not one of them.
    With no deck, a commander-identity land makes every colour."""
    deck = deck if deck is not None else _NO_DECK
    out = own_land_colors(dict(record), deck, strict=True) & _ALL_COLOURS
    found = fetch_finds(dict(record), deck)
    if found is not None:
        out |= found.untapped_colors & _ALL_COLOURS
    return out


@dataclass(frozen=True)
class LandPlan:
    """What the mana-base pass may do: the cuts in order, each with the
    colours its replacement must keep making."""

    cuts: tuple[tuple[dict, frozenset[str]], ...]
    needed: frozenset[str]


def land_plan(
    land_records: Sequence[dict],
    audit: Mapping,
    *,
    keep: Callable[[dict], bool],
) -> LandPlan:
    """The lands a tune may swap, in order: tapped mana-only lands, then basics
    of an over-supplied colour. ``audit`` is ``mana_audit``'s result (its
    ``pip_demand_pct``, ``land_color_production`` and ``land_count``);
    ``keep(record)`` says a land is on the plan (a need or a main lane counts
    it) and must stay. A land making a colour the deck would otherwise lack
    stays: its replacement must make every colour it made that the deck needs,
    so no cut loses a colour."""
    # ``pip_demand_pct`` is a percentage (``mana_audit``): the demand is its share.
    demand = {
        c: float(p) / 100.0 for c, p in (audit.get("pip_demand_pct") or {}).items() if p
    }
    needed = frozenset(demand)
    production: dict[str, int] = dict(audit.get("land_color_production") or {})
    land_count = int(audit.get("land_count") or len(land_records))
    cuts: list[tuple[dict, frozenset[str]]] = []
    seen: set[str] = set()

    def consider(record: dict) -> None:
        name = record.get("name", "")
        if name in seen or keep(record):
            return
        colours = produced(record) & needed
        # A colour this land alone keeps above demand must be replaced, not lost:
        # the swap's add has to make it.
        must = frozenset(
            c
            for c in colours
            if production.get(c, 0) - 1 < demand.get(c, 0.0) * land_count
        )
        seen.add(name)
        cuts.append((record, must))

    for record in land_records:
        if (
            not is_basic_land(record)
            and enters_tapped_unconditionally(record)
            and mana_only(record)
        ):
            consider(record)
    # Surplus basics: the colour over-supplied by the most lands first.
    basics: dict[str, list[dict]] = {}
    for record in land_records:
        colour = _COLOR_FOR_BASIC.get(record.get("name", ""))
        if colour:
            basics.setdefault(colour, []).append(record)
    surplus = sorted(
        ((production.get(c, 0) - demand.get(c, 0.0) * land_count, c) for c in basics),
        reverse=True,
    )
    for excess, colour in surplus:
        if excess < _BASIC_SLACK or (colour not in needed and excess <= 0):
            continue
        spare = int(excess - _BASIC_SLACK) + 1
        for record in basics[colour][:spare]:
            if record.get("name", "") not in seen:
                seen.add(record.get("name", ""))
                cuts.append((record, frozenset()))
    return LandPlan(cuts=tuple(cuts), needed=needed)


def land_candidates(
    pool: Sequence[dict],
    *,
    needed: Collection[str],
    exclude: Collection[str],
    deck: DeckLands | None = None,
) -> list[dict]:
    """The untapped nonbasic lands of ``pool`` (the identity's lands, in the
    search's play-rate order) making at least one needed colour, best first:
    the most needed colours covered, then the fewest colours beyond them, then
    play-rate, then price. A land's colours are :func:`land_colours` (with
    ``deck``, a fetch land's are what it finds there, untapped)."""
    wanted = frozenset(needed)
    out = []
    for card in pool:
        if not is_land(card) or is_basic_land(card) or card.get("name") in exclude:
            continue
        if enters_tapped_unconditionally(card) or bounces_or_sacrifices(card):
            continue
        made = land_colours(card, deck)
        colours = made & wanted
        if not colours:
            continue
        # Coverage counts the colours the deck needs; among lands covering as
        # many, the one with the fewest colours beyond them first (a Golgari
        # dual over City of Brass in a Golgari deck: the guides add the pair's
        # dual, not a rainbow land with a drawback), then play-rate, then price.
        coverage = min(len(colours), len(wanted))
        extra = len(made - wanted)
        out.append(
            (
                -coverage,
                extra,
                edhrec_popularity(card),
                extract_price(card) or 1e9,
                card,
            )
        )
    out.sort(key=lambda t: t[:4])
    return [t[4] for t in out]


def pick_add(
    candidates: Sequence[dict],
    *,
    must: frozenset[str],
    used: Collection[str],
    price_cap: float,
    affordable: Callable[[dict], float | None],
    deck: DeckLands | None = None,
) -> tuple[dict, float] | None:
    """The first candidate making every colour in ``must`` (:func:`land_colours`),
    not yet used, whose cost the purse allows under ``price_cap``."""
    for card in candidates:
        if card.get("name") in used or not must <= land_colours(card, deck):
            continue
        cost = affordable(card)
        if cost is None or cost > price_cap:
            continue
        return card, cost
    return None
