## Amendment, 2026-12-19: the quick pass: one-turn boosts by rule

Batch Q2 of the quick pass reads the one-turn boosts that M-T and M-T2 left out, by rule, at status
QUICK PASS. A triggered one-turn boost reads one use an arrival (or a Saga chapter's turn), one a turn
out for a step trigger, and `Board.event_rate` (stated, 0.5) a turn out for any other event, each use
worth half a round of the lasting reading. A link whose M-T2 rate cell is thin is read anyway, as its
kind's own cell (a loyalty ability is the exception, below). A spell's pump is read alone where the
trick run's rows apply: a modal spell's pump mode at 1/modes, a pump-all of all your creatures at
max(1, your creatures x attack rate), a pump beside another effect on its own. Every reading is a row
of `data/quick_pass.json` (Q2.1 to Q2.8), named among the part's inputs.

### The owner's decisions it builds

- Decision 79: the quick pass's uses by rule. Decisions 61 / G223.1: a one-turn use is half a round
  of the lasting reading. Decision 13: a thin cell is read as its kind's own. Decisions 74, 75, 88:
  the quick pass.
- G258 offer 5: a pump-all times the creatures it reaches that attack.
- The odd offers (G295, G297): offer 1 (a), 3 (a, through `quick_pass.admits` as fixed), 4 (a), 5
  (a), 6 (a), 7 (a). Offer 2 takes (b): a loyalty ability's one-turn boost stays unsized with the
  word `LOYALTY_COST_UNREAD` ("unsized: a loyalty ability's rate cell is thin and its loyalty cost
  is not on the link (an ultimate cannot read the pooled rate)"): the pooled cell is the use rate of
  abilities usable at once, known not to fit an ultimate, and a boost link does not carry its
  loyalty cost. Not a zero answer.

### The rules

| rule | what it says here |
|---|---|
| CR 302.6 | summoning sickness: the arrival boost on a creature without haste reads your OTHER creatures |
| CR 702.10b | haste: a creature with it can attack at once, so its own arrival boost reads itself |
| CR 514.2 | "until end of turn" effects end in the cleanup: a self-boost on its own arrival without haste, and an end step's boost, gain nothing |
| CR 500.1 | the ending phase follows combat |
| CR 603.2, 603.6a | a trigger fires once its event matches; an enters trigger fires when the permanent enters |
| CR 503.1a, 506.1 | the beginning-of-step triggers: an own step each own turn |
| CR 714.2b, 714.3a, 714.3c | a Saga enters with a lore counter, gains one each precombat main phase; chapter N triggers on turn a + N - 1 |
| CR 700.2, 700.2a | modes: the mode(s) are chosen on casting; read as one mode a cast at 1/modes |
| CR 613.4c | layer 7c: the power/toughness boost |

The self-boost answer: no card in the bulk boosts only itself on its own arrival (probe
`find_zero.py`: 0), so no word was built; the arrival boost on a creature without haste is read on
your OTHER creatures. An end step's pump is a zero answer by rule, kept as the unsized word `END_STEP`
because its one card's link is misattributed (the backlog).

### The table

| row | formula | factor's path | direction | example |
|---|---|---|---|---|
| Q2.1 | by rule: arrival | one use on each arrival turn | either | Daybreak Charger |
| Q2.2 | by rule: chapter | one use on turn a + N - 1 | high | History of Benalia |
| Q2.3 | by rule: step | one use each own turn out | low | Kamahl, Heart of Krosa |
| Q2.4 | by rule: event | `Board.event_rate` uses each own turn out | either | Balmor, Battlemage Captain |
| Q2.5 | thin cell | the cell's own rate | either | Lightfoot Rogue |
| Q2.6 | alone: modal | trick parts x 1/modes | low | Fatehold Charm |
| Q2.7 | alone: pump-all | trick parts x max(1, your_creatures x attack_rate) | either | Charge |
| Q2.8 | alone: beside | the pump's trick parts alone | low | Monstrous Rage |

`quick_pass.marked(part, row)` marks a number's own sized reading under a row of its own formula
(status quick pass, the row id among its inputs, no factor); `quick_pass.row(id)` finds a row by id;
`_rows()` indexes only the rows with a `lift`, so `reread` never applies a Q2 row.

### Built from the shared reads

`turn_weights`, `arrival_rows`, `_gain` / `_turn_worth`, `_cell`, `trick_inputs`, `Board.event_rate`,
`your_creatures`, `attack_rate`, and the tree's `card_modal_mode_descriptions`. Nothing cloned, no
clause text, no card name.

### The registry and the coverage words

The boost family's registry row is unchanged. New words: `END_STEP`, `LOYALTY_COST_UNREAD`, and the
fix round's `BACK_FACE`, `KEYWORD_CHOICE`, `OFF_BATTLEFIELD_EVENT` (the creature-subtype event takes
`quick_pass.TYPE_MATCH`; a narrowed trick pick takes `boost_impact.NARROWED_PICK`). The
words that surface behind `EVENT` / `THIN` / `PHASE` are those of section 1's left-out list. The
abilities' mana takes its part's status (was stated).

### The census

Built on the stack's base (`5c7a744b7`, batch 1 as fixed). RECOUNTED AFTER THE FIX ROUND (the
fixer's own census, `impact/quick-pass/q2/fix1/census-vs-base.txt` and `recount.txt`, the reviewer's
`q2_links.py` run on the fixed head): `slice-kit census` (played): cells compared 101285, differ 2160;
only the `boosts` family; 404 cards, 316 gained, 0 lost, per board. By row (played nonland cards,
limited): Q2.1 33, Q2.2 20, Q2.3 19, Q2.4 46, Q2.5 14 (the plan's 39 less 20 loyalty abilities, less
the fix round's), Q2.6 23, Q2.7 11, Q2.8 31; 197 cards read by any Q2 row (0.759% of nonland play
weight; the first build's 218 and the review's 220 fall to it as the fix round's cards leave their
Q2 reading: some of the 24 keep another). Predicted coverage: the plan's +162 NONLAND (+0.676 points)
less the loyalty abilities and the fix round's, about 21 cards fewer than the first build's; the gate's
coverage replaces it. 20 played cards sit at
`LOYALTY_COST_UNREAD`.

