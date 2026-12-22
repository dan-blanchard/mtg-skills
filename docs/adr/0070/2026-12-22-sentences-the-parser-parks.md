## Amendment, 2026-12-22: sentences the parser parks, typed in the tree

Six shapes phase leaves unparsed, or parses without the words that govern them, are written
in phase's own form on the raw face records: `_card_ir/parked_sentences.py`, a stage before
`misparsed_shapes`, its words read once by `clause_grammar.parked_*`. Every lane and every link
sees the typed node, so this slice is SCORED.

### The rows (13 cards, all played on limited)
| shape | written as | cards |
|---|---|---|
| "If X, ... instead" parked | `ConditionInstead` (Burning Hands; CR 614.1a) | Nasty End, Jetmir's Fixer, Paragon of Modernity, Lithomantic Barrage |
| an Aura's two-armed static | Pacifism's two statics beside the kept arm; Bonds of Faith's arms each under phase's `RecipientMatchesFilter` or its `Not` (Gift of Fangs) | Dog Umbra, Bonds of Faith |
| a lock beside a granted ability that names its granter | Pacifism's two statics; the grant stays parked | Hold for Ransom |
| "When it connives this way, return ..." | `Bounce` under `WhenYouDo` (Dream Eater; CR 603.12) | Psychic Pickpocket, Obscura Interceptor |
| two instructions joined by "and" | two effect nodes | Tangled Skyline, Krydle of Baldur's Gate, Absolving Lammasu |
| "mill two cards, then ~ gets +X/+X" | the `Mill`, then the pump on the card | Stubborn Burrowfiend |

The "instead" row writes the newer phase's own form for Nasty End, Jetmir's Fixer and Paragon
of Modernity (`scope: ResolvingActivation`), so those three pins retire at that bump; the row
stays for Lithomantic Barrage, which the newer phase still parks.

### Read and left parked, with the figure that says why
Dragon's Fire (its typed form took the removal number from 0.722 to 0.455) and Bring Low (0.684
to 0.653): each rider can only make the spell better, and the removal number reads the arm it
cannot size at a conditional's 0.7 in place of the plain spell. They keep the plain spell's
figure until an "instead" arm never reads under the arm it replaces.

### An "Otherwise," is no gap
The shared walk already reads the parked arm (`reads.exclusive_arms`); a row that typed it broke that
reading, so there is none. The meter's "parked clause" on those cards is the coverage label alone.

Retired with this slice: the ledger row `is_a_human_unrecognized` and Psychic Pickpocket's pin of
`parked_bounce_unread`.

### Merged 2026-12-22
Census against `4bc375fe0`, played pool, 108,320 cells, 48 differ, on 6 cards (limited; Brawl
in brackets):

- Nasty End, cards drawn: 1.49 to 2.01 (1.17 to 1.57).
- Lithomantic Barrage, creatures removed: 0.334 to 0.596 (0.344 to 0.503); aimed at your own,
  0.393 to 0.661 (0.383 to 0.553); the "kept from a counter" INFO parts by 0.001 or less.
- Krydle of Baldur's Gate, the opponent's cards milled: new, 0.611 (0.578).
- Hold for Ransom and Dog Umbra, locks: new, 0.83 attacks and blocks kept, 2.33 turns, 6.39
  points (0.78, 2.27, 5.01). Hold for Ransom's removal figure on your side, 0.676 (0.468), is gone.
- Bonds of Faith: no figure on either side; the locks' word goes. Its boost stays unsized ("a
  conditional static: its condition unread").

No registry figure moves on the other seven cards. The lanes move on twelve of the thirteen
(all but Obscura Interceptor).

### BEFORE ANYTHING READS THIS NUMBER
- HIGH: an arm under a condition nobody reads happens 0.7 of the time (decision 80). Nasty End
  2.01 cards (a legendary creature is given up less often), Lithomantic Barrage 0.596 (a white
  or blue target).
- HIGH: Dog Umbra's lock (0.83) is read as always on an opponent's creature.
- HIGH: Hold for Ransom locks for as long as Pacifism; the {7} its controller may pay is parked.
- LOW: Dragon's Fire and Bring Low read without their riders; Obscura Interceptor's returned
  spell has no figure. (Tangled Skyline's Incubator does: 8.04 points, 6.37 on Brawl, quick
  pass.)
