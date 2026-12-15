## Amendment, 2026-12-15: a "that player" sweep after a target an opponent controls takes nothing of yours

The rider's one-player slice (ADR-0070's amendment "a same-name rider that takes one player's
permanents counts one player") left five cards whose sweep of "that player's" permanents follows a
target that must be an opponent's, read `whose` `either`, so the number counted creatures of YOURS
their text never takes (on Commander: Alpha Brawl 1.076 a game, Deputy of Detention 0.714, Legion's
End 0.687). The coordinator's G162 settled that slice's first odd offer as reading (b), in a slice of
its own: this one. Outputs: `~/mtg/tuner-work/cause-graph/impact/that-player-side/` (the census
`census.py` and its output `census.txt`; the job read `jobread_dump.py`, `jobread-diff.txt`; the
hand recomputation `hand-recomputation.txt` by `hand_inputs.py`, `hand-inputs-base.txt`,
`hand-inputs-new.txt`; the quick comparison `quick/` and `quick-verdict.txt`; the standing checks
`standing-checks.txt`; the suites `pytest-*.txt`).

### The texts and the rules

- Alpha Brawl: "Target creature an opponent controls deals damage equal to its power to each other
  creature that player controls, then each of those creatures deals damage equal to its power to
  that creature."
- Deputy of Detention: "… exile target nonland permanent an opponent controls and all other nonland
  permanents that player controls with the same name as that permanent until this creature leaves
  the battlefield."
- Legion's End: "Exile target creature an opponent controls with mana value 2 or less and all other
  creatures that player controls with the same name as that creature. …"
- Legions to Ashes: "Exile target nonland permanent an opponent controls and all tokens that player
  controls with the same name as that permanent."
- Flames of the Raze-Boar: "… deals 4 damage to target creature an opponent controls. Then … deals
  2 damage to each other creature that player controls if you control a creature with power 4 or
  greater."
