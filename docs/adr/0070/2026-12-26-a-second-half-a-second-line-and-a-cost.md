# A second half, a second line, and a cost: seventeen patterns phase cuts short

**2026-12-26.** Of 51 cards limited plays often and our numbers did not read whole, sixteen lacked what phase cuts off a sentence: the half
behind an "and", the second of two lines, an ability's limit, a cost's second part. Seventeen patterns are rules of our parser now,
and 41 cards of the whole pool read otherwise by them. Each writes phase's own form, proven by a record of phase's that holds it, or
reads nothing.

**Halves.** Two subjects under one duration ("~ gets +2/+1 and creatures you control gain trample until end of turn") are two
instructions, each with its subject. "One of them ... and the other ..." parts what a search found. A counter that goes "on one of
them" asks for the choice first.

**Lines.** An ability word's line that says "instead" takes the place of the line above it. An "if" that phase dropped goes on its
instruction. "At the beginning of the next end step, if any of those cards remain exiled" is an instruction of the ability that exiled
them. A static that keeps its condition and does nothing gets what it does.

**Costs and limits** (`oracle_cost.py`, new: what stands in front of a colon or behind "by"). "This card and two other cards named ..."
as one cost, a cast from the graveyard "by paying <mana> and exiling <cards>", an equip cost that is less for some creatures. "Activate only
if ..." is the ability's limit and no instruction. "Spells you cast this turn cost {1} less" keeps which spells.

**What a thing does as it enters**, more counters "instead", the first gain of life "during each of your turns", and a number "other
than the first" are read in the slot phase has for them. "Double-faced" has none: that slot is ours (`slots.py`).

**What the numbers learned with them.** A choice among an instruction's targets is a use of that instruction. A cost that is less for
a target asks how often such a target stands. What one payment buys is no extra of itself. How many copies of itself a card's cost
exiles is read off the typed cost, no longer off its words. A boost for the turn is granted on your turn where the ability is.

**Left unread**: 34 of the 51 cards, each with the slot phase's types lack or the number that waits, in the slice's list; one more
was read by the rules under these. Two rules stand on a form phase's engine may refuse (a cast from the graveyard for another cost; a
set of cards that remain exiled): they serve our reading and are not offered to phase before a run of its engine.

**The mend (2026-12-26).** Seven of the eight open lines these rules read are out of `open_lines.json`; Flywheel Racer's stays
with `mended`, for its mana is read once a game and not once a turn it is crewed. The three ledger rows our parser serves now
are gone or narrowed (`shrink_clause_dropped` keeps Decimator Beetle), the four cards the rules change are in the snapshot, and
the subject of Henry Wu's condition is written as phase's type has it (`{"type": "EventTarget"}`, a shape of
`oracle/shapes.py`).
The readout now says LOW on three figures the review found low: a creature cost or condition that asks for a colorless one (row
`R2E.colorless_creature.j2`), a draw asked of the card revealed after a scry, and the tokens counted off several exiled cards.
