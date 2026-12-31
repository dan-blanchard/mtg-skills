"""When a timed sweep is cast (rule C, Dan's decision of 2026-11-30, and the
fourth review of 2026-12-01): the measured delay (``Board.timed_sweep_delay``)
after the turn the sweep can first be cast, that turn read off the card's
costs, not its printed mana value, where a cost feature changes it. Every read
is by structure, never by rules text:

- a cost reduction "for each creature on the battlefield"
  (``commander_cost.read_self_discount``, a count of creatures any player
  controls: Blasphemous Act, Vanquish the Horde): the first turn your lands
  reach the cost the board's creatures leave (your creatures and each
  opponent's, the board's means by turn), never under its coloured symbols (a
  generic reduction, CR 118.7a);
- suspend (``ConceptTree.card_alt_costs``, "N—[cost]", CR 702.62a): the turn
  it is cast from exile, its suspend cost's turn plus N, with no delay (the
  turn is not its player's to pick);
- the cost of the mode that sweeps: a tiered spell's tier
  (``card_modal_mode_costs``: Fire Magic), a kicked sweep's kicker (the phase
  record's ``additional_cost``, CR 702.33a: Breath of Darigaaz), the X a sweep
  needs ("If X is 5 or more": ``DeathLink.x_needed``, Martial Coup), an
  overload or an X (``impact.cast_value``);
- a cheaper curve cost (``costs.effective_mana_value``: evoke, dash, blitz,
  prototype);
- with no read (convoke, improvise, emerge — CR 702.51a, 702.126a, 702.119a —;
  a trigger on being cycled; an ability activated from the hand; no mana
  cost): the board's measured mean sweep cast turn (``Board.mean_sweep_turn``),
  stated on Brawl and Commander. A miracle (CR 702.94a) and a morph turned
  face up are read apart, untimed (``impact._readings``).
"""

from __future__ import annotations

import functools
import json
import math
import re
from importlib.resources import files
from typing import TYPE_CHECKING, Any, NamedTuple

from mtg_utils._analysis.costs import SELF_PAYING_KEYWORDS, effective_mana_value
from mtg_utils._card_ir.crosswalk.reads import normalised_keyword_name
from mtg_utils._card_ir.trees import phase_face_names, phase_records_for, trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board

#: Keywords whose cost the board has no read for: such a card takes the
#: board's mean sweep cast turn.
_UNREAD_COSTS: frozenset[str] = frozenset({"Convoke", "Improvise", "Emerge"})

_SYMBOL = re.compile(r"\{([^}]+)\}")


def _cost_value(cost: str) -> float:
    """A mana cost's mana value: each number its value, each other symbol one,
    X nothing."""
    total = 0.0
    for symbol in _SYMBOL.findall(cost):
        if symbol.isdigit():
            total += int(symbol)
        elif symbol.upper() not in ("X", "Y", "Z"):
            total += 1
    return total


def _pips(cost: str) -> int:
    """The coloured symbols of a mana cost string (``commander_cost.colored_pips``)."""
    from mtg_utils.commander_cost import colored_pips

    return colored_pips(cost)


def printed_cost(card: dict) -> str:
    """The card's own printed mana cost (its front face's)."""
    faces = card.get("card_faces") or ()
    cost = card.get("mana_cost") or (faces[0].get("mana_cost") if faces else "")
    return str(cost or "").split("//")[0]


def card_pips(card: dict) -> int:
    """The coloured symbols of the card's own printed cost (its front face's)."""
    return _pips(printed_cost(card))


def _kicker_value(card: dict) -> float | None:
    """The first kicker cost's mana value off the phase record (``additional_cost``)."""
    for rec in phase_records_for(str(card.get("oracle_id") or "")):
        cost = rec.get("additional_cost") or {}
        if cost.get("type") != "Kicker":
            continue
        for item in (cost.get("data") or {}).get("costs") or ():
            mana = item.get("cost") or {}
            if item.get("type") == "Mana" and isinstance(mana.get("generic"), int):
                return float(mana["generic"] + len(mana.get("shards") or ()))
    return None


