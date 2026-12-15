## Amendment, 2026-12-14: a sweep of one other creature's combat is no board wipe

The board-wipe row, its `sweep-label` search and the board-wipe key views read
`labels.sweeps_for_the_row`. Since the amendment "a sweep of the card's own combat is no
board wipe" it refused a sweep of the creatures in combat with the card itself
(`DeathLink.own_combat`). This slice extends the fact to ONE object the ability names,
whichever it is: a target, the target an earlier instruction chose, the trigger's own
object, an Equipment's creature, and the creatures that dealt damage to the card. The fact
is renamed `DeathLink.one_combat`. The label (`labels.sweeps`) keeps the links, the removal
numbers do not read the fact, and the hand-written `mass_removal` lane keys are left to
their slices. Outputs: `~/mtg/tuner-work/cause-graph/impact/one-creatures-combat/`. Card
texts are from `uv run proof-kit card` (`cards.txt`), rule texts from `rules-lookup` on the
2026-06-19 rules file.

### The rules

- 509.1g (in part): "Each chosen creature still controlled by the defending player becomes
  a blocking creature. Each one is blocking the attacking creatures chosen for it."
- 509.1h (in part): "An attacking creature with one or more creatures declared as blockers
  for it becomes a blocked creature … A creature remains blocked even if all the creatures
  blocking it are removed from combat."
- 508.1k (in part): "Each chosen creature still controlled by the active player becomes an
  attacking creature. It remains an attacking creature until it's removed from combat or
  the combat phase ends, whichever comes first."
- 506.1 (in part): "The combat phase has five steps, which proceed in order: beginning of
  combat, declare attackers, declare blockers, combat damage, and end of combat."
- 506.4 (in part): "A creature that's removed from combat stops being an attacking,
  blocking, blocked, and/or unblocked creature."
- 509.3a and 509.3c (in part): "Whenever [a creature] blocks" and "Whenever [a creature]
  becomes blocked" generally trigger "only once each combat for that creature".
- 301.5a: "The creature an Equipment is attached to is called the 'equipped creature.'"
- 115.1 (in part): "The targets are object(s) and/or player(s) the spell or ability will
  affect."
- 603.7a (in part): "Delayed triggered abilities are created during the resolution of
  spells or abilities" (Glyph of Doom's and Venomous Breath's end-of-combat destroy).

No rule defines "this turn" for these relations, and the links cite none: the fact reads
the relation phase types, whatever its scope (`BlockPairing` `ThisTurn` or the current
combat).

### The rulings

- The owner's "THE BOARD-WIPE FAMILY'S BOUNDARIES" (3), 2026-12-13: a sweep of one
  combat's creatures is in the label and not served as a board wipe ("In the label, not
  served as wipes (Recommended)").
- The owner's "SWEEPS OF ALL ATTACKERS STAY BOARD WIPES", 2026-12-14: a sweep of ALL
  attacking or blocking creatures, whoever they fight, stays a board wipe ("Yes, they stay
  board wipes (Recommended)").
- The coordinator's G149 (2): "Another NAMED creature's combat (Glyph of Doom … Trial //
  Error; Venomous Breath; Gaze of the Gorgon) and an Equipment's creature's (Trailblazer's
  Torch) are one combat's creatures by the owner's first ruling: out of the wipe row and
  keys, in a later slice."
- The coordinator's G156: the class takes in a target (Glyph of Doom, Venomous Breath, Gaze
  of the Gorgon, Glyph of Reincarnation, Trial // Error), the trigger's own object (Ib
  Halfheart, Goblin Tactician), an Equipment's creature (Trailblazer's Torch) and "GIANT
  ALBATROSS ('for each creature that dealt damage to this creature this turn, destroy that
  creature'): the creatures that damaged the one card are that card's own fight, never the
  board; no board wipe by the owner's ruling (3)."

### The fact (commit fb2c992f)

`DeathLink.own_combat` becomes `DeathLink.one_combat`, one fact with one reader. A sibling
fact was not added because the row's view would read the two only together, and by the
rulings it is the same boundary: one combat's creatures.

It holds where the link's filter names creatures by their combat with ONE object the
ability names (`reads.combat_with_one_object`, which replaces `combat_with_its_source`):
phase's `BlockingSource`, or `CombatRelation` on the source, its target or an earlier
instruction's target (`_ONE_COMBAT_SUBJECTS`: `Source`, `ParentTarget`, `AnaphoricTarget`,
the three subjects phase writes on the whole bulk; a new subject fails closed and stays a
wipe). An `Or` holds where every arm does and an `And` where any arm does
(`reads._by_its_arms`, as before).

