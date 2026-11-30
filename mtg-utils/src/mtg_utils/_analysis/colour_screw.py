"""Colour screw: the chance a spell can't be cast on curve for lack of colour.

The question is the one the colour balance's comparison of shares cannot answer:
on the turn a deck first has the mana for a spell, can the lands it has drawn
make the spell's colours? It is asked per spell and summed over the deck.

**One spell.** A spell is screwed when, among the cards seen by the turn it is
asked on, there is no way to pay each coloured pip with a different mana source
that can pay it (a matching of pips to sources: :func:`match_pips`).

- **Its pips** (:func:`spell_pips`). A coloured symbol is paid with mana of its
  colour; ``{C}`` with colorless mana. A hybrid symbol such as ``{W/U}`` is one
  pip either colour can pay (CR 107.4e: it "can be paid with either white or
  blue mana"; ``{C/W}`` likewise with colorless or white). A monocolored hybrid
  symbol ``{2/W}`` "can be paid with either one [white] mana or two mana of any
  type" (CR 107.4e) and a Phyrexian symbol ``{W/P}`` "either with one mana of
  its color or by paying 2 life" (CR 107.4f), so neither can be colour-screwed:
  both are read as generic. ``{X}`` is generic and counts 0, and snow ``{S}`` is
  read as generic (a stated limit).
- **The turn and the cards seen.** It is asked on turn N, N its mana value (an
  ``{X}`` counting 0; at least its number of pips, and at least 1). By then a
  player has seen 7 + N - 1 cards on the play and 7 + N on the draw (CR 103.8a:
  in a two-player game the player who plays first skips their first draw; CR
  103.8c: in any other multiplayer game nobody does). A two-player deck is on the
  draw in :data:`TWO_PLAYER_DRAW_SHARE` of its games; a multiplayer one always
  draws. Mulligans are not modelled: the opening hand is seven random cards.
  Turn N is the earliest it can be cast; a card cast later has seen more cards,
  so the number is the harshest case.
- **What is conditioned on.** At least N lands among the cards seen (all the
  deck's lands, for a spell costing more than the deck has lands): the deck has
  hit its land drops, so a failure is colour, not mana. The lands it plays are
  the ones the spell needs (the player is taken to pick its land drops for this
  spell).
- **The sources.** A land counts with the colours it makes in THIS deck
  (``card_classify.mana_source``): its basic land types (CR 305.6), its own mana
  abilities (one with an "Activate only if you control a [basic land type]" when
  the deck runs that type), the lands its search can find here, shared among the
  deck's fetches, and a colour it gives every land. Restricted mana counts only
  for the spells it can be spent on (``card_classify.restricted_mana_pays``). A
  nonland source (a Signet, a mana creature, a spell or enters trigger that puts
  a land onto the battlefield) of mana value below N counts as one more source
  of its colours when it was among the cards seen by turn N - 1 ((n - 1) / n of
  the cards seen by turn N) and was cast: a source seen in time is cast in
  :data:`NONLAND_CAST_SHARE` of games (stated) times the chance the deck can pay
  its own colours on its own turn (this measure, over the lands alone: Birds of
  Paradise is no source in a deck with no green). A nonland source does not
  count toward the N lands: it fixes, it is not read as ramp here.
- **Colours given to every land.** A source that gives every land of yours a
  colour while it is on the battlefield (Urborg, Tomb of Yawgmoth; Chromatic
  Lantern, cast in time) is read exactly: in the cards seen with one, every land
  also makes that colour.
- **Exactly.** The lands seen are a multivariate hypergeometric draw over
  classes of sources (what each makes, projected on the spell's colours), the
  nonland cards seen another, independent given the number of lands. Each is
  enumerated exactly over its classes, the count of each class capped at the
  pips it can serve, and Hall's condition decides the matching: the pips can be
  paid iff for every set T of the spell's colours, the sources making a colour
  in T are at least the pips that only colours in T can pay. Nothing is sampled:
  the answer is the same every run.

**The deck.** :attr:`ColourScrew.deck` is the copy-weighted mean over the deck's
nonland spells (a spell with no coloured pip scores 0), the commander counted as
one more spell that is always in hand, and also reported apart; the line
(:data:`FIXING_LINE`) is read against it, as the measurement calibrated it.
:attr:`ColourScrew.coloured` is the same mean over the spells with a coloured
pip only (colourless spells dilute ``deck``). Each colour reports how much of its
spells' screw it causes alone (the chance its own pips can't be paid) and how
many more of the deck's lands would have to make it (as a dual in place of a
land of another colour) to bring that under the line.

The numbers marked *stated* below are not measured; ``FIXING_LINE`` is measured
(ADR-0071).
"""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache

