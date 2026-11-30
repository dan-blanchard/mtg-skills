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

from mtg_utils._analysis.colour_screw import ColourScrew, colour_screw
from mtg_utils._card_ir.crosswalk.reads import (
    MISSING,
    iter_typed_nodes,
    normalised_keyword_name,
    replacement_event_tag,
    tag_of,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.card_classify import (
    MAX_LAND_HARM,
    DeckLands,
    enters_on_condition,
    enters_tapped_unconditionally,
    enters_untapped,
    extract_price,
    fetch_finds,
    gives_on_tapping,
    is_basic_land,
    is_land,
    land_drawback,
    land_harm,
    mana_source,
    nonland_face,
    own_land_colors,
)
from mtg_utils.card_search import edhrec_popularity
from mtg_utils.companion import ACTIVATED_KEYWORDS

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


#: The keywords the CR defines as activated abilities (``companion
#: .ACTIVATED_KEYWORDS``), as ``reads.normalised_keyword_name`` spells them.
_ACTIVATED_KEYWORDS = frozenset(normalised_keyword_name(k) for k in ACTIVATED_KEYWORDS)


def _spend_effects(node: object) -> bool:
    """Whether a ``Mana`` effect's mana does something to the spell it is spent
    on (phase's ``grants``, CR 106.6)."""
    grants = getattr(node, "grants", None)
    return grants is not MISSING and bool(grants)


def mana_only(record: dict) -> bool:
    """A land whose every unit is a mana ability or an as-enters replacement
    (the tapped clause, a Thriving land's colour choice): nothing the deck would
    keep it for beyond its mana. Not a card with a face that is no land (a
    modal double-faced spell // land — Tangled Florahedron, Glasspool Mimic —
    is a spell the deck can play as a land, CR 712.12: it keeps the card for
    the spell), nor one with a printed keyword that is an activated ability
    (Station, CR 702.184a: "Tap another untapped creature you control: Put a
    number of charge counters on this permanent …" — Evendo, Waking Haven;
    phase keeps such keywords on the card, not as ability units). A
    replacement is an as-enters one only on the card itself entering (CR
    614.1c-d): Dakmor Salvage's dredge, a draw replacement (CR 702.52a), and
    Gond Gate's "Gates you control enter untapped" are more. A mana ability
    whose mana has an additional effect on the spell it is spent on (CR 106.6:
    Boseiju, Who Shelters All's "can't be countered", Hall of the Bandit Lord's
    haste, Path of Ancestry's scry — phase's ``Mana.grants``) is more too."""
    if not is_land(record) or nonland_face(record):
        return False
    trees = trees_for(dict(record))
    if any(
        normalised_keyword_name(k) in _ACTIVATED_KEYWORDS
        for tree in trees
        for k in tree.card_keywords
    ):
        return False
    for tree in trees:
        for unit in tree.units:
            if unit.origin == "replacement":
                if replacement_event_tag(unit.node) == "Moved" and (
                    tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
                ):
                    continue
                return False
            if unit.origin == "ability" and all(
                c.concept == "ramp" and not _spend_effects(c.node) for c in unit.effects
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
    """A land whose enters trigger or replacement returns a land or sacrifices
    one (the Lairs, Karoo bounce lands; Lotus Vale's "sacrifice two untapped
    lands instead", a ``Sacrifice`` cost in its replacement) is no mana-base
    upgrade, untapped or not: it does not enter without giving up another
    land."""
    for tree in trees_for(dict(record)):
        for unit in tree.units:
            if unit.origin == "trigger" and any(
                c.concept in ("bounce", "sacrifice") for c in unit.effects
            ):
                return True
            if unit.origin == "replacement" and any(
                tag_of(n) == "Sacrifice" for n in iter_typed_nodes(unit.node)
            ):
                return True
    return False


def fully_read(record: dict) -> bool:
    """Whether every part of a land's text is read: no ability phase parked
    (an ``Unimplemented`` effect — Paliano, the High City's draft-chosen colours,
    read as any colour), and no "doesn't untap" of its own
    (Forsaken City: its mana is not every turn). A land the pass would add on
    its own must be one whose colours are what its text says."""
    for tree in trees_for(dict(record)):
        for unit in tree.units:
            if any(tag_of(c.node) == "Unimplemented" for c in unit.effects):
                return False
            if unit.origin == "static":
                for sdef in unit.static_defs():
                    if getattr(sdef, "mode", None) == "CantUntap":
                        return False
    return True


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
    multiplayer: bool = True,
) -> LandPlan:
    """The lands a tune may swap, in order: tapped mana-only lands, then basics
    of an over-supplied colour. ``audit`` is ``mana_audit``'s result (its
    ``pip_demand_pct``, ``land_color_production`` and ``land_count``);
    ``keep(record)`` says a land is on the plan (a need or a main lane counts
    it) and must stay. A land making a colour the deck would otherwise lack
    stays: its replacement must make every colour it made that the deck needs,
    so no cut loses a colour. ``multiplayer`` is the game's: in a two-player
    game a bond land is a tapped land (``enters_tapped_unconditionally``)."""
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
            and enters_tapped_unconditionally(record, multiplayer=multiplayer)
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
    multiplayer: bool | None = None,
) -> list[dict]:
    """The untapped nonbasic lands of ``pool`` (the identity's lands, in the
    search's play-rate order) making at least one needed colour, best first:
    the most needed colours covered, then the fewest colours beyond them, then
    play-rate, then price. A land's colours are :func:`land_colours` (with
    ``deck``, a fetch land's are what it finds there, untapped). With ``deck``
    and ``multiplayer`` (the game's), a land that enters tapped "unless" counts
    only when the deck and game meet the condition
    (``card_classify.enters_untapped``); without them, as untapped. Never a land
    whose tapping gives an opponent something (``gives_on_tapping``)."""
    wanted = frozenset(needed)
    out = []
    for card in pool:
        if not is_land(card) or is_basic_land(card) or card.get("name") in exclude:
            continue
        if (
            enters_tapped_unconditionally(card, multiplayer=multiplayer is not False)
            or bounces_or_sacrifices(card)
            or not fully_read(card)
            or land_harm(card, deck if deck is not None else _NO_DECK) > MAX_LAND_HARM
            or gives_on_tapping(card)
        ):
            continue
        if (
            deck is not None
            and multiplayer is not None
            and not enters_untapped(card, deck, multiplayer=multiplayer)
        ):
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


