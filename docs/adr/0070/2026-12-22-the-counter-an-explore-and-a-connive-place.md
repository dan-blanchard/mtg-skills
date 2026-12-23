# The counter an explore and a connive place

Amendment to ADR-0070, 2026-12-22.

Slice `read-tenth-C`. An explore puts a +1/+1 counter on its creature where the card it
reveals is no land (CR 701.44a), a connive where the card discarded is no land (CR 701.50a).
Only the draws family read the two keyword actions, and its link answered for the whole
effect, so the meter called the line read while its counter had no figure and no word (nine
reports of the read-through's tenth). A Map (CR 111.10s: its target creature explores) was
the same.

1. **The link** (`boosts.BY_A_CARD`, `boosts._by_a_card_link`): a placed counter's link whose
   verb is the keyword action. Who: a connive's own object; an explore's, which phase types
   with no object, by the step before it (`TargetOnly`, or the creature a step put onto the
   battlefield), else the card itself. "Explores, then it explores again" is one link of
   two. A replacement that hands the explore on ("instead you scry 1, then that creature
   explores") adds no counter (`HANDED_ON`). One in a granted ability keeps the family's word.
2. **The number** (`boost_impact._by_a_card`, row KC.1, QUICK PASS): the same counter placed
   outright, on the share of cards that are no land: an explore's `1 - Board.hand_land_share`
   (0.575, the share a look at the library reads: stated, every board); a connive's the
   counted share of its discards (0.617: `data/connive.json`; see "The connive's share"
   below). Of two cards the chance of each number of counters, in the one walk of the body. On the card's own
   body a repeating counter keeps the uses that place none (the card was a land) in the same walk.
3. **A Map** (`data/rule_tokens.json`): a Mutagen's reading (row B4.4: a turn later, at the
   share cracked) times the explore's share; a Map another player makes is left out.
4. **The meter**: `Explore/counter` and `Connive/counter` are effects of their own in
   `data/effect_events.json`'s `answers` (`answers.COUNTER_HALF`), answered by the boost
   family's link alone: a line whose counter has no link is SILENT, and open.

### The connive's share

0.616713653 (ruling G636, written from the independent re-derivation's saved output). PER:
the one card discarded on the user's own turns that log exactly one connive, whatever else
was cast, every delivery but connive X. POPULATION: SNC, MH3 and MSH (limited), 650,925
discards, each set the same weight: 0.641, 0.654 and 0.556 (pooled 0.626). STATUS: measured
on limited; carried on Brawl and Commander, and carried to connive N and to a connive on the
opponent's turn. IT ERRS LOW for an enters trigger (0.632), and
HIGH for an attack trigger (a hair, 0.610), for an activated or other trigger (0.541) and
for own turns 8 on (0.509); own turns 1 to 4 read 0.701.

A connive with no other card in hand still discards: its controller draws, then discards a
card (CR 701.50a), so the card drawn is the one discarded.

The reading now, on two cards (points of win chance / counters placed, a copy seen):
Merfolk Branchwalker 2.057 / 0.476 on limited and 1.764 / 0.411 on Brawl (the same counter
placed outright reads 3.578 and 3.067); Miner's Guidewing, whose explore waits for its death,
0.423 / 0.200 and 0.321 / 0.146 (outright 0.736 and 0.559).

On the played pool, against the tenth stack's head, the boost family moves 51 cards on each of
the three boards, all explore, connive or Map cards: 40 gain or raise points, 11 a word or a
status only. One card that already read points moves up (Doctor Doom, King of Latveria: 0.47
to 3.30 on limited, its connive at each of your combats).
Three lines open on the meter (family "silent": Leader, Super-Genius, Twists and Turns,
Topography Tracker). Two removal rows change their words and not their figures, on all three boards: Fanatical
Offering's and Legion Vanguard's "paid for" now names the boosts beside the draw.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a trigger that asks an equipped creature (Swordsman, Sharp Scoundrel: 1.35 points on
  limited): the tree types it (`EquippedBy` on the watched creature), the link does not carry
  it, so no Equipment is asked.
- HIGH: a connive late in a game (over own turns 1 to 4 the discard is a nonland card 0.701 of
  the time, from turn 8 on 0.509: one share is read; "The connive's share" says the other
  directions); a second explore after the first left a
  nonland card on top (you may bin it).
- LOW: a body one counter moves across no band reads 0 (the band step every counter has); a
  use the family counts once.
- NOTHING still: connive N by a count nobody reads (Spymaster's Vault), an explore for each X
  paid as the card enters (Jadelight Spelunker), a creature that crewed or convoked, a granted
  one (Glowcap Lantern, Security Bypass), what a replacement adds (Topography Tracker's second
  explore), an explore's LAND with no `DrawDeck`.
- HIGH: an explore on a crafted back (Lodestone Needle // Guidestone Compass, 1.18 points on limited): read as one use as the front arrives; the craft, its mana and its material are not asked (as
  the family reads any held-back counter of a back face).
- LOW: 'this or another creature enters' reads the board's entering creatures and not the card's own entering (Captain Kathryn Janeway, 1.09);
  'each of X target creatures' reads one (Change of Plans, 0.94). EITHER: a trigger with no rate is one use at the card's arrival (Astrid Peth waits for a Clue or Food sacrificed: the same 2.06 as
  Merfolk Branchwalker).
- The tuner reads none of it: the boost family is the registry's and the readout's.

## Merged (2026-12-23)

- The merge gate on `046a117cfc8178ab78b87e34a323fadd2f83e3ef` (on main `1445cfdde`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 4 cards; events on 8 cards; removal_row on 6 cards; theirs on 10 cards; yours on 42 cards; need pages (Commander board): 0 in order, 0 in values, 638 needs on one side only; need pages (Historic Brawl board): 0 in order, 0 in values, 380 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 4, events 8, gained 547, mana 1, removal_row 6, theirs 10, yours 42
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 8117; boost 99, death 30, draw 8103, leave 29; loose or errored: 0
  - LINK VALUES: cards differing 597; draw 553, mana 1, removal 45; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 896; arrivals 7 cards, 15 cells (changed word 4, moved 3); boosts 106 cards, 492 cells (changed word 23, gained a figure 79, lost a figure 4, moved 2); card draw 565 cards, 1647 cells (changed status 311, changed word 176, gained a figure 11, lost a figure 158, moved 383); creature body 22 cards, 66 cells (moved 22); creature tokens' bodies 4 cards, 12 cells (lost a figure 4); effect events 5 cards, 15 cells (lost a figure 5); life 99 cards, 383 cells (gained a figure 73, lost a figure 31, moved 25); mana 4 cards, 21 cells (changed word 1, lost a figure 3, moved 1); mill 75 cards, 201 cells (changed word 8, gained a figure 67); protection 2 cards, 27 cells (moved 2); removal 48 cards, 199 cells (changed word 10, lost a figure 38, moved 8); second cast 10 cards, 33 cells (gained a figure 5, lost a figure 2, moved 4); taps 1 cards, 6 cells (moved 1); tokens 4 cards, 12 cells (lost a figure 4); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 638; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 380; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - source stamp: equal (4e88d6fde47b)
- CI's checks (run the way CI sees the machine): 9 suites done, 25726 tests passed (22248, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 69.3% (7,724), the land drop 0.4% (41), partly 26.7% (2,975), unread 3.6% (402), other 0.0% (0)
  - READ (nonland): 73.2% of play (7,765 of 11,142 cards)
  - PRICED (nonland): 59.1% of play (6,013 of 11,142 cards)
  - OWED (nonland): 0.2% of play (42 of 11,142 cards)
  - READ (lands): 87.0% of play (515 of 726 cards)
  - PRICED (lands): 81.2% of play (454 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.6% of play (5,524 of 6,832 cards)
  - limited: PRICED (nonland): 75.9% of play (4,295 of 6,832 cards)
  - limited: OWED (nonland): 0.2% of play (14 of 6,832 cards)
  - limited: READ (lands): 89.7% of play (308 of 394 cards)
  - limited: PRICED (lands): 84.1% of play (283 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 77 cards changed class (0.46% of play weight); covered +0 (0.00%), -77 (0.46%)
  - lands: 2 cards changed class (0.03% of play weight); covered +0 (0.00%), -2 (0.03%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Merged with five other slices of the eleventh stack, scored once: no deck's swaps change. Limited's meter goes from 92.7% to 91.6% of play read, since a line known to be misread no longer counts (decision 218).
