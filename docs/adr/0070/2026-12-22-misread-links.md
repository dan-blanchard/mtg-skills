# Cards the link code read wrongly though the tree was right

### Merged 2026-12-22

Census of all 37,036 cards against `4bc375fe0`, the same on all three boards: arrivals 22
cards, graveyard moves 12, life 1, boosts 5 (words only); removal, tokens and mana
nothing. The lanes' signals: no card differs.

- A card that returns itself transformed arrives as its BACK face (CR 712.11a): creature or
  not is that face's. A back face that is a land alone is no put of the enter family (the
  Ojer gods and Aclazotz). Five cards lose the arrival and Journey to Eternity loses its own
  return's link; no family reads those returns now, and the meter says so
  (`not read: effect:ChangeZone`), where the lines counted as covered before.
- A card its own rider makes a creature with a size as it arrives ("It's a 1/1 Spirit
  creature") is filed as a creature arrival (`EnterLink.animated`); the count stays the
  noncreature supply's.
- "That creature's controller" after a card was exiled from a graveyard is still the
  creature's: a card outside the battlefield and the stack has no controller (CR 109.4).
- "Creature defending player controls" on your own attacker's trigger is an opponent's
  (CR 508.5). A spell (Yare) may be cast while you defend and keeps the old reading.
- "Exile this card from your graveyard" moves a card out of YOUR graveyard (CR 400.3).

Not mended, on purpose: counters on a token the same ability makes are the token count's
(`boosts.TOKEN_COUNTERS`), a ruling and no misread.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: an arrival by rider keeps the noncreature supply's quick reading (reads high).
- LOW: a rider under a condition the tree keeps (Dance of the Manse) stays a noncreature
  arrival, and so does one with a type and no size ("if it's a Vehicle, it becomes an artifact
  creature": Tune Up, the tree keeps no condition).
- NOTHING: a returned card's size and worth; a card that returns as an Aura by its own rider
  (Old-Growth Troll) is still read as a creature.
- WRONG as facts, unsized with a word: a return of "it" transformed that does not name the card
  itself is read by the front face (Biolume Egg and Loyal Cathar come back as creatures, read
  noncreature; Ral, Monsoon Mage a planeswalker, read creature; Golden Guardian a land, read
  creature; Conqueror's Galleon a land, still a link). Jecht, Esper Origins are read right.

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
