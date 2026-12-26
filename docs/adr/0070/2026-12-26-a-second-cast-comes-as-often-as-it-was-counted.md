# A second cast comes as often as it was counted (2026-12-26)

A card cast again from the graveyard or from exile is its own numbers once more, as a part of its own ("the quick pass:
second casts", decision 83). That stands. What changes is how often and when: until now on the turn after the first cast, or the
first the second cost allows, in every game that reaches it. That gave .7 to .8 of all copies whatever the second cast costs.

**The general share.** Of the copies cast from the hand on an own turn and not cast again yet, in the games that reach a turn, the
share cast again on it, by the kind of the second cast, its mana value and both turns (`data/second_casts.json`; how it was counted:
`docs/dev/methods/a-spell-cast-a-second-time.md`). For each first cast, over all turns:

| mana value | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| flashback | .64 | .79 | .62 | .65 | .58 | .46 | .46 | .27 | .31 | .20 |
| harmonize | | | | | .31 | .55 | .48 | .30 | .56 | |
| warp | | | .60 | .46 | .47 | .47 | .47 | .26 | | .17 |

Rebound .78. Paradigm's copy comes on every turn after (CR 702.192a): 1.55 casts, where one was read. Escape, jump-start, retrace and buyback
have too few logged cards for a row: they read flashback's at their cost with the word HIGH, for they ask for cards besides
mana. The share is limited's; on Brawl and Commander it is read on the board's own first casts and says `carried`.

**A card's own.** 109 cards have their own second casts by own turn beside their first ones (`casts_again` in `data/own_counts.json`),
read on limited's counted board as they stand: as many of them as the first casts read there are of the card's. Nothing takes the first
cast's chance off a second time. Under 3,000 copies only their number is the card's, on its kind's turns. The readout says "0.79 a copy, 0.53 cast again".

| second casts a seen copy | before | now, and in the logs |
|---|---|---|
| Tidings of War (4 mana) | .83 | .59 |
| Resentful Revelation (7) | .70 | .20 |
| Call the Mountain Chocobo (6) | .70 | .38 |
| Eviscerator's Insight (5) | .56 | .18 |
| Gysahl Greens (7) | .72 | .27 |
| Molten Note (8) | .51 | .20 |
| Channeled Dragonfire (7) | .64 | .25 |
| Sorceress's Schemes (5) | .45 | .22 |
| Laughing Mad (4) | .57 | .32 |
| Fire Nation Attacks (9) | .42 | .20 |

Resentful Revelation finds 1.23 cards with its first cast and .29 with its second, 1.52 a copy in all (2.23 before).

**A first cast is a copy that left the hand.** On the player's own turn the first casts are the listed ones, at most the copies
the hand lost that turn; before, a cast from the graveyard with another copy in hand was filed as a first cast, so that second
casts were counted low and `casts` of the 109 cards high (Pursue the Past .74 a copy, now .70).

**Which casts of a warp card stay.** A copy cast for its warp cost is exiled as the turn ends (CR 702.185a). Every cast before the printed mana was
there was taken for a warped one, and every one of them for a copy that comes back. The logs show both: which first casts are gone as the
turn ends (`casts_warped`: .67 of Knight Luminary's .86, on late turns too) and how many copies are cast from exile (.53). So its body stays
.72 times a copy, not .86, 7.7 points for 11.0. Checked on something the count did not use, the logs' lists of what stands at the end of each own turn: the
stays give .99 of what stands there over 26 warp creatures (1.33 before), as the 101 other creatures of the set do (.97).
Timeline Culler is cast for its warp cost from the graveyard too, so its casts cannot be told apart: it keeps the old rule.

**What moves.** On limited 114 cards, 106 in their second cast and eight in the body alone, and 29 warp creatures in their body; on Brawl and Commander 111, in their second
cast alone. No number the tuner reads: a second cast is in the coverage rows and the readout.

## BEFORE ANYTHING READS THIS NUMBER

- The general share is a kind's, and its cards lie a third apart either way: a card nobody counted may stand that far off. On Brawl and
  Commander nobody counted any.
- LOW: a copy milled or discarded and cast from there is in no figure (.03 to .22 casts a copy); of a card that may be warped from the graveyard only
  the second cast is read, not the third.
- HIGH: escape, jump-start, retrace and buyback by flashback's share (the three logged escape cards: .11, .38, .56); a warp card's lasting line
  that has no count of its own is read from every first cast on, the warped ones too.
- What a second cast asks besides mana is still not priced.
