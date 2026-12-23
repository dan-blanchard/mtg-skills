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
