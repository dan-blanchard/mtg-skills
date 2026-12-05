"""Exclusive outcomes of one ability, shared by the link families.

Some abilities have outcomes of which only one happens: a die's results table
(CR 706.3a: each row "means "If the result was in this range, [effect].""), a
coin flip's win or loss (CR 705.2), a vote's choices (CR 701.38a), a mode
chosen at random, or an "instead" (CR 614.1a: a replacement effect) or
"otherwise" that swaps one effect for another. The owner's ruling R13 of
2026-12-02 weighs such outcomes by their chances and never adds them; the
ruling "a ruling reaches its reason" carries it to every number (ADR-0070's
amendment "either/or outcomes: the shared fact and the shared weighing").

* :class:`Branch` — one outcome a link sits in, read off its terms record
  (``terms.Outcome``) by the one conversion ``legacy.branches``: the
  card-draw, mana and leave links carry them as their ``branch`` fact
  (``DrawLink.branch``, ``ManaLink.branch``, ``DeathLink.branch``),
  outermost first.

Only the card-draw number weighs them (``links.draw_impact``); the mana and
removal numbers do not read ``branch`` yet.

This module imports no link module and not the record (``links.terms``): the
numbers that will weigh outcomes import it, and reach the record only through
the link modules (``test_links_terms``' import-graph test). So the conversion
from the record lives with the families' other record reads, in
``links.legacy``.
"""

from __future__ import annotations

from typing import NamedTuple

#: A group's name: the terms record's key (``terms.TermsKey``, a named tuple
#: of these: the face, the unit's origin and index, the field path).
GroupKey = tuple[str, str, int, tuple[str | int, ...]]


class Branch(NamedTuple):
    """One exclusive outcome of an ability a link sits in (its terms record's
    :class:`terms.Outcome`, over the shared read ``reads.effect_arms``): links
    in different arms of one group never resolve together."""

    #: The group: the terms record's key (``terms.TermsKey``, a
    #: :data:`GroupKey`: the face, the unit's origin and index, the field
    #: path) of the node the outcomes branch at (the roll, the flip, the vote,
    #: the instruction an "instead" or "otherwise" hangs on), so a group is
    #: one across the links of every family and unique across a card's
    #: abilities. An "if you win" written as a condition, whose group the
    #: record does not type, takes its ability's key. A key by position,
    #: never an ``id()``, and no ``Terms`` object: plain strings and numbers,
    #: a value a link fact (and a persisted sidecar) may hold.
    group: GroupKey | None
    #: ``die`` | ``flip`` | ``won`` | ``vote`` | ``labels`` | ``random`` |
    #: ``instead`` | ``otherwise`` | ``if_not`` (``terms.OutcomeKind``).
    kind: str
    #: Which outcome: a row's, choice's or mode's index, ``win_effect`` /
    #: ``lose_effect``, ``taken`` / ``rest``, ``won``.
    arm: str
    #: How many outcomes the group has.
    arms: int
    #: The outcome's chance by the rules where the tree fixes it (a plain
    #: die's row, CR 706.1a; a coin flip, each flip, CR 705.1; a mode at random),
    #: else ``None``.
    share: float | None
    #: For ``instead`` / ``otherwise``: whether its condition is the
    #: controller's own (``reads.condition_owned``).
    own: bool
    #: How many times the outcome is drawn, the arm it gives resolving each
    #: time: several coin flips at once (``reads.flip_count``), else 1.
    times: int = 1
    #: For ``instead`` / ``otherwise`` / ``if_not``: whether the arm its
    #: condition gives is settled on every use the number counts (``True``
    #: always, ``False`` never: a cast from the hand, a free decline of your
    #: own), ``None`` a condition (``reads.ExclusiveArm.held``).
    held: bool | None = None
    #: For a vote (and friend or foe): who votes or labels (``terms.Voters``:
    #: ``each_player``, ``opponents``, ``controller``), else ``""``.
    voters: str = ""
    #: For a vote (and friend or foe): the card's tie rule
    #: (``terms.TieRule``: ``arm`` where a tie goes to one outcome, ``each_tied``
    #: where every tied outcome happens, ``none``), else ``""``.
    tie_rule: str = ""
    #: For a vote whose tie rule names an outcome: that outcome's arm.
    tie_arm: str | None = None