# --- the fixing pass (ADR-0071) ------------------------------------------------

#: A fixing swap must lower the deck's colour screw (``colour_screw``'s ``deck``)
#: by at least this much to be taken: a fifth of a point. Stated: smaller drops
#: are a land trade the measure can't tell from noise in the deck's play. The
#: same step is the tie: adds whose drops are within it of the best are taken as
#: equal, and the cheapest of them wins (a free basic or an owned land before
#: anything bought) — a dearer add must beat the cheap one by more than a step.
FIXING_STEP = 0.002
#: The most of a tune's swaps the fixing pass may take. Stated. The old pass's
#: ``LAND_SWAP_SHARE`` (two of thirty) is too tight for a deck far past the
#: line: a three-colour deck on basics needed four to seven duals to come back
#: under it in E22's precon study. The two passes keep their own shares.
FIXING_SWAP_SHARE = 0.2
#: How many of the adds that do best against the first cut are also scored
#: against every other cut. Stated: every add class is scored against the
#: first cut; these few against the rest.
FIXING_ADDS_RESCORED = 4
#: A colour's own number (``ColourShort.screw``) may rise by this much in any
#: swap with no question asked: the step itself, the change the measure can't
#: tell from noise. Stated. Past it, see :func:`_admissible`.
FIXING_COLOUR_TOLERANCE = FIXING_STEP
#: Lands the measure can't tell apart are ordered by price; within this much of
#: the cheapest (dollars), one with no drawback first, then one that enters
#: untapped with no condition (a Pathway counts as one with a condition: its
#: face is fixed when it is played). Stated: 25 cents, about the spread between
#: one bulk dual and another, so a cent's difference never picks a worse land
#: and a few dollars never buy a marginally better one.
FIXING_PRICE_TIE = 0.25
#: The price ceilings the pass tries, cheapest first: it keeps the cheapest
#: ceiling whose result is within :data:`FIXING_STEP` of the best any ceiling
#: reaches (every result at or under the line counted as the line), so more
#: budget never spends more for the same colour screw. Stated.
FIXING_PRICE_LADDER = (0.0, 0.5, 1.0, 2.0, 5.0, float("inf"))

_COLOUR_NAMES = {
    "W": "white",
    "U": "blue",
    "B": "black",
    "R": "red",
    "G": "green",
    "C": "colorless",
}


