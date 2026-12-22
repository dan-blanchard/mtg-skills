"""The types of the marks the recovery stage leaves on a parked clause's node
(``ConceptNode.parked_mana`` / ``parked_tokens``), which the shared clause
grammar returns and the mana links read.

Their own module, not ``crosswalk.core`` beside ``ConceptNode``: the clause
grammar returns them, and ``crosswalk.core`` imports ``crosswalk.reads``, which
imports the clause grammar, so the grammar cannot import ``crosswalk.core``.
This module imports nothing of the package.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

#: The ``ConceptNode.no_value`` mark of "it perpetually gains prismatic" on a
#: card an earlier instruction of the same chain conjured or drafted (the
#: owner's decision 71: a rider on that card, no value of its own).
PRISMATIC_RIDER = "prismatic rider"

#: The coverage rows' mark of a parked clause a shared read already weighs, so its
#: number stands on it: the "Otherwise" between two typed arms (``reads.
#: parked_otherwise_weighed``), a discard under an "unless" (``reads.
#: parked_unless_discard``). Written by ``unit_text.parked_clauses``.
READ_BESIDE = "read beside it"

#: Who adds the mana a parked add names, as the clause's subject says (CR 106.3:
#: a spell or ability "instructs a player to add that mana"): ``you`` (the
#: instruction's own, or "you add"), ``chosen`` (a player the controller picks:
#: "a player of your choice", "target player"), ``each`` ("each player"),
#: ``opponents`` ("each opponent", "an opponent", "target opponent"), ``its
#: controller`` (the controller of the object the ability names).
ManaAdder = Literal["you", "chosen", "each", "opponents", "its controller"]


#: A parked add phase has a typed form for, the clause read whole: ``colorless``
#: ("Add {C}", "adds {C}{C}": phase's ``Colorless``), ``chosen color`` ("Add one
#: mana of a chosen color": phase's ``ChosenColor``); ``""`` for any other.
ManaForm = Literal["colorless", "chosen color", ""]


@dataclass(frozen=True)
class ParkedMana:
    """What a parked "add" clause adds: ``amount`` the mana one use adds where
    the clause states it (``None``: a count the clause names, an X, "the mana
    lost this way"), ``who`` adds it (:data:`ManaAdder`), and the typed
    ``form`` phase writes for the same words where it has one
    (:data:`ManaForm`)."""

    amount: int | None
    who: ManaAdder
    form: ManaForm = ""


@dataclass(frozen=True)
class ParkedTokens:
    """How many tokens a parked "create" clause makes: ``count`` where the
    clause states a number ("create a tapped Powerstone token": 1), ``None``
    where it names a count ("create a Treasure token for each creature that
    crewed it this turn"; "a number of Treasure tokens equal to the other
    result"), ``tapped`` where they enter tapped."""

    count: int | None
    tapped: bool = False


#: Where :func:`~mtg_utils._card_ir.parked_ledger.mark_parked_lines` leaves the
#: ledger's row on a clause phase parked. An attribute beside the node's fields, as
#: ``crosswalk.core.UNPARSED_COST_ATTR`` is: the mirror is not written.
PARKED_LINE_ATTR = "_ir_parked_line"


@dataclass(frozen=True)
class ParkedLine:
    """What a parked clause IS, by its row in the ledger (``parked_ledger``), for the
    coverage classes alone: no lane, no number and no family reads it."""

    #: a kind of line: learned (``data/learned_lines.json``) or counted elsewhere
    #: (``ability_classes.COUNTED_ELSEWHERE``)
    kind: str
    #: what carries it, in words; ``""`` for a learned kind
    carrier: str = ""
    #: ``benefit`` / ``drawback``, ``""`` for a carried one
    side: str = ""
    #: ``turns`` / ``events`` / ``a card``, ``""`` for a carried one
    measure: str = ""
    #: the clause states a condition
    condition: bool = False
    #: the row is keyed on the ability's whole text: it speaks for all of it
    whole: bool = False


def parked_line(node: object) -> ParkedLine | None:
    """The ledger's mark on ``node``, ``None`` for a clause with no row."""
    return getattr(node, PARKED_LINE_ATTR, None)
