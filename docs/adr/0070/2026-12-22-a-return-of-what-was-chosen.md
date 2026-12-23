## Amendment, 2026-12-22: a return of what was chosen, and one card under a bound

The small families' open lines, third part, pieces F and H of their work list. Readings of
figures that exist; nothing was counted from the play data. The hand figures came before the
code (`impact/small-families-3/handH.py`, `handP.py`; Run Away Together's are Unsubstantiate's).

### The readings

- **A return of what was just chosen** (scored). "Choose two target creatures controlled by
  different players. Return those creatures to their owners' hands." (Run Away Together): phase
  writes a `TargetOnly` and then a `Bounce` of a `TrackedSet`, and no leave link was built. The set
  is now what the instruction just before the return chose (`deaths._just_chosen`): targets its
  player declares (CR 601.2c), ONE a side where the rule over them says each has a different
  controller. It reads as Unsubstantiate reads at the same cost: .722 opposing creatures on limited, .549 on
  Brawl, .624 on Commander, and one of yours (.789, .600, .682). With one opponent the part of yours is
  no alternative: your creature always goes back with theirs, and both targets are needed to cast it
  (CR 601.2c). Summon: Valefor's "each opponent chooses a creature" is each opponent's own pick, theirs
  and no target; the greatest among a player's own creatures is one of theirs whenever they have a
  creature, so the link carries `each_player` and no narrowing (.730, .512, 1.268). The removal job
  reads a move each player picks as an answer, named giver or not. A
  choice every player makes (Planar Overlay) and one with an instruction between (Barrin's Spite)
  stay unread. Both cards leave the ledger row that kept their `bounce_tempo`; Run Away Together
  now commits a crime too (CR 700.13: it targets a creature an opponent controls). Both cards enter
  the removal row on limited and Brawl; Commander is decided on the stack, where a bounce's away
  share stands under this slice (the figures as built: .624 and 1.268).
- **Row S3.1, one card under what the supply holds** (quick pass, EITHER). A put from a graveyard asked in
  a way the supply has no cell for reads what it has: a bound by the card's own power at the power
  printed on it (CR 208.1; Fiendish Panda, Alesha), "non-Bear" as every creature card, a bound beside
  a count above one as ONE card (Raise the Past, Dewdrop Cure, Leonardo's Technique), a noncreature,
  nonland permanent card as that supply (Astelli Reclaimer: events, no body).
- **A bound is read on later uses too.** `_repeating` read every return at another moment than its
  card's arrival with its bound DROPPED (Cavalier of Night, The Mountain-king's Return, Phoenix
  Down, Surgical Suite's back room): each use now finds a card under the bound, and the cap is held to the
  share of graveyards that have one.

### The hand figures

| card | limited, cards / points | Brawl |
|---|---|---|
| Fiendish Panda (dies) | .259 / 2.158 | .155 / 1.280 |
| Raise the Past | .476 / 3.645 | .321 / 2.517 |
| Dewdrop Cure | .487 / 3.794 | .359 / 2.865 |
| Leonardo's Technique | .577 / 4.964 | .391 / 3.445 |
| Astelli Reclaimer | .103 / none | .056 / none |
| Zombify, Unsummon (must not move) | .629 / 6.130; .723 | .427 / 4.237; .579 |

### The registry

No new family. The table gains row S3.1; `EnterLink` gains `own_bound`.

### The census


### BEFORE ANYTHING READS THIS NUMBER

- HIGH: Astelli Reclaimer by the noncreature cards dearer than the mana spent, and by its warp; a
  repeating return's cap (the share of graveyards that hold a cheap card stands above the cheap
  cards' own share: Alesha); "non-" a creature type a deck is built on; Run Away Together's part of
  yours reads as if you chose to aim at your own, though with one opponent it comes with theirs.
- LOW: the second and later cards of a wide return (Raise the Past, Dewdrop Cure); the counters
  Fiendish Panda and Alesha have grown by; Run Away Together on Commander, where both
  creatures may be opponents'; Summon: Valefor, whose opponents may not give up their least.
- A spacecraft's combat damage return (U.S.S. Reliant) is read before its station is paid: HIGH, the
  use machinery's own.
- NOTHING: a bound by the life gained this turn (Moseo), one under a completed dungeon (Barrowin of
  Clan Undurr: her venture enters one room, and nobody counts a dungeon completed).
- A bounce's own worth (it comes back) is the slice `bounce-away`'s: these figures fall with it.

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
- Stacked on the amendment "a creature returned to its owner's hand" of the same day, the opponents' part of a return to hand reads the share of its turns the creature is away: Run Away Together .368 on limited, .273 on Brawl and .319 on Commander; Summon: Valefor .390 / .263 / .660.