from mtg_utils.card_classify import (
    DeckLands,
    ManaSource,
    is_land,
    mana_source,
    restricted_mana_pays,
)

#: The share of a two-player deck's games it is on the draw. CR 103.1 leaves the
#: choice of who plays first to the players; half is this module's stated share.
TWO_PLAYER_DRAW_SHARE = 0.5
#: The share of games a nonland mana source seen in time, whose colours the
#: deck can pay, is cast before the spell. Stated, not measured.
NONLAND_CAST_SHARE = 0.8
#: The deck's colour screw past which more fixing is needed: the audit says so
#: and the tuner swaps fixing lands in until the deck is back under it (ADR-0071).
#: Dan's decision, 2026-11-30: 0.15, "the level where the loss shows in every
#: set" — against 17Lands games of the same skill, colour count and card
#: quality, decks past 0.15 lose, past two standard errors in each of six sets
#: (E22, ``~/mtg/tuner-work/cause-graph/e22-colour-screw.md``). Measured on
#: draft decks; Commander's own line is not measured.
FIXING_LINE = 0.15
#: How many spells the readout lists as worst.
WORST_SPELLS = 5
#: The most extra sources a colour's "short by" searches before giving up.
_MOST_MORE = 20
#: The most distinct colour grants (Urborg, Chromatic Lantern ...) a spell's
#: count follows exactly; more are dropped (a stated limit).
_MOST_GRANTS = 3

#: The colours a pip can ask for: the five, and colorless (``{C}``).
_COLOURS = "WUBRGC"
_SYMBOL = re.compile(r"\{([^}]+)\}")


# --- the matching ------------------------------------------------------------


def match_pips(
    pips: Mapping[str, int], sources: Sequence[Iterable[str]]
) -> dict[int, int] | None:
    """Match each coloured pip to a distinct mana source that can pay it.

    Bipartite matching (Kuhn's algorithm) between pip slots and sources. A pip is
    keyed by the colours that can pay it: ``"U"``, or ``"UR"`` for a hybrid
    ``{U/R}``. Each source lists the colours it can make (empty = generic only).
    A multicolour source fills a pip of any colour it makes, but only one pip.
    Returns ``{slot_index: source_index}`` for a full matching, else ``None``."""
    slots = [key for key, count in pips.items() for _ in range(count)]
    if len(slots) > len(sources):
        return None
    options = [set(s) for s in sources]
    source_to_slot: dict[int, int] = {}

    def augment(slot_idx: int, visited: set[int]) -> bool:
        for si, made in enumerate(options):
            if si in visited or not any(c in made for c in slots[slot_idx]):
                continue
            visited.add(si)
            if si not in source_to_slot or augment(source_to_slot[si], visited):
                source_to_slot[si] = slot_idx
                return True
        return False

    for slot_idx in range(len(slots)):
        if not augment(slot_idx, set()):
            return None
    return {slot: src for src, slot in source_to_slot.items()}


def pips_coverable(pips: Mapping[str, int], sources: Sequence[Iterable[str]]) -> bool:
    """Can the coloured pips be paid by the given sources (:func:`match_pips`)?"""
    return match_pips(pips, sources) is not None


# --- a spell's cost ----------------------------------------------------------


def spell_cost(card: Mapping) -> str:
    """The mana cost a spell is cast for: the record's own, a split card's first
    half, else its first face with a cost (a transform card's front face, a modal
    double-faced card's front)."""
    cost = str(card.get("mana_cost") or "")
    if cost:
        return cost.partition(" // ")[0]
    for face in card.get("card_faces") or ():
        if face.get("mana_cost"):
            return str(face["mana_cost"])
    return ""


