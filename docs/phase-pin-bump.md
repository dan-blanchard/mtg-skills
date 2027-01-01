# Bumping the phase-rs pin: the triage guide

`bump-phase-pin <tag>` (ADR-0049) does the mechanical work: it edits the live pin sites
(dated history mentions survive), regenerates the Effect rosters and every artifact, and
writes `$MTG_SKILLS_CACHE_DIR/phase-bump/<tag>/report.md`. This guide covers what the
report leaves to a person. Work its sections top to bottom.

```bash
cd mtg-utils
uv run bump-phase-pin <tag>                 # the whole bump
uv run bump-phase-pin <tag> --from-step 6   # after a lane fix: rebuild + tree coverage + signal diff + graduation
uv run bump-phase-pin <tag> --install-phase # also move the cargo clone (playtesting only)
```

## Report sections

- **Impostor census.** Rows come classified: LIKELY IMPOSTOR (the record's text is
  another oracle id's face text, and the row names that card) or errata drift. A likely
  impostor whose (oracle id, exact text) is already in `_phase._IMPOSTOR_RECORDS` is
  marked "already recorded" and sorts after the new ones: it's dropped at ingestion, so
  it needs no decision. Decide each *new* LIKELY IMPOSTOR for `_IMPOSTOR_RECORDS`, keyed
  by (oracle id, exact text) so it retires itself. A **DEAD** row line means the
  upstream join was fixed *or flipped*: the Fast // Furious mis-join has changed
  direction between pins, so look for the flipped record before deleting the row.
  A meld result phase copies under one of its halves' oracle ids is not flagged:
  every consumer drops the copy (`build.is_meld_result_copy`). Until v0.133.0 a
  resumed run (every bump whose schema changes resumes at step 7) reported "none
  flagged" and a 0 → 0 roster, since the census and rosters were never carried
  over; they are kept in the report dir now (`early-<tag>.json`) and read back.
- **Slots of our own.** Where phase's types have no place for what a card says, our parser
  writes the fact into a slot of our own (`_card_ir/oracle/slots.py`; what each one says stands
  on `docs/plans/phase-upstream-issues/our-own-slots.md`). A slot ends the day phase can say the
  fact. Read three things against the rows of `SLOTS`:
  1. **Step 4 stops** with "phase says these facts itself now": a record of phase's holds the
     slot under our name.
  2. **The lines phase reads otherwise** (step 3): for every card of every slot in
     `tests/fixtures/slot_lines.json`, phase's old node and what is new on the card. Does the new
     node say the fact, by whatever name? Most changes do not (from v0.133.0 to v0.148.0, 18 of
     144 faces changed and none of them said a fact of ours): then the row of
     `slot_lines.json` gets the new node's sum (`open_lines.reading`), and nothing else moves.
  3. **The new members of all of phase's types** (step 2), a line a type: does one of them say
     the fact, alone or put together with others? No program sees this, and none sees phase
     write one of OUR names in a place no search of the row names: when the ways of searching
     were checked, five of nineteen made-up records lay in such places. So read the list for
     our names too.

  When phase says the fact: the rule writes phase's form, the reads that knew our name follow,
  and the row goes with its heading, its lines in `slot_lines.json` and its row's text in
  `our-parser-rules.tsv`. When the last row goes, `slots.py` goes.
- **Face records with no tree.** Step 7 strict-loads every phase face record after
  the record-level corrections (`trees.drifted_faces`: `branches`, `dropped_keywords`,
  `shape_compat`, `misparsed_shapes`). Phase's own records always load, since the
  mirror is generated from them, so a face that fails is a correction writing a node
  the mirror doesn't take, and the card keeps no tree and no signals. At v0.131.0 the
  `ClampMin` unwrap left Doran, Besieged by Time's `Difference` amount where its slot
  doesn't take it, which showed up only as one more lost card in the signal diff.
  Step 1 records the old pin's coverage (`trees-<old>.json` in the report dir) before
  it rewrites the pin, and step 7 **fails** on a card with fewer trees than it had
  then, or one new at this pin that is short. Cards that were as short at the old
  pin are listed without failing. After a correction-layer edit, the quickest
  check is `build-card-ir-crosswalk`'s "N drift-skipped": the compat Card applies
  the same corrections, so a non-zero count is a face this step would fail on
  (v0.133.0: a trial write-back put an `AddStaticMode` in a token copy's
  `additional_modifications`, which the mirror has no class for). With no
  baseline (no old card-data at step 1), every short card fails. The report is still written. Fix the correction and resume with
  `--from-step 7`; `--from-step 8` goes on without the check, and the final report still
  carries what step 7 last found (kept as `trees-<new>.json`). Healthy is an empty
  list: at v0.131.0 and v0.133.0 all 36,391 face records load (the records
  `build.group_by_oracle_id` keeps: v0.133.0's card-data holds 36,406, less 14
  meld-result copies and one known impostor).
- **Signal diff.** The "old" side is the signals index already on disk, so it is only
  a clean baseline if it was built at the commit you are bumping from. Signal-changing
  commits since its last build show up as phase changes (v0.104.0: 1,152
  `self_recurring` "gains" from a key added the same day). If in doubt, build a
  baseline first: a detached worktree at HEAD, a scratch `MTG_SKILLS_CACHE_DIR`
  symlinking the bulk files and the old `card-data-<old>.json`, then
  `build-card-ir-crosswalk` + `build-signals-index` there, and copy its
  `AllPrintings.json.signals.pkl` over the report directory's `signals-<old>.pkl`.
  Every lost card lands in exactly one bucket, the first that applies:
  1. **PINNED:** a test module, a theme-preset fixture or a bridge-ledger pin names the
     card (by full name or any face), the same sources the card snapshot is built from.
  2. **Dropped upstream:** the card had a phase record at the old tag and has none at
     the new one (e.g. the Alchemy A- cards MTGJSON removed when Arena did).
  3. **Variant churn:** the bulk holds several oracle ids under the name *and* the same
     name also gained the key, so the signal moved to a sibling printing (Un-set
     variants).
  4. **Needs verdict:** everything else.

  Dropped-upstream and variant-churn losses collapse to a count per key; they need no
  verdict. A gain is tagged [check] when phase parsed the card at both tags (a record
  at each), unless it's a multi-variant name that also lost the key. A card with no
  old signals still counts: phase parsed it, so a new key on it is a new read, not a
  newly parsed card (v0.94.0: Clash of Elements' `direct_damage`).
- **Needs a verdict.** Every PINNED and needs-verdict loss. Write a verdict for each
  into the commit message.
  - PINNED means the test suite decides: a failing pin is a regression, and a passing
    near-miss pin sanctions the loss. Don't overrule a pin by reading the card text. At
    v0.94.0 Phyrexian Arena's lost `lifegain_matters` looked like a false positive
    leaving, but the lane deliberately counts a draw-and-lose-life engine as wanting
    lifegain (pinned by `test_lifegain_broadened_draw_bleed_recovered`).
  - For a needs-verdict loss, diff the raw record: `card-data-<old>.json` vs
    `card-data-<new>.json` in `~/.cache/mtg-skills/phase/card-data/`. A histogram of a
    field's values across both files finds a rename fast. Residue-backed losses are
    bridge candidates (ADR-0048); silent ones are usually a shape rename a read must
    learn.
  - **A parked verb goes through recovery first.** When phase fails closed and parks a
    whole effect as a residue, the shared clause grammar usually still names its verb
    (it peels the "if …," prefix). Add the token to `recovery.ALLOWLIST` (ADR-0038).
    The seam, not the lane, reads the clause: `recovery.read_clause` decorates the
    recovered node's `scope`, `subject` (the `CLAUSE_MARKS`: self, yours/theirs,
    player recipient, target, mass …) and `zones`, so the lane's typed arm tests
    those fields. A missing fact is a new mark in `read_clause`, never a regex on
    `c.raw` in a lane. A compound clause recovers each instruction, and a granted
    body's residue is recovered where the shared granted walk reads it. Recovery only runs on `Unimplemented` nodes, so a phase fix
    retires it with no ledger row; the report's recovery fire counts flag a token
    or mark at 0. Corpus-check each new token's gains before keeping it. A ledger row
    is for what recovery can't express: a key that comes from the parked CONDITION
    (Bring Low's "+1/+1 counter" check, Tetsuo's "if it's equipped") or a verb the
    grammar doesn't tag, a compound clause's later verb included (Might Makes
    Right's "It gains haste", an additional combat phase).
- **Gains to check.** Each [check] gain is a candidate false positive. Don't fix a
  false positive with a guard that also drops cards the old index already had: that
  is a policy change, not a bump fix — list it for a decision instead. New wording in
  phase's newer MTGJSON is a common source (v0.94.0: base-P/T "become equal to" leaked
  into `toughness_combat` and `self_counter_grow`).
- **Graduation.** RETIRE-READY bridges and `retirement_canary` workarounds. Before
  deleting a row, confirm each pin still fires its key through `extract_signals`: at
  v0.86.0 Nimble Hobbit's gap closed upstream but the overlay didn't read the new shape.
  **Bridge reach** evaluates every row over the whole corpus and flags a DEAD row (fires
  on no card: stale pins, or a drifted gap and match). The rest is informational, split
  at 5% of the corpus:
  - A **narrow** gap (true on at most 5% of cards) is a residue or hollow-static read,
    so the cards where it holds but the match doesn't are near misses worth a look; up
    to five are sampled. Confirm the gap keys on the row's own clause.
  - A **wide** gap (true on more than 5%) is an absence read ("no typed sacrifice
    node") that holds on almost every card by design, so sampling its gap-only cards
    says nothing. Each gets one summary line (gap count, fires count) so no row is
    hidden; a wide gap only matters if its fires count moves unexpectedly.
- **Against Arena's game logs.** Step 10 reruns `arena-crosscheck` (ADR-0064) over the
  archived Arena games and lists every row whose verdict the new pin changed, old
  verdict then new. A row that moved to `agree`, or a strict check that now passes, is
  phase fixing a parse (retire its workaround, if it has one); one that moved away is a
  regression to check with `/rules-lawyer` before calling it phase's. A row can also
  move because the crosscheck itself, its ignore list or Arena's card database changed
  since the old report was saved, so read the commit log for those too. The section is
  missing when the machine has no archive or no Arena card database, and a note says so
  when there is no report for the old pin yet (every crosscheck run keeps one, so run
  `arena-crosscheck` before a bump to have a baseline).
- **Loose links.** A leave, death, card-draw, mana or body link with no terms record at its key
  raises `LookupError`, which nothing on the tuner's path catches (the owner's ruling of
  2026-12-04: it fails loudly). The regeneration steps build the signals index over the whole
  pool, which builds LEAVE links only: a loose leave link shows there; a loose card-draw, mana
  or body link shows only in `test_no_link_of_the_snapshot_is_loose`, on the snapshot's
  cards. Until a bump step walks every family over the pool (backlog), run that test after
  the snapshot is regenerated and fix the record's walk for any card it names before the
  bump lands.
- **Roster counts.** Step 4 rewrites the counts `tests/mtg-utils/test_card_ir_mirror.py`
  pins (its generated block: the Effect roster, zero-instance and observed variants,
  the tagged + struct mirror classes) from the rosters and the substrate fixtures; a
  count that drifts between bumps fails there.

## Fixing what the report finds

`data/open_lines.json` keys each line phase misreads on phase's whole reading of it: a row whose reading
changed finds nothing (its canary fails). Read the line again: right now, the row goes; still wrong, key it
anew (`_card_ir/open_lines.reading`). The last move did it by `impact/phase-0148/open_at_bump.py` beside the
measurements.

Follow the working conventions (`docs/dev/conventions.md`): check rules claims with `/rules-lawyer`, extend
the shared `_card_ir/crosswalk/` walks rather than copying them, and make every
workaround able to retire itself. When several parallel agents take the fixes, give each
an explicit set of files and tell them never to run the rebuild steps. Finish with
`--from-step 6`, then `/simplify` and `/code-review` before committing.

## Shape renames so far

Each has a comment at the read that learned it.

- **v0.66.0:** `Aggregate` → `PropertyAggregate{source: Objects}`; `DealDamage` →
  `EachSourceDealsDamage`; `SetTapState` → `PayCost{TapCreatures}`.
- **v0.86.0:** `TargetPlayer` → `TargetOpponent` for "target opponent"; self-blink return
  `TrackedSet` → `SelfRef`; `Unimplemented.name` head word → category; opponent-library
  `ChangeZone` → `ExileTop{Controller}` plus wrapper `player_scope`;
  `ParentTargetController` → `EventTargetController` off a trigger event; reflexive
  payment → `PayCost{OneOf}` + `WhenYouDo`; `PreventDamage` → `replacements[]` with
  `PreventionMinus`.
- **v0.94.0:** "Otherwise" branches → `else_ability`; d20 tables → `results[]` rows
  (the shared walk reads both, with every `ChooseOneOf` branch and vote outcome, via
  `reads.effect_child_items`; a signal resting only on another player's choice or a
  natural-20 row is served LOW off the certain records, `_card_ir.branches`; phase's
  misparsed branches live in that module's `BRANCH_MISREADS`); bare-recipient
  `LoseLife` after the "you draw N and lose M" errata; `ChooseAndSacrificeRest` +
  `player_scope` for keep-N wraths; `TrackedSet` "those creatures" grants; static
  prevention lines → `replacement_structure` residue (bridged).
- **v0.104.0:** `AdditionalPhase.phase` / `target` → a tagged `segment`
  (`Phase{Combat|Beginning|Ending}` / `Step{…}` / `CreatedPhase{…}`) + `recipient`
  (`reads.additional_phase_kind`); each meld result copied under every half's oracle
  id (`layout: meld`, `face_index: 1` — dropped in `build.group_by_oracle_id`);
  Thranduil's zone grant → `GrantAllActivatedAbilitiesOf` (`multipliers._grant_of`);
  Siege Behemoth's grant → an `AssignDamageAsThoughUnblocked` modification; "you
  and defending player each draw" → a `Draw{DefendingPlayer}`; an each-player
  `RevealHand` recipient `Any` → `Controller`; "that player" off a deals-damage
  trigger `TargetPlayer` → `TriggeringPlayer`; "a token or a land" → an `Or`
  sacrifice filter; keep-N "that player chooses" → `ScopedPlayer` under an `All`
  wrapper; a `LoyaltyAbilityActivated` trigger's activator typed on `valid_target`.
  Phase also fails closed far more often (#9392), parking whole effects as residues
  named for their shape: `unparsed_condition` (63 → 214), `put_counter_tail`,
  `attached_to_qualifier`, `granter_reference_unreached`, `perpetual_modify_pt`,
  and three source-role preventions read by name
  (`reads.PARKED_PREVENTION_RESIDUES`). The parked verbs go through the recovery
  stage: 15 new `ALLOWLIST` tokens (reanimate, place_counter, destroy, exile,
  gain_control, tap, untap, scry, spell_copy, counter_move, cast_from_zone, clone,
  sacrifice, mill, lose_game), decorated by `recovery.read_clause`. Ledger rows
  are kept for what recovery can't express (parked conditions, untagged verbs);
  what stayed lost (illegal cards, losses where the old read was itself wrong) is
  listed in the bump's commit message. The `ChooseOneOf` walk gap
  (backlog) also surfaced here.

- **v0.118.0:** `FlipCoin` / `FlipCoinUntilLose` → `FlipCoins{flips: Exactly{count} |
  UntilLoss}` (`reads.FLIP_COIN_TAGS`); a graveyard trigger's "put into your
  graveyard" `controller` → an `Owned{controller}` property (the new
  `_card_ir/shape_compat.py` copies the owner onto `controller` on the raw record,
  per zone-change clause — a rename too many reads key on; canary
  `test_graveyard_owner_controller_canary` fails once phase writes the controller
  again); "that player" `ParentTarget` in a player slot → `DeclaredPlayer{group}`
  (`reads.PLAYER_BACK_REFERENCES`, under `TARGETED_PLAYER_TAGS` and every
  player-tag set); "you and that player each …" → one effect on `ScopedPlayer`
  under `player_scope: AnyOf[Controller, X]` (the owner walk answers
  `YOU_AND_OPPONENT_SCOPE`: its reach is an opponent's, and you act too —
  `YOUR_ACTORS`; never every player); the attacked player or planeswalker →
  `AttackedPlayerOrPlaneswalker`; "and all Equipment attached to it" →
  `AttachedTo{to: Host{…}}` (`filter_predicates` maps it to the old predicate
  names); a graveyard pick → `ChooseFromZone` feeding a `ChangeZone{ParentTarget}`
  (`reads.recursion_card_types` reads the pick). New fail-closed residues:
  `enters_with_clause` / `enters_with_gate` (the seam's `OnSelf` mark reads "~
  enters with … counters"), `prevention_source_scope`
  (`reads.PARKED_PREVENTION_RESIDUES`; the seam decorates it, a `ToSelf` mark for a
  shield of the card alone), `as_long_as_gate`, `blocked_attacker_damage_source`,
  `zone_change_reflexive_*`, `per_object_coin_flip_outcome`. Phase also parks
  clauses with their subject peeled ("discard a card for each creature it
  devoured"): `recovery.read_clause` reads the player back off the unit's own
  description (canary `test_peeled_subject_canary`). The seam gained the `ForEach`
  mark and grammar rows for "reveal N cards from their hand", "pay … {E}" and a
  self-discount's "It also costs … less" (`self_discount`).

- **v0.131.0:** thirteen releases in one bump. Upstream moved the `Effect` enum to
  `crates/phase-ast/src/types/ability.rs` (`phase_bump.ABILITY_RS`). Written back
  on the raw records by `_card_ir/shape_compat.py`, each with its canary: a counted
  amount wrapped in `ClampMin{minimum: 0}` (about 530 sites; a floored expression
  stays); hexproof spelled out as a `CantBeTargeted{who: Opponents}` static mode
  (alone or under `AddStaticMode`); "the owner of target permanent shuffles it into
  their library" as `TargetOnly` + `ChangeZoneAll{ParentTarget}` + an owner
  `TrackedSetPossessor` scope on `ScopedPlayer` (was a targeted `ChangeZone` and
  `ParentTargetOwner`); "this creature is put into your graveyard" as
  `And[SelfRef, a card you own]`; Disa the Restless's graveyard arrival, now typed,
  with its watched card on the one `zone_change_clauses` entry (the
  `misparsed_shapes` row and its grammar reader are gone). Learned by the reads:
  `SpellsCastThisTurn` / `SpellsCastLastTurn` → `SpellsCast{scope, window?}` and
  `LifeLostThisTurn` → `LifeLost{window?}` (`reads.spells_cast_this_turn`); flash's
  static → the bare mode `"CastWithFlash"` (`reads.cast_with_keyword_name`); the
  Oblivion Ring pair lost its `UntilHostLeavesPlay` duration, its leaves trigger now
  a `ChangeZoneAll` of `ExiledBySource` (`reads.exiles_until_host_leaves`); a
  self-return's `TriggeringSource` / `ParentTarget` → `SelfRef` with `origin:
  Graveyard` (a granted one names the creature it was granted to); the Words
  cycle's `CreateDrawReplacement.replacement_effect` (walked as the ability's
  effect); an attack recipient `"Planeswalker"` → `{Planeswalker: {subtype}}`
  (`crosswalk.attack_recipient`); "each creature blocking it" → a `BlockingSource`
  filter property; "anywhere other than your hand" → `Not{InZone: Hand}`
  (`reads.filter_excluded_zones`); a face-up filter → `Not{FaceDown}`; a chained
  edict's player → the sacrificed filter's `controller` (`TargetPlayer` /
  `DeclaredPlayer`); "that player" of a replaced event →
  `PostReplacementDamageTarget`; a {0} equip → an `AlternativeKeywordCost` static;
  Edgar's coin → `WinFirstCoinFlipSetEachTurn`; an activation cost reduction that
  counts counters → `cost_reduction.count` over `CountersOnObjects`
  (`reads.cost_reduction_counters`). Phase also separates a replacement of damage
  ("put that many counters … instead" — no `shield_kind`) from a prevention, and
  stopped calling a conditional "as long as" P/T characteristic-defining (CR
  604.3a). New fail-closed residues: `prevention_listed_rider`,
  `block_history_partner`, and static lines as `mode: {Other: text}`; the seam
  gained the `EACH_PERMANENT` mark (a parked sweep), a `remove_counter` token, the
  "and"-joined peeled subject, and reads a whole parked self-discount
  (`self_discount`). Retired: the chained-sacrifice actor read, Boxing Ring's
  activation gate, the cast-trigger blink arm, the flanking / blocking-it
  misparse vetoes, the `counter_cost_reduction` token, and eleven ledger rows.
  Phase now publishes its own `metadata.confirmed_misparse` category on about
  2,500 records — unread here so far. Learned after the bump, each a loss the
  first signal diff showed: "you own in exile and in your graveyard" / "from
  your hand or from the command zone" → an `InAnyZone` zone list on the filter,
  no `InZone` and no `origin` (`reads.filter_named_zones`,
  `reads.zone_change_origins`); "each other creature you control" beside a
  target → `DistinctFrom{reference: ParentTarget}` (was `Another`); "from
  defending player's graveyard" → an `Owned{controller: DefendingPlayer}`
  property; "those creatures" / "they" after a mass effect → `TrackedSet` (was
  `ParentTarget`; `reads.group_grant_statics`, `reads.iter_named_object_statics`);
  an alternative cost's "If you control a Forest" → the `condition` of its
  `casting_options` entry (`ConceptTree.card_alt_cost_conditions`); "for each
  kind of counter" → `DistinctCounterKindsAmong`; a targeted edict → `TargetOnly`
  + `Sacrifice{controller: ScopedPlayer}`; "they can't attack this turn" → a
  `CantAttack` static on `ScopedPlayer` (was `ProhibitActivity`); "you may play
  the chosen cards" → `GrantCastingPermission` (was `CastFromZone`); a counted
  pump → `AddDynamicPower` under a `GenericEffect` where phase wrote a fixed
  `AddPower` (a `pump` concept like the fixed form; `reads.pt_mod_signs` reads its sign).

- **v0.133.0:** two releases. A quoted static ability granted whole ("gains
  'This creature can't block'", "Enchanted land has 'Untap this land …'",
  "perpetually gains 'This spell costs {1} less to cast'") is a
  `GrantStaticAbility` of its full definition where phase collapsed one about
  the object itself, with no condition and no modifications, to `AddStaticMode`
  (phase #11286, so that "loses all abilities" can tell a granted ability from
  the continuous effect of a resolving spell or ability, CR 611.2c, which
  carries `origin: Resolution`); 22
  cards. Read in the new form (Dan, 2026-11-25), never written back: every read
  of a granted mode goes through `reads.added_static_mode` (an `AddStaticMode`,
  or a `GrantStaticAbility` about the object itself), and `static_mode_tag` /
  `static_mode_field` / `modify_cost_mode` look through it. A granted static is
  an ability grant only where it serves the creature
  (`reads.grants_an_ability`: no `origin: Resolution`, the mark of a resolving
  spell's own effect rather than an ability the object gains; no
  `reads.HANDICAP_MODES` drawback). Learned by the reads: a play-from-exile
  static over a pile of cards with a named counter is an `ExileCastPermission`
  with a `CounterLinked` pool (`reads.exile_pile_counter_kind`; Tinybones,
  Bauble Burglar, parked before); "can't block creatures you control" is a
  `BlockRestriction` over `Not` your creatures (the cant-block grant reads it).
  Also new: a keep-N wrath's "up to" keeper is a `ChooseAndSacrificeRest`
  (Covetous Elegy, Archfiend of Depravity), a conditional "add … instead" is a
  `ConditionInstead` condition on the swapped mana (Urza's Mine, Ugin's
  Labyrinth), and "put that many counters on each creature" is a
  `PutCounterAll` (Nykthos Paragon). A typed subtype is checked against the CR's
  own lists (`reads._SUBTYPE_WORDS`, regenerated with `rules-lookup
  --creature-types` / `--card-subtypes`, spell types included): phase types
  stray words as subtypes (Hive Mind's `New`, Transgress the Mind's `A`).
- **v0.148.0:** (from v0.133.0.) Written back on the raw records by
  `shape_compat`, each with its canary: one instruction's several tokens
  (`Token.additional_members`) as a chain of steps; a named creature's death as a
  delayed `WheneverEvent` (`WhenDies`); "you don't own" as `Not{Owned{You}}`; the
  event's own amount (`PreventionDamageAmount`, `LifeGained{TriggeringEvent}`); a
  tapped X's `announced_x`; `SpellProperty` / `SpellWithColorCount`; an earlier
  step's creature as the dealer, `Referent` (was `Target`: Thorin, Mountain-king);
  and bare names that became variants (`Explored`, `DefendingPlayer`,
  `MayLookAtTopOfLibrary`). Learned by a shared read, the old tag being gone from
  the mirror (a tag the mirror lacks can't be written back: the strict load
  refuses it and the face loses its tree): "each other player" is
  `AllExcept{exclude: Controller}` (`reads.player_scope_tag`;
  `acts_on_each_other_player` tells it from "each opponent"); life gained this turn
  (`life_gained_by`), damage by toughness (`damage_from_toughness`), different
  controllers (`of_different_controllers`), whose lands could produce it
  (`could_produce`), "damage can't be prevented" as a static's mode
  (`unpreventable`). A group of players narrowed by what they have or did
  (`PlayerAttribute`, `PerformedActionThisWay{relation}`, `OpponentDealtDamage`) is
  read as the group it narrows, in `player_scope_tag` and so in the owner walk;
  the chosen player (`SourceChosenPlayer`, `ChosenPlayer`) and the declared one
  (`DeclaredPlayer`) as a targeted opponent or player. Typed since this version, so
  a workaround went: explore, foretell and "paid or lost {E}" triggers, a look's
  counters (`Dig.enter_with_counters`), an energy price (`alt_ability_cost`), a play
  window's condition, "enchant modified creature", wither as a static, a mill
  doubler, "assimilate". A trigger that watches only what its own card put onto the
  battlefield (`PlacedByAbilitySource`) is no payoff of deaths at large
  (`watches_its_own_put`), and "gains all creature types" is a type change, not the
  keyword changeling (CR 702.73a). `metadata.related_token_ids` is missing on 159
  cards that had it, so a known token's text isn't joined there (Dyfed, the Guiding
  Hand's Powerstone). One card a read in `test_phase_v0148_reads.py` and
  `test_phase_v0148_signals.py`. New residues: `dig_rest_split_unsupported_shape`,
  `dig_from_among_filter`, `chosen_recipient_gain_control`.
- **v0.155.0:** (from v0.148.0.) Written back on the raw records by `shape_compat`,
  each with its canary: who pays an "unless you" (`OriginalController`), a number you
  chose (`PlayerChosenNumber{Controller}`), a life total of 0 that loses no game
  (`RuleModExemption{ZeroLife}`), "its controller sacrifices it" (an `And` of
  `ParentTarget` and a permanent of its controller), "choose any target" spelled out as
  what CR 115.4 lists, a turn, a first time and a damaged creature as parts of the event
  (`EventTime`, `zone_change_occurrence`), and a cast offered for its own price (no
  `optional`). `OncePerOpponentPerTurn` is gone from the mirror, so nothing writes it
  back: `need_builders._on_their_turns` reads the event's turn instead (Valgavoth,
  Harrower of Souls). Learned by a shared read: a permanent that becomes a creature is
  `SetCardTypes` (was `AddType`); who enters in a doubler's cause is an `entrant_filter`
  on `EntersBattlefield` (`reads._entrant_core_types`); a target told by its number is
  `ParentTargetSlot` (`reads._damage_target_reaches`, `life._recipient`); creatures
  tapped as a cost are counted as `FilteredTrackedSetSize{caused_by: Tapped}`; "put it
  from your hand" shown first is a `ChooseFromZone` of your hand, then a `Reveal`
  (`answers`); `Not{Attacking | Blocking}` and the "can't be countered" of a class are
  plain filters. Typed since this version, so a workaround went: a solved Case
  (`SourceIsSolved`, which was a slot of ours), the record of an aftermath half (it had
  none, so sixteen ledger rows stood in for it), a cast event's qualities (colors, name,
  price, place, time), what a die's result or a splice price says, a second verb behind
  "that player", Exile's life gain. Worse here, and nobody reads it: the events of about
  45 cards that are words again (`Unknown`: Sapphire Collector), a splice price said in
  words that is no keyword any more (Horobi's Whisper), a tax asked only of a spell on
  the stack (Kaervek's Torch), flips counted after they were won (Yusri, Fortune's
  Flame). One card a read in `test_phase_v0155_reads.py`.
