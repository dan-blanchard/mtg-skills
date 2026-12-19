"""The boost number for a ONE-TURN BOOST DELIVERED BY AN ABILITY (slice B5): an
activated pump or keyword grant, and an attack trigger's, read as its LASTING
version's worth times the measured share of turns the ability is used (the owner's
decision 61; ADR-0070's amendment "the boost number: one-turn boosts delivered by
abilities"; the design ``drafts/design-ability-boosts.md`` as amended by the rates
check and the owner's decision 65).

THE UNIT: points of win chance per seen copy (``boost_impact.UNIT``), stated. A
lasting boost's reading (slices B1 to B3: the band difference of the body's rent, a
granted keyword's rent, on the creatures it reaches) is a rent per ROUND the source is
out; a one-turn boost is in force for the turn it is used ("until end of turn" effects
end in the cleanup step, CR 514.2), one of a round's two turns, so a use reads HALF
the round's worth (G223.1, stated; "until your next turn": the rest of your turn and
the opponent's whole turn, a whole round): over the round ``u`` (the opponent's turn
``u`` and your turn ``u + 1``, the two turns that start with the card out)::

    B = sum_u w(u) c [f_own s_own G_own(u) + f_opp s_opp G_opp(u)]
        + sum_a A(a) f_own s_arr G_arr(a)

``w(u)`` the card out at the end of own turn ``u`` (``impact.turn_weights``); ``s_own``,
``s_opp`` the use-turns per round out on your turn and the opponent's (the measured
rate, ``data/ability_boost_rates.json``; ``s_opp`` 0 for a sorcery-speed ability, CR
602.5d); ``c = min(1, 1 / (f_own s_own + f_opp s_opp))`` caps a round at the lasting
reading; ``A(a)`` the copy's arrival on own turn ``a``
(``arrivals_impact.arrival_rows``) and ``s_arr`` its row's uses on the arrival turn
per arrival (the check's change 4).
``G`` reads the uses of one turn: several activations of a P/T pump stack on the same
creature or group (CR 613.4c, the band read at the summed amount; ``k`` at the share
of use-turns with ``k`` uses, the 4+ share at its mean, a fraction read between its
two whole counts); an attack trigger on one creature fires once an attacker, each a
fresh creature (``kbar g``); a keyword once (CR 702.2f, 702.9c, 702.19g: more
instances are redundant). ``g`` is the lasting reading of one turn's change: on
itself, its own body's rent band difference and each granted measured keyword it does
not print (``boost_impact.stock_gain`` at the rents); on one creature, your average
creature (``boost_impact.pick_reach``, ``cell_gain``); on a group, as an anthem
(``boost_impact.group_reach``, ``cell_gain``). The mana its uses spend is a separate
negative in mana that had a use, at the seam's forced share (decision 24), never added.

BOARDS: Brawl and Commander read the card's own turns out and arrival, and the
creature count, on their own timing; the use rate, its ``k`` shares, every rent and
the mix are CARRIED from limited (decision 65). Every sized part is STATED.

UNSIZED (0 with a word): a one-turn boost on an arrival, a cast or another event
(decision 61); a step's trigger; a conditional one (CR 603.4) or an attack on a chosen
kind of defender (a trigger gate); a trigger on a noncreature card; a thin rate cell
or none for its row, mana band and speed; a loyalty ability (its row thin); an ability
used from another zone, an animation, a modal ability, two or more targets, another
family's effect in its ability; and the boost family's words (an X or counted
amount, a lowering, an opponent's creatures, a narrowed pick or group the mix has no
cell for, no measured keyword column, a body the band reading gains nothing for). This
module holds no number but 0 and 1: every value comes from
``data/ability_boost_rates.json``, the boost number's inputs and the board.
"""

from __future__ import annotations

import functools
import math
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.arrivals_impact import arrival_rows
from mtg_utils._analysis.links.boost_impact import (
    _anthem_marks,
    _body_word,
    _narrow_cells,
    _rent,
    _sizable,
    _static_rows,
    _to_kind,
    _turn_key,
)
from mtg_utils._analysis.links.boosts import (
    HASTE_WORD,
    PARKED_WORD,
    PROTECTION_WORD,
    BoostLink,
    card_boost_links,
    folded_keywords,
)
from mtg_utils._analysis.links.creature_body import card_body
from mtg_utils._analysis.links.impact import (
    printed_value,
    stays_as,
    sum_by_ability,
    turn_weights,
)
from mtg_utils._analysis.links.mana_impact import tapped_price_on
from mtg_utils._card_ir.crosswalk.reads import PROTECTIVE_KEYWORDS

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from mtg_utils._analysis.links.impact import Board

