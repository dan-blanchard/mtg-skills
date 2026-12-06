## Amendment, 2026-12-06: small fixes, part one: an escape-only trigger, "leaves as it enters", an Equipment's own trigger

Three small things the reviews of "five rulings built" and of C13 part one left, each one
commit with its own measurement and proof. Proofs with the proof kit over every card the bulk
holds (35,454), outputs in `~/mtg/tuner-work/cause-graph/impact/small-fixes-1/` (one dump a
commit, each `verdict-<sha>-vs-<sha>.txt` against the commit before; main's baseline
`kit/baselines/4d48af1e…`, e98c6746; `probe/` the censuses and scripts). Card texts by
`kit/card.sh`, rules by `rules-lookup` on the 2026-06-19 rules file.

**The rulings used** (the rulings digest): G71, "Sacrifice it unless it escaped" is never met
on the counted cast, "Never, like mayhem" (CR 702.138a: "Escape [cost]" means "You may cast
this card from your graveyard by paying [cost] rather than paying its mana cost."); G73, "The
ruling on an Equipment's carried ability (G51) reaches a trigger printed on the Equipment
itself (...) it reads the one condition value under the count-once ceiling until an
Equipment's carrier is a supply", with the coordinator's note that it reaches the triggers with
no "may" too; G55, "A conditional repeating use reads the smaller of once and the condition
value times its repeating reading".

### 1. An escape-only trigger is not counted on the cast from the hand (0040f95e)

Pharika's Spawn: "This creature escapes with two +1/+1 counters on it. When it enters this
way, each opponent sacrifices a non-Gorgon creature of their choice." CR 702.138c: such an
ability "means "If this permanent escaped, it enters with [those counters]" That ability may
have a triggered ability linked to it that triggers "When it enters this way."" Phase parks the
paragraph whole as one `Spell` ability whose effect is an `Unimplemented` `enters_with_clause`,
so the recovered edict was read as the cast's own effect, on the cast from the hand.

The census (`probe/census-escape.txt`, phase's card data): 13 "escapes with" faces; phase types
11 as a `Moved` replacement under `CastViaEscape`, parks Skyway Robber's quoted ability as
`effect_structure`, and parks Pharika's Spawn whole; it is the only one with a "When it enters
this way" trigger. A new `misparsed_shapes` row (keyed on the parked `enters_with_clause` on a
face with the `Escape` keyword, the clause read by the shared grammar,
`clause_grammar.escape_trigger`) writes phase's own pair: the `Moved` replacement under
`CastViaEscape` that puts the counters on (Woe Strider's form) and an enters trigger of the
card under `CastVariantPaid` `Escape` (phase's condition on a trigger asking whether the card
escaped: Kroxa, Titan of Death's Hunger), its instruction the parked clause, which the recovery
stage reads as before. `reads.cast_zone_holds` reads both as never met on the counted cast, so
the edict link carries `cast_elsewhere` and reads 0. Retirement canary
`test_parked_escape_trigger_canary`.

| Pharika's Spawn | main | built | hand |
|---|---|---|---|
| theirs (limited / Brawl / Commander) | 0.789 / 0.843 / 1.923 | 0 / 0 / 0 | 0: the trigger is never set off on the counted cast |
| removal row, wipe row | in, on all three | out, on all three | |

Verdict against main (`verdict-0040f95e-vs-main.txt`): numbers on Pharika's Spawn alone
(theirs, the removal and the wipe row), link facts 1 card (death, leave), table scan 47 rows
ok. The signals index's key covers `misparsed_shapes` and `clause_grammar` (the import closure,
`signal_source_files`, checked). Lanes change on that card only: `edict_makers` keeps its key
(its reason now the trigger's clause) and the card gains `plus_one_makers` (as the eleven typed
escape faces carry) and `self_etb_payload`, as the cast-gated enters triggers already do
(Earwig Squad's prowl, the WasCast cards: 85 cards whose own enters trigger's condition is `WasCast` or `CastVariantPaid`, 97 with such a condition under a "not", "and" or "or" (the verification's scan of the lane's 5,092 holders; 25 of them evoke cards), their enters trigger gated on
how they were cast carry it; that lane does not read a cast condition on an enters
trigger). As first built it also gained `recast_etb` ("creatures whose enter-trigger bleeds
opponents, to bounce and recast"), which is wrong for an escape-only trigger and which
Earwig Squad and the evoke cards do NOT carry (evoke gates only its sacrifice): the review's
finding, fixed below. No other card is reached. No need page changes its top 10 or top
25 on either board (the final dump).

### 2. `reads.leaves_as_it_enters` reads only an enters trigger the cast sets off (681e2d67)

The read is true on 13 cards on main (`probe/leaves-before-0040f95e.json`): Brokers Hideout,
Cabaretti Courtyard, Kroxa, Letter Bomb, Maestros Theater, Obscura Storefront, Phlage,
Riveteers Overlook, Skull Saucer, Sleeper Agent, Stangg, Treacherous Pit-Dweller, Uro. Its one
caller, `reads.unit_repeats`, asks it of a card's own "enters or attacks" trigger: whether the
trigger goes off again for its controller.

- Treacherous Pit-Dweller ("When this creature enters from a graveyard, target opponent gains
  control of it."): a spell is put on the stack from where it is (CR 601.2a) and a permanent
  spell enters as it resolves (CR 608.3a), from the stack, so a trigger naming another zone
  (phase's `origin`: `Graveyard` on 5 cards, `Hand` on 1, none on 5,251) is not set off by the
  counted cast. The new shared read `reads.set_off_by_its_cast` says so; the read is now false
  on it.
- Sleeper Agent ("When this creature enters, target opponent gains control of it."): kept. For
  the caller, a card another player controls no longer sets off its triggers for you (CR
  603.3a: "A triggered ability is controlled by the player who controlled its source at the
  time it triggered"), so a gain of control ends its stay under its controller; the docstring
  says so.
- Stangg ("Exile that token when Stangg leaves the battlefield. Sacrifice Stangg when that
  token leaves the battlefield."): held, known wrong. Phase types both delayed triggers as the
  enters trigger's own instructions; it writes no delayed form for "when … leaves the
  battlefield" anywhere on its card data (Mysterio, Master of Illusion likewise), so no
  structure tells it apart and no correction row has a phase form to write. Pinned
  (`test_known_wrong_stanggs_delayed_sacrifice_reads_as_it_enters`); on the backlog with what
  every number reads of it.

True on 12 cards after (`probe/leaves-after-item2.json`). Verdict against 0040f95e: numbers,
link facts and lanes none; table scan 47 rows ok. No number moves: only the three titans have
an "enters or attacks" trigger.

### 3. G73 reaches an Equipment's own trigger with no "may" (31b06b5f)

The census (main's facts, `probe/hosted-census-main.txt`): links of an Equipment's trigger on
its equipped creature (`hosted`) on 66 cards (card draw 43 links on 42 cards, removal 18, mana
11). What G73 gives: the smaller of once and the condition value times the reading at its rate,
never above main's. Measured before building (`probe/g73-before.json`, `g73-after.json`,
`g73-movers.txt`): 33 cards move, all down, none up; no card leaves Commander's removal row
(the stop rule's five not reached); one card legal nowhere, Sword of Fire and Ice and War and
Peace, leaves the limited and Brawl removal rows (out on Commander already); no wipe row moves.

Built as the word, in the shared whitelist: `deaths.waits_for_its_carrier` (a trigger of an
Equipment watching only the creature it equips, CR 301.5a) puts "a condition" among
`deaths.ability_blockers`' words, which the removal, card-draw and mana links all read. Not the
link's `conditional` fact (G51's carried abilities, row DEATH L16c): that fact multiplies the
once reading by the condition value as well, 0.7 x min(once, rate), which would read Mask of
Memory 0.729 on Commander against G73's quoted 0.889, and the mandatory triggers unlike their
optional twins. Row DRAW L2h, which gave the optional ones the same word, turned nothing once
the whitelist did and went. Not reached, held at main's: a trigger that also watches the card
itself ("Whenever this creature or equipped creature attacks" — Tanuki Transplanter, a creature
while unattached, CR 702.151b), whose own attack needs no carrier.

Hand values on Commander (limited, Brawl beside; `probe/pieces-item3.txt`):

- Sword of Fire and Ice ("Whenever equipped creature deals combat damage to a player, this
  Equipment deals 2 damage to any target and you draw a card."): its draw at its combat rate,
  1.0512 uses x 0.95 x 0.70 = 0.6990, under once (0.8691 x 0.95 = 0.8256); 0.5688 / 0.4852 /
  0.6990 from 0.8126 / 0.6932 / 0.9986. Its 2 damage: 0.8979 x 0.70 = 0.6285 under once
  0.6594; 0.4041 / 0.2610 / 0.6285 from 0.5773 / 0.3729 / 0.8979.
- Sword of the Animist ("Whenever equipped creature attacks, you may search your library for a
  basic land card, put it onto the battlefield tapped, then shuffle."): 5.9491 x 0.70 = 4.1644
  under once 4.9042; 2.8214 / 2.7130 / 4.1644 from 4.0305 / 3.8758 / 5.9491.
- Skullclamp ("Whenever equipped creature dies, draw two cards."): unchanged, counted once
  already (the board has no rate for a dying equipped creature): 0.8905 uses x 2 x 0.95 =
  1.6920 (1.6731 / 1.6579 / 1.6920).

Every mover, limited / Brawl / Commander (main to built):

| card | value | main | built |
|---|---|---|---|
| Adaptive Omnitool | gained | 2.438 / 2.080 / 2.996 | 1.706 / 1.456 / 1.858 |
| Argentum Armor | theirs; yours | 0.517 / 0.459 / 1.106; 0.554 / 0.516 / 1.037 | 0.362 / 0.321 / 0.731; 0.388 / 0.361 / 0.569 |
| Arm-Mounted Anchor | gained | 0.406 / 0.347 / 0.499 | 0.284 / 0.243 / 0.350 |
| Bitterthorn, Nissa's Animus | mana | 3.340 / 3.423 / 5.472 | 2.338 / 2.396 / 3.830 |
| Buster Sword | gained | 0.813 / 0.693 / 0.999 | 0.569 / 0.485 / 0.699 |
| Conjurer's Mantle | gained | 2.586 / 2.192 / 3.048 | 1.774 / 1.535 / 1.875 |
| Dream-Thief's Bandana | gained | 0.647 / 0.548 / 0.762 | 0.453 / 0.384 / 0.533 |
| Foot Chopper | yours | 0.840 / 0.528 / 0.904 | 0.588 / 0.370 / 0.633 |
| Gisa's Favorite Shovel | theirs | 0.781 / 0.553 / 1.277 | 0.483 / 0.387 / 0.776 |
| Goggles of Night | gained | 1.077 / 0.914 / 1.270 | 0.754 / 0.639 / 0.889 |
| Goldvein Pick | mana | 0.907 / 0.769 / 1.069 | 0.635 / 0.539 / 0.749 |
| Heart-Piercer Bow | theirs | 0.461 / 0.365 / 0.970 | 0.272 / 0.248 / 0.517 |
| Orcrist, Goblin-cleaver | mana | 0.806 / 0.730 / 0.869 | 0.599 / 0.511 / 0.736 |
| Pact Weapon | gained | 0.846 / 0.826 / 1.234 | 0.592 / 0.578 / 0.792 |
| Paleontologist's Pick-Axe | gained | 0.287 / 0.244 / 0.339 | 0.197 / 0.171 / 0.208 |
| Pip-Boy 3000 | gained | 0.287 / 0.244 / 0.339 | 0.197 / 0.171 / 0.208 |
| Prying Blade | mana | 0.907 / 0.769 / 1.069 | 0.635 / 0.539 / 0.749 |
| Robe of the Archmagi | gained | 0.635 / 0.620 / 0.792 | 0.444 / 0.434 / 0.648 |
| Saw | yours | 1.120 / 0.704 / 1.206 | 0.676 / 0.493 / 0.635 |
| Sword of Dungeons & Dragons | mana | 0.855 / 0.730 / 1.051 | 0.599 / 0.511 / 0.736 |
| Sword of Fire and Ice | theirs; yours; gained | see above; 0.665 / 0.430 / 0.663 | see above; 0.466 / 0.301 / 0.432 |
| Sword of Fire and Ice and War and Peace (legal nowhere) | theirs; yours; gained | 0.153 / 0.223 / 0.223; 0.230 / 0.212 / 0.383; 0.269 / 0.326 / 0.516 | 0.107 / 0.156 / 0.156; 0.161 / 0.148 / 0.268; 0.189 / 0.228 / 0.361 |
| Sword of Forge and Frontier | gained; mana | 0.813 / 0.693 / 0.999; 0.401 / 0.375 / 0.521 | 0.569 / 0.485 / 0.699; 0.281 / 0.263 / 0.365 |
| Sword of Hearth and Home | mana | 3.360 / 3.297 / 5.155 | 2.352 / 2.308 / 3.609 |
| Sword of Once and Future | gained | 0.406 / 0.347 / 0.499 | 0.284 / 0.243 / 0.350 |
| Sword of Wealth and Power | mana | 0.855 / 0.730 / 1.051 | 0.599 / 0.511 / 0.736 |
| Sword of the Animist | mana | see above | see above |
| The Spear of Bashenga | theirs | 0.438 / 0.351 / 1.145 | 0.298 / 0.242 / 0.638 |
| The Spear of Leonidas | gained | 0.542 / 0.462 / 0.666 | 0.379 / 0.324 / 0.413 |
| Trailblazer's Torch | theirs, yours | 0.0456 / 0.0446 / 0.0666 | 0.0319 / 0.0312 / 0.0466 |
| Tricorder | gained | 0.262 / 0.251 / 0.341 | 0.184 / 0.176 / 0.212 |
| Ultima Weapon | theirs | 0.490 / 0.410 / 1.047 | 0.343 / 0.287 / 0.730 |
| Zephyr Boots | gained | 0.216 / 0.183 / 0.254 | 0.151 / 0.128 / 0.178 |

The seven optional triggers G73 named read as before (Mask of Memory 0.889 on Commander).
Verdict against 681e2d67: numbers on exactly these 33 cards, link facts 59 cards (the word in
`unpriced`), lanes 0, table scan 46 rows ok (L2h gone).

### The checks on the last code commit (31b06b5f)

The kit's full dump against main's baseline (`verdict-31b06b5f-vs-main.txt`): numbers on 34
cards (the 33 above and Pharika's Spawn), the removal row on 2 (Pharika's Spawn, Sword of Fire
and Ice and War and Peace), the wipe row on 1 (Pharika's Spawn), lanes on 1 (Pharika's
Spawn), link facts 60 cards, table scan 46 rows, all ok. Need pages (`topn-commander.txt`,
`topn-brawl.txt`): on Commander 314 of 505 pages change their order somewhere and none its top
10 or top 25; on Historic Brawl 187 of 344, none in its top 10 or top 25 (so ranks 1 to 25 of
every page are as on main: the first rank that differs is 26 on Commander, 71 on Historic
Brawl). CI's every step passes (`ci-31b06b5f.txt`: ruff, the format check and `uvx ty check src/` clean; mtg-utils 14,443 passed, every other suite passed) under an empty HOME and cache; the standing checks PASS (`standing-checks-31b06b5f.txt`: a/b PASS 40, KNOWN FAIL 0, FAIL 0; c PASS), their output files moved into the proof folder. The slice's quality review (`/simplify`, one agent) found repetition and no behaviour to change; its points are on the backlog.

### Left

On the backlog: Stangg (known wrong, above; Skull Saucer, legal nowhere, has the same
delayed-sacrifice over-read); lanes other than `recast_etb` do not read a cast-variant condition on an
enters trigger; `reads.set_off_by_its_cast` is read only by `leaves_as_it_enters`, while the
other readers of `reads.is_self_enters_trigger` still take an enters trigger from a graveyard
or a hand as set off by the cast (to measure); the slice's quality review (repeated body dicts
in `misparsed_shapes`, the "AttachedTo on an Equipment" test written four times in `deaths`),
no behaviour.

### What the review left, and the fix that followed (718c0b09)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-small-fixes-1.md`) found
every number right by the rulings (its hand values for Sword of Fire and Ice, Sword of the
Animist, Argentum Armor, Heart-Piercer Bow, Saw and Bitterthorn, Nissa's Animus match the
code) and one lane wrong: Pharika's Spawn had gained `recast_etb`, though its edict goes off
only after an escape, a cast from the graveyard (CR 702.138c), and a return to the hand and
a recast never sets it off. The coordinator's ruling G79 (under the owner's delegation): the
lane skips an enters trigger whose cast condition the cast from the hand never meets.
`_arm_recast_etb_bleed` (`_analysis/tree_synthesis/spells_casting.py`) now asks the shared
`reads.cast_held` (over `cast_zone_holds`). Measured on the 127 cards that held the key:
Pharika's Spawn alone loses it; Rafter Demon (spectacle), a hand cast a recast can pay
again, keeps it through its enters trigger; Leonardo, Leader in Blue keeps it too, but
through its sneak keyword and not the enters-trigger path (its trigger pumps your own
creatures, so the fixed code never reaches it, and the test's line on it checks the
keyword, not the fix: the verification's note); so do the holders whose enters
condition is no cast-zone condition (an additional cost paid, a quantity, a controlled
type). The card's lanes are now main's plus `plus_one_makers` and `self_etb_payload`; it is
still found by `edict_makers`, `self_recurring` and the graveyard lanes (its best rank on
the "opponents' creatures being sacrificed" page goes from 153 to 316 of 317 on Commander,
its number there now 0).

Also decided there (G80): G73 is applied as worded to an Equipment that brings its own
carrier (Bitterthorn, Nissa's Animus, living weapon: 5.472 to 3.830 mana on Commander),
never above main's; the backlog carries it, and the Equipment whose trigger needs a carrier
but watches something else (Helm of the Host, Unscythe, Killer of Kings, Thirsting Axe:
outside this slice's population).

The fix's proof is the coordinator's (the builder ran out of room after the code commit):
the full dump of 718c0b09, its verdicts against 31b06b5f and against main's baseline, CI and
the standing checks are in `impact/review-small-fixes-1/`, and an independent verification
of the fix in `drafts/verify-small-fixes-1-fix1.md`.