def short_colours(screw: ColourScrew) -> frozenset[str]:
    """The colours the deck is short of: those whose own pips fail past the line
    (``ColourShort.screw``); with none past it (the deck's number is over the
    line from many colours at once), every colour above the deck's own number."""
    over = frozenset(c.colour for c in screw.colours if c.screw > screw.line)
    if over:
        return over
    return frozenset(c.colour for c in screw.colours if c.screw >= screw.deck)


#: Why a fixing cut is cut (``cuts._cut_why``'s reasons).
CUT_OFF_COLOUR = "fixing"
CUT_SHORT_BASIC = "fixing_basic"
CUT_TO_BALANCE = "fixing_balance"


def fixing_cuts(
    lands: Sequence[tuple[dict, int]],
    short: Collection[str],
    deck: DeckLands,
    *,
    keep: Callable[[dict], bool],
) -> list[tuple[dict, str]]:
    """The lands a fixing swap may cut, in the stated order (the tie-break; the
    pass scores every cut by the deck's number): first the lands that make none
    of the short colours — the basic held most, then a land making no colour at
    all (a colourless utility land) —, then the basics of a short colour, the one
    held most first (a dual of two short colours can do its job and more). Each
    with why (:data:`CUT_OFF_COLOUR`, :data:`CUT_SHORT_BASIC`). Never a land
    ``keep`` holds (a main lane or a commander need counts it), never a nonbasic
    land that makes a short colour."""
    short_set = frozenset(short)
    ranked: list[tuple[int, int, int, str, dict, str]] = []
    for record, copies in lands:
        if copies <= 0 or keep(record):
            continue
        made = own_land_colors(record, deck) | (
            found.colors
            if (found := fetch_finds(dict(record), deck)) is not None
            else frozenset()
        )
        name = str(record.get("name", ""))
        basic = is_basic_land(record)
        if not made & short_set:
            ranked.append((0, 0 if basic else 1, -copies, name, record, CUT_OFF_COLOUR))
        elif basic:
            ranked.append((1, 0, -copies, name, record, CUT_SHORT_BASIC))
    ranked.sort(key=lambda t: t[:4])
    return [(r, why) for *_k, r, why in ranked]


def fixing_adds(
    pool: Sequence[dict],
    short: Collection[str],
    deck: DeckLands,
    *,
    exclude: Collection[str],
    basics: Sequence[dict] = (),
    multiplayer: bool = True,
    basic_colours: Collection[str] | None = None,
) -> list[dict]:
    """The lands a fixing swap may add, in order: the untapped lands making a
    short colour that make it on their own (:func:`land_candidates`, fetch lands
    by what they find), and the basics of each colour of ``basic_colours`` (the
    deck's colours; the short ones without it: free, from the pool or
    ``basics``, the deck's own). Which swap is allowed is the pass's
    (:func:`_admissible`): a basic of a colour that isn't short may still lower
    the deck's number (a Forest for a Swamp black has to spare)."""
    wanted = frozenset(short)
    basic_wanted = frozenset(basic_colours) if basic_colours is not None else wanted
    seen: set[str] = set()
    out: list[dict] = []
    for r in land_candidates(
        pool, needed=wanted, exclude=exclude, deck=deck, multiplayer=multiplayer
    ):
        name = str(r.get("name", ""))
        if name not in seen:
            seen.add(name)
            out.append(r)
    for r in [*pool, *basics]:
        name = str(r.get("name", ""))
        if (
            name not in seen
            and is_basic_land(r)
            and "Snow" not in str(r.get("type_line", ""))
            and own_land_colors(r, deck) & basic_wanted
        ):
            seen.add(name)
            out.append(r)
    return out


def _colours_of(card: dict, deck: DeckLands) -> frozenset[str]:
    src = mana_source(card, deck)
    return frozenset(src.colors) if src is not None else frozenset()


def _worst(screw: ColourScrew) -> str:
    """The colour with the highest own number."""
    return max(screw.colours, key=lambda c: (c.screw, c.colour)).colour


def _worst_drop(now: ColourScrew, after: ColourScrew) -> float:
    """How much a swap lowers the worst colour's own number (before the swap)."""
    worst = _worst(now)
    was = next(c.screw for c in now.colours if c.colour == worst)
    got = next((c.screw for c in after.colours if c.colour == worst), was)
    return was - got


