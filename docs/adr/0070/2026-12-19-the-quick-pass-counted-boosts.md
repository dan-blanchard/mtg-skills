## Amendment, 2026-12-19: the quick pass: counted boosts

A counted boost of a lasting kind (a static on itself, an anthem, an Aura's or Equipment's static,
counters placed or entered with) reads the count the board carries (your creatures by their spread,
lands, a basic land type, devotion, colours, your greatest power) level by level, marked `quick pass`
(row Q6.1), counted apart. Slice quick-pass-6a (batch Q6a); not scored: no lane, need page or tuner
decision reads these numbers (nothing on the tuner's path imports `boost_impact`; the lanes never
read `BoostLink`).

### The owner's decisions it builds

81 (built on), 29, 30 and 32 (the boost readings each level is read through), 77 (a count over the
average board reads LOW for a deck built around it), 13 (no borrowed figure kept as stated), 88 (the
odd offers), G313.1 and G313.2 (no played card's boosts total falls); the coordinator's ruling G339:
each of the order's four offers taken as its (a): a growing count is read level by level as held the
whole stay; a counted boost under a condition is unsized; an X amount is unsized; a count of one
creature type is unsized.

### The facts and the formula

Two new `BoostLink` fields, read only by `boost_impact`: `counts` (what is counted: `creatures`,
`creatures:others`, `lands`, `basic:<T>`, `devotion`, `colours`, `power:yours`; an opponent's counts
`theirs:*`, `their_hand`, `power:all`; `tribe`; `""` for the unread kind) and `count_per` (the change
per one counted thing: a counter's own, CR 122.1a, else 1 for a stat the count raises). The shared
read `mana._counts` gains a keyword parameter `others` (`creatures:others` where the filter holds
`Another`); its default keeps every caller's answer.

`value(L) = sum over k >= 1 of pi(k) * V(k)`, `V(k)` the family's own reading of the link with its
amount fixed at k (`_at_level`), `pi(k)` the weighted share of the turns it is read on at which the
count is k (`_count_weights`, `_levels_on`, `count_levels`): an Aura and an "enters with" placement
by `arrival_rows`, a placement by its use profile, else `turn_weights`. `creatures` reads
`Board.spread("yours", u, out=True)`, `creatures:others` the same with k = N - 1, every other key
`mana_impact.count_on` split between its floor and floor + 1. The part's points, events (counters
placed, information), asked mana and life are each the pi-weighted sum; inputs: the levels' own, plus
`COUNT_LEVELS` (stated) and, for a key with no spread, `COUNT_AT_MEAN` (stated). Rules (looked up in
the repo's rules file): 613.4c (layer 7c: effects and counters that modify power and/or toughness are
applied), 122.1a (a +X/+Y counter adds X to power and Y to toughness), 614.1c ("enters with" is a
replacement effect), 704.5m (an Aura that is not attached is put into its owner's graveyard).

Unsized, 0 with a word: `COUNT_THEIRS`, `COUNT_TYPE` (`tribe`), `COUNT_CONDITION` (a counted link
under a condition); `counts == ""` keeps `COUNTED_WORD`; every level reading 0 takes the likeliest
level's word (`UNREAD_BODY`, `REACH`, `SPENT`). The registry is unchanged (the boost family's status
is the part's; row Q6.1 of `data/quick_pass.json`, its direction "low" (fix round 1), table digest
`93d3351d19319a6a8b5d108f04aa6d4e31a06f5893178a2c1fe01b556dc5ffd9`).

### The census and the hand cards

Census on the played pool (`slice-kit census`, base `9282fb917`): the boosts family alone, on each
board 30 cells differ, 18 cards, 12 gained, 0 lost, 1 status change, 22 word changes; no other
family; 0 cells differ outside boosts. Coverage, PREDICTED (the gate confirms): nonland covered 5724
(59.030%) -> 5731 (59.059%), +7 cards, +0.029 points; lands +0. Gained: Blackblade Reforged,
Blanchwood Armor, Horn of Valhalla, Crystalline Armor, Hope Against Hope, Crown of Gondor, Will of
the Sultai. Hand values (limited / Brawl / Commander, equal to the code to 6 places): Blackblade
Reforged 5.786994 / 3.912531 / 6.996438; Leonardo, Big Brother 3.249477 / 2.504897 / 2.578543;
Blanchwood Armor 3.845161 / 2.122070 / 2.637562. Thirteen mutations each fail a test, and four more after fix round 1.

### BEFORE ANYTHING READS THIS NUMBER

1. QUICK PASS: worse than stated, counted on its own line.
2. Each level is read as held the whole stay, so the turn a count is high is not paired with that
   turn's rent: LOW by 9% to 22% against the exact per-turn sum (Leonardo 9% to 17%, Zell Dincht
   17% to 22%).
