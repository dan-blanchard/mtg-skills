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
  player holds the spell until the cards are there, so the average graveyard is too poor. By the hand's own count over the turn, 24
  of the 28 heaviest: Rise from the Wreck 2.24 a cast (.76 to 1.16 cards a copy), Urborg Repossession 1.52 with its kicker (.73 to .92),
  Rogues' Gallery 2.35, Unseal the Necropolis 1.79, Back for Seconds .90 (.91 to .48: bargained, one of the two goes to the
  battlefield). LOW by a twentieth: the general delivered share is still taken of it. Counted and not read: Decoy Ploy 1.62 and Gravedig
  .70 (modes), Consumed by Greed .37 (a gift), Dig Up the Body 1.62 (a copied cast).
- **A life total above its start, on the card's own turns** (`life_above`, read by `own_counts.met`). Elenda, Saint of Dusk has lifelink:
  above 20 on .31 of the turns that begin with her out and .38 of those that end so, by ten or more on .05 and .09, where the average deck
  is above 20 on .05 to .09. Her +1/+1 and menace go from .17 to .68 points, her +5/+5 (unread until now) stands at .34.
