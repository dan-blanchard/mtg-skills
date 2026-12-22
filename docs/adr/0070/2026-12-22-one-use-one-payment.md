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
