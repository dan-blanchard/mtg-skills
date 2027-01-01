# What the logs say of the heaviest open rows, limited alone

- **A land that enters tapped unless you pay life loses its mana where the life is not paid** (the owner's decision 279,
  limited alone). On each own turn it is played on: the share of land drops whose mana has a use, less the share of such lands'
  plays that paid (`land_life.json`), never below 0; stated, for a player pays only where the mana has a use
  (`mana_impact._left_tapped`). Breeding Pool -.185, Watery Grave -.17, MH3's spell-and-land cards -.16; the life stays as it is
  counted (-.40, -.98). Brawl and Commander keep his decision 2 of 2026-12-16: the life whenever the mana has a use, no mana lost.
- **A trigger's discard as often as it was made** (`own_counts.discard_made`). "Draw a card. Then discard a card unless ..." on a
  trigger reads its line's own count, no longer the average chance: Shoreline Looter .650 of 111,010 uses, Muse Seeker .516, Oblivious
  Bookworm .543. Where the let-off asks what ELSE you have, the share let off is scaled to the average deck (`let_off`, G772): Looter's
  graveyard .77, Bookworm's face-down permanent .60, Splitskin Doll's small creature .90. Bookworm's "you may" is declined on .13 of
  its uses: turns with the regular draw alone discard on .01. Cards: .79 to .97, .43 to .67, 1.43 to 1.09, .75 to .70.
- **A return spell brings back as many cards as its casts did** (`returned` in `own_counts.json`, read by `own_counts.size_of_a_use`). Its
  player holds the spell until the cards are there, so the average graveyard is too poor. By the hand's own count over the turn: Rise
  from the Wreck 2.30 a cast (1.25 cards a copy), Urborg Repossession 1.61 with its kicker, Rogues' Gallery 2.46, Unseal the Necropolis
  1.83, Back for Seconds 1.17 (.66 a copy to the hand: bargained, one of the two goes to the battlefield). Mended by slice
  mend-returns-90 (ruling G812): a spell half's id is its card's, each cast counts up to the most its spell can bring and like turns are
  no longer taken off, and the general delivered share (.95) is not taken of a count over all casts. A little HIGH: what else came back
  on a cast under the most stays in (at most about a plain kill spell's turn, .03 a cast). Counted and not read: Decoy Ploy and Gravedig
  (modes), Consumed by Greed (a gift), Dig Up the Body (a copied cast).
- **A life total above its start, on the card's own turns** (`life_above`, read by `own_counts.met`). Elenda, Saint of Dusk has lifelink:
  above 20 on .31 of the turns that begin with her out and .38 of those that end so, by ten or more on .05 and .09, where the average deck
  is above 20 on .05 to .09. Her +1/+1 and menace go from .17 to .68 points, her +5/+5 (unread until now) stands at .34. The word that the share is LOW goes where the card's own turns are counted.
- **Modes taken one after another share the uses** (`modes` in `own_counts.json`, laid on by `own_counts.on`). "Choose one that hasn't been
  chosen": each mode stood at nearly every use. Silent Hallcreeper's 1.32 hits took the card on .42, the two counters on .30, the copy
  on the rest (.60 of the first hits drew, .31 of the second): .87 to .52 cards, 1.74 to .75 counters, .92 to .37 copies.
  Each stands whole beside the others in the card's total (`own_counts.modes_are_counted`): `taken_together.taken` lays the later modes on
  the hits the first one left, which a counted share holds already.
- **A payment the log does not list, seen by its damage** (`energy_uses.json`). An "if you do" trigger is logged paid or not, so Thriving
  Skyclaw's payments were carried from another card's rate, .19 a cast copy. Its first attacks alone and unblocked deal 3 on .16 and 4
  on .57, a plain 3-power flyer's 3 on .83: paid on .81 of them, .43 a cast copy. .15 to .32 counters. Ruling G539 yields to the count for
  this card; Hexgold Slith's first strike shows in no number of the log, and its row stays.

### BEFORE ANYTHING READS THESE NUMBERS

1. A land's lost mana is stated in one part: life is paid only where the mana has a use. Plays that paid for nothing would make it larger.
2. The counted returns read a little HIGH, by at most what else comes back on a plain kill spell's turn.
3. Thriving Skyclaw's payments are seen on first attacks made alone and unblocked, and laid on all its first attacks. Brawl and Commander
   read the same curve over their own casts, so its counters doubled there too (.14 to .29, .15 to .31): carried from limited.
4. The share of Silent Hallcreeper's second hit that took the copy is stated, from the first hit's rate of going on.
5. The wholes Elenda's shares are laid on (1.97 and 4.88 points while each holds) are the boosts' own, not counted here.
