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

import math
import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from mtg_utils._analysis.card_reads import part_of
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import choices as ch
from mtg_utils._analysis.links import errs, own_counts
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import fit as ft
from mtg_utils._analysis.links import made_body_impact as mb
from mtg_utils._analysis.links import paid as pa
from mtg_utils._analysis.links import prices as pr
from mtg_utils._analysis.links.answers import said
from mtg_utils._analysis.links.bodies import BodyLink, MadeBodyLink
from mtg_utils._analysis.links.boosts import COUNTER, BoostLink
from mtg_utils._analysis.links.face_down import turning
from mtg_utils._analysis.links.impact import (
    BOARDS,
    Board,
    body_use_turns,
    cast_by,
    printed_value,
    stays_as,
)
from mtg_utils._analysis.links.opened import as_read
from mtg_utils._analysis.links.own_counts import FROM_HAND
from mtg_utils._analysis.links.shares import accounts
from mtg_utils._analysis.links.taken_together import how_taken
from mtg_utils._analysis.links.ways import (
    as_cast,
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

#: What :func:`_said` hands out: a figure's (part, unit) -> its words.
type Said = Mapping[tuple[str, str], tuple[str, ...]]

#: The families whose number reads a condition at the one condition value, not at its
#: count (``gates``).
ONE_VALUE = frozenset({"countering"})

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
    #: The prices it asks that no figure holds (``prices.no_figure_says``).
    prices: tuple[str, ...] = ()
    #: How often its own copies were cast, beside its kind (:func:`casts_said`).
    casts: str = ""
    #: What its lines take of the one copy, and of its one tap (``shares.accounts``).
    accounts: tuple[str, ...] = ()


def casts_said(card: dict, board: Board) -> str:
    """How often a seen copy of ``card`` was cast where ``board`` reads own counts
    (``own_casts``), with the copies and sets counted, and beside it how often a card of
    its kind is; "" where the kind's casts are read."""
    counted = own_counts.of(card) if board.own_counts else None
    if counted is None:
        return ""
    of_its_kind = as_cast(card, replace(board, own_counts=False))
    kind = cast_by(printed_value(card), of_its_kind, stays_as(card))
    which = "" if counted.cast_from == FROM_HAND else f", {counted.cast_from}"
    when = "" if counted.by_turn else ", on its kind's turns"
    again = f", {sum(counted.again):.2f} cast again" if counted.again else ""
    return (
        f"counted: {sum(counted.casts):.2f} a copy{again}, {counted.copies:,} copies, "
        f"{' '.join(counted.sets)}{which}{when} (its kind: {kind:.2f})"
    )


def _label(fam: fm.Family | fm.CardFamily) -> str:
    return fam.label or fam.name


def _family_rows(row: dict, name: str) -> list[dict]:
    """The coverage row's links of family ``name`` wherever they were placed."""
    links = [lk for u in row.get("units") or () for lk in u["links"]]
    links += [lk for k in row.get("keywords") or () for lk in k["links"]]
    links += list(row.get("unplaced") or ())
    return [lk for lk in links if lk["family"] == name]


#: How a word begins that says why a figure is none.
NOT_COUNTED = "not counted"


def _left(rows: Iterable[dict]) -> tuple[str, ...]:
    """The words of the links a number leaves at 0, once each."""
    return tuple(
        dict.fromkeys(lk["why"] or "0" for lk in rows if lk["state"] == "unsized")
    )


def _figures(
    figures: Iterable[fm.Figure],
    rows: Sequence[dict],
    board: Board,
    said: Said | None = None,
) -> tuple[fm.Figure, ...]:
    return tuple(
        fm.Figure(
            f.part,
            f.value,
            f.unit,
            fm.on_its_turn(fm.figure_status(f.status, rows), board),
            (*f.words, *(said or {}).get((f.part, f.unit), ())),
        )
        for f in figures
        if f.value
    )


def _said(
    fam: fm.Family,
    card: dict,
    board: Board,
    figures: Sequence[fm.Figure],
    deck: Sequence[dict] | None,
) -> Said:
    """Which way the counted readings behind each figure err (``links.errs``), by the
    part and unit its sized links have a share of; every figure of the family where a
    link names no part of them. And the card's own counts behind it, beside the figure
    of its kind (``own_counts.said``)."""
    if fam.name in ONE_VALUE or not figures:
        return {}
    read = as_read(card, fam.name)
    links = ((side, link) for side in fam.sides for link in fam.built(read, side))
    if not any(
        errs.of_link(link, read, board)
        or own_counts.said(read, link, board, side or "")
        or _read_low(fam, read, link, side, board)
        for side, link in links
    ):
        return {}
    every = [(f.part, f.unit) for f in figures]
    out: dict[tuple[str, str], dict[str, None]] = {}
    counted: dict[tuple[str, str], dict[str, None]] = {}
    for link, row in fm.rows_by_way(fam, card_ways(card, board), parts=True)[0]:
        if row["state"] != "sized":
            continue
        words = errs.said(errs.of_link(link, read, board))
        made = isinstance(link, MadeBodyLink)
        found = mb.found_share(read, link, board) if made else 1
        count = own_counts.said(read, link, board, row["side"] or "", found=found)
        if low := _read_low(fam, read, link, row["side"], board):
            words = (*words, low)
        own = [(part, unit) for part, unit, _value in row["parts"]]
        for key in [k for k in own if k in every] or every:
            out.setdefault(key, {}).update(dict.fromkeys(words))
            if count:
                counted.setdefault(key, {})[count] = None
    if counted:
        kinds = replace(board, own_counts=False)
        beside = {
            (f.part, f.unit): f.value
            for f in fm.figures_of(fam, card, kinds, deck)
            if (f.part, f.unit) in counted
        }
        for key, words in counted.items():
            kind = f"its kind's figure: {beside.get(key, 0.0):.3g}"
            out[key].update(dict.fromkeys((*words, kind)))
    return {key: tuple(words) for key, words in out.items()}


def _read_low(
    fam: fm.Family, card: dict, link: object, side: str | None, board: Board
) -> str:
    """The word of a line that other cards set off, or that asks for what nobody could
    count, where the average deck's rate it is read at is below its holders' own
    (``own_counts.read_low``): of a counter put on each time, and of every family that
    hands over when it uses a link. Every other boost and a token made say it of the
    second kind alone (``own_counts.is_capped``)."""
    if not board.own_counts:
        return ""
    boost = isinstance(link, BoostLink)
    each_time = boost and link.repeatable and link.held == COUNTER
    of_the_second = (boost and not each_time) or isinstance(link, BodyLink)
    if of_the_second and not own_counts.is_capped(card, link):
        return ""
    if each_time:
        uses = bi.uses_read(link, card, board)
    elif isinstance(link, BodyLink):
        uses = math.fsum(n for _turn, n in body_use_turns(card, link, board))
    elif boost:
        # (a boost that counts no uses says none)
        uses = fm.times_used(fam, card, link, side, board) or math.inf
    elif fam.turns is None:
        return ""
    else:
        uses = math.fsum(use.uses for use in fam.turns(card, link, side, board))
    return own_counts.read_low(card, link, board, uses)


def _counts_unread(fam: fm.Family, card: dict, board: Board) -> tuple[str, ...]:
    """The words of the card's own counts behind a line ``fam`` reads 0 for because its
    link does not tell which line it is (``own_counts.unread``). Not of a land that
    stands in for the card's own (``families.LAND_DROP``), 0 however often it is
    fetched."""
    read = as_read(card, fam.name)
    links = (link for side in fam.sides for link in fam.built(read, side))
    if not any(own_counts.unread(read, link, board) for link in links):
        return ()
    nothing: dict[str, bool] = {}
    for link, row in fm.rows_by_way(fam, card_ways(card, board))[0]:
        if word := own_counts.unread(read, link, board):
            zero = row["state"] != "sized" and row["why"] != fm.LAND_DROP
            nothing[word] = nothing.get(word, True) and zero
    return tuple(word for word, zero in nothing.items() if zero)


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
        casts_line = casts_said(card, board)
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
        if not (rows or fm.without_a_line(fam, card, board)):
            continue
        if fam.read is None:
            out.append(FamilyReadout(_label(fam), (), (NO_NUMBER,)))
            continue
        try:
            read = fm.figures_of(fam, card, board, deck)
            figures = _figures(read, rows, read_on, _said(fam, card, board, read, deck))
            # and why a figure at 0 is not counted (the other words of one are said
            # of what it would have held)
            at_zero = (
                w
                for f in read
                if not f.value
                for w in f.words
                if w.startswith(NOT_COUNTED)
            )
            left = tuple(
                dict.fromkeys(
                    (*_left(rows), *_counts_unread(fam, card, board), *at_zero)
                )
            )
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{fam.name}: ERR {type(exc).__name__}: {str(exc)[:160]}")
            continue
        out.append(FamilyReadout(_label(fam), figures, left))
    for cfam in fm.CARD_FAMILIES:
        if not row.get(cfam.name):
            continue
        try:
            got = fm.figures_of(cfam, card, board, deck)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{cfam.name}: ERR {type(exc).__name__}: {str(exc)[:160]}")
            continue
        bar = errs.said(errs.of_its_bar(card)) if cfam.name == "body" else ()
        taps = errs.said(errs.of_its_taps(card)) if cfam.name == "body" else ()
        held = {
            (f.part, f.unit): (*bar, *(taps if f.unit == fm.WIN_POINTS else ()))
            for f in got
            if f.value and (bar or taps)
        }
        figures = _figures(got, (), read_on, held)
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
        prices=pr.no_figure_says(card, board),
        casts=casts_line,
        accounts=tuple(one.said for one in accounts(card, board)),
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
    #: How one use takes it beside the choice's others, where it may ("taken together:
    #: 2 in one use", ``taken_together.how_taken``); ``""`` for a choice of one.
    taken: str = ""


def option_readouts(
    card: dict, board: Board, deck: Sequence[dict] | None = None
) -> tuple[OptionReadout, ...]:
    """``card``'s figures on ``board`` grouped by choice and option: first what happens
    whatever is chosen (its static and triggered abilities, its body), then each option
    of each choice (``links.choices``: a mode of a modal spell or ability, one of a
    walker's loyalty abilities) read ALONE at its full number, each family's own reading
    of that option's links (``card_reads.part_of``). Options of one choice are
    ALTERNATIVES: one use takes ``Option.chosen`` of the ``Option.printed``, and where
    that may be more than one the option says so (``taken``). Nothing here is added up,
    ranked or divided, and no number, lane, row or default output reads it. ``uses``:
    when each option's links are used, where a family's number holds it.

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
    beside = ""
    for fam in fm.FAMILIES:
        try:
            rows, _units = fm.rows_by_way(fam, ways)
            if option is not None and not beside:
                of_it = (
                    lk for lk, _row in rows if getattr(lk, "option", None) == option
                )
                beside = next((how_taken(lk, card, board) for lk in of_it), "")
            tucks = fam.name == "draw" and any(
                fm.without_a_line(fam, way, on) for way, on in ways
            )
            if not (rows or tucks):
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
    half = ch.first_half(card)
    for cfam in fm.CARD_FAMILIES:
        # the body and its flash come with the card (read on the whole card); a second
        # cast chooses again, so each option's own is read; a card cast face up or face
        # down has a body for each casting, and none beside them; a card of which one
        # half is ever cast has its body with that half
        again = cfam.name == fm.SECOND_CAST
        cast = cfam.name == fm.BODY and turned
        own = again or (cast and ch.is_casting(option))
        own = own if half is None else option == half
        # a price stands with the line that asks it: each option's own (decision 122)
        own = own or cfam.name == fm.PRICES
        apart = option is not None or cast or half is not None
        if (apart and not own) or not cfam.row(card, board):
            continue
        read = ways if own else card_ways(card, board)
        figures = _figures(fm.figures_by_way(cfam, read, deck), (), ways[0][1])
        if figures:
            out.append(FamilyReadout(_label(cfam), figures))
    return OptionReadout(option, tuple(out), tuple(uses), tuple(errors), beside)


@dataclass(frozen=True)
class WayReadout:
    """One policy on a card that may give something up (:func:`way_readouts`)."""

    way: str
    families: tuple[FamilyReadout, ...]
    #: What the policy gives up over a seen copy (``paid.PAID``); ``None``: nothing.
    gives: fm.Figure | None
    #: The word of the gift the policy promises, "" for none.
    gift: str = ""
    #: The mana the policy's other cost saves on the casts that pay it, where what it
    #: gives stands in place of mana (``ways.Price.beside``); ``None``: none.
    saves: fm.Figure | None = None


#: The two policies, in the order :func:`way_readouts` hands them out.
NEVER_GIVE = "never give"
GIVE = "give whenever you can"
#: The part of the mana that what is given stands in place of.
SAVED = "its own cost, not paid"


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
        gives = saves = None
        if name == GIVE:
            unit = fm.price_unit(given.price)
            if unit:
                casts = fm.paid_casts(card, given)
                gives = fm.Figure(pa.PAID, casts * given.price.count, unit, fm.QUICK)
                if given.price.beside and given.price.cut:
                    cut = casts * given.price.cut
                    saves = fm.Figure(SAVED, cut, fm.MANA_SAVED, fm.QUICK)
        word = fm.gift_word(card) if name == GIVE else ""
        out.append(WayReadout(name, tuple(read), gives, word, saves))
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
        "HIGH, LOW: the direction a counted reading behind the figure is known to err "
        "in (an event, a condition; the JSON's words say which and why). On the turn a "
        "card arrives an event counts from the opponent's turn on: a little low."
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
        "fit, points of win chance on limited: what the card adds to THIS deck beyond "
        "what it usually finds, against the average card in its place: 'cards', the "
        "linked pairs it makes here; 'shape', its place among the mana values, "
        "creatures, removal and card draw. Two copies of one legend cost here, and "
        "nowhere else in the values."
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
        "prices": list(r.prices),
        **({"casts": r.casts} if r.casts else {}),
        **({"accounts": list(r.accounts)} if r.accounts else {}),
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
        + _way(f.words)
        for f in figures
    )


def _way(words: Iterable[str]) -> str:
    """The direction a figure's words say it errs in, both where they say both."""
    ways = dict.fromkeys(w.partition(" (")[0] for w in words)
    return "".join(f" {way}" for way in errs.WAYS if way in ways)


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
    fits: dict[str, ft.CardFit] = block.get("_fits") or {}
    fit_head = " fit |" if fits else ""
    counted = any(r.casts for r in readouts)
    lines = [
        head,
        "",
        "| card | "
        + ("cast | " if counted else "")
        + " | ".join(f"{fam}: {unit}" for fam, unit in cols)
        + " | not read |"
        + fit_head,
        "|---|" + "---|" * (len(cols) + counted) + "---|" + ("---|" if fits else ""),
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
        fit = f" {fit_cell(fits.get(r.name))} |" if fits else ""
        lines.append(
            f"| {r.name} | "
            + (f"{r.casts} | " if counted else "")
            + " | ".join(cells)
            + f" | {len(r.not_read)} |"
            + fit
        )
    lines += ["", *[f"- {line}" for line in LEGEND], "", block["deck_line"]]
    if block.get("fit"):
        lines.append(block["fit"]["line"])
    return "\n".join(lines) + "\n"


def _fit_json(fit: ft.CardFit) -> dict:
    """One card's fit: its points (``None``: not sized) and who makes them."""
    return {
        "points": None if fit.points is None else _round(fit.points),
        "pairs": None if fit.pairs is None else _round(fit.pairs),
        "shape": None if fit.shape is None else _round(fit.shape),
        "kinds": {kind: _round(points) for kind, points in fit.kinds.items()},
        "partners": [
            {
                "kind": p.kind,
                "list": p.list,
                "side": p.side,
                "names": dict(p.names),
                **({} if p.usually is None else {"usually": _round(p.usually)}),
            }
            for p in fit.partners
        ],
    }


def _partners_said(p: ft.Partners) -> str:
    """``6 cards here gain life for it, usually 6`` or ``it gains life for 1 card
    here``, the names after it: the kind's own words (``data/fit_words.json``). What is
    usual is a count of limited's decks, said only where points are."""
    here = sum(n for _, n in p.names)
    names = ", ".join(f"{who} x{n}" if n > 1 else who for who, n in p.names)
    words = ft.fit_words(p.kind, p.list)
    keyword = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", p.list).lower()
    if p.side == ft.WANT:
        said = words["one" if here == 1 else "more"].format(
            n=here, copies=here + 1, list=p.list, keyword=keyword
        )
        if words.get("whole"):
            return said
        usual = "" if p.usually is None else f", usually {p.usually:.2g}"
        return f"{said}{usual} ({names})"
    brings = words["brings"].format(list=p.list, keyword=keyword)
    return f"{brings} for {here} card{'s' * (here > 1)} here ({names})"


def fit_cell(fit: ft.CardFit | None) -> str:
    """The markdown cell of a card's fit: its points where it is sized, then what it
    wants that is here and whom it brings it for, each by name."""
    if fit is None:
        return ""
    said = "; ".join(_partners_said(p) for p in fit.partners)
    if fit.points is None:
        return said
    head = f"fit {fit.points:+.1f} (cards {fit.pairs:+.1f}, shape {fit.shape:+.1f})"
    return f"{head}: {said}" if said else head


def _fit_block(fit: ft.DeckFit) -> dict:
    """The deck's own fit and its line."""
    if fit.points is None:
        line = f"Fit: {fit.word}."
    else:
        line = (
            f"Fit of the deck: {fit.points:+.1f} points of win chance against the "
            f"average deck (its cards' pairs {fit.pairs:+.1f}, its shape "
            f"{fit.shape:+.1f}). The cards' fits do not add up to it: a pair is lost "
            "with either of its cards."
        )
    return {
        "points": None if fit.points is None else _round(fit.points),
        "word": fit.word,
        "pairs_held": fit.pairs_held,
        "kinds": {kind: _round(points) for kind, points in fit.kinds.items()},
        "line": line,
    }


def deck_values(
    records: Sequence[dict],
    board_name: str,
    *,
    fit_deck: Sequence[dict] | None = None,
) -> dict:
    """The ``values`` block of a deck's tune: one record a deck card (``records``, the
    counted deck, commander included, one a distinct card) on the format's measured
    board, the deck line and the markdown. A format with no measured board reads
    nothing (no figure is borrowed from another board) but names its pairs.
    ``fit_deck`` (one record a copy) adds the deck's FIT and each card's
    (``links.fit``): sized on limited, the pairs named alone anywhere else;
    ``None`` reads none."""
    board = BOARDS.get(board_name)
    fit = None if fit_deck is None else ft.deck_fit(fit_deck, board)
    if board is None:
        block = {
            "board": board_name or None,
            "note": "No measured board for this format: no number is read.",
            "cards": [],
        }
        block["markdown"] = render_markdown({**block, "board": "no"})
        if fit is not None:
            block["fit"] = {
                **_fit_block(fit),
                "cards": {c.name: _fit_json(c) for c in fit.cards},
            }
            said = "".join(
                f"- {c.name}: {fit_cell(c)}\n" for c in fit.cards if c.partners
            )
            block["markdown"] += f"\n{said}{_fit_block(fit)['line']}\n"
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
    fits = {c.name: c for c in fit.cards} if fit is not None else {}
    for card in cards:
        if card["name"] in fits:
            card["fit"] = _fit_json(fits[card["name"]])
    block = {
        "board": board.name,
        "cards": cards,
        "deck_line": deck_line,
        "classes": dict(classes),
        "legend": list(LEGEND),
    }
    if fit is not None:
        block["fit"] = _fit_block(fit)
    block["markdown"] = render_markdown({**block, "_readouts": readouts, "_fits": fits})
    return block
