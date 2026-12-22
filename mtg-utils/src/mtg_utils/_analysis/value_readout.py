"""THE VALUE READOUT: what every number family says about each card of a deck, each in
its own unit, side by side (ADR-0073, its amendment "the value readout").

``deck-tune --values`` (``tune(..., values=True)``) prints it. It GATES NOTHING: no
swap, score, lane, need page or default output reads it, and without the flag the tool's
output is what it was. It ADDS NOTHING UP and CONVERTS NOTHING: the families' numbers
are in different units (creatures removed, mana made, mana that had a use, cards,
creature tokens, life points, ...) that no exchange rate joins yet, so a card's record
holds one :class:`~mtg_utils._analysis.links.families.Figure` per part of each number,
each with its unit, and no field sums across units or parts (a symmetric effect's parts
are kept apart: the owner's decision 11 of 2026-12-16).

Each figure says where it comes from (``measured``, ``carried``, ``stated``, or
``unrecorded`` where its family records no status for that number yet), and each
family what it leaves at 0 (its words: unsized, unread, not counted, no number yet).
For the card: which of its abilities no number reads (the coverage query's classes,
``links.ability_classes``) and its class (covered, partly, unread), so a reader sees
what the numbers leave out.

The families, their numbers and units are the registry's (``links.families``), the
one the proof kit's coverage rows read: a family is declared once.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from mtg_utils._analysis.card_reads import part_of
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import choices as ch
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import paid as pa
from mtg_utils._analysis.links import plan_value as pv
from mtg_utils._analysis.links.answers import said
from mtg_utils._analysis.links.face_down import turning
from mtg_utils._analysis.links.impact import BOARDS, Board
from mtg_utils._analysis.links.ways import (
    card_casts,
    card_ways,
    cast_on,
    given_ways,
    option_ways,
)

#: The classes of an ability the coverage counts as read: a number (A), the land drop
#: (G), counted elsewhere (N), learned (W), a rule of the card's type (R).
READ = frozenset({ac.A, ac.G, ac.N, ac.R, ac.W})

#: Before the plain words of an effect of a counted line nobody answers for.
SILENT = "silent: "

#: The marks a table cell carries for a figure's status (measured carries none).
MARKS: dict[str, str] = {
    "carried": "†",
    "stated": "*",
    fm.QUICK: "q",
    fm.INFERRED: "~",
    fm.UNRECORDED: "?",
}

#: The words a family with links and no number gives.
NO_NUMBER = "no number yet"


@dataclass(frozen=True)
class FamilyReadout:
    """One family's reading of one card: its figures (each part with a value not 0,
    in its own unit) and its words for what it leaves at 0."""

    family: str
    figures: tuple[fm.Figure, ...]
    left: tuple[str, ...] = ()


@dataclass(frozen=True)
class NotRead:
    """An ability of the card no number reads: its face, which ability (``unit N``,
    a keyword, ``body``, a casting option) and the coverage class's words."""

    face: str
    ability: str
    why: str


@dataclass(frozen=True)
class CardReadout:
    """What every family says about one card on one board. No field sums."""

    name: str
    board: str
    families: tuple[FamilyReadout, ...]
    coverage: str
    not_read: tuple[NotRead, ...]
    errors: tuple[str, ...] = ()
    #: The word of a gift the card may promise (``families.gift_word``), "" for none.
    gift: str = ""


def _label(fam: fm.Family | fm.CardFamily) -> str:
    return fam.label or fam.name


def _family_rows(row: dict, name: str) -> list[dict]:
    """The coverage row's links of family ``name`` wherever they were placed."""
    links = [lk for u in row.get("units") or () for lk in u["links"]]
    links += [lk for k in row.get("keywords") or () for lk in k["links"]]
    links += list(row.get("unplaced") or ())
    return [lk for lk in links if lk["family"] == name]


def _left(rows: Iterable[dict]) -> tuple[str, ...]:
    """The words of the links a number leaves at 0, once each."""
    return tuple(
        dict.fromkeys(lk["why"] or "0" for lk in rows if lk["state"] == "unsized")
    )


def _figures(
    figures: Iterable[fm.Figure], rows: Sequence[dict], board: Board
) -> tuple[fm.Figure, ...]:
    return tuple(
        fm.Figure(
            f.part,
            f.value,
            f.unit,
            fm.on_its_turn(fm.figure_status(f.status, rows), board),
            f.words,
        )
        for f in figures
        if f.value
    )


