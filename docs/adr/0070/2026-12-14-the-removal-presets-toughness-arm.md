## Amendment, 2026-12-14: the removal preset's toughness arm reads its view

The `removal` preset (`theme_presets.py`) had one arm left that was a hand-written walk:
its concept `_toughness_debuff_concept` called `lanes.toughness_debuff`, a shrink that
lowers a creature's toughness. Its view already existed and was read by nothing:
`labels.shrinks` (`labels.KEY_VIEWS["toughness_debuff"]`). The arm now reads the view, as
the preset's other arm reads `removal|you|target`, and the hand walk is deleted. No signal
ident is emitted for the arm and none is added: the preset's concept arm is evaluated on
the card's trees, so it needs none. Outputs: `~/mtg/tuner-work/cause-graph/impact/toughness-arm/`
(the census `census.py` → `census-9ca92743.json`, run on a scratch archive of the commit
where both arms exist; `analyse.py` → `census-9ca92743.txt`; card texts from
`proof-kit card`, `cards.txt` and `cards-tests.txt`; rule texts from `rules-lookup` on
the 2026-06-19 rules file, `rules.txt`; the quick comparison and the full dump of the
last code commit, with their verdicts).

### The rules

- CR 704.5f: "If a creature has toughness 0 or less, it's put into its owner's graveyard.
  Regeneration can't replace this event."
- CR 613.4d: "Layer 7d: Effects that switch a creature's power and toughness are applied.
  Such effects take the value of power and apply it to the creature's toughness, and take
  the value of toughness and apply it to the creature's power." (CR 613.4: within layer 7
  the sublayers apply in order.)
- CR 702.25a: "Flanking is a triggered ability that triggers during the declare blockers
  step. ... 'Flanking' means 'Whenever this creature becomes blocked by a creature without
  flanking, the blocking creature gets -1/-1 until end of turn.'"
- CR 115.1b: "Aura spells are always targeted. ... An Aura permanent doesn't target
  anything; only the spell is targeted."
- CR 115.10a: "Unless that object or player is identified by the word 'target' in the
  text of that spell or ability, or the rule for that keyword ability, it's not a target."

### The decisions it builds on

- The owner's decision (2) of 2026-12-14 ("THE `removal` KEY BEFORE IT SWITCHES: THREE
  DECISIONS"): the interaction count with no measured board, which reads the `removal`
  preset, counts removal that TARGETS ("Targeted removal only").
- The coordinator's G132 (1): an Aura spell that removes the creature it enchants is
  targeted removal (CR 115.1b).

### The arm as stated

The arm is true where, on any face's signal tree (`_concept_any_face`, as before), a link
of `labels.key_view_links(tree, "toughness_debuff")` removes a target:

