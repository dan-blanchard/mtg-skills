## Amendment, 2026-12-14: four targeted shrinks get their links

Four real targeted shrinks had no toughness-reduction link, so they fell out of the
`removal` preset's toughness arm (the 60-card interaction count, the amendment "the
removal preset's toughness arm reads its view"; the owner's "Merge now, fix next"): Dark
Salvation, Foul Renewal, Death's Approach and Attempted Murder. Each now has its link,
fixed once for its shape in the correction layer (`misparsed_shapes`, through the shared
clause grammar), and each amount read by the existing reading, a kill of no fixed size.
The first build stopped on Attempted Murder, whose amount no reading of the code covered;
the coordinator's G141 settled it (below), and its row followed (23798e84). Outputs: `~/mtg/tuner-work/cause-graph/impact/four-shrinks/` (card
texts from `proof-kit card`, rule texts from `rules-lookup` on the 2026-06-19 rules file;
`scan_shapes.py` → `scan_shapes.txt`, the raw card-data census of each shape;
`probe_trees.py`, `probe_raw.py`; the census `census.py` → `census-<sha>.json`, run on
scratch archives of main f1ebf68e and of 55fa5686, `analyse.py` → `census-55fa5686.txt`,
`numbers.py` → `numbers-<sha>.json`; `hand.py` → `hand.txt`; `attempted_murder.py` →
`attempted-murder.txt`; `odd_offers.py` → `odd-offers.txt`; `mutations.txt`; the pytest
outputs; the quick comparison and the standing checks).

### The rules

- CR 704.5f: "If a creature has toughness 0 or less, it's put into its owner's graveyard.
  Regeneration can't replace this event."
- CR 302.4: "Power and toughness are characteristics only creatures have."
- CR 613.4c: "Layer 7c: Effects and counters that modify power and/or toughness (but
  don't set power and/or toughness to a specific number or value) are applied."
- CR 115.1b: "Aura spells are always targeted. ... An Aura permanent doesn't target
  anything; only the spell is targeted."
- CR 107.3a: an X in a spell's mana cost "the controller of that spell or ability chooses
  and announces the value of X as part of casting the spell".
- CR 706.1, 706.2: "An effect that instructs a player to roll a die will specify what kind
  of die to roll and how many of those dice to roll." "After the roll, the number
  indicated on the top face of the die before any modifiers is the natural result."

### Each card: the cause and the fix