def _discount_turn(card: dict, board: Board) -> float | None:
    """The first turn a "costs {1} less for each creature on the battlefield" card is
    castable on the board: your lands at least the cost less the board's creatures."""
    from mtg_utils import commander_cost

    read = commander_cost.read_self_discount(card)
    if not isinstance(read, commander_cost.SelfDiscount):
        return None
    if (
        read.kind != "count"
        or read.core_types != ("Creature",)
        or read.subtypes
        or read.keywords
    ):
        return None
    if getattr(read, "controller", "any") == "You":
        return None
    printed = float(card.get("cmc") or 0)
    pips = commander_cost.colored_pips(card.get("mana_cost"))
    lands = board.your_lands
    for turn in range(1, len(lands)):
        creatures = board.mean_on("yours", turn) + board.players(
            "theirs"
        ) * board.mean_on("theirs", turn)
        need = max(pips, printed - read.per_unit * math.floor(creatures))
        if lands[turn] >= need:
            return float(turn)
    return None


def sweep_cast_turn(card: dict, link: DeathLink, board: Board) -> tuple[float, str]:
    """The turn a timed sweep of ``card`` (its ``link``) is cast on
    ``board``, and which read gave it."""
    from mtg_utils._analysis.links.impact import cast_value
    from mtg_utils._analysis.links.ways import is_read

    delay = board.timed_sweep_delay
    ability = (link.ability or "|").partition("|")[2]
    from_hand = ability.startswith("hand:") and link.delivery.startswith("activated")
    if from_hand or link.delivery in ("triggered:cycled", "triggered:turnfaceup"):
        return _the_mean(card, link, board, "from the hand or face down: the mean")
    trees = trees_for(dict(card))
    keywords = {k for tree in trees for k in tree.card_keywords}
    if keywords & _UNREAD_COSTS:
        return _the_mean(card, link, board, "an unread cost: the mean")
    for tree in trees:
        for alt in tree.card_alt_costs:
            if alt.kind == "suspend":
                count, _, cost = str(alt.cost).partition("—")
                if count.strip().isdigit():
                    # the hold belongs to the card's own cost and class: the
                    # suspend cost's row, the cast N turns after it (the
                    # seventh review; ``suspend_turns``)
                    return _cost_value(cost), "suspend: its suspend cost's turn"
    printed = float(card.get("cmc") or 0)
    if printed <= 0 and not card.get("mana_cost"):
        return _the_mean(card, link, board, "no mana cost: the mean")
    # a count of creatures on a board with an arrival table is read by the card's own
    # arrival, once (``ways.AsCast``): the sweep is asked at its printed value there
    turn = None if is_read(board.arrival) else _discount_turn(card, board)
    if turn is not None:
        return board.arrival.sweep_turn(
            turn, delay
        ), "a discount by the board's creatures"
    first = cast_value(card, link)
    why = "printed"
    if link.x_needed:
        first = printed + link.x_needed
        why = "the X the sweep needs"
    elif link.modal and trees and trees[0].card_modal_mode_costs:
        # a tiered spell: the tier of the mode this link is read from, its
        # unit among the spell's units (Cloud's Limit Break's third tier,
        # Omnislash, {3}{W}: the fifth review)
        tree = next((t for t in trees if t.name == link.card), trees[0])
        spells = [
            i
            for i, unit in enumerate(tree.units)
            if unit.origin == "ability" and unit.kind == "Spell"
        ]
        extra = (
            mode_cost(card, link.card, spells.index(link.unit_index))
            if link.unit_index in spells
            else None
        )
        if extra is not None:
            first = printed + extra
            why = "its tier's cost"
    elif link.own_condition and "Kicker" in keywords:
        kicker = _kicker_value(card)
        if kicker is not None:
            first = printed + kicker
            why = "kicked"
    elif link.verb != "Overload":
        # a cheaper curve cost (evoke, dash, blitz …) in place of the printed
        # one; an X paid on top kept (``impact.cast_value``)
        curve = effective_mana_value(card)
        if curve < printed:
            first, why = first - printed + curve, "a cheaper curve cost"
    # a walker's ultimate waits its turns of plus before it can first be used
    first += link.loyalty_wait or 0
    return board.arrival.sweep_turn(first, delay), why


