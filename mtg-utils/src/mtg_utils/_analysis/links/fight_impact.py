"""YOUR OWN CREATURE IN THE FIGHT YOUR CARD STARTS (ADR-0070's amendment "your own
creature in a fight"): how many creatures of yours a seen copy loses in it, a LOSS of
its own beside the kill and never taken off it.

Both creatures of a fight deal damage equal to their power to the other (CR 701.14a), so
a spell that makes a creature of yours fight one of theirs may cost you yours. The
cost was counted (``data/own_fighter.json``): the caster's creatures lost on the turn of
the cast, more than on a cast of a spell where only yours deals damage. ONE CAST loses
its cell's figure (:func:`_cell`), and a copy seen as many of them as it makes casts of
the kill in the same fight; the kill's own figure has no part in it. The cell goes by

* the speed the fight comes at, an Aura or an Equipment that starts it as it arrives
  read as the sorcery (stated);
* the toughness the same ability gives the creature that fights (its own boosts,
  ``boosts.card_boost_links``): none, some, some only in your own main phase, or more
  than any fighter's power;
* whether the spell itself put that creature back onto the battlefield.

A CREATURE THAT FIGHTS AS IT ARRIVES has cells of its own (the file's ``arrivals``;
G780 (4)), each counted on one card and read for that card's own shape alone: its
printed body, the condition, the modes beside it, whom it may fight (:func:`_arrival`).
Such a cell is a cast's whether the creature fought or not, so nothing else is taken of
it again. A battle that makes another creature of yours fight has one too, counted once:
stated, LOW.

A CREATURE WHOSE OWN ABILITY MAKES IT FIGHT LATER (as it attacks, as it turns over, for
a price) is one known body: it is lost where the creature it fights has at least its
toughness in power (CR 704.5g), the share of creatures played that have
(:func:`_by_its_size`; row :data:`ITS_SIZE_ROW`), once a fight the kill's number counts.

A CHAPTER of a Saga and a LOYALTY ability that make a creature of yours fight come in
your own main phase (CR 715.3c, 606.3), whosever creature it may fight: read as the
sorcery (stated).

What no cell was counted on reads NOTHING and keeps its word (:data:`UNCOUNTED`): an
arriving creature of another body, a fight handed to other creatures, a spell's that
waits on a condition, one whose creature gets something the tree does not say."""

from __future__ import annotations

import functools
import json
from dataclasses import replace
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis.links import boosts, deaths, enters
from mtg_utils._analysis.links import noncreature_impact as nc
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.ways import AsCast, price_share
from mtg_utils._card_ir.crosswalk.reads import tag_of
from mtg_utils._card_ir.paid_costs import PAID, split_id
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Mapping

    from mtg_utils._analysis.links.boosts import BoostLink
    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._card_ir.crosswalk.core import ConceptTree

#: The word of a fight no cell was counted on.
UNCOUNTED = "how often your creature dies in its fight is uncounted"
#: A ZERO ANSWER (``ability_classes.ZERO_ANSWERS``): the toughness given is more than
#: any fighter's power, and the count found no creature of yours lost.
UNHURT = "your creature in the fight gets more toughness than any fighter has power"

#: The cells of ``data/own_fighter.json``.
INSTANT = "instant"
MAIN_PHASE = "instant_main_phase"
SORCERY = "sorcery"
BEYOND = "beyond_power"
RETURNED = "returned"
#: The rows of ``data/quick_pass.json``: a cell read on a kind beside the one counted.
INSTANT_ALWAYS_ROW = "FI.1"
SORCERY_BARE_ROW = "FI.2"
ITS_SIZE_ROW = "FI.3"
#: phase's tag of "if you cast this spell during your main phase".
_CAST_IN_MAIN = "CastDuringPhase"
_ATTACHMENTS = frozenset({"Aura", "Equipment"})
#: Under this keyword no damage destroys the fighter (CR 702.12b): no cell holds it.
_UNKILLED = "indestructible"
_ARRIVES = "triggered:enters"
#: The fighter of an ``arrivals`` cell that is no arriving creature itself.
ANOTHER = "another"


@functools.cache
def table() -> Mapping[str, Any]:
    """The pinned count (``data/own_fighter.json``)."""
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/own_fighter.json")
    return json.loads(path.read_text(encoding="utf-8"))


