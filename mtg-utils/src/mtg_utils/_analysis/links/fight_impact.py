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

What no cell was counted on reads NOTHING and keeps its word (:data:`UNCOUNTED`): an
arriving creature's own fight, a fight an ability starts, one that waits on a condition,
one whose creature gets something the tree does not say."""

from __future__ import annotations

import functools
import json
from typing import TYPE_CHECKING, Any, NamedTuple

from mtg_utils._analysis.links import boosts, enters
from mtg_utils._analysis.links import noncreature_impact as nc
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.ways import price_share
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Mapping

    from mtg_utils._analysis.links.boosts import BoostLink
    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board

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
#: phase's tag of "if you cast this spell during your main phase".
_CAST_IN_MAIN = "CastDuringPhase"
_ATTACHMENTS = frozenset({"Aura", "Equipment"})
#: Under this keyword no damage destroys the fighter (CR 702.12b): no cell holds it.
_UNKILLED = "indestructible"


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


def _cell(card: dict, link: DeathLink) -> tuple[str, str] | None:
    """The cell a cast of ``link``'s fight reads and its status on the board it was
    counted on; ``None`` where none was counted on such a fight."""
    face = next((t for t in trees_for(card) if t.name == link.card), None)
    if face is None or link.conditional or link.reach != "one" or not link.targeted:
        return None
    if link.delivery != "spell":
        arrives = link.delivery == "triggered:enters" and link.own_moment
        attached = arrives and _ATTACHMENTS & set(face.card_subtypes)
        return (SORCERY, "stated") if attached else None
    if any(
        put.ability == link.ability and put.from_zone == "graveyard"
        for put in enters.card_enter_links(card)
    ):
        return RETURNED, "measured"
    given = [
        boost
        for boost in boosts.card_boost_links(card)
        if (boost.ability, boost.option) == (link.ability, link.option)
        and boost.side != "theirs"
    ]
    if any(b.who == "unknown" or b.parked or _UNKILLED in b.keywords for b in given):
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


def fighter_lost(card: dict, link: DeathLink, board: Board) -> Loss:
    """The creatures of yours a seen copy of ``card`` loses in the fight ``link`` starts
    with an opponent's creature (:attr:`DeathLink.fights_theirs`)."""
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
    casts = sum(
        use for _turn, use, _take in nc.card_use_turns(card, link, board, "theirs")
    )
    return Loss(casts * price_share(card, link) * lost, status)
