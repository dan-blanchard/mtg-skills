"""The protection number for "can't be countered", slice P4 (ADR-0070's amendment
"can't be countered: the countered share"; the design
``drafts/design-protection.md`` section 2.5; the owner's decisions 16 and 86).

A spell that can't be countered keeps what a counter would have taken (CR 101.2:
the "can't" wins; CR 701.6a: a countered spell is removed from the stack and put
into its owner's graveyard; CR 113.6g: the ability itself works on the stack). The
share a counter takes is ``p_c(kind, band)``, the share of YOUR spells of that kind
and printed mana-value band an opposing counter stopped
(``data/countered_share.json``, written by
``~/mtg/tuner-work/cause-graph/impact/p4-ward/plan/countered_share_inputs.py`` from
the countered-share run 3: measured on creature and other permanent spells,
inferred on instants and sorceries). The run left the 57 "can't be countered" cards
out of its denominators: ``p_c`` is what OTHER spells of their kind and cost suffer.

THE SPELL ITSELF ("This spell can't be countered"): for each of the card's own
numbers F (every other family's figure on the board, INFO figures left out), its
kept part is ``p_c x F`` in F's unit; the parts in points of win chance are added
together (:attr:`Kept.points`, added to the protection family's points), every
other part stays apart in its own unit, never added. A card whose own numbers all
read 0 reads 0 with :data:`NO_NUMBER`. A conditional line ("if X is 5 or more")
reads the one condition value (the owner's decision 80, quick pass).

A GROUP ("Creature spells you control can't be countered"): your casts of the kind
it names over its turns out (``cost_impact``'s measured own casts,
``data/own_cast_rates.json``) times ``p_c`` pooled over the kind's bands by the
run's casts: COUNTERS DODGED, events (answers stopped), their worth unsized.

BRAWL AND COMMANDER (decision 86): limited's ``p_c`` CARRIED, known to read low
(opposing counter supply unread); Commander's three-opponent reading (about x1.3)
is printed in the data file, never read.

Read by nothing on the swap loop's path. This module holds no number but 0 and 1.
"""

from __future__ import annotations

import functools
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from mtg_utils._analysis.card_reads import whole
from mtg_utils._analysis.links.cost_impact import _measured, kind_of
from mtg_utils._analysis.links.draw_impact import _condition
from mtg_utils._analysis.links.impact import Board, stays_as
from mtg_utils._analysis.links.protection import ProtectionLink, card_protection_links

VERB = "cant_be_countered"
POINTS = "points of win chance"
MEASURED = "measured"
CARRIED = "carried"
STATED = "stated"
INFERRED = "inferred"
#: A figure whose status the readout could not record (``families.UNRECORDED``, which
#: this module cannot import at load: a test pins the two equal).
UNRECORDED = "unrecorded"
#: the quick pass's status (``families.QUICK``; a test pins the two equal): worst
QUICK = "quick pass"
_ORDER = (MEASURED, INFERRED, CARRIED, UNRECORDED, STATED, QUICK)
CREATURE = "creature"
OTHER = "other"
SPELLS = "instant or sorcery"
_LIMITED = "limited"
_INFO = "INFO"
_PROTECTION = "protection"
#: The cost family's part for the card's own cast (``cost_impact.mana_saved``): the
#: saving happens at the cast, countered or not, so the spell never keeps it (its
#: gross and its part in mana that had a use). The gross saving for your spells carries
#: the INFO word, so ``own_figures`` keeps ``yours_used``, never the gross ``yours``.
_COST = "cost"
_OWN_CAST = ("own_arrival", "own_arrival_used")

# ── the words: why a link reads 0 ───────────────────────────────────────────────
NO_NUMBER = "can't be countered: the spell's own numbers read nothing"
UNREAD_KIND = "a group's spells: a kind the countered share does not hold"
SYMMETRIC = "every player's spells can't be countered: the opponents' part unread"
FOR_A_TURN = "can't be countered for a turn or a use: its casts unread"
A_LAND = "a land is never countered: no spell"
BACK_FACE = "can't be countered on a face other than the front: that face unread"
WORDS: tuple[str, ...] = (
    NO_NUMBER,
    UNREAD_KIND,
    SYMMETRIC,
    FOR_A_TURN,
    A_LAND,
    BACK_FACE,
)

# ── the inputs, named with their status ─────────────────────────────────────────
SHARE = "the countered share p_c by kind and band (M-U)"
OWN_CASTS = "your casts of the kind while it is out (own_cast_rates.json)"
CONDITION = "the one condition value (decision 80, quick pass)"
KEPT_INFO = (
    "INFO: kept from a counter (p_c x the card's own number), never added to the points"
)

