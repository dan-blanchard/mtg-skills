# phase-rs upstream issues (verified against v0.131.0)

Ready-to-post issue bodies generated from `docs/plans/phase-upstream-reports.md`, drafted against phase v0.118.0 and re-verified card by card against phase v0.131.0's own card-data (`card-data-v0.131.0.json`) after the pin bump of 2026-11-24. Nothing here has been posted. Each file: title as the `#` heading, the phase tag, the cards with oracle text from the local MTGJSON bulk, the trimmed face-record fragment phase emits (null/false/empty fields and the noise keys `kind`, `trigger_zones`, `damage_kind`, `sub_link`, `target_choice_timing` dropped; `…` marks an elided sub-tree), the expected structure, and why it matters. Where v0.131.0 added `metadata.confirmed_misparse` to a record, the file says so.

Numbering: `NN` is the report section; issues found after the report (25 on: the Arena game-log comparison, the graveyard-mirror follow-up, and 27 to 36 from the v0.131.0 pin bump) take the next number, and the table's last column names their source. Sections 12, 15, 16 and 24 hold several unrelated shapes, so they are split into letter-suffixed files (12a-d, 15a-i, 16a-b, 24a-j). Files are never renumbered: a number whose issue phase fixed is retired, not reused. Cards the report names only as "also" / "ledger" / "backlog, not re-checked" are mentioned in an issue's text as "the same shape appears on these cards, not re-quoted here"; Appendix A (ledger rows) and the "Not drafted" list are out of scope here.

## The rules of our own parser: `our-parser-rules.tsv`

One row a sentence pattern our code reads and phase's does not, or reads otherwise: the working list of what may be offered to phase, held to the code by `tests/mtg-utils/test_our_rules_are_listed.py` (its docstring says which new fixes it sees and which it does not). Nothing in it has been posted unless its state says `sent`.

**A row that names a check under `checked` stands only where somebody read phase's own record of the card and the fact is not in it.** An older fix with `-` there has not had that reading. A fact phase writes another way than we do, or that its engine works out from what it writes, is ours to read and gets no row. A mode phase names `Other("CantBeSacrificed")` or `Other("CantPlayLand")` is known to its engine too; one that repeats the sentence is a sentence nobody read.