def cost_mana_value(cost: str) -> int:
    """The mana value of a cost string (CR 202.3: the total amount of mana in
    it): its generic number, 2 for a ``{2/W}``, ``{X}`` 0, one for any other
    symbol."""
    total = 0
    for sym in _SYMBOL.findall(cost):
        if sym.isdigit():
            total += int(sym)
        elif sym.startswith("2/"):
            total += 2
        elif sym not in ("X", "Y", "Z"):
            total += 1
    return total


def _pip_key(sym: str) -> str | None:
    """The colours that can pay one symbol, as a key in ``_COLOURS`` order, or
    ``None`` for a symbol that never asks a colour (generic, ``{X}``, ``{2/W}``,
    Phyrexian, snow)."""
    parts = sym.split("/")
    if "P" in parts or parts[0] == "2":
        return None
    if all(p in _COLOURS for p in parts):
        return "".join(c for c in _COLOURS if c in parts)
    return None


def spell_pips(card: Mapping) -> tuple[int, dict[str, int]]:
    """``(mana value, pips)`` of the cost :func:`spell_cost` reads, the pips keyed
    by the colours that can pay each (:func:`match_pips`)."""
    cost = spell_cost(card)
    pips: dict[str, int] = {}
    for sym in _SYMBOL.findall(cost):
        key = _pip_key(sym)
        if key:
            pips[key] = pips.get(key, 0) + 1
    return cost_mana_value(cost), pips


# --- the exact engine ----------------------------------------------------------


def _subsets(k: int) -> tuple[int, ...]:
    return tuple(range(1, 1 << k))


def _stage(
    classes: Sequence[tuple],
    total: int,
    n_max: int,
    caps: tuple[int, ...],
    subsets: tuple[int, ...],
    grants: tuple[int, ...] = (),
    echo_cap: int = 0,
) -> dict[int, dict[tuple[tuple[tuple[int, ...], ...], int], float]]:
    """``{cards drawn: {(coverages, grants seen): probability}}`` for a draw of
    that many cards from ``total``, of which ``classes`` are sources: ``(mask,
    cards, counts, grant[, fetch])`` — the spell colours it serves as a bit
    mask, how many cards, the chance a drawn one counts (binomial thinning), the
    index of the colour grant it carries (-1 for none), and whether it is a
    fetch land whose colours come from the lands it finds. The rest serve
    nothing. With ``caps`` twice as long as ``subsets`` the fetches' coverage is
    kept in the second half, capped apart (by the lands the deck holds for
    them to find).

    Coverage ``Y[T]`` is the number of counted sources serving a colour of the
    subset ``T``, capped at ``caps[T]``. With ``grants`` (the grants' colour
    masks; given only for the lands, whose colours they change) a coverage is
    kept for every set of grants that may be active: under the grant set A each
    land also serves the colours A gives.

    A class with ``fetch`` 2 is an echo (Reflecting Pool): it serves a colour
    only while another land seen makes it, so it adds no coverage here; the
    state's ``seen`` keeps, beside the grant bits (bits 0-7), the union of the
    colours the other lands seen serve (bits 8-15) and the echoes seen, capped
    at ``echo_cap`` (bits 16 on). :func:`_screw` resolves them."""
    dual = len(caps) == 2 * len(subsets)
    zero = tuple(0 for _ in caps)
    blank = tuple(0 for _ in subsets)
    variants = 1 << len(grants)
    adds = tuple(
        sum(g for i, g in enumerate(grants) if a >> i & 1) for a in range(variants)
    )
    start = tuple(zero for _ in range(variants))
    states: dict[tuple[tuple[tuple[int, ...], ...], int, int], float] = {
        (start, 0, 0): 1.0
    }
    used = 0
    for mask, size, q, grant, *half in classes:
        used += size
        kind = half[0] if half else 0
        fetch = kind == 1
        echo = kind == 2

        def inc_of(m: int, *, fetch: bool = fetch) -> tuple[int, ...]:
            base = tuple(1 if m & t else 0 for t in subsets)
            if not dual:
                return base
            return blank + base if fetch else base + blank

        incs = tuple(inc_of(mask | adds[a]) for a in range(variants))
        new: dict[tuple[tuple[tuple[int, ...], ...], int, int], float] = defaultdict(
            float
        )
        for (ys, drawn, seen), w in states.items():
            for k in range(min(size, n_max - drawn) + 1):
                wk = w * math.comb(size, k)
                if q >= 1.0:
                    outcomes = ((k, 1.0),)
                else:
                    outcomes = tuple(
                        (j, math.comb(k, j) * q**j * (1 - q) ** (k - j))
                        for j in range(k + 1)
                    )
                for j, pj in outcomes:
                    if j and echo:
                        drawn_echo = min(echo_cap, (seen >> 16) + j)
                        nys = ys
                        nseen = (seen & 0xFFFF) | (drawn_echo << 16)
                        if grant >= 0:
                            nseen |= 1 << grant
                    elif j:
                        nys = tuple(
                            tuple(
                                min(a + j * b, c)
                                for a, b, c in zip(y, inc, caps, strict=True)
                            )
                            for y, inc in zip(ys, incs, strict=True)
                        )
                        nseen = seen | (1 << grant) if grant >= 0 else seen
                        if echo_cap:
                            nseen |= mask << 8
                    else:
                        nys, nseen = ys, seen
                    new[(nys, drawn + k, nseen)] += wk * pj
        states = new
    rest = total - used
    out: dict[int, dict[tuple[tuple[tuple[int, ...], ...], int], float]] = defaultdict(
        lambda: defaultdict(float)
    )
    for (ys, drawn, seen), w in states.items():
        for k in range(min(rest, n_max - drawn) + 1):
            out[drawn + k][(ys, seen)] += w * math.comb(rest, k)
    for drawn, dist in out.items():
        norm = math.comb(total, drawn)
        for key in dist:
            dist[key] /= norm
    return out