#: a measured kind of the cost links' spell filter (``cost_impact.kind_of``) -> the
#: countered share's kinds it pools
_POOLS: Mapping[str, tuple[str, ...]] = {
    "all": (CREATURE, OTHER, SPELLS),
    "creature": (CREATURE,),
    "non:creature": (OTHER, SPELLS),
    "noncreature": (OTHER, SPELLS),
    "instant_sorcery": (SPELLS,),
    "instant": (SPELLS,),
    "sorcery": (SPELLS,),
    "artifact": (OTHER,),
    "enchantment": (OTHER,),
    "planeswalker": (OTHER,),
    "battle": (OTHER,),
}
#: ``impact.stays_as`` -> the countered share's kind
_KINDS: Mapping[str, str] = {
    "creature": CREATURE,
    "planeswalker": OTHER,
    "other": OTHER,
    "spell": SPELLS,
}


@functools.cache
def countered_share_input() -> Mapping[str, Any]:
    """``data/countered_share.json``: ``p_c`` and the casts by kind and band."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/countered_share.json")
    return json.loads(path.read_text(encoding="utf-8"))


def band(mana_value: float) -> str:
    """The run's printed mana-value band (``meta.bands``: ``lo-hi``, the last
    ``lo+``) of ``mana_value``."""
    bands = countered_share_input()["meta"]["bands"]
    for name in bands[:-1]:
        if mana_value <= int(name.split("-")[-1]):
            return name
    return bands[-1]


def share_status(kind: str, board: Board) -> str:
    """``p_c``'s status: the file's on limited (measured, inferred), carried on
    Brawl and Commander (decision 86)."""
    if board.name != _LIMITED:
        return CARRIED
    return str(countered_share_input()["status"][kind])


def share(kind: str, mana_value: float) -> float:
    """``p_c(kind, band)``."""
    return float(countered_share_input()["p_c"][kind][band(mana_value)])


def pooled(kinds: Sequence[str]) -> float:
    """``p_c`` over ``kinds``' bands, each weighted by the run's casts."""
    data = countered_share_input()
    casts = [
        (data["casts"][k][b], data["p_c"][k][b]) for k in kinds for b in data["p_c"][k]
    ]
    total = sum(c for c, _p in casts)
    return sum(c * p for c, p in casts) / total if total else 0.0


def worst(*statuses: str) -> str:
    """The worst of ``statuses`` (measured < inferred < carried < unrecorded < stated
    < quick pass: the coverage summary's order for a card's worst input)."""
    got = [s for s in statuses if s in _ORDER]
    return max(got, key=_ORDER.index) if got else ""


def _info(words: Sequence[str]) -> bool:
    return any(w.startswith(_INFO) for w in words)


def own_figures(card: dict, board: Board) -> tuple[tuple[str, float, str, str], ...]:
    """(part, value, unit, status) of every number of the card's own on ``board``:
    every other family's figures but INFO ones, the protection family's own left
    out (it reads this module). A figure's status is the one the readout reads
    (``families.figure_status``)."""
    # the registry reads this module through the protection number: read it at call time
    from mtg_utils._analysis.links import families as fm

    card = whole(card)  # the spell keeps every number of its card, whatever is chosen
    out: list[tuple[str, float, str, str]] = []
    for fam in fm.FAMILIES:
        if fam.name == _PROTECTION or fam.read is None:
            continue
        if not any(fam.built(card, side) for side in fam.sides):
            continue
        rows = [r for _link, r in fm.link_rows(fam, card, board)]
        out += [
            (
                f"{fam.name}: {f.part}",
                f.value,
                f.unit,
                fm.figure_status(f.status, rows),
            )
            for f in fam.read(card, board, None)
            if f.value
            and not _info(f.words)
            and not (fam.name == _COST and f.part in _OWN_CAST)
        ]
    from mtg_utils._analysis.card_reads import part_of
    from mtg_utils._analysis.links import choices as ch

    face_up = next((o for o in ch.card_options(card) if ch.is_casting(o)), None)
    for cfam in fm.CARD_FAMILIES:
        # a second cast reads every family again on its own board, this one among
        # them: its kept part is counted there, never here (and never in a loop)
        if cfam.name == fm.SECOND_CAST or cfam.row(card, board) is None:
            continue
        out += [
            (f"{cfam.name}: {f.part}", f.value, f.unit, f.status or fm.UNRECORDED)
            for f in cfam.read(
                part_of(card, face_up) if face_up and cfam.name == fm.BODY else card,
                board,
                None,
            )
            if f.value and not _info(f.words)
        ]
    return tuple(out)


@dataclass(frozen=True)
class Kept:
    """A card's "can't be countered" number: ``points`` (the kept parts in points
    of win chance, together), ``parts`` (every kept part, (name, value, unit,
    status), the points ones included), ``dodged`` (a group's counters dodged,
    events), ``status`` (the worst of what is read), the words of the links read 0,
    the inputs with their statuses."""

    points: float = 0.0
    parts: tuple[tuple[str, float, str, str], ...] = ()
    dodged: float = 0.0
    status: str = ""
    words: tuple[str, ...] = ()
    inputs: tuple[tuple[str, str], ...] = ()


def why(link: ProtectionLink, card: dict) -> str:
    """Why ``link`` reads 0 whatever the board (``""``: it is read)."""
    if link.back_face:
        return BACK_FACE
    if link.protects == "spell":
        return A_LAND if stays_as(card) not in _KINDS else ""
    if link.whose != "yours":
        return SYMMETRIC
    if link.lasting != "static":
        return FOR_A_TURN
    if kind_of(link.types, link.narrowed) not in _POOLS:
        return UNREAD_KIND
    return ""


def _own(link: ProtectionLink, card: dict, board: Board) -> Kept:
    """The spell's own line: ``p_c x F`` for each of its own numbers F."""
    kind = _KINDS[stays_as(card)]
    p = share(kind, float(card.get("cmc") or 0))
    status = share_status(kind, board)
    inputs = [(SHARE, status)]
    if link.conditional:
        p *= _condition(None)
        status = worst(status, STATED)
        inputs.append((CONDITION, STATED))
    parts = tuple(
        (name, p * value, unit, worst(status, fig) or status)
        for name, value, unit, fig in own_figures(card, board)
    )
    if not parts:
        return Kept(words=(NO_NUMBER,))
    points = [(n, v, u, s) for n, v, u, s in parts if u == POINTS]
    return Kept(
        points=sum(v for _n, v, _u, _s in points),
        parts=parts,
        # the status of what is added to the points, else of every part
        status=worst(*(s for _n, _v, _u, s in points or parts)),
        inputs=tuple(inputs),
    )