def _not_read(abilities: Iterable[ac.Ability]) -> tuple[NotRead, ...]:
    out = []
    for a in abilities:
        which = a.keyword or (f"unit {a.unit}" if a.unit >= 0 else "card")
        out += [NotRead(a.face, which, f"{SILENT}{said(name)}") for name in a.silent]
        if a.cls in READ or a.cls == ac.V:
            continue
        out.append(NotRead(a.face, which, a.group))
    return tuple(out)


def card_readout(
    card: dict, board: Board, deck: Sequence[dict] | None = None
) -> CardReadout:
    """What every family's number says about ``card`` on ``board``, each figure in its
    own unit, with the abilities no number reads. ``deck``: the deck's card records,
    passed to a number that reads the deck (the cost changes count the deck's
    abilities; the mana and card numbers read the board's stated deck, not the
    deck's own lands, in this slice)."""
    errors: list[str] = []
    try:
        ways = card_ways(card, board)
        # a card read as another card (an arm of mana's, a cost every cast pays) is
        # read on that way by the registry itself: its board alone is not enough
        if len(ways) == 1 and ways[0][0] is card:
            board = ways[0][1]
        casts = card_casts(card)
        read_on = cast_on(card, board, casts[0], casts[0])[1] if casts else ways[0][1]
        row = fm.card_row(card, board)
    except Exception as exc:  # noqa: BLE001 - a readout never stops a tune
        return CardReadout(
            card.get("name", ""),
            board.name,
            (),
            "error",
            (),
            (f"ERR {type(exc).__name__}: {str(exc)[:160]}",),
        )
    errors += [f"{k}: {v}" for k, v in sorted(row["errors"].items())]
    abilities = ac.classify(row)
    out: list[FamilyReadout] = []
    for fam in fm.FAMILIES:
        rows = _family_rows(row, fam.name)
        # a price given up is printed in the removal family, lines or none
        priced = fam.units[0] == fm.CREATURES_REMOVED and fm.price_paid(card, board)
        if not (rows or priced):
            continue
        if fam.read is None:
            out.append(FamilyReadout(_label(fam), (), (NO_NUMBER,)))
            continue
        try:
            figures = _figures(fm.figures_of(fam, card, board, deck), rows, read_on)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{fam.name}: ERR {type(exc).__name__}: {str(exc)[:160]}")
            continue
        out.append(FamilyReadout(_label(fam), figures, _left(rows)))
    for cfam in fm.CARD_FAMILIES:
        if not row.get(cfam.name):
            continue
        try:
            got = fm.figures_of(cfam, card, board, deck)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{cfam.name}: ERR {type(exc).__name__}: {str(exc)[:160]}")
            continue
        figures = _figures(got, (), read_on)
        words = tuple(w for f in got if not f.value for w in f.words)
        out.append(FamilyReadout(_label(cfam), figures, words))
    return CardReadout(
        card["name"],
        board.name,
        tuple(out),
        ac.card_class(abilities),
        _not_read(abilities),
        tuple(errors),
        gift=fm.gift_word(card),
    )


# ── a card's figures by option (the owner's decisions 122 and 125) ─────────────────
@dataclass(frozen=True)
class OptionUse:
    """When one link of an option is used (``families.Family.turns``)."""

    family: str
    unit: str
    verb: str
    turns: tuple[fm.UseTurn, ...]


@dataclass(frozen=True)
class OptionReadout:
    """What every family says about one option of a choice a card prints, or
    (``option`` ``None``) about what happens whatever is chosen."""

    option: ch.Option | None
    families: tuple[FamilyReadout, ...]
    uses: tuple[OptionUse, ...] = ()
    errors: tuple[str, ...] = ()


