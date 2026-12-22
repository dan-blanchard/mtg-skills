## Amendment, 2026-12-22: the long tail, first sweep: twenty small classes of line, each by a ruling and a row

### What the fix round moved

The census against the sweep before its fixes (every family, the played pool): no card gained or lost a
reading but the payments' mana (8 played cards, each a negative figure never added: Frenzied Goblin, Krydle, Speed,
Mendicant Core, Ulalek, Venomous Brutalizer, Ezuri, Chandra's Regulator), and one events figure moved (Aziza, Mage
Tower Captain's copy, 0.871 to 0.610). Words alone: a triggered ability a static holds (Bria, Cayth, Narset,
Order of Sacred Dusk, Propagator Drone, Sublime Archangel, Tyranid Prime, Wizard's Staff, Zarda); an attach onto a
player (Curse of Leeches, Maddening Hex, Radiant Grace); Hall of Tagsin's mana; Sylvan Awakening's protection.

### The rule for each class (decisions 159 to 170)

(1) another line of the card, or fit, carries the line: COUNTED ELSEWHERE, its carrier named. (2) a number of ours
reads the plain case. (3) it does something for you or against you that no number holds: LEARNED, in one of the six
groups, by whose side it works for (G476, G480). (4) none of these: it stays open and says why.

### The readings