def _group(link: ProtectionLink, card: dict, board: Board) -> Kept:
    """A group's counters dodged: your casts of its kind over its turns out times
    ``p_c`` pooled over the kind."""
    which = kind_of(link.types, link.narrowed)
    kinds = _POOLS[which]
    status = worst(*(share_status(k, board) for k in kinds))
    casts = _measured(card, board, "yours", which, "mean", "")
    cast_status = MEASURED if board.name == _LIMITED else CARRIED
    return Kept(
        dodged=casts * pooled(kinds),
        status=worst(status, cast_status),
        inputs=((SHARE, status), (OWN_CASTS, cast_status)),
    )


def link_kept(link: ProtectionLink, card: dict, board: Board) -> Kept:
    """One "can't be countered" link's :class:`Kept` on ``board`` (0 with its
    word where unread)."""
    word = why(link, card)
    if word:
        return Kept(words=(word,))
    return (
        _own(link, card, board)
        if link.protects == "spell"
        else _group(link, card, board)
    )


def link_value(
    link: ProtectionLink, card: dict, board: Board
) -> tuple[float, str, str]:
    """(value, status, word) of one link for the coverage row: its kept points,
    else its first kept part in that part's unit, else a group's counters
    dodged."""
    got = link_kept(link, card, board)
    value = got.points or next((x[1] for x in got.parts), 0.0) or got.dodged
    return (
        value,
        got.status if value else "",
        "" if value else next(iter(got.words), ""),
    )


def kept(card: dict, board: Board) -> Kept:
    """``card``'s "can't be countered" number on ``board`` (the module's formula):
    its own line's kept parts and every group's counters dodged."""
    got = [
        link_kept(link, card, board)
        for link in card_protection_links(card)
        if link.verb == VERB
    ]
    read = [k for k in got if k.status]
    return Kept(
        points=sum(k.points for k in read),
        parts=tuple(x for k in read for x in k.parts),
        dodged=sum(k.dodged for k in read),
        status=worst(*(k.status for k in read)),
        words=tuple(dict.fromkeys(w for k in got for w in k.words)),
        inputs=tuple(dict.fromkeys(r for k in read for r in k.inputs)),
    )


__all__ = [
    "KEPT_INFO",
    "WORDS",
    "Kept",
    "countered_share_input",
    "kept",
    "link_kept",
    "link_value",
    "own_figures",
    "pooled",
    "share",
    "why",
]