@lru_cache(maxsize=65536)
def _screw(
    slots: tuple[tuple[int, int], ...],
    k: int,
    lands: tuple[tuple[int, int, int, int], ...],
    land_total: int,
    others: tuple[tuple[int, int, float, int], ...],
    library: int,
    turn: int,
    seen: tuple[tuple[int, float], ...],
    grants: tuple[int, ...] = (),
    supply: tuple[int, ...] = (),
    echo: int = 0,
) -> float:
    """The chance the pips can't be paid on ``turn``, given at least that many
    lands among the cards seen. ``slots`` ``(colour mask, pips)``: the spell's
    pips by the colours that can pay them, over its ``k`` colours; ``lands``
    ``(mask, grant, fetch, cards)`` per land class; ``others`` ``(mask, cards,
    counts, grant)`` per nonland source class; ``seen`` ``(cards seen,
    weight)`` (on the play and on the draw); ``grants`` the colour masks every
    land gains while a source carrying the grant is out; ``supply`` per subset T
    of the spell's colours, how many of the lands the fetches can find make a
    colour of T: the fetches seen and those lands seen pay at most that many
    pips of T between them (several fetches can't all find the deck's one Sunken
    Hollow, nor find the Mountain already drawn); ``echo`` the colour mask a
    Reflecting Pool can make, each colour only where another land seen makes it
    (its land classes are marked ``fetch`` 2)."""
    subsets = _subsets(k)
    # Hall's condition over the colours: the pips only colours in T can pay
    # need as many sources making a colour of T.
    caps = tuple(sum(n for m, n in slots if not m & ~t) for t in subsets)
    width = len(subsets)
    land_caps = caps
    fetch_caps = tuple(min(c, s) for c, s in zip(caps, supply, strict=False))
    if any(f == 1 for _m, _g, f, _c in lands) and fetch_caps != caps:
        # The fetches' shared supply binds only where it is short of the pips;
        # elsewhere their coverage is the rest's (the same answer, faster).
        land_caps = caps + fetch_caps
    else:
        lands = tuple((m, g, 2 if f == 2 else 0, c) for m, g, f, c in lands)
    nonland_total = library - land_total
    n_max = min(library, max(n for n, _w in seen))
    land_dist = _stage(
        tuple((m, c, 1.0, g, f) for m, g, f, c in lands),
        land_total,
        n_max,
        land_caps,
        subsets,
        grants,
        echo_cap=sum(n for _m, n in slots) if echo else 0,
    )
    other_dist = _stage(others, nonland_total, n_max, caps, subsets)
    need = min(turn, land_total)
    screw = 0.0
    weight = 0.0
    for n_raw, share in seen:
        n = min(n_raw, library)
        hit = 0.0
        fail = 0.0
        for ell in range(need, min(land_total, n) + 1):
            u = n - ell
            if u > nonland_total:
                continue
            p_ell = (
                math.comb(land_total, ell)
                * math.comb(nonland_total, u)
                / math.comb(library, n)
            )
            if not p_ell:
                continue
            miss = 0.0
            for (ys1, s1), p1 in land_dist[ell].items():
                for (ys2, s2), p2 in other_dist[u].items():
                    active = (s1 | s2) & 0xFF
                    y1 = ys1[active]
                    echoes = s1 >> 16
                    if echoes:
                        # a Pool serves the colours the other lands seen serve
                        granted = sum(
                            g for i, g in enumerate(grants) if active >> i & 1
                        )
                        made = echo & (((s1 >> 8) & 0xFF) | granted)
                        if made:
                            plain = tuple(
                                a + (echoes if made & t else 0)
                                for a, t in zip(y1[:width], subsets, strict=True)
                            )
                            y1 = plain + y1[width:]
                    if len(y1) > width:
                        # the fetches' coverage, capped apart, joins the rest
                        y1 = tuple(
                            a + b for a, b in zip(y1[:width], y1[width:], strict=True)
                        )
                    y2 = ys2[0]
                    if any(a + b < c for a, b, c in zip(y1, y2, caps, strict=True)):
                        miss += p1 * p2
            hit += p_ell
            fail += p_ell * miss
        if hit:
            screw += share * fail / hit
            weight += share
    return screw / weight if weight else 0.0


