## Amendment, 2026-12-15: a sweep of the card's own combat is no board wipe

The board-wipe row and the `sweep-label` search read `labels.sweeps_for_the_row`. Until
now it took a sweep tied to the card's own combat ("Whenever this creature becomes
blocked, it deals 1 damage to each creature blocking it" — Battle-Scarred Goblin) as it
took a sweep of the board. This slice builds one link fact that tells the card's own
combat from every attacking or blocking creature, by structure, and the row's view
refuses it. The label
(`labels.sweeps`) keeps the link, the removal numbers do not read the fact, and the lane
keys are left to their own slices. Outputs: `~/mtg/tuner-work/cause-graph/impact/wipe-own-combat/`.
Card texts are `uv run proof-kit card` (`cards.txt`); rule texts `rules-lookup` on the
2026-06-19 rules file.

### The rules

- 506.1 (in part): "The combat phase has five steps, which proceed in order: beginning of combat,
  declare attackers, declare blockers, combat damage, and end of combat."
- 508.1k: "Each chosen creature still controlled by the active player becomes an
  attacking creature. It remains an attacking creature until it's removed from combat or
  the combat phase ends, whichever comes first."
- 509.1g: "Each chosen creature still controlled by the defending player becomes a
  blocking creature. Each one is blocking the attacking creatures chosen for it. It
  remains a blocking creature until it's removed from combat or the combat phase ends,
  whichever comes first."
- 509.1h: "An attacking creature with one or more creatures declared as blockers for it
  becomes a blocked creature; one with no creatures declared as blockers for it becomes
  an unblocked creature. … A creature remains blocked even if all the creatures blocking
  it are removed from combat."
- 506.4 (in part): "A creature that's removed from combat stops being an attacking,
  blocking, blocked, and/or unblocked creature."
- 509.3a (in part): "An ability that reads 'Whenever [a creature] blocks, . . .' generally triggers
  only once each combat for that creature, even if it blocks multiple creatures."
- 509.3c (in part): "An ability that reads 'Whenever [a creature] becomes blocked, . . .' generally
  triggers only once each combat for that creature, even if it's blocked by multiple
  creatures."

### The owner's rulings

- "THE BOARD-WIPE FAMILY'S BOUNDARIES" (3), 2026-12-13: "A SWEEP OF ONE COMBAT'S
  CREATURES IS IN THE LABEL AND NOT SERVED AS A BOARD WIPE (Battle-Scarred Goblin, Plague
  Wight; 9 cards): out of the wipe keys, search, avenue and rows by a `combat` fact. His
  words: 'In the label, not served as wipes (Recommended)'."
