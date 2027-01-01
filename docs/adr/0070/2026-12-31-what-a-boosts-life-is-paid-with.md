# What a boost's life is paid with, and which way the sheet's stated figures err

What two reviewers of the joined line of open-top-2 found, limited alone. Every figure is a seen copy's; the ranges in
`tests/mtg-utils/test_links_open_top_2_mended.py` stand round sums by hand.

- **A price is held under its points only where points are all it buys** (`prices._gains_life`). Civil Servant taps another
  creature for +1/+0 and lifelink; the tapped creature's block, .42 points, was cut to the .05 points beside the .77 life.
- **Energy paid at the beginning of combat is paid for that combat.** Where a card's own creature is what gains the lifelink, its
  uses are attacks (`ability_boost_impact._bought_as_it_attacks`), not the average creature's .42 a turn; a payment of the turn the
  card comes, when it cannot attack (CR 302.6), stands for the next combat on the share of copies still out. Voltstorm Angel 1.13
  life. OPEN: by its own energy curve .27 of .69 payments a cast copy are made on that turn. Read as attacks they give 1.42, left
  out .77; no log says what they were kept for.
- **Two who gain it add up, two options of one choice do not.** "This creature and up to one other target creature both gain
  your choice of ..." reads each recipient of the picked branch (Ballroom Brawlers 2.65); two targets of one instruction gain it
  on as many as attack (Tale of Tinúviel .47). Of a choice of keywords the better option alone is read at every use, and a haste
  left out is named in the figure's word (Butcher of the Horde 2.21 life, or its attacks, .97). `BoostLink.either` names the branch of
  every keyword a choice gives; it was empty for all but the first reader of it.
- **A choice says so.** Life that is one option of a choice is "one of N options ...: at most" (decision 125, ruling G808), and the
  row of another option prints that option's own number: Ezrim's vigilance .11 points, no longer the lifelink's 2.04 life. A
  lifelink's row is in life points, not in points of win chance.

## Words that say which way a figure errs

No figure moves by these. Each is found by what the link does (`errs._read_by_the_average`), never by a card's name.

| what is read | word | measured against |
|---|---|---|
| a mana ability handed to a kind, on the card alone | stated, LOW | Great Divide Guide .90 read, 1.4 spent beyond the lands |
| one mana more at the tap of a token the card makes | HIGH | Roxanne .90 read, .61 spent |
| a permanent made a creature at each combat | HIGH | Synthesizer Labship 3.5 read, 1.6 to 2.4 by hand |
| a spell that takes all attackers, at the average attack | LOW | Settle the Wreckage .80 read, 1.1 to 1.2; Aetherize .50, .85 |
| a copy of what another line exiled, where it may exile nothing | HIGH | Mardu Siegebreaker, not counted |

Beside them: a count that comes with nothing to aim at too is said at the share that is read of it (Labship: .62 of 2.53, not .94);
half of the cards another line exiles are said to be taken as played (Tinybones); and a payment of life on its line is the share of
it that the card's figure counts (Call of the Ring -4.28, where the line printed -6.18).

## BEFORE ANYTHING READS THESE NUMBERS

Of limited's 7,226 cards six move (`impact/mend-next-90/moved.tsv`): Civil Servant in `prices`, Voltstorm Angel, Ballroom
Brawlers, Butcher of the Horde and Tale of Tinúviel in `boosts`, Iridescent Tiger in `mana` (the amendment of what a card's own
lines bring each other). Brawl and Commander were not compared. No signal, lane or preset moves.

Stated: that a payment of the turn a creature comes is kept for its next combat (either); that the better option of a choice is
picked at every use (HIGH); that the average creature stands for the second one Ballroom Brawlers' player picks (LOW).