#: The kind of a part this module sizes (``boost_impact.Part.kind``).
ABILITY = "a one-turn boost by an ability"

MEASURED = "measured"
CARRIED = "carried"
STATED = "stated"

# ── the inputs a sized part names ──────────────────────────────────────────────────
USE_RATE = "the ability's use-turns per round out, by row, mana band and speed (M-T2)"
K_SHARES = "the share of use-turns with k uses (M-T2)"
ARRIVAL_RATE = "uses on the arrival turn per arrival, by row (M-T2)"
HALF_ROUND = "a one-turn use read as half a round of the lasting reading (G223.1)"
TURNS_OUT = "the card's turns out and arrival (the board's own)"
USE_PRICE = "a use's mana at the seam's forced share (decision 24)"

# ── the words: why a one-turn ability link reads 0 ────────────────────────────────
EVENT = (
    "a one-turn boost on an arrival, a cast or another event: no use rate (decision 61)"
)
PHASE = "a one-turn boost on a step's trigger: its step unread (M-T2)"
CONDITIONAL = (
    "a conditional one-turn boost (an intervening if, an attack's target):"
    " its condition unread"
)
NONCREATURE = "an attack trigger on a noncreature card: the state it needs unread"
OTHER_ZONE = "an ability used from another zone: M-T2 measured the battlefield's"
ANIMATION = "an animation: not a boost (M-T2)"
LOWERS = "a one-turn change that lowers: read by nothing yet"
OPPONENTS = "an opponent's or both sides' creatures: read by nothing yet"
MODAL = "a modal ability's one-turn boost: M-T2 left it out"
MULTI_TARGET = "two or more target creatures: M-T2 measured one"
MIXED = (
    "beside another family's effect, or reaching different creatures, in its"
    " ability: M-T2 left it out"
)
THIN = "a one-turn boost by an ability: its rate cell thin (M-T2)"
LAND = (
    "a land's one-turn boost by its ability: the rate was measured on nonland"
    " permanents (a land is out all game; its ability taps it)"
)
_LAND = "Land"
NO_RATE_CELL = (
    "a one-turn boost by an ability: no rate cell for its row, mana band and"
    " speed (M-T2)"
)
WORDS: tuple[str, ...] = (
    EVENT,
    PHASE,
    CONDITIONAL,
    NONCREATURE,
    OTHER_ZONE,
    ANIMATION,
    LOWERS,
    OPPONENTS,
    MODAL,
    MULTI_TARGET,
    MIXED,
    THIN,
    NO_RATE_CELL,
)

# ── the marks: what a sized part states or leaves out ───────────────────────────────
POOLED_BANDS = "its mana band thin or unmeasured: its row over the bands (stated)"
K_POOLED = "its k shares from its row pooled (under the 200 use-turn floor)"
LOWER_BOUND = "its rate a lower bound: fewer fires logged than attacks (M-T2 KA6)"
SORCERY = "sorcery speed: no use on an opponent's turn (CR 602.5d)"
CONDITIONAL_PART = "a conditional part of its ability: unread"
ARRIVAL_POOLED = "its arrival-turn uses at its row's rate, over bands and speeds"
SPENDS = "its uses' mana that had a use beside, never added"

