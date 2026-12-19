## Amendment, 2026-12-19: the quick pass: prowess and the counter verbs

The quick pass's batch A1 (decisions 74, 75 and 88; the design `drafts/design-quick-pass-e.md`, sections 2
and 4) reads three kinds no number read: a PRINTED PROWESS, ADAPT and ENDURE on the card itself. Prowess
is read by a new use rule (row A1.1 of `data/quick_pass.json`), endure's counter arm by row A1.2, both
QUICK PASS; adapt is the boost family's stated counter reading, once a game. The unit is the boost
family's: points of win chance per seen copy. Not scored: nothing on the tuner's path reads
`boost_impact` or `ability_boost_impact`.

### The owner's decisions it builds

29 (a +1/+1 boost reads the band difference of the body's rent or stock, stated), 61 and 79 (a one-turn
boost a trigger delivers is half a round of its lasting reading a use; uses given by rule, quick pass),
13 (a figure is read only for its own kind), 14 (Brawl and Commander: own timing, carried worth), 74, 75
and 88 (the quick pass; the coordinator picks); G223.1 (the half round), G304.4 and G309 (a chosen arm,
a back face), G313.1 (a number never falls because more of the card is read).

### The facts (`BoostLink`)

- A printed prowess: phase types it as the card's keyword alone, with no trigger node, so
  `boosts._keyword_links` builds one link per printed prowess, keyed on its keyword row
  (`<face>|kw:Prowess`): verb `Prowess`, +1/+1, held `turn`, on itself, yours, delivery
  `triggered:cast_spell` (the delivery a typed cast trigger carries), repeatable.
- Adapt and endure (`boosts.SELF_COUNTER_ACTIONS`, `_action_link`): N +1/+1 counters on itself, held as
  counters; adapt's link is NOT repeatable (a second use puts nothing while its counters stay); endure on
  another permanent ("it endures X" on the creature that entered) is left out with `ENDURE_OTHER`.

| rule | text (`rules-lookup`) | read as |
|---|---|---|
| CR 702.108a | "Prowess is a triggered ability. "Prowess" means "Whenever you cast a noncreature spell, this creature gets +1/+1 until end of turn."" | one use a noncreature cast, on itself, one turn |
| CR 702.108b | "If a creature has multiple instances of prowess, each triggers separately." | one link per printed keyword (a second instance unread: BEFORE 9) |
| CR 701.46a | ""Adapt N" means "If this permanent has no +1/+1 counters on it, put N +1/+1 counters on it."" | N counters on itself, once a game |
| CR 701.63a | "Certain abilities instruct a permanent to endure N. To do so, that permanent's controller creates an N/N white Spirit creature token unless they put N +1/+1 counters on that permanent." | the counter arm on itself; the token arm unread |

### The formula

Prowess (row A1.1): over each round `u` the card is out (`impact.turn_weights`: the opponent's turn `u`
and your turn `u + 1`), `B = sum_u w(u) [h_own c_own(u + 1) + h_opp c_opp(u)] g(u)`, where `c_own`,
`c_opp` are your noncreature casts a turn on your own turns and on the opponent's
(`data/own_cast_rates.json` `yours/own/noncreature` and `yours/other/noncreature`: measured on limited,
carried by own turn on Brawl and Commander), `h` the half round (`ability_boost_rates.json`, G223.1) and
`g(u)` the band difference of the body's rent for +1/+1 (`ability_boost_impact._self_gain`). Adapt and
endure: the boost family's counter reading on itself (`boost_impact._itself`, once).

### Built from the shared reads, extended, never cloned

`ability_boost_impact.use_rule` (one more rule), `_by_rule` (its branch), `boost_impact._quick_word` (one
more word); no shared read in `crosswalk/` changed.

### The registry and the coverage words

