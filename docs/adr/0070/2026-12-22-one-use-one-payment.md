# Amendment: one use, one payment (slice paid-uses)

### Merged 2026-12-22

What an ability gives up of yours was counted as often as the ability COULD be used, what it buys as often
as it IS used: Vanguard of the Rose gave up 0.863 creatures a seen copy for a save made 0.084 times, Braids,
Arisen Nightmare 2.27 permanents for cards drawn 0.84 times (rulings G456 (c), G489, G503 (1)).

THE RULE. A payment (a cost, CR 118.1, 601.2h, 602.2b; or the action an "if you do" waits on, CR 118.12) is
made once a use: it reads the smaller of its own reading and the most uses any family's number counts of what
its ability buys. The most, never the sum: an ability that buys two things pays once; but a use buys ONE of a
choice's options, so the options' uses add (Cankerbloom), never past its own reading. Where nothing it buys
has a number, or one of those numbers hands over no uses, it keeps its own rate and the figure says so.

A PRICE OF N CREATURES IS N CREATURES (ruling G526): each use gives up `DeathLink.sacrifices` of them, so the
figure is the uses (still held to the creatures you have) times that number: Akul the Unrepentant 0.658 uses,
1.97 creatures. A payment that carries an `amount` already read it.

- `links/paid.py`: `is_payment`, `bought`, `price`, `counted`. `families.Family.used` is where a family says how often
  its number uses a link (removal: held for its target; a one-turn boost by an ability: `boost_impact.Part.uses`;
  a save: the answers it stops); a family with `turns` and no `used` gives their sum.
- The readout's own side of the removal family is now read in three parts: `yours` (a loss that is no price),
  `yours: paid` (with what it was paid for; the card itself too) and `yours, if aimed at your own`. A card that
  could leave by its price and by another way leaves once: `yours` is the rest of the two together. A price of ANOTHER
  permanent is a loss of its own: a sweep beside it keeps its figure (Ichor Explosion, Bloodfire Infusion; Elesh Norn's
  other face), HIGH by the one creature that is already gone.
- A card discarded under an "if you do" (`cards of yours given up`) reads the same rule.

WHO READS IT. The value readout alone. The tuner's three readers of your own side (`need_reads.death_impact`,
the sacrifice pages' `issues._sacrifices_made`, `issues._own_deaths_made`) call `impact.impact` without
`counted` and keep the ability's own rate: they serve a deck that WANTS the permanent gone, so the death is one
more thing the ability buys. No reading of theirs moves on any played card, on three boards.

