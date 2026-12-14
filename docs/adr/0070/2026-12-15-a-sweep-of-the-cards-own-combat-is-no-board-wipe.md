## Amendment, 2026-12-15: a sweep of the card's own combat is no board wipe

The board-wipe row and the `sweep-label` search read `labels.sweeps_for_the_row`. Until
now it took a sweep tied to the card's own combat ("Whenever this creature becomes
blocked, it deals 2 damage to each attacking creature and each blocking creature" —
Goblin Swine-Rider, in the Brawl and limited wipe rows) as it took a sweep of the
board. This slice builds one link fact that tells the card's own combat from every
attacking or blocking creature, by structure, and the row's view refuses it. The label
(`labels.sweeps`) keeps the link, the removal numbers do not read the fact, and the lane
keys are left to their own slices. Outputs: `~/mtg/tuner-work/cause-graph/impact/wipe-own-combat/`.
Card texts are `uv run proof-kit card` (`cards.txt`); rule texts `rules-lookup` on the
2026-06-19 rules file.

### The rules

- 506.1: "The combat phase has five steps, which proceed in order: beginning of combat,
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
- 509.3a: "An ability that reads 'Whenever [a creature] blocks, . . .' generally triggers
  only once each combat for that creature, even if it blocks multiple creatures."
- 509.3c: "An ability that reads 'Whenever [a creature] becomes blocked, . . .' generally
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

### The fact (commit 9d5f5ad6)