It also holds where a clause phase left unparsed, or typed without the relation, states
one: the recovery stage's existing mark "a combat relation" (`ConceptNode.unread`, from
the shared `clause_grammar.stated_limits`, whose `_COMBAT_RELATION_RX` names one object
only: "it's blocking", "blocking or blocked by it / ~ / this creature", "blocked by
target", "that dealt damage to it / ~ / this creature"). `deaths._with_unread`, which
already read that mark as the `CombatRelation` narrowing, now sets the fact beside it
(`_ONE_COMBAT_MARK`). A `retirement_canary` holds the three recovered sweeps
(Trailblazer's Torch, Ib Halfheart, Giant Albatross) to phase's `Unimplemented` leaf: once
phase types a clause, the typed filter must carry the fact and the case goes.

It does not hold for every attacking or blocking creature (phase's `Attacking` /
`Blocking`), whatever delivers the sweep, nor for the creatures that dealt damage to a
player (`DealtDamageThisTurn` with a player recipient: Retaliate, Restore the Peace).

### The reader (commit 7ec73601)

`labels.sweeps_for_the_row` refuses `one_combat` (it refused `own_combat`); `labels.sweeps`
keeps the link. The key views built on the row's view (`sweeps_away`, `kills_en_masse`,
`bounces_en_masse`, `shrinks_en_masse`) refuse it through it. Nothing else reads the fact.

### The census (`census.py`, `census_report.py`, `census-main.json`, `census-slice.json`, `census.txt`; whole bulk, 35,447 cards, 0 errors on either tree)

`census.py` ran on main (bb6f93f4) and on this slice, each on both trees' carriers.

15 links on 15 cards gain the fact, every card legal somewhere; each was read from its
text (`cards.txt`):

- a sweep (8): by the typed filter, Gaze of the Gorgon, Glyph of Doom, Venomous Breath
  (`AnaphoricTarget`) and Trial // Error (`ParentTarget`); by the recovery mark, Glyph of
  Reincarnation ("blocked by target Wall"), Ib Halfheart, Goblin Tactician (the trigger's
  Goblin), Trailblazer's Torch (the equipped creature) and Giant Albatross (the creatures
  that damaged it);