def option_readouts(
    card: dict, board: Board, deck: Sequence[dict] | None = None
) -> tuple[OptionReadout, ...]:
    """``card``'s figures on ``board`` grouped by choice and option: first what happens
    whatever is chosen (its static and triggered abilities, its body), then each option
    of each choice (``links.choices``: a mode of a modal spell or ability, one of a
    walker's loyalty abilities) read ALONE at its full number, each family's own reading
    of that option's links (``card_reads.part_of``). Options of one choice are
    ALTERNATIVES: one use takes ``Option.chosen`` of the ``Option.printed``. Nothing
    here is added up, ranked or divided, and no number, lane, row or default output
    reads it. ``uses``: when each option's links are used, where a family's number
    holds it.

    A family's own figure for the whole card stays what it is (the best link of one
    ability, ``impact.sum_by_ability``), so a family's figure over the options is not
    the sum of theirs. A card with no choice has one group, its own figures."""
    options = ch.card_options(card)
    if not options:
        return (_part_readout(card, card, None, board, deck),)
    return tuple(
        _part_readout(card, part_of(card, option), option, board, deck)
        for option in (None, *options)
    )


def _part_readout(
    card: dict,
    part: dict,
    option: ch.Option | None,
    board: Board,
    deck: Sequence[dict] | None,
) -> OptionReadout:
    ways = card_ways(part, board)
    if option is None or option.choice.endswith("|modes"):
        taken = option_ways(card, option.option if option else None, board)
        ways = (
            tuple(
                (part_of(way, None) if option is None else way, on) for way, on in taken
            )
            or ways
        )
    out: list[FamilyReadout] = []
    uses: list[OptionUse] = []
    errors: list[str] = []
    for fam in fm.FAMILIES:
        try:
            rows, _units = fm.rows_by_way(fam, ways)
            if not rows:
                continue
            if fam.read is None:
                out.append(FamilyReadout(_label(fam), (), (NO_NUMBER,)))
                continue
            stated = [row for _link, row in rows]
            figures = _figures(fm.figures_by_way(fam, ways, deck), stated, ways[0][1])
            out.append(FamilyReadout(_label(fam), figures, _left(stated)))
            for way, read_on in fm.floored(fam, ways)[0]:
                uses += _option_uses(fam, way, fm.link_rows(fam, way, read_on), read_on)
        except Exception as exc:  # noqa: BLE001 - a readout never stops a tune
            errors.append(f"{fam.name}: ERR {type(exc).__name__}: {str(exc)[:160]}")
    turned = turning(card) is not None
    for cfam in fm.CARD_FAMILIES:
        # the body and its flash come with the card (read on the whole card); a second
        # cast chooses again, so each option's own is read; a card cast face up or face
        # down has a body for each casting, and none beside them
        again = cfam.name == fm.SECOND_CAST
        cast = cfam.name == fm.BODY and turned
        own = again or (cast and ch.is_casting(option))
        if ((option is not None or cast) and not own) or not cfam.row(card, board):
            continue
        read = ways if own else card_ways(card, board)
        figures = _figures(fm.figures_by_way(cfam, read, deck), (), ways[0][1])
        if figures:
            out.append(FamilyReadout(_label(cfam), figures))
    return OptionReadout(option, tuple(out), tuple(uses), tuple(errors))


@dataclass(frozen=True)
class WayReadout:
    """One policy on a card that may give something up (:func:`way_readouts`)."""

    way: str
    families: tuple[FamilyReadout, ...]
    #: What the policy gives up over a seen copy (``paid.PAID``); ``None``: nothing.
    gives: fm.Figure | None
    #: The word of the gift the policy promises, "" for none.
    gift: str = ""


#: The two policies, in the order :func:`way_readouts` hands them out.
NEVER_GIVE = "never give"
GIVE = "give whenever you can"


def way_readouts(
    card: dict, board: Board, deck: Sequence[dict] | None = None
) -> tuple[WayReadout, ...]:
    """``card``'s figures on ``board`` under each of two policies, where one of its ways
    GIVES SOMETHING UP (``ways.given_ways``): bargain, casualty, a gift, "sacrifice a
    creature or pay {4}". "never give" is the way that gives nothing on every cast,
    "give whenever you can" the giving way on the casts that can pay it and the other on
    the rest, with its price. ALTERNATIVES: which is better is a matter of worth, so
    nothing here adds or picks them. The registry's own figure is the second's, or the
    first for an arm of mana and for emerge (CR 702.119a), whose emerge way is only
    handed out here. ``()`` for a card with no such way."""
    given = given_ways(card, board)
    if given is None:
        return ()
    out = []
    for name, ways in ((NEVER_GIVE, given.never), (GIVE, given.always)):
        read: list[FamilyReadout] = []
        for fam in (*fm.FAMILIES, *fm.CARD_FAMILIES):
            if fam.read is None:
                continue
            figures = tuple(f for f in fm.figures_by_way(fam, ways, deck) if f.value)
            if figures:
                read.append(FamilyReadout(_label(fam), figures))
        gives = None
        if name == GIVE:
            unit = fm.price_unit(given.price)
            if unit:
                casts = fm.paid_casts(card, given)
                gives = fm.Figure(pa.PAID, casts * given.price.count, unit, fm.QUICK)
        word = fm.gift_word(card) if name == GIVE else ""
        out.append(WayReadout(name, tuple(read), gives, word))
    return tuple(out)