# --- the deck ------------------------------------------------------------------


@dataclass(frozen=True)
class SpellScrew:
    """One spell's colour screw."""

    name: str
    mana_value: int
    #: Its pips, keyed by the colours that can pay each (``"RG"``: ``{R/G}``).
    pips: dict[str, int]
    copies: int
    #: The chance it can't be cast on curve for lack of colour.
    screw: float
    #: Per pip key, the chance those pips alone can't be paid (the colours it is
    #: short of).
    by_colour: dict[str, float]
    commander: bool = False


@dataclass(frozen=True)
class ColourShort:
    """One colour the deck's spells ask for."""

    colour: str
    #: The deck's lands that make it, and its nonland sources that do.
    lands: int
    nonland_sources: int
    #: Copies of spells with a pip only that colour pays.
    spells: int
    #: The copy-weighted mean, over those spells, of the chance the colour's own
    #: pips can't be paid.
    screw: float
    #: How many more of the deck's lands would have to make it (lands that
    #: don't, each also making it, as a dual in place of a land of another
    #: colour) to bring ``screw`` to the line; ``None`` when no number does.
    more_sources: int | None


@dataclass(frozen=True)
class ColourScrew:
    """A deck's colour screw (:func:`colour_screw`)."""

    #: The copy-weighted mean over the nonland spells (the commander included):
    #: the number the line is read against.
    deck: float
    #: The commander's own (the worst of two partners); ``None`` without one.
    commander: float | None
    colours: tuple[ColourShort, ...]
    worst: tuple[SpellScrew, ...]
    spells: tuple[SpellScrew, ...]
    line: float
    needs_fixing: bool
    #: The same mean over the spells with a coloured pip only.
    coloured: float = 0.0

    def to_json(self) -> dict:
        """The audit's JSON block."""

        def spell(s: SpellScrew) -> dict:
            return {
                "name": s.name,
                "mana_value": s.mana_value,
                "pips": s.pips,
                "copies": s.copies,
                "screw": round(s.screw, 4),
                "short": {c: round(v, 4) for c, v in s.by_colour.items() if v > 0},
                "commander": s.commander,
            }

        return {
            "deck": round(self.deck, 4),
            "coloured_spells": round(self.coloured, 4),
            "commander": None if self.commander is None else round(self.commander, 4),
            "line": self.line,
            "needs_fixing": self.needs_fixing,
            "colours": [
                {
                    "colour": c.colour,
                    "lands": c.lands,
                    "nonland_sources": c.nonland_sources,
                    "spells": c.spells,
                    "screw": round(c.screw, 4),
                    "more_sources": c.more_sources,
                }
                for c in self.colours
            ],
            "worst": [spell(s) for s in self.worst],
            "stated": {
                "two_player_draw_share": TWO_PLAYER_DRAW_SHARE,
                "nonland_cast_share": NONLAND_CAST_SHARE,
            },
        }