#: The keyword alternative costs that pay for a cast (``AltCost.cost_kind``):
#: CR 118.9, a cost "its controller may pay rather than paying the spell's mana
#: cost" (foretell's cast, web-slinging, evoke ...), and suspend's exile, a
#: special action (CR 116.2f), to cast it free later.
_ALT_PAYMENT_KINDS = frozenset({"alternative", "special_action"})


def _root_alternative_cost(card: dict) -> bool:
    """Whether the card's phase record offers an alternative cost at its root
    (``casting_options``, ``kind='AlternativeCost'``, CR 118.9): a pitch, Force
    of Will's "pay 1 life and exile a blue card from your hand rather than pay
    this spell's mana cost", Daze's "return an Island you control to its
    owner's hand"."""
    for rec in phase_records_for(str(card.get("oracle_id") or "")):
        for option in rec.get("casting_options") or ():
            if isinstance(option, dict) and option.get("kind") == "AlternativeCost":
                return True
    return False


def cost_feature(card: dict) -> str:
    """The cost feature that can move ``card``'s first castable turn off its mana
    value, ``""`` for none (the counter number's not-lifted cards, the design's
    A2.1d): a keyword that pays the cost by other means
    (:data:`costs.SELF_PAYING_KEYWORDS`: convoke, CR 702.51a; delve, 702.66a;
    improvise, affinity, emerge), a card-root alternative cost (a pitch), or a
    keyword alternative cost of fewer mana than its mana value
    (``card_alt_costs``: foretell's cast, CR 702.143a; web-slinging; evoke;
    suspend), or a cost reduction of its own (``commander_cost
    .read_self_discount``, priced or not: Mystical Dispute's "costs {2} less to
    cast if it targets a blue spell"). A dearer one (overload) leaves it at its
    mana value."""
    from mtg_utils import commander_cost

    trees = trees_for(dict(card))
    keywords = sorted({k for tree in trees for k in tree.card_keywords})
    paying = [k for k in keywords if k in SELF_PAYING_KEYWORDS]
    if paying:
        return f"paid by other means: {paying[0].lower()}"
    if _root_alternative_cost(card):
        return "an alternative cost"
    printed = float(card.get("cmc") or 0)
    for tree in trees:
        for alt in tree.card_alt_costs:
            if (
                alt.cost_kind in _ALT_PAYMENT_KINDS
                and _cost_value(str(alt.cost)) < printed
            ):
                return f"an alternative cost of fewer mana: {alt.kind}"
    discount = commander_cost.read_self_discount(card)
    if discount not in (commander_cost.STATUS_NONE, commander_cost.STATUS_NO_IR):
        return "a cost reduction of its own"
    return ""


def mode_cost(card: dict, face: str, mode: int) -> int | None:
    """The mana value of the cost mode ``mode`` of face ``face`` asks beyond the
    face's own mana cost, ``None`` where its modes carry no cost of their own:
    spree (CR 702.172a, "as an additional cost to cast this spell, pay the costs
    associated with those modes": Three Steps Ahead's counter mode, {1}{U}) and
    tiered (CR 702.183a). Read off the face's ``card_modal_mode_costs`` (the
    card-root ``modal.mode_costs``), ``mode`` the mode's index among the face's
    spell units."""
    trees = trees_for(dict(card))
    tree = next((t for t in trees if t.name == face), trees[0] if trees else None)
    costs = tree.card_modal_mode_costs if tree is not None else ()
    return costs[mode] if 0 <= mode < len(costs) else None


def miracle_cost(card: dict) -> float | None:
    """The miracle cost's mana value (``ConceptTree.card_alt_costs``), or
    ``None`` for a card with no miracle."""
    for tree in trees_for(dict(card)):
        for alt in tree.card_alt_costs:
            if alt.kind == "miracle":
                return _cost_value(str(alt.cost))
    return None


def face_up_cost(card: dict) -> float:
    """A morph's face-up cost's mana value, X as 0 (``card_alt_costs``'
    ``morph (face up)``); the card's mana value where none is read."""
    for tree in trees_for(dict(card)):
        for alt in tree.card_alt_costs:
            if alt.kind == "morph (face up)":
                return _cost_value(str(alt.cost))
    return float(card.get("cmc") or 0)