- LOW: the meter calls these covered and they read nothing: the +1/+1 counters of Jetmir's
  Fixer and Paragon of Modernity (at 0) and Stubborn Burrowfiend's pump (count unread); and
  Absolving Lammasu's suspect.
- NOTHING: Hold for Ransom's card drawn, and Bonds of Faith's boost and lock (which arm
  applies is unread).

## Merged (2026-12-22)

- The merge gate on `c8c5502ce` (on main `a70eb0dd8`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): events on 30 cards; removal_row on 11 cards; theirs on 32 cards; yours on 15 cards; label booleans on 12 cards; lanes on 26 cards; need pages (Commander board): 499 in order, 502 in values, 0 needs on one side only; need pages (Historic Brawl board): 338 in order, 340 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: events 30, gained 1, removal_row 11, theirs 32, yours 15
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 26; boost 6, death 18, draw 1, labels 12, leave 19, protection 1; loose or errored: 0
  - LINK VALUES: cards differing 20; draw 1, removal 19; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 47; bodies made (no token) 1 cards, 6 cells (gained a figure 1); boosts 3 cards, 6 cells (changed word 3, gained a figure 1); card draw 1 cards, 3 cells (moved 1); effect events 9 cards, 27 cells (lost a figure 9); life 2 cards, 6 cells (gained a figure 2); locks 4 cards, 24 cells (changed word 2, gained a figure 2); mill 2 cards, 6 cells (gained a figure 2); protection 1 cards, 6 cells (moved 1); removal 36 cards, 135 cells (changed word 9, gained a figure 11, lost a figure 1, moved 24); cards whose readout raised: base 6, head 6 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 26 ['+2 Mace', 'Absolving Lammasu', 'Allies at Last', 'Band Together', 'Bonds of Faith', 'Bring Low', 'Case of the Gateway Express', 'Common Goal', 'Dog Umbra', "Dragon's Fire", 'Friendly Rivalry', 'Graceful Takedown', 'Hold for Ransom', "Jetmir's Fixer", "Kamahl's Will", "Krydle of Baldur's Gate", 'Lithomantic Barrage', 'Moonlight Hunt', 'Nasty End', "Nissa's Judgment", 'Paragon of Modernity', 'Psychic Pickpocket', 'Stubborn Burrowfiend', 'Tangled Skyline', 'The Bears of Littjara']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 499; per-card values changed 502; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 338; per-card values changed 340; commanders' need lists differ False
  - source stamp: equal (e8122dd7fddd)
- CI's checks (run the way CI sees the machine): 9 suites done, 23981 tests passed (20503, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 66.4% (7,397), the land drop 0.3% (35), partly 29.2% (3,250), unread 4.1% (460), other 0.0% (0)
  - nonland, play-weighted: covered 69.5%, the land drop 1.8%, partly 25.4%, unread 3.3%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 70.0% (508), partly 25.3% (184), unread 3.3% (24), other 0.0% (0)
  - READ (nonland): 71.3% of play (7,432 of 11,142 cards)
  - PRICED (nonland): 59.2% of play (5,930 of 11,142 cards)
  - OWED (nonland): 2.8% of play (348 of 11,142 cards)
  - READ (lands): 87.0% of play (518 of 726 cards)
  - PRICED (lands): 83.2% of play (479 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 86.2% of play (5,159 of 6,832 cards)
  - limited: PRICED (nonland): 71.4% of play (4,066 of 6,832 cards)
  - limited: OWED (nonland): 5.0% of play (298 of 6,832 cards)
  - limited: READ (lands): 92.2% of play (312 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (291 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 4 cards changed class (0.04% of play weight); covered +3 (0.03%), -1 (0.01%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Both halves gated as one slice, alone on main, with three dropped words the learned groups found (Obosh's damage source, Goldnight Castigator's damage to itself, Void Winnower's blockers). Scored: N222 against N221 over the 55 precons and the 40 Brawl decks: one changed swap: Blood Rites' upgrade for Dusk Legion Zealot is Reckoner's Bargain and no longer Nasty End, whose "draw three instead" had been read as always true: right.
