# 2026-12-28: what the second full reading found

The second reading of limited's cards named 92 lines read wrongly on the most played cards. This part mends them by shape.

1. **A count its own card shows short is no cap.** A line others set off comes down to its logged count (`own_counts.level`). Where the
   log counts the card's OTHER lines bringing that event more often than the line itself (Body Dropper: .415 creatures given up beside
   .246 triggers; Inti, Seneschal of the Sun: 1.74 discards beside .147), the log lists the line short: `at least`, no cap
   (`fed.logged_feeds`). An offer whose takes nobody counted feeds nothing here, nor does a card of a kind the line does not name.
2. **Two more events a card's own lines bring** (`fed._KINDS`): a card of yours, of any or of some types, taken out of your graveyard
   (Dredger's Insight; one picked among cards milled just before is one that sets the line off wherever one is there), and a spell cast
   from elsewhere than a hand (Unstable Amulet; a land among the cards is played, never cast).
3. **A power-up's cut** is taken on the counted share of its uses made as its card came (`own_counts.json`, `as_it_came`: 21 cards; CR
   702.193a). The rest keep the lands' reading, high.
4. **A land with a painless tap beside its coloured one** costs the life such a land was counted to cost in a game it stands in
   (`land_life.json`, `taps`: .59 for six painlands), not one at every tap. On other boards nothing changes.
5. **Station on a permanent that is no creature** (CR 702.184a): the creatures tapped to charge it are a price of the line the counters
   unlock (`prices._station_taps`), half a round each (a creature that stays home), on no more copies than used the line; held to the
   points it brings where those are points. HIGH where one copy uses the line more than once. A line nobody counted: open.
6. **The card on top is asked what it is once** (Bucolic Ranch): the draw number reads it, so no gate does.
7. **A Treasure bought with as much mana as it gives** is no filter: it stays. At the counted uses of its ability its mana is read as any
   held token's, and nothing is taken off for the mana asked, which had no other use (HIGH, G805's word; `mana_use.is_kept_for_later`).
8. **A shrink on the creature an Aura has not ended yet** (Cryoshatter: destroyed when it becomes tapped or is dealt damage) holds till
   then, by the taps' own curve (`boost_impact._shrunk_till_it_leaves`).
9. **A creature given up for its own ability** is counted: the log does list these uses, under ids its map holds as unmatched or
   shares among cards (the first wording here said it did not, and held such a creature to half its casts). See
   `2026-12-28-what-the-review-of-reading-b-asked.md`, point 1. A line of this shape whose id is not found is unsized.
10. **A creature's own power as it ends** holds the counters its own lines put on it (`boost_impact.grown_at_its_end`).
11. **"Enters or dies, choose one"**: each printed choice has its own line of the log (`unit_text`), so a trigger's options no longer
    share one count. A permanent that makes ANOTHER one prepared copies a spell (CR 723.3a, 723.3c); only itself is a step of its own.
12. **Learned names**: a rule said of the card's own creature type is named with that kind; a look at face-down creatures by phase's name.
13. **Two equips are both paid** (`boost_impact._of_its_equips`): each at its own count, one the log does not list for what the counted
    one leaves of the number's own equips; with none counted the cheapest is every equip, as before.
14. **Lifelink outside combat** (CR 702.15b): damage a card's own line deals each opponent is life gained.
15. **A made token's own arrival trigger** goes off once for each token the counted line makes (CR 603.6a).
16. **A trigger on the card's own end** is no rarer than its counted stay shows it gone, where the card gives itself up as a price
    (Wizard's Rockets: .19 listed, .75 gone; eleven other such cards are listed at or over it).
17. **A back its front turns to as it attacks** stands at that trigger's own count where no cell counts the back (Vincent Valentine). For
    a turning that is paid the counted cells stand: over the paid ones ours is .93 (the middle) of the
    own turns the back was seen up, the payments' reading 1.4 times.
18. **A cut on the casts of the card's own colour** (the Defilers) reads one of a deck's two colours (row R7.2, LOW), not any deck's share
    of one colour.
19. **An amount its line's own condition asks for** is never none where the count holds that condition (Proft's Eidetic Memory).

## THE SECOND PART: WHAT ONE LINE OF A CARD DOES FOR ANOTHER

