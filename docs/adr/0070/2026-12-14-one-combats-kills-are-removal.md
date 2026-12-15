## Amendment, 2026-12-14: a kill of one combat's creatures is served as removal

The board-wipe keys refuse a sweep of the creatures in ONE creature's combat
(`DeathLink.one_combat`, the amendments "a sweep of one other creature's combat is no
board wipe" and "the board-wipe lanes become labels, part two"). But the `removal|you|` key
emits on `labels.removes_one`, which took reach one only, so the cards that left
`mass_removal` held no removal ident (the backlog's "Left by the board-wipe keys' part
two" (a)). This slice adds one arm to the view. Outputs:
`~/mtg/tuner-work/cause-graph/impact/one-combat-removal-key/`. Card texts are from `uv run
proof-kit card` (`cards.txt`), rule texts from `rules-lookup` on the 2026-06-19 rules file.

### The rules and rulings

- 115.1 (in part): "Some spells and abilities require their controller to choose one or
  more targets for them. … These targets are declared as part of the process of putting
  the spell or ability on the stack."
- 115.10a: "Just because an object or player is being affected by a spell or ability
  doesn't make that object or player a target of that spell or ability. Unless that object
  or player is identified by the word "target" in the text of that spell or ability, or
  the rule for that keyword ability, it's not a target."
- The owner's boundary (3) of 2026-12-13 ("THE BOARD-WIPE FAMILY'S BOUNDARIES"): "A SWEEP
  OF ONE COMBAT'S CREATURES IS IN THE LABEL AND NOT SERVED AS A BOARD WIPE". His words: "In
  the label, not served as wipes (Recommended)".
- The owner's removal boundaries of 2026-12-12: "untargeted, combat-tied, delayed and
  granted kills are in the `removal` key and served".

### The arm (commit 134e4220)

`labels.removes_one` required `link.reach == "one"`; it now requires `link.reach == "one"
or link.one_combat`. Every other test of the view stands: `removes`, not lands alone, no
planeswalker's ultimate, and the route (destroy, damage, a tuck, a `GenericEffect` shrink,
a sacrifice of a target). The `removal|you|target` subject keeps its own test
(`labels.removes_a_target`): the creatures in a combat are named by no "target" (CR
115.10a), so no such link is `targeted` and none gains `target`. The `removal` lane's
docstring says so.

### The census (`census.py`, `census.json`, `census.txt`; whole bulk, 35,447 cards, 0 errors)

`census.py` reads every face tree's leave links as the lane does, the view with the arm
off (the link read with `one_combat` false) against the view as built. 13 cards gain the
view, every one legal somewhere, none the `target` subject; each read from its text:

- one other creature's combat: Venomous Breath, Gaze of the Gorgon ("destroy all creatures
  that blocked or were blocked by it this turn"), Glyph of Doom, Glyph of Reincarnation
  ("blocked by" a target Wall), Ib Halfheart, Goblin Tactician (the trigger's Goblin),
  Trailblazer's Torch (the equipped creature), Giant Albatross (the creatures that dealt
  damage to it, "unless its controller pays 2 life");
- the card's own combat: Abu Ja'far, Kjeldoran Frostbeast ("destroy all creatures blocking
  or blocked by" it), Defiant Vanguard, Cathedral Membrane ("each creature it blocked"),
  Battle-Scarred Goblin, Fire Juggler ("each creature blocking it", Fire Juggler on a won
  clash).

The brief's seven are among them; the other six held no removal ident before the board-wipe
keys either (Kjeldoran Frostbeast left `mass_removal` with them; Battle-Scarred Goblin,
Fire Juggler and the three G149 cards never held it).

The other `one_combat` carriers: ten reach-one links already held `removal|you|` and
`removal|you|target` by their targeted link ("target creature blocking or blocked by" the
card: Cromat, Flowstone Salamander, Goblin Javelineer, Goblin Snowman, Godo's Irregulars,
Knight of Dusk, Steadfast Armasaur, Tinder Wall, Urborg Panther, Wall of Corpses), unchanged.
Not taken, by their route: the `PumpAll` shrinks Plague Wight, Knight of Valor, Baneblade
Scoundrel // Baneclaw Marauder (`debuff_makers|any|`), Trial // Error's bounce
(`bounce_tempo|you|`), Wall of Nets's exile (`exile_until_leaves|you|`); Gomazoa, Vortex
Elemental and Wall of Vipers are no removal.

The readers of `removal|you|`: the "Removal / interaction" avenue serves the bare ident and
now offers the 13 cards. The `removal` preset (so `roles.is_interaction` and the
interaction count where no board is measured) reads `removal|you|target` only: unchanged.
The crimes page reads `crime_makers|you|`: unchanged. No scored precon holds any of the 13
(`decks.txt`).

### Proof

- Tests (`test_links_wipe_row.py`, real cards, no new name): Venomous Breath, Glyph of
  Doom and Abu Ja'far have a `one_combat` link in the view and hold exactly
  `removal|you|`, no `target`, no `mass_removal`; Settle the Wreckage and Goblin
  Swine-Rider carry no `one_combat`, have no link in the view, no `removal|you|`, and keep
  `mass_removal`. With the arm removed the three positive cases fail; with the arm
  reading reach `all` in place of the fact, Goblin Swine-Rider's case fails (Settle the
  Wreckage's exile is no route of the view either way).
- The quick comparison against the kit baseline of main 4836f371 (`quick`,
  `quick-verdict.txt`, `lanes-diff.txt`): numbers on 35,447 cards, 850,728 cells, none
  moved; card basics 0; link facts 0 cards, 0 loose or errored; lanes changed on the
  census's 13 cards and no other: each gains `removal|you|`, and Kjeldoran Frostbeast also
  loses `voltron_matters|you|carrier|low` (the membership floor's commander-damage
  fallback, which fires only on a card with no other high-confidence plan: the removal
  ident is one); both need-page boards 0 pages changed, 0 per-card values; the clean-card
  samples differ on 0. The removal number, the removal and wipe rows and the interaction
  job read read no `removes_one` (its one reader is the lane, by `KEY_VIEWS`) and no link
  fact moved.
- The standing checks at 1a6e95c1 (`standing-checks-1a6e95c1.txt`, `standing-checks-run.txt`):
  a/b PASS (40 PASS, 0 known fail, 0 FAIL), c PASS: STANDING CHECKS PASS.
- Lint, format and `uvx ty check src/` clean; the whole mtg-utils and deck-forge suites
  once each under an empty HOME and cache (`pytest-mtg-utils.txt`, `pytest-deck-forge.txt`).

### What stays known wrong

- The interaction job read (`job_quality/removal.py`) takes no sweep, so the 13 cards have
  no answer there: a removal upgrade cannot be gated by their quality (the backlog).
- The shrinks of one combat's creatures (Plague Wight, Knight of Valor, Baneblade
  Scoundrel) hold no removal key: the key takes a `GenericEffect` shrink only (the
  backlog).

### Odd offers (both readings; settled at merge by the coordinator's G161: each as built)

1. Kjeldoran Frostbeast loses `voltron_matters|you|carrier|low`: (a) as built, the floor's
   fallback no longer fires once its end-of-combat kill is a plan (the reading (b) of the
   part two amendment's offer, which the coordinator's G158 left standing as built); (b)
   keep the carrier ident beside the removal one.
2. Giant Albatross and Fire Juggler are conditional ("you may pay {1}{U}", "unless its
   controller pays 2 life"; "If you win" a clash): (a) as built, in the key as other
   conditional removal is; (b) out of the key while the condition is another player's or a
   clash.
3. Cathedral Membrane and Defiant Vanguard kill only creatures their own blocker blocked,
   your opponents' attackers, and Ib Halfheart and Trailblazer's Torch the blockers of your
   own creature: (a) as built, removal of opposing creatures; (b) a combat deterrent and no
   removal to serve on the "Removal / interaction" avenue.

### The independent check, the scoring run and the merge gate (the coordinator's, 2026-12-14)

- The independent check (`~/mtg/tuner-work/cause-graph/drafts/review-one-combat-removal-key.md`,
  a checklist: thirteen cards' ident, no number): merge. All thirteen cards' text kills
  or damages the creatures in one creature's combat (Giant Albatross: those that damaged
  it); one condition is added to `removes_one` and nothing else reads the view; no card
  gains the `target` subject; the coordinator's rebase onto main 1ea69b1d (two text
  conflicts: a test docstring and the backlog) dropped and doubled nothing.
- The coordinator's G161: the odd offers as built. Combat-tied kills are in the
  `removal` key by the owner's boundary of 2026-12-12, conditional (Giant Albatross,
  Fire Juggler) or a deterrent on a blocker (Cathedral Membrane, Defiant Vanguard) or
  not; Kjeldoran Frostbeast's voltron fallback ident stops once it has a plan.
- Scoring run N198 against N186 (the 55 precons): 0 changed pairs.
- The merge gate: the branch rebased onto main 1ea69b1d; ONE full dump of the rebased
  head 02e6c37b from main's checkout against main's baseline `39cd607c…`
  (`~/mtg/tuner-work/cause-graph/impact/one-combat-removal-key/dump-02e6c37b/`,
  `verdict-mine-02e6c37b.txt`): lanes on 13 cards; numbers, card basics, link facts,
  link values and need pages on both boards none. CI's checks on that head pass (the
  whole mtg-utils suite 16,356 passed, deck-forge 3,023).

