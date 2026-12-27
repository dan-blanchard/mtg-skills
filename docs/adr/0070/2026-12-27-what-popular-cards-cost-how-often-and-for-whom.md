# What popular cards' lines cost, how often they come and whom they take

Status: accepted. Date: 2026-12-27.

Amends ADR-0070. Seven slices and their mends, built side by side and joined one after another. Six have an amendment of their own;
this one says what holds for the whole and is in none of them. All figures are limited's unless a board is named.

## What it holds

- **Whom a line takes, how many and how large** ([its amendment](2026-12-26-whom-a-line-takes-how-many-and-how-large.md)).
- **The counted lines of a card are shares of the same copies, and add**
  ([its amendment](2026-12-26-the-counted-lines-of-a-card-add.md)).
- **The most played lines no number answered** ([its amendment](2026-12-26-the-most-played-lines-no-number-answered.md)): a figure, a
  zero of their own, or an existing learned kind.
- **What a use costs you beside its mana** ([its amendment](2026-12-26-what-a-use-costs-you-beside-its-mana.md)).
- **How often a line comes** ([its amendment](2026-12-26-how-often-a-line-comes.md)).
- **Seventeen patterns our parser reads now** ([its amendment](2026-12-26-a-second-half-a-second-line-and-a-cost.md)).
- **A cycling nobody counted is used by the copies that were not cast.** Its pooled share is taken of what the card's casts and its
  other counted uses leave in the hand, over what the same population left there (`general_inputs.json`, `cycled.nonland.cast`).
  Nineteen cards move, only in the cards they draw: Scrounging Skyray .172 to .103, Clamorous Ironclad .31 to .45.

## What the joining settled

- **What you give up by your own choice is the least you have, on every board**, and a payment of your own that keeps something from
  you is made when it can be. This replaces the older reading, a creature each time and never a payment. The least is asked of the
  kind the card allows: a land or a token where it may be one (Possessed Portal), else a creature as often as nothing lesser stands
  there (Doom Foretold). In limited a counted share decides wherever the card has one. A card that takes
  again and again says LOW, for the lesser things run out.
- **An uncounted "often" word and a counted line are asked apart.** A line read at its own count still says what the count cannot
  know: the log holds the casts, not the draw or the tokens that hang on them.
- **Where two slices moved one card's count, both changes stand** (Phial of Galadriel, Quantum Riddler, Cursed Recording): the
  joined row is the union, checked field by field.

## Known, and not mended here

- The LOW word is not said yet in the token, event, arrival, made-body and graveyard families: 153 cards whose log is far over
  their figure. It is said without need on ten mana cards. No figure is touched by either.
- Momentum Breaker's discard stands too high and its life too low; Errand-Rider of Gondor misses that its loss is a card put back.
- Damage to the opponents' creatures counts as a closer on four cards (Cathedral Membrane, Fire Juggler, Thunderwave, Volcanic
  Torrent).
- Quantum Riddler's draws read low on the one turn it is out for its warp cost.

## Merged (2026-12-27)

- The merge gate on `01ff99ff13112cf725efe27568454758802c76bf` (on main `1e0759ddb`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 9 cards; events on 43 cards; removal_row on 5 cards; theirs on 88 cards; wipe_row on 2 cards; yours on 104 cards; label booleans on 1 cards; waits on 1 cards; lanes on 33 cards; need pages (Commander board): 326 in order, 329 in values, 0 needs on one side only; need pages (Historic Brawl board): 192 in order, 196 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 9, events 43, gained 172, mana 69, removal_row 5, theirs 88, wipe_row 2, yours 104
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 19746; body 2861, boost 76, death 6258, draw 8435, labels 1, labels (link facts under a label only) 1258, leave 9813, mana 14, protection 2403, waits 1; loose or errored: 0
  - LINK VALUES: cards differing 358; body 7, draw 158, mana 70, removal 126; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1496; arrivals 7 cards, 0 cells (changed word 7); bodies made (no token) 8 cards, 24 cells (changed word 2, gained a figure 7, moved 1); boosts 265 cards, 187 cells (changed status 1, changed word 251, gained a figure 19, lost a figure 1, moved 34); card draw 382 cards, 461 cells (changed status 10, changed word 288, gained a figure 36, moved 147); cost changes 14 cards, 65 cells (changed word 11, gained a figure 3, moved 9); counterspells 1 cards, 2 cells (moved 1); creature body 42 cards, 99 cells (changed status 16, changed word 25, gained a figure 16, moved 17); creature tokens' bodies 69 cards, 302 cells (changed word 55, gained a figure 45, moved 56); effect events 166 cards, 445 cells (changed word 91, gained a figure 57, lost a figure 12, moved 78); graveyard 3 cards, 9 cells (moved 3); life 220 cards, 294 cells (changed word 170, gained a figure 16, lost a figure 1, moved 79); mana 152 cards, 296 cells (changed status 11, changed word 112, gained a figure 5, moved 78); mill 24 cards, 33 cells (changed word 23, gained a figure 7, moved 2); prices 9 cards, 26 cells (changed word 1, moved 9); protection 10 cards, 91 cells (changed status 1, changed word 8, gained a figure 7, moved 2); removal 250 cards, 952 cells (changed word 167, gained a figure 85, lost a figure 83, moved 147); second cast 9 cards, 38 cells (changed word 3, gained a figure 1, moved 8); taps 15 cards, 13 cells (changed word 14, gained a figure 2, moved 1); tokens 12 cards, 23 cells (changed word 5, gained a figure 3, moved 6); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 33 ['Alms Beast', 'B.O.B. (Bevy of Beebles)', 'Bloomvine Regent // Claim Territory', 'Brad Boimler, Eager Ensign', 'Cat Collector', 'Cathedral Membrane', 'Cultivate', 'Diabolical Salvation', 'Dread Wight', 'Fire Juggler', 'Flare of Cultivation', 'Flourishing Bloom-Kin', 'Glimpse the Impossible', 'Goblin Maskmaker', 'Greater Werewolf', "Joven's Ferrets", "Kodama's Reach", 'Lesser Werewolf', 'Lt. Cmdr. Geordi La Forge', 'Master of Arms', 'Moku, Meandering Drummer', 'Monstrous War-Leech', 'Navigation Orb', 'New Master of Arms', 'Optimus Prime, Inspiring Leader']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 505 needs; needs on one side only 0; pages changed in order 326; per-card values changed 329; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 344 needs; needs on one side only 0; pages changed in order 192; per-card values changed 196; commanders' need lists differ False
  - source stamp: equal (5b909c8af3f5)
- CI's checks (run the way CI sees the machine): 9 suites done, 33936 tests passed (30458, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - READ (nonland): 77.8% of play (8,225 of 11,142 cards)
  - PRICED (nonland): 61.3% of play (6,194 of 11,142 cards)
  - OWED (nonland): 0.1% of play (38 of 11,142 cards)
  - READ (lands): 90.5% of play (612 of 726 cards)
  - PRICED (lands): 84.1% of play (543 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 96.6% of play (5,989 of 6,832 cards)
  - limited: PRICED (nonland): 78.4% of play (4,546 of 6,832 cards)
  - limited: OWED (nonland): 0.1% of play (6 of 6,832 cards)
  - limited: READ (lands): 99.0% of play (366 of 394 cards)
  - limited: PRICED (lands): 93.7% of play (328 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 56 cards changed class (0.58% of play weight); covered +54 (0.58%), -1 (0.00%)
  - lands: 5 cards changed class (0.15% of play weight); covered +5 (0.15%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Every changed signal, job, preset and removal row was read card by card; no scoring run (the owner's decision of 2026-12-25).
