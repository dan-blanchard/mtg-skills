# limited's owed lines are read: thirteen of fourteen

ADR-0070 amendment; the coordinator's order `owed-limited` (the owner's decisions 74, 75, 158, 161, 167).

### What was read wrongly

Fourteen limited cards had a line the meter called OWED: an extra cost paid for a better effect, the worth of a body
that is returned, a cast made earlier by a cheaper cost. Thirteen of the fourteen are read; limited still owes ONE
card, Tune Up (below).

### What is read

Figures, limited / Brawl, a seen copy: Ghalta, Primal Hunger's body 9.27 / 5.11 before and 9.84 / 5.93 now;
Ashcloud Phoenix's return 0 before and 4.35 / 2.84 now.

- **A cut by the total power or toughness of your creatures** (Ghalta, Volcanic Salvo, The Lord of the Eagles, The
  Pride of Hull Clade; `CostLink.total_of`, `ways._summed`): their counted number times a creature's mean printed power
  or toughness (`Board.mean_power`); fliers by the counted share of your creatures that fly.
- **Waterbend as a cost of another line** (an ability's, a ward's, an "unless"; CR 701.67a): no cost of the spell, so
  counted where that line is read (key `N2w`). Waterbending Lesson's discard stays read in full (G58).
- **"If it was kicked, choose both instead"** is answered on each way (`paid_costs._limits`).
- **A gift beside a discard** (Sazacap's Brew): the discard never lacks, so the gift is the one choice, always promised.
- **Overload of a grant** (Mizzium Skin, CR 702.96a; `paid_costs._granted_to_each`): read as ONE creature's grant,
  LOW, so overloading never adds anything. Where the overloaded way reads no figure in any family (Eldritch Immunity,
  Scale Up) the extra cost stays owed.
- **"Sacrifice any number", less mana each** (Rottenmouth Viper {1}; Torgaar, Famine Incarnate {2}): the plain card
  is kept; the way that gives ONE up is handed out beside it, as emerge is (`ways.any_number_price`). STATED. Only a
  cost the FRONT face asks: a back face's is not taken off the front's price (Extus, Oriq Overlord stays owed).
- **Casualty on a planeswalker** (Ob Nixilis): the pooled casualty share, carried; the copy one learned event a payment.
- **A returned creature that may not fight while its card stays** (Extraction Specialist): an average creature's rents
  after that card has left. **A return face down** (Ashcloud Phoenix): a 2/2 (CR 708.2a) until its morph cost fits.

**Tune Up stays owed** ("its body's worth"): what it returns can be an artifact creature, a Vehicle woken for good,
or neither, and no file says how often each.

**Played cards off limited that stop being owed**: Volcanic Salvo (the cut by the total power of your creatures),
Bail Out (an overloaded grant, `paid_costs._granted_to_each`), Torgaar, Famine Incarnate (`ways.any_number_price`).
A filing census of the 11,868 played cards on limited's board (`impact/owed-limited/build/owed-fix-{base,head}.tsv`):
70 cards with an owed line before, 58 after, none newly owed.

### BEFORE ANYTHING READS THIS NUMBER

HIGH: a flier is given the average creature's power; a face-down card turns up without its mana charged; both leavings
of Extraction Specialist's pair are independent; Rottenmouth Viper's plain card is still charged a permanent on every
cast (its removal part "yours, if aimed at your own"), a loss never paid, and the giving way charges it twice.

LOW: tokens' and counters' power unseen in the mean; Rottenmouth Viper's way giving one up (more may be given); the
loyalty abilities of Ob Nixilis's copy; the Lesson's discard when its {2} is paid (.42 of casts by the kicker's rule:
about a third of a card a seen copy); the cut is the number times the mean power (the spread of powers unread, about
3%); Ashcloud Phoenix's turning is asked on the turn it returns alone, so one back before its six mana never turns
later; a second death's return is unread.

Nothing, still owed off limited: a card beheld, a card shown or mana paid, affinity for Equipment and the like, cards
exiled from hand, creatures tapped in any number. Also owed: Extus (the earlier cast its back face's sacrifice buys), Eldritch
Immunity and Scale Up (their overloaded way reads no figure), and Tune Up.

Values census on the played pool, head against the base, cards that move (limited, Brawl and Commander the same):

| family | cards | which |
|---|---|---|
| removal | 2 | Volcanic Salvo, Ob Nixilis, the Adversary |
| cost changes | 3 | Ghalta, The Lord of the Eagles, Volcanic Salvo (words only) |
| arrivals | 2 | Ashcloud Phoenix, Extraction Specialist |
| creature body | 2 | Ghalta, The Lord of the Eagles |
| effect events | 1 | Ob Nixilis |
| flash ambush | 1 | The Lord of the Eagles |

No card enters or leaves the removal row on any board.

The census sees the played pool alone. Depth Defiler, Hama, the Bloodbender, Mizzium Skin and The Pride of Hull Clade
are outside it; the last one moves. The figures, limited / Brawl / Commander, before and now:

| card and figure | before | now | status now |
|---|---|---|---|
| Ghalta, body | 9.27 / 5.11 / 6.72 | 9.84 / 5.93 / 7.51 | stated (measured / carried before) |
| The Lord of the Eagles, body | 11.14 / 6.12 / 8.13 | 11.25 / 6.29 / 8.24 | stated (measured / carried) |
| The Lord of the Eagles, ambush kills | .116 / .063 / .086 | .117 / .065 / .087 | stated |
| The Lord of the Eagles, life kept by an ambush | .352 / .191 / .260 | .355 / .195 / .264 | stated |
| The Pride of Hull Clade, body | 7.94 / 4.35 / 5.75 | 8.97 / 5.97 / 7.71 | stated (measured / carried) |
| The Pride of Hull Clade, cards | .584 / .318 / .432 | .649 / .420 / .587 | stated |
| The Pride of Hull Clade, boost points | .026 / .016 / .022 | .029 / .021 / .029 | quick pass |
| The Pride of Hull Clade, abilities' mana | -.144 / -.088 / -.115 | -.164 / -.124 / -.152 | quick pass |
| The Pride of Hull Clade, static-mode events | .173 / .168 / .228 | .193 / .221 / .298 | quick pass |
| Volcanic Salvo, theirs removed | .773 / .628 / 1.089 | .861 / .654 / 1.098 | unrecorded |
| Volcanic Salvo, yours if aimed | .885 / .697 / 1.054 | .986 / .725 / 1.063 | unrecorded |
| Ob Nixilis, copies | .564 / .471 / .502 | .280 / .215 / .231 | quick pass |
| Ob Nixilis, yours if aimed | 1.128 / .900 / .961 | .331 / .237 / .252 | unrecorded |
| Ob Nixilis, yours paid | none | .280 / .215 / .231 | quick pass |
| Ashcloud Phoenix, arrivals | .380 / .229 / .381 | .393 / .237 / .394 | quick pass |
| Ashcloud Phoenix, the returned body | none | 4.35 / 2.84 / 4.67 | quick pass |
| Extraction Specialist, the returned body | none | 1.67 / 1.32 / 1.56 | quick pass |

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
