## Amendment, 2026-12-06: either/or outcomes: "instead" and "if you don't", weighed

The design's slice S8 (`~/mtg/tuner-work/cause-graph/drafts/design-b9-outcomes.md`, section 5),
after the amendment "either/or outcomes: dice, "otherwise", votes and coin flips, weighed".
Proofs and scripts: `~/mtg/tuner-work/cause-graph/impact/outcomes-s8/` (one folder a dump,
named by its commit; the verdict files each against the commit before; `item0/` the
measurement, its `tables.txt`, the texts (`kit/card.sh`) in `texts.txt` and `texts-gaps.txt`,
the rules (`rules-lookup`) in `rules.txt`). The slices are cited by name (S8a, S8b, S8c, the
rows), not by commit.

**The rulings** (quoted from the owner's rulings as the digest records them):

- R13 (2026-12-02): "an "instead" or "otherwise" the arm its condition gives at that
  condition's (...) value and the other arm at the rest of it", carried to every number by "a
  ruling reaches its reason". CR 614.1a: "Effects that use the word "instead" are replacement
  effects"; 614.6: "If an event is replaced, it never happens."
- G57 (2026-12-04): "A repeating ability with a better version "instead": the plain part in
  full, the ceiling on what the upgrade adds." "A card never reads below what it does with no
  condition met." The ceiling (2026-12-02): "A conditional repeating use reads the smaller of
  once and the condition value times its repeating reading".
- FREE-DECLINE (2026-12-02): "An "if you don't" after the controller's own free option is no
  condition"; the glossary's "Free choice": "a mode, a mode chosen as the card enters,
  declining an option. The number reads the outcome that is best for the thing it counts."
- ONE-VALUE (2026-12-02): "Every condition in every per-card number reads ONE value, 0.70,
  whoever's the condition is: the controller's own (raid, kicker, bargain, ...), another
  player's choice (a loss an opponent may decline, ...)". A kicker reads the value; only a
  condition on the zone the card was cast from is settled by the cast counted (1 or 0).
- The fix round's rule (the amendment before): a kind is weighed only where every outcome the
  text gives has a link in it.

### 1. The measurement, before anything was built

`item0/measure.py` emulates the rulings in memory on main 5f0c0d94, its own copy of the
weighing, over every card whose leave, death, mana or card-draw link carries an "instead" or
"if you don't" `branch` in the facts dump of the verified head (`item0/cands.py`: 293 cards;
285 with such a counted removal, mana or card-draw link, `item0/pop.py`). With nothing new
weighed it reproduces the code on every card, board and value (0 differences). The population,
counted links by family and innermost arm (`tables.txt` section 1): removal 107 "instead"
rest and 100 taken links on 112 cards (each share), 8 + 15 "if you don't" links on 22 cards;
mana 22 + 21 "instead" links on 23 cards, 3 + 4 "if you don't" on 7; card draw 58 + 42 and
40 + 43 on 60 and 70 cards.

| slice | movers (Commander, main to weighed) | rows crossed |
|---|---|---|
| S8a, "instead" on a one-shot | 69 cards: Withering Curse 5.817 to 4.788, Sulfurous Blast 2.686 to 3.447, Delayed Blast Fireball 3.665 to 4.380, Cinderclasm 1.670 to 2.083, Galvanic Blast 0.642 to 0.726 (and 31 more damage spells by the same pair), Divine Smite 0.791 to 0.554; yours: Sandman's Quicksand 0.866 to 0.260; mana: Grow from the Ashes and Primal Growth 6.590 to 8.003, Far Wanderings 8.086 to 9.242, Entish Restoration 5.391 to 6.546, Cabal Ritual 1.821 to 2.081 | Gangrenous Zombies enters Brawl's wipe row |
| S8b, a repeating "instead" (G57) | 14 cards: Court of Ire 2.221 to 2.293, Akoum Hellkite 0.519 to 0.578, Purifying Dragon 0.515 to 0.575; mana: Undermountain Adventurer 5.403 to 7.292, Incubation Druid and Brood Astronomer* 3.233 to 4.230, Tower Worker 2.983 to 3.956, Ilysian Caryatid, Leafkin Druid, Raucous Audience 3.233 to 3.731, Sarevok's Tome 4.060 to 4.644 | Akoum Hellkite enters limited's removal row |
| S8c, "if you don't" | removal and mana: none (every such group holds a counted link in one arm only); card draw, a free decline the better outcome: Discover the Impossible 2.238 to 1.424, Rashmi, Eternities Crafter 1.153 to 0.659, Yennett, Cryptic Sovereign 1.034 to 0.619 | none |

\* legal nowhere. Every mover in full, on the three boards: `item0/tables.txt`.

With no hold (section 4), exactly the design's named cards leave a Commander row: Arrow Storm,
Gideon's Triumph, Lightning Surge, Scorching Lava, Shower of Coals, Sundering Stroke,
Twinstrike, Urza's Rage, Whirlpool Whelm the removal row, Golden Demise and Mythos of Snapdax
the wipe row; each falls by a builder gap or a record fault, none by the rule, and once its
gap is fixed none leaves (each arm with no link removes at least what the other does, so
0.70 x the upgrade + 0.30 x the base reads no less than the base main takes). Burn the Impure
holds no "instead" on main (a `misparsed_shapes` row of the slice before), Chocobo Kick,
Extract a Confession and Vona's Hunger have each arm's link and do not move. The emulation
reads the removal number on the opponents' and your side, not the "any" side the need pages
read, so the need pages are measured from the kit's dump of the built slices (section 5).

### 2. Where it lives

- `impact.WEIGHED` gains "instead" (S8a) and "if_not" (S8c); `mana_impact.WEIGHED` follows
  (the removal number's less a random mode). Each arm reads through the shared weighing as
  the slices before (`impact.outcomes_chance`, `outcomes_weighed`, `use_value`): the arm its
  condition gives at its link's own condition (the one value), the other arm at the rest.
- The hold, `impact.unread_arms` / `arms_held`, in both numbers' `counted_links` (so every
  reading takes it: the numbers on every side, the rows, the need pages): a group of an
  "instead" or "if you don't" keeps main's reading (its outcome taken off its links, the
  ability's best link) where (a) an arm the record gives holds an instruction the family reads
  and no counted link (`deaths.outcome_arm_verbs`, read once a card; `deaths.leave_arms_read`
  over `LEAVE_READ_VERBS`, `mana.mana_arms_read` over `MANA_READ_VERBS`: every verb but the
  family's "never" roster, `NO_LEAVE_EFFECTS`, `NO_MANA_EFFECTS`), or (b) the arm its condition
  gives takes fewer objects than the arm it replaces (one creature against a sweep; fewer
  targets), or (c) a repeating upgrade held back by the conservative rule with more than one
  link in an arm (S8b reads one upgrade over one plain version). A row cannot hold these: a
  row reads one link's record, the hold compares the arms' links. The record holds an
  instruction in every arm of every such group the candidates hold, so `terms.Outcome.missing`
  (the flip's) has nothing to add for these kinds.
- G57: `impact.upgrade_worths` (both numbers; `impact.once_and_again`,
  `mana_impact.link_once_and_again`): where the arm the condition gives is one link held back
  by the conservative rule beside one plain link, the plain link reads whole (its arm's chance
  off: what it does with no condition met), the upgrade what it adds: the smaller of its once
  and repeating readings each less the same reading of the plain link under the upgrade's
  condition and words (one condition value, ONE-VALUE), never below nothing. On a one-shot the
  two readings are one and the sum is R13's. On the "any" side a link read by each share keeps
  R13's weighing (none such on the bulk). The wipe row is judged per use (R13 per use: a
  use's arms at their chances, the line asked of the sum).
- "If you don't": after another player's option the arm the condition gives at the value; a
  link that reads that player's doing at a value of its own is not weighed twice
  (`impact.outcomes_chance`'s `reads_its_own_doing`: the removal number's loss another player
  may decline, the mana number's `opponent_pays`; `outcomes.weighed`, the exception card draw
  reads). After the controller's own free option (`Branch.held` True) each arm is whole and
  the shared weighing takes the better (`outcomes.free_decline`, in `arm_chance` and `_group`:
  every number, card draw's included).
- The rows: DEATH L8e (an "instead" under another verb, no condition) went with S8a, its two
  cards whose groups are held kept by a split row, DEATH L8f, blocked (an "instead" under the
  one-target form of the verb its base writes as a mass effect: Marsh Casualties, Golden
  Demise). L32d stays: the record holds no outcome for a static's "instead" (its blocked_by
  now says so). L8c stays (a record fix that falls out of none of this). L17c stays (it names
  a narrowing). L5c's shape needs no extension: Pillar Tombs of Aku and Umbilicus do not move.

### 3. Per slice (limited / Brawl / Commander; hand values from the texts, the rulings, the board)

- **S8a.** Movers exactly the emulation's 69 cards (its verdict against main: theirs 79 cards,
  yours 58, mana 5, the wipe row 1; 17 of the "theirs" cards move by float rounding alone, a
  group's arms added where their sum equals the better link: Chocobo Kick, Extract a Confession
  and fifteen more, under 1e-9; with Safana, Calimport Cutthroat's mana in S8b, the 18 cards of
  section 5, where Kirtar's Wrath on the Commander "any" side and the need pages' order are
  counted too). The six largest on Commander:
  - Grow from the Ashes and Primal Growth ("Search your library for a basic land card, put it
    onto the battlefield ... If this spell was kicked, instead search your library for two
    basic land cards"): 0.70 x 2 x 4.707 + 0.30 x 4.707 = 8.002 (6.590, the kicked arm alone).
  - Far Wanderings (threshold: up to three tapped): 0.70 x 3 x 3.851 + 0.30 x 3.851 = 9.242.
  - Entish Restoration ("two basic land cards ... If you control a creature with power 4 or
    greater, instead ... three"): 5.391 to 6.546.
  - Withering Curse ("All creatures get -2/-2 ... Infusion — If you gained life this turn,
    destroy all creatures instead"): the destroy, read whole before by L8e, at the value,
    4.072, and the -2/-2 at the rest, 0.716: 4.788 (5.817).
  - Sulfurous Blast ("If you cast this spell during your main phase, ... 3 damage ...
    instead"): 2.686 + 0.30 x 2.537 = 3.447.
  - Delayed Blast Fireball ("If this spell was cast from exile, it deals 5 damage ...
    instead"; foretell reads the value, the owner's "Like kicker: 0.70"): 3.665 + 0.30 x 2.385
    = 4.380.
  Rows: Gangrenous Zombies enters Brawl's wipe row (a use: the 2 damage at its value, 0.726,
  and the 1 damage at the rest, 0.30 x 0.591: 0.903 against 0.75). Sandman's Quicksand ("If
  this spell's mayhem cost was paid, creatures your opponents control get -2/-2 until end of
  turn instead"; CR 702.187b: mayhem casts it "from your graveyard"): as built, its mayhem
  condition read the value, as an escape's or a foretold one's does (the code's paid
  conditions), your side 0.866 to 0.260; no ruling gave that, and by the owner's ruling of
  2026-12-06 the mayhem arm is never met on the counted cast, like a flashback cast's, so fix
  round 1 (section 6) reads the plain arm whole: your side 0.866 again. Divine Smite: its phase-out arm holds no verb the leave family reads, so
  it is weighed: the exile at the value, 0.554 (0.791 read whole by L8e).
- **S8b.** Movers exactly the emulation's 14 (verdict against S8a: theirs 6, yours 3, mana 9,
  the removal row 1; Safana, Calimport Cutthroat by rounding alone). Court of Ire ("At the
  beginning of your upkeep, this enchantment deals 2 damage to any target. If you're the
  monarch, it deals 7 damage instead"): the 2 damage in full, 2.221; the 7 damage counted once
  at the value 0.399 less the 2 damage the same way 0.327, against repeating 1.661 less 1.555:
  the add 0.072: 2.293 (the arms weighed with no ceiling on the add, 1.065). Ilysian Caryatid
  ("{T}: Add one mana of any color. If you control a creature with power 4 or greater, add two
  mana of any one color instead"): a mana ability has no repeating reading, so the upgrade's
  add counts once: 3.233 + (0.998 - 0.499) = 3.731 (the ruling's "3.23 mana" kept as the
  plain part). Undermountain Adventurer ("{T}: Add {G}{G}. If you've completed a dungeon, add
  six {G} instead"): 5.403 + (2.833 - 0.944) = 7.292. Incubation Druid ("add three mana of that
  type instead") and Brood Astronomer*: 3.233 + (1.497 - 0.499) = 4.230. Tower Worker ("add
  {C}{C}{C} instead"): 2.983 + (1.460 - 0.487) = 3.956. Sarevok's Tome ("If you have the
  initiative, add {C}{C} instead"): 4.060 + (1.168 - 0.584) = 4.644. Rows: Akoum Hellkite
  enters limited's removal row (the 1 damage in full 0.146, the 2 damage's add 0.042: 0.188).
- **S8c.** No removal or mana number moves; card draw (verdict against S8b): Discover the
  Impossible ("You may cast the exiled card ... If you don't, put that card into your hand"):
  one card either way, the better outcome, the card to the hand, 1.424 (main added the cast's
  0.814 to it, two cards from one); Rashmi, Eternities Crafter 0.659 (1.153); Yennett, Cryptic
  Sovereign ("If you don't cast it, draw a card"): the draw, 0.95 x 0.3879 = 0.368 on limited,
  0.619 on Commander (1.034).
- **The rows.** No number moves (the L32d text alone).

### 4. Held, and left on main's reading (Commander, main to the weighing with no hold)

- An arm holding a verb the family reads and no counted link (the hold's (a)): Arrow Storm,
  Lightning Surge, Urza's Rage (the upgrade typed under a `ChooseOneOf`, no link: 0.723, 0.723,
  0.720 to about 0.217), Shower of Coals and Sundering Stroke (a `DamageAll` on "those
  permanents and/or players", no link: 1.244 to 0.373, 1.200 to 0.360), Twinstrike ("Destroy
  those creatures instead": a link naming no creature, 1.007 to 0.302), Gideon's Triumph ("that
  player sacrifices two of those creatures": read as yours, naming no creature, 0.622 to
  0.187), Scorching Lava (its kicked rider parked, the 2 damage in either arm: 0.647 to 0.194),
  Whirlpool Whelm (the tuck to the library, no link: 0.791 to 0.237), Mythos of Snapdax ("you
  choose the permanents for each player instead", parked: 2.337 to 0.701, and the wipe row),
  Mythos of Illuna, Hazel of the Rootbloom and Yidaro, Wandering Monster (your side), Composer
  of Spring and Court of Bounty (mana 0.924 to 0.277, 0.901 to 0.270); and 21 cards whose
  numbers would not move (the "if you don't" groups, Pillar Tombs of Aku and Umbilicus among
  them). Each is a builder gap or a record fault (the backlog).
- Fewer objects (the hold's (b)): Golden Demise ("instead only creatures your opponents
  control get -2/-2", typed as a `Pump` on any target: 2.385 to 1.360, and the wipe row),
  Marsh Casualties ("those creatures get -2/-2 instead", a `Pump` on one target: 0.645, and
  row L8f), Shatterskull Smashing ("twice X damage divided as you choose among them", read on
  one target with no X: 1.483 to 0.999).
- Raka Sanctuary and Safana, Calimport Cutthroat: both arms conditional; G57 reads the plain
  arm at its own condition and the add under the upgrade's, one value, so each reads the
  upgrade's reading, main's (Raka 0.394, outside Commander's removal row, 0.4548 against
  0.5). G57 answers it: R13's 0.30 rest on top (0.476, into the row) would weigh a repeating
  ability by the rule G57 replaced.
- Not built: G57 on card draw's repeating "instead" (card draw weighs it by R13 with its own
  ceiling); a static's "instead" (L32d).

### 5. What the whole of it moved

The kit's full dump of the last code commit (the rows' commit) against main's baseline
(`verdict-final-vs-main.txt`): numbers move on 86 cards, exactly the slices' (removal of the
opponents' creatures 64 and of yours 54 by more than 1e-9, the kit's counts 85 and 61;
18 cards in the pool, and Kirtar's Wrath on the Commander "any" side only
(9.080767542279002 to 9.080767542279), differ only by float rounding, a group's arms added
where their sum equals the better link: Chocobo Kick, Extract a Confession, Vona's Hunger and
fifteen more, Safana, Calimport Cutthroat's mana among them; mana 13;
cards gained 3; the removal row 1, Akoum Hellkite entering limited's; the wipe row 1,
Gangrenous Zombies entering Brawl's); link facts on 12 cards (DEATH L8e's twelve whose taken
arm now reads its condition); lanes 0 changed; the table scan 53 rows, all ok (DRAW 16 rows,
10 blocked; MANA 10, 8; DEATH 25, 22; USES 2, 1). Need pages: on Commander no page changes
its top 10, 318 of 505 change their order somewhere (307 of them only by such ties: these ties
swap order on need pages, never inside a top 25: from rank 158 on Commander (To the Slaughter
against High Fae Negotiator) and from rank 800 on Historic Brawl (Wildfire Howl, Chocobo
Kick)), two change their top 25's members (both
"kills the commander's toughness change makes": Sulfurous Blast in and Sephiroth, Planet's
Heir out on one, Choking Miasma in and Sulfurous Blast out on the other; `topn-commander.txt`);
on Historic Brawl none changes its top 10 or top 25 (169 of 344 change order further down).
Per slice (each verdict against the commit before): S8a 69 cards (the emulation's, with 17
rounding), S8b 14, S8c 3 (card draw alone; its verdict taken on the rows' commit, whose
source differs from S8c's in L32d's text alone). CI's checks and the standing checks ran on
the last code commit (`ci-016ebddf.log`, `standing-checks-016ebddf.txt`): CI's every step passes (ruff, the format check, `uvx ty check src/` clean, every suite under an empty HOME and cache: mtg-utils 14,350 passed);
the standing checks PASS (a/b: PASS 40, KNOWN FAIL 0, FAIL 0; c: PASS), their output files moved into the proof folder.

### 6. Fix round 1

The review (`~/mtg/tuner-work/cause-graph/drafts/review-b9-s8.md`) found every hand value right
and asked two code changes and the text below. Proofs: `~/mtg/tuner-work/cause-graph/impact/outcomes-s8-fix1/`
(one folder a dump, named by its commit; each verdict file against the commit before).

- **A mayhem arm is never met on the counted cast** (the owner's ruling of 2026-12-06, G70:
  "Never, like flashback"). CR 702.187b: "“Mayhem [cost]” means “As long as you discarded this
  card this turn, you may cast it from your graveyard by paying [cost] rather than paying its
  mana cost.”" The cast the numbers count is the one from the hand. `reads.cast_zone_holds`,
  the shared read that already makes a flashback cast's arm none ("If this spell was cast
  from a graveyard", phase's `WasCast` `Graveyard`), now reads phase's `CastVariantPaid` (and
  `CastVariantPaidInstead`) through `reads._VARIANT_CAST_ZONES`, the cast variants that cast
  the card from another zone than the hand: mayhem, from the graveyard. Every family reads it
  (the exclusive arms' `held`, the condition walks, the record). On the whole bulk one card's
  instruction is gated by a mayhem cost paid, Sandman's Quicksand ("All creatures get -2/-2
  until end of turn. If this spell's mayhem cost was paid, creatures your opponents control
  get -2/-2 until end of turn instead."); one more card carries mayhem and reads a cast from
  the graveyard, Rocket-Powered Goblin Glider ("When this Equipment enters, if it was cast from
  your graveyard, attach it to target creature you control."), whose condition was already
  never met on the counted cast and which has no removal, mana or card-draw link. The
  fourteen other cards with mayhem (Oscorp Industries among them) and Green Goblin, which
  grants it, gate nothing on it. Sandman's Quicksand, limited / Brawl /
  Commander, main, as S8 built it, and after:

  | value | main | S8 | after |
  |---|---|---|---|
  | your creatures | 0.756 / 0.872 / 0.866 | 0.227 / 0.262 / 0.260 | 0.756 / 0.872 / 0.866 |
  | opponents' creatures | 0.950 / 0.894 / 2.385 | the same | the same |
  | mana, cards gained | 0 | 0 | 0 |

  The opponents' side is the same either way, since both arms give their creatures -2/-2. Its
  link facts: the mayhem arm's link asks another zone (`cast_elsewhere`) and its outcome never
  holds (`held` False); the plain arm's link carries no condition. The verdict against S8's
  head moves Sandman's Quicksand alone (`verdict-0c2850fc-vs-b801d001.txt`; on limited the
  opponents' side differs by float rounding, back to main's to the bit). Escape's "sacrifice
  it unless it escaped" (phase's `CastVariantPaid` `Escape`) still reads the value: no ruling
  covers it (the backlog).
- **The hold's third check** (`impact.unread_arms` (c), a repeating upgrade held back by the
  conservative rule with more than one link in an arm) is kept and given a machinery test on
  fictional links that fails without it: G57's reading takes one upgrade link over one plain
  link and leaves any other shape alone, so without the check such a group would be weighed by
  R13, the rule G57 replaced for a repeating ability. Deleting it would move nothing today
  (check (a) holds every group it holds) but leave the next card of the shape to R13; the
  test is the smaller honest change. Its verdict moves nothing.
- **Text.** The rounding count names Kirtar's Wrath and where the ties reorder need pages
  (section 5); DEATH L8f's `blocked_by` says Marsh Casualties would read "its -1/-1 arm alone
  (0.4596), as if never kicked"; Raka Sanctuary is no owner's question (G57 gives the 0.394
  the code ships; section 4 and the backlog). S8c's third mover is Rashmi, Eternities Crafter
  ("Whenever you cast your first spell each turn, reveal the top card of your library. You may
  cast it without paying its mana cost if it's a spell with lesser mana value. If you don't
  cast it, put it into your hand."), as section 3 has it; the slice's brief named another
  card. A kicker reads the condition value by ONE-VALUE ("the controller's own (raid, kicker,
  bargain, ...)"): the slice's brief said otherwise, and the code reads it so (Cinderclasm
  2.083 on Commander).
- **Backlog.** Sulfurous Blast's "cast during your main phase" read as a condition (3.836 on
  Commander were the timing its caster's free choice); a snow Swamp (Gangrenous Zombies) and
  two named Workers (Tower Worker) at the one value; escape's arm.
- **What the round moved, and the checks** (`outcomes-s8-fix1/`). Fix 1 against S8's head
  (`verdict-0c2850fc-vs-b801d001.txt`): Sandman's Quicksand alone, its numbers and its link
  facts; fix 2 against fix 1 (`verdict-a6d0ba1b-vs-0c2850fc.txt`): nothing. The full dump of
  the last code commit, 0996658f (the text commit, whose `legacy.py` change is L8f's
  `blocked_by` alone), against main's baseline (`verdict-0996658f-vs-main.txt`): numbers move
  on the opponents' side on 84 cards, on yours 60 (the slice's 85 and 61 less Sandman's
  Quicksand, back to main's to the bit), mana 14, cards gained 3, the removal row 1 (Akoum
  Hellkite), the wipe row 1 (Gangrenous Zombies); link facts on 13 cards (L8e's twelve and
  Sandman's Quicksand's mayhem link, now asking another zone); lanes 0; the table scan 53 rows,
  all ok (DRAW 16 rows, 10 blocked; MANA 10, 8; DEATH 25, 22; USES 2, 1); need pages 318 of 505
  reordered on Commander, 169 of 344 on Historic Brawl. Against S8's head
  (`verdict-0996658f-vs-b801d001.txt`, `needcards-needs*.txt`): Sandman's Quicksand's value
  alone changes on 252 Commander pages and 152 Historic Brawl pages, and no page changes its
  top 10 or top 25 on either board (`topn-needs*-0996658f-vs-b801d001.txt`). CI's every step
  passes on 0996658f (`ci-0996658f.log`: ruff, the format check, `uvx ty check src/` clean,
  every suite under an empty HOME and cache, mtg-utils 14,354 passed); the standing checks PASS
  (`standing-checks-0996658f.txt`: a/b PASS 40, KNOWN FAIL 0, FAIL 0; c PASS), their output
  files moved into the proof folder.

### What the verification left

The round's independent verification (`~/mtg/tuner-work/cause-graph/drafts/verify-b9-s8-fix1.md`:
merge after text fixes, no code, fact or number to change) found the mayhem read in the
shared read every condition walk calls, keyed on the keyword's own name because phase's
`CastVariantPaid` carries nothing else (as the foretell table is), one card on the bulk
that it can move, and check (c) guarding what its docstring says (without it the group reads
0.85, the weighing G57 replaced, where the hold reads 0.70). After the rebase onto main
7a2a9ae2 ("record fixes, part two"), the coordinator's full dump of the rebased head against
main's baseline (`impact/verify-outcomes-s8-fix1/`) gives the same movers as above, value
for value. The table scan has 46 rows, all ok (DRAW 14 rows, 8 blocked; MANA 9, 7; DEATH
21, 18; USES 2, 1); the scans, CI and standing checks named above are of the commits before
that rebase, and CI ran again on the rebased head with scoring run N130. Its census of
phase's cast variants: escape (Kroxa, Titan of Death's Hunger; Uro, Titan of Nature's Wrath;
Phlage, Titan of Fire's Fury), eleven "escapes with" cards and five flashback statics read
the condition value today; foretell a condition, as a kicker's; warp, sneak and
web-slinging cast from the hand. One question goes to the owner: whether "sacrifice it
unless it escaped" is never met on the counted cast, as a mayhem arm is (Phlage's
opponents' side 1.202 on Commander today, about 0.758 by a probe under that reading; Kroxa's
and Uro's numbers do not move either way).