### The hand examples

Hand values from `impact/quick-pass/q2/hand.py` (limited / Brawl / Commander): Daybreak Charger
0.183455 / 0.108731 / 0.142593; Kamahl, Heart of Krosa 7.062737 / 4.124157 / 7.058859; Balmor
1.811027 / 1.603483 / 1.618648; Ogre Battledriver 0.440349 / 0.396215 / 0.405819; History of Benalia
0.074215 / 0.044801 / 0.062838; Lightfoot Rogue 1.606338 / 1.451465 / 1.355525; Wildheart Invoker
0.188696 / 0.161035 / 0.164329; Charge (kills, kept, damage) 0.093017 0.201409 0.662425 on limited.
The code agrees to 1.81e-05 relative.

### The fix round (the owner's ruling G309; the independent review's NOT YET)

Seven kinds are taken OUT of the Q2 rows to unsized with a word, each by one test and one mutation
(`impact/quick-pass/q2/fix1/mutations.txt`), 24 played cards in all, and no other card moves
(`fix1/moved-vs-head.txt`; the census against `5c7a744b7` loses no figure):

- F1, a thin cell checks the reach word first (a narrowed pick the mix has no cell for is not read as
  any creature): Angelic Page, High-Flying Ace, Pia Nalaar, Zask (4).
- F2, a link on a back face (`back_face`) takes no rule and no thin reading, word `BACK_FACE` (a
  permanent shows one face at a time, CR 712.8): Elesh Norn // The Argent Etchings, Esper Origins,
  Dion, Huatli, Black Chocobo, Reckless Stormseeker's night face, and Invasion of Mercadia // Kyren
  Flamewright (7: the ruling counted six; the seventh is the same kind, a Battle's back face).
- F3, a unit holding phase's `ChooseOneOf` beside more than one keyword grant is a choice among
  keywords, word `KEYWORD_CHOICE`: Steel Seraph, Atraxa's Skitterfang, Wingnut (its choice unit; its
  pump-all unit was already unsized), Silverquill Pledgemage, Rattleback Apothecary (5). No Q2-read
  unit holds `ChooseOneOf` with one keyword or none.
- F4a, Earthbender Ascension (1): the tree HOLDS the reflexive condition ("When you do, if it has four
  or more quest counters on it": an `And` of `WhenYouDo` and a `QuantityCheck` on the source's
  `CountersOn`, on the clause that puts the +1/+1 counter, the trample grant a later sentence under it),
  so the link carries it (`reads.effect_reflexive_condition`, read by `boosts._conditions` beside the
  wrapper's and the trigger's) and a new read `COND_OWN_COUNTERS` ("own_counter_count", an `out` key of
  `quick_pass.json`, digest re-pinned) names a count of counters on the source itself. It is OUT for a
  one-turn boost AND for a counter placement (fix round 2, G316): Earthbender Ascension's +1/+1 counter
  needs four quest counters and Q1.1 had read it at the one condition value from the first landfall
  (1.48 on limited), the very kind G309.4 took out; it is now unsized with its condition word. It is the
  one card that moved (census against 6bee26703, played: 1 card, boosts only; over the whole card data
  the only other counter placement that reads the key, Support Mission, was out already). A bare
  "When you do" is no gate here (Inti, Seneschal of the Sun is unchanged).
- F4b, a narrowed pick on a Q2 trick row, word `NARROWED_PICK`: Test of Identity ("Target Klingon"),
  Raze the Effigy ("target attacking creature") (2). Q2.7's group is checked for narrowing already
  (`_all_yours`).
- F5, a trigger on the card's own event off the battlefield (`triggered:becomesplotted`), word
  `OFF_BATTLEFIELD_EVENT`: Aloe Alchemist (1). The deliveries read by Q2.4 and their cards after the
  fix: enters 18, cast_spell 7, spellcastorcopy 4, drawn 3, manaexpend 3, damage_received 2, and one
  card each of counterplayeraddedall, deals_damage, discarded, exerted, life_gained,
  loyaltyabilityactivated, other, playerperformedaction, rolled_die: none else is off the battlefield.