@dataclass(frozen=True)
class _Spell:
    name: str
    record: Mapping
    mana_value: int
    pips: dict[str, int]
    copies: int
    commander: bool

    @property
    def turn(self) -> int:
        """The turn it is asked on: its mana value, at least its pips, at
        least 1."""
        return max(self.mana_value, sum(self.pips.values()), 1)


def _mask(colours: str, made: Iterable[str]) -> int:
    got = set(made)
    return sum(1 << i for i, c in enumerate(colours) if c in got)


def _made_for(spell: Mapping, source: ManaSource) -> frozenset[str]:
    """The colours ``source`` can pay ``spell`` with: its any-use colours and the
    restricted mana that can be spent on it."""
    made = set(source.colors)
    for restricted in source.restricted:
        if restricted_mana_pays(restricted, dict(spell)):
            made |= restricted.colors
    return frozenset(made)


class _Deck:
    """The deck's sources, read once."""

    def __init__(
        self,
        cards: Sequence[tuple[Mapping, int]],
        identity: frozenset[str] | None,
        draw_share: float,
        *,
        commanders: Sequence[Mapping] = (),
    ) -> None:
        # The command zone is no part of the library, but a commander is a
        # permanent of the deck's (Bloom Tender, Plaza of Heroes count it).
        records = [dict(r) for r, _q in cards] + [dict(r) for r in commanders]
        quantities = {str(r.get("name", "")): q for r, q in cards}
        quantities.update({str(r.get("name", "")): 1 for r in commanders})
        self.deck_lands = DeckLands.of(records, identity, quantities=quantities)
        self.library = sum(q for _r, q in cards)
        self.lands: list[tuple[ManaSource, int]] = []
        self.land_names: list[str] = []
        self.others: list[tuple[ManaSource, int, dict]] = []
        for record, copies in cards:
            rec = dict(record)
            source = mana_source(rec, self.deck_lands)
            if is_land(rec):
                if source is not None:
                    self.lands.append((source, copies))
                    self.land_names.append(str(rec.get("name", "")))
            elif source is not None:
                self.others.append((source, copies, rec))
        self.land_total = sum(q for _s, q in self.lands)
        self.targets = frozenset(
            str(r.get("name", "")) for r, _q in self.deck_lands.fetch_targets
        )
        self.draw_share = draw_share
        self._castable: dict[str, float] = {}

    def seen(self, turn: int) -> tuple[tuple[int, float], ...]:
        """``(cards seen by turn, share)`` on the play and on the draw."""
        out = []
        if self.draw_share < 1.0:
            out.append((7 + turn - 1, 1.0 - self.draw_share))
        if self.draw_share > 0.0:
            out.append((7 + turn, self.draw_share))
        return tuple(out)

    def castable(self, record: dict) -> float:
        """The chance the deck's lands pay a nonland source's own pips on its own
        turn (this measure, the lands alone)."""
        name = str(record.get("name", ""))
        if name not in self._castable:
            mv, pips = spell_pips(record)
            turn = max(mv, sum(pips.values()), 1)
            self._castable[name] = 1.0 - self.screw(record, pips, turn, lands_only=True)
        return self._castable[name]

    def screw(
        self,
        spell: Mapping,
        pips: Mapping[str, int],
        turn: int,
        *,
        extra: tuple[str, int] | None = None,
        lands_only: bool = False,
    ) -> float:
        """The chance ``pips`` can't be paid for ``spell`` on ``turn``. ``extra``
        ``(colour, k)`` gives the colour to k of the lands that don't make it,
        keeping what they made (a dual in place of a land of another colour:
        the "short by" search)."""
        colours = "".join(c for c in _COLOURS if any(c in key for key in pips))
        if not colours:
            return 0.0
        slots = tuple(sorted((_mask(colours, key), n) for key, n in pips.items()))
        # The colour grants that matter for this spell, by their mask here.
        grant_masks: list[int] = []

        def grant_of(source: ManaSource) -> int:
            m = _mask(colours, source.grants)
            if not m:
                return -1
            if m not in grant_masks:
                if len(grant_masks) >= _MOST_GRANTS:
                    return -1
                grant_masks.append(m)
            return grant_masks.index(m)

        land_counts: Counter[tuple[int, int, int]] = Counter()
        echo_mask = 0
        targets = self.targets
        for (source, copies), name in zip(self.lands, self.land_names, strict=True):
            made = _made_for(spell, source)
            m = _mask(colours, made)
            # A land whose colours for this spell come only from its search is
            # a fetch, and a land a fetch can find is one of their targets: the
            # two share the copies the deck holds (a Mountain drawn is not there
            # for an Evolving Wilds to find).
            fetch = int(
                bool(m) and (name in targets or not _mask(colours, made - source.found))
            )
            pool = _mask(colours, source.echo)
            if not m and pool:
                # Reflecting Pool: a second source of a colour another land seen
                # makes, never the first (``card_classify.echo_colors``).
                fetch = 2
                echo_mask |= pool
            land_counts[(m, grant_of(source), fetch)] += copies
        if extra is not None:
            colour, k = extra
            bit = 1 << colours.index(colour)
            for key in sorted(land_counts, key=lambda mg: (mg[0] & bit, mg)):
                if k <= 0:
                    break
                mask, g, _fetch = key
                if mask & bit:
                    continue
                moved = min(k, land_counts[key])
                land_counts[key] -= moved
                land_counts[(mask | bit, g, 0)] += moved
                k -= moved
            if k > 0:
                return math.nan
        seen = self.seen(turn)
        others: tuple[tuple[int, int, float, int], ...] = ()
        if not lands_only:
            # A card seen by turn N was among those seen by turn N - 1 with
            # chance (n - 1) / n; on the play and on the draw n differs by one,
            # and the thinning takes their average (a difference under 0.01).
            n_avg = sum(n * s for n, s in seen) / sum(s for _n, s in seen)
            early = (n_avg - 1) / n_avg
            other_counts: Counter[tuple[int, float, int]] = Counter()
            for source, copies, record in self.others:
                if source.mana_value >= turn:
                    continue
                m = _mask(colours, _made_for(spell, source))
                g = grant_of(source)
                if not m and g < 0:
                    continue
                q = NONLAND_CAST_SHARE * self.castable(record) * early
                if q > 0:
                    other_counts[(m, round(q, 6), g)] += copies
            others = tuple(
                sorted((m, c, q, g) for (m, q, g), c in other_counts.items())
            )
        # A land that serves none of the spell's colours still gains a grant's
        # (built after the nonland sources, whose grants count too).
        lands = tuple(
            sorted(
                (m, g, f, c)
                for (m, g, f), c in land_counts.items()
                if c and (m or g >= 0 or f == 2 or grant_masks)
            )
        )
        supply = self.supply(colours) if any(f == 1 for _m, _g, f, _c in lands) else ()
        return _screw(
            slots,
            len(colours),
            lands,
            self.land_total,
            others,
            self.library,
            turn,
            seen,
            tuple(grant_masks),
            supply,
            echo_mask,
        )

    def supply(self, colours: str) -> tuple[int, ...]:
        """Per subset T of ``colours``, the copies of the lands the deck's
        fetches can find that make a colour of T."""
        masks = []
        for r, q in self.deck_lands.fetch_targets:
            source = mana_source(dict(r), self.deck_lands)
            if source is not None:
                masks.append((_mask(colours, source.colors - source.found), q))
        return tuple(sum(q for m, q in masks if m & t) for t in _subsets(len(colours)))