No new family or unit. Words: `boost_impact.ENDURE_ARM` (row A1.2), `ability_boost_impact.PROWESS_CASTS`
(row A1.1's word and input), the mark `ability_boost_impact.CASTS_EACH`, the left-out reason
`boosts.ENDURE_OTHER`.

### The census

PREDICTED (the plan's whole-card what-if, `impact/quick-pass/a1/predict.txt`, on 650894bb6): NONLAND
covered +26 cards, about +0.321 points of play weight (59.030% -> about 59.351%; the fix round's recount by the reviewer's script, `impact/quick-pass/a1/fix1-cov.txt`, 74 candidate cards at base and head, none lost; it names Descendant of Storms (its unit "pay {1}{W}. If you do, it endures 1" is read) and Pteramander (its unit's own cost cut is on the no-value list), both rightly covered; the plan's what-if said +28 / +0.344); LANDS +0; lost 0. The boosts family
gains a figure on 53 played cards a board (`census.txt`), no figure falls (`never_falls.txt`). Hand values
(limited / Brawl / Commander): Monastery Swiftspear 1.0298 / 0.8911 / 0.7974; Incubation Druid 5.7741 /
4.1664 / 4.6353; Fortress Kin-Guard 3.5778 / 3.0670 / 3.0260.

### What the fix round changed

Fix round 1 (the review `drafts/review-quick-pass-a1.md`, the coordinator's ruling G340). F1: a one-turn
prowess use that crosses no band where TWO casts in a turn would takes `ability_boost_impact.PROWESS_STACKS`
("prowess: one cast crosses no band, its casts stacked in a turn unread"), a word NOT in the zero answers (the
base's `boost_impact.REPEATS_UNREAD` case), so the unit stays partly: Stormcatch Mentor, Pompous Battlemage,
Variable Chaser and Elsha, Threefold Master. Where two casts cross no band either (the top band: Thor Odinson,
Ruric Thar) the zero answer stays. Elusive Otter's word changes too (it stays partly either way). F2: Anafenza
is named below. T1 to T4 and N1 are the texts in this file (T4 the census; N1 below).

### Left out

Anafenza, Unyielding Lineage ("Anafenza endures 2", on herself by her rulings: phase types the subject `TriggeringSource`, so she is left out with `ENDURE_OTHER`, whose sentence is false for her), amass, bolster, `PutCounterAll` (no body counters among its open cards), `EntersWithAdditionalCounters`,
`Continuous/AddPower`, a granted prowess, endure on another permanent: `docs/plans/backlog.md`, "The quick
pass's batch A1: what is left".

### BEFORE ANYTHING READS THIS NUMBER

1. Prowess reads the AVERAGE deck's noncreature casts: low for a deck built around it (plan value).
2. Two casts in a turn are two single uses, never a stacked +2/+2: a body that one cast does not lift across a band but two would reads `PROWESS_STACKS`, not a zero answer, and stays partly (LOW); elsewhere either way at a band edge.
3. Your casts on the arrival turn after the card are not read (low for a haste body).
4. A typed noncreature-cast pump trigger still reads row Q2.4's stated event rate: low or high, unread.
5. Endure's counter arm is a lower end: the player picks the better arm.
6. Adapt once a game: a card that removes its counters could adapt again (unread).
7. On Brawl and Commander your noncreature casts a turn are limited's, by own turn, CARRIED on purpose: the quick pass takes no new measurement; decision 14's own timing is what a later measurement upgrades (low on Commander, by the inputs file's own note).
8. Adapt's activation mana is not read (as for every activated counter on the card itself): HIGH; the cost delays its first use only.
9. A doubled prowess reads as one (Gitaxian Spellstalker; phase keeps one of Thor Odinson's two instances): LOW, no played figure moves (a back face; the top band).
10. N1: on the draw the opponent's turn after your turn u is their turn u + 1; the code reads `other[u]`: Swiftspear 1.0298 / 0.8911 / 0.7974 against 1.0341 / 0.8951 / 0.7993 read exactly; LOW (0.4%), inside the disclosed noise.

### Merged (DATE)

(the merger's)
