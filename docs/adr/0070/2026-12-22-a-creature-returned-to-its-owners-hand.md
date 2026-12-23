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

### The slice's own census

The removal number's census on the played pool, base `d5a58dec9` against the head, `slice-kit
census`: on each of limited, Brawl and Commander 155 figures of 154 cards move, no card gained or
lost, one status on Commander. Cards that leave the removal row, played and not (`labels.removes_for_a_row`):
11 on limited (1 played), 12 on Brawl (none played), 125 on Commander (37 played).

## Merged (2026-12-22)

- The merge gate on `38058ad39` (on main `d72f1250d`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 162 cards; events on 330 cards; removal_row on 146 cards; theirs on 539 cards; wipe_row on 1 cards; yours on 108 cards; label booleans on 2 cards; lanes on 1 cards; need pages (Commander board): 314 in order, 319 in values, 0 needs on one side only; need pages (Historic Brawl board): 186 in order, 188 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 162, events 330, gained 23, mana 2, removal_row 146, theirs 539, wipe_row 1, yours 108
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 20091; body 2860, boost 11039, death 6267, draw 33, labels 2, labels (link facts under a label only) 1257, leave 9808, mana 3, protection 23; loose or errored: 0
  - LINK VALUES: cards differing 290; body 167, draw 24, mana 2, removal 107; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1691; arrivals 112 cards, 379 cells (changed status 1, changed word 99, gained a figure 27, lost a figure 5, moved 54); boosts 157 cards, 331 cells (changed status 14, changed word 130, gained a figure 52, lost a figure 12, moved 30); card draw 23 cards, 69 cells (changed word 13, lost a figure 12, moved 12); cost changes 1 cards, 0 cells (changed word 1); counterspells 20 cards, 116 cells (changed word 19, gained a figure 17); creature body 1 cards, 3 cells (changed word 1, lost a figure 1); creature tokens' bodies 507 cards, 1023 cells (changed word 347, lost a figure 61, moved 304); creatures taken 1 cards, 9 cells (changed word 1, lost a figure 1); effect events 132 cards, 381 cells (changed word 14, gained a figure 109, lost a figure 5, moved 4); flash ambush 23 cards, 36 cells (changed status 1, changed word 22, gained a figure 9, moved 1); life 5 cards, 18 cells (changed word 3, lost a figure 3, moved 2); mana 2 cards, 9 cells (changed word 1, lost a figure 1, moved 2); protection 150 cards, 1737 cells (changed status 5, changed word 139, gained a figure 141, moved 16); removal 695 cards, 2151 cells (changed status 2, changed word 104, gained a figure 2, lost a figure 110, moved 579); second cast 17 cards, 69 cells (changed word 2, gained a figure 1, moved 15); taps 4 cards, 10 cells (changed word 3, gained a figure 2, moved 2); tokens 162 cards, 432 cells (changed status 1, changed word 2, lost a figure 1, moved 161); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 1 ['Run Away Together']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 314; per-card values changed 319; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 186; per-card values changed 188; commanders' need lists differ False
  - source stamp: equal (5ed7901cbd4d)
- CI's checks (run the way CI sees the machine): 9 suites done, 25623 tests passed (22145, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 70.0% (7,801), the land drop 0.4% (41), partly 26.2% (2,915), unread 3.5% (385), other 0.0% (0)
  - READ (nonland): 73.6% of play (7,842 of 11,142 cards)
  - PRICED (nonland): 59.7% of play (6,103 of 11,142 cards)
  - OWED (nonland): 0.2% of play (42 of 11,142 cards)
  - READ (lands): 87.1% of play (517 of 726 cards)
  - PRICED (lands): 81.2% of play (456 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.7% of play (5,612 of 6,832 cards)
  - limited: PRICED (nonland): 77.4% of play (4,399 of 6,832 cards)
  - limited: OWED (nonland): 0.2% of play (14 of 6,832 cards)
  - limited: READ (lands): 89.7% of play (308 of 394 cards)
  - limited: PRICED (lands): 84.1% of play (283 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 128 cards changed class (1.14% of play weight); covered +91 (0.89%), -35 (0.24%)
  - lands: 2 cards changed class (0.06% of play weight); covered +1 (0.00%), -0 (0.00%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