def colour_screw(
    cards: Sequence[tuple[Mapping, int]],
    *,
    commanders: Sequence[Mapping] = (),
    multiplayer: bool = False,
    line: float = FIXING_LINE,
    short_by: bool = True,
) -> ColourScrew:
    """The colour screw of a deck: ``cards`` the library as ``(record, copies)``
    (commanders not among them), ``commanders`` the command zone (their colour
    identity is what a commander-identity source makes; with none, nothing — CR
    903.4f), ``multiplayer`` whether the game has more than two players (CR
    103.8c: then every player draws on their first turn). ``short_by=False``
    skips each colour's "how many more lands" search (``more_sources`` is then
    ``None`` for a short colour): the tuner's fixing pass, which re-measures a
    deck many times, needs only the numbers. Pure and deterministic; see the
    module docstring for the definition."""
    identity: frozenset[str] | None = None
    if commanders:
        identity = frozenset(
            c for r in commanders for c in (r.get("color_identity") or ())
        )
    deck = _Deck(
        cards,
        identity,
        1.0 if multiplayer else TWO_PLAYER_DRAW_SHARE,
        commanders=commanders,
    )
    spells: list[_Spell] = []
    for record, copies in cards:
        if is_land(dict(record)):
            continue
        mv, pips = spell_pips(record)
        spells.append(
            _Spell(
                str(record.get("name", "")), record, mv, pips, copies, commander=False
            )
        )
    for record in commanders:
        mv, pips = spell_pips(record)
        spells.append(
            _Spell(str(record.get("name", "")), record, mv, pips, 1, commander=True)
        )

    results: list[SpellScrew] = []
    for s in spells:
        screw = deck.screw(s.record, s.pips, s.turn)
        by_colour = {
            key: deck.screw(s.record, {key: n}, s.turn)
            for key, n in sorted(s.pips.items())
        }
        results.append(
            SpellScrew(
                s.name,
                s.mana_value,
                dict(s.pips),
                s.copies,
                screw,
                by_colour,
                s.commander,
            )
        )

    copies = sum(r.copies for r in results)
    deck_screw = sum(r.screw * r.copies for r in results) / copies if copies else 0.0
    coloured_copies = sum(r.copies for r in results if r.pips)
    coloured = (
        sum(r.screw * r.copies for r in results if r.pips) / coloured_copies
        if coloured_copies
        else 0.0
    )
    commander_screws = [r.screw for r in results if r.commander]
    colours = []
    for colour in _COLOURS:
        needing = [
            (s, r) for s, r in zip(spells, results, strict=True) if colour in s.pips
        ]
        if not needing:
            continue
        weight = sum(r.copies for _s, r in needing)
        screw = sum(r.by_colour[colour] * r.copies for _s, r in needing) / weight
        more: int | None = 0
        if screw > line and not short_by:
            more = None
        elif screw > line:
            more = None
            for k in range(1, _MOST_MORE + 1):
                values = [
                    deck.screw(
                        s.record,
                        {colour: s.pips[colour]},
                        s.turn,
                        extra=(colour, k),
                    )
                    for s, _r in needing
                ]
                if any(math.isnan(v) for v in values):
                    break
                if (
                    sum(
                        v * r.copies for v, (_s, r) in zip(values, needing, strict=True)
                    )
                    / weight
                    <= line
                ):
                    more = k
                    break
        colours.append(
            ColourShort(
                colour=colour,
                lands=sum(q for src, q in deck.lands if colour in src.colors),
                nonland_sources=sum(
                    q for src, q, _r in deck.others if colour in src.colors
                ),
                spells=weight,
                screw=screw,
                more_sources=more,
            )
        )
    worst = tuple(
        sorted((r for r in results if r.screw > 0), key=lambda r: (-r.screw, r.name))[
            :WORST_SPELLS
        ]
    )
    return ColourScrew(
        deck=deck_screw,
        commander=max(commander_screws) if commander_screws else None,
        colours=tuple(colours),
        worst=worst,
        spells=tuple(results),
        line=line,
        needs_fixing=deck_screw > line,
        coloured=coloured,
    )
