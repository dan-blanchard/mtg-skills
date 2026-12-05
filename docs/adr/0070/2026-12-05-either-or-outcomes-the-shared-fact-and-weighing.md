## Amendment, 2026-12-05: either/or outcomes: the shared fact and the shared weighing

**The rule.** Some abilities have outcomes of which only one happens: a die's results table
(CR 706.3a: each row "means "If the result was in this range, [effect].""), a coin flip's win
or loss (CR 705.2), a vote's choices (CR 701.38a), a mode chosen at random, or an "instead"
(CR 614.1a: "Effects that use the word "instead" are replacement effects") or "otherwise"
that swaps one effect for another. The owner's ruling on exclusive outcomes (the amendment
"the card-draw number", 2026-12-02) weighs them by their chances and never adds them: a die's
row at the share of the die it covers (CR 706.1a: "the die must have N equally likely
outcomes"), a coin flip at one half (CR 705.1; the amendment "two rulings for either/or
outcomes"), a mode chosen at random at its share, an "instead" or "otherwise" the arm its
condition gives at that condition's value and the other arm at the rest of it, a vote at its
smaller outcome, friend or foe at the best label. The amendment "a ruling reaches its reason"
carries the ruling to every number; today only the card-draw number weighs. The design for the
removal and mana numbers is `~/mtg/tuner-work/cause-graph/drafts/design-b9-outcomes.md` (the
table step's B9), its emulation under `~/mtg/tuner-work/cause-graph/impact/design-b9/`.

**Where it lives.** `_analysis/links/outcomes.py` holds the fact and the weighing the three
link families share: `Branch` (one outcome a link sits in, moved from `draws`, with the vote's
`voters`, `tie_rule` and `tie_arm` added), `arm_chance` (the chance one link in an outcome is
worth, by its kind), `combine` (links that resolve together, their outcomes' arms added at
those chances, the best of friend-or-foe labels, the smaller of a vote's or an unread chance's
outcomes, the links in no outcome combined by the family's `together`), and `taken`,
`arm_value` and `weighed`, the pieces of an "instead", "otherwise" or "if you don't". A
`Branch`'s group is the terms record's key of the node the outcomes branch at (a
`terms.TermsKey`: the face, the unit's origin and index, the field path; plain strings and
numbers, no `id()` and no `Terms` object, so a link fact and a persisted sidecar may hold it);
an "if you win" written as a condition, whose group the record does not type, takes its
ability's key. The one conversion from the record's outcomes (`terms.outcomes`) is
`legacy.branches`: `legacy.DEATH_DERIVED` and `legacy.MANA_DERIVED` derive `DeathLink.branch`
and `ManaLink.branch` with it, at the key of the instruction each link is built from (a
keyword's at its keyword's record), and card draw reads its `DrawLink.branch` through it
(`legacy.draw_outcomes`, after `legacy.DRAW`'s row L9), its groups the record's keys where
they were numbers counted along one walk.

**What these two slices built (S0 and S1 of the design's section 5).**

- S0, the shared fact: `outcomes.Branch`, `legacy.branches`, `DeathLink.branch` and
  `ManaLink.branch` (default `()`), read by nothing. `deaths._way` leaves the outcome out, so
  a restated "it" in the other arm of an "instead" is still the link it restates (Galvanic
  Blast: one link for both arms until S2). No table row is released: DEATH L5's and MANA L5's
  `blocked_by` now say that no number reads the fact.
- S1, the shared weighing: `draw_impact`'s `_taken`, `_arm_value`, `_weighed`, `_expected` and
  `_outcomes` moved to `outcomes` (`taken`, `arm_value`, `weighed`, `combine`, `arm_chance`);
  card draw calls `combine` with `together=outcomes.add` and its two hooks (`_reads_its_own_doing`,
  the exception `weighed` makes in an "if you don't" for a link that reads its own doing at a
  value of its own, and `_found_dig`). Each link's chance is its `arm_chance`; `combine`
  applies it to the links of an arm that share it once they are combined, not to each link
  before: a link at a time is the same number in exact arithmetic but moved Once and
  Future's `cards_gained` in its last digit (0.26293031250000010 to 0.26293031250000004 on
  limited; `outcomes-s0-s1/quick-s1-perlink.txt`), so the sums keep card
  draw's order and the proof stays raw. `add` adds left to right from 0.0, as card draw
  did: Python's `sum` of floats compensates its rounding (Python 3.12 and later), which
  moved Cryptic Annelid's three scries ("scry 1, then scry 2, then scry 3") in their last
  digit on limited (1.1236695 to 1.1236694999999999) in the slice's first commit, fixed in
  its next. The vote's tie arm on one opponent and a free decline
  at its best are not read: they move numbers (S6, S8).
- One placement differs from the design: the design put the conversion in `outcomes`
  (`outcomes.branches`). There it would make the numbers that import `outcomes`
  (`draw_impact` now, `impact` and `mana_impact` later) reach `links.terms` other than through
  the link modules, which `test_links_terms.py::test_the_link_families_read_the_record` forbids.
  `outcomes` imports no record module, and the conversion sits with the families' other
  record reads in `legacy`.

**Nothing reads the new fact yet, and no number moves.** Proved on every card the bulk holds
(35,454, one an oracle id) with the proof kit (`~/mtg/tuner-work/cause-graph/impact/kit/`;
outputs in `~/mtg/tuner-work/cause-graph/impact/outcomes-s0-s1/`, one folder a dump):

- Numbers: the removal number on either side, `mana_made`, `bodies`, `cards_gained` and the
  removal and wipe row answers on the three boards equal main's raw, after S0 and after the
  slice's last commit (`pool.json` byte for byte; `verdict-s0.txt`,
  `verdict-final-vs-main.txt`). Lanes: equal. Commander need pages (505 needs) and Historic
  Brawl's (344): none changed in order or value. The table scan: all 58 rows ok, the same
  rows. The kit's verdict: "nothing the tuner reads moved".
- Link facts: the one difference is the new field (`facts_cmp.py` → `facts-cmp-s0.txt`):
  with `branch` removed from the death, leave and mana links (and the outlet links among the
  labels), every card's facts equal main's; card draw's `branch` equal field by field, the
  three vote fields added, and its groups the same: no two links of one unit sit in one
  group on one side and in two on the other. After S1 the facts equal S0's byte for byte.
- The population: 332 of 13,623 leave links, 202 of 6,999 death links and 71 of 3,943 mana
  links carry a non-empty `branch` (every link built, counted or not), each kind as the
  design's section 1 counts it on the death and mana links (die 12 / 15, flip 11 / 2,
  random 8 / 1, vote 4, labels 2 / 1, "instead" 140 / 39, "otherwise" 2 / 6, "if you don't"
  20 / 7, "if you win" 3); no group holds outcomes of two kinds.
- The design's `ident.py` (its 950 candidates against its base at 9d661038) finds 46
  differences on main f409b3a8 and the same 46 on this branch (`ident-main-f409b3a8.txt`,
  `ident-7295ef35.txt`): every one is main's move since 9d661038 (Outpost Siege, Frontier
  Siege, Creepy Doll, Vaan, Street Thief and five more cards), none this branch's.

The persisted caches' keys: every write-back sidecar's code key (`write_back.content_key`,
over the signal path's import closure: card reads, provenance, job reads, quality) and the
signals index's cover `outcomes` and `legacy`; the tree store's covers neither (it holds
trees, no link).

**What S2 to S8 will do** (each its own slice, one decision a slice; the design's section 5):

- S2, each arm its own link: a restated "it" in another arm keeps its link and its side
  (`deaths._way` compares the arm), an "instead" search is one mana link per arm, a search
  takes its arm from the put that decides it; the misread sides of Chocobo Kick, Mogg Assassin
  and Goblin Kaboomist, Burn the Impure's typed "instead" and The Wilds' both-arm sacrifice.
- S3, a mode chosen at random: the removal and mana numbers read `branch` `random`;
  `DeathLink.random_modes` and `legacy.random_modes` retire.
- S4, a die's rows in the removal and mana numbers.
- S5, "otherwise": the arm reads the rest of the condition; DRAW L5 goes.
- S6, votes: the smaller outcome on a board of more than one opponent, the tie arm the card
  states on one, in all three numbers.
- S7, coin flips at one half in every number: DEATH L5 and MANA L5 go, L16b once the record
  gives Goblin Assassin's flip its outcome.
- S8, "instead" and "if you don't": row L8e goes, with the ruling on a repeating ability's
  better version "instead" (the plain part in full, the ceiling on what the upgrade adds).
- Then the token count's body links take `branch` by the same conversion and `combine`.

### What the review left

`~/mtg/tuner-work/cause-graph/drafts/review-b9-s0-s1.md`: merge after text fixes. Nothing
moved (numbers and lanes byte-identical to main's, the need pages identical on both boards,
the link facts equal on all 35,454 cards once `branch` is set aside); the new fact is the
text's on every card read: all 61 cards of the small kinds (a die, a flip, a random mode, a
vote, labels, "otherwise", "if you win"), 30 of 30 "instead" and 12 of 12 "if you don't"
(seed 909). The conversion belongs in `legacy` (were `outcomes` to import `terms`,
`draw_impact` would reach the record and `test_the_link_families_read_the_record` fail).
Weighing per arm is exactly what card draw's code did before, not a change that happens to
agree: the old code applied its share and its "rest of the condition" to each arm's sum, and
the new code does the same in the same order.

- **`branch` covers only the outcomes the record types.** Five legal cards have an either/or
  the record holds no outcome for, so their removal or mana links carry no branch, and the
  slices that weigh by it must not take the population for complete: Six-Sided Die (phase
  types its die rows as separate abilities: the destroy link has no branch, and no exile link
  exists), Breeches, the Blastmaker (its lost flip has no outcome), Plasma Caster (the
  "otherwise" damage after its flip is not typed as the losing arm), Vault 11: Voter's Dilemma
  (its "otherwise" destruction has no outcome), Scattering Stroke (the clash's win sits on
  the delayed trigger's creation, and the mana link inside it has none). Crooked Scales's and
  Goblin Archaeologist's lost flips have no outcome in the record either, and no link today.
- **Two card-draw assumptions the shared weighing carries**, for the removal and mana slices
  to settle: a taken arm counts in full, which relies on the link carrying its own condition
  (Dark Temper's taken link is not conditional while row DEATH L8e stands); and a free decline
  makes the other arm worth nothing.
- No real card pins the `labels` kind (Pir's Whim) or "if you don't" (Gilded Drake) in the
  tests; both are right in the dump. Mistbreath Elder is typed "otherwise" where its text is
  an "if you don't" (the same arithmetic); Gargantuan Gorilla's free decline is not marked
  held where Magmasaur's and Yawgmoth Demon's are.