- Two more by the same structure, a second target rather than a sweep: Mutiny and Breaking of the
  Fellowship ("Target creature an opponent controls deals damage equal to its power to another
  target creature that player controls.").
- Either side's, for contrast: Declaration in Stone ("Exile target creature and all other creatures
  its controller controls with the same name …") and Fear, Fire, Foes! ("… X damage to target
  creature and 1 damage to each other creature with the same controller"): the target is any
  creature, so its controller can be you.
- CR 110.2: "A permanent's controller is, by default, the player under whose control it entered the
  battlefield. Every permanent has a controller." CR 608.2b: "If the spell or ability specifies
  targets, it checks whether the targets are still legal. … If all its targets, for every instance
  of the word 'target,' are now illegal, the spell or ability doesn't resolve." So the target is
  "a creature an opponent controls" when the spell resolves, and "that player" (its controller) is
  an opponent (CR 102.3: "the player’s opponents are all players not on their team").
- CR 109.5 ("The words 'you' and 'your' on an object refer to the object's controller …") names the
  spell's controller, not the target's; phase names the target's controller
  `ParentTargetController`.

### The fix

phase writes the swept (or second-targeted) permanents' filter with `controller:
ParentTargetController`; `deaths`' whose read found no side in it and fell to `either`. The death
family's read of whose an object is, `deaths._it_side`, now reads such a filter by the side of the
object the ability names: the ability's object target, `reads.root_target_filter` (which
`ParentTargetController` resolves through), by its side, `reads.filter_controller_side`: the same
read the terms record's object controller (`terms._Builder._object_controller`) and the lanes
(`lanes.core_makers`) already make. An opponent's target gives `theirs`, one of yours `yours`, any
creature `either` (unchanged). One read extended, no second mechanism, no card name, no text read.

### The census (whole bulk, 35,447 cards, no errors)

Links whose `whose` changes, on every build (none, your share, another's), each `either` to `theirs`
and each another player's by its text: Alpha Brawl (damage, reach all), Deputy of Detention,
Legion's End, Legions to Ashes (move, reach all, the same-name rider), Flames of the Raze-Boar
(damage, reach all), Mutiny and Breaking of the Fellowship (damage, reach one: the second target).
No other link and no other fact changes. Every `ParentTargetController` instruction of the bulk (40
cards, `census.txt`): the seven above are those whose object target is an opponent's and whose
link read `either`; Declaration in Stone and Fear, Fire, Foes! (any creature) stay `either`; Azula,
Cunning Usurper and Divine Gambit already read `theirs`, Chain of Vapor `yours`; every other one
(the "that player sacrifices" edicts, Burning Sands, Liliana of the Veil and the rest) has an object
target of no side, or no leave link, and does not move.

Numbers that change (`census.txt`; creatures a game; "any" is the side a page watching any creature
dying reads):

| Card | Side | Commander | Brawl | limited |
|---|---|---|---|---|
| Alpha Brawl | yours | 1.076 → 0 | 0.613 → 0 | 0.553 → 0 |
| Alpha Brawl | any | 0.754 → 0.670 | 0.524 → 0.468 | — |
| Deputy of Detention | yours | 0.714 → 0 | 0.437 → 0 | 0.879 → 0 |
| Deputy of Detention | any | — | — | 0.777 → 0.766 |
| Legion's End | yours | 0.687 → 0 | 0.406 → 0 | 0.821 → 0 |
| Legion's End | any | — | — | 0.726 → 0.722 |
| Legions to Ashes | yours | 0.197 → 0 | 0.103 → 0 | 0.144 → 0 |
| Flames of the Raze-Boar | yours | 0.312 → 0 | 0.298 → 0 | 0.261 → 0 |
| Mutiny | yours | 0.637 → 0 | 0.489 → 0 | 0.514 → 0 |
| Mutiny | any | 0.837 → 0.716 | 0.639 → 0.358 | 0.667 → 0.400 |
| Breaking of the Fellowship | yours | 0.644 → 0 | 0.496 → 0 | 0.513 → 0 |
| Breaking of the Fellowship | any | 0.846 → 0.724 | 0.648 → 0.363 | 0.666 → 0.399 |

The opposing side (`theirs`) does not move on any card on any board (Alpha Brawl 0.670, Deputy of
Detention 0.825, Legion's End 0.791 on Commander, each before and after). Rows: no removal or
board-wipe row moves on any board. Lanes: no ident moves. The interaction job read
(`jobread_dump.py`, copied unchanged, over the 32,566 legal cards): Mutiny and Breaking of the
Fellowship 0.26 to 0.30 (their answer is now `opp_only`), no other card. None of the 55 scored
precons holds one of the seven.

### The hand recomputation

Alpha Brawl's own side on Commander before the fix (`hand-recomputation.txt`): cast_by(8) of the instant-or-sorcery arrival class 0.78804 (a plain on-curve cast_by(8) is 0.835)
(arrival modelled with limited's hold, stated, over the measured reaches) x 1 player x 2.73 of your
creatures (the board's) x 1.00 (unsized, E15) x 0.5 (`other_narrowing`, stated, for `DistinctFrom`)
= 1.07567; built 1.075675: your creatures counted, which the text never takes. After: 0. Its
opposing side: the sweep 0.78804 x 1.64 x 1.00 x 0.5 = 0.64619 (built 0.646193) and the damage back
0.669573, the card the better of the two, 0.669573, before and after. Legion's End's rider on your
side before: 0.86717 x 2.73 x 0.29 (token share, carried) x 0.5 = 0.68654, built 0.686538; after 0.

### The proof

- Tests on real cards (`test_links_that_players_side.py`; the snapshot gains Legions to Ashes,
  Flames of the Raze-Boar and Fear, Fire, Foes!): the five read `theirs` on their sweep on every
  share and 0 on your own side on Commander, every counted link and the card; Declaration in Stone
  and Fear, Fire, Foes! keep `either`. With the new branch of `_it_side` switched off, the ten
  cases of the five fail (10 of 12); with it returning `theirs` whatever the target, the two
  contrast cases fail (2 of 12).
- Both whole suites under an empty HOME and cache: mtg-utils 16,433 passed and 973 skipped,
  deck-forge 3,023 passed (`pytest-mtg-utils.txt`,
  `pytest-deck-forge.txt`); lint, format and `ty` clean.
- The quick comparison against main b1c0b86a's baseline (`quick-verdict.txt`): numbers move on the
  census's 7 cards and no other, on the `yours` side only; link facts differ on the same 7 cards,
  0 loose or errored; lanes 0; card basics 0; the clean-card samples (300 a format) differ on 0.
  Need pages (`needs_cmp.py`, `quick-needs-movers.txt`): every moved entry is a census card's, none
  enters a page; on the Commander board 251 pages change in order as the seven leave the pages of
  creatures dying or leaving and of the commander dying or leaving (Alpha Brawl, Mutiny, Breaking
  of the Fellowship and Flames of the Raze-Boar 213 pages each; Deputy of Detention, Legion's End
  and Legions to Ashes 34), and Alpha Brawl's, Mutiny's and Breaking of the Fellowship's values
  move on 38 more (their "any" side); on Historic Brawl's 150, the same cards but Alpha Brawl
  (not legal there).
- The standing checks (`standing-checks.txt`, f61b1d7b): PASS.

### What stays known wrong

- The side is read with no unit (`filter_controller_side`), so a target's controller that
  the overlay corrections re-read would not reach it; no card in the census has one.

- Alpha Brawl's damage-back link reads as a sure kill at `kill_level` with `counts`
  `power:yours`, though the target dies only if that player's other creatures have enough power;
  its second link reads no target (the backlog, "Targeted removals read untargeted"); its "each
  other creature" keeps the stated `DistinctFrom` half.
- The other object-controller tags (`ParentTargetOwner`, `TriggeringSourceController`, …) are not
  read by the side of their object; no card of the census needs it.

### Odd offers (both readings; settled at merge by the coordinator's G165: as built)

G165: a second target "that player controls" after a first target an opponent controls is
that opponent's, the same decision as the sweeps (Mutiny, Breaking of the Fellowship).

1. Mutiny and Breaking of the Fellowship, outside the five the brief named. (a) As built: the same
   read gives their second target ("another target creature that player controls") `theirs`, so
   their own side goes to 0 and their interaction job read rises 0.26 to 0.30 (`opp_only`). (b)
   Keep the fix to sweeps (reach all) only, leaving these two `either` for now.

### The independent review, the scoring run and the merge gate (the coordinator's, 2026-12-15)

- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-that-player-side.md`):
  merge after text fixes, applied. Each mover's first target must be an opponent's; one
  shared read is reused; eight of the thirty-three `ParentTargetController` cards that do
  not move were sampled, each with its reason; its hand recomputation of Alpha Brawl's
  own side before the fix equals the code's (1.07567); the removal job read of Mutiny and
  Breaking of the Fellowship rises 0.26 to 0.30 by the module's own `opp_only` weight and
  no other card's moves; its mutation (the new branch always `either`) fails 10 of 12
  tests. A test pinning Mutiny was added after it.
- The coordinator's G165: the second target "that player controls" is that opponent's,
  as built.
- Scoring run N202 against N186 (the 55 precons): 0 changed pairs.
- The merge gate: the branch on main b1c0b86a; ONE full dump of the head fac44e3f (the
  merged head's source tree is equal to it; a test and text followed) from main's
  checkout against main's baseline `0c565fa5…`
  (`~/mtg/tuner-work/cause-graph/impact/that-player-side/dump-fac44e3f/`,
  `verdict-mine-fac44e3f.txt`): numbers on the own side of 7 cards and no other value;
  link facts and link values on those seven, none loose or errored; lanes and card
  basics none; need pages 251 on the Commander board and 150 on Historic Brawl's, by
  these cards leaving the pages about your own creatures. CI's checks pass on the merged
  head.

