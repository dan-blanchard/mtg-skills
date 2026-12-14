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
  printed enchant ability, `tree.card_enchant_filter`, and the link's `on_host`).

The `removal` lane's `target` subject reads the same `removes_a_target` (a refactor: its
idents do not move). A mass or untargeted shrink is not counted here; its links are reach
`all` or untargeted, which `labels.sweeps` and the board-wipe row's view read as before
(this slice changes no view), and most of them keep the preset by another arm
(`mass_removal`).

### The census (legal cards: legal or restricted in some format; 33,315 of 35,447)

The arm: 605 before, 423 after, 396 both; 209 out, 27 in.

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
| in | a switch of a target's power and toughness (CR 613.4d with 704.5f) | 11 | About Face, Inversion Behemoth, Twisted Image |
| in | a switch of EACH creature read as one targeted creature (backlog) | 3 | Mannichi, the Fevered Dream; Mangled Soulrager; Reverse the Polarity |
| in | an Aura's static shrink of the creature it enchants (CR 115.1b) | 13 | Boon of Emrakul, Immolation, Sangrite Backlash |

Blood Lust leaves a creature at toughness 1 or more ("+4/-X ... where X is its
toughness minus 1"), so it is rightly out.

The whole `removal` preset (legal): 5,668 before, 5,611 after; 82 out, 25 in. Out: 27
parked or unread shrinks (all of the 29 above but Six-Sided Die and Undersimplify, which keep the
preset by another arm), 27 flanking cards (Knight of the
Mists and Pentarch Paladin keep it by another arm), 20 mass shrinks with no other removal arm,
most a static -N/-N over a board (Crovax, Ascendant Hero; Engineered Plague; Plague
Engineer; Toxrill, the Corrosive) and 8 untargeted shrinks of one. In: 13 switches and 12 Auras (Reverse the Polarity and Coils of the Medusa were in by
another arm). The 60-card interaction row counts the interaction and board-wipe roles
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
  backlog's "MISREADS OF `targeted`" (d), LEFT): Mannichi, the Fevered Dream and Mangled
  Soulrager enter the preset by it (Reverse the Polarity was in).
- Retribution's "the other" of two targets is read untargeted and leaves the preset. Its
  sacrifice half reaches no other arm (no `removal|you|target`, `creature-edict` false), so
  the card leaves the 60-card interaction row altogether. Nuclear Fallout ("Each creature
  gets twice -X/-X") and Witch's Vengeance, one-shot sweeps, leave it too: no board-wipe
  key reads them (the backlog's "Sweeps read as reach one" holds Witch's Vengeance and
  Chaos Moon; Nuclear Fallout is in the toughness arm's own backlog entry).

### Odd offers (for the owner; both readings)

- THE +N/-1 BUFF AURAS: Guise of Fire (+1/-1), Riot Spikes, Infectious Rage, Mogis's
  Favor (+2/-1), Twisted Experiment, Grave Servitude (+3/-1), Coils of the Medusa (+1/-1),
  and Consuming Fervor (+3/+3 and a -1/-1 counter each upkeep). Reading A (as built, the
  design's census "label replaces"): each can be cast on an opposing X/1 and kills it
  (CR 704.5f), so it is targeted removal. Reading B: each is a buff played on your own
  creature whose toughness loss is a drawback (the hand walk's own reading, "a buff whose
  toughness downside is a tradeoff"), so not interaction; only a static shrink with no
  power raise, or one of -2 toughness or more, would count.
- THE SWITCHES: Twisted Image and Inside Out ("Switch target creature's power and
  toughness until end of turn. Draw a card."), About Face, Transmutation. Reading A (as
  built): they kill a creature with 0 power (CR 613.4d with 704.5f). Reading B: they are
  played on your own walls and kill an opposing creature only with 0 power: not
  interaction.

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

Tests (`test_removal_preset_toughness_arm.py`, real cards): a targeted shrink in
(Disfigure, Last Gasp, Bile Blight), an Aura's static shrink in (Dead Weight, Boon of
Emrakul), a switch of a target in (Twisted Image), a mass shrink out (Black Sun's Zenith;
Elesh Norn, Grand Cenobite), flanking out (Benalish Cavalry), a power-only shrink out
(Animate Dead, Chant of the Skifsang). Each fails with its condition removed: without
`targeted` the targeted shrinks and the switch fail; without the Aura test the Auras
fail; without the target test the mass shrinks and flanking fail; on the whole
`debuff_makers` key the power-only shrinks fail; on main's hand walk Boon of Emrakul, the
switch, the mass shrinks and flanking fail.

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