- "SWEEPS OF ALL ATTACKERS STAY BOARD WIPES", 2026-12-15: "His ruling 3 of 2026-12-13 …
  reaches only sweeps tied to the card's OWN combat: the creatures blocking or blocked by
  that one creature (Battle-Scarred Goblin, Plague Wight, Abu Ja'far). A sweep of ALL
  attacking or blocking creatures, whoever they fight (Settle the Wreckage, Aetherize,
  Fight to the Death, Angel of the Dire Hour; 19 legal cards), stays in the board-wipe
  keys, search and rows; the row's line decides how much each counts. His words: 'Yes,
  they stay board wipes (Recommended)'."

The links' `combat` use fact is the trigger's event, not the victims (Balefire Dragon's
"Whenever this creature deals combat damage to a player, it deals that much damage to
each creature that player controls" carries it and is a real wipe), so it is not the test.

### The fact (commit 94faed2f; case 2 deleted by fix round 1, commit 43cb22b7)

`DeathLink.own_combat` (set by the instruction builder `_link` beside `rider`, on the
filter the link's narrowing is read from) is true where the filter names creatures by
their combat with the ability's source (`reads.combat_with_its_source`): an arm with
phase's `BlockingSource` ("each creature blocking it" — Battle-Scarred Goblin, Plague
Wight) or `CombatRelation` on `subject: Source` ("all creatures blocking or blocked by
it" — Abu Ja'far; "all creatures blocked by this creature" — Wall of Nets). An `Or`
holds where every arm does, an `And` where any arm does (`reads._by_its_arms`).

It does not hold for every attacking or blocking creature (phase's `Attacking` /
`Blocking` predicates), whatever delivers the sweep: a spell (Settle the Wreckage,
Aetherize), an activated ability (Brigid, Hero of Kinsbaile), another object's trigger
(Hezrou), or the card's own trigger, on a block (Goblin Swine-Rider: "each attacking
creature and each blocking creature", every attacker and every blocker, CR 508.1k,
509.1g) or on another event (Electryte).

### The reader (commit bce08e57)

`labels.sweeps_for_the_row` adds `and not link.own_combat`. `labels.sweeps` (the label)
keeps the link. Nothing else reads the fact: not the removal number, not the removal
row's view, not a lane.

### The census (`census.py`, `census.json`, `census.txt`; whole bulk, 35,447 cards, 0 errors; at the fix round's commit, 38ac0e5b before the rebase)

19 links on 18 cards carry the fact, every card legal somewhere:

- a sweep (10): Abu Ja'far, Baneblade Scoundrel // Baneclaw Marauder, Battle-Scarred
  Goblin, Cathedral Membrane, Defiant Vanguard, Fire Juggler, Kjeldoran Frostbeast, Knight
  of Valor, Plague Wight, Wall of Nets;
- a one-target link, read by nothing (8): Barbed-Back Wurm, Cromat, Flowstone Salamander,
  Goblin Javelineer, Godo's Irregulars, Knight of Dusk, Sisters of Stone Death, Steadfast
  Armasaur.

The wider class (the re-census's `combat_class.txt`, "any attacking/blocking": 22 cards):
none carries the fact (Settle the Wreckage, Aetherize, Fight to the Death, Angel of the
Dire Hour, Goblin Swine-Rider, Electryte, Hezrou // Demonic Stench, …).

Cards leaving or entering a wipe row (`labels.sweeps_for_a_row` on each board, this tree
against the baseline's `pool.json`): none. No carrier was in a row on any board. With the
fact ignored on this tree's code (`row_view_without_fact`) every carrying sweep is back in
the view, so the fact is the only change; it moves no row today and holds the boundary for
the cards it reaches.

No scored precon holds a carrier (`decks.txt`).

### Proof

- Tests (`test_links_wipe_row.py`, real cards): Battle-Scarred Goblin, Plague Wight and Abu
  Ja'far carry `own_combat`, are no sweep for the row on any board and are out of the
  `sweep-label` search; Settle the Wreckage, Aetherize, Balefire Dragon, Electryte, Hezrou //
  Demonic Stench and Goblin Swine-Rider carry none and are sweeps for the row; Elite
  Javelineer's links carry none; `reads.combat_with_its_source` on the real filters (Trial //
  Error and Glyph of Doom are another creature's combat). Each fails the right way with its
  condition changed: dropping the row's clause, or never setting the fact, fails the three
  carriers; setting it on every link fails the six sweeps that stay and Elite Javelineer
  (and the earlier wipe-row tests); dropping the `subject: Source` test fails Trial // Error
  and Glyph of Doom; reading `Attacking` / `Blocking` as own combat (the deleted case's
  reach) fails Settle the Wreckage, Aetherize, Electryte, Hezrou, Goblin Swine-Rider and
  Elite Javelineer.
- The quick comparison against the kit baseline of main 98ebe08f (`quick-38ac0e5b`,
  `quick-verdict.txt`): no tuner-read value moves on any card ("nothing the tuner reads
  moved"); lanes changed on 0 cards; both need-page boards 0 pages changed, 0 per-card
  values; the clean-card samples differ on 0; 0 loose or errored links. The link facts
  differ on 9,888 cards, every one by the new `own_combat` key alone (`facts_diff.py`,
  `facts-diff.txt`: 0 cards differ with the key set aside; 36 links carry it true, on the
  census's 18 cards), so no removal, mana, card or token number moved. The kit's own
  `needs` worker peaked at 3.30 GB.
- The standing checks at 38ac0e5b (`standing-checks-38ac0e5b.txt`): a/b PASS (40 PASS, 0
  known fail, 0 FAIL), c PASS: STANDING CHECKS PASS.
- Lint, format and `uvx ty check src/` clean. The whole mtg-utils suite (16,152 passed,
  973 skipped) and the whole deck-forge suite (3,023 passed), each once under an empty
  HOME and cache (`pytest-mtg-utils.txt`, `pytest-deck-forge.txt`). The first round's
  outputs are kept in `round0/`.

### What stays known wrong

- The five carriers that hold wipe lane keys (`mass_removal|you|`, and
  `mass_removal|you|creature` on four of them: Abu Ja'far, Cathedral Membrane, Defiant
  Vanguard, Kjeldoran Frostbeast, Wall of Nets) keep them until the key slices.
- Another named creature's combat (Glyph of Doom, Trial // Error, Venomous Breath, Gaze of
  the Gorgon: `CombatRelation` on a target or a reference) is one combat's creatures too
  and is not read yet (the coordinator's G149: out of the wipe row and keys, a later slice).
- An Equipment's creature's combat (Trailblazer's Torch, whose clause the recovery stage
  marks only "a combat relation", with no typed subject) is not read yet (G149, the same
  later slice); nor are Ib Halfheart, Goblin Tactician (another Goblin's blockers), Giant
  Albatross and Glyph of Reincarnation, recovered the same way. None is in a row today.
- Knight of Valor's activated "Each creature without flanking blocking this creature gets
  -1/-1" carries the fact as built (its own blockers, whatever delivers it); in no row.
- The fact is read only on sweeps; on a one-target link it has no reader.

### Odd offers (settled by the coordinator's G149)

1. Another named creature's combat: one combat's creatures, out of the wipe row and keys
   in a later slice (above).
2. An Equipment's or Aura's creature: the same, in that slice.
3. An activated ability on the card's own blockers (Knight of Valor): as built.

### Fix round 1

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-wipe-own-combat.md`,
sections B and C) found the fact's second case on a false premise: it read every attacking
or blocking creature on the card's own block trigger as the card's own combat, so Goblin
Swine-Rider ("each attacking creature and each blocking creature") carried it and left the
Brawl and limited wipe rows. By 508.1k and 509.1g those are every attacker (its
controller's other attackers and itself included) and every blocker (those blocking other
attackers included): the owner's ruling of 2026-12-15 keeps such a sweep a board wipe ("A
sweep of ALL attacking or blocking creatures, whoever they fight (...), stays in the
board-wipe keys, search and rows"), and names as the card's own combat "the creatures
blocking or blocked by that one creature (Battle-Scarred Goblin, Plague Wight, Abu
Ja'far)". Swine-Rider had entered the other list through the re-census and the brief, not
the owner's words; the coordinator agreed. Elite Javelineer's "target attacking creature"
on its own block carried the fact by the same case, wrongly.

What changed (commit 43cb22b7; 38ac0e5b before the rebase): the second case is deleted with `deaths._own_combat`,
`deaths._OWN_BLOCK_EVENTS` and `reads.names_combatants` (nothing else read them); the fact
is `reads.combat_with_its_source` alone. Goblin Swine-Rider and Elite Javelineer carry
nothing, Swine-Rider stays in the Brawl and limited rows, and no row, number, lane or need
page moves against main. The tests say so; the census, the quick comparison, the standing
checks and both suites were run again (above).

### The independent review and the merge

- The review (`~/mtg/tuner-work/cause-graph/drafts/review-wipe-own-combat.md`, a fresh
  agent, with its addendum on fix round 1): the first build's second test rested on a
  false premise (Goblin Swine-Rider's "each attacking creature and each blocking
  creature" is every attacker and blocker, CR 508.1k and 509.1g), so by the owner's
  ruling of 2026-12-15 that card stays a board wipe: the coordinator's mistake in the
  brief (G149), fixed in round 1. The first test is sound; the carriers match their
  text; the mutations fail named tests.
- No scoring run: nothing the tuner reads moves (a run on the first build, N189, changed
  no pair and is moot).
- The coordinator's run on the frozen head c40a2575: lint, format and types clean; the
  whole mtg-utils suite 16,161 passed and the whole deck-forge suite 3,023 passed, under
  an empty HOME and cache.
- The merge gate: the branch rebased onto main 61268443; ONE full dump of the rebased
  head from main's checkout against main's baseline `6f08c133…`
  (`~/mtg/tuner-work/cause-graph/impact/wipe-own-combat/dump-c40a2575/`,
  `verdict-mine-c40a2575.txt`): "VERDICT: nothing the tuner reads moved": link facts
  differ by the new key alone (on every card with a leave link, 9,888), none loose or
  errored; numbers, link values, lanes, card basics and need pages: none.