def _option_uses(
    fam: fm.Family, part: dict, rows: Sequence[tuple[Any, dict]], board: Board
) -> list[OptionUse]:
    """The uses of a part's sized links, by the family's own read (``Family.turns``)."""
    if fam.turns is None:
        return []
    return [
        OptionUse(_label(fam), fam.unit(link), row["verb"], turns)
        for link, row in rows
        if row["state"] == "sized"
        and (turns := fam.turns(part, link, row["side"], board))
    ]


# ── the deck's block (``deck-tune --values``) ─────────────────────────────────────
LEGEND = (
    (
        "Each column is one family's number in its own unit, per seen copy over a "
        "game; no column is added to or converted into another, and a card's parts "
        "(theirs, yours, ...) are kept apart."
    ),
    (
        "Marks: † carried (measured in another format; how often is read here, the "
        "worth carried), * stated (chosen, not measured), q quick pass (a reading "
        "the quick pass chose for its kind, counted apart and upgradable), ~ "
        "inferred (a modelled "
        "share beside a measured part, never added to it: the counterspells' "
        "inferred stops), ? unrecorded (the family records no status for this "
        "number yet); no mark: measured."
    ),
    (
        f"{fm.LOWER_END}, the counterspells on a board of several opponents: beside "
        "a lifted figure, the same figure read with one opponent a round (INFO, never "
        "added, never counted)."
    ),
    (
        "mana saved (from your side), the cost changes: + saves you mana or costs the "
        "opponents; - saves the opponents mana or costs you; each part apart (yours, "
        "theirs, a tax on them, a tax on you)."
    ),
    (
        "not read: the card's abilities no number reads (the coverage query's "
        "classes); the JSON lists each with its words, and each family's words for "
        "what it leaves at 0."
    ),
)


def _round(value: float) -> float:
    return round(value, 4)


def _figure_json(f: fm.Figure) -> dict:
    return {
        "part": f.part,
        "value": _round(f.value),
        "unit": f.unit,
        "status": f.status,
        "words": list(f.words),
    }


def readout_json(r: CardReadout) -> dict:
    """One card's record as the JSON block holds it (every number beside its unit)."""
    return {
        "name": r.name,
        "coverage": r.coverage,
        "families": {
            fr.family: {
                "figures": [_figure_json(f) for f in fr.figures],
                "left": list(fr.left),
            }
            for fr in r.families
        },
        "not_read": [
            {"face": n.face, "ability": n.ability, "why": n.why} for n in r.not_read
        ],
        "errors": list(r.errors),
        "gift": r.gift,
    }


def _columns(readouts: Sequence[CardReadout]) -> list[tuple[str, str]]:
    """(family, unit) of every figure in the deck, in the registry's order."""
    seen: dict[tuple[str, str], None] = {}
    order = [_label(f) for f in (*fm.FAMILIES, *fm.CARD_FAMILIES)]
    for r in readouts:
        for fr in r.families:
            for f in fr.figures:
                seen[(fr.family, f.unit)] = None
    return sorted(
        seen,
        key=lambda c: (order.index(c[0]), fm.UNITS.index(c[1])),
    )


def _cell(figures: Sequence[fm.Figure], *, parted: bool) -> str:
    return " · ".join(
        (f"{f.part} " if parted else "")
        + f"{f.value:.3g}"
        + MARKS.get(f.status or "", "")
        for f in figures
    )


