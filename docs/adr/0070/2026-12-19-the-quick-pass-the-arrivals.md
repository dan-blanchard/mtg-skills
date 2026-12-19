## Amendment, 2026-12-19: the quick pass: the arrivals

Eight of the arrivals number's unsized words (`arrivals_impact.arrivals(card, board)`, cards put onto the battlefield without being cast, as events) read by a quick-pass row, marked `quick pass`, counted apart, upgradable (the owner's decisions 74, 75 and 88; G258). In words: a put that a use makes (from the library, from the hand, the card's own return, a return when a watched card dies) is the board's uses times the cards a use times the delivered chance; a put at a later turn is slice A2's timed path; an "every graveyard" put is slice A1's one-shot on yours plus one opponent's own graveyard, once each; a put at the game's start is the opening hand over the cards seen; a noncreature put is the supply's nonland-permanent mean less its creature mean. Two words stay unsized. Slice quick-pass-arrivals (batch Q4); not scored: nothing the tuner reads takes the number.

| row | word | the reading | errs |
|---|---|---|---|
| Q4.1 | `LIBRARY` | uses x cards a use x find share 1 x chance; events only | high |
| Q4.2 | `ITSELF` | uses x 1 x chance (a death trigger once a death; an activation at the board's use rate); events only | low |
| Q4.3 | `HAND` | as Q4.1 at hold share 1; events only | high |
| Q4.4 | `WATCHED` | one return a firing; events only | either |
| Q4.5 | `NOT_AT_ARRIVAL` | slice A2's `_repeating([link])` path, presence beside | either |
| Q4.6 | `ALL_GRAVEYARDS` | A1's one-shot on yours + n x one opponent's own graveyard (independent, stated), presence beside | either |
| Q4.7 | `BEGINS` | min(1, opening hand / cards seen) x chance | either |
| Q4.8 | `NONCREATURE_PUT` | sum_a A(a) min(N, np_mean(a) - creature_mean(a)) x chance, START of the cast turn, untimed; events only | high |

### The owner's decisions it builds

13, 14, 74, 75, 88, and G258's offers 2 and 6 (a). The coordinator's ruling G278 decided every odd offer of the work order's section 8 as its (a): 1, every graveyard's events and presence as A1 took them; 2, one card a use where the text fixes no count (`ONE_A_USE`); 3, a card returning itself is events only; 4, the noncreature supply is the nonland-permanent mean less the creature mean; 5, a leyline per seen copy, opening hand over cards seen.

### The unit

Events: cards put onto the battlefield without being cast, creatures and noncreatures apart, yours and theirs apart, per seen copy. The arriving creatures' presence (points) sits beside the events for Q4.5 and Q4.6 only; elsewhere events only. The two units are never added. A noncreature put is "covered by an events-only quick-pass reading".

### The formulas

U(link) = sum over t of count(t) of `_plan(link, card, board).profile`; c = `life_impact.chance(read)` (0.95 delivered; the one condition value 0.7 for a condition); k = cards a use (1; "up to" N is N; all, any number and a dig's kept cards are 1, marked `ONE_A_USE`); A(a) = `arrival_rows`.

    Q4.1, Q4.3:  events = U x k x f x c,  f = the row's factor.value (1)
    Q4.2, Q4.4:  events = U x k x c
    Q4.5:        (events, presence) = _sized(link, repeat=_repeating([link])[0])
    Q4.6:        (events, presence) = c x [ A1(yours) + n x A1(one opponent's) ]   (n = Board.opponents)
    Q4.7:        events = min(1, opening_hand / Board.cards_seen) x c
    Q4.8:        events = c x sum_a A(a) min(N, max(0, np.mean(a) - mean(a)))

Events go to `yours_creature` if the link is a creature put, else `yours_noncreature`. Each part's status is `quick pass` (`_ORDER` gains it last), with the row's id among its inputs and its mark first among its marks. A land put stays the mana family's: Q4.1 and Q4.3 skip any link whose types hold `Land`.

| rule | text used |
|---|---|
| CR 103.5 | each player draws a number of cards equal to their starting hand size, normally seven |
| CR 103.6a | a card that lets a player begin the game on the battlefield is put onto it by that player |
| CR 110.2a | a put enters under that player's control unless the effect states otherwise |
| CR 400.7 | an object that changes zones becomes a new object |
| CR 701.23a | to search a zone, look at all its cards and find one that matches the description |
| CR 715.2b | a Saga chapter triggers as lore counters reach N |

The find, hold and type-pooling choices are the batch's own stated readings, not rules.

### Built from the shared reads, extended, never cloned

`_plan` / `uses` (the use machinery), `_repeating` (slice A2), `_over_a_game` / `_read`, `arrival_rows`, `quick_pass.row_for` and `quick_pass.factor` (which now also reads a row's stated `factor.value`). One new public entry, `quick_reading`.

### The registry and the coverage words

No registry edit: the family notes the part's status name as is, and `RANK` already holds quick pass. Eight words are now sized when the formula reads the link; `QUICK_READERS` in `test_coverage_quick_pass.py` gains `arrivals_impact.py`.

### The census

Predicted from the plan's `predict.txt` (the gate confirms), less the 94 links on 92 cards the review took out (91 of those cards leave every Q4 row; Selvala's Stampede keeps another) (the kinds in "Left out"; the figures are not recomputed here: the gate does): nonland +171 cards, +1.483 points (83 to 254 of 500 cards); lands +3 (The World Tree, Port of Karfell, Tomb Fortress; The World Tree's only reading was a God search, so it is out); lost 0; ceiling +228. Measured by `slice-kit census` on this branch against batch 1's head: family `arrivals` moves on 360 played cards a board (392 cells gained, 0 lost, 752 word changes), no other family. After the review's fixes (G292), against the head before them: 95 cells lost a board, none gained, 224 word changes, no other family (`census-fix1.txt`). The second fix round (G299), against the head before it: 5 links on 4 cards left (the untyped graveyard puts: Malakir Rebirth, Tergrid, Thunderbolts Conspiracy, The Restoration of Eiganjo) and 2 links entered (Urza's Saga, Kinnan: a mana-cost bound and a negated subtype read again); the census (`census-fix2.txt`) shows only the arrivals family, no stayed link's value changed.

### The hand examples

`hand.py` on batch 1's code, each value rebuilt from the base's own pieces, range +-1% (L / B / C events, presence in brackets): Green Sun's Zenith 0.701147 / 0.497079 / 0.584546; Reassembling Skeleton 0.440034 / 0.356723 / 0.513254; Sneak Attack 0.668421 / 0.607519 / 0.876573; Luminous Broodmoth 0.631842 / 0.286554 / 0.698908; The Eldest Reborn 0.40434 (3.745445) / 0.303097 (2.877081) / 0.438784 (4.110149); Rise of the Dark Realms 2.501171 (22.218165) / 1.941411 (17.709885) / 6.012051 (54.118121); Leyline of Sanctity 0.395833 / 0.451612 / 0.353723; Argivian Restoration 0.106035 / 0.064078 / 0.095946. 15 mutations (M1-M5, M7-M16) each fail a named test. After the review's fixes (G292) M5 and M7 target their moved lines (`mutations_fix1.sh`: F1 to F3, the review's R1, M5', M7'), each failing a named test, none surviving.

### Left out

`OWN_EXILE` (the card's own exile holds another family's events of mixed kinds; no input reads their creature share) and `NO_VIEW` (zones the tree leaves unread; no defensible supply). Links each formula skips: Q4.1 five (a land type; an each-player put), Q4.3 three (Show and Tell: each player, lands), Q4.5 19 (a later word: narrowing, owner, zone), Q4.6 two (repeating; noncreature), Q4.8 31 (repeating, unnamed type, narrowing).

After the review (G292, `left-fix1.txt`), a link a row declines keeps the reason's word, not the row's: a land (the mana family's), the narrowing, the zone, the untyped card, the watched card. The first round's 94 links left on 92 cards (counted by the link's `types`: 67 untyped and 23 narrowed, plus 4 delayed returns; counted by the word each carries: 56 "type not on the link" on 54 cards and 34 narrowing on 34 cards). Three more kinds are left out:
- **A put whose card's type is not on the link** (Q4.1 50 links, Q4.3 17; 65 cards by `types`): "a basic land card" (Grow from the Ashes), "if it's a land card, put it onto the battlefield" (Risen Reef, Commander Spock, Fecund Greenshell, Thrasios, Galadriel, Coiling Oracle, Nadu, Parcelbeast, Lantern of Revealing, Nissa Vastwood Seer, Unexpected Results, Aminatou's Augury) and "a permanent card" (Deep Space 9, Genesis Wave, Anticausal Vestige). Phase's tree types most of them (a revealed-type condition, a tracked set's filter); the gap is the link reader (`enters._types` / `recursion_card_types`), which does not follow the put's revealed-type condition or a tracked set's filter. They keep the word "the put card's type is not on the link (untyped in the text, or on a condition the link does not read)" (G299.1). Lurking Predators, Doors of Durin and Tezzeret, Master of the Bridge, typed in the tree the same way, stay out with it. The graveyard rows decline such a put too (G299.3): Q4.4 four links and Q4.5 one (Malakir Rebirth, Tergrid, Thunderbolts Conspiracy, The Restoration of Eiganjo).
- **A narrowed search or hand put** (Q4.1 18 links, Q4.3 5; 33 cards): a narrowing by any subtype (creature, planeswalker, artifact, enchantment), a name, a shared quality or a chosen type (Elvish Clancaller, Gishath, Stoneforge Mystic, Godo, The World Tree) keeps the narrowing's word (decision 77: a narrowing reads the average deck's share; a share of 1 is a figure for something else; a singleton deck holds no second copy of a named card). A card type, a supertype, a colour, a mana value, a mana cost (Urza's Saga's `ManaCostIn`) or a power bound, and a negated card type or subtype (Kinnan's "non-Human"), stay IN at share 1, disclosed as reading high (G299.2); a token no kind names fails closed.
- **A delayed "when it dies this turn, return it"** (Q4.5 4 links: Dr. McCoy, Golden Guardian, Cryptek, Beifong's Bounty Hunters): the card a trigger watched, no supply reanimation; it keeps its word.
- **The battlefield arm of a return to hand** (Q4.3 5 links: Doctor Jane Foster, Aerith, Last Ancient, Back for Seconds, Karai, Future of the Foot, Zuko's Conviction; G302): "return target creature card from your graveyard to your hand; if ..., return it to the battlefield instead". The link's from-zone is the hand and its card is `found`, under a condition; a real hand put is `chosen`. They keep the word "the battlefield arm of a return to hand (an exclusive outcome)", not a zero answer (`left-fix2-g302.txt`, `found-hand-links.txt`).

### BEFORE ANYTHING READS THIS NUMBER

Every row is STATED as quick pass, counted apart, and upgradable.

1. Q4.1: find share 1 reads high (CR 701.23a needs no find). "All" and "any number" read one a use: an undercount (G278); a dig's kept card one a use: high where the dig often misses. A card type, a supertype, a colour or a mana-value bound on a search reads a find share of 1: HIGH. Fragment Reality is left out (untyped): its put is its target's controller's, under their control (CR 110.2a); the link reader takes it as yours (backlog). The found card's worth is unread (events only). Upgrade: the deck's share of the named kind.
2. Q4.2: one return a use reads low (Reassembling Skeleton loops). An Enduring card (Enduring Innocence, Vitality, Curiosity) returns as a noncreature enchantment, Aclazotz and the four Ojer return as lands and Edgar, Charmed Groom as an artifact: each is counted under creatures (no fact reads it). Events only.
3. Q4.3: hold share 1 reads high (G258 offer 2 (a)). Events only.
4. Q4.4: a granted trigger (Not Dead After All) reads about one firing a cast, high where the creature does not die that turn. Events only (the watched card is the event's).
5. Q4.5: as slice A2's caveats (the cap, the START moment, the supply's average card).
6. Q4.6: the presence sums every arriving creature's stock. Rise of the Dark Realms reads 22.2 points on limited and 54.1 on Commander: gross, an association, never a cause, and the largest arrivals figure in the pool. On Commander it is yours plus three opponents' own graveyards, about 2.4 times limited's; Command the Dreadhorde reads "any number" as every card in every graveyard (5.06 events, 46.0 points on Commander), its life cost of their total mana value unread, while Q4.1 and Q4.3 read "any number" as one a use.
7. Q4.7: mulligans and a starting hand other than seven are unread. Per seen copy, never per game.
8. Q4.8: every noncreature permanent type is pooled (a ceiling for one type). E[min(1, X)] is read as min(1, E[X]) (high). It is untimed (low): in sum, high.
9. Nothing reads the number. Not scored.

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
