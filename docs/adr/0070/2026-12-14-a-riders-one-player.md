## Amendment, 2026-12-14: a same-name rider that takes one player's permanents counts one player

The review of the slice "the extra 'other than the target' token reads no second share"
(`~/mtg/tuner-work/cause-graph/drafts/review-distinct-from-share.md`, section C, "The misread
scope") found three cards whose same-name rider takes ONE player's permanents by its text but
was read as every opponent's: Declaration in Stone, Deputy of Detention and Legion's End. On
main the misread is hidden (each card's number is its targeted half); that slice would expose
it (Declaration in Stone 0.791 to 1.237 opposing creatures a game on Commander). This slice
gives those links the existing fact `DeathLink.one_player`, by structure. Outputs:
`~/mtg/tuner-work/cause-graph/impact/rider-player-scope/` (the census `census.py`, its
outputs `census-links.txt` and `census.txt`; the job read `jobread_dump.py`,
`jobread-diff.txt`; the hand recomputation `hand-recomputation.txt` by `hand_inputs.py`,
`hand-inputs.txt`; the quick comparison `quick/` and `quick-verdict.txt`; the standing checks
`standing-checks.txt`; the suites `pytest-*.txt`).

### The texts and the rules

- Declaration in Stone: "Exile target creature and all other creatures its controller
  controls with the same name as that creature."
- Deputy of Detention: "exile target nonland permanent an opponent controls and all other
  nonland permanents that player controls with the same name as that permanent until this
  creature leaves the battlefield."
- Legion's End: "Exile target creature an opponent controls with mana value 2 or less and all
  other creatures that player controls with the same name as that creature."
- Every player's, for contrast: Maelstrom Pulse ("all other permanents with the same name as
  that permanent"), Sever the Bloodline, Echoing Truth, Bile Blight, Detention Sphere; every
  opponent's: Banishment ("all other nonland permanents your opponents control with the same
  name as that permanent").
- CR 110.2: "A permanent's controller is, by default, the player under whose control it
  entered the battlefield. Every permanent has a controller." One permanent, one controller:
  "its controller" and "that player" (the controller of the target) name one player.
- CR 109.5 ("The words 'you' and 'your' on an object refer to the object's controller …") is
  the rule for "you"; it does not name the target's controller, which is phase's
  `ParentTargetController`.

### The fix

phase names the swept permanents' controller on each of the three riders' mass filters as
`controller: ParentTargetController` (the controller of the object the ability targeted), and
the same structure on four more cards. `deaths._ONE_PLAYER`, the list of filter controllers
that name one player (read where a typed link's `one_player` is set), did not hold it. It
does now: one entry, no second mechanism, no card name, no text read. Phase keeps the scope on
all three, so no `misparsed_shapes` row. The "each player" exclusion
(`effect_owner_player_scope` in `EACH_PLAYER_SCOPES`) still applies.

### The census (whole bulk, 35,447 cards, no errors)

Links that gain `one_player` (on every build: none, your share, another's), each one
player's by its text:

| Card | Its text's scope | Link |
|---|---|---|
| Declaration in Stone | "creatures its controller controls" | move, same-name rider |
| Deputy of Detention | "permanents that player controls" | move, same-name rider |
| Legion's End | "creatures that player controls" | move, same-name rider |
| Legions to Ashes | "all tokens that player controls with the same name" | move, same-name rider |
| Alpha Brawl | "each other creature that player controls" | damage, reach all |
| Fear, Fire, Foes! | "each other creature with the same controller" | damage, reach all |
| Flames of the Raze-Boar | "each other creature that player controls" | damage, reach all |

No other link changes. Every same-name rider of the bulk (18 cards): the four above gain the
fact; Maelstrom Pulse, Sever the Bloodline, Echoing Truth, Echoing Ruin, Echoing Calm, Echoing
Decay, Wake of Destruction, Bile Blight, Homing Lightning, Izzet Staticaster, Detention Sphere
(every player's), Banishment (every opponent's), Dual Nature and Isle of Vesuva (every
player's tokens of a name) do not.

Numbers that change (`census.txt`; theirs = opposing creatures a game):

| Card | Board, side | Before | After |
|---|---|---|---|
| Alpha Brawl | Commander, theirs | 1.939 | 0.670 (its targeted link) |
| Alpha Brawl | Commander / Brawl / limited, any | 3.014 / 1.047 / 0.977 | 0.754 / 0.524 / 0.552 |
| Declaration in Stone | Commander, any | 0.962 | 0.865 |
| Deputy of Detention | Commander / limited, any | 1.000 / 0.777 | 0.825 / 0.766 |
| Flames of the Raze-Boar | Commander, any | 0.874 | 0.705 |
| Legion's End | Commander / limited, any | 0.962 / 0.726 | 0.791 / 0.722 |

The opposing number of six of the seven does not move: Declaration in Stone 0.791, Deputy of
Detention 0.825, Legion's End 0.791, Legions to Ashes 0.790, Fear, Fire, Foes! 0.770, Flames
of the Raze-Boar 0.705 on Commander, each its targeted half. Their riders' own values move on
Commander's opposing side only (one opponent of three; Brawl and limited have one opponent):
Declaration in Stone and Legion's End 0.619 to 0.206, Deputy of Detention 0.643 to 0.214,
Legions to Ashes 0.355 to 0.118, Fear, Fire, Foes! 0.476 to 0.159, Flames of the Raze-Boar
0.562 to 0.187, Alpha Brawl 1.939 to 0.646. Your own side does not move on any card (one
player there either way).

Rows: Alpha Brawl leaves Commander's board-wipe row (one use now takes one opponent's
creatures, under the row's line of 2 opposing creatures a use, `Board.wipe_line` (0.82 a use, 2.46
before); it stays in
the removal row); no other row moves. Lanes: no ident moves
on the seven. The interaction job read (`jobread_dump.py`, copied unchanged, over the 32,566
legal cards): no card changes. None of the 55 scored precons holds one of the seven.

### The hand recomputation

Declaration in Stone's rider on Commander: cast_by(2) 0.86717 (arrival modelled with
limited's hold, stated, over the measured reaches) x 1 player x 1.64 creatures (the board's)
x 0.29 (the board's token share, carried for the same name) x 0.5 (`other_narrowing`,
stated, for `DistinctFrom`) = 0.20621; built 0.206213. Every opponent's (before): x 3 =
0.61864, built 0.618639. Maelstrom Pulse by the same arithmetic: cast_by(3) 0.85680 x 3 x
1.64 x 0.29 x 0.5 = 0.61124, built 0.611241 before and after. After the waiting
`DistinctFrom` slice Declaration in Stone's rider reads 0.412 (the review of that slice,
section C). Alpha Brawl's sweep on Commander: cast_by(8) 0.78804 x 1 player x 1.64 x 1.00
(unsized, E15) x 0.5 (`DistinctFrom`, stated) = 0.6462, built 0.646193; before x 3 =
1.9386, built 1.938578; the card now reads its damage back, 0.669573.

### The proof

- Tests on real cards (`test_links_rider_one_player.py`; the snapshot gains Deputy of
  Detention, Legion's End, Sever the Bloodline and Banishment): the three riders carry
  `one_player`; Maelstrom Pulse's, Sever the Bloodline's and Banishment's do not;
  Declaration in Stone's rider reads inside [0.195, 0.215] on Commander; its number stays
  its targeted half (0.791). With `ParentTargetController` taken out of `_ONE_PLAYER`, the
  three carrier cases and the value test fail (4 of 8); with the controller test dropped
  (`one_player` on every reach-all link), the three contrast cases fail (3 of 8).
- Both whole suites under an empty HOME and cache: mtg-utils 16,359 passed and 973 skipped,
  deck-forge 3,023 passed (`pytest-mtg-utils.txt`, `pytest-deck-forge.txt`); lint, format and
  `ty` clean.
- The quick comparison against main 1ea69b1d's baseline (`quick-verdict.txt`): link facts
  differ on the census's 7 cards and no other, 0 loose or errored; numbers move on Alpha
  Brawl alone (`theirs`, `events`, `wipe_row`); lanes 0; the clean-card samples (300 a
  format) differ on 0; Commander need pages 66 in order and 69 in values, every moved value
  a census card's (`quick-needs-movers.txt`: Alpha Brawl 69, Flames of the Raze-Boar 40,
  Deputy of Detention, Legion's End and Declaration in Stone 2 each, Fear, Fire, Foes! 1);
  Fear, Fire, Foes! and Flames of the Raze-Boar leave "kills the commander's toughness
  change makes" (one opponent's creatures); Historic Brawl's pages do not move.
- The standing checks (`standing-checks.txt`, 8eeaf879): PASS.

### What stays known wrong

- Deputy of Detention's, Legion's End's, Legions to Ashes', Flames of the Raze-Boar's and
  Alpha Brawl's sweeps of "that player" read `whose` `either`, though the target is a
  creature or permanent an opponent controls, so "that player" is an opponent and the sweep
  takes nothing of yours: their own-side values (Legion's End's rider 0.343 on Commander,
  Alpha Brawl's 1.076) are not given by their text. The side of `ParentTargetController` is a
  read of its own (the parent target's controller), not this scope read: the odd offer below.
- The `DistinctFrom` token's second stated half (the waiting slice). Alpha Brawl's, Flames
  of the Raze-Boar's and Fear, Fire, Foes!'s "each other creature" read that stated half
  too, and the waiting slice keeps it there (it drops the half only beside a same-name
  token). Alpha Brawl's number now rests on its damage-back link, read as a sure kill at
  `kill_level` with `counts` `power:yours`, though the target dies only if that player's
  other creatures have enough power.
- Alpha Brawl's second link reads no target (the backlog, "Targeted removals read
  untargeted").

### Odd offers (both readings; settled at merge by the coordinator's G162: (1) reading (b), in a slice of its own; (2) as built)

1. The own side of a "that player" sweep after a target an opponent controls. (a) As built:
   `whose` `either`, the sweep read on your side too (Deputy of Detention, Legion's End,
   Legions to Ashes, Flames of the Raze-Boar, Alpha Brawl). (b) Read the side of
   `ParentTargetController` from the parent target's filter (an opponent's), so these
   sweeps are `theirs` and read nothing on your side.
2. Alpha Brawl on Commander's board-wipe row. (a) As built: one player's creatures, under the
   row's line, out of the row (as every sweep of one player's creatures is read). (b) Keep a
   sweep of one opponent's whole board in the row.

### The independent review, the scoring run and the merge gate (the coordinator's, 2026-12-14)

- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-rider-player-scope.md`):
  merge after text fixes, applied. All seven cards sweep one player's permanents, the
  controller of the spell's single target; `one_player` is read only by the number; its
  hand recomputation of Alpha Brawl's sweep matches the code before and after (1.9386 and
  0.6462); its mutation (the entry removed) fails four tests. It found no test pinned
  Alpha Brawl, the one mover the tuner reads: added
  (`test_alpha_brawl_sweeps_one_opponents_creatures_on_commander`).
- The coordinator's G162: the own side of a "that player" sweep after a target an
  opponent controls is read in a slice of its own (the backlog); Alpha Brawl out of
  Commander's board-wipe row as built.
- Scoring run N199 against N186 (the 55 precons): 0 changed pairs.
- The merge gate: the branch rebased onto main 2535514d; ONE full dump of the rebased
  head 265491b4 (the merged head's source tree is equal to it; a test and text were
  added after) from main's checkout against main's baseline `a6c705a8…`
  (`~/mtg/tuner-work/cause-graph/impact/rider-player-scope/dump-265491b4/`,
  `verdict-mine-265491b4.txt`): numbers on 1 card (Alpha Brawl: the opposing side, the
  events count, the wipe row); link facts and link values on the 7 cards, none loose or
  errored; lanes and card basics none; need pages 66 on the Commander board by these
  cards' values, none on Historic Brawl's. CI's checks pass on 265491b4 and again on the
  merged head with the added test.