_ACTIVATED = "activated"
_LOYALTY = "loyalty"
_ATTACKS = "triggered:attacks"
_PHASE = "triggered:phase"
_GRANTED = "granted"
_FIXED = "fixed"
_SELF = "self"
_ONE = "one"
_GROUP = "group"
_YOURS = "yours"
_EITHER = "either"
_BEARER = "bearer"
_CREATURE = "Creature"
_FLYING = "flying"
_DEFENDER = "defender"
_OWN = "own"
_OPP = "opp"
_WHOLE = "*"
_ROWS: dict[str, str] = {_SELF: "A1", _ONE: "A2", _GROUP: "A3"}
_TRIGGER_ROWS: dict[str, str] = {_SELF: "T1", _ONE: "T2.one", _GROUP: "T2.group"}
#: One use a use-turn: the k shares of a unit that may be activated once a turn.
_ONCE: tuple[tuple[float, float], ...] = ((1.0, 1.0),)
_KEYWORD_ROW = "K.act"
_KEYWORD_TRIGGER = "K.trig|attacks"
_LOYALTY_ROW = "L"
_COST_ROW = "A.cost"
#: The trigger gates the run reads as a condition (``reads.trigger_gates``): an
#: intervening if (CR 603.4), a condition at its effect's head, a parked residue, a
#: chosen kind of defender (the check's change 5 (b)).
_CONDITION_GATES: frozenset[str] = frozenset(
    {"condition", "effect condition", "residue", "attack_target_filter"}
)
#: The zones an ability key names for an ability used outside the battlefield
#: (``deaths.ability_key``).
_ZONES: tuple[str, ...] = ("|hand:", "|graveyard:", "|exile:", "|command:", "|library:")
#: The keys several units share without being one choice (``deaths.ability_key``):
#: a {T} cost, a loyalty ability, an "ends" duration.
_SHARED_KEYS: tuple[str, ...] = ("|tap", "|loyalty", "|ends")
#: phase's animate and set-base-P/T tags (the run's animation).
_ANIMATES: frozenset[str] = frozenset(
    {
        "SetPower",
        "SetToughness",
        "SetPowerToughness",
        "Animate",
        "AnimateAll",
        "BecomeCreature",
    }
)