def _admissible(
    now: ColourScrew,
    after: ColourScrew,
    cut: dict,
    add: dict,
    short: frozenset[str],
    deck: DeckLands,
) -> str | None:
    """Why a swap's cut is cut, when the swap is progress; ``None`` when it is
    not. A colour with lands to spare may give some up to help any short
    colour; no colour is pushed past the line, or further past it, except to
    help the worst. For every colour whose own number rises by more than
    :data:`FIXING_COLOUR_TOLERANCE`: it may end at or under the line; it may
    end above the line only if the swap lowers the worst colour's number (the
    colour with the highest own number before the swap) by more than the same
    tolerance. So the worst colour is never made worse, and a spare colour is
    never pushed past the line to help a colour that is not the worst.

    The reason is read off what the two lands make, so it is always true:
    :data:`CUT_OFF_COLOUR` for a cut making no short colour,
    :data:`CUT_SHORT_BASIC` for one making short colours the add makes too, with
    another, and :data:`CUT_TO_BALANCE` otherwise."""
    was = {c.colour: c.screw for c in now.colours}
    helps_worst = _worst_drop(now, after) > FIXING_COLOUR_TOLERANCE
    for c in after.colours:
        if c.screw <= was.get(c.colour, 1.0) + FIXING_COLOUR_TOLERANCE:
            continue
        if c.screw <= after.line or helps_worst:
            continue
        return None
    cut_makes = _colours_of(cut, deck)
    add_makes = _colours_of(add, deck)
    lost = cut_makes & short
    if not lost:
        return CUT_OFF_COLOUR
    if not lost - add_makes and add_makes - cut_makes:
        return CUT_SHORT_BASIC
    return CUT_TO_BALANCE


def _no_swap_helps(fixer: Fixer) -> str:
    """Why the pass stops though swaps lower the deck's number: every one
    would push a colour past the line without helping the worst colour. The
    worst colour, and by how many lands, from the measure's own "short by"
    read."""
    full = colour_screw(
        [(r, q) for r, q in fixer.cards.values() if q],
        commanders=fixer.commanders,
        multiplayer=fixer.multiplayer,
    )
    worst = max(full.colours, key=lambda c: c.screw)
    name = _COLOUR_NAMES.get(worst.colour, worst.colour)
    by = (
        f"short by {worst.more_sources} lands"
        if worst.more_sources
        else "short by more lands than any count fixes"
    )
    return (
        "every land swap that lowers the colour screw would push a colour past "
        "the line, or further past it, without helping the worst colour: "
        f"{name} is {by} ({worst.screw:.0%} of its cards can't be paid on time)"
    )


def _source_class(card: dict, deck: DeckLands) -> tuple:
    """What a land is to the measure in ``deck``: two lands with the same
    class are the same source, so the pass scores one of them."""
    src = mana_source(card, deck)
    if src is None:
        return ("none",)
    return (
        src.colors,
        src.grants,
        src.found,
        src.echo,
        tuple(sorted((r.colors, r.kinds, r.spell_types) for r in src.restricted)),
    )


class Fixer:
    """The deck as the fixing pass changes it, re-measured exactly
    (``colour_screw``) after each swap it tries; a swap's measure is cached and
    ``calls`` counts the measures made."""

    def __init__(
        self,
        cards: Sequence[tuple[dict, int]],
        *,
        commanders: Sequence[dict],
        multiplayer: bool,
        identity: Collection[str] | None,
        cache: dict[tuple, ColourScrew] | None = None,
    ) -> None:
        self.cards: dict[str, tuple[dict, int]] = {
            str(r.get("name", "")): (r, q) for r, q in cards
        }
        self.commanders = list(commanders)
        self.multiplayer = multiplayer
        self.identity = identity
        self.calls = 0
        self._cache: dict[tuple, ColourScrew] = {} if cache is None else cache
        self.now = self.measure(self.cards)
        self._start = tuple(self.cards.values())

    def fresh(self) -> Fixer:
        """The deck as it started, sharing this fixer's measures."""
        return Fixer(
            list(self._start),
            commanders=self.commanders,
            multiplayer=self.multiplayer,
            identity=self.identity,
            cache=self._cache,
        )

    def deck(self) -> DeckLands:
        return DeckLands.of(
            [r for r, _q in self.cards.values()] + self.commanders,
            self.identity,
            quantities={n: q for n, (_r, q) in self.cards.items()},
        )

    def measure(self, cards: Mapping[str, tuple[dict, int]]) -> ColourScrew:
        key = tuple(sorted((n, q) for n, (_r, q) in cards.items() if q))
        got = self._cache.get(key)
        if got is None:
            self.calls += 1
            got = colour_screw(
                [(r, q) for r, q in cards.values() if q],
                commanders=self.commanders,
                multiplayer=self.multiplayer,
                short_by=False,
            )
            self._cache[key] = got
        return got

    def swapped(self, cut: dict, add: dict) -> dict[str, tuple[dict, int]]:
        out = dict(self.cards)
        cut_name = str(cut.get("name", ""))
        rec, q = out[cut_name]
        out[cut_name] = (rec, q - 1)
        add_name = str(add.get("name", ""))
        have = out.get(add_name, (add, 0))[1]
        out[add_name] = (add, have + 1)
        return out

    def try_swap(self, cut: dict, add: dict) -> ColourScrew:
        return self.measure(self.swapped(cut, add))

    def take(self, cut: dict, add: dict) -> None:
        self.cards = self.swapped(cut, add)
        self.now = self.measure(self.cards)

    def lands(self) -> list[tuple[dict, int]]:
        return [(r, q) for r, q in self.cards.values() if q and is_land(r)]