class Loss(NamedTuple):
    """What a seen copy loses of yours in one fight, how sure that is, and its word."""

    value: float = 0.0
    status: str = ""
    word: str = ""


def _gives(boost: BoostLink) -> float:
    """The toughness ``boost`` gives, a size the tree leaves to X or a count as the
    least there is: some."""
    if boost.amount == "fixed":
        each = boost.count if boost.held == boosts.COUNTER else 1
        return max(0, (boost.toughness or 0) * (each or 0))
    return float(boost.x_signs[1] > 0 or boost.count_per[1] > 0)


def _face(card: dict, link: DeathLink) -> ConceptTree | None:
    return next((t for t in trees_for(card) if t.name == link.card), None)


def _given(card: dict, link: DeathLink) -> list[BoostLink] | None:
    """What ``link``'s ability gives a creature of yours beside its fight; ``None``
    where the tree does not say it, or where no damage destroys the creature."""
    given = [
        boost
        for boost in boosts.card_boost_links(card)
        if (boost.ability, boost.option) == (link.ability, link.option)
        and boost.side != "theirs"
    ]
    if any(b.who == "unknown" or b.parked or _UNKILLED in b.keywords for b in given):
        return None
    return given


def _as_printed(
    card: dict, link: DeathLink, board: Board
) -> tuple[dict, DeathLink, Board]:
    """``card``, ``link`` and ``board`` before the way that pays for the fight was split
    off: that way has met the condition the printed line asks, and makes a share of the
    casts a cell is counted over."""
    own, way = split_id(str(card.get("oracle_id") or ""))
    if way != PAID:
        return card, link, board
    printed = {**card, "oracle_id": own}
    links = deaths.card_leave_links(printed, "you")
    same = (k for k in links if (k.ability, k.route) == (link.ability, link.route))
    if isinstance(board.arrival, AsCast):
        board = replace(board, arrival=board.arrival.first_cast)
    return printed, next(same, link), board


def _arrival(card: dict, link: DeathLink) -> Mapping[str, Any] | None:
    """The cell of ``arrivals`` counted on a card of ``link``'s own shape: the body of
    the creature that fights as it arrives (or what makes another of yours fight), what
    the ability gives it, the condition, the modes, whom it may fight."""
    card, link, _board = _as_printed(card, link, LIMITED)
    if (
        (link.route, link.delivery, link.whose) != ("fight", _ARRIVES, "either")
        or not link.own_moment
        or link.reach != "one"
        or not link.targeted
    ):
        return None
    face, given = _face(card, link), _given(card, link)
    if face is None or given is None:
        return None
    who: dict[str, Any] = (
        {"fighter": [face.power, face.toughness]}
        if _fights_itself(face, link)
        else {"fighter": ANOTHER, "starts": list(face.card_types)}
    )
    shape = who | {
        "gives": sum(map(_gives, given)),
        "condition": link.condition or "",
        "modes": link.option.printed if link.option else 1,
        "narrowed": list(link.narrowed),
    }
    return next((c for c in table()["arrivals"] if c["shape"] == shape), None)


def costs_its_fighter(card: dict, link: DeathLink) -> bool:
    """Whether a loss of your own fighter belongs to ``link``: it fights an opponent's
    creature, or it may fight anyone's and its like was counted as it arrives or is a
    creature of yours that a chapter or a loyalty ability has fight."""
    return (
        link.fights_theirs
        or _arrival(card, link) is not None
        or (_by_a_permanent(link) and _yours_fights(card, link))
    )


def _by_a_permanent(link: DeathLink) -> bool:
    """Whether a chapter or a loyalty ability starts the fight: in your own main
    phase."""
    return link.route == "fight" and (bool(link.chapter) or link.loyalty is not None)


def _yours_fights(card: dict, link: DeathLink) -> bool:
    """Whether the creature that fights is the card's own or one its text says you
    control."""
    face = _face(card, link)
    if face is None:
        return False
    subjects = [
        getattr(effect.node, "subject", None)
        for effect in face.units[link.unit_index].effects
        if tag_of(effect.node) == "Fight"
    ]
    return bool(subjects) and all(
        tag_of(one) == "SelfRef" or getattr(one, "controller", None) == "You"
        for one in subjects
    )