def render_markdown(block: dict) -> str:
    """The deck's values as a compact table, its legend and the deck line."""
    head = f"## Values (`deck-tune --values`, the {block['board']} board)"
    if block.get("note"):
        return f"{head}\n\n{block['note']}\n"
    readouts: list[CardReadout] = block["_readouts"]
    cols = _columns(readouts)
    parted = {
        c: len(
            {
                f.part
                for r in readouts
                for fr in r.families
                if fr.family == c[0]
                for f in fr.figures
                if f.unit == c[1]
            }
            | {"yours"}
        )
        > 1
        for c in cols
    }
    plans: dict = block.get("_plans") or {}
    plan_head = " plan |" if plans else ""
    lines = [
        head,
        "",
        "| card | "
        + " | ".join(f"{fam}: {unit}" for fam, unit in cols)
        + " | not read |"
        + plan_head,
        "|---|" + "---|" * len(cols) + "---|" + ("---|" if plans else ""),
    ]
    for r in readouts:
        cells = []
        for c in cols:
            figs = [
                f
                for fr in r.families
                if fr.family == c[0]
                for f in fr.figures
                if f.unit == c[1]
            ]
            cells.append(_cell(figs, parted=parted[c]))
        plan = f" {plan_cell(plans.get(r.name, {}))} |" if plans else ""
        lines.append(
            f"| {r.name} | " + " | ".join(cells) + f" | {len(r.not_read)} |" + plan
        )
    lines += ["", *[f"- {line}" for line in LEGEND], "", block["deck_line"]]
    return "\n".join(lines) + "\n"


def _plan_json(planned: dict[str, pv.Planned]) -> dict:
    """One card's plan value by wait family, each part beside its unit."""
    return {
        family: {
            "parts": [
                {
                    "family": p.family,
                    "side": p.side,
                    "value": _round(p.value),
                    "unit": p.unit,
                    "status": p.status,
                }
                for p in got.parts
            ],
            "left": list(got.left),
        }
        for family, got in planned.items()
    }


def plan_cell(planned: dict[str, pv.Planned]) -> str:
    """The markdown cell of a card's plan value: each part as ``family (side) value
    unit``, the side where the part has one."""
    return " · ".join(
        f"{p.family}{f' ({p.side})' if p.side else ''} "
        f"{p.value:+.3g}{MARKS.get(p.status, '')} {p.unit}"
        for got in planned.values()
        for p in got.parts
    )


def deck_values(
    records: Sequence[dict],
    board_name: str,
    *,
    plan_deck: Sequence[dict] | None = None,
    commanders: Sequence[str] = (),
) -> dict:
    """The ``values`` block of a deck's tune: one record a deck card (``records``, the
    counted deck, commander included, one a distinct card) on the format's measured
    board, the deck line and the markdown. A format with no measured board reads
    nothing (no figure is borrowed from another board). ``plan_deck`` (one record a
    copy) adds each card's PLAN VALUE by wait family (``families.PLAN_FAMILIES``),
    ``commanders`` naming the deck's commanders; ``None`` reads none."""
    board = BOARDS.get(board_name)
    if board is None:
        block = {
            "board": board_name or None,
            "note": "No measured board for this format: no number is read.",
            "cards": [],
        }
        block["markdown"] = render_markdown({**block, "board": "no"})
        return block
    deck = list(records)
    readouts = [card_readout(card, board, deck) for card in deck]
    classes = Counter(r.coverage for r in readouts)
    deck_line = (
        f"Deck ({len(readouts)} cards): "
        + ", ".join(f"{name} {n}" for name, n in classes.most_common())
        + " (covered: a number, counted elsewhere, or worth unknown)."
    )
    cards = [readout_json(r) for r in readouts]
    plans: dict[str, dict[str, pv.Planned]] = {}
    if plan_deck is not None:
        read = {
            pf.name: pv.deck_plan(
                plan_deck, board, commanders=commanders, events=pf.events
            )
            for pf in fm.PLAN_FAMILIES
        }
        for card in cards:
            plans[card["name"]] = {
                pf.name: read[pf.name].get(card["name"], pv.Planned())
                for pf in fm.PLAN_FAMILIES
            }
            card["plan"] = _plan_json(plans[card["name"]])
    block = {
        "board": board.name,
        "cards": cards,
        "deck_line": deck_line,
        "classes": dict(classes),
        "legend": list(LEGEND),
    }
    block["markdown"] = render_markdown(
        {**block, "_readouts": readouts, "_plans": plans}
    )
    return block
