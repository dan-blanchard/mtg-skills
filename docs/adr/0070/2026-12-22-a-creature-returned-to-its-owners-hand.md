## Amendment, 2026-12-22: a creature returned to its owner's hand

"Return target creature to its owner's hand" (Unsummon, Man-o'-War) read one whole removal, as
Swords to Plowshares does. The creature is cast again, so the removal number now counts such a
return for the share of the creature's remaining turns that it is away: the reading, the formula
and the function of the amendment "an exile until the card leaves" (`impact.kept_away`; the
coordinator's G610), with the time to the second cast in place of the exiling permanent's stay.
Airbend (CR 701.65a: exiled, "its owner may cast it by paying {2}"; `DeathLink.recast_paid`,
phase's `ExileWithAltCost`) is the same thing with a cheaper second cast, and has a count of its
own. "Its owner may play it" at the card's own cost (`PlayFromExile`: Extraordinary Journey,
Aerial Extortionist, Prowl, Soul Partition, Suspend Aggression) is not airbend: it reads the hand
curve, stated. Release to the Wind's free cast is in no field of the tree, so it reads the hand
curve too (HIGH, below). The two cards of that kind among the casts counted as airbend
(Extraordinary Journey, Suspend Aggression) are out of its count.

A RETURN ITS OWNER CANNOT CAST AGAIN AT ONCE (`DeathLink.bar`), stated: Llawan, Cephalid
Empress's own static ("your opponents can't cast blue creature spells") keeps what it returns
while it is out, so it reads as an exile until the card leaves does. Reflector Mage ("can't cast
spells with the same name as that creature until your next turn") is read WHOLE: phase parks that
sentence, so no node says it (`backlog.md`).

MARKED STATED ON LIMITED as well, the figures the same: what the count does not hold (activated
and loyalty abilities, later, granted and delayed triggers, a creature its owner picks).

COUNTED, no result read (`impact/bounce-away/PLAN.md`, written first; `count.py`,
`write_inputs.py`; `data/bounce_away.json`): the user's only cast of a turn after which one
opposing creature had left with no death filed, 25 sets. Of those creatures, while the game ran:

| what left | cards | creatures | tokens | not back one, two, three, five rounds on | share of its turns away |
|---|---|---|---|---|---|
| returned to hand | 59 | 1,122,610 | .12 | .47 .34 .27 .21 | .50 |
| airbent (cast again for {2}) | 5 | 75,408 | .09 | .33 .22 .16 .13 | .41 |
| (exiled by a creature until it leaves) | 11 | 139,471 | .10 | .71 .60 .52 .41 | .71 |

A token returned is gone (CR 111.7, 111.8) and counts as away. "Back" is the same card seen again
on that side; how often another COPY of a card comes is counted on plain kills (.06 after a round,
.16 after five) and taken off. Known answers first: a plain kill .914 a cast; a creature host .706
by the earlier count's own method; the opponent's hand grew by one card on .95 of the nontoken
returns on the user's own turn and on .02 of the kills.

BY THE TURN IT LEFT: a creature returned on turns up to 4 is away .43 of its turns, on 5 to 7 .52,
from 8 on .57, in one order (23 of the 24 sets with enough rows lower early than late): a curve for each, and each board
reads its OWN turns of casting. Nothing else is split: a return of many at once reads as one does
at the same turns (.43 .51 .57; 28,779 creatures), a return on the opponent's turn .51 against .49
on the caster's own (19% of the first are cast again the same turn). The returned creature's mana
value orders the share (.33 at one mana, .51 at six) and is not used: the number does not know
which creature it takes.
ON BRAWL AND COMMANDER the curves are carried (the registry's link row says so); the turns of
casting, the creature's stay and the length of the game are the board's own.

By hand (limited / Brawl / Commander, creatures removed a copy seen): Unsummon .723 to .369 / .579
to .288 / .661 to .339; Man-o'-War .766 to .379 / .598 to .287 / .627 to .310; Evacuation 1.897 to
1.027 / .887 to .466 / 4.399 to 2.339; Airbending Lesson .725 to .302 / .546 to .221 / .628 to .259.
Swords to Plowshares, Banisher Priest, Banishing Light and Griptide do not move.

WHO READS IT: the removal row and its floor in events (`labels.creature_removals`,
`removes_for_a_row`, `roles.removals_a_game`), the readout and the registry's link rows. An event
("a creature leaves the battlefield") is counted whole, and so are your own side and the "any"
side (so for a return to hand "any" is no longer "theirs" plus "yours"). The lanes and
views (`bounce_tempo`, `mass_bounce`) read the links' facts and do not move.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: the creature's enters ability happens again.
- ABOUT NOTHING: a creature that is back starts a new life and outlasts the one it would have had.
  Counted like with like it is .411 of a nontoken's turns away against .415 (other copies left in),
  .536 against .520 (taken off both): no error, or LOW by .02.
- HIGH: a creature its owner picks (Curfew) is their cheapest: a one-mana creature is away .33 of
  its turns, the average nontoken .41.
- HIGH: a free second cast (Release to the Wind) comes back sooner than the hand curve says.
- HIGH: Reflector Mage is read whole though its creature comes back after a round.
- LOW: "its owner may play it" where a spell costs {2} more (Soul Partition), or only until the end
  of their next turn, after which some never come back (Suspend Aggression).
- LOW: a return after which that player discards (Recoil, Discovery // Dispersal, Dinrova Horror):
  the creature itself can be the card discarded.
- LOW: the creature comes back unable to attack that turn; the Auras and counters it lost; a card
  with a repeating or later ability reads the turns the CARD is cast, not the later turns of use.
- EITHER WAY: a creature returned in combat neither blocks nor deals damage that turn (unread; for
  its caster, so LOW); the average creature stands for the one returned.
- NOT THIS NUMBER: the mana of the second cast is a tax on the opponent.
- WHOLE STILL, HIGH: a creature put into its owner's library (counted: from the top .77 of its
  turns away, top or bottom as its owner picks .68, the bottom 1; the card its owner does not draw
  is unread). Griptide reads 1.8 times a bounce where the count says about 1.5. Its own slice,
  next (the link does not carry the position). A noncreature permanent returned to hand.
- AIRBEND is in, by its own count (.41 of the turns away: a return that is cheap to undo).
- A RETURN OF MANY reads the single return's three curves: measured apart (.030 in all, .015 or
  less at the same turns) and joined.

### Merged (DATE)

The removal number's census on the played pool, base `d5a58dec9` against the head, `slice-kit
census`: on each of limited, Brawl and Commander 155 figures of 154 cards move, no card gained or
lost, one status on Commander. Cards that leave the removal row, played and not (`labels.removes_for_a_row`):
11 on limited (1 played), 12 on Brawl (none played), 125 on Commander (37 played).
