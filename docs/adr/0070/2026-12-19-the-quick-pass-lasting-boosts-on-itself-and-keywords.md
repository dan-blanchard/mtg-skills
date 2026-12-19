## Amendment, 2026-12-19: the quick pass: lasting boosts on itself and keywords

Batch Q3 of decision 74's quick pass (the plan: `impact/quick-pass/q3/`, work order
`drafts/work-order-quick-pass-3.md`; the odd offers decided in G304, each (a)). It sizes three
kinds of boost reading that were unsized with a word, each QUICK PASS (worse than stated, counted
apart), and changes no other family.

### The owner's decisions it builds on

29, 30 (the band difference of a body's rent), 32 (a fresh average creature for a grant to
others), 77 (the narrowed cell), 80, 81 (a counted static on itself stays unsized: batch Q6),
88; G258, G274 (the one condition value), G291, G295, G296 (kinds batch 1's `quick_pass.admits`
leaves OUT stay out).

### What it sizes (unit: points of win chance per seen copy, the boost family's `yours`)

- Q3.1 a static on the card's own body under a condition (a raise of P/T, a measured keyword
  column or flying): `V = c x d x sum_u w(u) [r(k',u) - r(k,u) + sum_{j in J'} rho_j(k',u)]`. A static
  on itself is an ability of its own: its part is ADDED beside the card's other abilities, never the
  main effect that caps an unrated trigger's alternative (G313.1); one that shares its ability key
  with another link (a group's arm, one static's two arms) stays a best-of with it. A haste its own
  static gives it, UNCONDITIONAL, would read `L = d x sum_t a(t) A(k,t)(1 - B(k,t)) x power x strikes`
  (`body_presence.arrival_attack`, CR 702.10b, 302.6) in one opponent's life points, never added; no
  played card has one. UNDER A CONDITION a haste its own static gives it is LEFT OUT (G313.4, word
  `CONDITIONAL_HASTE`): haste is worth something only on the arrival turn, and the condition value
  is not the chance the condition holds on that one turn (Gastal Thrillseeker's max speed cannot
  hold on its own arrival until speed has reached 4; Fireblade Charger must be equipped on it).
- Q3.2 a keyword counter (CR 122.1b) on the card's own body (placed once or as it enters; a
  stock held from placement) or on a creature of yours (decision 32: a fresh average creature).
- Q3.3 the counters each creature of yours enters with (CR 614.1c): `d x sum_u w(u) x Board.arrivals x s(u) x average_gain(mix_u, u, P+T)`.

Inputs: kind rents, keyword rents and stocks (`body_presence.json`; measured on limited, carried
on Brawl and Commander), the arrival cells (`haste_arrival.json`), the one condition value
(`general_inputs.json`, measured 0.696), the mix and narrowed share (`boost_inputs.json`); the
band difference is stated. No number is typed. Every sized part is QUICK PASS.

### Rules (from `rules-lookup`)

