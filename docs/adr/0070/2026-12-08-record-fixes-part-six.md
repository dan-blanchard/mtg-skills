## Amendment, 2026-12-08: record fixes, part six: a misread exile, a ruled cost, and six more one-card gaps

Rows of `links.legacy` blocked by a gap in the terms record, a shared read or a phase
misparse. Each built fix is one commit; three fixes were measured and handed back
without a build (fixes 4, 5 and 8). Proofs with the proof kit over every card the bulk
holds (35,454), outputs in `~/mtg/tuner-work/cause-graph/impact/record-fixes-6/` (one
`noneeds` dump per commit, `verdict-<sha>-vs-<sha>.txt` against the commit before, main's
baseline `kit/baselines/c69499358f…` (65490cd2) for the first; probes in `probe/`). Card
texts are the repository's own lookups (`kit/card.sh`, `cards/`); rules are
`rules-lookup` on the 2026-06-19 rules file (`rules.txt`).

### The rulings used (quoted from the rulings digest, `drafts/rulings-digest.md`)

- ONE-VALUE: "Every condition in every per-card number reads ONE value, 0.70, whoever's
  the condition is" / "A choice the controller makes ("you may") is NOT a condition".
- COST: "A cost is priced by supply where the board measures it, and is a condition
  where it does not, wherever the card writes it and whether the ability is one-shot or
  repeating."
- R13: "an "instead" or "otherwise" the arm its condition gives at that condition's (...)
  value and the other arm at the rest of it".
- G48: "An event's qualifier keeps the condition value until the event's rate reads it".
- G72: "A repeating optional trigger that needs a supply no input measures counts once
  (...) a card of a named kind in a graveyard to return, in a library to find, or in the
  card's own exile pile".
- G85: "Every other unmeasured cost (an artifact, a tribe member, a token of a kind, a
  card of a kind from hand or graveyard, an X, taps of others) STAYS one use at full
  value until its supply is measured".
