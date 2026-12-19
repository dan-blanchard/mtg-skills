## Amendment, 2026-12-19: the quick pass: narrowed and returning counters

Batch Q5a sizes a narrowed counter and a counter that returns the spell to the library's top as the plain
counter (G258, G310), QUICK PASS. A card's own cost cut is NOT in this batch: its own-cost cuts are a later
order (G259, G310: the curve cap does not price them; they take mana saved, quick pass). Q5b (mana, sweeps,
taxes, "not lifted") is settled in the backlog and built later. Coverage figures below are MEASURED on
the fixed head by this fix round's census; the merge gate confirms them.

### The owner's decisions it builds

Decisions 13 (the opponents' own casts, not an average deck's), 14, 26 (the one-opponent lower end kept),
74, 75, 88; the coordinator's G258, G289 (QUICK ranks worst), G291, G310 (the review's NOT YET: the cost cuts
leave, a hand or suspended return is a delay, Dispel and Spider-Sense counted by the inferred part).

### The unit and the formula

Per seen copy, OPPOSING SPELLS STOPPED, kept in the counter number's two parts (never added):

- the PLAIN COUNTER (`counter_impact.plain_parts`): the curve `C` = the HARD group's (group, mana value)
  cell at the card's counter face's mana value where supported, else HARD's pooled curve (`curve_of(card,
  HARD, mv, own_curve=False)`: never the card's own curve, whose casts already waited for its kind), lifted
  on Brawl and Commander as a HARD counter is (`lift_curve`, `link_parts`' `lifted_casts`), with HARD's
  stop shares per cast `s_m` (opponent's turn, measured term), `s_i` (opponent's turn, inferred), `s_o`
  (own turn, inferred), and the base's condition value where its link is conditional on a carried curve:
  `M = opp(C) * s_m * chance`, `I = (opp(C) * s_i + own(C) * s_o) * chance`.
- Q5.1 multiplies each term by the share of the opponents' casts its spell arms admit (`arm_shares`):
  `M' = M * p_perm`, `I' = I * p_spell`, where with `c_k` = THEIRS' mean casts of kind k on their own turns
  summed over turns 1..20 (`own_cast_rates.json` `theirs.own.<k>.mean`), `P = c_all - c_instant_sorcery`
  (permanent spells, CR 110.4b), `S = c_instant_sorcery`: a card type's kind counts in `P` alone
  (creature, artifact, enchantment, planeswalker, battle) or `S` alone (instant, sorcery); noncreature is
  `c_noncreature - S` in P and `S` in S; a "non-" kind is every spell less its kind's two parts; any other
  kind (a mana-value band, a colour count) is split as every spell is (`c_k * P / c_all`, `c_k * S /
  c_all`: stated, the file has no permanent-by-band rows); several arms ADDED, each share capped at 1; an
  arm that is not a spell arm (an ability arm) stops no spell and adds nothing.
  `p_perm = min(1, sum perm_k / P)`, `p_spell = min(1, sum spell_k / S)`.
- Q5.2 is the plain counter, shares 1 (the spell IS countered, CR 701.6a; the destination is the
  effect's own self-replacement, CR 614.15 and Memory Lapse's ruling), read ONLY where the link's
  `destination` is the library's top (Memory Lapse); the word `RETURNS_BESIDE` beside. A return to the HAND
  (Remand) or an exile with a return, suspended (Delay), takes no reading: `RETURNS_LATER`, "the spell
  returns to be cast again: a delay, not a stop" (G310.2), unsized, on every board. In the played pool:
  Memory Lapse (library top); Remand (hand); Delay (suspended); no card returns to the library's bottom.
- A counter whose measured part is 0 by structure (Dispel: no permanent spell is an instant) and whose
  inferred part is sized is COUNTED by its inferred part (G310.3): the coverage row reads the inferred
  value when the measured one is 0 on a quick reading (`families._counter_value`, `counter_impact.link_inferred`).
  Dispel moves from unread to covered. Spider-Sense (instants and sorceries) does not: on the coverage board
  (Brawl) its web-slinging cost makes it not lifted, so its word stays; it is read on limited only.
- Both parts' status QUICK PASS (the row id in `Part.why`; the registry row's inferred figure says `quick
  pass`, mark `q`, never `inferred`: the part's own status, and the kept part "can't be countered" reads it); the one-opponent lower end on Brawl and
  Commander (decision 26) is kept, times the same share.

| input | what | read by | file / key | limited | Brawl / Commander |
|---|---|---|---|---|---|
| `C` | HARD's casts per seen copy by own turn (cell or pooled) | `curve_of(..., own_curve=False)` | `counterspell_inputs.json` `groups.HARD.by_mv` / `.pooled` | measured (carried: another card's casts) | lifted, stated (C2) |
| `s_m, s_i, s_o` | HARD's stop shares per cast | `link_parts` | `groups.HARD.stop_share_per_cast` | measured / inferred | carried |
| `c_k` | the opponents' casts of kind k, a game | `_their_casts` | `own_cast_rates.json` `theirs.own.<k>.mean` | measured | carried (limited's mix: stated there) |
| row | the reading's mark, why, direction | `quick_pass.row_for` | `data/quick_pass.json` Q5.1, Q5.2 | quick pass | quick pass |

WHICH MIX (settle 2): `counterspell_inputs.json`'s `mix` is the opponents' casts by own turn on limited,
but holds only `creature`, `noncreature`, `instant_sorcery` and `mv_le*` (it is "stated there", read inside
the lift's model); its meta's `narrowed_split` (report 1h) holds measured stop shares by arm (noncreature
0.244, instant or sorcery 0.018 thin, a noncreature permanent type 0.854, by mana value 0.714) but as TEXT,
no keyed figure (offer 8.3). `own_cast_rates.json`'s THEIRS side IS the opponents' casts (the uploader's
opponents in every strict game, 25 sets), with every kind the arms name (instant, sorcery, artifact,
enchantment, colourless, the mv bands): the population decision 13 asks for, so it is read; YOURS (an
average deck's own) is never read here.

Hand values (`hand.py`, the JSON files alone; `hand.txt`), per seen copy, measured / inferred:

| card | arm | p_perm / p_spell | limited | Brawl | Commander |
|---|---|---|---|---|---|
| Negate | noncreature | 0.169605 / 1 | 0.071951 / 0.152280 | 0.068493 / 0.140204 | 0.095466 / 0.202102 |
| Dispel | instant | 0 / 0.459694 | 0 / 0.070002 | 0 / 0.064451 | 0 / 0.092905 |
| Memory Lapse | any (to the library's top) | 1 / 1 | 0.424226 / 0.152280 | 0.403840 / 0.140204 | 0.562872 / 0.202102 |
| Annul | artifact + enchantment | 0.234918 / 0 | 0.099658 / 0 | 0.094869 / 0 | 0.132229 / 0 |
| Disdainful Stroke | mv 4 or more | 0.318178 / 0.318178 | 0.134979 / 0.048452 | 0.128493 / 0.044610 | 0.179093 / 0.064304 |
| Swan Song | enchantment + instant + sorcery | 0.106371 / 1 | 0.045125 / 0.152280 | 0.042957 / 0.140204 | 0.059873 / 0.202102 |
| Consign to Memory | colourless (+ an ability arm) | 0.049761 / 0.049761 | 0.021110 / 0.007578 | 0.020095 / 0.006977 | 0.028009 / 0.010057 |
| Minor Misstep | mv 1 or less | 0.124678 / 0.124678 | 0.052892 / 0.018986 | 0.050350 / 0.017480 | 0.070178 / 0.025198 |
| Mesmeric Glare | mv 3 or less | 0.681822 / 0.681822 | 0.293513 / 0.105114 | 0.279108 / 0.096812 | 0.387949 / 0.139032 |
| Remand, Delay | returns (hand, suspended) | no reading | 0, word | 0, word | 0, word |
| Tale's End | legendary | no row | 0, word | 0, word | 0, word |
| Force of Negation | noncreature, pitch | 0.169605 / 1 | 0.073012 / 0.154166 | 0, word (cost feature) | 0, word |

The base pieces (the pieces of the hand values, `q5/fix1/hand.py` is the copy that adds Mesmeric Glare): `theirs/own` totals all 17.369636, instant_sorcery 4.058801, noncreature 6.316391,
instant 1.865808; HARD `s_m` 0.7109576, `s_i` 0.1546512, `s_o` 0.6807475; HARD pooled curve opp 0.596696,
own 0.088138 (lifted opp 0.568023 / 0.791709 on Brawl / Commander).

### The rules (from rules-lookup)

- 701.6a: "To counter a spell or ability means to cancel it, removing it from the stack. It doesn't resolve and none of its effects occur. A countered spell is put into its owner's graveyard."
- 614.15: a self-replacement effect is an effect of a resolving spell or ability that replaces part or all of its own effect(s). Memory Lapse's ruling (2016-06-08): "Memory Lapse has a self-replacement effect that replaces the spell going to the graveyard before any other effect can replace that event."
- 110.4b: the term "permanent spell" means an artifact, battle, creature, enchantment, or planeswalker spell.
- Remand's ruling (2021-03-19): it can target a spell that can't be countered; that spell won't be countered or returned, but you draw a card.

### Built from the shared reads, extended, never cloned

- `counter_impact.curve_of` gains the parameter `own_curve` (the walk extended, not cloned).
- `cost_impact.kind_of` (the arm's kind) and `own_cast_rates_input`; `quick_pass.row_for` (its `admits`).

### The registry and the coverage words

- `COUNTER_INPUT[cn.QUICK] = QUICK` in `families.py`; `quick_pass.COUNTERING`.
- `RETURNS_LATER` (the word a hand or suspended return keeps) and `link_inferred` in `counter_impact.py`; the Q5.2 word `RETURNING` now says the library's top.

### The census

MEASURED on the code (`slice-kit census 4db44aff6 <fixed head> --played`, `q5/fix1/census-vs-base.txt`): 22 counter cards on limited (19 on Brawl and Commander) change; against the base nothing is lost; Remand and Delay gain no figure; 1 protection card (Dovin's Veto's kept parts); no cost-change cell moves. Against the reviewed head (`census-vs-head.txt`): the 134 cost cards' words go back, Remand and Delay lose the Q5.2 figure, the Q5 inferred parts' status reads `quick pass`.

Coverage, MEASURED by `q5/fix1/fclass.py` (`classify(card_row(card))` of every played card on a closed copy of each tree; `fcompare.txt`): the base covers 5694 nonland cards (56.76 points of play weight); this head 5709 (57.25): 15 cards, +0.49 points, none lost (15 cards to covered, 12 of them from unread, Dispel one; 2, Consign to Memory and Fierce Guardianship, unread to partly). The plan predicted +101 cards, +1.029 points; the review re-derived +106, +1.034; both counted the 134 cost cards, now out.

### Left out

Q5b and the words left: the settled readings (restricted mana of an unmeasured kind, one-shot mana a permanent adds, a sweep's count on Brawl and Commander, a tax of an unmeasured kind, not-lifted counters) are in the backlog entry "the quick pass Q5b"; no code here.

### BEFORE ANYTHING READS THIS NUMBER

1. The narrowed reading uses the PLAIN counter's casts, not the card's: a held narrowed counter waits for its kind and is cast on it, so Q5.1 reads LOW (G258), by up to the kind's share itself on a card whose casts all meet its kind (Negate's measured term 0.072 against a plain 0.424). The narrowed share's direction is low: the share of the opponents' casts the arms admit is taken of a game's casts, a counter held for its kind meets it more often than the share says.
2. The opponents' mix is limited's: `own_cast_rates.json`'s THEIRS mix is measured on limited; on Brawl and Commander it is carried (a 100-card singleton deck's casts by kind are unread): either way.
3. A mana-value band and a colour count are split between permanent spells and instants or sorceries as every spell is (stated; the file has no band-by-type rows): either way.
4. Several arms are ADDED (Annul, Swan Song): an artifact enchantment counted twice reads high, slightly.
5. Memory Lapse (Q5.2) counts the stop as a plain counter's: a card lost, as the opponent loses it with a plain counter. The spell itself comes back to the top of their library (they cast it again after drawing it, a draw spent): the reading is HIGH in tempo terms, by an unread amount. The hand (Remand) and suspended (Delay) kinds are LEFT OUT: the spell returns to be cast again, the opponent loses the mana and a turn and not the card (Delay three turns), so a stop's worth overstates nearly all of it; a "spells delayed" unit is a later order (backlog).
6. The measured split by arm exists as text in `counterspell_inputs.json`'s meta (`narrowed_split`, report 1h); a re-cut that pins it as figures upgrades Q5.1 (offer 8.3).
7. A card's own cost cut is NOT read here (G259, G310): it keeps the base's cost-family word, a later order (mana saved, quick pass). Of the cost-feature cards the cost-feature gate does not see: Fierce Guardianship (a free cast, lifted on Brawl and Commander, weight 0) and Louisoix's Sacrifice (an additional {2}, read at mana value 1, weight 0.001): backlog.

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
