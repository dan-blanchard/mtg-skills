## Amendment, 2026-12-22: clauses said in words phase knows

phase's parser parks a clause it cannot read ("that player loses 1 life and mills a card") and reads
the same thing said plainly ("that player loses 1 life. That player mills a card."). For a card whose
parked clause one of our numbers should price, `_card_ir/reworded_clauses.py` puts the ability phase
makes of our words in the parked one's place, before any other correction.

### The rows (`data/reworded_clauses.json`)

A row is one ability: the list it stands in, its printed words and the clauses phase parks in it (the
key, by equality), our words, why they mean the card's, what they leave out (`errs`, LOW or HIGH), and
the typed ability. The typed side is phase's own output, written by a tool, never by hand; the tool
first checks that its build reads the printed card as the pinned card data does. It refuses a row whose
new ability still parks a clause, that phase warns it read short, whose mode phase cannot name, that
moves another field of the record, or whose key two different abilities of the pool share.

The typed ability keeps the printed words, in its descriptions and its mode texts: ours are shown
nowhere. A card phase learns to read fails
`test_reworded_canary` and its entry goes; at a parser bump the whole table is made again
(`test_the_table_is_the_pinned_parsers`).

23 rows, 22 cards. No other record of the pool (36,406) holds any of their keys.

### What the words may do

They mean what the card says. "Target creature gets A; if it is Q, B instead" is two modes, A on any
creature or B on one that is Q (Éowyn, Lady of Rohan). "Each player" is read for one opponent (LOW).
A clause whose condition phase drops, or whose typed form a lane or a number reads wrongly, gets no
row: the backlog names each. Words that mean the same can still give a node that does not: a row is
right only when its node was read beside the card. Two rows came out after review. "As this creature
enters" is no trigger (CR 603.6d, 614.1c; Monstrous War-Leech), and a prevention said as a granted
ability gives the creature an ability the card does not (Old Fat Spider Can't See Me).

### The lanes

Each row's lanes were read off and on. Repulsive Mutation gains `counter_control`; Requiem Monolith
`card_draw_engine` and `lifeloss_makers`; Glimpse the Impossible `mass_token_makers`; Genku and Glimpse
`permanent_etb`; Ballroom Brawlers `keyword_grant_target` and `lifegain_makers`; Holy Frazzle-Cannon
`counter_distribute`; Misty Salon a Room reference; Lord
Skitter's Blessing `creatures_matter` and `voltron_matters` (its condition asks for an enchanted
creature). Squee, Dubious Monarch loses `permanent_recast`, as every escape creature has none (Woe
Strider). Two bridge rows retire: `face_up_creature_pump_parked` (Trail of Mystery) and
`shares_a_type_parked` (Holy Frazzle-Cannon) are served by the typed node.

### The census

Every family's figures for the whole pool, three boards, against `b9aa1a3b6`: 95 of 269,734 cells differ,
all on the rows' own cards. Limited, per seen copy:

- New figures: Repulsive Mutation stops 0.486 spells measured and 0.101 inferred; Old Man Willow removes
  0.493 creatures (0.457 more if aimed at your own); Requiem Monolith 0.765 cards and as much life;
  Lord Skitter's Blessing 0.414 cards and as much life; Glimpse the Impossible 0.763 tokens; Genku 0.963
  tokens; Smoky Lounge // Misty Salon 0.549 tokens; Ballroom Brawlers 0.402 points of boost; Botanical
  Brawler 2.968 points and 0.921 counters; Trail of Mystery 0.738 points; Squee's second cast.
- Moved: The Legend of Yangchen's creatures removed 0.469 to 0.611 (its noncreature parts stated to quick
  pass); Volshe Tideturner's mana with a use 0.806 to 0.101 (now quick pass, restricted mana).
- Words only: Holy Frazzle-Cannon, Inventive Wingsmith, Outlaw Stitcher, Éowyn, Dancing Sword.

The lanes over the whole pool (35,447 cards, tree store off) are as the section above says.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: Conduit of Storms and Conduit of Emrakul (the node has neither "next" nor "this turn": a
  trigger at any phase of your main phases; unsized today); Dancing Sword (still an Equipment in the
  tree, CR 301.5c).
- LOW: Glimpse the Impossible (one Spawn a cast, the count unread; 0.76 where about 1.14 by hand) and
  Lord Skitter's Blessing (a conditional trigger reads one use; 0.41 where about 1.5 by hand), both
  the families' readings; Botanical Brawler (once a turn, the card once a turn for each permanent); Misty Salon (a Room
  with both doors unlocked counts one); Volshe Tideturner (kicked spells unread); Flotsam // Jetsam and
  The Legend of Yangchen on Commander (one opponent of several; a target where the card chooses).
- NOTHING: Conduit of Storms, Dancing Sword, Inventive Wingsmith and Éowyn
  stay partly read, each now with the family's own word in place of "parked clause". Outlaw Stitcher's
  counters are typed and their count unread.

### Merged (DATE)
