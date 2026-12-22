# The last owed numbers

ADR-0070 amendment; the coordinator's order `owed-last` (the owner's decisions 74, 75, 158, 161, 167).

### Merged 2026-12-22

Census against `0ba1a4be5`, limited, cards moved. On the played pool: removal 40 by the registry's figures (a creature to
give up: the kill is cast later), card draw 15, tokens 5, arrivals 41, creature body 13. On limited's own pool (the
played pool leaves 39% of limited's play out), beside those in the played pool: removal Improvised Club, Polliwallop,
Gate Colossus, Merciless Resolve, Rescue from the Underworld; card draw Travel the Overworld, Merciless Resolve,
Benevolent River Spirit, Cantankerous Keepers. Owed on limited: .936% of play to .183% (20 cards), the same on Brawl;
cards wholly read with nothing owed 89.56% to 90.19% on limited, 89.00% to 89.64% on Brawl (the review's measure; the
meter's READ after: 90.3% and 89.7%).

### What is read

- **A cost every cast pays** (CR 118.8; `ways.must_pay`). A creature to give up: the card is cast on a turn with the
  chance a card of its mana is, times the counted chance that a creature is there (`data/ways_given.json`; an
  enchantment beside it is left out: low). Six cards of your graveyard: the counted graveyard. A permanent of any kind,
  a card in hand, life: never missing, so nothing moves.
- **Creatures tapped for it** (waterbend, CR 701.67a; "tap four untapped artifacts, creatures, and/or lands"): N more
  mana, each of which one of your creatures or artifacts pays. An optional one is a kicker whose mana is so helped.
- **{C} in a kicker**: its own count on a measured board (`data/ways_to_cast.json` `colourless_kicker`): of 93,721 casts
  of the three {C} kickers (Depth Defiler, Sowing Mycospawn, Voidpouncer; Modern Horizons 3, strict games), the share
  kicked by own turn, .460 over all turns (Voidpouncer .38, Mycospawn .51; the review's lone casts, its own count, .39
  and .53). Brawl and Commander read their own lands, as for any kicker off the card's colours.
- **A cut by one kind** (affinity for Frogs, Gates, Towns, outlaws; CR 702.41a): the average deck's own count of it
  (`having.spread`).
- **A creature that stays one turn** (rows AB.8 and AB.9): that one turn's rent. **A return as the other face** (AB.10):
  the back's body. A back face a craft brings is counted by the arrivals number and is no longer called owed.
- **Emerge** (CR 702.119a; `ways.emerge_price`): a creature of the STATED mana value two is given up and takes that
  much off the emerge cost (`data/ways_given.json`). The registry keeps the plain card; the emerge way is handed out
  beside it (`value_readout.way_readouts`), with what it gives up.
- An ultimate's emblem, and a put whose condition nobody counts, wait for the games (learned), not for us.

### After the review

The readout and the coverage rows read a card on the board of the cost every cast pays; "exile X cards" bars no cast;
affinity for a basic land type counts your lands (Sapling Nursery, Tangle Golem and the other Golems); a two-faced card
reads no cost every cast pays (an adventure's cost is not the permanent's).

### BEFORE ANYTHING READS THIS NUMBER

HIGH: what is tapped, returned or exiled is not charged; each turn asks anew for the creature to give up; an artifact
creature helps twice; a return as the other face at a share counted on cheaper returns. The emerge way asks no colour
(high); `Sacrifice:Artifact+Creature` for emerge from artifact (high). Required costs nobody reads stay "always there"
(two creatures, an artifact, a land, a Goblin, a creature card in the graveyard): .096% of limited play, .165% of the
played pool. A {C} kicker's count is limited's: Brawl and Commander read their lands alone, as if {C} were always there.
LOW: affinity and the graveyard at the average deck's count, never the deck built for it (Abhorrent Oculus low, about
2.3 times on real copies). The creature-there row is limited's, carried on Brawl and Commander. BOTH WAYS: rows AB.8 and
AB.9 are called low (the returns and draws unread), yet read a whole turn's rent for a body that never blocks, where row
B5.2 takes half off (high). Nothing: the gift of Sazacap's Brew (its plain way is read), what an unearthed card's other
lines do on that turn.