- a one-target link, read by nothing (7, by the mark, each the card's own combat): Goblin
  Snowman, Gomazoa, Tinder Wall, Urborg Panther, Vortex Elemental, Wall of Corpses, Wall
  of Vipers.

The 19 links on 18 cards that carried `own_combat` on main carry `one_combat`; no link
loses the fact.

The wider class (the re-census's `combat_class.txt`, "any attacking/blocking": 22 cards):
none carries it (Settle the Wreckage, Aetherize, Goblin Swine-Rider, Fight to the Death,
Angel of the Dire Hour, Electryte, Hezrou // Demonic Stench, …).

The views: the eight sweeps leave `sweeps_for_the_row`; the seven destroys and damages
leave `sweeps_away` and `kills_en_masse`, Trial // Error leaves `bounces_en_masse`. The
wipe rows (`labels.sweeps_for_a_row`, every board): none changes; no carrier is in a row
on any board on main. The removal
numbers (`impact.impact`, every board and side, on the 33 cards of either census): 297
compared, 0 changed.

No scored precon holds a card that gains the fact (`decks.txt`).

### Proof

- Tests (`test_links_wipe_row.py`, real cards; Venomous Breath new to the snapshot): Glyph
  of Doom, Venomous Breath, Trial // Error, Trailblazer's Torch, Ib Halfheart and Giant
  Albatross (with Battle-Scarred Goblin, Plague Wight, Abu Ja'far) carry `one_combat`, are
  no sweep for the row, in no board's row and out of the `sweep-label` search; Trial //
  Error has no `mass_bounce` key and Evacuation keeps it; Settle the Wreckage, Aetherize,
  Goblin Swine-Rider, Balefire Dragon, Electryte and Hezrou // Demonic Stench carry none
  and are sweeps for the row; `reads.combat_with_one_object` on the real filters; the
  canary. Each fails with its condition removed (`mutations.txt`): the row's view
  reading no fact fails the nine carriers and the `mass_bounce` test; a `CombatRelation`
  on its source only fails Glyph of Doom, Venomous Breath and Trial // Error (and their
  filter cases); the mark setting no fact fails Trailblazer's Torch, Ib Halfheart and
  Giant Albatross; the fact on every link fails the six sweeps that stay, Elite
  Javelineer, Evacuation's `mass_bounce` and four earlier wipe-row tests.
- The quick comparison against the kit baseline of main bb6f93f4 (`quick-18e0d135`,
  `quick-verdict.txt`): numbers on 35,447 cards, 850,728 cells, none moved; card basics 0;
  lanes changed on 1 card, Trial // Error, whose `mass_bounce|any|` ident goes and nothing
  else; both need-page boards 0 pages changed and 0 per-card values; the clean-card samples
  differ on 0; 0 loose or errored links. The link facts differ on 9,888 cards by the
  renamed key alone (`facts_diff.py`, `facts-diff.txt`: 0 cards differ with
  `own_combat` / `one_combat` set aside; the fact true on 18 cards on main and 33 here,
  the census's 15 gained and none lost), so no removal, mana, card or token number moved.
  The kit's `needs` worker peaked at 3.31 GB.
- The standing checks at 18e0d135 (`standing-checks-18e0d135.txt`,
  `standing-checks-report-18e0d135.txt`): a/b PASS (40 PASS, 0 known fail, 0 FAIL), c
  PASS: STANDING CHECKS PASS.
- Lint, format and `uvx ty check src/` clean. The whole mtg-utils suite (16,301 passed,
  973 skipped) and the whole deck-forge suite (3,023 passed), each once under an empty
  HOME and cache (`pytest-mtg-utils.txt`, `pytest-deck-forge.txt`).

### What stays known wrong

- The `mass_removal` lane keys: Glyph of Doom, Venomous Breath, Gaze of the Gorgon and
  Glyph of Reincarnation hold `mass_removal|you|` and `mass_removal|you|creature` (as do
  the five own-combat carriers) until the key slices switch them onto the views, which
  refuse them.
- Gomazoa's "Put this creature and each creature it's blocking on top of their owners'
  libraries" (and Vortex Elemental's "blocking or blocked by it") has a link for the card
  itself only (reach one, your own side, carrying the fact by the mark): the creatures in
  its combat have no link.
- The fact is read only on sweeps; on a one-target link it has no reader.

### Odd offers (both readings; settled at merge by the coordinator's G157: as built, the fact says what the text says and only the row's view reads it)

1. The seven one-target links that gain the fact (Goblin Snowman, Tinder Wall, Urborg
   Panther, Wall of Corpses, Wall of Vipers; Gomazoa and Vortex Elemental on the card
   itself): (a) as built, a fact with no reader on a one-target link, as on the eight
   own-combat one-target links before; (b) set the fact only on a link whose reach is
   `all`. Neither moves anything today.

### The independent check, the scoring run and the merge gate (the coordinator's, 2026-12-14)

- The independent check (`~/mtg/tuner-work/cause-graph/drafts/review-one-creatures-combat.md`,
  a checklist: one ident, no number): merge. All fifteen carriers' text names the
  removed creatures by their combat (Giant Albatross: their damage) with one creature;
  Settle the Wreckage, Aetherize and Goblin Swine-Rider take every attacker or blocker
  and carry nothing; an unknown `CombatRelation` subject reads false, so a new shape
  stays a board wipe; the recovery mark's grammar cannot match an "all attacking
  creatures" sentence; no reader of the old name `own_combat` is left.
- Scoring run N194 against N186 (the 55 precons): 0 changed pairs.
- The merge gate: the branch on main bb6f93f4; ONE full dump of the head eacac6f0 from
  main's checkout against main's baseline `f184511d…`
  (`~/mtg/tuner-work/cause-graph/impact/one-creatures-combat/dump-eacac6f0/`,
  `verdict-mine-eacac6f0.txt`): lanes on 1 card (Trial // Error); link facts on 9,888
  cards by the renamed field; numbers, card basics, link values and need pages on both
  boards none. CI's checks on that head pass (the whole mtg-utils suite 16,301 passed,
  deck-forge 3,023).

