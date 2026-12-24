"""Instructions (phase: ``parser/oracle_effect/``). Each file holds the arms it reads
in its ``ARMS``; :func:`instruction` is all of them. ``sequence`` reads a whole sentence
of them."""

from __future__ import annotations

from dataclasses import replace

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle.context import ParseContext
from mtg_utils._card_ir.oracle.oracle_effect import (
    imperative,
    subject,
    token,
    zone_change,
)
from mtg_utils._card_ir.oracle.oracle_effect.body import Arm, Body
from mtg_utils._card_ir.oracle.oracle_nom import say

INSTRUCTIONS: tuple[Arm, ...] = (
    *imperative.ARMS,
    *zone_change.ARMS,
    *subject.ARMS,
    *token.ARMS,
)


def instruction(ctx: ParseContext) -> comb.Parser[Body]:
    """One instruction, "you may" in front of it where it is a choice (CR 608.2d)."""
    plain = comb.alt(*(arm(ctx) for arm in INSTRUCTIONS))
    may = say("you may", plain).map(lambda read: replace(read[0], optional=True))
    return comb.alt(may, plain)