- G97 (Ardent Dustspeaker one use in full) and G98 as revised ("Neera, Wild Mage reads
  the one condition value, 0.412 cards on Commander, by the owner's COST ruling").

### Fix 1: an "it" after a pick out of a revealed hand (190ad066)

"Whenever this creature deals combat damage to a player, you may remove a menace counter
from it. When you do, that player reveals their hand and you choose a nonland card from
it. Exile that card." (Biting-Palm Ninja). The cause was ours: the shared anaphora walk
(`boosts._anaphora`, read by `named_object` and every leave and boost read) named an
"it" by the last object an earlier instruction named, the card the counter left; phase
types the pick as a `RevealHand` with a `card_filter` and the exile as a `ChangeZone` on
`ParentTarget`. The walk now names the card picked (`boosts.PICKED_CARD`: in that hand,
CR 701.20b, "Revealing a card doesn't cause it to leave the zone it's in"), no object on
the battlefield, so the card has no leave link. The census of every pick out of a
revealed hand (`probe/f1movers.txt`: the 140 cards with one among those whose text says
"reveal" and "hand") moves the Ninja alone: your
side 0.640 / 0.813 / 0.772 to 0 on limited / Brawl / Commander (its own leave link was
the only one), no row answer. The same walk skips a `ChooseFromZone` pick too, but
there the "it" names a player filter of no type or an `Any` and reaches no link
(`probe/f1census.txt`): left as it is. The kit's proof (`verdict-190ad066-vs-c6949935….txt`):
the Ninja's number and its one leave link, nothing else; lanes 0.

### Fix 2: Neera, Wild Mage reads the one condition value (36bcae65)

G98 as revised, built: DRAW L65 and L2e narrow (2 cards to 1 each) to a carried give-up
of a kind G72 names (`legacy._G72_GIVE_UPS`: a card of a named kind put from your
graveyard, Ardent Dustspeaker, held by G97 at 0.553 on Commander). Neera's spell put on
the bottom ("you may put it on the bottom of its owner's library. If you do, reveal cards
(...) You may cast that card") reads the record's condition by COST, under the count-once
ceiling: 0.423 / 0.524 / 0.589 to 0.296 / 0.367 / 0.412 cards (Commander: 0.8264 uses x
0.95 x 0.70 x 0.75 cards a use, the uses and the cards a use the number's own).

### Fix 3: a hideaway's linked play in a trigger reads that trigger's event (d15605f2)

The hideaway link (CR 607.2a) is delivered as the hideaway goes off and reads the record
at its linked play. Where that play sits in a triggered ability, the trigger's event is
its gate, which the play's record does not hold (its own trigger delivers it):
`terms.gated_by_its_trigger` adds it as a condition, read as G48 reads an event's
qualifier (a step trigger's event, which every turn holds, is none). Before and after,
both at the condition value (L19b set the same reading): Smuggler's Buggy ("Whenever this
Vehicle deals combat damage to a player, you may cast the exiled card") 0.687 / 0.781 /
0.832 cards; Watcher for Tomorrow ("When this creature leaves the battlefield, put the
exiled card into its owner's hand") 0.869 / 0.901 / 0.917. No card is held for an unrated
event: the gate is a condition, no count-once reason. DRAW L19b narrows (4 to 2) to the
hideaways whose play the record does not link (Evercoat Ursine's "you may play one of
them", Dragon-Kami's Egg's cast "from among cards you own in exile with hatching
counters": no `ExiledBySource`). One more link fact moved: Widespread Thieving's play
(after "Whenever you cast a multicolored spell", waiting on its {W}{U}{B}{R}{G}) reads
`own_condition` False (the event's condition is the game's); no number. Its pin in
`test_links_record_fixes_part_one` was missed in the fix's commit and is a commit of
its own (fe216aa3), found by the CI run.

### Fix 4: DRAW L2d, measured and stopped

The four legal cards behind L2d (`probe/l2d-*.txt`): Academy Loremaster and Oblivious
Bookworm move with the row deleted, Intet, the Dreamer and Shanna, Purifying Blade do not
(other words hold them; Elfhame Sanctuary is L2c's). Oblivious Bookworm ("you may draw a
card. If you do, discard a card unless a permanent entered the battlefield face down
under your control this turn or you turned a permanent face up this turn"): main 0.873
cards on Commander; with L2d deleted a free repeating draw, 2.702 (2.844 uses x 0.95);
read as a loot every end step, 0.675 (x 0.25, a filtered card); with the discard at the
one condition value, 1.283 (1 - 0.70 + 0.25 x 0.70 = 0.475 a use). The recovery stage
already reads the parked discard (`recovery.ALLOWLIST["discard"]`), but card draw reads no
recovered node (`draws._takes` reads typed `Discard`s), a count off the `MANY` mark is
needed, and the number has no fractional discard for an "unless"; reading recovered
discards would move about twenty more cards' card draw. Academy Loremaster ("that player
may draw an additional card. If they do, spells they cast this turn cost {2} more to
cast"): 0.610 to 1.829 with the row deleted; its parked clause takes no card, and no
ruling prices the tax. Elfhame Sanctuary's skipped draw step is a card taken that no link
fact carries. Nothing built; L2d stands.

### Fix 5: DRAW L2i, measured and held (Izzet Keyrune)

"{U}{R}: Until end of turn, this artifact becomes a 2/1 (...) artifact creature.
Whenever this artifact deals combat damage to a player, you may draw a card. If you do,
discard a card." What the text gives: a use is an animation, priced by the use-rate
table for a 2-mana activated ability (`Board.use_rate`, kind `mana`), then a combat
connection at the creature combat rate (0.315 a turn): 1.4929 animations on Commander x
0.315 x 0.95 x 0.25 (a loot) = 0.112 cards (0.070 limited, 0.089 Brawl;
`probe/keyrune.py`). Main reads 0.191 / 0.198 / 0.206 (one use, L2i), the row deleted
0.284 on Commander. No link fact ties the animation's use rate to the combat trigger:
held, both numbers handed back.

### Fix 6: a mass verb's "instead" typed as its one-object form (439ff0a8)

"Creatures target player controls get -1/-1 until end of turn. If this spell was kicked,
those creatures get -2/-2 until end of turn instead." (Marsh Casualties): phase types the
kicked arm as a `Pump` on `ParentTarget`, one object, after the `PumpAll`. A
`misparsed_shapes` row (retirement canary `test_mass_instead_as_one_object_canary`)
writes the mass verb over the replaced instruction's filter (CR 614.1a): four cards on the
bulk (`probe/shapecensus.txt`, shape (a)), Marsh Casualties and three pumps of your own
creatures (Dauntless Unity, Guul Draz Overseer, Pride of Conquerors, which lose the
`boosts_others|you|target_spell` / `target_ability` lane key the one-object misread gave
them: they target nothing). Marsh Casualties weighs the kicked sweep at 0.70 and the
plain one at 0.30 (R13): theirs 0.536 / 0.595 / 0.646 to 0.861 / 0.809 / 0.759 (Commander:
0.30 x 0.4596 + 0.70 x 0.8879, each sweep the number's own reading, the kicked one cast
with its {3}); yours 0.611 / 0.656 / 0.594 to 0.624 / 0.713 / 0.728; it enters limited's
wipe row. DEATH L8f went: its other card, Golden Demise (its "instead only creatures your
opponents control get -2/-2" typed as a `Pump` on `Any`), reads the record's condition on
that link, no number moving (the sweep is its ability's better link).

### Fix 7: USES L60, the cost leaves phase could not parse (819ada76)

The thirteen cards and their unparsed leaves (`probe/l60leaves.py`): Ion Storm "Remove a
+1/+1 counter or a charge counter from a permanent you control" (read by the shared
clause grammar: `parse_clause`'s `remove_counter`, `read_clause`'s `Permanent` and
`Yours` marks, no `Self`; `supplies.unparsed_cost_read`, which the record and the
count-once whitelist both read: a typed removal's `other_counters`, the word "counters it
cannot count", one use in full by G85); Korlash, Heir to Blackblade, Linessa, Zephyr
Mage, Page, Loose Leaf and Skoa, Embermage, the rest of the card's own name after the
comma phase cut it at in "Discard another card named ..." (a `misparsed_shapes` row writes
the name whole, six cards on the bulk with Baru and Oriss, canary
`test_name_split_discard_canary`; the discard of a second copy is the number's own
`needs_copy`); Soul Diviner's "creature", "land", "or planeswalker you control", its
counter removal's filter list split at its commas (split off as L60b, blocked: no grammar
read of a list of card types; nothing moves without it); and seven cards legal nowhere
(Acornelia's "{A}", Clay Pigeon's throw, Gold Mine's node, The Secret Lair's word, and
Built Bear's, Loopy Lobster's and Mijo's text of another ability cut into a cost), which
stay L60's. No number moves.

### Fix 8: an "if you do" after mana paid on resolution, measured (no build)

| card | text | today (theirs, Commander) | row deleted | mana priced by the use-rate table | what the record lacks; recommendation |
|---|---|---|---|---|---|
| Winter's Chill | "its controller may pay {1} or {2}. If that player doesn't, destroy that creature at end of combat" | 0.770 (yours 0.841) | 0.539 (0.589) | none: another player's payment, which the table (the controller's own activations) does not measure | the payer ("its controller" of each chosen attacker, either side); hold |
| Boulder Jockey (legal nowhere) | "you may pay {D}. If you do, create a 3/3 ... Boulder" | 0 | 0 | none: a land drop, no mana | a {D} payment; hold |
| Giant Albatross | "When this creature dies, you may pay {1}{U}. If you do, for each creature that dealt damage to this creature this turn, destroy that creature unless its controller pays 2 life." | 0.132 | 0.132 | about 0.036 (0.132 x 0.273, the table's use-turn share of a 2-mana ability on the turns it leaves play; 0.031 limited, 0.035 Brawl) | nothing for the payer (yours); the table measures activations used when chosen, not a one-time offer on a death: hold until a resolution-mana rate is measured |
| Ib Halfheart, Goblin Tactician | "Whenever another Goblin you control becomes blocked, sacrifice it. If you do, it deals 4 damage to each creature blocking it." | 0.181 | 0.127 (out of the limited and Brawl removal rows) | not mana: a mandatory sacrifice of the trigger's own Goblin | the sacrificed object is the trigger's watched one, always there (G54's "always payable"); build later as no condition (today's reading) |
| Which of You Burns Brightest? (legal nowhere) | "you may pay {X}. If you do, this scheme deals X damage to target opponent ... and each creature that player ... controls" | 1.461 | 1.022 | an X: the stated half of your mana | hold |

`probe/f8-norow.txt`, `probe/f8.py`. No card crosses a row on the use-rate reading.

### The simplify pass

One reviewer over the slice's source diff, quality only (f2bb3261, no value moving): one
iterator over an ability body's "instead" sub-ability for the two `misparsed_shapes`
rows that read it (`_instead_subs`); the name-split row rewrites only the `Named`
property it read; USES L60 and L60b share one split of the unparsed leaves, the
removal's list walked only where a leaf is unparsed. Skipped: memoizing
`supplies.unparsed_cost_read` (it runs only on unparsed leaves, in a record build memoized
per tree); a shared constructor for the event condition `legacy._event_as_intervening`
also builds (terms does not import legacy).

### The proof

Per commit, against the commit before (`noneeds` dumps): fix 1 (190ad066) Biting-Palm
Ninja's your side and leave link; fix 2 (36bcae65) Neera's card draw and its link; fix 3
(d15605f2) no number, Widespread Thieving's `own_condition`; fix 6 (439ff0a8) Marsh
Casualties theirs, yours and limited's wipe row, link facts on Marsh Casualties and
Golden Demise, lanes on Dauntless Unity, Guul Draz Overseer and Pride of Conquerors (each
loses `boosts_others|you|target_spell|high|` or `...|target_ability|high|`); fix 7
(819ada76) no number, link facts (the count-once words) on Ion Storm, Korlash, Linessa,
Page and Skoa. The table scan clean on every commit.

The full dump of f2bb3261 against main's baseline (`verdict-f2bb3261-full-vs-c6949935….txt`):
numbers on Neera (card draw), Marsh Casualties (theirs, yours, limited's wipe row: the one
row answer that differs from main) and Biting-Palm Ninja (yours); link facts on 10 cards;
lanes on 3 cards (above); the scan 49 rows, none not ok; the need pages change in values
on 283 Commander needs (280 in order) and 11 Historic Brawl needs (10 in order), none in
its top 10 or top 25 (`topn-commander.txt`, `topn-brawl.txt`: 0 of 505 and 0 of 344).
VERDICT: "TUNER-READ VALUES MOVED (scoring run needed): theirs on 1 cards; wipe_row on 1
cards; yours on 2 cards; lanes on 3 cards; need pages (Commander board): 280 in order, 283
in values, 0 needs on one side only; need pages (Historic Brawl board): 10 in order, 11 in
values, 0 needs on one side only".

CI's checks (`tools/ci.sh`): on f2bb3261 one pin failed (fix 3's, above;
`ci-f2bb3261.txt`); on fe216aa3 clean (`ci-fe216aa3.txt`: ruff, format, ty; mtg-utils 14,703 passed, 952 skipped; every skill suite passed). The standing checks on fe216aa3
(`standing-checks-fe216aa3.txt`, `standing-tree-fe216aa3.json`, moved into the folder):
a/b PASS 40, c PASS.

### The tables, and what the slice leaves

The tables as the code has them: DRAW 13 rows (eleven blocked), MANA 2 (one blocked),
DEATH 8 (six blocked), USES 3 (two blocked), BODY 23 (eight blocked).

Left (the backlog's "What record fixes, part six left"): DRAW L2d (fix 4: card draw
reads no recovered discard; Academy Loremaster's tax; Elfhame Sanctuary's skipped draw
step); DRAW L2i (fix 5: Izzet Keyrune's animation, 0.112 by the text against main's
0.206); DEATH L64 and L16e (fix 8's table); the hideaway gate read at the condition value
and Watcher for Tomorrow's two links for one card; Golden Demise's "instead" typed on one
target of any kind; USES L60b (a grammar read of a list of card types).

### What the review left (2026-12-08)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-record-fixes-6.md`) worked
every mover by hand before reading the builder's (all equal: Neera, Wild Mage 0.8264 x 0.95
x 0.70 x 0.75 = 0.412; Marsh Casualties 0.30 x 0.4596 + 0.70 x 0.8878 = 0.759, its per-use
figure 1.33 over limited's wipe line of 0.75; Biting-Palm Ninja's own side 0, the exiled
card being in the opponent's hand), found each built fix's mutation caught by a named test
and no need page changing its top 10 or top 25. Corrections to the text above, none
changing a number:

- Fix 1's census: 152 cards on the bulk pick a card out of a hand (140 "reveal", twelve
  more "look at"); the whole-bulk proof still moves the Ninja alone.
- Fix 3: Widespread Thieving's `own_condition` going True to False is KNOWN WRONG by the
  card's text ("Whenever you cast a multicolored spell" is the controller's own action): the
  gate writes the event as the game's where `legacy._event_as_intervening` decides that per
  card. A fact no number reads: the backlog. No number moves by fix 3 because the condition
  was already read (by L19b for Smuggler's Buggy and Watcher for Tomorrow, by the cards'
  own conditions for the rest); the link is a one-shot, so the ceiling never applies.
- Watcher for Tomorrow is not "one card counted by two links": the number takes the larger
  link (0.9166, the hideaway link alone).
- Marsh Casualties is a one-shot: its weighing is the either/or slice S8's, not G57's (which
  is a repeating ability's upgrade).

Rulings on what the builder left open (the coordinator's, checked against the owner's words
by the reviewer): the hideaway gate reads the one condition value (ONE-VALUE, and G48's
"until the event's rate reads it"; Smuggler's Buggy 0.832 on Commander against about 0.964
as the chance it connects at least once, an upper bound with crew unmodelled); Ib Halfheart
reads no condition by G54 (0.181 on Commander, today's reading; the row holds it until the
record names the trigger's own Goblin as what is given up). For the backlog, not blocking:
the gate also multiplies the hideaway's own look by 0.70, though the look happens as the
card enters (older than this slice: Smuggler's Buggy 1.010 with the look unconditioned); no
test pins the gate's exemption for step triggers, nor fix 6's three lane removals.