`DeathLink.own_combat` (`deaths._own_combat`, set by the instruction builder `_link` beside
`rider`, on the filter the link's narrowing is read from) is true where either holds:

1. **The filter names creatures by their combat with the ability's source**
   (`reads.combat_with_its_source`): an arm with phase's `BlockingSource` ("each creature
   blocking it" — Battle-Scarred Goblin, Plague Wight) or `CombatRelation` on
   `subject: Source` ("all creatures blocking or blocked by it" — Abu Ja'far; "all
   creatures blocked by this creature" — Wall of Nets). An `Or` holds where every arm
   does, an `And` where any arm does (the shared `reads._by_its_arms`).
2. **The attackers and blockers of the card's own block**: the filter names only
   attacking or blocking creatures (`reads.names_combatants`: every arm asks `Attacking`
   or `Blocking`), AND the link's ability is a trigger whose own combat event
   (`deaths._combat_event`) is the card blocking, becoming blocked, or either
   (`deaths._OWN_BLOCK_EVENTS`: `blocks`, `becomes_blocked`, `blocksorbecomesblocked`),
   AND the trigger watches the card itself, not the creature its Equipment or Aura is on
   (watched not `AttachedTo`). Goblin Swine-Rider: `trigger_event` `becomes_blocked`,
   watched `SelfRef`, victims `Or[Typed{Attacking}, Typed{Blocking}]`.

Case 2 does not hold for a sweep of all attackers from a spell (Settle the Wreckage,
Aetherize: no trigger, no combat event), from an activated ability (Brigid, Hero of
Kinsbaile's "each attacking or blocking creature target player controls": delivery
`activated`), from another object's trigger (Hezrou's "Whenever one or more creatures you
control become blocked, each blocking creature gets -1/-1": `becomes_blocked`, but watched
a `Typed` filter of your creatures, so `_combat_event` is empty), or from the card's own
trigger on another event (Electryte's "Whenever this creature deals combat damage to
defending player, … to each blocking creature": event `damage_player`). Goblin
Swine-Rider's victims' words are the wider class's words; the trigger it sits on is what
makes it its own combat, and the trigger is in the structure.

### The reader (commit fffef7c9)

`labels.sweeps_for_the_row` adds `and not link.own_combat`. `labels.sweeps` (the label)
keeps the link. Nothing else reads the fact: not the removal number, not the removal
row's view, not a lane.

### The census (`census.py`, `census.json`, `census.txt`; whole bulk, 35,447 cards, 0 errors)

21 links on 20 cards carry the fact, every card legal somewhere:

- case 1, a sweep (10): Abu Ja'far, Baneblade Scoundrel // Baneclaw Marauder,
  Battle-Scarred Goblin, Cathedral Membrane, Defiant Vanguard, Fire Juggler, Kjeldoran
  Frostbeast, Knight of Valor, Plague Wight, Wall of Nets;
- case 2, a sweep (1): Goblin Swine-Rider;
- on a one-target link, read by nothing (9): Barbed-Back Wurm, Cromat, Flowstone
  Salamander, Goblin Javelineer, Godo's Irregulars, Knight of Dusk, Sisters of Stone
  Death, Steadfast Armasaur (case 1), Elite Javelineer (case 2).

The wider class (the re-census's `combat_class.txt`, "any attacking/blocking": 22 cards,
Goblin Swine-Rider among them): only Goblin Swine-Rider carries the fact; the other 21
carry none (Aetherize, Settle the Wreckage, Fight to the Death, Angel of the Dire Hour,
Electryte, Hezrou // Demonic Stench, Brigid, Hero of Kinsbaile, …).

Cards leaving a wipe row (`labels.sweeps_for_a_row` on each board, this tree against the
baseline's `pool.json`): Goblin Swine-Rider, out of Brawl's and limited's. None enters. No
other carrier was in a row. With the fact ignored on this tree's code
(`row_view_without_fact`), every carrying sweep is back in the view: the fact is the only
change.

Wipe-family lane keys the carriers hold today (baseline `lanes.json`; not this slice's):
`mass_removal|you|` and `mass_removal|you|creature` on Abu Ja'far, Cathedral Membrane,
Defiant Vanguard, Kjeldoran Frostbeast; `mass_removal|you|` on Wall of Nets; Goblin
Swine-Rider and the rest hold none. They become views in the key slices.

No scored precon holds a carrier (`decks.txt`).

### Proof

- Tests (`test_links_wipe_row.py`, real cards): Battle-Scarred Goblin, Plague Wight, Abu
  Ja'far and Goblin Swine-Rider carry `own_combat`, are no sweep for the row on any board
  and are out of the `sweep-label` search; Settle the Wreckage, Aetherize, Balefire Dragon,
  Electryte and Hezrou // Demonic Stench carry none and are sweeps for the row; the two
  shared reads on the real filters (Trial // Error and Glyph of Doom are another
  creature's combat). Each fails with its condition removed: dropping the row's clause or
  never setting the fact fails the four carriers; dropping case 1 fails the three case-1
  cards; dropping the own-block-event test fails Settle the Wreckage, Aetherize, Electryte
  and Hezrou; dropping the `subject: Source` test fails Trial // Error and Glyph of Doom;
  dropping the combat-state test fails the filter test. Dropping `names_combatants` from
  case 2 alone fails no test: no card on the bulk has a sweep on its own block trigger
  whose victims are no combatants (`census.txt`, "block-event trigger"), so the filter
  test pins it.
- The quick comparison against the kit baseline of main 98ebe08f (`quick-d075c888`,
  `quick-verdict.txt`): of the tuner-read values only `wipe_row` moves, on Goblin
  Swine-Rider alone; lanes changed on 0 cards; both need-page boards 0 pages changed, 0
  per-card values; the clean-card samples differ on 0; 0 loose or errored links. The link
  facts differ on 9,888 cards, every one by the new `own_combat` key alone (`facts_diff.py`,
  `facts-diff.txt`: 0 cards differ with the key set aside; 40 links carry it true, on the
  census's 20 cards), so no removal, mana, card or token number moved. The kit's own
  `needs` worker peaked at 3.27 GB.
- The standing checks at d075c888 (`standing-checks-d075c888.txt`): a/b PASS (40 PASS, 0
  known fail, 0 FAIL), c PASS: STANDING CHECKS PASS.
- Lint, format and `uvx ty check src/` clean. The whole mtg-utils suite (16,151 passed,
  973 skipped) and the whole deck-forge suite (3,023 passed), each once under an empty
  HOME and cache (`pytest-mtg-utils.txt`, `pytest-deck-forge.txt`).

### What stays known wrong

- The lane keys (`mass_removal`, `population_shrink`, the `board-wipe` preset) still
  serve the five key-holding carriers as wipes; the ruling takes them out of the keys and
  avenue, which the key slices build on this fact.
- A recovered clause whose combat the recovery stage marks only as "a combat relation"
  (`ConceptNode.unread`, the narrowing token `CombatRelation`) has no typed subject, and
  carries no fact: Ib Halfheart, Goblin Tactician (another Goblin's blockers), Trailblazer's
  Torch (the equipped creature's), Giant Albatross (the creatures that dealt it damage),
  Glyph of Reincarnation (a target Wall's). None is in a row today.
- The fact is read only on sweeps; on a one-target link it is a fact with no reader
  (Elite Javelineer's "target attacking creature" on its own block is any attacker).

### Odd offers (both readings; nothing decided)

1. **Another named creature's combat** (`CombatRelation` on a target or a reference:
   Glyph of Doom, Venomous Breath, Gaze of the Gorgon on `AnaphoricTarget`; Trial // Error
   on `ParentTarget`; all four hold wipe keys, none is in a row). (a) As built: not the
   card's own combat, so the row may read them (the 2026-12-15 ruling's "the card's OWN
   combat"). (b) One creature's combat, so ruling 3's "one combat's creatures": out of the
   row too (a `CombatRelation` on any one object).
2. **An Equipment's or Aura's creature** (case 2 with a watched `AttachedTo`): no card on
   the bulk sweeps its creature's attackers and blockers this way today (Trailblazer's
   Torch's is the recovered case above). (a) As built: not the card's own creature. (b)
   That one creature's combat: in the fact.
3. **An activated ability on the card's own blockers** (Knight of Valor's "{1}{W}: Each
   creature without flanking blocking this creature gets -1/-1": case 1, in no row). (a) As
   built: the card's own combat, whatever delivers it. (b) Only a trigger on the card's
   block is its combat; an activation is a choice and stays a wipe by the row's line.