3. The average board's count: LOW for a deck built around the count (decision 77).
4. A mean count with no spread is split between two levels (stated).
5. A mode of a modal spell is read as chosen (Will of the Sultai: HIGH, G314.7).
6. The one-turn, own-feed, supply, type and X kinds are unread (below).
7. A creature's count of your creatures is read from the spread given ANY creature out, not given
   this one: LOW (a size-biased reading of the same spread; Leonardo, Big Brother low by up to x1.54,
   x1.26 to x1.54 on the boards read).
8. An Aura's count is read at its cast turn and held its stay, though its static applies at every
   moment (CR 611.3a: a static ability's effect isn't "locked in"; it applies at any given moment to
   whatever its text indicates): LOW where the count grows (Blanchwood Armor 6% to 9%, Hope Against
   Hope 4% to 12%).
9. A card whose own text moves its count (Zell Dincht's extra land, Horn of Valhalla's Soldiers)
   reads the average board's count: LOW.
10. Sardian Cliffstomper stays at 0 because its condition is a count of a land subtype, a kind
    G313 keeps OUT (the deck's other cards), not by offer 2 alone.
11. The count's own source is among the inputs: the spread is rough on Brawl and Commander, the
    lands are fit, and the 0.6 share of a basic type is stated.

### Left out

One-turn counted boosts by an ability, an attack or an enter or cast trigger (`COUNTED_WORD` stays in
`ability_boost_impact`); counts a card feeds itself and doublings; your artifacts / enchantments and
creature cards in your graveyard; a count of one creature type (`COUNT_TYPE`); an X amount. Each cut
kind's weight, from the review's census (play weight of nonland cards): one-turn counted links keyed
to a board count, 9 cards 0.232% (all one-turn counted links, 121 cards 0.706%); the one-creature-type
count, 3 cards 0.024%; Sardian Cliffstomper alone 0.002%; lasting links with no key (a card's own
feed, supplies, X), 239 cards 1.38%. The word for a 0/0 static on itself is "a static on itself",
not `UNREAD_BODY` (Flourishing Bloom-Kin 0.0046%, Molten Man 0.0045%: the body family's question).

### Fix round 1 (G345)

Tests: a real-card test for each of the four mutations of the review that survived (the one-turn
guard: Craterhoof Behemoth; the condition guard: Sardian Cliffstomper; the type guard: Voja, Jaws of
the Conclave; plain creatures read level by level: Horn of Valhalla, 1% two-sided around the review's
hand values 3.623166 / 2.203842 / 4.235064, the mean's reading 6.5% low outside it); each now fails a
named test. Row Q6.1's direction is "low" (digest above). No figure of any card moved: the census
against `8fa85f1ae` is empty (0 of 102927 cells).

## Merged (2026-12-19)

- The merge gate on `d6c64296cafa0e3a6401bb65ba0a45da55d4a681` (on main `efcce05de`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10917; boost 10917, protection 2; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 803; boosts 225 cards, 579 cells (changed status 5, changed word 128, gained a figure 120, lost a figure 24, moved 9); cost changes 255 cards, 183 cells (changed word 255, gained a figure 61); locks 187 cards, 690 cells (changed word 96, gained a figure 91); mana 67 cards, 201 cells (changed status 5, changed word 67, gained a figure 62, moved 5); protection 2 cards, 16 cells (changed word 1, gained a figure 1, lost a figure 1); removal 72 cards, 186 cells (changed status 2, changed word 7, gained a figure 70, lost a figure 1, moved 2); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (af5c859aef2a)
- CI's checks (run the way CI sees the machine): 9 suites done, 23096 tests passed (19618, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 58.0% (6,461), the land drop 0.3% (33), partly 36.1% (4,020), unread 5.6% (628), other 0.0% (0)
  - nonland, play-weighted: covered 63.5%, the land drop 1.8%, partly 30.1%, unread 4.6%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 133 cards changed class (1.58% of play weight); covered +109 (1.24%), -1 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Merged as one of five batches stacked on main efcce05de (own-cost cuts, one-shot mana and sweeps, prowess and the counter verbs, the locks family, counted boosts), reviewed as a stack (review-stack3: VERIFIED after one test fix), gated once on d6c64296c: nothing the tuner reads moved, so no scoring run.