def fixing_reason(before: ColourScrew, after: ColourScrew, add_name: str) -> str:
    """The swap's reason in the measure's own figures: the short colour it helps
    most, before and after, and the deck's number."""
    was = {c.colour: c.screw for c in before.colours}
    now = {c.colour: c.screw for c in after.colours}
    colour = max(was, key=lambda c: (was[c] - now.get(c, was[c]), was[c]))
    name = _COLOUR_NAMES.get(colour, colour)
    return (
        f"fixing: the deck could not pay its {name} spells' {name} mana on time "
        f"{was[colour]:.0%} of the time; {add_name} brings that to "
        f"{now.get(colour, 0.0):.0%} (colour screw {before.deck:.1%} → "
        f"{after.deck:.1%}, line {before.line:.0%})"
    )


@dataclass(frozen=True)
class FixingSetup:
    """What the fixing pass reads (``tune`` builds it only for a deck past the
    line): the library as ``(record, copies)``, the commanders, whether the game
    is multiplayer (the measure's draw), the commander identity (``None``
    without a commander) and the lands the plan keeps."""

    cards: tuple[tuple[dict, int], ...]
    commanders: tuple[dict, ...]
    multiplayer: bool
    identity: frozenset[str] | None
    keep: Callable[[dict], bool]


@dataclass
class _Add:
    """An add the pass may take, with what orders it among equals."""

    card: dict
    price: float
    free: bool
    drawback: bool
    conditional: bool
    order: int


def _cheapest(adds: Sequence[_Add]) -> _Add:
    """Among adds the measure can't tell apart: a free one first; else by price,
    with no drawback, then no condition, first only among those within
    :data:`FIXING_PRICE_TIE` of the cheapest."""
    free = [a for a in adds if a.free]
    pool = free or list(adds)
    floor = min(a.price for a in pool)
    near = [a for a in pool if a.price <= floor + FIXING_PRICE_TIE]
    return min(near, key=lambda a: (a.drawback, a.conditional, a.price, a.order))


def _conditional(card: dict) -> bool:
    """For the ordering: a land that enters untapped only on a condition, or a
    Pathway, whose face is fixed when played."""
    if enters_on_condition(card):
        return True
    faces = card.get("card_faces") or []
    return (
        card.get("layout") == "modal_dfc"
        and len(faces) == 2
        and all("Land" in str(f.get("type_line", "")) for f in faces)
    )


@dataclass
class _Run:
    fixer: Fixer
    steps: list[dict]
    stop: str
    spent: float