- `wording` is the pattern in our own words. `ours` is the place in our code (under `mtg-utils/src/mtg_utils/`), or `none` for a sentence we have noted and do not read.
- `phase` is phase's file, line and function under `crates/phase-parser/src/parser/`, or `not traced`; its source of 2026-12-25 (commit 3c53be8) read as text, nothing in it run.
- `to_add` opens with what phase's own type definitions say: `form stands:`, `form new since v0.148.0:`, or `no form:` with the type that would hold it. An older fix has `-` until somebody has looked its form up in those definitions, not in what phase writes for other cards. 377 of the rows `to write up` name no form: nobody has looked up what phase's types hold for them, and such a row is no claim to phase yet.
- `cards` holds every card our parser changes by the rule, over all printed cards; for an older fix the ledger row's own cards, or some examples. The test sees the cards of the committed snapshot and no other: a card outside it is seen by a run over every printed card (the proof kit's).
- `checked` is the review that read the cards, or the vetting table here (`check-plan-door-2`: a check of phase's types, 2026-12-25). `replaced_by` is the planned rule of our parser that takes an older fix's place. `text` is the draft in this folder, or the issue as filed, ours or another's. Every draft here and every issue of `filed/` stands in the `text` of a row, so there is no second table to look into.
- `state` is one of: `held`, `to write up`, `checked on phase's newest`, `shown to the owner`, `sent`, `phase reads it`. The last is for what phase has read since, and for the three drafts (15f, 20, 24h) that turned out to be ours.
- No cell is empty: `-` stands for nothing to say.

Left out is what is ours alone. The test names each such place with its reason:

- `NOT_PHASES`: the fixes of our own older card form, the marks for our own reads, and the fixes whose fact phase's record or engine holds. Seven of these fixes also read one card that phase does lose (Exile; Averna, the Chaos Bloom; Donna Noble; Cogwork Progenitor; Mimeofacture; Blade of the Swarm; Sigrid, God-Favored), and that sentence has its row.
- `shape_compat.py`, whole, with its canaries: it writes phase's newer forms the way our older reads want them, and blames phase for nothing. `CANARIES_OF_OUR_OWN` names the other canaries of this kind.
- The ledger rows that wait on our own links ("the links' frontier"), but for the five whose sentence phase does lose.

**The arms of `_analysis/tree_synthesis`.** Each finds a lane's words on a card whose tree has no concept for them. All 130 were sorted over the legal cards with phase v0.148.0: 41 find what phase's record holds (on none of their cards do the words stand in a sentence phase left as words, and one to three cards of each were read against the record), but for one card each of three, whose fact phase loses without saying so (Mimeofacture, Blade of the Swarm, Sigrid, God-Favored: each has its row), 17 fire on no card legal anywhere (nine of them read a token), and 72 also read a sentence phase leaves as words or loses, on some or all of their cards. The rows name the 72 and those three cards, one row a pattern, with examples: a sentence phase leaves as words is phase's own `Unimplemented`, and its count of them is longer than ours.

## Vetted for filing (2026-11-25, against v0.133.0)

Every draft and every backlog-listed phase misparse without a draft was re-checked against phase v0.133.0 (commit 890e1ee, newest release that day). The bar was the owner's: file only a bug in phase's parser that changes how the card's rules are applied, not one about how this repo reads phase's output.

On 2026-11-27 the owner widened the bar from the parser to phase as a whole: a real engine fault is in scope too, as long as it changes how a card plays and is not about our use of phase (the first candidate, Awaken the Maelstrom's destroy target never being announced, turned out on verification to be the fault another reporter's open issue phase-rs/phase #9579 already describes, so it was not filed and, by the owner's rule, not commented on; see `vetting-2026-11-27.md`).

Each card was checked in four places:

- its v0.133.0 record;
- phase's own support verdict, from the coverage export of the same build;
- phase's confirmed-misparse census (`crates/phase-ast/data/confirmed-misparses.toml`);
- its record at six older releases (v0.131.0 back to v0.66.0), for regressions.

Phase holds a card unsupported when it has any coverage gap:

- an `Unimplemented` node;
- an `Unknown` trigger mode;
- an `Unrecognized` or `Other` static;
- a swallowed-clause warning;
- an invalid `AddSubtype`;
- an unhandled resolver feature;
- a census stamp.

So a parked clause was filed only as a regression. A typed misparse the census already quotes was not filed.

**Outcome: 11 issues filed (6 on 2026-11-25, 3 on 2026-11-26, 2 on 2026-11-27)** as phase-rs/phase [#11359](https://github.com/phase-rs/phase/issues/11359) ("each other player" typed as each opponent), [#11360](https://github.com/phase-rs/phase/issues/11360) (type filters holding a non-subtype), [#11361](https://github.com/phase-rs/phase/issues/11361) (Variable Solutions), [#11362](https://github.com/phase-rs/phase/issues/11362) (Grim Reminder) and [#11363](https://github.com/phase-rs/phase/issues/11363) (Blood Lust), and from a second pass the same day [#11364](https://github.com/phase-rs/phase/issues/11364) (Territorial Strike), and from a third pass on 2026-11-26 against v0.134.0 [#11383](https://github.com/phase-rs/phase/issues/11383) ("each" / "all" regenerate and phase-out handled as one target), [#11384](https://github.com/phase-rs/phase/issues/11384) (Sunder the Gateway / Calix: an untargeted object announced as a target) and [#11385](https://github.com/phase-rs/phase/issues/11385) (Echo Chamber: "they control" typed as yours), whose table is `vetting-2026-11-26.md`, and from a fourth pass on 2026-11-27 over all 205 never-vetted workarounds [#11406](https://github.com/phase-rs/phase/issues/11406) (Bumi's Feast Lecture: the earthbend return bound to the Food token), whose table is `vetting-2026-11-27.md`, and the same day, from the Arena log comparison's new continuous-effect check, against v0.135.0 [#11414](https://github.com/phase-rs/phase/issues/11414) ("with / gain all creature types" granted as the Changeling keyword: Mutavault, Volatile Claws), recorded at the end of that file; the text as posted is in `filed/` (after an independent verification pass that dropped two of the first seven; see below). The full table, with every card kept or dropped and the reason, is `vetting-2026-11-25.md`.

| Draft | Verdict |
|---|---|
| 05 | SPLIT: Grim Reminder → `filed/04`; Chaos Mutation already in phase's census |
| 07 | NOT FILED: already flagged by phase. Can't Stay Away and Necromancy were staged, then dropped after verification (see below); the rest parked |
| 12b | FILE → `filed/03` (Variable Solutions, with draft 20's card) |
| 14 | SPLIT: Blood Lust → `filed/05`; Bestial Fury ours (the engine resolves `ParentTarget` to the blocked creature); the rest census or parked |
| 13 | NOT FILED: duplicate of phase-rs/phase#9648 (open) |
| 16a | NOT FILED: duplicate of phase-rs/phase#9087 and #7366 (open). The aftermath layout isn't mapped, so all 27 aftermath cards lack their second half |
| 15f, 20, 24h, 25 | NOT FILED: ours, not phase's. The engine builds Roles and the Vibranium mana ability from its token presets. Seek always uses its controller's library. A counterspell's "exile it instead" is applied as the counter's destination (CR 608.2c + 614.1a, issue #8762), so the spell never touches the graveyard |
| 03, 06, 07, 12a, 12c, 12d, 15a, 15c, 15d, 15h, 15i, 16b, 17, 19, 23, 24c, 24d, 28 | NOT FILED: already flagged by phase (census, or a coverage gap on that clause) |
| 02, 04, 08, 09, 11, 15b, 15e, 18, 21, 22, 24a, 24e, 24f, 24g, 24i, 24j, 26, 27, 29, 30, 31, 32, 33, 34, 35, 36 | NOT FILED: parked, not a regression. Earlier typings were missing or wrong, and phase now fails closed on them |

Two issues come from backlog rows with no draft:

- `filed/01`: "each other player" typed as each opponent. Phase now runs Two-Headed Giant, so a teammate is skipped.
- `filed/02`: type filters holding subtypes that don't exist (Depala, Broodwarden, On the Shoulders of Giants, Tetzin).

The "target opponent may" row is a duplicate of phase-rs/phase#7755 and #7767 (both open).

Dropped after verification, kept in `filed/not-filed/` with the reason at the top:

- **Can't Stay Away.** Phase's coverage export already flags the clause: the replacement node whose `source_text` is the whole first line reports `supported: false`, with the gap inside it.
- **Necromancy.** The demotion to `granter_reference_unreached` is deliberate and tested. `crates/engine/tests/integration/granted_ability_self_binding.rs`, test `self_grant_refused_name_demotes_its_grant`, asserts it. Open issue #7619 reports the typed version misbehaving. A tested fail-closed choice is not a regression.

The verification also took Syphon Soul out of `filed/01`: its `DamageEachPlayer` already counts a teammate.

The posting order below predates this vetting; the filing order is now `filed/01` to `filed/05`.

## Posting order

Ranked 2026-11-25 by the workaround code each draft retires on our side when phase fixes it: bridge-ledger rows, `retirement_canary` tests, and correction-layer rows or recovery tokens (`ranking.md` has every draft's count, what each attribution rests on, and which were verified in the code). "Strict" counts only a workaround whose card or exact shape the draft names. Where two drafts were close, the one phase does not already flag `confirmed_misparse` goes first. Drafts in parentheses are the same upstream fix: post them together.

| Order | Draft | Strict | What we delete when it is fixed |
|---|---|---|---|
| 1 | 11 (+ 24e) prevention and redirection parked | 6 | the `damage_redirect` and `counter_bonus` recovery tokens and their two canaries; ledger rows `prevention_shield_parse_failure`, `gated_prevention_parked`, `granted_unattach_prevention_parse_failure`; part of `reads.PARKED_PREVENTION_RESIDUES` |
| 2 | 02 (+ 30, 24i) trigger events parked as `mode.Unknown` | 6 | six ledger rows (Hero of Bretagard / Ranar, Nicanzil, Dream Devourer, The Fourth Doctor, Sacred Ground, Thrasher Brute); if phase types Unknown modes generally, also the `misparsed_shapes` Akiri row and its canary |
| 3 | 13 `affected` stamped `SelfRef` | 7 | `overlay_corrections`' can't-untap, self-animation and animated-object arms and their three canaries; ledger row `equipped_defender_attack_misread`. Lead with Hidden Guerrillas and Warmonger's Chariot: phase already flags the other four records |
| 4 | 08 (+ 07) `where X` bindings and the returns they swallow | 4 + 3 | the where-X recovery of connive / amass / investigate, the `devour` token, four cases of the resource canary; 07's three reanimation ledger rows |
| 5 | 15h a clause swallowed beside a typed effect | 4 | ledger rows for the ice-counter defender, Wakanda Forever!'s indestructible counter, and the two cloak rows |
| 6 | 14 (+ 24c, 28) anaphora bound to the wrong object | 5 | `overlay_corrections`' anaphoric-pump and fresh-tap-target arms, the Fatespinner skip, and their three canaries; 24c's flip `SelfRef` arm; 28's spell-`SelfRef` guards |
| 7 | 16a keyworded self-recursion, **split in two first** | 2 | the keyword half: `theme_presets.SELF_RECURRING_KEYWORD_GAPS` and its canary, `energy_unearth_parked`. The aftermath half ("Dawn has no face record") is a different fix worth its own issue: seven `missing_face` ledger rows and their canary |
| 8 | 15c (+ 15a, 15b, 15d) a keyword dropped from a typed body | 4 + 2 | everything in `dropped_keywords` but the Role arm, `recovery._partly_read_grant`, five canaries. 15b retires nothing without 15a |
| 9 | 15f a Role token has no ability | 4 | `dropped_keywords._role_grants` and its canary; ledger rows `role_attach_parked`, `monster_role_trample_parked` |
| 10 | 25 (+ 26) "exile it instead" of the graveyard | 3 + 2 | the `misparsed_shapes` exile-instead row and its two canaries (23 cards); 26's `exile_instead` token and its canary |

Next: 09 with 36 (they share `recovery._peeled_subject`), 15e, 19, 18 with 32 (the `self_discount` token), 03 with 35 and 27 (the "this way" tracked set), then 12a, 12c, 12d and 17 (two strict each), and 12b with 20 (both Variable Solutions).

Pure reports, which retire nothing on our side: 16b, 20, 21, 23, 24f, 24h, 24i, 27, 29, 30, 34 (and 15b alone).

## Issues

| File | Title | Cards | Report section |
|---|---|---|---|
| 02-unknown-trigger-modes.md | Trigger events phase can't type are parked as `mode.Unknown` | Eye of Singularity, Ranar (fragments); Nicanzil, Dream Devourer, Sacred Ground, Thrasher Brute, The Fourth Doctor, Hero of Bretagard (listed) | 2 |
| 03-tracked-set-unbound.md | Tracked set lost or unbound | Cleansing Meditation (now parked), Skyclave Shade, Ichor Aberration | 3 |
| 04-unless-pays.md | "Unless any player pays" on a placeholder | Rhystic Tutor (control: Geistlight Snare) | 4 |
| 05-reveal-only-search.md | Reveal-only search typed as a move to hand | Grim Reminder, Chaos Mutation | 5 |
| 06-quoted-granted-abilities.md | Quoted/granted abilities dropped, parked or mistyped | Frodo Sauron's Bane, Nicol Bolas Dragon-God, Forgeborn Phoenix | 6 |
| 07-graveyard-returns-parked.md | Returns from the graveyard parked or lost | Custodi Soulcaller, Venerable Warsinger, All Hallow's Eve, Necromancy, Can't Stay Away | 7 |
| 08-where-x-binding.md | `where X is ...` residue swallows the effect | Mask of the Schemer, Officious Interrogation, Thromok | 8 |
| 09-unparsed-quantity.md | "equal to ..." clauses parked as `unparsed_quantity` | Within Range, Soulblast, Overclocked Electromancer, Tar Fiend, Notorious Throng | 9 |
| 11-damage-prevention-redirection.md | Prevention/redirection parked | Treacherous Link, Prairie Dog (fragments); Well-Laid Plans, Camel, Forcefield (listed); control: Light of Sanction | 11 |
| 12a-that-player-controls-stamped-you.md | "that player controls" stamped `controller: You` | Delirium, Mana Web, Devastating Mastery; Teferi Temporal Pilgrim (now parked) | 12a |
| 12b-edict-actor-dropped.md | "Each opponent sacrifices" has no player | Variable Solutions | 12b |
| 12c-payer-chooser-stamped-controller.md | Payer/chooser stamped `Controller` | Fraying Line, Worms of the Earth | 12c |
| 12d-graveyard-exile-no-owner.md | Graveyard exile with no owner | Rooting Moloch, Grime Gorger, Skullsnatcher | 12d |
| 13-static-affected-selfref.md | `affected` stamped `SelfRef`/`TriggeringSource` for another object | Hidden Guerrillas, Warmonger's Chariot (fragments); Mesmerizing Benthid, Tsabo's Web, Alacrian Armory, Animate Artifact (listed) | 13 |
| 14-anaphora-misbound.md | Anaphora bound to the wrong object | Bestial Fury, Blood Lust, Stunning Shot (fragments); Six-Sided Die, Fatespinner (listed) | 14 |
| 15a-grant-dropped-from-static-modifications.md | Keyword grant left out of modifications | Chariot of the Sun, Valkyrie's Call | 15 |
| 15b-unrecognized-condition-swallows-grants.md | Clause chain collapses into an `Unrecognized` condition | Tek | 15 |
| 15c-copy-exception-keyword-dropped.md | Copy exception keyword dropped / read as subtype | Irenicus's Vile Duplication, Will of the Temur | 15 |
| 15d-pump-grant-dropped.md | Pump's keyword grant dropped | Tromp the Domains | 15 |
| 15e-grant-or-token-parked-as-unimplemented.md | Grant / keyword counter / token parked | Reaper of Night, Inventive Wingsmith, Genku Future Shaper | 15 |
| 15f-role-token-ability-missing.md | Role token has no ability | Monstrous Rage | 15 |
| 15h-grant-swallowed-beside-typed-effect.md | Clause swallowed beside a typed effect | Woolly Razorback, Wakanda Forever!, Hide in Plain Sight | 15 |
| 15i-keyword-lost-from-token-or-zone-owner-dropped.md | Token keyword, suspect, zone owner dropped | Furygale Flocking, Case of the Stashed Skeleton, Soovril | 15 |
| 16a-keyworded-self-recursion-dropped.md | Recover/unearth/mayhem/aftermath not typed | Garza's Assassin, Salvation Colossus, Oscorp Industries, Dusk // Dawn | 16 |
| 16b-this-card-from-graveyard-typed-as-any-card.md | "this card" from graveyard typed as any card / wrong zone | Sproutback Trudge, Syrix, Worldheart Phoenix, Nether Shadow | 16 |
| 17-blocking-restriction-and-spell-target-constraint.md | Typeless blocker filter; "with one or more targets" dropped | Glorfindel Dauntless Rescuer, Wyll's Reversal | 17 |
| 18-second-sentences-and-reflexive-effects.md | Second sentences, restrictions, reflexive effects parked | Geistlight Snare, Blackmail, Mana Clash, Even the Odds, Turtles Forever, Ludevic | 18 |
| 19-condition-or-qualifier-dropped.md | Condition/qualifier dropped | Phyrexian Unlife, Eye of Singularity, Herald of Vengeance | 19 |
| 20-seek-has-no-player.md | `Seek` has no player | Variable Solutions | 20 |
| 21-unimplemented-residue-census.md | Census of `Unimplemented` classes (by class) | exemplars per class | 21 |
| 22-mana-spending-restrictions-and-foretell.md | Spend-only restrictions and foretell clauses parked | Karfell Harbinger, Ethereal Valkyrie | 22 |
| 23-as-though-flash-permission-typed-as-cast.md | "as though it had flash" permission as one-shot cast / parked | Rootwater Shaman, Aluren | 23 |
| 24a-malik-secret-choice-edict.md | Secret simultaneous choice parked | Malik, Grim Manipulator | 24 |
| 24c-orcish-captain-flip-outcome-it.md | Flip outcome "it" stamped `SelfRef` | Orcish Captain | 24 |
| 24d-split-coin-flip.md | One flip typed as two | Desperate Gambit, Goblin Kites, Fickle Efreet | 24 |
| 24e-prevention-residues.md | Prevention clauses parked | Dark Sphere, Torrent of Lava, Blinding Powder | 24 |
| 24f-craft-with-two-that-share-a-card-type.md | Craft with a shared-type material parked | Eye of Ojer Taq | 24 |
| 24g-loses-defender-trigger.md | "loses defender and gains trample" parked | Guardian of the Ages | 24 |
| 24h-vibranium-token-no-mana-ability.md | Vibranium token has no mana ability | Shuri's Fabricator (and four other makers) | 24 |
| 24i-kaust-face-up-combat-damage-unknown-mode.md | Face-up-this-turn combat-damage trigger is an `Unknown` mode | Kaust, Eyes of the Glade | 24 (triage pass) |
| 24j-mirrormind-crown-token-copy-replacement-parked.md | Token-copy replacement parked as `as_long_as_gate` | Mirrormind Crown | 24 (triage pass) |
| 25-countered-spell-exiled-instead-typed-from-graveyard.md | "Exile it instead" of the graveyard typed as a move out of the graveyard | Dissipate (control: Memory Lapse); 20 more listed; the cast-trigger form: Goliath Daydreamer, Gandalf of the Secret Fire | Arena log comparison, 2026-11-09 |
| 26-mana-spend-rider-exile-instead-parked.md | A mana rider exiling the spell it pays for parked as `Unimplemented` | Forger's Foundry (control: Primal Wellspring) | the graveyard-mirror follow-up, 2026-11-09 |
| 27-danse-macabre-non-targeting-return-multi-target.md | Non-targeting "return up to two" carries a `multi_target`; the d20 returns parked | Danse Macabre | v0.131.0 pin bump |
| 28-emergent-sequence-counter-on-selfref.md | "Put a +1/+1 counter on it" bound to the sorcery | Emergent Sequence | v0.131.0 pin bump |
| 29-veiling-oddity-cant-be-blocked-broadcast-parked.md | "creatures can't be blocked this turn" parked as `broadcast_static_mode_live_set` | Veiling Oddity | v0.131.0 pin bump |
| 30-tenuous-truce-attack-trigger-unknown-modes.md | Compound attack trigger split into two `Unknown` modes | Tenuous Truce | v0.131.0 pin bump |
| 31-qualified-cant-be-targeted-parked-as-other.md | "can't be the target of [some] spells" parked as `mode: {Other: text}` | Fiendslayer Paladin, Dense Foliage, Tomik (fragments); 17 more listed; the spell form: Autumn's Veil, Display of Dominance | v0.131.0 pin bump |
| 32-per-count-cost-reduction-parked.md | A cost change "for each [count]" parked as `static_structure` | Battlefield Thaumaturge, Thrasta (fragments); 8 more listed | v0.131.0 pin bump |
| 33-damage-to-creatures-and-players-parked.md | Damage to a player and their creatures in one clause parked | Disorder, Incite Rebellion, Mob Verdict | v0.131.0 pin bump |
| 34-thought-dissector-compound-reveal-until.md | Reveal-until with two stop conditions parked as `compound_reveal_until` | Thought Dissector | v0.131.0 pin bump |
| 35-this-way-set-reference-parked.md | A clause over the cards chosen or moved "this way" parked | Revivify, Raiding Party (fragments); 14 more listed (Starfall Invocation fixed in v0.133.0) | v0.131.0 pin bump |
| 36-revealed-hand-discard-parked.md | "Reveals their hand and discards all … cards": the discard parked, its player cut | Persecute, Mind Extraction (fragments); 9 more listed (Amnesia, Shatter Assumptions, Trapfinder's Trick, Tsabo's Decree fixed in v0.133.0) | v0.131.0 pin bump |

## Fixed at v0.133.0

Found by the pin bump of 2026-11-25 (every drafted card whose v0.133.0 record changed; the other drafts were not re-verified card by card). Fixed in v0.133.0 and removed from the drafts' card lists, each draft saying so: 36's Amnesia and Shatter Assumptions (two of its three fragments; Persecute and Mind Extraction are its fragments now, quoted from v0.133.0), Trapfinder's Trick and Tsabo's Decree; 35's Starfall Invocation. Retired on our side: Immortal Obligation's `attack_you_parse_failure` ledger pin (not a drafted card). See `../phase-upstream-reports.md`, "Fixed at v0.133.0".

## Fixed at v0.131.0

Deleted, every card fixed: 01 (Disa the Restless), 10 (Boxing Ring), 24b (Battle-Scarred Goblin, Fire Juggler). Trimmed, the fixed cards removed and named in the file: 04 (Rune Snag), 11 (Light of Sanction, Ironscale Hydra), 12b (Undercity Plague, Priest of Forgotten Gods), 13 (Canopy Cover), 14 (Ojutai Exemplars). See `../phase-upstream-reports.md`, "Fixed at v0.131.0".

## Not reproduced at v0.118.0

- **15g (Crashing Tide, Graveyard Shift, Mutual Destruction, Take for a Ride).** Phase types the conditional own-spell flash as a record-level `casting_options: [{"kind": "AsThoughHadFlash", "condition": {...}}]` (Crashing Tide: Merfolk you control `>= 1`; Graveyard Shift: distinct mana values in your graveyard `>= 5`; Mutual Destruction: a permanent with Flash `>= 1`; Take for a Ride: crimes committed `>= 1`). Supernatural Rescue's line is a `Continuous` static `AddKeyword Flash`. Not a phase defect. *Corrects report section 15, bullet "A spell's conditional flash dropped" (delete it; the "Also" list there is wrong too).*
- **Necromancy's flash.** The record has `casting_options: [{"kind": "AsThoughHadFlash"}]`, and the ETB sacrifice trigger carries a `CastTimingPermission AsThoughHadFlash` condition. The flash permission is typed; the main ability is still parked (issue 07). *Corrects report section 23, first sentence ("leaves no flash permission") and the Necromancy half of its Expected; section 7's Necromancy text stands.*
- **Liliana's Talent.** Typed: a `Continuous` static on `Typed[Planeswalker] + EnchantedBy` with a `GrantAbility` whose cost is `Loyalty -8` and effect `ChangeZoneAll` Graveyard->Battlefield for creatures (`enters_under: You`). *Corrects report section 6 (first example) and the "Also" mention of it in section 7.*
- **Torpid Moloch.** Typed as `GenericEffect` / `RemoveKeyword Defender` until end of turn (Guardian of the Ages is still parked: issue 24g). *Corrects report section 24, the Guardian of the Ages / Torpid Moloch bullet.*
- **Skyclave Apparition.** The `Token` has `owner: Controller` but also `player_scope: {"type": "OwnersOfCardsExiledBySource"}`, which types the exiled card's owner as the maker. The gap is in our read. *Corrects report section 24, the Skyclave Apparition bullet (move it to "Not a phase defect").*

## Findings beyond the report

- Disa the Restless's second trigger ("create a Tarmogoyf token") is still `Unimplemented unparsed_verb_arguments` at v0.131.0; issue 01, which noted it, is deleted because its subject (the first trigger) is fixed.
- Section 11's regression is over: Light of Sanction was a `DamageDone` replacement with `shield_kind: {Prevention: {amount: All}}` at v0.86.0, a `replacement_structure` residue at v0.94.0 through v0.118.0, and is typed again at v0.131.0 (issue 11 uses it as the control).
- Report section 16 says Dusk's "Aftermath keyword is absent"; more precisely, `Aftermath` has no keyword in the card-data and Dawn has no face record. Dusk // Dawn has a phase record for the `Dusk` face only; none for `Dawn` (issue 16a; unchanged at v0.131.0).
- Counts in issue 21 are over the whole card-data file (3,073 records with any `Unimplemented`; 299 with an `Unknown` trigger mode), and the commander-legal figures in the issues use each record's own `legalities` (1,742 / 167 at v0.131.0).
- Many v0.131.0 records carry `metadata.confirmed_misparse` (`wrong_player`, `wrong_object`, `dropped_qualifier`, `missing_effect`, …): phase now flags several of the drafted cards itself, and several clauses v0.118.0 typed with a qualifier dropped now fail closed (issues 31 to 35).
