"""Slot budgets vs a family's (soft) deckbuilding template.

Role targets are *nudges* (D8): the hard land/curve gate lives in ``mana_audit``. Each
row reports min/max band, current, remaining (to the floor), and deviation (distance
outside the band) so the build loop can size a "choose up to N" batch and the Tune
surface can rank template gaps.

A :class:`Template` is **bands** (not single points) per format family, stated at the
family's base deck size and scaled to the deck's: the Command Zone template (Ep. 658,
verified multi-source) for the Commander family; a deliberately minimal constructed
template — interaction (sweepers fold in), card draw, and an advisory creature count,
since ramp and wipes are archetype choices in 60-card; and a limited template of
creatures, interaction and curve buckets, with a cube's own form (the creature
count advisory, no interaction ceiling). A row counts by template ROLE
(``roles.role_of`` — a view over the signal path, ADR-0051) or by a plain record
predicate (a type-line or mana-value count, labelled as such: a "threat" is not a
role). ``slot_budgets`` takes an optional ``shape``: ``None`` (the always-on Budgets
panel) uses flat bands; a Shape (the Tune surface, near-complete deck) scales them.
Counterspells fold into a single ``interaction`` role; win-cons and protection are NOT
counted roles here — they are Tier-2 advisory flags (ADR-0024).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING

from mtg_utils._analysis.costs import effective_mana_value
from mtg_utils._analysis.roles import DeckMana, removals_a_game, role_of
from mtg_utils.card_classify import is_creature, is_land
from mtg_utils.formats import Family

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils.hydrated_deck import HydratedDeck


#: A row with no ceiling says so with a ``max`` no deck reaches: the one
#: idiom for it (a band whose top is this, or a row measured in events).
NO_CEILING = 10**3


@dataclass(frozen=True)
class BudgetRow:
    """One template row: what it counts and the band it wants, at the template's base
    size. A row counts a card when any of its ``roles`` is among the card's template
    roles, or — for a plain-fact row — when ``fills`` holds; the two never mix.
    ``advisory`` marks a row shown but never sourced by the tuner and never a cut
    pool (a creature count is a fact about the deck, not a slot to fill)."""

    key: str
    label: str
    band: tuple[int, int]
    roles: tuple[str, ...] = ()
    fills: Callable[[dict], bool] | None = None
    shape_bands: Mapping[str, tuple[int, int]] = field(default_factory=dict)
    advisory: bool = False

    def counts(self, record: dict, roles: frozenset[str] | set[str]) -> bool:
        """Whether ``record`` (with its template ``roles``) fills this row."""
        if self.fills is not None:
            return self.fills(record)
        return bool(roles & set(self.roles))


@dataclass(frozen=True)
class Template:
    """A family's role-count template: ordered rows at ``base_size``. The ``lands``
    row's band always comes from the mana audit's land band (ADR-0041), never from
    here."""

    family: Family
    base_size: int
    rows: tuple[BudgetRow, ...]

    @property
    def has_jobs(self) -> bool:
        """Whether the template names any job beside the land count. One that
        names none (``lands_only``: Competitive Brawl) cannot call a card
        filler for doing no job."""
        return any(r.key != "lands" for r in self.rows)

    def row(self, key: str) -> BudgetRow | None:
        for r in self.rows:
            if r.key == key:
                return r
        return None

    def fills(
        self, key: str, record: dict, roles: frozenset[str] | set[str] | None = None
    ) -> bool:
        """The ONE membership read: whether ``record`` counts toward row ``key`` —
        what ``slot_budgets`` counts by and what a template cut pool trims by."""
        r = self.row(key)
        if r is None:
            return False
        return r.counts(record, roles if roles is not None else role_of(record))

    def bands_for(self, shape: str | None) -> dict[str, tuple[int, int]]:
        """The row→(min,max) bands for a Shape (or the flat bands when None)."""
        return {
            r.key: (r.shape_bands.get(shape, r.band) if shape else r.band)
            for r in self.rows
        }


def _nonland_at_cmc(lo: float, hi: float | None) -> Callable[[dict], bool]:
    def pred(record: dict) -> bool:
        if is_land(record):
            return False
        cmc = float(record.get("cmc", 0.0) or 0.0)
        return cmc >= lo and (hi is None or cmc <= hi)

    return pred


# Command Zone template bands, per 100 cards (min, max). Scaled by deck size for
# Brawl. Shape-scaled overrides (ADR-0024 — the literature scales by archetype, not by
# power bracket) ride on each row; the rest keep the flat band.
COMMANDER_TEMPLATE = Template(
    family="commander",
    base_size=100,
    rows=(
        BudgetRow("lands", "Lands", (36, 38), roles=("lands",)),
        BudgetRow(
            "ramp",
            "Ramp",
            (10, 12),
            roles=("ramp",),
            shape_bands={"aggro": (8, 10)},
        ),
        BudgetRow(
            "card_draw",
            "Card draw",
            (10, 12),
            roles=("card_draw",),
            shape_bands={"control": (10, 14)},
        ),
        BudgetRow(
            "interaction",
            "Interaction",
            (10, 12),
            roles=("interaction",),
            shape_bands={"control": (12, 15), "aggro": (8, 10), "combo": (8, 12)},
        ),
        BudgetRow(
            "board_wipe",
            "Board wipes",
            (3, 4),
            roles=("board_wipe",),
            shape_bands={"control": (5, 7), "aggro": (1, 2), "combo": (2, 3)},
        ),
    ),
)

# 60-card constructed, per 60 cards. Deliberately minimal and honest: interaction
# (sweepers fold in — a control deck's Wraths are its interaction, and there is no
# separate wipe row because wipe density is an archetype choice), card draw, and an
# ADVISORY creature count by type line. No ramp row: a Burn deck at zero ramp is
# on-template; ramp is a Shape read the tuner's efficiency panel reports.
CONSTRUCTED_TEMPLATE = Template(
    family="constructed",
    base_size=60,
    rows=(
        BudgetRow("lands", "Lands", (20, 27), roles=("lands",)),
        BudgetRow(
            "interaction",
            "Interaction (incl. sweepers)",
            (4, 12),
            roles=("interaction", "board_wipe"),
            shape_bands={
                "aggro": (2, 6),
                "midrange": (6, 10),
                "control": (10, 16),
                "combo": (4, 8),
            },
        ),
        BudgetRow(
            "card_draw",
            "Card draw",
            (4, 8),
            roles=("card_draw",),
            shape_bands={"aggro": (0, 6), "control": (6, 12)},
        ),
        BudgetRow(
            "creatures",
            "Creatures (type line)",
            (12, 28),
            fills=is_creature,
            shape_bands={
                "aggro": (20, 28),
                "midrange": (14, 22),
                "control": (4, 10),
                "combo": (6, 16),
            },
            advisory=True,
        ),
    ),
)

#: A big body in a limited game: power 4 or more — what ``set-scan`` and
#: ``pool-colors`` count as the bodies an answer has to handle, and the power from
#: which the limited closer read counts trample (``_tuner.metrics``).
LIMITED_BIG_POWER = 4

# Limited (sealed / draft), per 40 cards: the norms every limited primer agrees on —
# a creature-dense deck, a few answers, a real two- and three-drop count, and a
# capped top end. Ceilings on the drop rows are generous by design; the floor is the
# norm. No Shape bands: a limited deck is midrange by construction.
LIMITED_TEMPLATE = Template(
    family="limited",
    base_size=40,
    rows=(
        BudgetRow("lands", "Lands", (16, 18), roles=("lands",)),
        BudgetRow("creatures", "Creatures (type line)", (14, 17), fills=is_creature),
        BudgetRow(
            "interaction",
            "Interaction (removal, tricks)",
            (3, 8),
            roles=("interaction", "board_wipe"),
        ),
        BudgetRow("two_drops", "Two-drops", (4, 10), fills=_nonland_at_cmc(2, 2)),
        BudgetRow("three_drops", "Three-drops", (3, 8), fills=_nonland_at_cmc(3, 3)),
        BudgetRow("six_plus", "Six-plus drops", (0, 2), fills=_nonland_at_cmc(6, None)),
    ),
)


# A cube's limited deck (ADR-0055's cube amendment): a cube is built to draft
# archetypes a retail set has no room for, so a ten-creature control deck with
# fourteen answers is a deck, not a mistake. The creature count is a fact shown
# beside the rows (the retail norm as its reference), never a slot to fill;
# interaction keeps its floor and has no ceiling. Lands and the curve rows are
# the retail ones: a cube deck still needs its early plays and a capped top end.
def _cube_row(row: BudgetRow) -> BudgetRow:
    if row.key == "creatures":
        return replace(row, advisory=True)
    if row.key == "interaction":
        return replace(row, band=(row.band[0], NO_CEILING))
    return row


CUBE_TEMPLATE = replace(
    LIMITED_TEMPLATE, rows=tuple(_cube_row(row) for row in LIMITED_TEMPLATE.rows)
)

TEMPLATES: dict[str, Template] = {
    t.family: t for t in (COMMANDER_TEMPLATE, CONSTRUCTED_TEMPLATE, LIMITED_TEMPLATE)
}


def template_for(family: Family) -> Template:
    """The template for a format family (``Format.family``)."""
    try:
        return TEMPLATES[family]
    except KeyError:
        msg = f"no template for family {family!r}; expected one of {sorted(TEMPLATES)}"
        raise ValueError(msg) from None


def lands_only(template: Template) -> Template:
    """``template`` with its land row alone: what a format with no role rows
    (``Format.role_rows`` — Competitive Brawl) is measured against. The land
    band comes from the mana audit either way."""
    return replace(template, rows=tuple(r for r in template.rows if r.key == "lands"))


def template_of(hd: HydratedDeck) -> Template:
    """The template a deck is measured against: its family's, or the cube
    template for a limited deck drawn from a cube (``HydratedDeck.pool_kind``).
    Every budgets reader (the tuner, ``slot-budgets``, deck-forge's rows) asks
    here."""
    if hd.pool_kind == "cube":
        return CUBE_TEMPLATE
    template = template_for(hd.format.family)
    if not hd.format.role_rows:
        return lands_only(template)
    return template


def banded_slot_budgets(
    records: Sequence[dict | None],
    land_band: dict,
    *,
    deck_size: int,
    shape: str | None = None,
    template: Template | None = None,
    deck_mana: DeckMana | None = None,
) -> dict[str, dict]:
    """:func:`slot_budgets` over *records* (a deck's ``expanded()`` cards) with the
    lands row set to *land_band*, the mana audit's own ``{floor, top, …}`` readout
    (ADR-0041) — passed in so a caller that already audited never audits twice, and
    no caller re-derives the band."""
    return slot_budgets(
        records,
        deck_size=deck_size,
        shape=shape,
        land_band=(land_band["floor"], land_band["top"]),
        template=template,
        deck_mana=deck_mana,
    )


def slot_budgets(
    records: Sequence[dict | None],
    *,
    deck_size: int = 100,
    shape: str | None = None,
    land_band: tuple[int, int],
    template: Template | None = None,
    deck_mana: DeckMana | None = None,
) -> dict[str, dict]:
    """Return ``{row: {min, max, target, current, remaining, deviation, label,
    advisory}}`` vs the band, in template order.

    ``deviation`` is 0 inside the band, negative when short of the floor, positive when
    over the ceiling. ``remaining`` is the gap up to the floor (0 once in band).
    ``target`` is the band ceiling, kept for the existing Budgets-panel bar.

    ``land_band`` (floor, top) is the deck-specific "lands" row: ``mana_audit``'s
    ``land_band`` (ADR-0041), which every deck carries. It is REQUIRED, so this call
    and the mana verdict provably read the same band — a re-derivation here from this
    call's own ramp tally (scoped to *records*, which callers pass as the main deck
    with commanders excluded) is exactly the second band ADR-0041 exists to
    eliminate, and no longer exists.

    ``template`` is the deck's (``template_of(hd)``); ``None`` is the Commander
    template. ``commander`` is the deck context the ramp row counts under
    (``roles.DeckMana``): a rock whose mana is dead for this commander isn't ramp.
    """
    tmpl = template or COMMANDER_TEMPLATE
    scale = deck_size / tmpl.base_size
    bands = tmpl.bands_for(shape)
    current: dict[str, int] = dict.fromkeys(bands, 0)
    board = deck_mana.board if deck_mana is not None else None
    floor = board.removal_floor if board is not None else None
    events_row = tmpl.row("interaction") if floor is not None else None
    # The deck's expected removals (its interaction and board-wipe cards'),
    # and, for the card counts the floor is told in, what the row's own
    # members remove. In Commander every sweep the board-wipe row counts
    # also passes the interaction row's label (``labels.removes_for_a_row``),
    # so each wipe is a member here too and its removals count among the
    # members'; the average member changes nothing for a deck of today's
    # cards.
    removals, member_removals, members = 0.0, 0.0, 0
    for record in records:
        if not record:
            continue
        roles = role_of(record, deck_mana=deck_mana)
        for row in tmpl.rows:
            if row.counts(record, roles):
                current[row.key] += 1
        if board is not None and events_row is not None:
            worth = removal_worth(record, roles, board)
            removals += worth
            if worth > 0 and events_row.counts(record, roles):
                member_removals += worth
                members += 1
    shift = top_end_ramp_shift(records, scale) if "ramp" in bands else 0
    out: dict[str, dict] = {}
    for row in tmpl.rows:
        lo, hi = bands[row.key]
        if row.key == "lands":
            rmin, rmax = land_band  # already scaled to deck_size
        else:
            rmin = round(lo * scale)
            rmax = NO_CEILING if hi >= NO_CEILING else round(hi * scale)
        if row.key == "ramp":
            rmin += shift
            rmax += shift
        have = current[row.key]
        extra: dict = {}
        if row is events_row and board is not None and floor is not None:
            seen = board.cards_seen / max(1, deck_size)
            average = member_removals / members if members else 1.0
            extra = _removal_floor_row(have, removals, average, seen, floor)
            extra["band_floor"] = rmin
            rmin, rmax = extra.pop("min"), NO_CEILING
        if have < rmin:
            deviation = have - rmin
        elif have > rmax:
            deviation = have - rmax
        else:
            deviation = 0
        out[row.key] = {
            "min": rmin,
            "max": rmax,
            "target": rmax,
            "current": have,
            "remaining": max(0, rmin - have),
            "deviation": deviation,
            "label": row.label,
            "advisory": row.advisory,
            **extra,
        }
        if row.key == "ramp":
            out[row.key]["top_end_shift"] = shift
    return out


#: The template roles whose cards count toward a deck's expected removals: a
#: board wipe is a card that removes several creatures. The floor itself is
#: the board's (``Board.removal_floor``).
REMOVAL_ROLES: frozenset[str] = frozenset({"interaction", "board_wipe"})


def removal_worth(record: dict, roles: Collection[str], board: Board) -> float:
    """What one copy of a card adds to a deck's expected removals before the
    row scales it by the share of the deck a game sees: its removals a game
    (:func:`~mtg_utils._analysis.roles.removals_a_game`) where it holds a
    removal role (:data:`REMOVAL_ROLES`), else nothing; counted once whatever
    roles it holds. The row's sum (:func:`slot_budgets`) and the tuner's
    running count as its swaps land (``_tuner.swaps``' removal guard) both read
    it, so the two cannot drift."""
    return removals_a_game(record, board) if REMOVAL_ROLES & set(roles) else 0.0


def events_row(b: dict) -> bool:
    """Whether a budgets row is measured in events (the removal floor's row,
    :func:`_removal_floor_row`): its ``measure``."""
    return b.get("measure") == "events"


def _removal_floor_row(
    have: int, removals: float, average: float, seen: float, floor: float
) -> dict:
    """The interaction row in events (``measure``): what the deck's removal is
    expected to do over a game (its interaction and board-wipe cards'
    removals times ``seen``, the share of the deck a game sees:
    ``Board.cards_seen`` of the deck's size) against the board's floor
    (``Board.removal_floor``; Dan's decisions, 2026-11-28: measured in two-player
    play, where in 4.9 million 17Lands games a deck expecting under one
    removal loses 0.6 to 1.5 points of win rate in every set, the gain is in
    by two, and more never hurts, so the row is a floor with no ceiling;
    Commander's is stated, a stopgap of 2026-12-03 set where 22 of the 55
    printed precons sit under it). The card fields keep their meaning, so every
    reader of a row still works:

    * ``min`` is the card count at which cutting one more would leave the deck
      short of the floor: the cards held, plus the removal cards that would
      close a gap, less the ones the deck could lose and still expect the
      floor. A card is counted as the row's average member (``average``, its
      members' removals over their count), and never as more than one removal
      (a deck of wipes still counts a kill spell as the card it would add). A
      deck past the floor has ``min`` under its count, so its removal can be
      cut for another row's sake; a deck at or under it cannot. From ``min + 1``
      an upgrade of a removal card may spend its slot on the plan instead
      (``_tuner.swaps``' full job; Dan's decision, 2026-11-29: past the floor,
      whatever the card count).
    * ``max`` is no ceiling (:data:`NO_CEILING`), so nothing is trimmed or held
      back for too much removal.

    ``events_exact`` is ``events`` unrounded and ``seen`` the share that scales
    one card's :func:`removal_worth` into it: the tuner starts its running
    count of the deck's expected removals there and moves it by each swap's
    cards (``_tuner.swaps``' removal guard), so it reads the row's own sum."""
    events = removals * seen
    short = max(0, math.ceil((floor - events) / (min(1.0, average) * seen) - 1e-9))
    spare = int((events - floor) // (average * seen)) if events > floor else 0
    return {
        "measure": "events",
        "min": have + short - spare,
        "target": have + short,
        # Rounded down, so a deck just under the floor never reads as at it.
        "events": math.floor(events * 10) / 10,
        "events_exact": events,
        "seen": seen,
        "events_floor": floor,
    }


#: A card on the deck's top end: mana value five or more on the curve
#: (:func:`effective_mana_value` — a warped or evoked card is cast cheaper).
TOP_END_MV = 5
#: The top-end count the template's ramp band is stated at, per 100 cards: a
#: deck with more wants ramp beyond the band, one per two extra top-end cards.
TOP_END_BASE = 14


def top_end_ramp_shift(records: Sequence[dict | None], scale: float = 1.0) -> int:
    """How far the ramp band rises for a top-heavy deck: one slot per two
    nonland cards of :data:`TOP_END_MV` or more beyond :data:`TOP_END_BASE`
    (scaled to the deck's size). The template's ten to twelve ramp is stated
    for an ordinary curve; the upgrade guides keep sixteen to twenty-two ramp
    in the decks with twenty-five or more five-drops (the Eldrazi precons, the
    Elemental and Dinosaur ones) and trim none of it, where a flat band cut
    the Eldrazi Incursion precon's Talismans for being ramp over by nine and
    the Necron precon's Illuminor Szeras, a guide add, for ramp over by one
    (2026-11-02). The lane's own line, not a rule's."""
    big = sum(
        1
        for r in records
        if r and not is_land(r) and effective_mana_value(r) >= TOP_END_MV
    )
    return max(0, big - round(TOP_END_BASE * scale)) // 2