def _cell(card: dict, link: DeathLink) -> tuple[str, str] | None:
    """The cell a cast of ``link``'s fight reads and its status on the board it was
    counted on; ``None`` where none was counted on such a fight."""
    face = _face(card, link)
    if face is None or link.conditional or link.reach != "one" or not link.targeted:
        return None
    if link.delivery != "spell":
        arrives = link.delivery == _ARRIVES and link.own_moment
        attached = arrives and _ATTACHMENTS & set(face.card_subtypes)
        return (SORCERY, "stated") if attached or _by_a_permanent(link) else None
    if any(
        put.ability == link.ability and put.from_zone == "graveyard"
        for put in enters.card_enter_links(card)
    ):
        return RETURNED, "measured"
    given = _given(card, link)
    if given is None:
        return None
    some = [boost for boost in given if _gives(boost) > 0]
    always = [boost for boost in some if not boost.conditional]
    sure = sum(_gives(boost) for boost in always)
    if sure >= table()["beyond_power_from"]:
        counted = sure >= table()["beyond_power_counted_at"]
        return BEYOND, "measured" if counted else "stated"
    if not face.is_type("Instant"):
        return SORCERY, "measured" if some else SORCERY_BARE_ROW
    if not some:
        return INSTANT, "measured"
    if always:
        return MAIN_PHASE, INSTANT_ALWAYS_ROW
    if all(boost.condition == _CAST_IN_MAIN for boost in some):
        return MAIN_PHASE, "measured"
    return None


def _fights_itself(face: ConceptTree, link: DeathLink) -> bool:
    """Whether the fight ``link`` starts is the card's own creature's."""
    subjects = {
        tag_of(getattr(effect.node, "subject", None))
        for effect in face.units[link.unit_index].effects
        if tag_of(effect.node) == "Fight"
    }
    return subjects == {"SelfRef"} and face.is_type("Creature")


def _by_its_size(card: dict, link: DeathLink, board: Board) -> float | None:
    """How often a fight kills the card itself: the share of creatures with at least its
    toughness in power, what the same ability gives it first counted in. ``None`` for a
    fight of a spell's or an arrival's (their cells), of another creature, or one whose
    own body the tree does not say."""
    face, given = _face(card, link), _given(card, link)
    if (
        link.delivery in ("spell", _ARRIVES)
        or link.conditional
        or face is None
        or given is None
        or not (_fights_itself(face, link) and str(face.toughness or "").isdigit())
        or any(boost.conditional and _gives(boost) for boost in given)
    ):
        return None
    toughness = int(cast("Any", face.toughness)) + int(sum(map(_gives, given)))
    smaller = board.power_at_most
    return 1 - smaller[min(toughness, len(smaller)) - 1] if toughness > 0 else 1.0


def fighter_lost(card: dict, link: DeathLink, board: Board) -> Loss:
    """The creatures of yours a seen copy of ``card`` loses in the fight ``link`` starts
    with an opponent's creature (:func:`costs_its_fighter`)."""
    arrives = _arrival(card, link)
    if arrives is not None:
        # a cell of every cast: those that never paid for the fight are in it
        card, link, board = _as_printed(card, link, board)
    casts = sum(
        use for _turn, use, _take in nc.card_use_turns(card, link, board, "theirs")
    )
    if arrives is not None:
        here = "measured" if board.name == LIMITED.name else "carried"
        return Loss(casts * arrives["lost"], here if arrives["run"] else "stated")
    share = _by_its_size(card, link, board)
    if share is not None:
        status = str(qp.row(ITS_SIZE_ROW)["status"])
        if not share:
            return Loss(status=status, word=UNHURT)
        return Loss(casts * share, status)
    found = _cell(card, link)
    if found is None:
        return Loss(word=UNCOUNTED)
    cell, status = found
    if status in (INSTANT_ALWAYS_ROW, SORCERY_BARE_ROW):
        status = str(qp.row(status)["status"])
    elif status == "measured" and link.modal:
        status = "stated"  # no modal spell was counted: its option at the cell's figure
    elif status == "measured" and board.name != LIMITED.name:
        status = "carried"
    lost = table()["cells"][cell]["lost"]
    if not lost:
        return Loss(status=status, word=UNHURT)
    return Loss(casts * price_share(card, link) * lost, status)