20. **Attacks alone** (Reaper's Talisman): the log lists neither of two triggers put on the stack together, so they are counted by what
    they do (`own_counts.json`, one card, one set).
21. **An exile that lasts while its body stays** (All-Fates Stalker), of a cast that leaves at the end of the turn (warp, CR 702.185a):
    the creature comes back; a token does not, so the counted share of tokens is gone for good.
22. **Cards of a kind out of a graveyard** (`graveyard_impact._of_its_kind`): as many as lie there of the kind asked, by the counted
    supply of each type and, of creature cards, of each mana value; the cards the card has milled itself among them.
23. **"Land creature or nonbasic land"** (Bumi Bash): the land arm keeps its own narrowing (`noncreature_impact._of_the_other_arm`).
24. **"Each opponent who can't"** (Momentum Breaker): first held for no creature, so the two arms shared the one use; that was wrong
    (`2026-12-28-what-the-review-of-reading-b-asked.md`, point 4).
25. **Two arms that ask opposite things, one of which makes what the other asks for** (Glimmer Seeker, `gates._of_its_other_arm`): of the
    logged uses, those that find what an earlier one made. LOW: a second copy's is not seen. On Brawl and Commander the one condition
    value, each time.
26. **Gates tapped as a price** (Guild Summit) are lands: 0 creatures.
27. **No equip is paid where a line attaches for nothing at each combat** (Blacksmith's Talent, `boost_impact._moved_for_nothing`).
28. **A Room's open door sees what the other brings** (Defiled Crypt and Cadaver Lab, `fed._by_its_other_door`, CR 709.5).
29. **"If a card left your graveyard this turn"** (Primary Research, `gates._left_as_it_came`): on the turn the permanent took one out
    itself, and on a tenth of the others (the event's step, stated).
30. **An ability used once that waits for its condition** (Thought Shucker): the boost family reads the chance it is EVER there, as the
    card-draw family does (`gates.once_there`).
31. **An amount of its own power after its own counter** (Molten-Core Maestro): one more than printed; LOW, earlier counters are unread.
32. **Whether a Mount is saddled as it attacks** (Caustic Bronco): the counted share of a Mount's attacks, .608 (CR 702.171b).

## BEFORE ANYTHING READS THIS NUMBER

- The two tables counted here (`own_counts.json`, `as_it_came`; `land_life.json`, `taps`) are counted once: a blind second count is owed;
  so are Reaper's Talisman's attacks alone.
- They were counted on limited's logs. On Brawl and Commander a power-up's cut keeps the lands' reading and such a land its old one.
- No precon run was made: limited alone is worked out (decision 267).

## Merged (2026-12-28)

- The merge gate on `5dad08959ba88da9e2e801a3ffb0569c05a5fb9c` (on main `024aa4c40`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 2 cards; events on 7 cards; removal_row on 3 cards; theirs on 7 cards; yours on 12 cards; need pages (Commander board): 306 in order, 311 in values, 0 needs on one side only; need pages (Historic Brawl board): 182 in order, 185 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 2, events 7, gained 10, mana 2, removal_row 3, theirs 7, yours 12
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 12553; body 6, boost 11, death 6258, draw 2, labels (link facts under a label only) 1258, leave 9843, mana 3470, protection 1; loose or errored: 0
  - LINK VALUES: cards differing 24; body 1, draw 11, mana 2, removal 12; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 433; arrivals 1 cards, 1 cells (moved 1); bodies made (no token) 2 cards, 9 cells (gained a figure 2); boosts 34 cards, 89 cells (changed word 16, gained a figure 9, lost a figure 1, moved 20); card draw 13 cards, 23 cells (changed status 1, changed word 10, gained a figure 1, moved 12); cost changes 26 cards, 72 cells (changed word 5, moved 26); creature body 1 cards, 1 cells (moved 1); creature tokens' bodies 2 cards, 6 cells (changed word 2, moved 2); creatures taken 1 cards, 9 cells (gained a figure 1); effect events 76 cards, 228 cells (gained a figure 74, moved 2); graveyard 213 cards, 209 cells (changed word 26, moved 198); life 51 cards, 88 cells (changed status 27, changed word 13, gained a figure 5, moved 46); mana 8 cards, 18 cells (changed status 2, changed word 7, gained a figure 6, moved 2); mill 1 cards, 3 cells (changed word 1, gained a figure 1); prices 8 cards, 18 cells (gained a figure 3, moved 5); protection 2 cards, 13 cells (moved 2); removal 20 cards, 76 cells (changed word 14, gained a figure 4, moved 14); second cast 1 cards, 6 cells (changed word 1, gained a figure 1); taps 2 cards, 6 cells (changed word 2, lost a figure 2); tokens 2 cards, 6 cells (changed word 2, moved 2); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 505 needs; needs on one side only 0; pages changed in order 306; per-card values changed 311; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 344 needs; needs on one side only 0; pages changed in order 182; per-card values changed 185; commanders' need lists differ False
  - source stamp: equal (aa362e1b6271)
- CI's checks (run the way CI sees the machine): 9 suites done, 34603 tests passed (31125, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - READ (nonland): 78.7% of play (8,349 of 11,142 cards)
  - PRICED (nonland): 61.3% of play (6,242 of 11,142 cards)
  - OWED (nonland): 0.1% of play (38 of 11,142 cards)
  - READ (lands): 91.4% of play (616 of 726 cards)
  - PRICED (lands): 84.2% of play (543 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 97.7% of play (6,133 of 6,832 cards)
  - limited: PRICED (nonland): 79.0% of play (4,626 of 6,832 cards)
  - limited: OWED (nonland): 0.1% of play (6 of 6,832 cards)
  - limited: READ (lands): 99.1% of play (368 of 394 cards)
  - limited: PRICED (lands): 93.7% of play (328 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 10 cards changed class (0.12% of play weight); covered +10 (0.12%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Reviewed on this head (MERGE). Known and left for the next line: Orca, Siege Demon loses its removal row on Commander, wrongly (its divided damage is no longer divided); a return the player may decline is counted by its offers.
