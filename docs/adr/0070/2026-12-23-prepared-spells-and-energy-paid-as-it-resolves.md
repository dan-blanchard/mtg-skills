# Prepared spells on their own turns, energy paid as it resolves, a quoted rule by its own mode

Slice `read-tenth-G`: shapes the read-through's tenth found (decisions 202, 218). Work order
`drafts/work-order-read-tenth-G.md`; probes `impact/read-tenth-G/` (`pop.py`, `cmp.py`).

- A PREPARE SPELL A LINE PREPARES (row PS.1, QUICK PASS; `faces._prepared`, `faces.Prepared`). A preparation
  card's spell is a copy cast while the permanent is prepared (CR 723.3a, 723.3c). It was read as cast once
  with its card whatever prepares it. Where a line of the card prepares it, the card is now read as two faces:
  the permanent as it was, and the spell on the turns that line prepares it (the line's own uses by turn), from
  the turn your lands pay for both; a line under a condition once at most, at the board's one condition value
  (decision 220's rule); a card that also enters prepared keeps that cast and adds these. One that ONLY enters
  prepared is read as before. As first built 31 cards' figures move (36 are read by their line), .064% of
  limited's play, .073% of the played pool's. After its review (ruling G681):
  - "If this creature isn't prepared" is the card's own designation and no condition of the game
    (`reads.says_not_prepared`; CR 723.3c: the designation goes as the copy is cast): Stingerquill Voxmancer,
    Woodwork Prodigy. A true condition at an upkeep is taken once, not twice.
  - What waits for the lands is ONE spell (CR 723.3a): no more casts on that turn than copies cast (Inspired
    Skypainter).
  - The second of an event each turn at its counted share (`event_rates.json`, the boost family's read;
    Defacing Duskmage). A line past the second (Emeritus of Conflict, your third spell) gives the spell NO
    figure (`opened.RARE_NTH`): no file counts a third.
- ENERGY PAID AS IT RESOLVES (`learned._spent`; CR 107.14). An ability that gives energy and asks an open
  amount of it ("then you may pay any amount of {E}", "unless you pay energy equal to ...") spends what it
  gives; an "unless you pay {E}" at a step is paid each time it asks. Left over: Galvanic Discharge 2.34 to 0,
  Aether Spike 1.56 to 0, Static Prison 1.76 to 0, Electrozoa 1.67 to .20 (limited).
- A RULE HANDED OUT IN QUOTES is filed by its own mode (`effect_events._handed_rule`): one on how a creature
  fights under the kind that already holds those ("a creature can't block, or can't be blocked, ..."), damage
  dealt by toughness under its own. No new kind. Permissions to cast stay where they were.
- WHAT A LINE'S MANA GIVES THE SPELL IT PAYS FOR (phase's `grants`: "that spell can't be countered", "it gains
  haste", counters, a trigger when it is spent) is AN EFFECT NOBODY ANSWERS FOR (`answers.MANA_RIDER`, the row
  `Mana/grants` of the `answers` table): the mana's own figure is right and unmoved, a second effect of the line is
  unread, so the line is SILENT until a family answers for it (decision 203). No line of the 18 cards that type one
  has a link that reads it. Among them Cavern of Souls, Arena of Glory and Delighted Halfling.
- THE METER FALLS by the rider cards that nothing else held open: 14 of the 18 (Delighted Halfling's line was
  already opened by a row of `open_lines.json`, now closed; Boseiju, Who Shelters All and Domri, Chaos Bringer were
  silent already; Primal Amulet // Primal Wellspring was partly read already). In the limited pool that is 2 of them (Cavern of Souls, Arena of Glory), .027% of its play
  weight; in the played pool 10, about 1.3% of its weight, most of it Cavern of Souls (1.0%).

CENSUS (`slice-kit census`, every card, base `046a117cf`; `impact/read-tenth-G/finish/`): cards that move on the
limited board: card draw 12, life 13, boosts 7, removal 3, tokens 3, creature tokens' bodies 3, arrivals 2, mill 2,
graveyard 1, effect events 1, silent 18 (17 on Brawl and Commander). The `silent` movers are the 18 rider cards, each
gaining the one line; no line stops being silent. No mana figure moves. The review's fixes move, of the played
cards and against the slice as first built, eleven cards with a prepare spell and no other: Stingerquill
Voxmancer, Naktamun Lorespinner, Lorehold Archivist, Inspired Skypainter, Defacing Duskmage and Emeritus of
Conflict as above, and Emeritus of Woe, Joined Researchers, Scheming Silvertongue, Eccentric Pestfinder and
Bloodline Recollector by .02 casts at most (the once-at-most cap is now of the copies cast, spread over the
line's uses).

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a prepared spell's mana is not charged and it is cast every time; a line with no condition typed but a
  hard one in its price (exiling eight cards) reads its own uses' rate. The shuffle back of cards drawn is as before.
- HIGH: a line that waits for an event no file rates is read once a seen copy, as before (Dirgur Focusmage,
  Kirol, History Buff). An event a file rates is read at its counted rate (Abigale, Poet Laureate: a creature
  spell of yours; Leech Collector: life gained, once a turn; Spiritcall Enthusiast: a token entering, once a turn).
- HIGH: "once at most" is taken of the copies cast, not of the copies that see the step (Naktamun Lorespinner, Grave
  Researcher and Lorehold Archivist: about a fifth too many on limited); a spell waiting for the lands is capped by the
  copies cast, not by the games that reach the turn (Inspired Skypainter).
- HIGH: the creature must still be there when the spell is cast (CR 723.3c: the copy stays only as long as the
  prepared permanent does); a two-mana 2/2 waiting until turn 7 often is not.
- LOW: a condition that holds turn after turn is one cast; what a card that only enters prepared may do again
  by another card's hand; energy an ability with an open price keeps for later.
- LOW: energy asked at a step is set against the AVERAGE number of steps: a copy that sees no first main phase
  keeps both of Electrozoa's (by hand .64 left at least, the code .20); the same for Static Prison's 0.
- LOW in time: "the lands pay for both": a line that fires at a later upkeep needs the spell's mana alone
  (Woodwork Prodigy: turn 4 and not 6); moved to a turn fewer games reach, up to .07 casts are lost.
- LOW: an event of an opponent's own turn is counted from your next turn on, not from the turn that follows the
  cast (Defacing Duskmage: .30 a copy, by hand .39).
- NOTHING: which spell the rider's mana pays for; X energy as an activation's cost (Chthonian Nightmare: its
  energy stays "left over", HIGH).

## Merged (2026-12-23)

- The merge gate on `3d80934e61048c1112a76b6dec2b0e97d8231eae` (on main `ae478989f`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 190 cards; events on 8 cards; removal_row on 3 cards; theirs on 6 cards; yours on 9 cards; need pages (Commander board): 311 in order, 316 in values, 0 needs on one side only; need pages (Historic Brawl board): 185 in order, 189 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 190, events 8, mana 38, removal_row 3, theirs 6, yours 9
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 17913; body 2860, boost 52, death 6267, draw 8103, labels (link facts under a label only) 1257, leave 9808, mana 38; loose or errored: 0
  - LINK VALUES: cards differing 214; body 176, mana 38; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1606; arrivals 14 cards, 36 cells (changed word 10, gained a figure 4, lost a figure 4, moved 1); bodies made (no token) 2 cards, 0 cells (changed word 2); boosts 69 cards, 239 cells (changed word 50, gained a figure 9, lost a figure 17, moved 16); card draw 150 cards, 483 cells (changed word 1, gained a figure 138, lost a figure 21, moved 3); cost changes 4 cards, 0 cells (changed word 4); creature body 3 cards, 9 cells (changed status 3, moved 3); creature tokens' bodies 72 cards, 221 cells (changed word 12, gained a figure 6, lost a figure 18, moved 50); creatures taken 1 cards, 9 cells (lost a figure 1); effect events 18 cards, 51 cells (changed word 1, gained a figure 1, lost a figure 14, moved 2); flash ambush 1 cards, 6 cells (moved 1); graveyard 3 cards, 12 cells (gained a figure 1, lost a figure 3); life 889 cards, 2451 cells (changed status 498, changed word 373, gained a figure 17, lost a figure 365, moved 402); mana 38 cards, 114 cells (changed status 7, gained a figure 31, moved 7); mill 36 cards, 108 cells (changed word 2, gained a figure 34, lost a figure 2); protection 1 cards, 0 cells (changed word 1); removal 238 cards, 715 cells (changed word 227, gained a figure 4, lost a figure 209, moved 18); second cast 13 cards, 39 cells (changed word 1, gained a figure 4, lost a figure 5, moved 4); tokens 193 cards, 561 cells (gained a figure 6, lost a figure 18, moved 172); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 311; per-card values changed 316; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 185; per-card values changed 189; commanders' need lists differ False
  - source stamp: equal (26b91b3b750d)
- CI's checks (run the way CI sees the machine): 9 suites done, 26084 tests passed (22606, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 68.8% (7,671), the land drop 0.4% (41), partly 27.0% (3,011), unread 3.8% (419), other 0.0% (0)
  - READ (nonland): 72.9% of play (7,712 of 11,142 cards)
  - PRICED (nonland): 58.8% of play (5,965 of 11,142 cards)
  - OWED (nonland): 0.1% of play (31 of 11,142 cards)
  - READ (lands): 84.5% of play (511 of 726 cards)
  - PRICED (lands): 78.7% of play (453 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.6% of play (5,502 of 6,832 cards)
  - limited: PRICED (nonland): 75.6% of play (4,269 of 6,832 cards)
  - limited: OWED (nonland): 0.0% of play (1 of 6,832 cards)
  - limited: READ (lands): 89.6% of play (306 of 394 cards)
  - limited: PRICED (lands): 86.3% of play (284 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 91 cards changed class (0.54% of play weight); covered +16 (0.11%), -69 (0.42%)
  - lands: 10 cards changed class (3.35% of play weight); covered +5 (0.84%), -9 (3.35%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- stack 12, gate N232