1. **Foul Renewal** ("Return target creature card from your graveyard to your hand.
   Target creature gets -X/-X until end of turn, where X is the toughness of the card
   returned this way."). Phase types the return and parks the second sentence as an
   `Unimplemented` `where_x_binding` residue holding only "where X is …": the pump is
   dropped. The parked-pump row (`_parked_pump`, the row "A pump phase parks") reads such
   a residue's sentence by `clause_grammar.parked_pump`, whose subject read
   (`_pump_subject`) took "~", "it", "those creatures", an attached creature or a group,
   never a targeted creature, so it left the residue. Fix: `parked_pump` also reads a
   targeted creature (`clause_grammar.target_subject`, the read `split_pump` already
   used, factored out), and the row writes it as a `Pump` on a `Typed` creature, phase's
   form for "Target creature gets -X/+X until end of turn" (Belbe's Armor), "up to one"
   as the body's `multi_target` (`_sub_body`'s form). Layer: `misparsed_shapes` through
   the shared clause grammar; canary `test_parked_targeted_pump_canary`.
2. **Death's Approach** ("Enchant creature / Enchanted creature gets -X/-X, where X is
   the number of creature cards in its controller's graveyard."). Phase's static parser
   fails on the line: an `Unimplemented` `static_structure` ability with the recovery
   stage's concept `debuff` and no route (`deaths.RECOVERED_ROUTES` has none for it), so
   no static and no link. The parked-pump row skips it on purpose (a pump with no
   duration is a static's line). Phase has no quantity for a count in the enchanted
   creature's controller's graveyard (the `ZoneCardCount` scopes are `Controller`, `All`,
   `Owner`, `ScopedPlayer`, `Opponents`, `SourceChosenPlayer`; no static in the card-data
   uses a `Variable`). Fix: a new row, `_parked_static_pump`, for a `static_structure`
   line the grammar reads as a pump of the attached creature by an X and nothing more
   (`clause_grammar.static_pump_line`: the line opens on its subject, no duration, no
   condition, no grant, at least one amount the X), written as Fear of Death's typed
   static ("Enchanted creature gets -X/-0, where X is the number of cards in your
   graveyard": `Continuous` on the `EnchantedBy` creature, an `AddDynamicPower` of the
   count negative as a `Multiply` by -1, no modification for the 0), the X the bare
   `Ref` `Variable` X phase writes where it leaves an X unresolved ("Roll X six-sided
   dice"), its binding unread as the parked-pump row leaves one. Layer: `misparsed_shapes`
   through the shared clause grammar; canary `test_parked_static_pump_canary`.
3. **Dark Salvation** ("Target player creates X 2/2 black Zombie creature tokens, then up
   to one target creature gets -1/-1 until end of turn for each Zombie that player
   controls."). Phase types the sentence as a `Pump` alone, its `target` a bare
   `Player`: the token clause and the creature target are dropped, and the link builder
   reads no creature on a player (CR 302.4). The only such `Pump` in phase v0.133.0's
   card-data. Fix: a new row, `_player_target_pumps`, writes the pump's own subject, read
   off its sentence (`clause_grammar.pumped_subject`: the one pump's subject, read as
   `split_pump` reads one), as its target, "up to one" as the body's `multi_target`.
   Layer: `misparsed_shapes` through the shared clause grammar; canary
   `test_player_target_pump_canary`. The token clause stays dropped (below).
4. **Attempted Murder** ("Choose target creature. Roll X six-sided dice. For each even
   result, put two -1/-1 counters on that creature. For each odd result, create a 1/2
   blue Bird creature token with flying named Storm Crow."). Phase types the
   `TargetOnly` and the `RollDie` (count the `Variable` X, no results) and parks both
   "For each … result" clauses as `unparsed_quantity` residues; the recovery stage reads
   the first as `place_counter`, which has no route. Phase has no form for a count of
   results over X dice (no `RollDie` in the card-data has results with a count other than
   one). Fix (G141, 23798e84): a new row, `_die_result_counters`, for an
   `unparsed_quantity` residue right after a `RollDie` typed with no results, in a chain
   that names an object before it, whose clause the grammar reads as counters on "that
   creature" for each even or odd result and nothing more
   (`clause_grammar.die_result_counters`), written as a `PutCounter` of that kind on the
   `ParentTarget` (phase's "that creature" after its `TargetOnly`), its count the dice's
   own count copied from the roll (the bare `Variable` X; the parity and the counters a
   result puts unread). The only such residue in the card-data (Clown Car's "on ~" and
   Icing Manipulator's "on a creature of your choice", Un-cards, are not read). The Storm
   Crow half stays parked. Layer: `misparsed_shapes` through the shared clause grammar;
   canary `test_die_result_counters_canary`.

**Retribution**, beside them: its links today are one, the -1/-1 counter on "the other"
(`PutCounter` on phase's `TrackedSet`, `route` shrink, `reach` one, `whose` either,
`amount` 1, `targeted` false); its sacrifice half is a parked `unparsed_verb_arguments`
residue with no link. The counter is read: a fixed -1 at the board's toughness table,
0.4875 opposing creatures on Commander (0.3196 limited, 0.4048 Brawl), in each removal
row, out of the toughness arm (untargeted). Unchanged by this slice.

### The amounts, as the existing rules read them

No new reading. Each new link has no fixed `amount`, so a use takes any creature
(`Board.killable(None)` → `unsized` 1.00, E15 corrected); for a single target the three
existing ways a link carries such an amount (`chosen_amount`, `counted_amount`, none)
read the same number, and none is a board count:

- Foul Renewal: the X the row writes is `Variable` "-X", so the link carries
  `chosen_amount` (an X its player picks: `_READ_COUNTS` holds `Variable`, as Toxic
  Deluge's "-X/-X"); the card returned is one its player picks to fit. Unsized.
- Death's Approach: a static's counted -X is read by `_static_amount`, which gives no
  amount where any part is counted (Quag Sickness's "-1/-1 for each Swamp you control"
  is read so on main); static links carry neither `counts` nor `counted_amount`. No board
  carries a count of an opponent's graveyard (`mana._counts`: creatures, lands, a tribe,
  their cards in hand, power, devotion, colours). Unsized.
- Attempted Murder: the count is the dice's `Variable` X (`amount_x`; a `PutCounter`'s
  count is no `amount` / `toughness` / `power` field the count reads look at), so no
  fixed amount: a kill of no fixed size (G141, reading A).
- Dark Salvation: the toughness is a `Quantity` counting Zombies the target player
  controls; `deaths._resource_count` reads an `ObjectCount` as counted only where its
  controller is you (or it counts attackers), so this is no such count (as a count of
  every creature on the battlefield is not: Chain Reaction): no `counts`, no
  `counted_amount`. Unsized.

### The census (every card the bulk holds once, 35,447; main f1ebf68e against 55fa5686)

`census-55fa5686.txt`. Corrected phase records moved on 7 cards, leave links on 5, the
toughness arm on 5, signal idents on 6, the `removal|you|` lane on none (the `removal`
key's view takes no `Pump` or static shrink of one creature: the backlog's note on the
key stands), and no error either side.

- Links gained (each one shrink link, none lost): Dark Salvation (`Pump`, targeted, spell),
  Foul Renewal (`Pump`, targeted, `chosen_amount`), Death's Approach (`AddToughness`,
  static, `on_host`), and two cards legal nowhere: Guest List and When Fluffy Bunnies
  Attack (Un-cards: a targeted "-X/-X until end of turn, where X is …", the Foul Renewal
  shape; Guest List's on a Contraption's crank trigger). No card gains a shrink link it
  should not have: each of the five lowers a target's or its enchanted creature's
  toughness by its text.
- Records moved with no link: Disturbing Conversion ("Enchanted creature gets -X/-0,
  where X is the number of cards in its controller's graveyard": a static of power alone,
  no shrink, no ident moved) and Hapato's Might (legal nowhere; "Target creature gets
  +X/+0 …, where X is a number from 0 to 6 chosen at random", which gains
  `boosts_others|you|target_spell` and `own_target_spell|you|`).
- The toughness arm: the same five enter, none leaves; on legal cards, the three.
- Other idents: `crime_makers|you|` on Dark Salvation, Foul Renewal, Death's Approach
  and Guest List, When Fluffy Bunnies Attack (each now targets a creature an opponent
  may control: CR 700.13's crime, read by the crime lane off the target).
- The removal number and the rows (`numbers-<sha>.json`; theirs side, before 0 on every
  board): Dark Salvation 0.6842 limited, 0.6978 Brawl, 0.7697 Commander; Foul Renewal
  the same (both read at mana value 4: Dark Salvation's X at `costs.X_COST_VALUE`);
  Death's Approach 0.8057, 0.7984, 0.8148; each now in the removal row on every board,
  none in a wipe row. The two Un-cards likewise. No other card's number moved.

### The hand recomputation (`hand.py` → `hand.txt`, Commander, theirs)

The inputs: the arrival table's Commander row for the card's class and mana value
(`data/arrival.json`, E29 v1.1, measured on limited and modelled with limited's hold for
Commander), summed over the board's turns; `kill_level` 0.915 a cast (E31, measured on
kill spells, carried to every timed delivery); `unsized` 1.00 (E15 corrected); a timed
single target is held until a creature is there (`Board.timed_takes` 1.0); no condition.

- Foul Renewal (removal class, mana value 4): 0.8413 × 0.915 × 1.00 × 1.0 = 0.7697;
  range [0.7620, 0.7774]; the code 0.7697, inside.
- Death's Approach (an Aura: the other-permanent class, mana value 1; timed on its host,
  counted once): 0.8905 × 0.915 × 1.00 × 1.0 = 0.8148; range [0.8067, 0.8230]; the code
  0.8148, inside. (The first run read the removal class's row by mistake, 0.7830, outside;
  the code's class is `other`, an enchantment.)

### Attempted Murder's amount: stopped, then settled by G141

The first build stopped on it. `attempted_murder.py` → `attempted-murder.txt`: the link
a typed targeted shrink sorcery of its class would have (Dark Salvation's, its amount
replaced), on each board, theirs:

| | limited | Brawl | Commander |
|---|---:|---:|---:|
| A: a kill of no fixed size (`unsized`, as a picked X or a counted amount reads one target) | 0.6830 | 0.6846 | 0.7656 |
| B: the dice read out (X the cast turn's mana less 2, `with_x`'s reading floored; 2m counters with chance C(X, m)/2^X, each at the toughness table) | 0.5315 | 0.5914 | 0.6860 |

It read 0 and was in no removal row. The coordinator's G141: reading A, the existing
reading the other three take (its counters are counted off an X paid in mana through
dice; no new reading for one card).

The census of the row (`census.py` → `census-23798e84.json`, against the build before it,
`census-55fa5686.json`; `analyse.py` → `census-23798e84.txt`; `numbers.py` →
`numbers-g141-<sha>.json`): records, leave links, the toughness arm and idents move on
Attempted Murder alone (one targeted `PutCounter` shrink link, `crime_makers|you|`
gained, `removal|you|` unmoved), no error either side. Its number, theirs, 0 → 0.6830
limited, 0.6846 Brawl, 0.7656 Commander (reading A's figures to the digit); it enters the
removal row on every board, no wipe row, and the toughness arm.

### What stays known wrong

- Dark Salvation's token clause ("Target player creates X 2/2 black Zombie creature
  tokens") stays dropped: no token link and no body count, and its count's "that player"
  names a target player the tree no longer has.
- Attempted Murder: its count is the dice's X, its parity and two counters a result
  unread (a kill of no fixed size, G141); its Storm Crows stay parked (no token link).
- Death's Approach's X and Foul Renewal's X are unbound: a lane that read a static's or a
  pump's count would see the bare X.
- Retribution's sacrifice half has no link; its counter is untargeted (the toughness arm's
  backlog entry).

### Odd offers (settled by G141)

Settled by the coordinator's G141: Attempted Murder takes reading A; Foul Renewal and
Dark Salvation stay at the kill of no fixed size, the existing reading, as built. The
readings put (`odd_offers.py` → `odd-offers.txt`, theirs side):

- Foul Renewal's X is the toughness of a creature card its player picks from their own
  graveyard. As built, a picked X (a kill of any creature): 0.7697 Commander, 0.6978
  Brawl, 0.6842 limited. Or a sacrificed creature's toughness's reading
  (`toughness:mean`, Tip the Scales): 0.7198, 0.6078, 0.5690.
- Dark Salvation counts Zombies the target player controls, after that player makes X of
  them. As built, another player's count (a kill of any creature): 0.7697, 0.6978,
  0.6842. Or the target player is you and the count a tribe's (`tribe`, half your
  creatures; the X Zombies unread): 0.5512, 0.3942, 0.3314.
- Death's Approach counts creature cards in an opponent's graveyard, small early in a
  game. As built, a kill of any creature (0.8148 Commander); the number has no reading of
  an opponent's graveyard to offer the other side.

### The proof

- Tests (`63bd69ff`): `test_a_targeted_shrink_the_links_could_not_read_is_in` (the three:
  a shrink link that removes a target, no fixed amount, in the arm),
  `test_a_power_only_static_by_an_x_gains_no_shrink` (Disturbing Conversion), the three
  canaries, the grammar tests (`static_pump_line`, `pumped_subject`, `parked_pump` on a
  targeted subject); `test_flattened_boon_leaves_a_player_pump_alone` now asserts the pump
  stays a `Pump`. Mutations (`mutations.txt`): without the targeted subject, Foul
  Renewal's canary, grammar case and link test fail; without the static row, both
  static canaries and Death's Approach's link test; without the player-target row, its
  canary and Dark Salvation's link test; with a targeted parked pump typed `PumpAll`,
  Foul Renewal's canary and link test; with every side of a static pump read as the X,
  Disturbing Conversion's canary and look-alike test.
- Lint, format, `uvx ty check src/`; pytest under an empty HOME and cache: every
  `test_links_*.py`, `test_misparsed_shapes.py`, `test_theme_presets.py`,
  `test_removal_preset_toughness_arm.py` (5,180 passed, 965 skipped), and
  `test_roles.py`, `test_signal_keys_real_cards.py` from `deck-forge` (552 passed).
- G141's row (23798e84): Attempted Murder's case in the link test, its canary and the
  grammar test (`die_result_counters`: Attempted Murder's clause and a +1/+1 one read;
  "on ~", "on a creature of your choice" and a token clause not). Mutation 6
  (`mutations.txt`): without the row, its canary and link test fail. Pytest as below
  (5,187 passed, 965 skipped; `deck-forge` 552 passed). The quick comparison of 23798e84
  against the same baseline (`quick-23798e84-verdict.txt`): the movers are the six cards
  (the five of the 63bd69ff comparison below and Attempted Murder) and no others, lanes on those and Hapato's Might,
  0 of 300 sampled clean cards differ; need pages change only by the four legal cards
  entering; some of the entries (Attempted Murder's 28 "creatures that sacrificed", 2
  "exploited" and 3 "token maker consumers" pages, Dark Salvation's 7 "token maker
  consumers" pages, all at impact 0) are the kit's population: it dumps only cards with
  links, and these cards already met those pages by their idents on main
  (`quick-23798e84-need-pages.txt`: Attempted Murder 311 Commander pages, not
  Brawl-legal). The standing checks on 23798e84: PASS (40 PASS, 0 known fail, 0 fail; c
  PASS).
- The quick comparison of 63bd69ff against main's baseline (2fed03d2, f1ebf68e;
  `quick-63bd69ff-verdict.txt`): the movers are the census's and no others: `theirs`,
  `yours`, `events`, `removal_row` and label booleans on the five cards that gained a
  link, lanes on the six of the census (Hapato's Might the sixth), link facts on the
  five; 0 of 300 sampled clean cards differ in each format; the need pages that changed
  (284 of 503 on the Commander board, 173 of 342 on Historic Brawl's) changed by the
  three legal cards entering them, none leaving and no other card's value moving
  (`needdiff.py` → `quick-63bd69ff-need-pages.txt`: Dark Salvation 284 and 173 pages,
  Death's Approach 277 and 166, Foul Renewal 277 on Commander, not Brawl-legal). A quick
  dump is no merge proof: the coordinator's full dump is.
- The standing checks on 63bd69ff (`standing-checks-63bd69ff.txt`): PASS (a/b: 40 PASS,
  0 known fail, 0 fail; c: PASS).

### The independent review, the scoring run and the merge

- The review (`~/mtg/tuner-work/cause-graph/drafts/review-four-shrinks.md`, a fresh agent):
  MERGE AFTER TWO TEXT FIXES (applied above). Each of the four is a targeted shrink of a
  creature anyone may control (an Aura spell targets, CR 115.1b); each row keys on
  phase's structure and reads text only through the shared grammar; each canary asserts
  the misparse first; widening `parked_pump` changes trees on Foul Renewal and three
  cards legal nowhere; exactly six cards move and the four gain `crime_makers|you|` (CR
  700.13); both mutations fail named tests.
- Its hand recomputation, Attempted Murder on Commander: the share cast from the arrival
  row `removal|5`, 0.83676, times the kill level 0.915 = 0.7656, the code's number. Death
  Wind (0.7697) and Quag Sickness (0.7952), which this slice does not touch, already read
  an X or counted shrink as a kill of no fixed size.
- For the owner, told at the merge: Death's Approach reads 0.8148, above Murder's 0.7897
  (limited 0.8057 against 0.7247), though its X is often 0 early, as Quag Sickness does
  on main; Dark Salvation reads as a 4-mana Murder because the cost read counts `{X}{X}`
  as one X of 3 (code this slice does not touch; the backlog); Attempted Murder reads
  0.7656 by G141, not the 0.6860 of its dice read out.
- Scoring run N182 against N176 (the 55 precons): 0 changed pairs.
- The merge gate: ONE full dump of the head from main's checkout against main's baseline
  `2fed03d2…` (`~/mtg/tuner-work/cause-graph/impact/four-shrinks/dump-9321be83/`,
  `verdict-mine-9321be83.txt`): numbers, link facts and link values on the six cards and
  no others; lanes on seven (the six and Hapato's Might); card basics none; need pages
  318 on the Commander board and 173 on Historic Brawl's, changed only by these cards
  entering (the kit's population, above).

