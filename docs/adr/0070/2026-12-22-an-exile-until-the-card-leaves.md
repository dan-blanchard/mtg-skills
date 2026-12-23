## Amendment, 2026-12-22: an exile until the card leaves

"Exile target creature an opponent controls until this creature leaves the battlefield" (CR
610.3) read one whole removal, on Banisher Priest as on Swords to Plowshares. The creature
comes back when the priest dies. The removal number now counts such an exile for the share of
the creature's remaining turns that it stays away (`impact.kept_away`), as an Aura's lock
takes the share of the turns its Aura stays and a Saga that returns what it exiled takes the
chapters between (the coordinator's G594 (B)).

COUNTED, no result read (`impact/exile-until/PLAN.md`, `count.py`, `write_inputs.py`;
`data/exile_until.json`): 951,703 casts in 25 sets, each the user's only cast of a turn, attack
or not (a flash cast read off the board counts where no other cast is listed), after which one
opposing creature was gone with no death filed. Of those creatures, while the game ran:

| exiled by | cards | casts | still away one, two, three, five rounds on | there at the game's end |
|---|---|---|---|---|
| a creature | 11 | 136,322 | .71 .60 .52 .41 | .51 |
| an Aura on your creature | 3 | 30,673 | .70 .55 .44 .29 | .52 |
| a Vehicle | 2 | 21,807 | .80 .69 .61 .49 | .65 |
| an artifact | 6 | 79,489 | .94 .91 .88 .84 | .87 |
| an Aura on a land | 4 | 59,566 | .96 .94 .92 .90 | .92 |
| an enchantment | 23 | 623,846 | .95 .93 .91 .89 | .91 |

The last column is the share of hosts still there at the end. A token exiled never comes back
(CR 111.8) and counts as away: 9% of what creatures exile, 3% of what enchantments do. The mana
value adds nothing: creatures of 2 to 6 mana read .64 to .72 with no order, enchantments .93 to
.96. The known answer first: a plain kill spell removes .914 a cast on every single cast (the
README's own-rule figure is .912), the enchantments .904 at the cast, the creatures .872.

THE READING. Over the rounds the creature would have stayed (`Board.survives_creature`, while the
game runs), the counted share still away; the mean over the turns the card is cast. A creature
that returned was also counted: 1 less its real turns back over the turns it would have had is
.680 for creatures and .939 for enchantments where the reading gives .675 and .943 (nontokens).
This agreement is for creatures and enchantments only (see the Aura on a creature below).
ON BRAWL AND COMMANDER the count is carried and moved by the board's own stay of a creature over
limited's: a creature that exiles stays longer on Brawl, less long on Commander; an
enchantment's stay is limited's on all three. The registry's link row says `carried` there.

A host that gives the card back to its owner's HAND (Fear of Abduction) reads its kind's share,
QUICK PASS (row `EX.1`, `data/quick_pass.json`; direction LOW). The link's fact
(`DeathLink.handed_back`) is true once the linked return to the hand is read
(`removal-leftovers`); until then the card reads one whole removal.

By hand (limited / Brawl / Commander, creatures removed a copy seen): Banisher Priest .766 to
.529 / .598 to .437 / .627 to .412; Oblivion Ring .737 to .698 / .615 to .581; Stasis Snare the
same; Dimensional Exile .759 to .722 / .716 to .679; Sheltered by Ghosts .759 to .491 / .716 to
.484. Swords to Plowshares, Murder and Man-o'-War do not move. An exile whose permanent never
left would read one whole removal.

WHO READS IT: the removal row and its floor in events (`labels.creature_removals`,
`removes_for_a_row`, `roles.removals_a_game`), the readout and the registry's link rows. An event
("a creature leaves the battlefield") is counted whole, and so is your own side.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: the creature comes back with its enters ability again; a host that ends itself (Static
  Prison .835, read at .95; Parallax Wave); the opponent's Auras and counters lost are not added.
- HIGH: an Aura on a creature: by the creature's real turns back it keeps about .03 less again
  (the reviewer's second count: Sheltered by Ghosts .465, Faith Unbroken .406 on limited).
- HIGH: a Saga that exiles until it leaves is sacrificed after its last chapter: Trial of a Time
  Lord reads .95 a chapter, by hand .42 to .74. The same for Summon: Ixion, Battle at the
  Helvault and Vault 13: Dweller's Journey (none is played).
- HIGH: Palace Jailer (until an opponent becomes the monarch) still reads one whole removal.
- LOW: Hostage Taker, whose controller may cast the exiled card and keep it. Gelatinous Cube:
  its Dissolve puts the exiled card into its owner's graveyard for good.
- LOW: a card given back to its owner's hand (row `EX.1`): the second cast's turn and mana.
- EITHER WAY: the board's average creature stands for the one exiled; a Vehicle rests on two cards.
- NOT READ: the noncreature permanents such a card exiles are still counted whole.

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
