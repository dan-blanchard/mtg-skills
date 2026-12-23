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
