# The second round, by family: what an honest reader found unread or read wrongly

An honest look on 2026-12-23 gave 225 cards the meter called read to a reader who had not built any of it: 27 of them (12.0%, 8.4 to 16.9) were read wrongly. This round answers what that look and its lists named, in some thirty slices: the first seven packets, the three waves after them, two mending rounds, and three slices by shape. Beside it stand the round's own two amendments, "misread lines, whose life, and the ways a card is cast" and ADR-0073's "the fit number"; this one says the rest. Every reading that is not counted is a row of `data/quick_pass.json` (286 rows, 90 of them new), whose `why` holds its reason and its direction. A condition nobody counts and plainly rarer than the one condition value (.7) stands on THE LADDER, in the same file: seldom .1, sometimes .3, even .5, each step named after a counted neighbour.

## What is counted now

| file | what one figure is | from |
|---|---|---|
| `turn_events.json` | how often a thing happens in a turn (an artifact given up, a card leaving a graveyard, a player's second draw), by own turn and side | the average deck of the sets that print cards asking it, 26 sets, every deck; `impact/turn-events/make.py` |
| `aimed_casts.json` | how often a round a spell of yours is aimed at a creature of yours, and at any creature: .682 of instants and sorceries name one in play or may take one | the user's casts; `impact/mends-b/counts/` |
| `class_levels.json` | the share of a Class's copies still out that stand at each level, by turn | one cast of the Class a game, AFR, BLB, TMT; `impact/class-levels/make_data.py` |
| `enduring_story.json` | the share of copies whose three artifacts, Sagas and legendary permanents have been there at once (CR 702.195a) | the cards that ask it; `impact/mends-b/counts/story.py` |
| `five_colours.json` | the share of casts whose five-colour ability has been used by each own turn | 125,477 casts of eight cards in eight sets; `impact/five-colours/` |
| `life_at_most.json` | the chance your life is at N or less as your turn starts | twelve sets, strict games; `impact/round2-base-mends/life_at_most.py` |
| `two_way_hybrid.json` | the mana really paid for a symbol that asks two mana or one coloured | 24,420 casts of eight cards, TDM; `impact/two-way-hybrid/paid.py` |

All seven are limited's; Brawl and Commander carry them.

## What is read now, by family

- **Removal** (the tuner reads it). A price is paid as often as what it buys, an ability as often as any of its options can be used, a kill that comes back among them. Removal on the card's own leaving happens as often as it leaves. A spell that deals a creature's power is the bite spell. Damage divided among several is the best even split (LOW: a caster splits by toughness). Whose a met creature is; {C}, and all five colours, in a cost as often as counted. A removal of a kind nobody counts takes the condition value (either way).
- **Creature tokens** (the tuner reads them). A maker's own death at the turns it leaves; a death it waits for at that kind's share; attack makers at the counted attacks; a level at the counted share; tokens of one resolution are added only where whatever lets one be made lets them all. A token an opponent makes is theirs.
- **Bodies.** A body its own text ends, holds back or chooses (`own_limits`, `own_sizes`); one that becomes another creature for good (`new_shape`, HIGH for mana); one that wakes for a permanent tapped (`waking`, HIGH by a turn); a copy of the card has the card's own lines again (`copy_again`). A creature that can't block loses what a defender loses, one that blocks fliers alone the share of blocks that are not (either). A tapped entry with stun counters (either). A star size counted from hands, graveyards and casts (LOW).
- **Boosts and protection.** A count nobody holds is ONE (LOW). A narrowing takes the share it names, else .7 (HIGH for two legends that name a rare kind). Heroic, valiant and repartee at the counted share of aimed spells. A second effect under a condition adds what it brings beyond the first. Haste given to an arriving creature is one attack (HIGH). A Role that shrinks, and reach given for good (LOW).
- **Cards.** A search, a look or a return for a kind of card takes the share of decks that hold the kind; a look at a counted number, the mean of the count (LOW in a deck built for it); a card found by a name, a second copy's chance. An ability's discard is its price and never covers its line.
- **Mana and costs.** Your half of what everybody gets; a source that untaps on each other player's turn, at your casts then; a mana ability's own rider; a cut by a count, level by level (LOW); a cost in place of the card's own at the turns that can pay it.
- **Mana beside a card's arrival, a condition of the turn, a card castable only then:** one gate each, asked by every family (`gates`, `cast_when`). An event the card's own lines feed (`fed`), and the Nth of its kind (`nth_event`, a Poisson count, LOW), likewise.
- **Learned lines.** Twenty-three new kinds in the seven locked groups, and tokens' own lines (`token_learned`). One effect is one learned line: a permission said in two lines is learned once.

## What stays opened, and why

A line stays opened where the tree cannot say it: a clause the parser drops, a condition with no typed form, two faces that are options of one another, or a price no number holds (other permanents tapped, counters removed). `data/open_lines.json` names each with its word. An ability that asks five colours of a card nobody counted is opened by its shape.

## A line said in other words is the numbers' alone

A row of `reworded_clauses.json` or `misread_abilities.json` changes the tree every reader sees. Iron Man Armor, said as "a 2/2" for a size it counts by your artifacts, was no card for a deck of artifacts any more. So a row whose words only stand in for the card's is marked `numbers`: the numbers read the card with it (`opened.near`), and the lanes, which ask what a card says, read the parser's own ability. Sixteen rows are marked (fifteen of this round, and Squee, Dubious Monarch, whose permission had been said as escape: CR 702.138b). Every other row keeps each signal its card had, or stands in `test_every_row_is_read.py` with why the card is better read without it (seven cards).

## BEFORE ANYTHING READS THIS NUMBER

- The honest look has NOT been repeated: 27 wrong of 225 is the last measured figure. What it named has been mended or opened, and the reviews found further faults of the same kinds, so no share is claimed now.
- Waiting for the next two slices by shape: an Adventure's or an Omen's spell half is read at the permanent's arrival (73 cards, 1.56% of play, HIGH by up to half); a kind's share is pooled over sets that do not hold the card; a price is charged for what does not wait on it; one price with two arms is charged for both; giving up another creature reads certain where an artifact reads .7; a shrink by the target's own power reads any size (one card, the tuner reads it); a second spell face is read as cast with the front (HIGH); what a card feeds itself is a floor, not its set's rate (LOW: counted at twice the reading on two cards).
- Removal of an attacking, or an attacking or blocking, creature is HIGH: counted at about .75 of a plain kill (PROVISIONAL, one script), .31% of play, and the tuner reads it.
- A draw or damage by an amount counted off the board still happens once, however often its line could (113 cards, .66% of play, LOW); a condition on a sneak having been paid reads .7 where .468 is counted; a planeswalker's back turns at no counted rate.
- Morbid and metalcraft on an "instead" still read .7 where about .54 and .17 are counted (HIGH).
- A boost for a kind of token given up takes .7 on top of its own count (LOW by 30%; Captain Lannery Storm).
- A death trigger's own creature is taken to leave as often as any other of its mana value (LOW, unmeasured).
- Conditions on the ladder are STATED, each within a factor of two of its neighbour.
- The tuner's two numbers (removal, tokens) moved in most slices and no slice was scored alone: the round is scored once, at its merge.

### Merged (DATE)
<CENSUS>