def _the_mean(card: dict, link: DeathLink, board: Board, why: str) -> tuple[float, str]:
    """A sweep whose cost is unread: on curve, the measured mean sweep cast
    turn (``Board.mean_sweep_turn``); with an arrival table, its printed
    cast value, the table's distribution of when such cards are cast taking
    the place of the mean (E29 measured every card, convoke and the like
    included)."""
    from mtg_utils._analysis.links.impact import cast_value

    if board.arrival.rows:
        return max(1.0, cast_value(card, link)), why.replace(
            ": the mean", ": its printed cost, by the arrival table"
        )
    return board.mean_sweep_turn, why


def suspend_turns(card: dict) -> int:
    """The N of a suspend card ("Suspend N—[cost]", CR 702.62a): the own turns
    from paying its suspend cost to casting it; 0 for no suspend."""
    for tree in trees_for(dict(card)):
        for alt in tree.card_alt_costs:
            if alt.kind == "suspend":
                count = str(alt.cost).partition("\u2014")[0].strip()
                if count.isdigit():
                    return int(count)
    return 0


# ── a second cast (the owner's decision 83) ─────────────────────────────────────
#: How a SECOND cast's mana value is read, by the keyword that gives it (folded by
#: ``reads.normalised_keyword_name``): ``"cost"`` the keyword's own printed cost
#: (``ConceptTree.card_alt_costs``: flashback, CR 702.34a; escape, 702.138a;
#: harmonize, 702.180a); ``"printed"`` the card's own mana cost (jump-start,
#: 702.133a, and retrace, 702.81a, pay it with a card discarded beside it; a warp
#: card is cast from exile after the turn it was warped, 702.185a, for its mana
#: cost); ``"plus"`` its mana cost and the keyword's cost again (buyback, 702.27a:
#: the spell returns to its owner's hand only where the buyback cost was paid);
#: ``"free"`` nothing (rebound, 702.88a: "without paying its mana cost";
#: paradigm, 702.192a: "You may cast the copy without paying its mana cost").
SECOND_CAST_COSTS: dict[str, str] = {
    "flashback": "cost",
    "escape": "cost",
    "harmonize": "cost",
    "jumpstart": "printed",
    "retrace": "printed",
    "warp": "printed",
    "buyback": "plus",
    "rebound": "free",
    "paradigm": "free",
}
#: The keyword whose cast from the hand is the one that does not last (exiled at the
#: next end step, CR 702.185a): the second one is the card's own stay.
WARP = "warp"
#: The zero answer of a creature no line of which moves a number on that turn (what is
#: only learned, Starfield Vocalist's doubled triggers, is in force then too).
WARPED_NOTHING = "warped, no line of it moves a number on the one turn it is there"
#: The zero answer of a second cast whose lines alone would bring something: what a copy
#: was logged with holds both casts (``own_counts.once``).
IN_ITS_OWN_COUNT = "its lines' own counts hold what the second cast brings"
#: The second casts read NOTHING, each with its word (the slice's odd offers).
MAYHEM = (
    "mayhem casts only a card discarded this turn (CR 702.187b), "
    "never one cast and resolved"
)
DISTURB = (
    "disturb casts the back face (CR 702.146a), another object, "
    "whose links the card's own figures already read"
)
SECOND_CAST_WORDS: dict[str, str] = {"mayhem": MAYHEM, "disturb": DISTURB}
#: A keyword whose own cost is not typed in the tree.
NO_COST = "its cost is not typed"
#: The kind whose casts every kind nobody counted reads: a spell cast again from the
#: graveyard for a cost of its own.
FLASHBACK = "flashback"
#: The kind whose copy is cast on every turn once the spell has resolved (CR 702.192a).
PARADIGM = "paradigm"


#: The words of a second cast read by the general share: on a board nobody counted it
#: on, and of a kind nobody counted.
AGAIN_CARRIED = "carried: as often as limited's cards of its cost are cast again"
AGAIN_AS_FLASHBACK = (
    "HIGH (its second cast): nobody counted its keyword, read as flashback's, though "
    "it asks for more than mana"
)