@functools.cache
def ability_boost_rates() -> Mapping[str, Any]:
    """The use rates (``data/ability_boost_rates.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/boost-number-b5/plan/make_inputs.py`` from
    the M-T2 rates run, each source named with its sha256): per cell the use-turns per
    round out on each side and their ``k`` shares, the arrival-turn uses per row, the
    half round; measured on limited, carried to Brawl and Commander."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/ability_boost_rates.json")
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class AbilityBoosts:
    """A card's one-turn boosts by abilities: ``yours`` (points of win chance, each
    ability unit counted once, the best of units sharing a key), every such link's
    :class:`boost_impact.Part`, the unsized ones' words, the status, and ``asked``
    (the mana the sized units' uses spend that had a use; never added)."""

    yours: float
    parts: tuple[bi.Part, ...]
    words: tuple[str, ...]
    status: str
    asked: float = 0.0


def _measured(board: Board) -> bool:
    return ability_boost_rates()["meta"]["boards"].get(board.name) == MEASURED


def ability_link(link: BoostLink, card: dict) -> bool:
    """Whether a one-turn link is this number's (the trick number reads a spell's;
    a link the family words by kind keeps that word): ``trick_row``'s
    :data:`trick_impact.NOT_A_SPELL`."""
    return tr.one_turn(link) and tr.trick_row(link, card)[1] == tr.NOT_A_SPELL


def _held(
    card: dict, link: BoostLink, *, lifted: bool = False
) -> tuple[BoostLink, ...]:
    """The one-turn links of the link's ability unit (one use delivers them all),
    each with its condition lifted where ``lifted`` (:func:`_lift`)."""
    held = tuple(
        lk for lk in card_boost_links(card) if lk.unit == link.unit and tr.one_turn(lk)
    )
    return tuple(_lift(lk) for lk in held) if lifted else held


def _lift(link: BoostLink) -> BoostLink:
    """``link`` with its condition lifted for the quick pass (``quick_pass.lifted``)
    and its trigger's condition gates dropped (:data:`_CONDITION_GATES`)."""
    return replace(
        qp.lifted(link),
        gates=tuple(g for g in link.gates if g not in _CONDITION_GATES),
    )


def _pt(link: BoostLink) -> bool:
    return bool(link.power or link.toughness or link.amount)


def _lowers(link: BoostLink) -> bool:
    return (link.power or 0) < 0 or (link.toughness or 0) < 0 or min(link.x_signs) < 0


def _out_word(link: BoostLink, card: dict, held: tuple[BoostLink, ...]) -> str:
    """Why the unit is outside the run's rows, ``""`` where it is in one (the run's
    out-reasons, in their order, on the unit's one-turn links)."""
    if any(lk.granted or lk.delivery.startswith(_GRANTED) for lk in held):
        return bi.GRANTED
    if any(lk.who == _BEARER for lk in held):
        return bi.BEARER
    if link.delivery not in (_ACTIVATED, _LOYALTY, _ATTACKS):
        return PHASE if link.delivery == _PHASE else EVENT
    if link.from_hand or link.graveyard or any(z in link.ability for z in _ZONES):
        return OTHER_ZONE
    if (
        link.animation is not None
        or link.sets_base
        or set(link.unit_effects) & _ANIMATES
    ):
        return ANIMATION
    kws = frozenset(k for lk in held for k in folded_keywords(lk))
    word = ""
    if kws & PROTECTIVE_KEYWORDS:
        word = PROTECTION_WORD
    elif any(lk.parked for lk in held):
        word = PARKED_WORD
    elif any(lk.who in ("unknown", "") for lk in held):
        word = bi.WHOM_UNREAD
    elif any(
        lk.side not in ((_YOURS, _EITHER) if lk.who == _ONE else (_YOURS,))
        for lk in held
    ):
        word = OPPONENTS
    elif any(lk.amount not in (_FIXED, "") for lk in held if _pt(lk)):
        word = bi.X_WORD if any(lk.amount == "x" for lk in held) else bi.COUNTED_WORD
    elif any(_lowers(lk) for lk in held if _pt(lk)) or _DEFENDER in kws:
        word = LOWERS
    elif not any(_pt(lk) for lk in held) and kws == {bp.HASTE}:
        word = HASTE_WORD
    elif (link.key_units > 1 and not link.ability.endswith(_SHARED_KEYS)) or len(
        {lk.mode for lk in held}
    ) > 1:
        word = MODAL
    elif any(lk.who == _ONE and lk.targets > 1 for lk in held):
        word = MULTI_TARGET
    elif len({lk.who for lk in held}) > 1 or tr.other_families(
        card, frozenset({link.card}), link.unit
    ):
        word = MIXED
    return word


def _condition_word(link: BoostLink, card: dict, live: tuple[BoostLink, ...]) -> str:
    if not live or set(link.gates) & _CONDITION_GATES:
        return CONDITIONAL
    if link.delivery == _ATTACKS and _CREATURE not in tr.face_types(card, link.card):
        return NONCREATURE
    if link.watch_narrowed:
        return bi.NARROWED_PICK
    if link.delivery in (_ACTIVATED, _LOYALTY) and _LAND in tr.face_types(
        card, link.card
    ):
        return LAND
    return ""


def _key(link: BoostLink, live: tuple[BoostLink, ...]) -> tuple[str, str]:
    """(the cell key the unit reads, its fallback over the mana bands)."""
    read = ability_boost_rates()["read"]
    pt = any(_pt(lk) for lk in live)
    if link.delivery == _ATTACKS:
        key = _TRIGGER_ROWS[link.who] if pt else _KEYWORD_TRIGGER
        return key, key
    if link.delivery == _LOYALTY or link.loyalty_ability:
        key = f"{_LOYALTY_ROW}|{_WHOLE}"
        return key, key
    row = _ROWS[link.who] if pt else _KEYWORD_ROW
    band = str(min(link.mana_in, int(read["top_band"])))
    if link.other_cost:
        return f"{_COST_ROW}|{row}|{band}", f"{_COST_ROW}|{row}|{_WHOLE}"
    speed = read["speeds"]["sorcery" if link.sorcery_speed else "instant"]
    return f"{row}|{band}|{speed}", f"{row}|{_WHOLE}|{speed}"


def _cell(link: BoostLink, live: tuple[BoostLink, ...]) -> tuple[str, str]:
    """(the cell key read, ``""``) or (``""``, the word where none is read)."""
    rows = ability_boost_rates()["rows"]
    key, whole = _key(link, live)
    got = key if key in rows else whole if whole in rows else ""
    if not got:
        return "", NO_RATE_CELL
    if rows[got]["thin"]:
        return "", THIN
    return got, ""


def _unit_link(link: BoostLink, live: tuple[BoostLink, ...]) -> BoostLink:
    """The unit's live one-turn links as one: their fixed P/T added, their keywords
    joined (one use delivers them all)."""
    return replace(
        link,
        power=sum(lk.power or 0 for lk in live),
        toughness=sum(lk.toughness or 0 for lk in live),
        keywords=tuple(sorted({k for lk in live for k in folded_keywords(lk)})),
        amount=_FIXED if any(_pt(lk) for lk in live) else "",
    )


def _reach_word(unit: BoostLink, card: dict) -> str:
    """The boost number's word for what it cannot read of the unit's reach: a
    narrowed pick or group, no measured column, an unread or ungrowable body."""
    if unit.who == _ONE and unit.narrowed:
        return bi.NARROWED_PICK
    if unit.who == _GROUP:
        word = _narrow_cells(unit)[1]
        if word:
            return word
    if not _sizable(unit):
        return bi.NO_COLUMN
    if unit.who == _SELF:
        body = card_body(card)
        if not body.creature:
            return bi.NO_CREATURE
        if bp.kind_of(body) is None:
            return bi.UNREAD_BODY
    return ""


def ability_word(link: BoostLink, card: dict, *, lifted: bool = False) -> str:
    """Why a one-turn ability link reads 0, ``""`` where the number sizes it; with
    ``lifted``, its unit's condition lifted (the quick pass's reading)."""
    if lifted:
        link = _lift(link)
    held = _held(card, link, lifted=lifted)
    word = _out_word(link, card, held)
    if word:
        return word
    live = tuple(lk for lk in held if not lk.conditional)
    word = _condition_word(link, card, live)
    if word:
        return word
    word = _cell(link, live)[1]
    if word:
        return word
    return _reach_word(_unit_link(link, live), card)


# ── one turn's worth ───────────────────────────────────────────────────────────────


def _self_gain(unit: BoostLink, card: dict, turn: int, k: int) -> float:
    """``g(u; k d)`` on the card's own body: its rent band difference grown by ``k``
    uses (a flying grant to the flying kind) and each granted measured keyword it
    does not print, at its rent on the kind after (the design's 2.1)."""
    body = card_body(card)
    d = (unit.power or 0, unit.toughness or 0)
    to_kind = _to_kind(unit)
    printed = set(bp.keyword_columns(body))
    granted = folded_keywords(unit) | body.keywords
    after = cast("str", bp.kind_of(bi.grown_body(body, k, d, to_kind)))
    return bi.stock_gain(body, turn, 0, k, d, worth=_rent, to_kind=to_kind) + sum(
        bp.keyword_rent(bi.SIDE, column, after, turn)
        for column in bp.columns_of(granted)
        if column not in printed
    )


def _gain(unit: BoostLink, card: dict, board: Board, turn: int, k: int) -> float:
    """``g(u; k d)``: one turn's change of ``k`` stacked uses at the rents, on
    itself, on one creature (your average, board-weighted) or on a group (as an
    anthem: the creatures it reaches, entry-weighted)."""
    if unit.who == _SELF:
        return _self_gain(unit, card, turn, k)
    reach = bi.group_reach if unit.who == _GROUP else bi.pick_reach
    n, cell = reach(unit, card, board, turn)
    gain = ((unit.power or 0) + (unit.toughness or 0)) * k
    return n * bi.cell_gain(
        cell,
        turn,
        gain,
        _rent,
        to_kind=_to_kind(unit),
        columns=bp.columns_of(folded_keywords(unit)),
        without=bi.boost_inputs()["kw"][_turn_key(turn)],
    )


def _shares(side: Mapping[str, Any]) -> tuple[tuple[float, float], ...]:
    """(k, its share of use-turns): the 4+ share at its mean (none: no k)."""
    k = side["k"]
    if k is None:
        return ()
    rows = [(float(n), float(k[n])) for n in ("1", "2", "3")]
    if side["mean_k_4plus"] is not None:
        rows.append((float(side["mean_k_4plus"]), float(k["4+"])))
    return tuple(rows)


def _at(g: Callable[[int], float], k: float) -> float:
    """``g`` at a count of uses: a fraction read between its two whole counts."""
    whole = math.floor(k)
    frac = k - whole
    return g(whole) * (1 - frac) + (g(whole + 1) * frac if frac else 0.0)


def _turn_worth(
    unit: BoostLink,
    card: dict,
    board: Board,
    turn: int,
    shares: tuple[tuple[float, float], ...],
) -> float:
    """``G(u)``: the turn's uses: stacked P/T at its ``k`` shares; an attack trigger
    on one creature ``kbar`` fresh creatures; a keyword once."""
    if not shares:
        return 0.0

    def g(k: int) -> float:
        return _gain(unit, card, board, turn, k)

    if not _pt(unit):
        return g(1)
    if unit.delivery == _ATTACKS and unit.who == _ONE:
        return sum(k * share for k, share in shares) * g(1)
    return sum(share * _at(g, k) for k, share in shares)


def _kbar(shares: tuple[tuple[float, float], ...]) -> float:
    return sum(k * share for k, share in shares)


def _arrival_shares(
    row: str, side: Mapping[str, Any]
) -> tuple[tuple[float, float], ...]:
    """The arrival-turn uses' ``k`` shares, the 4+ share at the cell's own 4+ mean
    on your turn (stated; none: that share unread)."""
    k = ability_boost_rates()["arrival"][row]["k"]
    return _shares({"k": k, "mean_k_4plus": side["mean_k_4plus"]})


def link_ability_boost(
    link: BoostLink, card: dict, board: Board, *, lifted: bool = False
) -> bi.Part:
    """One one-turn ability link's :class:`boost_impact.Part` on ``board``: its
    unit's worth (each link of the unit reads it; the card counts the unit once),
    0 with its word where unsized (:func:`ability_word`), a quick-pass row's
    reading where one reads the word (``quick_pass``: decision 80); ``lifted``
    reads the unit with its condition lifted."""
    word = ability_word(link, card, lifted=lifted)
    if word:
        got = (
            None
            if lifted
            else qp.reread(
                qp.BOOST,
                word,
                link,
                lambda lk: link_ability_boost(lk, card, board, lifted=True),
                *_held(card, link),
            )
        )
        return (
            got
            if got is not None
            else bi.Part(
                ABILITY,
                link.unit,
                link.ability,
                word=qp.out_word(qp.BOOST, word, link, *_held(card, link)),
            )
        )
    if lifted:
        link = _lift(link)
    data = ability_boost_rates()
    live = tuple(lk for lk in _held(card, link, lifted=lifted) if not lk.conditional)
    unit = _unit_link(link, live)
    key = _cell(link, live)[0]
    cell = data["rows"][key]
    f = data["read"]["half_round"][link.held]
    s_own = float(cell[_OWN]["rate"])
    s_opp = 0.0 if link.sorcery_speed else float(cell[_OPP]["rate"])
    own, opp = _shares(cell[_OWN]), _shares(cell[_OPP])
    row = key.split("|")[0]
    s_arr = float(data["arrival"][row]["per_arrival"])
    arr = _arrival_shares(row, cell[_OWN])
    if unit.once_a_turn:
        # "Activate only once each turn": a use-turn holds one use, never k stacked
        own = opp = arr = _ONCE
    denom = f[_OWN] * s_own + f[_OPP] * s_opp
    c = min(1.0, 1 / denom) if denom else 1.0
    mv, stays = printed_value(card), stays_as(card)
    out = turn_weights(mv, board, stays)
    arrived = arrival_rows(card, board)
    value = sum(
        w
        * c
        * (
            f[_OWN] * s_own * _turn_worth(unit, card, board, u, own)
            + (f[_OPP] * s_opp * _turn_worth(unit, card, board, u, opp) if s_opp else 0)
        )
        for u, w in out
    ) + sum(
        a * f[_OWN] * s_arr * _turn_worth(unit, card, board, t, arr) for t, a in arrived
    )
    asked = 0.0
    if link.delivery == _ACTIVATED and link.mana_in:
        asked = link.mana_in * (
            sum(
                w
                * (
                    s_own * _kbar(own) * tapped_price_on(u + 1, "use")
                    + s_opp * _kbar(opp) * tapped_price_on(u, "use")
                )
                for u, w in out
            )
            + sum(
                a * s_arr * _kbar(arr) * tapped_price_on(t, "use") for t, a in arrived
            )
        )
    if not value:
        body = card_body(card)
        word = (
            _body_word(body, unit.power or 0, unit.toughness or 0)
            if unit.who == _SELF
            else ""
        )
        fallback = (
            bi.REPEATS_UNREAD
            if bi.repeats_unread(link, card, board)
            else bi.NO_CROSSING
        )
        return bi.Part(ABILITY, link.unit, link.ability, word=word or fallback)
    return bi.Part(
        ABILITY,
        link.unit,
        link.ability,
        value=value,
        status=STATED,
        inputs=_inputs(unit, board, out, asked=bool(asked)),
        marks=_marks(unit, link, card, key, live),
        asked=asked,
    )


def _inputs(
    unit: BoostLink,
    board: Board,
    out: tuple[tuple[int, float], ...],
    *,
    asked: bool,
) -> tuple[tuple[str, str], ...]:
    """A sized part's inputs, each with its own status (decision 65: the rates
    carried to Brawl and Commander)."""
    here = MEASURED if _measured(board) else CARRIED
    rows: list[tuple[str, str]] = [
        (USE_RATE, here),
        (K_SHARES, here),
        (ARRIVAL_RATE, here),
        (HALF_ROUND, STATED),
        (TURNS_OUT, MEASURED if _measured(board) else STATED),
    ]
    rows += _static_rows(unit, out, here)
    if unit.who != _SELF:
        rows += [(bi.MIX, here), (bi.COUNT, MEASURED if _measured(board) else STATED)]
        if unit.who == _GROUP:
            rows += bi.narrowed_rows(unit, board)
    if any(t > bp.rated_turns() for t, _w in out):
        rows.append((bi.TAIL, STATED))
    if asked:
        rows.append((USE_PRICE, STATED))
    return tuple(dict.fromkeys(rows))


def _marks(
    unit: BoostLink,
    link: BoostLink,
    card: dict,
    key: str,
    live: tuple[BoostLink, ...],
) -> tuple[str, ...]:
    data = ability_boost_rates()
    cell = data["rows"][key]
    marks: list[str] = []
    if cell["pooled"] or f"|{_WHOLE}" in key:
        marks.append(POOLED_BANDS)
    opp_read = not link.sorcery_speed and cell[_OPP]["rate"]
    if cell[_OWN]["k_pooled"] or (opp_read and cell[_OPP]["k_pooled"]):
        marks.append(K_POOLED)
    if key.split("|", maxsplit=1)[0] in data["meta"]["lower_bound_rows"]:
        marks.append(LOWER_BOUND)
    if link.sorcery_speed:
        marks.append(SORCERY)
    if len(live) < len(_held(card, link)):
        marks.append(CONDITIONAL_PART)
    marks.append(ARRIVAL_POOLED)
    if unit.who == _SELF:
        marks.append(bi.GROSS)
        kws = folded_keywords(unit)
        if bp.HASTE in kws:
            marks.append(bi.UNREAD_HASTE)
    else:
        marks.extend(_anthem_marks(unit))
    if unit.side == _EITHER:
        marks.append(bi.EITHER)
    if link.mana_in and link.delivery == _ACTIVATED:
        marks.append(SPENDS)
    return tuple(dict.fromkeys(marks))


def ability_boosts(card: dict, board: Board) -> AbilityBoosts:
    """``card``'s one-turn boosts by abilities on ``board``: each ability unit
    counted once (its links read one worth), units sharing an ability key the best
    of them (``impact.sum_by_ability``), their uses' mana beside."""
    links = [lk for lk in card_boost_links(card) if ability_link(lk, card)]
    parts = tuple(link_ability_boost(lk, card, board) for lk in links)
    once: dict[str, tuple[bi.Part, BoostLink]] = {}
    for p, lk in zip(parts, links, strict=True):
        if p.value and lk.unit not in once:
            once[lk.unit] = (p, lk)
    sized = [(p.value, lk) for p, lk in once.values()]
    return AbilityBoosts(
        yours=sum_by_ability(sized) if sized else 0.0,
        parts=parts,
        words=tuple(dict.fromkeys(p.word for p in parts if p.word)),
        status=bi.status_of(tuple(p for p, _lk in once.values())) if sized else "",
        asked=sum(p.asked for p, _lk in once.values()),
    )


#: The words a reader may meet, the boost number's it reuses included.
ALL_WORDS: tuple[str, ...] = (
    *WORDS,
    bi.GRANTED,
    bi.WHOM_UNREAD,
    bi.X_WORD,
    bi.COUNTED_WORD,
    bi.NARROWED_PICK,
    bi.NO_CELL,
    bi.THIN,
    LAND,
    bi.NO_COLUMN,
    bi.NO_CREATURE,
    bi.UNREAD_BODY,
    bi.NO_CROSSING,
    bi.REPEATS_UNREAD,
    bi.TOP_BAND,
    bi.REACH,
    bi.BEARER,
    PARKED_WORD,
    PROTECTION_WORD,
    HASTE_WORD,
)

__all__ = [
    "ABILITY",
    "ALL_WORDS",
    "AbilityBoosts",
    "ability_boost_rates",
    "ability_boosts",
    "ability_link",
    "ability_word",
    "link_ability_boost",
]