- the view `labels.shrinks`: `removes` (`whose` theirs or either, `role` not cost, `back`
  not blink), `route` shrink, and not the toughness change an effect hands out (`verb`
  `GenericEffect`, the `removal` key's: `labels._hands_out_toughness`);
- `labels.removes_a_target` (new, shared): the link is `targeted`, or it removes the
  object the card's own Aura spell targets (`labels.removes_its_aura_target`: the card's
  printed enchant ability, `tree.card_enchant_filter`, and the link's `on_host`);
- not a switch of power and toughness (`labels.switches_power_and_toughness`: the link's
  `verb` is phase's `SwitchPT`), and not a buff's drawback
  (`labels.buffs_at_a_toughness_cost`, read off the link's own unit,
  `tree.units[link.unit_index]`, and its static defs by `reads.pt_mod_signs`: a link of
  `verb` `AddToughness` whose unit's every static def that lowers toughness raises power
  too, or a link of a granted ability, `delivery` `granted:<kind>`, whose unit's every
  static def that grants an ability raises power): the owner's ruling of 2026-12-14,
  "Leave them out" (fix round 1, below).

The `removal` lane's `target` subject reads the same `removes_a_target` (a refactor: its
idents do not move). A mass or untargeted shrink is not counted here; its links are reach
`all` or untargeted, which `labels.sweeps` and the board-wipe row's view read as before
(this slice changes no view), and most of them keep the preset by another arm
(`mass_removal`).

### The census (legal cards: legal or restricted in some format; 33,315 of 35,447)

As built after fix round 1 (`census-98be7fc0.txt` in the fix round's outputs, below).
The arm: 605 before, 396 after, 396 both; 209 out, 0 in.

| | class | legal | examples |
|---|---|---:|---|
| out | a mass shrink (reach all): untargeted, the owner's (2) | 142 | Black Sun's Zenith, Toxic Deluge, Elesh Norn, Grand Cenobite |
| out | flanking (CR 702.25a: the blocker gets -1/-1; combat-tied, no target) | 29 | Benalish Cavalry, Cavalry Master, Zhalfirin Knight |
| out | an untargeted shrink of one: combat-tied | 5 | Obelisk Spider, Quagmire Lamprey, Tasha, Unholy Archmage's [+1] |
| out | an untargeted shrink of one: "the other" of two targets, read untargeted (backlog) | 1 | Retribution |
| out | an untargeted shrink of one: a sweep the links read as reach one (backlog) | 3 | Chaos Moon, Golden Demise, Witch's Vengeance |
| out | no shrink link: a base power/toughness set to 1/1, 0/1, 0/2 or 2/2, which kills nothing | 12 | Humility, Flatline, Sudden Spoiling |
| out | no shrink link: your own creature, a spell, power only, or never to 0 | 6 | Ashnod's Battle Gear, Undersimplify, Blood Lust |
| out | no shrink link: a flanking grant | 3 | Agility, Jabari's Banner, Sidewinder Sliver |
| out | no shrink link: an untargeted mass shrink the links do not read | 3 | Nuclear Fallout, Wind Shear, High Perfect Morcant |
| out | no shrink link: a parked TARGETED shrink (a gap) | 5 | Attempted Murder, Dark Salvation, Foul Renewal |

Blood Lust leaves a creature at toughness 1 or more ("+4/-X ... where X is its
toughness minus 1"), so it is rightly out.

The whole `removal` preset (legal): 5,668 before, 5,586 after; 82 out, 0 in. Out: 27
parked or unread shrinks (all of the 29 above but Six-Sided Die and Undersimplify, which keep the
preset by another arm), 27 flanking cards (Knight of the
Mists and Pentarch Paladin keep it by another arm), 20 mass shrinks with no other removal arm,
most a static -N/-N over a board (Crovax, Ascendant Hero; Engineered Plague; Plague
Engineer; Toxrill, the Corrosive) and 8 untargeted shrinks of one. None comes in.
The 60-card interaction row counts the interaction and board-wipe roles
together (`budgets.py`, `roles=("interaction", "board_wipe")`): 19 of the 82 keep the
row by `population_shrink` (18 of the 20 mass shrinks: Elesh Norn, Grand Cenobite; Plague
Engineer; Engineered Plague; Toxrill, the Corrosive; and Wind Shear), so 63 leave it: 27
flanking, 26 with no shrink link, 8 untargeted shrinks of one and 2 combat-tied mass
shrinks (Plague Wight; Baneblade Scoundrel).

FLANKING: no removal for this count. CR 702.25a gives the BLOCKER -1/-1: it is tied to
combat and nobody targets the blocker, so by the owner's (2) it is out (29 cards, 27 of
them out of the preset). The links read flanking as an untargeted shrink (Benalish
Cavalry has a `shrinks` link; the test's mutation without the target test admits it).

THE PARKED TARGETED SHRINKS (a real gap): Attempted Murder (-1/-1 counters by dice),
Dark Salvation ("up to one target creature gets -1/-1 ... for each Zombie"), Foul Renewal
("Target creature gets -X/-X"), Death's Approach (an Aura: "Enchanted creature gets
-X/-X"), and Six-Sided Die (which keeps the preset by another arm). No bridge-ledger row is written: a
ledger row emits a signal ident, the preset's toughness arm reads trees and no ident, and
the one ident the preset reads for single removal, `removal|you|target`, is the `removal`
key's, whose view takes no shrink but the one an effect hands out; a row there would put
the four cards in the key and its avenue. The four leave the `removal` preset and the 60-card interaction
row (none is a board wipe) until their links are read (the backlog). Foul Renewal was pinned as interaction by
`tests/deck-forge/test_roles.py` (a graveyard recall beside a real answer); it leaves that
test with a note naming the gap.

### Known wrong (the backlog's)

- "Switch each creature's power and toughness" is typed as one targeted creature (the
  backlog's "MISREADS OF `targeted`" (d), LEFT): since fix round 1 no switch counts, so
  Mannichi, the Fevered Dream and Mangled Soulrager no longer enter the preset by it.
- Retribution's "the other" of two targets is read untargeted and leaves the preset. Its
  sacrifice half reaches no other arm (no `removal|you|target`, `creature-edict` false), so
  the card leaves the 60-card interaction row altogether. Nuclear Fallout ("Each creature
  gets twice -X/-X") and Witch's Vengeance, one-shot sweeps, leave it too: no board-wipe
  key reads them (the backlog's "Sweeps read as reach one" holds Witch's Vengeance and
  Chaos Moon; Nuclear Fallout is in the toughness arm's own backlog entry).

### Odd offers, settled by the owner

The owner's ruling of 2026-12-14 on the review ("TWO DECISIONS ON THE 60-CARD INTERACTION
COUNT'S TOUGHNESS ARM" (2), in the rulings digest): "Leave them out (Recommended)": about 21
marginal cards that would newly count stay out, as before the slice: Auras that buff
power at a toughness cost (Guise of Fire, Consuming Fervor) and power / toughness switches
(Twisted Image); built by structure (a static that also raises its creature's power; the
switch route). Built in fix round 1:

- THE SWITCHES (CR 613.4d: "Such effects take the value of power and apply it to the
  creature's toughness"): no `SwitchPT` link counts, one-shot or repeatable (Twisted
  Image, Inside Out, About Face, Transmutation, Inversion Behemoth, Dwarven
  Thaumaturgist).
- THE BUFF AURAS: a static that raises power as it lowers toughness does not count,
  whatever the sizes: "+1/-1" (Guise of Fire, Coils of the Medusa), "+2/-1", "+3/-1",
  and the larger "+2/-2" (Immolation, Maggot Therapy, Patriarch's Desire) and "+3/-3"
  (Boon of Emrakul, Sangrite Backlash) alike, as before the slice: only a typed number
  could tell them apart, which the code does not hold (the coordinator's note to the
  owner). A pure static shrink still counts (Dead Weight's "-2/-2").
- THE GRANTED SHRINK OF A BUFF: Consuming Fervor ("Enchanted creature gets +3/+3 and has
  'At the beginning of your upkeep, put a -1/-1 counter on this creature.'"), which the
  ruling names: its static raises toughness, so it makes no `AddToughness` link; its
  shrink link is the granted trigger's `PutCounter` (`delivery` `granted:triggered`,
  `on_host`), and a granted link whose granting static raises power is a buff's drawback
  and does not count. A granted shrink whose static raises no power still counts, and so
  does every link not from a granted ability.
- Decided by the coordinator's G139 (3), reading A: Unstable Mutation ("Enchanted creature
  gets +3/+3. At the beginning of the upkeep of enchanted creature's controller, put a
  -1/-1 counter on that creature.") has Consuming Fervor's shape with the trigger the
  Aura's own, not granted. It was in on main (the hand walk) and stays in. So do four
  more Auras main counted whose buff at a toughness cost is an activated or sacrifice
  ability, not a static: Flowstone Blade ("{R}: Enchanted creature gets +1/-1 until end
  of turn"), Flowstone Embrace ("{T}: … +2/-2"), Pemmin's Aura ("{1}: … +1/-1 or
  -1/+1") and Crown of Suspicion (its sacrifice's "+2/-1"; its static "+2/-1" is out).
  The ruling covers only the cards that would newly count, so they stay in. Reading A (as
  built, as before the slice): the Aura's own trigger shrinks the creature its spell
  targeted, so it counts. Reading B (the ruling's "Auras that buff power at a toughness
  cost"): a buff whose counters are its drawback, out; it would take a read of an
  Aura's own trigger on its creature beside a static raise on that creature.

### Deleted

`lanes.toughness_debuff` (`lanes/graveyard_lifeloss.py`) and its re-export in
`lanes/__init__.py`; the lowers-toughness flag of `_debuff_sites`, which only it read
(every caller checked in `mtg-utils/src` and `tests`). Kept for `debuff_makers`, a
hand-written fact of its own: `_debuff_sites` with its scope and text, and `_debuff_makers`.
The crosswalk test of the walk keeps its `debuff_makers` half. Beside it,
`labels._hands_out_toughness`'s docstring now quotes Nameless Inversion's own text
("Target creature gets +3/-3 and loses all creature types until end of turn"), the
backlog's item (f) under the removal key's misreads, closed.

### The proof

Tests (`test_removal_preset_toughness_arm.py`, real cards), as fix round 1 left them: a
targeted shrink in (Disfigure, Last Gasp, Bile Blight, and Auger Spree's effect "+4/-4"),
an Aura's static shrink in (Dead Weight), a switch out (Twisted Image, Inversion
Behemoth), a static buff at a toughness cost out (Guise of Fire, Immolation, Boon of
Emrakul), a mass shrink out (Black Sun's Zenith;
Elesh Norn, Grand Cenobite), flanking out (Benalish Cavalry), a power-only shrink out
(Animate Dead, Chant of the Skifsang). As the slice built them, each failed with its
condition removed: without `targeted` the targeted shrinks and the switch (then in)
failed; without the Aura test the Auras (Dead Weight, and Boon of Emrakul, then in);
without the target test the mass shrinks and flanking; on the whole `debuff_makers` key
the power-only shrinks; on main's hand walk Boon of Emrakul, the switch, the mass
shrinks and flanking. Fix round 1's own mutations are below.

The quick comparison on 2bb9bc01 (the commits after it change a docstring, tests and
docs only) (`quick-2bb9bc01/`, its verdict
`quick-2bb9bc01-verdict.txt`): "nothing the tuner reads moved, as far as a quick dump can
see". A full dump of the last code commit, 00bad42a (`dump-00bad42a/`, SRCHASH
d7a60b32), read the same against main's baseline (8fd34399, `c213d025`): nothing moved on
any of the 35,447 cards or need pages (`dump-00bad42a-verdict.txt`); it was made by the
kit as the branch holds it, which main has since changed, so it is no merge proof: the
merge gate's own full dump is. The kit dumps no preset membership, so the proof of the
slice is the census above. CI's checks and the standing checks on the last commit are in
the outputs folder (`ci-<sha>.txt`, `standing-<sha>.txt`).

### Fix round 1

What the review found (`~/mtg/tuner-work/cause-graph/drafts/review-toughness-arm.md`,
section E and its list for the owner): the arm newly counted about 21 marginal cards, the
buff Auras with a toughness cost and the power / toughness switches, which the hand walk
had left out.

The ruling: the owner's of 2026-12-14, "Leave them out (Recommended)" (quoted under "Odd
offers, settled by the owner").

What was built: two conditions on the arm, in `labels.py` beside `removes_a_target`
(which, with `labels.shrinks`, is unchanged, so the `removal|you|target` subject does not
move): `switches_power_and_toughness(link)`, the link's `verb` `SwitchPT`; and
`buffs_at_a_toughness_cost(tree, link)`, read off the link's own unit
(`tree.units[link.unit_index]`) and its static defs (`unit.static_defs()`, signs by
`reads.pt_mod_signs`): a link of `verb` `AddToughness` (a static's toughness reduction,
`deaths._static_shrink`) whose unit's every static def with a negative toughness sign
carries a positive power sign; or a link whose `delivery` is `granted:<kind>` (the mark
`deaths._granted_links` gives every link of an ability a static grants) whose unit's
every static def that grants an ability (`deaths._grants` over its `modifications`, the
walk that built the link) carries a positive power sign. No number is typed: "+1/-1" and
"+3/-3" are one shape. The first build also read an effect's pump (`Pump` / `PumpAll`,
`reads.negative_pt_field` with `reads.pump_raises`); its census (`census-95de646a.txt`)
took 23 cards out that the hand walk had counted, among them targeted kill spells
("Target creature gets +4/-4 until end of turn" — Auger Spree; Spatial Contortion, Lash
of Malice, Tezzeret the Schemer's "+X/-X"), a fault by the brief's own test, so the read
was narrowed to the static the ruling names (98be7fc0), and Auger Spree is pinned in.
The coordinator then asked for Consuming Fervor, which the ruling names, by the granted
branch (07b44e6f).

The figures (`~/mtg/tuner-work/cause-graph/impact/toughness-arm-fix1/`: the builder's
`census.py` and `analyse.py` copied unchanged and run on a scratch archive of 9ca92743,
where both arms exist, with this round's two source files applied, `census-fix1b.*` for
07b44e6f and `census-98be7fc0.*` before it; `compare.py` sets a run against another,
`compare-fix1b.txt` against the reviewed build's `census-9ca92743.json` and
`compare-fix1b-vs-98be7fc0.txt` against 98be7fc0), legal cards:

| | main (the hand walk) | reviewed (46d46485) | now (07b44e6f) |
|---|---:|---:|---:|
| the arm | 605 | 423 | 396 |
| the whole `removal` preset | 5,668 | 5,611 | 5,586 |

Out of the reviewed build: 27 from the arm, 14 switches (About Face, Inside Out, Twisted
Image, Inversion Behemoth, Dwarven Thaumaturgist, and the misread Mannichi, the Fevered
Dream and Mangled Soulrager among them), 12 static buffs at a toughness cost (Boon of
Emrakul, Coils of the Medusa, Grave Servitude, Guise of Fire, Immolation, Infectious
Rage, Maggot Therapy, Mogis's Favor, Patriarch's Desire, Riot Spikes, Sangrite Backlash,
Twisted Experiment; `cards-buffs.txt`) and Consuming Fervor's granted shrink; from the
whole preset 25 (Reverse the Polarity and Coils of the Medusa keep it by another arm).
The granted branch moved Consuming Fervor alone, on the whole bulk; no card of its shape
that main counted leaves (the other Auras whose own upkeep or activated -1/-1 counters
count, Biting Tether, Glistening Oil, Torture and Unstable Mutation, have no granted
link: `cards-granted.txt`). No other card moved against the reviewed build, the cards
out against main are the reviewed build's (209 from the arm, 82 from the preset), and
none is in against main.

Tests: `test_a_switch_is_out` (Twisted Image, Inversion Behemoth),
`test_a_buff_at_a_toughness_cost_is_out` (Guise of Fire, Immolation, Boon of Emrakul,
Consuming Fervor), a granted shrink from a static that raises no power in (Sadistic
Obsession: "Enchanted creature has '{B}, {T}: Put a -1/-1 counter on target
creature.'"), Dead Weight and Auger Spree in; the slice's tests that held Boon of
Emrakul and Twisted Image in are rewritten to the ruling. Mutations (`mutations-b.txt`):
without the switch test the two switches fail; without the buff test the four buffs
fail; with every static shrink read as a buff Dead Weight fails; without the
`AddToughness` guard (every link read at its unit's toughness-lowering statics) or
without the granted branch Consuming Fervor fails; with every granted shrink read as a
buff Sadistic Obsession fails; with every shrink link read as a buff the four targeted
shrinks, Dead Weight and Sadistic Obsession fail. Of the 605 legal cards either build
of the arm counts, three have a counting granted shrink and none reads as a buff
(`granted_probe.py` → `granted-probe.txt`: Foul Presence, Sadistic Obsession, Skirk
Ridge Exhumer; texts in `cards-granted-kept.txt`). The quick comparison of dfbff540,
whose source 07b44e6f keeps (the amend added a test only), against main's baseline
(`quick-dfbff540-verdict.txt`): "QUICK READING: nothing the tuner reads moved, as far as
a quick dump can see" (0 dirty cards in each format; 0 of 300 sampled cards differ), as
expected: the arm emits no ident. It is no merge proof: the merge gate's full dump is.

### The verification, the scoring runs and the merge

- The slice's review (`~/mtg/tuner-work/cause-graph/drafts/review-toughness-arm.md`):
  MERGE AFTER TEXT FIXES, with two things for the owner, who ruled both by picker
  (2026-12-14): "Merge now, fix next" for the four targeted shrinks with no link, and
  "Leave them out" for the buffs at a toughness cost and the switches (fix round 1).
- Fix round 1's independent verification
  (`~/mtg/tuner-work/cause-graph/drafts/verify-toughness-arm-fix1.md`): VERIFIED AFTER TEXT
  FIXES. All 27 cards the round takes out read from their text (14 switches, 12 static
  "+N/-N" Auras, Consuming Fervor), none a real shrink of an opposing creature and none
  counted on main; five one-shot "+N/-N" spells read and still in; the two mutations
  each fail a named test; the recount agrees (arm 605 / 423 / 396, preset 5,668 / 5,611
  / 5,586; no card in against main). Its text fixes are applied above (G139 (3)).
- Scoring: N178 (the slice as first built) and N180 (the rebased head with fix round 1),
  each against N176 on the 55 precons: 0 changed pairs.
- The merge gate: the branch rebased onto main 6f005a3c (the crimes page; three conflicts
  where both slices added code side by side, both sides kept); ONE full dump of the
  rebased head from main's checkout against main's baseline `d8f6e05d…`
  (`~/mtg/tuner-work/cause-graph/impact/toughness-arm-fix1/dump-204b8c8d/`,
  `verdict-mine-204b8c8d.txt`): "VERDICT: nothing the tuner reads moved": numbers, card
  basics, link facts, link values, lanes and need pages: none.