- K1 (G291.6's kind), a trigger on a creature SUBTYPE entering or cast takes `TYPE_MATCH`
  (`BoostLink.watch_subtype`, from `reads.filter_subtypes` of the trigger's watched object): Théoden,
  Erkenbrand, Beregond of the Guard, Appa (4).

The test for F6 (Goblin Bushwhacker, a Q2.1 unit that grants haste reads itself too) fails the
reviewer's mutation R2 now. K2: Turn Inside Out, Academic Ascent and Arcane Archery read covered by the
pump alone though their other effect has no link: kept, disclosed, on the backlog.

### Left out

Earthbender Ascension's +1/+1 counter placement (1 card, a Q1.1 reading taken out in fix round 2).
Keyword-only one-turn grants (17), `MIXED` (33) and multi-target pumps (9): offer 7, a later batch.
`EVENT` on 14 links (cycling, turned face up, enters-or-attacks, a heroic-shaped own cast: heroic is
batch A1's). Loyalty abilities, until the loyalty cost is on the link. The rest of the head's words:
`COUNTED_WORD`, `NARROWED_PICK`, sorcery or narrowed pump-alls, opponents' creatures, shrinks, haste,
`TOP_BAND`, `NO_CROSSING`, animations, `KW_NO_CELL`, repeating, `WHOM`, `REACH`.

### BEFORE ANYTHING READS THIS NUMBER

1. One use a use-turn: two events in a turn read once. Reads LOW on Q2.4 cards that see several casts
   or arrivals a turn (Balmor, Ogre Battledriver).
2. Event uses are on your own turns only (s_opp 0). Reads LOW for a flash or an opponent's-turn event.
3. `Board.event_rate` 0.5 is stated for every kind of event: EITHER direction. Landfall (about once a
   turn early) reads LOW. The kinds that lean on the deck's other cards stay and are disclosed as
   EITHER: instants and sorceries, dice, scry or surveil, discard, foretell, energy, crime, expend, a
   second draw (19 cards after this round; 21 before the fix round took out Silverquill Pledgemage and
   Rattleback Apothecary, 0.07% of nonland weight).
4. A chapter's turn is read as reached by every arrival (the Saga is never removed early): reads HIGH.
5. An every-player step is read on your own turns only: reads LOW (6 cards).
6. Loyalty abilities are left out until the loyalty cost is on the link (an ultimate cannot read the
   pooled rate).
7. Q1.3 x Q2 composes a rare condition at 0.7 where `admits` lets it in: reads EITHER (backup's
   "another" and the optional costs are the player's choice, and backup already reads others-only: LOW;
   a rare condition at 0.7: HIGH). 19 links carry both.
8. The mode share is 1/modes, whatever the choice count: reads LOW on "choose two" and on escalate.
9. A pump-all's attackers are floored at 1: reads HIGH on limited and Brawl, LOW against
   `your_creatures`.
10. The pump beside another effect is read alone; the other effect is its own family's, and is unsized
    on some: reads LOW for the card.
11. Earthbender Ascension's counter placement is OUT now (a count of its own quest counters, 1 card;
    batch 1 had read it at 1.48 on limited); a count of the source's own counters is out for every
    link, a counter placement included.
12. Big readings to look at first: Kamahl, Heart of Krosa 7.06.

## Merged (2026-12-19)

- The merge gate on `1930431b748f9aac67de77cd10eb9f796f5072c5` (on main `73892863d`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 12065; boost 10806, protection 2366; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 4583; arrivals 931 cards, 1935 cells (changed status 3, changed word 931, gained a figure 589, moved 2); bodies made (no token) 109 cards, 132 cells (changed word 65, gained a figure 44); boosts 2075 cards, 4685 cells (changed status 77, changed word 2057, gained a figure 1027, lost a figure 7, moved 85); counterspells 61 cards, 343 cells (changed word 61, gained a figure 54); effect events 1467 cards, 4461 cells (changed word 110, gained a figure 1370); protection 28 cards, 87 cells (changed status 1, changed word 14, gained a figure 15, lost a figure 3, moved 1); second cast 20 cards, 75 cells (changed word 18, gained a figure 20); cards whose readout raised: base 0, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (8857d25410ca)
- CI's checks (run the way CI sees the machine): 9 suites done, 22922 tests passed (19444, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 57.0% (6,354), the land drop 0.3% (32), partly 36.7% (4,090), unread 6.0% (666), other 0.0% (0)
  - nonland, play-weighted: covered 62.3%, the land drop 1.8%, partly 30.8%, unread 5.2%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 753 cards changed class (5.73% of play weight); covered +663 (5.12%), -1 (0.07%)
  - lands: 22 cards changed class (1.51% of play weight); covered +19 (1.47%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Merged as one of seven batches stacked on main 73892863d (arrivals, one-turn boosts, counters, bodies no number read, lasting boosts, cast locks, the generic events family; the stack's own review: drafts/review-stack2.md, G340); the gate's figures are the whole stack's, against the baseline e73334c6.