CENSUS (`slice-kit census`, the played pool, three boards, against d127188b8). 412 cards move. Removal: 395
cards' payments stand apart as `yours: paid`; their `yours` goes (387 to 388 cards) or keeps only what is no
price (7 or 8). `yours, if aimed at your own` falls too, on 13 cards on Brawl (at most 0.016) and 12 on
Commander (Bone Shards, Candy Grapple, Annihilating Glare: a price with an alternative); on limited none. Card
draw: cards given up fall on 4 cards (3 on Commander). The same parts move under their other names on 3 cards'
second cast (Eviscerator's Insight, Rite of Oblivion, Woe Strider) and on Koma, Cosmos Serpent's "kept from a
counter". A price of more than one permanent is multiplied on the 15 such cards but Scavenger's Talent and Giant
Opportunity, whose `amount` already read it. On 12
cards a sweep or another loss stands beside a price of another permanent and keeps its own figure (Ichor Explosion 0.522,
Elesh Norn's back 0.519 limited, Endemic Plague, Tip the Scales, Ultimate Nullification, Bloodfire Infusion).

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a payment for an effect no number reads keeps the ability's own rate, a loss with nothing beside it
  (Alseid of Life's Bounty 0.902 beside Selfless Savior 0.096); one whose other effect has a number that hands over no uses (counters, creatures put into play,
  tokens, effect events, graveyard moves) keeps the ability's own rate; a removal spell or ability aimed at a
  creature counts its uses, not the share with a target.
- LOW: where the effect's number counts a repeating ability ONCE, so does its payment (Braids, Vraska, Golgari
  Queen, Wilhelt, Ashnod's Altar); a save counts only the answers it stops,
  never the uses made for nothing.
- NOTHING: a card discarded as a COST (76 played cards: Bitter Triumph, Big Score) is no part of this figure; a land, or a noncreature artifact or enchantment, that an ability gives up ("not counted: a
  permanent of yours given up", "the card's own end"); life paid, which still reads the ability's own rate; an
  exploit's sacrifice, whose price and gain are two abilities, stays in `yours`.

## Merged (2026-12-22)

- The merge gate on `a49638d82` (on main `5c6bbcce3`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 18 cards; events on 48 cards; removal_row on 12 cards; theirs on 54 cards; yours on 49 cards; label booleans on 1 cards; lanes on 2 cards; need pages (Commander board): 3 in order, 3 in values, 638 needs on one side only; need pages (Historic Brawl board): 1 in order, 1 in values, 380 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 18, events 48, gained 1, mana 1, removal_row 12, theirs 54, yours 49
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10984; body 1, boost 10982, death 1, draw 1, labels 1, leave 1, mana 1; loose or errored: 0
  - LINK VALUES: cards differing 3; body 1, draw 1, mana 1, removal 1; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 6173; arrivals 9 cards, 63 cells (changed word 3, gained a figure 3, lost a figure 4, moved 6); bodies made (no token) 1 cards, 6 cells (gained a figure 1, lost a figure 1); boosts 4860 cards, 14736 cells (changed status 15, changed word 46, gained a figure 61, lost a figure 15, moved 4815); card draw 52 cards, 247 cells (changed status 19, changed word 1, gained a figure 30, lost a figure 16, moved 33); cost changes 3 cards, 24 cells (changed word 1, gained a figure 2, lost a figure 2); counterspells 4 cards, 12 cells (changed status 4, changed word 2, moved 2); creature body 52 cards, 16 cells (changed status 39, changed word 1, moved 14); effect events 12 cards, 66 cells (gained a figure 9, lost a figure 8, moved 3); graveyard 11 cards, 45 cells (changed status 6, gained a figure 6, lost a figure 5, moved 4); life 46 cards, 270 cells (changed status 13, gained a figure 30, lost a figure 21, moved 24); mana 26 cards, 195 cells (changed status 3, changed word 15, gained a figure 21, lost a figure 9, moved 14); mill 8 cards, 27 cells (changed status 8, changed word 1, gained a figure 1, moved 8); protection 106 cards, 894 cells (changed status 4, changed word 22, gained a figure 22, lost a figure 3, moved 86); removal 1311 cards, 8059 cells (changed status 20, changed word 11, gained a figure 1221, lost a figure 1180, moved 127); second cast 27 cards, 96 cells (gained a figure 5, lost a figure 5, moved 22); taps 2 cards, 9 cells (changed word 1, gained a figure 1, lost a figure 1, moved 1); tokens 40 cards, 169 cells (changed status 11, gained a figure 19, lost a figure 11, moved 27); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 2 ['Beastie Beatdown', 'Drowner of Truth // Drowned Jungle']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 638; pages changed in order 3; per-card values changed 3; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 380; pages changed in order 1; per-card values changed 1; commanders' need lists differ True
  - source stamp: equal (f461a02cdb96)
- CI's checks (run the way CI sees the machine): 9 suites done, 24624 tests passed (21146, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 70.9% (7,900), the land drop 0.3% (38), partly 25.2% (2,803), unread 3.6% (401), other 0.0% (0)
  - nonland, play-weighted: covered 73.1%, the land drop 1.8%, partly 22.2%, unread 2.9%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 72.0% (523), partly 23.4% (170), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 75.0% of play (7,938 of 11,142 cards)
  - PRICED (nonland): 63.1% of play (6,428 of 11,142 cards)
  - OWED (nonland): 0.5% of play (111 of 11,142 cards)
  - READ (lands): 87.9% of play (533 of 726 cards)
  - PRICED (lands): 83.5% of play (480 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.4% of play (5,563 of 6,832 cards)
  - limited: PRICED (nonland): 77.9% of play (4,497 of 6,832 cards)
  - limited: OWED (nonland): 1.8% of play (102 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (315 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (292 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 30 cards changed class (0.15% of play weight); covered +30 (0.15%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Merged with five others as the sixth stack; the scored run N224 against N223 changed no swap on the 95 decks.