def _greedy(
    setup: FixingSetup,
    fixer: Fixer,
    *,
    land_pool: Sequence[dict],
    exclude: Collection[str],
    cap: int,
    room: Callable[[], int],
    cut_ok: Callable[[dict], bool],
    cost: Callable[[dict], float | None],
    free: Callable[[dict], bool],
    ceiling: float,
    purse: float,
    take: Callable[[dict, dict, float, str, str], None] | None,
) -> _Run:
    """One greedy run of the pass, adds priced at most ``ceiling`` and the
    whole at most ``purse``; ``take`` books each swap (``None``: a dry run)."""
    steps: list[dict] = []
    spent = 0.0
    taken = 0
    stop = ""
    # A nonbasic land is added once (the Commander family's singleton; a
    # 60-card deck's second copy of one land is no fixing the first wasn't).
    added: set[str] = set()
    used: dict[str, int] = {}
    while True:
        now = fixer.now
        if now.deck <= now.line:
            stop = "under the line"
            break
        if taken >= cap or room() - (0 if take else taken) <= 0:
            stop = f"the fixing pass's share of the swaps ({cap}) is spent"
            break
        deck_now = fixer.deck()
        short = frozenset(short_colours(now))
        cut_classes: dict[tuple, dict] = {}
        for record, _why in fixing_cuts(
            fixer.lands(), short, deck_now, keep=setup.keep
        ):
            name = str(record.get("name", ""))
            if take is None and used.get(name, 0) >= _held(setup, name):
                continue
            if cut_ok(record):
                cut_classes.setdefault(_source_class(record, deck_now), record)
        cuts = list(cut_classes.values())
        by_class: dict[tuple, list[_Add]] = {}
        basics = [r for r, _q in fixer.lands() if is_basic_land(r)]
        for order, card in enumerate(
            fixing_adds(
                land_pool,
                short,
                deck_now,
                exclude=set(exclude) | added,
                basics=basics,
                multiplayer=setup.multiplayer,
                basic_colours=frozenset(c.colour for c in now.colours) - {"C"},
            )
        ):
            price = cost(card)
            # a ceiling admits the price tie past it, so the ladder never
            # picks a worse land for a few cents (0: free adds only)
            slack = FIXING_PRICE_TIE if ceiling > 0 else 0.0
            if price is None or price > ceiling + slack or spent + price > purse:
                continue
            by_class.setdefault(_source_class(card, deck_now), []).append(
                _Add(
                    card,
                    price,
                    free(card),
                    land_drawback(card, deck_now),
                    _conditional(card),
                    order,
                )
            )
        adds = sorted(
            (_cheapest(group) for group in by_class.values()),
            key=lambda a: (not a.free, a.price, a.order),
        )
        if not cuts:
            stop = (
                "no land to cut: every land makes a short colour or the plan counts it"
            )
            break
        if not adds:
            stop = "no affordable land makes a colour the deck is short of"
            break
        tried: list[tuple[float, int, dict, _Add, ColourScrew]] = []
        for add in adds:
            after = fixer.try_swap(cuts[0], add.card)
            tried.append((now.deck - after.deck, 0, cuts[0], add, after))
        best_adds = sorted(tried, key=lambda t: -t[0])[:FIXING_ADDS_RESCORED]
        for ci, record in enumerate(cuts[1:], start=1):
            for _d, _c, _r, add, _a in best_adds:
                after = fixer.try_swap(record, add.card)
                tried.append((now.deck - after.deck, ci, record, add, after))
        # Progress only (``_admissible``), the cut's reason read off the lands.
        scored = []
        for drop, ci, record, add, after in tried:
            why = _admissible(now, after, record, add.card, short, deck_now)
            if why is not None:
                scored.append((drop, ci, record, add, after, why))
        raw_top = max(t[0] for t in tried)
        top = max((t[0] for t in scored), default=0.0)
        if top < FIXING_STEP:
            stop = (
                _no_swap_helps(fixer)
                if raw_top >= FIXING_STEP
                else "no affordable land that makes a short colour, and no basic, "
                f"lowers the colour screw by {FIXING_STEP:.1%} or more"
            )
            break
        # The near-best: every swap that brings the deck to the line, or, when
        # none does, every drop within the step of the best; among them the
        # cheapest add (``_cheapest``), then the cuts' stated order.
        near = [t for t in scored if t[4].deck <= now.line and t[0] >= FIXING_STEP]
        if not near:
            near = [t for t in scored if t[0] >= max(FIXING_STEP, top - FIXING_STEP)]
        # Among them, the swaps that lower the worst colour most (within the
        # step of the most), then the cheapest add (stated).
        helped = [_worst_drop(now, t[4]) for t in near]
        most = max(helped)
        near = [t for t, h in zip(near, helped, strict=True) if h >= most - FIXING_STEP]
        pick = _cheapest([t[3] for t in near])
        drop, _ci, record, add, after, why = min(
            (t for t in near if t[3] is pick), key=lambda t: (t[1], -t[0])
        )
        if take is not None:
            take(
                record,
                add.card,
                add.price,
                fixing_reason(now, after, str(add.card.get("name", ""))),
                why,
            )
        steps.append(
            {
                "cut": record.get("name"),
                "add": add.card.get("name"),
                "cost": add.price,
                "before": round(now.deck, 4),
                "after": round(after.deck, 4),
            }
        )
        fixer.take(record, add.card)
        spent += add.price
        used[str(record.get("name", ""))] = used.get(str(record.get("name", "")), 0) + 1
        if not is_basic_land(add.card):
            added.add(str(add.card.get("name", "")))
        taken += 1
    return _Run(fixer, steps, stop, spent)


