## Amendment, 2026-12-14: a delayed trigger's check of its own object reaches its link

Berserk says "At the beginning of the next end step, destroy that creature if it attacked
this turn." Phase puts the check on the clause that creates the delayed triggered ability,
not on the ability's body. The shared condition read (`reads.gating_wrappers`) does not
cross from a body to the clause that creates it, except for the record's "if you do" read,
and that is deliberate. So the destroy link had no condition and no narrowing. The card read
as a plain kill: its interaction job read was 0.57, and a precon took it as an interaction
upgrade (the owner's "Merge now, Berserk next"). This slice follows the verifier's
recommendation (`verify-job-read-links-fix1.md`, section D, item 4). The creating clause's
check of the body's OWN object goes into that link's `narrowed`. The wider reading is not
built: every creating clause's condition carried to its body, which would touch 46 cards.
Outputs are in `~/mtg/tuner-work/cause-graph/impact/delayed-condition/`:
- card texts come from `proof-kit card`, and rule texts from `rules-lookup` on the
  2026-06-19 rules file;
- probes: `probe.py`, `probe_terms.py`, `numbers.py` (with `--as` for the candidates);
- the census: `census_dump.py` → `census-<tree>.json.gz`, then `analyse.py` → `census.txt`;
- the job read: `jobread_dump.py`, copied unchanged, → `jobread-<tree>.json.gz`;
- the hand recomputation: `recompute.py` → `recompute.txt`;
- `mutations.txt`, the quick comparison (`quick/`, `quick-verdict.txt`) and
  `standing-checks.txt`.
Each script was run on scratch archives of main b94fd5cb and of 91118d26.

### The rules

- CR 603.7: "An effect may create a delayed triggered ability that can do something at a
  later time. A delayed triggered ability will contain 'when,' 'whenever,' or 'at,'
  although that word won't usually begin the ability."
- CR 603.7a: "Delayed triggered abilities are created during the resolution of spells or
  abilities, as the result of a replacement effect being applied, or as a result of a
  static ability that allows a player to take an action. A delayed triggered ability won't
  trigger until it has actually been created, even if its trigger event occurred just
  beforehand. [...]"
- CR 603.4: an "if" is an intervening "if" only when it "immediately follows a trigger
  condition" ("The word 'if' has only its normal English meaning anywhere else in the text
  of a card"). Berserk's "if it attacked this turn" comes after the effect, so it is not an
  intervening "if". It is a check of the creature that is made as the delayed trigger
  resolves at the next end step. The trigger itself always triggers. Berserk's one ruling
  (2026-03-20): "If the target permanent stops being a creature before the next end step,
  it is still destroyed when the delayed trigger resolves." Angrath, the Flame-Chained has
  the same shape ("Sacrifice it at the beginning of the next end step if it has mana value
  3 or less"), and its ruling says it outright: the mana value "is checked only as the
  delayed triggered ability from Angrath's second ability resolves during the end step."
- CR 508.4: a creature put onto the battlefield attacking is "attacking" but, "for the
  purposes of trigger events and effects, they never 'attacked.'"

### The fact

`reads.delayed_object_check(root, node)` is one shared read. It handles an instruction that
is the first clause of a delayed triggered ability's body (`reads._delayed_creator`: the
`CreateDelayedTrigger` whose `effect` is that clause) and that acts on the parent target
(`ParentTarget`, the object the creating clause's check names). For such an instruction it
returns `reads.target_check` of the creating clause's condition: a `TargetMatchesFilter`
over a `Typed` filter. For any other instruction it returns `None`. That includes a
turned-over check (`Not`) and every other condition of the creating clause.

`deaths._target_check` already reads an instruction's own clause. When that clause has no
check, it now falls back to this read. So the link carries the check exactly as an
instruction's own check is carried: the narrowing from `_narrowing(check)`, the types from
`filter_core_types`, and `carries` including `narrowed`.

The record needed no change. The creating clause's condition is that clause's own target
check, and `terms._read_as` already marks it `read_as` `narrowed` (`probe_terms.py`:
Berserk, Angrath and Scars of the Veteran: `TargetMatchesFilter`, `clause`, `narrowed`).
So if that condition is ever carried to the body, a link that holds the narrowing will not
also read it as a condition (`terms.carried`). The read is structural only: no card name,
no oracle text and no number.

### The narrowing value, and why

The token is phase's own predicate, `AttackedThisTurn`. Before this slice, no link on the
bulk carried it. The board had no reading for it, so it fell to `other_narrowing`, a stated
default.

The board now reads it as `Attacking`, through one constant, `impact._ATTACKED`. It is in
`_COMBAT_STATES`, and in the per-use "combatant" and attackers reads and the timed-sweep
exclusion. `Board._names_one` gives it `attacking_in_an_attack` (0.69, measured on limited
by E20: a card held until an attack finds that share of creatures attacking; stated for
Brawl and Commander). The creatures that attacked in a turn are the ones that were
attacking in it (CR 508.4 differs only for a creature put onto the battlefield attacking,
for which the board has no share).

The player who casts Berserk on an opposing attacker TIMES it ("Cast this spell only before
the combat damage step"), the same way a card naming an attacking creature is held until an
attack. Today a timed kill with a combat narrowing is read this way:
`Board.narrowing_basis` returns `(None, "combat")`, which is main's share reading. In
`per_use`, a combatant link is not aimed. Its creature "is there whenever the use comes", so
one target takes `min(1, there)` with `there = opponents × creatures × 0.69`. A single-target
kill keeps `kill_level` (`_levelled`).

### The census, whole bulk (35,447 cards; `census.txt`)

- **Link facts:** 2 cards change, each on the record, `you` and `another` builds.
  - Berserk's delayed destroy: `narrowed` [] → [`AttackedThisTurn`].
  - Angrath, the Flame-Chained's delayed sacrifice: `narrowed` [] → [`Cmc:LE:3`], which its
    text gives ("if it has mana value 3 or less").

  No card gains a narrowing its text does not give. Of the 6 creators the verifier counted,
  the other four take nothing:
  - Scars of the Veteran's body puts counters and has no leave link.
  - Nettling Imp's, Norritt's and Mirror-Style Master's checks are turned over (`Not`), and
    Mirror-Style Master's body exiles a tracked set.
- **Removal numbers** (before → after):
  - Berserk on Brawl, theirs: 0.7255 → 0.6808 (events alike). Brawl has one opponent, and
    that opponent's attackers average fewer than one.
  - Berserk on Commander (theirs 0.7830, yours 0.8558) and on limited: unchanged.
  - Angrath, its own side: Commander 0.6034 → 0.5494, Brawl 0.4593 → 0.4066, limited
    0.5449 → 0.4951 (× the share of creatures of mana value 3 or less).
- **Removal- and wipe-row answers:** none flip.
- **Lanes:** none change (the 418 cards with a delayed leave link were read on both trees).
- **Interaction job read:** Berserk only, 0.57 → 0.35. Its answer is conditional now (any
  narrowing that is no type word), with `unconditional` and `cheap_instant_unconditional`
  both 1 → 0. Angrath has no answer on either tree.

### The hand recomputation (`recompute.py` → `recompute.txt`)

Berserk on the Commander board:
- Its link is a single-target removal of a creature, so it reads the removal arrival class
  (`impact.spell_class`).
- Uses = Σ arrival(MV 1, removal)[t] × reaches[t] = 0.8558. This is the share of seen copies
  cast: E29 v1.1, modelled with limited's hold for Commander (stated); `reaches` comes from
  the Commander engine games.
- There = 3 opponents × 1.64 creatures (engine games) × 0.69 = 3.39 ≥ 1, so one creature is
  taken.
- Kill level = 0.915 (E31, carried to every timed single-target delivery).
- Theirs = 0.8558 × 1 × 0.915 = 0.7830. `impact()` gives 0.7830, inside [0.7752, 0.7909].
- Yours = 0.8558 × min(1, 2.73 × 0.69) = 0.8558. `impact()` gives 0.8558, inside
  [0.8472, 0.8643].

### The proof

`tests/mtg-utils/test_links_delayed_object_check.py` checks, on real cards:
- Berserk's link carries `AttackedThisTurn` and no condition.
- Berserk's number is 0.7830 on Commander and 0.681 on Brawl.
- Berserk's job read is 0.35.
- Nettling Imp reads as before: `ControlledContinuouslySinceTurnBegan`, `Non:Wall`, no
  condition. It does not move.
- Goblin Ski Patrol's delayed sacrifice has no narrowing and keeps its condition (an
  activation restriction).
- In Thrall to the Pit's kicked sacrifice has no narrowing.

`mutations.txt` shows the tests catch each mutation:
- With the fix removed, the three Berserk tests fail.
- With a turned-over check carried as the check, the Nettling Imp test fails.
- With any creating-clause condition carried, the In Thrall to the Pit test fails.
- With the board's reading removed, the number test fails.

**The quick comparison** against main b94fd5cb (`quick-verdict.txt`, `needs_diff.py` →
`needs-diff.txt`) moves exactly the census's cards:
- `theirs` and `events`: Berserk.
- `yours`: Angrath and Berserk. Berserk's limited values differ only in the last binary
  digits (0.7233440999999997 → 0.7233441).
- Link facts: those two cards. Lanes: none.
- Need pages: 284 on Commander and 186 on Historic Brawl differ, and on every one of them
  only Angrath's row and Berserk's row change. No other card changes place, and no card
  enters or leaves a page.
- The clean-card samples (300 a format) do not differ.

The verdict's "PROOF NOT VALID" is the quick dump's own (no DONE, no full kit hash). The
full dump is the coordinator's.

### What stays known wrong

- **The other 40 creators** carry a condition of the creating clause that is not a check of
  the body's own object, and their delayed links do not read it: a kicker or an additional
  cost paid, the card's own zone, cast-timing permissions, ability-use counts, counters, a
  pairing, a city's blessing, a Ring-bearer. This is the wider reading. In Thrall to the
  Pit's kicked sacrifice is one of them, and still reads as unconditional.
- **Nettling Imp and Norritt** have a turned-over check ("if it didn't attack this turn").
  No narrowing the board carries reads it (below).
- **Berserk's pump** (+X/+0 and trample on the creature it destroys) is weighed by no
  number: on an opposing attacker it is a cost, on your own creature the card's reason
  to be cast; the removal number reads only the destroy (odd offer 2).

### Odd offers (both readings; settled after the review by the coordinator's G143: 1 as built, `Attacking`; 2 known wrong; 3 not carried, known wrong)

1. **Which board value "attacked this turn" takes.** Berserk's numbers under each candidate
   (commander theirs / commander yours / brawl theirs, from `numbers.py --as`):

   | Reading | Board value | Numbers |
   |---|---|---|
   | As built | `Attacking` (0.69, a card held until an attack) | 0.783 / 0.856 / 0.681 |
   | Candidate | `Tapped` (`attack_rate` 0.42, the share of creatures that attack on a turn, untimed) | 0.783 / 0.595 / 0.680 |
   | Candidate | No reading: the raw token at `other_narrowing` (0.73, stated) | 0.716 / 0.637 / 0.358 |

   The figures are in `candidates.txt`. The job read is 0.35 under every narrowing.

2. **Berserk's Commander number does not move (0.783).** The attacking reading says an
   attacker is there whenever the use comes. The other reading lowers it for what the card
   costs when aimed at an opposing attacker: that attacker gets +X/+0 and trample before it
   dies, and no number weighs that.
3. **Nettling Imp's and Norritt's turned-over check is not carried** (this slice stopped on
   it). Their Commander theirs numbers as built are 0.825 and 0.808. The other reading
   carries it as a narrowing, but no value the board carries fits "didn't attack". The
   candidates (`stop-not.txt`; Nettling Imp, Commander theirs / yours / Brawl theirs):
   - As built: 0.825 / 0.754 / 0.794.
   - `Untapped` (1 − `attack_rate`, 0.58): 0.825 / 0.576 / 0.794.
   - A new token with no reading (`other_narrowing` 0.73, stated, and the link no longer
     repeats because `Board.reads` fails): 0.645 / 0.514 / 0.276.

   Norritt moves alike. The job read is 0.35 in every case. The card forces the creature to
   attack, so what is left is a creature that cannot attack, and its controller picks one
   (the rulings: "The creature is destroyed if it does not attack because it simply
   can't do so legally"; "You can use this effect on a creature you know won't be able
   to attack. For example, you can use it on a tapped creature."). No
   input measures that share.
4. **Angrath's own side falls (0.603 → 0.549 on Commander).** The fall comes from a link
   that reads the creature you gained control of as yours (`whose` `yours`). The other
   reading is that the creature is an opponent's, which no link reads yet.

### The independent review, the scoring run and the merge

- The review (`~/mtg/tuner-work/cause-graph/drafts/review-delayed-condition.md`, a fresh
  agent): MERGE AFTER TEXT FIXES (applied above; its readings are the coordinator's G143).
  The read is structural and fires only on the delayed body's own first clause acting on
  the parent target under a plain `TargetMatchesFilter`; of the 46 creators it reaches
  two, Berserk (`AttackedThisTurn`) and Angrath, the Flame-Chained (`Cmc:LE:3`), each as
  its text says; nothing is read twice; `_ATTACKED` holds tokens and no number; both
  mutations fail named tests.
- Its hand recomputation of Berserk: Commander, theirs 0.8558 x 1 x 0.915 = 0.7830 (the
  code: 0.7830; a use takes the smaller of 1 and the attackers there, 3 x 1.64 x 0.69 =
  3.39, so the number does not move); Brawl, theirs 0.7929 x 0.938 x 0.915 = 0.6808 (the
  code's). The job read falls 0.57 to 0.35 because the answer is now conditional
  (`unconditional` 0.15 and `cheap_instant_unconditional` 0.07).
- Scoring run N185 against N183 (the 55 precons): 0 changed pairs. So this slice does NOT
  put Sheltered by Ghosts back in Virtue and Valor, as the coordinator had told the owner
  it should. The coordinator's trace: the cut is Warbriar Blessing, whose job read rose
  0.42 to 0.57 when the read moved onto the links (the old walk read "a creature you
  don't control" as a filter predicate, so as conditional; the links do not), 0.01 above
  Sheltered by Ghosts' 0.56, which the gate therefore refuses at the same mana value;
  Berserk passes at any read because it is cheaper than the cut
  (`upgrade_gates._reads_worse_at_the_job`). Of the legal cards 91 gained the
  `unconditional` feature on the links, 11 of them fights: the next slice (the backlog).
- The coordinator's run on the frozen head 18b00b5a: lint, format and types clean; the
  whole mtg-utils suite 16,102 passed and the whole deck-forge suite 3,023 passed, under
  an empty HOME and cache.
- The merge gate: ONE full dump of the head from main's checkout against main's baseline
  `1182157a…` (`~/mtg/tuner-work/cause-graph/impact/delayed-condition/dump-0d2a341d/`,
  `verdict-mine-0d2a341d.txt`): numbers, link facts and link values on the two cards and
  no others; lanes and card basics none; need pages 284 on the Commander board and 184
  on Historic Brawl's, by the two cards' values.

