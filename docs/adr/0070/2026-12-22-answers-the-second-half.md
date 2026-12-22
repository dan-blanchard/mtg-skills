# Answers, the second half (batch B7b)

### Merged 2026-12-22

Census over 11,868 played cards, against the first half: the mana family alone, 37 cards
(36 on limited). 15 gain a figure on limited, Brawl and Commander (Sami's Curiosity,
Scrounge for Eternity, Lithobraking, Seedship Impact, Divert Disaster, Orbital Plunge,
Biotech Specialist, Biomechan Engineer, Dauntless Scrapbot and others); none is lost;
the rest change their word only.

The second half of batch B7 (`answers of a kind`): the mana family alone. Three kinds of
reading.

- **Zero answers.** A mana use that makes no more than it asks reads 0 with the word "no
  net mana" (a zero is the number's own answer, never "this line has no value"): a land
  that gains a mana ability, asked before the symmetric word (Spara's Adjudicators and
  its four sisters); a one-shot artifact's "{1}: add one" (Omni-Cheese Pizza) or "{2}:
  add two" (Terrarion); a Treasure that costs as much as it gives or more (Halo Scarab,
  Stark Industries Executive, Forsworn Paladin). A doubling of everyone's lands (Heartbeat
  of Spring, Mana Flare) keeps the symmetric word.
- **True words.** A counted amount that reads nothing (Sacrifice, Scapeshift, Point the
  Way, Hew the Entwood) and a mana token beside another outcome of a use that asks more
  than it makes (Spiked Pit Trap) each say so. No number moves.
- **A cost shared with another effect** (the coordinator's ruling G469): a token made by
  an ability that does something else too, asking as much as the token gives or more, is
  unsized with that word, not a zero (Reckless Lackey, Dungeoneer's Pack, Instrument of
  the Bards). A token a spell makes is never netted against the spell's own cost.
- **A Lander token** (CR 111.10u), row B7.3, QUICK PASS: a land put used on your next
  turn after the token is made (the land's measured use share by turn, from the turn after
  that), less the 2 mana its use asks at the forced share, never below 0. The row asks the
  quick pass's gate: Sunstar Expansionist's condition is about the opponent's board
  (G291.2), so it reads nothing with its word. A repeating maker reads at its event's
  rate. A spell's own cost is never charged against the Lander it makes (Sami's
  Curiosity 0.056 on limited, 0.032 on Brawl). Galactic Wayfarer 0.053 on limited (by hand 0.054),
  0.018 on Brawl (0.019); Rampant Growth reads 0.744.

Not in this slice: "whenever ..., untap this" (class 55). Its uses belong to the families
of the card's own {T} (life, cards, mana), and the work order's modules were the mana
family's alone.

### BEFORE ANYTHING READS THIS NUMBER

- LOW: a turn with 2 spare mana may use a Lander the turn it is made; the reading waits.
- HIGH: the Lander's land is thinned by nothing but the land's own stay.
- LOW, and by a lot (the figure is a floor, not an estimate): the Lander pays the average
  price of 2 mana on one fixed turn (a tapped land's forced share, measured for another
  kind of mana), so it reads 0 made on turn 4 or later and nearly all of a figure is
  turn-3 casts (0.053 where Farhaven Elf, the land at once and free, reads 0.917; used the
  turn it is made, about 0.149 by hand). When Landers are used is not measured.
- LOW: a Treasure for {2} or more is declined at that average price on every turn, though
  a turn with 2 spare mana can bank one (Halo Scarab, Stark Industries Executive, Forsworn
  Paladin, Magma Opus, Creative Outburst, Elemental Masterpiece, Fountainport, Hall of
  Tagsin, Heap Gate and others read 0 with "no net mana").
- HIGH: the made-mana figure beside it (information) still takes the Lander's use on the
  turn the token is made.
- A sacrifice of the token at a set time (Kav Landseeker) is not read apart: the use on
  the next turn is inside it.
- Nothing: a symmetric Lander (Edge Rover), a counted amount, a token beside another
  outcome, and Brawl's and Commander's own use share (limited's, carried).

## Merged (2026-12-22)

- The merge gate on `e7f7e0923` (on main `8c9cbc4ef`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 13879; boost 10935, mana 3445; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1268; arrivals 23 cards, 117 cells (changed word 1, gained a figure 17, lost a figure 22); boosts 666 cards, 1958 cells (changed status 46, changed word 308, gained a figure 199, lost a figure 5, moved 383); creature body 499 cards, 1497 cells (changed status 482, changed word 1, gained a figure 1, moved 498); graveyard 12 cards, 72 cells (gained a figure 12, lost a figure 12); life 1 cards, 6 cells (gained a figure 1, lost a figure 1); mana 88 cards, 54 cells (changed word 88, gained a figure 18); protection 16 cards, 114 cells (changed status 10, moved 16); second cast 3 cards, 15 cells (changed word 1, gained a figure 2, moved 1); cards whose readout raised: base 4, head 6 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (3411f8bd2a7e)
- CI's checks (run the way CI sees the machine): 9 suites done, 23963 tests passed (20485, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 66.4% (7,395), the land drop 0.3% (35), partly 29.2% (3,252), unread 4.1% (460), other 0.0% (0)
  - nonland, play-weighted: covered 69.5%, the land drop 1.8%, partly 25.4%, unread 3.3%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 70.0% (508), partly 25.3% (184), unread 3.3% (24), other 0.0% (0)
  - nonland: 123 cards changed class (0.49% of play weight); covered +118 (0.46%), -3 (0.03%)
  - lands: 2 cards changed class (0.03% of play weight); covered +2 (0.03%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Gated as one stack of six slices (B7's second half, B8's two parts, B5b, the misread links, read and priced): the figures above are the stack's. A separate check compared every figure of the played pool with the slice it came from: the stack is the sum of its slices. Read no longer, each on purpose but the last: Diamond Weapon and Fog Bank (damage prevented to the card itself: batch B9), Obosh and Goldnight Castigator (the parser drops whose damage: batch P), Attentive Skywarden, Toby, Beastie Befriender; Aquatic Alchemist by a missing rate, mended in the next stack.