| class | rule | what it reads now |
|---|---|---|
| mana that nets nothing: a Treasure for {2}, a land taught three colours (Spara's Adjudicators) | 2 | the mana number's own 0 (a zero answer); fixing is fit |
| an attach that gives no boost (an equip whose Equipment only has triggers) | 1 | N19, the attached card's other lines |
| forage, collect evidence (CR 701.61a, 701.59a) beside "whenever you forage" | 1 | N20, the line that waits on it |
| ward or indestructible on a card that is no creature (CR 702.21a, 702.12b) | 3 | `protected-stay`, limits, turns out |
| "cast as though it had flash if ..." on a noncreature | 3 | `flash` (decision 168), at the one condition value |
| your other abilities cost less (equip, exhaust, power-up) | 3 | the kind of the free equips, extra, turns out |
| abilities of a chosen name cost more | 3 | `abilities-taxed`, limits, turns out |
| the card untaps itself (CR 701.26b) | 3 | `Untap`, extra, events |
| the card taps itself by its own trigger | 3 | `SetTapState/Tap`, drawback, events |
| a card that is no creature enters tapped | 3 | drawback, one a card |
| your lands enter untapped | 3 | rules, turns out |
| reach alone for a turn (G482 (3)) | 3 | `turn-reach`, limits, the ability's uses |
| exalted, battle cry, evolve, prowess, fabricate handed out: each IS a triggered ability (CR 702.83a, 702.91a, 702.100a, 702.108a, 702.123a) | 3 | the kind "gives another card a triggered ability", extra, events |
| moves an Equipment or Aura of yours | 3 | `moves-equipment`, extra, the line's uses |
| detain (CR 701.35a) | 3 | `Detain`, limits, events |
| damage can't be prevented this turn (CR 615.12) | 3 | `AddRestriction/prevent`, limits, events |
| "that player" of combat damage your creature deals (CR 510.1b) | 3 | an opponent: the poison kind |
| the enchanted creature can't transform | 3 | limits, turns out |
| "you may pay {1}. If you do, <an effect the events family reads>" | 3 | what it buys, at the condition value; the mana asked, "payments' mana" (negative, never added) |
| a static that hands a triggered ability out for as long as it stays | 3 | `static:Continuous/GrantTrigger`, turns out |
| an Aura moved by its own ability to another creature, giving no boost (Bound by Moonsilver) | 3 | `moves-equipment`, extra |
| the opponents' spells taxed (Thalia, Guardian of Thraben; Paladin Class) | 3 | `opponents-taxed`, limits, the tax's mana |
| "goes back into your library when it leaves" | 3 | your own graveyard |

An attach is counted on its card's other lines (N19) only where every one of them is read; a land's tapped entry, a
mana token that stays (an Icy Manalith), a spell's one-shot grant to your permanents and an attach onto a player stay
open, each with a word.

Known drawbacks that fall from 1 to 0.7 under this slice (a condition on a one-a-card kind): Mystic Remora, Chorale of
the Void, Curious Obsession, Penregon Besieged; and fourteen indestructible or hexproof lands are now learned.

### BEFORE ANYTHING READS THIS NUMBER

HIGH: a payment inside an effect (mana, tapped creatures, energy) reads at the condition value (Aziza's tapped
creatures too, by the tree's "may"); Electrozoa taps itself on every upkeep, though its
two energy pay the first two; Ragost untaps at every end step at the condition value, and you will rarely gain life on
an opponent's turn; Bound by Moonsilver's move leaves its sacrifice unread; an equip in N19 charges no mana for its
uses; Wild Slash's rider reads on every cast, its ferocious condition left out of the tree's clause. LOW: a Treasure
made with idle mana is worth more than 0, it moves that mana to a later turn; a trigger without a counted rate reads
once a card (Weapons Vendor, Blacksmith's Talent). NOTHING, open with its word: a creature's tapped entry (its body's
to read), a land's (the mana number's), an ability's OWN cost cut (the ability itself is unread), flash on a creature
under a condition (the ambush number's), Ray of Frost's "tap it" (phase types the enchanted creature as the card),
Immerwolf's "can't transform" (phase types your Werewolves as the card).

## Merged (2026-12-22)

- The merge gate on `5227e8f75` (on main `e6ebecc18`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10981; boost 10981; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1059; boosts 497 cards, 1394 cells (changed status 5, changed word 375, gained a figure 255, lost a figure 2, moved 105); cost changes 40 cards, 0 cells (changed word 40); creature body 271 cards, 969 cells (changed status 178, changed word 30, gained a figure 149, moved 150); effect events 254 cards, 753 cells (changed word 21, gained a figure 163, moved 77); mana 5 cards, 0 cells (changed word 5); protection 5 cards, 27 cells (changed status 2, changed word 3, gained a figure 2, moved 2); second cast 4 cards, 30 cells (changed word 4, gained a figure 4); cards whose readout raised: base 6, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (85bb61af480c)
- CI's checks (run the way CI sees the machine): 9 suites done, 24203 tests passed (20725, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 68.6% (7,646), the land drop 0.3% (35), partly 27.2% (3,027), unread 3.9% (434), other 0.0% (0)
  - nonland, play-weighted: covered 71.3%, the land drop 1.8%, partly 23.7%, unread 3.2%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 71.9% (522), partly 23.6% (171), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 73.1% of play (7,681 of 11,142 cards)
  - PRICED (nonland): 60.1% of play (6,050 of 11,142 cards)
  - OWED (nonland): 2.6% of play (344 of 11,142 cards)
  - READ (lands): 87.6% of play (532 of 726 cards)
  - PRICED (lands): 83.2% of play (479 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 89.0% of play (5,375 of 6,832 cards)
  - limited: PRICED (nonland): 73.1% of play (4,187 of 6,832 cards)
  - limited: OWED (nonland): 4.8% of play (291 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (314 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (291 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 215 cards changed class (1.46% of play weight); covered +199 (1.40%), -3 (0.01%)
  - lands: 1 cards changed class (0.00% of play weight); covered +1 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Gated as one stack of seven slices (B6b, BB's back faces, B8c, the first sweep, the ways' counted inputs, bodies-2, the ledger): the figures above are the stack's. A separate check compared every figure of the played pool with the slice it came from: the stack is the sum of its slices. Read no longer, on purpose: Traitorous Blood (its pump lands on the stolen creature), Saurian Explorer and Svella, Ice Shaper (a permanent that taps for mana later is no filter).