def _held(setup: FixingSetup, name: str) -> int:
    return sum(q for r, q in setup.cards if r.get("name") == name)


def fixing_pass(
    setup: FixingSetup,
    *,
    land_pool: Sequence[dict],
    exclude: Collection[str],
    cap: int,
    room: Callable[[], int],
    cut_ok: Callable[[dict], bool],
    cost: Callable[[dict], float | None],
    take: Callable[[dict, dict, float, str, str], None],
    free: Callable[[dict], bool] = is_basic_land,
    purse: float = float("inf"),
) -> dict:
    """The fixing pass (ADR-0071), greedy on the deck's own number. Each step:

    - the cuts (:func:`fixing_cuts`, the ones ``cut_ok`` allows) and the
      affordable adds (:func:`fixing_adds`, never one in ``exclude``: the deck's
      own nonbasic lands and the tune's rejected adds), each grouped by what it
      is to the measure (one land per class: :func:`_cheapest`, the first cut);
    - every add class is re-measured exactly in place of the first cut, and the
      :data:`FIXING_ADDS_RESCORED` best of them in place of every other cut;
    - a swap counts only if it is progress (:func:`_admissible`: no colour
      pushed past the line, or further past it, except to help the worst);
    - among the near-best swaps (every one that brings the deck to the line;
      when none does, those within :data:`FIXING_STEP` of the largest drop) the
      ones that lower the worst colour most (within the step), then the
      cheapest add (:func:`_cheapest`: free first, then by price, no drawback
      and no condition first within :data:`FIXING_PRICE_TIE`), then the cut's
      stated order.

    It is first run dry at each price ceiling of :data:`FIXING_PRICE_LADDER`
    (adds at most that dear, the whole at most ``purse``, the land money left)
    and run for real at the cheapest ceiling whose result is within the step of
    the best: more budget never spends more for the same result.

    It stops when the deck is at or under the line, when no allowed swap lowers
    it by :data:`FIXING_STEP` (saying so, and which colour is short by how many
    lands, when some swap would only by making a short colour worse), or when
    its share of the swaps (``cap``), the tune's (``room``) or the purse
    (``cost`` returns ``None``) runs out. Each swap keeps the land count.
    ``take(cut, add, cost, reason, cut_why)`` books a swap.

    Returns the account: the measure before and after, the short colours, the
    swaps, the measures made, the price ceiling kept and why it stopped."""
    start = Fixer(
        setup.cards,
        commanders=setup.commanders,
        multiplayer=setup.multiplayer,
        identity=setup.identity,
    )
    before = start.now
    common = {
        "land_pool": land_pool,
        "exclude": exclude,
        "cap": cap,
        "room": room,
        "cut_ok": cut_ok,
        "cost": cost,
        "free": free,
        "purse": purse,
    }
    calls = 0
    results: list[tuple[float, float]] = []
    for ceiling in FIXING_PRICE_LADDER:
        dry = start.fresh()
        run = _greedy(setup, dry, ceiling=ceiling, take=None, **common)
        calls += dry.calls
        results.append((ceiling, max(run.fixer.now.deck, before.line)))
        if run.fixer.now.deck <= before.line:
            break
    best = min(r for _c, r in results)
    ceiling = next(c for c, r in results if r <= best + FIXING_STEP)
    real = start.fresh()
    run = _greedy(setup, real, ceiling=ceiling, take=take, **common)
    calls += real.calls + start.calls
    after = run.fixer.now
    return {
        "before": round(before.deck, 4),
        "after": round(after.deck, 4),
        "line": before.line,
        "short_before": sorted(short_colours(before))
        if before.deck > before.line
        else [],
        "short_after": sorted(short_colours(after)) if after.deck > after.line else [],
        "swaps": len(run.steps),
        "steps": run.steps,
        "measures": calls,
        "price_ceiling": None if ceiling == float("inf") else ceiling,
        "stop": run.stop,
    }