122.1b (a keyword counter gives the keyword), 702.184a and 721.2a (station: the tier's keyword
exists only at N charge counters), 702.136a (riot: a counter or haste, its controller's choice),
614.1c (enters-with is a replacement effect), 611.3a (a static is not locked in), 702.10b and
302.6 (haste and the attack), 702.9c (flying is redundant: a flying grant moves a body to the
flying kind).

### The shared reads extended

`body_presence.arrival_attack(card, board, *, body=None)` reads a given body;
`quick_pass.factor` reads a row's own `value`; `quick_pass.reread` skips a row with no `lift` and
takes a life-only reading; `boost_impact.own_haste` is public; `Part.life` / `Boosted.life`.

### The registry and the coverage words

`families._boost_value` returns `value or life`; `_boost_read` adds the figure "theirs, its own
haste's arrival attack" (LIFE_POINTS; 0 for every played card since G313.4). New words `CONDITIONAL_SELF`,
`REPEATED_KEYWORD`, `CHOSEN_ARM`, and (fix round 1) `CONDITIONAL_HASTE`, `LOSES_ABILITIES`. `BoostLink` gains
the fact `loses_abilities` (`RemoveAllAbilities` among the typed tags of the units holding the key;
read only by `boost_impact._keyword_counter_word`). Word changes: `SELF_STATIC` -> `CONDITIONAL_SELF` on the OUT kinds, `ARRIVING` ->
`CHOSEN_ARM` / `NO_CELL`, `KEYWORD_COUNTER` -> `PROTECTION_WORD` / `NO_COLUMN` / `REPEATED_KEYWORD`.

### Fix round 1 (the review's NOT YET; G313, G317; `impact/quick-pass/q3/fix1/`)

- F1 / G313.1: Essence Channeler, Voice of the Blessed and Vadmir, New Blood fell from 3.578 to 1.31
  because the new static became the main effect that capped their unrated +1/+1 counter trigger.
  Now both are read: 4.889, 4.889, 4.942 on limited (base 3.578 plus the static's 1.311 / 1.364).
  `monotone.py`: no card is below its `4db44aff6` figure except the two G317 cards below.
- OUT in the shared `quick_pass.admits` (G313.2, .3, .6; new `out` keys `HasCityBlessing`,
  `CompletedADungeon`, `land_subtype`, `combat_step`; `reads.condition_reads` also reads an opponent's
  `ControlledByEachPlayer`, an `OnlyIfQuantity` on an opponent's loss of life, and `IsPresent` of a
  filter with no controller): Rankle, Pitiless Trickster; Vampire Socialite; Knight of Grace and
  Knight of Malice ("any player controls"); Snubhorn Sentry and Skymarcher Aspirant (the city's
  blessing, ten permanents, CR 702.131a-b: the high-threshold word); Cloister Gargoyle (a completed
  dungeon: the type-match word, which does not fit a dungeon) and Gatebreaker Ram (a Gate count, CR
  205.3i): the type-match word; "as long as it's attacking / blocking" on a lasting static, the positive
  form only ("unless it's attacking or blocking" is a negation and is read as before: Tromokratis,
  Intrepid Ace, Tadeas; G324 F1; no played card reads it: Adanto Vanguard crosses no band). A filter on
  the source's own attached object ("enchanted land is a basic Mountain": Goblin Caves, Goblin Shrine)
  is never an opponent's state (G324 F2).
  Timber Paladin's exclusive arms are LEFT AS THEY WERE (weight 0): the tree marks no exclusive arm
  (two links, each a bare threshold read), backlog.
- G317: Nadaar, Selfless Paladin (a completed dungeon; 2.386 to 0 on limited, type-match word) and
  Tendershoot Dryad (the city's blessing; 0.0122 to 0, high-threshold word) are batch 1's ANTHEM readings
  of the same typed conditions: one rule a condition, whichever row reads it. They are not a breach of
  "no figure falls": that check is about a number falling because MORE of the card is read. They are
  listed apart, by name, with the brief's expected cards above; Protection and mana readings: none move.
- G313.4: the 7 cards with a conditional haste on themselves (Djeru and Hazoret, Fireblade Charger,
  Gastal Thrillseeker, Ghitu Lavarunner, Goblin Tomb Raider, Óin the Brave, Rankle) lose their life part
  and nothing else of theirs moves (Rankle's static is OUT whole).
- G313.5: Abigale, Eloquent First-Year (a keyword counter in a unit that makes the creature lose all
  abilities; its target is often an opponent's): unsized with `LOSES_ABILITIES`.
- G313.7, disclosed (BEFORE 7, 8).

### The census (played pool; `impact/quick-pass/q3/build-census.txt` on `4db44aff6` for the build,
`fix1/census2.txt` for the fix round against `d6c54b91b`)

Build, against `4db44aff6`: only the boost family moves: on each board 246 of 4,780 cells differ on
142 cards, 99 gained, 0 lost, 13 status changes, 171 word changes (the order's counts; the reviewer
read Q3.2 as 23 links on 15 cards and Q3.3 as 8 cards: the base had moved). Fix round, against
`d6c54b91b`: only boosts, 40 cells a board on 20 cards: 3 rise (item 1), 10 go OUT with a word
(Rankle, Vampire Socialite, Knight of Grace, Knight of Malice, Cloister Gargoyle, Gatebreaker Ram,
Snubhorn Sentry, Skymarcher Aspirant, and Nadaar and Tendershoot Dryad by G317), 6 lose their haste's
life part (item 3), 1 (Abigale) goes OUT (item 4). Coverage (PREDICTED, the gate confirms; the
reviewer's `cov.py` and a copied summary, `fix1/covsum.txt`, over the 143 cards whose boost output
changed): nonland cards newly covered +46, +0.308 points of play weight, 0 lost, all 46 by quick-pass
readings (the review's +50 / +0.394 was before the fixes); lands +0. Five cards change their covered
input from stated to quick: Beorn the Fierce, Donald Blake, Gift of the Viper, Kheru Goldkeeper, Wing It.

### Hand examples (`Q/hand.txt`; limited / Brawl / Commander)

Alpharael 1.214 / 1.061 / 1.029; Dragon's Rage Channeler 4.590 / 3.905 / 3.829; Boot Nipper 1.730 /
1.448 / 1.506; Renata 2.095 / 2.463 / 3.888; Grumgully, the Generous 1.812 / 2.170 / 3.218 (the
review's, `hand_vs_code.txt`). Fireblade Charger's life and Abigale's figure are no longer read
(G313.4, .5). The build's twelve mutations each fail a named test; the fix round's seven
(`fix1/mutations.txt`: items 1 to 4, a land subtype, and the two the review's R1 and R2 survived) each
fail a named test.

### Left out

A counted static on itself (batch Q6); a station tier's keyword (the tier's body is a slice of its
own); a haste grant to your creatures (no pinned figure holds the arriving bodies' power); a
granted riot (an exclusive choice, `CHOSEN_ARM`); a protective keyword counter; haste from
unearth, a return, a dies trigger, riot or a one-turn ability; a pump whose only keyword is haste
(batch Q2); a haste its own static gives it under a condition (G313.4); a keyword counter beside a loss
of all abilities (G313.5); the opponent's-state, city's-blessing, dungeon, land-subtype and combat-step
conditions (G313, G317). An unconditional static on itself reads STATED (decisions 29, 30), not quick.

### BEFORE ANYTHING READS THIS NUMBER

1. Every part is QUICK PASS.
2. "During your turn" reads the condition value 0.7 (G304): the true share lies between one over
   the players and one; HIGH on Commander.
3. `Board.arrivals` counts tokens and puts: Q3.3 reads high.
4. A condition the card grows into (its own counters, cards exiled with it, max speed, an enduring
   story: 16 cards, 0.168% of weight) reads 0.7 from its arrival turn: HIGH early (G291.8, G296.3, G313).
5. A repeated keyword counter on itself, station tiers, haste grants, riot and a conditional haste on
   itself are unsized.
6. No card prints a keyword its own static re-grants in the played set, so that branch has no test (backlog).
7. One ability placing several counters on one creature reads its BEST counter only: LOW (Gift of the
   Viper, Elspeth Resplendent, Kheru Goldkeeper, Qarsi Revenant; Abigale is now OUT).
8. A part's status turns quick pass even where the figure kept is the stated +1/+1 part (Kheru
   Goldkeeper, Donald Blake): conservative.
9. `CONDITIONAL_SELF` also names an admitted condition whose lifted reading is 0 (Briarbridge Tracker,
   Nesting Bot): the word misnames the reason (backlog).
10. One static whose two arms reach separate creatures keeps its better arm (Dion, Yuna, Sylvan
    Advocate): LOW by under 0.08 (G324).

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