@functools.cache
def _second_casts() -> dict[str, Any]:
    """How often a spell is cast a second time (``data/second_casts.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/own-casts-2/build.py``)."""
    path = files("mtg_utils").joinpath("data/second_casts.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _counted_again() -> dict[str, Any]:
    return _second_casts()["kinds"]


def _counted_on() -> str:
    return _second_casts()["meta"]["board"]


def comes_again(kind: str, cost: float) -> tuple[tuple[float, ...], ...]:
    """By the own turn of the first cast (the first turn first), then by own turns later
    (that turn first): of the copies not cast again yet, in the games that reach the
    turn, the share cast again on it, by a second cast of ``kind`` for ``cost`` mana.
    The row of the kind's own counted cost nearest to it (the dearer of two); a kind
    nobody counted (escape, jump-start, retrace, buyback: :func:`stands_for`) reads
    :data:`FLASHBACK`'s."""
    rows = _counted_again()[stands_for(kind)]
    near = min(rows, key=lambda one: (abs(int(one) - cost), -int(one)))
    return tuple(tuple(row) for row in rows[near]["again"])


def stands_for(kind: str) -> str:
    """The counted kind whose casts one of ``kind`` reads."""
    return kind if kind in _counted_again() else FLASHBACK


def again_words(kind: str, board: Board) -> tuple[str, ...]:
    """What the general share (:func:`comes_again`) is, behind a second cast of ``kind``
    on ``board`` that the card's own copies were not counted for."""
    out = () if board.name == _counted_on() else (AGAIN_CARRIED,)
    return out if stands_for(kind) == kind else (*out, AGAIN_AS_FLASHBACK)


class SecondCast(NamedTuple):
    """A card's second cast (:func:`second_cast`)."""

    #: The face printing the keyword (``ConceptTree.name``).
    face: str
    #: The keyword as phase names it (``ConceptTree.card_keywords``).
    keyword: str
    #: Its folded name, a key of :data:`SECOND_CAST_COSTS` or
    #: :data:`SECOND_CAST_WORDS`.
    kind: str
    #: The second cast's mana value; ``None`` where it is read as nothing.
    cost: float | None
    #: Why it reads nothing ("" where it is read).
    word: str
    #: The coloured symbols of the second cast's own cost, which a generic cut of
    #: it never removes (CR 118.7a); its generic mana is ``cost`` less these.
    pips: int = 0


def second_cast(card: dict, printed: float) -> SecondCast | None:
    """The first keyword of ``card``'s faces that casts it a second time from a
    graveyard or exile (:data:`SECOND_CAST_COSTS`, :data:`SECOND_CAST_WORDS`),
    with the second cast's mana value (``printed``: the card's own, as the
    numbers read it), or ``None`` for a card with none. The keyword's own cost is
    its printed cost's mana value (:func:`_cost_value`, X as nothing); what else
    it asks (cards exiled, a card or a land discarded, life, a creature tapped)
    is not priced."""
    faces = {x.lower() for x in phase_face_names(str(card.get("oracle_id") or ""))}
    for i, tree in enumerate(trees_for(dict(card))):
        if not (tree.name.lower() in faces or (not faces and i == 0)):
            continue
        for keyword in tree.card_keywords:
            kind = normalised_keyword_name(keyword)
            if kind in SECOND_CAST_WORDS:
                return SecondCast(
                    tree.name, keyword, kind, None, SECOND_CAST_WORDS[kind]
                )
            how = SECOND_CAST_COSTS.get(kind)
            if how is None:
                continue
            if how == "free":
                return SecondCast(tree.name, keyword, kind, 0, "")
            if how == "printed":
                return SecondCast(
                    tree.name, keyword, kind, printed, "", card_pips(card)
                )
            alt = next(
                (
                    str(a.cost)
                    for a in tree.card_alt_costs
                    if normalised_keyword_name(a.kind) == kind
                ),
                None,
            )
            if alt is None:
                return SecondCast(tree.name, keyword, kind, None, NO_COST)
            own = _cost_value(alt)
            pips = _pips(alt) + (card_pips(card) if how == "plus" else 0)
            cost = printed + own if how == "plus" else own
            return SecondCast(tree.name, keyword, kind, cost, "", pips)
    return None
