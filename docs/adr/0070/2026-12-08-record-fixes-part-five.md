## Amendment, 2026-12-08: record fixes, part five: whose turn, whose gain, and six more one-card gaps

Rows of `links.legacy` blocked by a gap in the terms record, a shared read or a number's
reading. Each fix closes one gap, one commit each (two follow-ups, each its own commit),
and deletes or narrows the rows that then turn nothing. Proofs with the proof kit over
every card the bulk holds (35,454), outputs in
`~/mtg/tuner-work/cause-graph/impact/record-fixes-5/` (one `noneeds` dump per commit,
`verdict-<sha>-vs-<sha>.txt` against the commit before, main's baseline
`kit/baselines/2b9befc6…` (6f9ac633) for the first; probes in `probe/`). Card texts are the
repository's own lookups (`kit/card.sh`, `cards/`); rules are `rules-lookup` on the
2026-06-19 rules file (`rules.txt`).

### The rulings used (quoted from the rulings digest, `drafts/rulings-digest.md`)

- ONE-VALUE: "Every condition in every per-card number reads ONE value, 0.70, whoever's
  the condition is: the controller's own (...), another player's choice (...), a state
  of the game, a count, a flip (...)" / "A choice the controller makes ("you may") is NOT
  a condition".
- R13: "an "instead" or "otherwise" the arm its condition gives at that condition's (...)
  value and the other arm at the rest of it".
- COST: "A cost is priced by supply where the board measures it, and is a condition where
  it does not, wherever the card writes it and whether the ability is one-shot or
  repeating."
- G55: "A conditional repeating use reads the smaller of once and the condition value
  times its repeating reading".
- G57: "A repeating ability with a better version "instead": the plain part in full, the
  ceiling on what the upgrade adds."
- G60: "A granting condition on the card's own state is an ordinary condition. (...) Not
  this: a condition the counted use or event always meets (Kellan, Planar Trailblazer's
  printed type; Harold and Bob's "if it was a creature"), which is none; an upgrade beside
  a plain form (Orochi Merge-Keeper: G57)."
- G72: "A repeating optional trigger that needs a supply no input measures counts once".
- G92: "Canoptek Wraith's search waits on the payment that chose its land (...) the search
  acts on the land the paid-for instruction chose, so it happens only if that was paid."
- G96 to G99 (the coordinator's, under the owner's delegation, on this slice's questions):
  G96, "A static's condition on whose turn it is is no condition: it is a fact of the turn
  structure, counted on the turns it names."; G97, "Ardent Dustspeaker stays at one use in
  full, by the owner's G72"; G98, "Neera, Wild Mage stays held at main's 0.589 cards, known
  wrong" ("the spell given up is a card of yours lost for the card gained"); G99, "Devouring
  Sugarmaw keeps its link and its 0.425 on your own side".

### Fix 1: whose turn it is, measured, then built by G96 (DEATH L32c, DRAW L27d deleted)

"During turns other than yours, creatures you control get -0/-2." (Vibrating Sphere, its
your-side removal number) and "During your turn, each non-Equipment artifact and
non-Aura enchantment you control with mana value 4 or greater is a 4/4 Elemental
creature (...) and has "Whenever this creature deals combat damage to a player, draw a
card."" (Bello, Bard of the Brambles, card draw). Three readings each (limited / Brawl /
Commander, `probe/f1-main.jsonl`, `f1-norow.jsonl`):

| card | main (no condition) | the one condition value (row deleted) | on the turns the text names only |
|---|---|---|---|
| Vibrating Sphere, yours | 1.507 / 2.113 / 2.205 | 0.547 / 0.684 / 0.654 (under the count-once ceiling) | main's: the static applies on the opponents' turns of every round (CR 611.3a), one application a round, as the number reads it |
| Bello, cards | 0.795 / 0.832 / 0.856 | 0.557 / 0.583 / 0.599 | main's: the artifact is a creature only on your turn, and only an attacking creature deals combat damage to a player (CR 508.1, 510.1b) |

Both were held at main's first, as the brief asked (10945451; no value moved,
`verdict-10945451-vs-2b9befc6….txt`), with the recommendation of no condition for either.
The coordinator ruled it (G96), and commit 6a4f75b8 builds it: a static's whole condition
that names only whose turn it is (`reads.names_whose_turn_only`: phase's `DuringYourTurn`,
`IsYourTurn`, `IsOpponentsTurn`, `UnlessYourTurn`, or the `Not` of one) is settled `always`
in the record, on the static and on what it grants, beside `reads.met_by_own_pick` and
`met_by_its_own_event`. DEATH L32c and DRAW L27d turned nothing and went. Every link the bulk holds that the read reaches (`verdict-6a4f75b8-full-vs-fb68b123-full.txt`,
`probe/g96-facts.txt`): Vibrating Sphere's -0/-2 and Bello's granted draw (the rows' reading,
kept: no fact moved), and one more, Gourmand's Talent ("During your turn, artifacts you
control are Foods in addition to their other types and have "{2}, {T}, Sacrifice this
artifact: You gain 3 life.""): its granted sacrifice of the artifact itself reads
`conditional` False (was True, with its "a condition" word gone); no creature, so its
numbers stay 0. No number moved on any card, no removal-row or wipe-row answer, no need page.

### Fix 2: a gain that is the deciding player's own (DRAW L25d deleted)

"Whenever this creature attacks, defending player may draw a card." (Harbor Guardian):
another player's "may" on an instruction that acts for that player. The record now aligns
such a decider with its instruction (`terms.Decider.aligned`, by `_Builder._acts_for`:
Harbor Guardian's draw is the defending player's, aligned; Shakedown Heavy's "defending
player may have you draw a card" is yours, not aligned), and a gain's view
(`terms.resolved`'s `gains`, which card draw passes) reads it on that player's share as
their own option and no other player's decision. A decider who may be the controller keeps
B1's reading on another player's share (Arcane Denial's "Its controller may draw up to two
cards": the backlog). DRAW L25d (15 cards) turned nothing and went. No number moved and no
link fact either: the gain is another player's, counted by no number
(`verdict-54c1d722-vs-10945451.txt`).

### Fix 3: an "otherwise" arm reads another player's option once (DRAW L43b deleted)

"Then any other player may pay 2 life. If a player does, put that card into its owner's
graveyard. Otherwise, that player draws a card." (Zur's Weirding). The double reading the
row prevented: the card-draw number weighs the "otherwise" arm at the rest of the option's
value (R13, `outcomes.combine`: 0.30), and `delivered_share` multiplied the link's
`opponent_decides`, which `terms.decided` read from the same option's wait, by 0.70 again
(0.30 x 0.70). `terms.decided` now reads the "otherwise" of an option, where the record
holds the outcome (`weighed_otherwise`), as no decider of the arm apart, as
`after_is_condition` reads no condition there. L43b turned nothing and went. Zur's
Weirding stays 0.196 / 0.223 / 0.238 cards (hand on Commander: 0.834 uses, the number's
own, x 0.95 x 0.30 = 0.2377; read twice it would be 0.166). No removal or mana link has the
shape: no other fact moved (`verdict-46ea66b0-vs-54c1d722.txt`).

### Fix 4: a type the card prints is met (DRAW L27b deleted, MANA L27b narrowed)

"{1}{R}: If Kellan is a Scout, it becomes a Human Faerie Detective and gains "Whenever
Kellan deals combat damage to a player, exile the top card of your library. You may play
that card this turn."" on a Human Faerie Scout; "{1}: If Nog is a Rogue, he becomes a
Ferengi Scout (...) and gains "Whenever Nog becomes tapped, surveil 2."" on a Ferengi
Rogue. What the text gives: the first step of a ladder the card climbs by paying, whose
condition its printed type meets on the use counted. G60 rules it by its words ("Kellan,
Planar Trailblazer's printed type (...) which is none"), so it was applied: the shared
read `reads.met_by_its_printed_type` (a `SourceMatchesFilter` of a `Typed` filter, each
word a type or subtype the card prints) is settled `always` in the record, on the clause
and on what it grants. A later step (Kellan's "If Kellan is a Detective", Nog's "If Nog is
a Scout", Ascendant Spirit's "If this creature is an Angel") is reached by the card's own
earlier activations and stays a condition (G60). G53 (a level, a station tier, "Solved")
does not reach the first step by its words: it names a payment made earlier that the
ability exists only from, where here the type is printed. DRAW L27b turned nothing and
went; no number moved. MANA L27b is narrowed to a quality beside a plain form: Orochi
Merge-Keeper ("{T}: Add {G}. As long as this creature is modified, it has "{T}: Add
{G}{G}.""), which G60 reads by G57; held, since the mana number weighs no upgrade granted
beside a plain ability across two abilities (`impact.upgrade_worths` weighs an "instead"
the record holds as one outcome). Its readings (`probe/orochi.py`): main 5.197 / 5.671 /
6.465 mana; the condition value with the row deleted 2.598 / 2.836 / 3.233 (the plain {G}
alone); G57, the plain part in full plus the ceiling on the added {G} (the once reading of
one {G} at 0.70 against 0.70 x its repeating reading), 3.259 / 3.526 / 3.945. Verdict
(`verdict-7d42d84b-vs-46ea66b0.txt`): nothing moved.

### Fix 5: a wait carried to what acts on the waiting clause's result (MANA L7 deleted, DRAW L2e narrowed, DRAW L65 new)

An instruction whose own clause chain waits on nothing, and that acts on what the nearest
earlier clause of its chain made or chose (its target a `TrackedSet` or `ParentTarget`, or
a card with the same name as the one chosen, `SameNameAsParentTarget`:
`reads.acts_on_earlier_result`), waits on what that clause waits on
(`terms._Builder._carry_result_waits`), whatever sentence it is in: G92's reason. Canoptek
Wraith's search ("If you do, choose a land you control. Then search your library for up to
two basic land cards which have the same name as the chosen land") waits on the {3} paid:
4.229 mana on Commander, main's; MANA L7 turned nothing and went. The second gap L2e named
(the give-ups held as payments) was closed by "a free you may" (`terms._action_what`).
With both, DRAW L2e's cards read:

| card | text the play waits on | main | now | hand |
|---|---|---|---|---|
| Party Thrasher | "you may discard a card. If you do, exile the top two cards (...), then choose one of them. You may play that card this turn." | 0.563 / 0.654 / 0.610 | 0.821 / 1.005 / 0.870 | a discard, spare cards (COST): each first main phase, capped by them: 0.9154 uses (the number's own) x 0.95 x 1 (its window share, the number's own) on Commander |
| Redcap Gutter-Dweller | "you may sacrifice another creature. If you do, (...) exile the top card of your library. You may play that card this turn." | 0.217 / 0.294 / 0.289 | 0.557 / 0.894 / 0.805 | a plain creature (CREATURE-COST): 1.6947 uses (its own sacrifice's reading) x 0.95 x 0.5 on Commander |
| Ardent Dustspeaker | "you may put an instant or sorcery card from your graveyard on the bottom of your library. If you do, (...)" | 0.369 / 0.542 / 0.553 | held | |
| Neera, Wild Mage | "you may put it on the bottom of its owner's library. If you do, reveal cards (...)" | 0.423 / 0.524 / 0.589 | held | |

Ardent Dustspeaker's and Neera's give-ups are unmeasured: the ruling on costs reads them at
the one condition value (0.387 and 0.412 on Commander under the ceiling), G72's reason once
at full (main's); Neera's spell is always there as its trigger resolves (read as a cost
always payable, it would repeat: 0.960). L2e is narrowed to them (W5,
`legacy._carried_unmeasured`: a carried wait on an unmeasured give-up of the controller's)
and the new DRAW L65 reads them as before the carry (no condition), both blocked and RULED:
G97 keeps Ardent Dustspeaker at one use in full by G72 (0.553), released by a measured input
of the instant and sorcery cards in your graveyard; G98 keeps Neera at main's 0.589, known
wrong (the spell given up is a card taken, near no cards gained), released when a spell given
up from the stack is read as a card taken. The proof found three more movers (`verdict-7ad72e7e-vs-7d42d84b.txt`, the fix with
its W5 follow-up 7ad72e7e, which keeps an instruction's own "if you do" out of W5: Reno and
Rude's "Then you may sacrifice another creature or artifact. If you do, you may play the
exiled card this turn" read no condition in the first proof, 871d293b, whose scan showed
L65 at 3 cards): Rotisserie Elemental ("Then you may sacrifice it. If you do, exile the top
X cards (...) You may play those cards this turn.": the play waits on the card given up,
once, costs part two's reading) 0.304 to 0.312 cards on Commander (0.6578 uses, its own
sacrifice's reading, x 0.95 x 0.5; limited and Brawl unchanged); Biting-Palm Ninja ("you
may remove a menace counter from it. When you do, (...) you choose a nonland card from it.
Exile that card.": the exile waits on the counter, capped by the one it enters with) your
side 0.860 to 0.813 on Brawl, the number's own once reading, on a leave link that reads the
card itself where the text exiles a card from a hand (a misread older than this slice: the
backlog); Ral and the Implicit Maze's chapter II play gains its discard as `spends`, no
number. Link facts on 6 cards; lanes 0; scan 29 rows, none not ok.

### Fix 6: a cast's own constraint and alternative cost (DRAW L2g narrowed)

A cast an instruction permits is subject to its own text (`terms._Builder._cast_terms`): a
constraint on the spell cast, where the cast is of one card ("You may cast the exiled card
without paying its mana cost if it's a spell with mana value less than or equal to Ryan's
power." — Ryan Sinclair), is a condition on what was revealed (ONE-VALUE: a state, a
count); the alternative cost paid as it is cast (CR 118.9; "You may cast that card by
discarding a card rather than paying its mana cost." — The Infamous Cruelclaw) is a
payment, priced by its supply where the board measures it (`terms.own_cost_paid`, read by
`supplies_given` and `_priced`: a discard from the cards you can spare). Movers: Ryan
Sinclair 0.369 / 0.469 / 0.446 to 0.258 / 0.328 / 0.312 cards (once, the smaller reading
by G55: 0.6258 uses x 0.95 x 0.70 x 0.75 on Commander, the uses and the cards a use the
number's own); The Infamous Cruelclaw on Brawl 0.313 to 0.317 (each combat damage, capped
by spare cards: 0.6664 uses x 0.95 x 0.5; limited and Commander unchanged). Bismuth
Mindrender's "by paying life equal to the spell's mana value" is held in the record as a
payment of an amount it cannot count (unmeasured), no number. Yennett, Cryptic Sovereign is
outside the row (phase types no constraint: G77, known wrong). The first proof
(`verdict-5d444bbd-vs-7ad72e7e.txt`) moved five spells the row did not hold, whose
constraint filters a pool of exiled cards ("You may cast any number of spells with mana
value 5 or less from among them" — Hazoret's Undying Fury; Captain Benjamin Sisko, Kotis,
the Fangkeeper, Villainous Wealth, Perception Bobblehead): no chance on one card, which no
ruling reads as a condition. The follow-up (fbdf8bcb) reads a constraint as a condition only
on a cast of one card (not one that picks among the cards an earlier clause exiled,
`terms.POOL_CASTS`), and DRAW L2g stays, narrowed (6 cards to 2: Cosmic Cube, Kiora,
Sovereign of the Deep), with no number at stake either way.

### Fix 7: a punisher sacrifice naming no creature reads the record (DEATH L17c narrowed)

"At the beginning of your upkeep, you may sacrifice an artifact. If you don't, tap this
creature and it deals 2 damage to you." (Yawgmoth Demon): the controller's own option over
permanents its link names no creature among. L17c held it as another player's decision; it
now reads the record: certain, and no creature of yours (its your-side number 0, main's).
The brief asked for the link's sacrifice to read the record's payment, so a non-creature
give-up counts no creature of yours. For Devouring Sugarmaw ("At the beginning of your
upkeep, you may sacrifice an artifact, enchantment, or token. If you don't, tap this
creature.") the record's payment names "a token" (`what` token), no plain creature, yet a
creature token is a creature, and the controller can pick an artifact or enchantment
creature too: counting no creature of yours (0.425 to 0 on Commander, 0.320 to 0 limited,
0.434 to 0 Brawl) is not the text's, and counting one each upkeep when one is a token,
artifact or enchantment needs a share no input measures. L17c is narrowed (2 cards to 1)
to a punisher sacrifice that can take a creature (`DeathRead.hit`), Devouring Sugarmaw held
at main's; RULED by G99 (it keeps its link and its 0.425: a creature token is among what it
can sacrifice, so 0 would drop a real use), released by a measured supply of your creature
tokens. Verdict (`verdict-8cd9d133-vs-5d444bbd.txt`):
no number; Yawgmoth Demon's sacrifice link `certain` False to True and its "an opponent's
choice" word gone (and its sacrifice-outlet label facts, booleans unchanged); lanes 0.

### Fix 8: the mana number reads another player's decision at the one value (MANA L7b deleted)

`mana_impact`'s reading of a use (`_route_reads`' `made`) took the condition value on
`conditional` alone; it now takes it where another player decides the link
(`ManaLink.opponent_pays`), as the removal and card-draw numbers do (ONE-VALUE: "another
player's choice"). The census of every mana link on the bulk with `opponent_pays`
(`probe/oppays.py`, `f8-before.jsonl`, `f8-after.jsonl`) finds 10 cards and moves none:
each such link of yours was read at that value already, by MANA L7b's condition (Tempting
Contract 1.801 mana on Commander, Terrapact Intimidator 4.965, Rootweaver Druid 3.400) or by
its record's (Divert Disaster, Smothering Tithe); the other five cards' links of that kind
are another player's (`whose` theirs: Hired Giant, Old-Growth Dryads, Demolition Field,
Tempt with Discovery, The Goblin King's Offer), which no number counts. L7b then turned no number and went (its cards' `conditional` reads the record's
False, `opponent_pays` True). The per-opponent count stays one opponent (Tempting
Contract's Treasure and Rootweaver Druid's land come once for each opponent who takes the
option: the backlog). Verdict (`verdict-cae1b6de-vs-fbdf8bcb.txt`): no number; link facts on the 5 cards L7b turned; lanes 0; scan 28 rows.

### The simplify pass

One reviewer over the slice's source diff (quality only). Applied (commit fb68b123, no value
moving): one guard for a `Typed` filter of type words alone shared by
`reads.met_by_its_own_event` and `met_by_its_printed_type` (`reads._bare_type_words`);
`acts_on_earlier_result` through `reads.find_owner_wrapper`; the carried waits looked up by
the builder's own node index and kept as `TreeTerms.result_carried`, which W5 reads in place
of re-walking the chain; one pool-cast test (`terms.casts_from_a_pool`) for the record and
W7; `ManaRead.gate` and `chain`, read by no row since MANA L7 and L7b went, removed. Skipped:
caching `_acts_for` in `_Builder._align`; one helper for the key-prefix test written in six
places, most outside the slice's diff. Verdict (`verdict-fb68b123-full-vs-cae1b6de.txt`):
no number, no link fact. A pin of fix 8's in `test_links_mana_impact` missed the fix's
commit and is its own commit (4fb3edc7).

### The proof

Per commit, against the commit before (`noneeds` dumps): fix 1 (10945451) nothing; fix 2
(54c1d722) nothing, not a link fact; fix 3 (46ea66b0) nothing; fix 4 (7d42d84b) nothing;
fix 5 (871d293b, proof not valid: L65's scan recount 3 against 2) with its W5 follow-up
(7ad72e7e, against fix 4) Party Thrasher, Redcap Gutter-Dweller, Rotisserie Elemental (card
draw), Biting-Palm Ninja (your side), link facts on 6 cards; fix 6 (5d444bbd) Ryan Sinclair,
The Infamous Cruelclaw and five pool spells, its follow-up (fbdf8bcb, after fix 7) the five
back to main's; fix 7 (8cd9d133) Yawgmoth Demon's link facts; fix 8 (cae1b6de) link facts on
5 cards (MANA L7b's), no number. Lanes 0 and the table scan clean on every commit but
871d293b (32 rows on main to 28).

The full dump of fb68b123 against main's baseline (`verdict-final.txt`): numbers on card
draw (Party Thrasher, Redcap Gutter-Dweller, Rotisserie Elemental, Ryan Sinclair, The
Infamous Cruelclaw) and your side (Biting-Palm Ninja); no removal-row or wipe-row answer on
any board; link facts on 16 cards (Bismuth Mindrender, Biting-Palm Ninja, Canoptek Wraith,
Hired Giant, Old-Growth Dryads, Party Thrasher, Ral and the Implicit Maze, Redcap
Gutter-Dweller, Rootweaver Druid, Rotisserie Elemental, Ryan Sinclair, Tempting Contract,
Terrapact Intimidator, The Infamous Cruelclaw, Yawgmoth Demon, Ziatora's Envoy); lanes 0;
the scan 28 rows, none not ok; the need pages change in values on 26 Commander and 11
Historic Brawl needs (10 in order), none in its top 10 or top 25 (`topn-commander.txt`,
`topn-brawl.txt`: 0 of 505 and 0 of 344). VERDICT: "TUNER-READ VALUES MOVED (scoring run needed): yours on 1 cards; need pages (Commander board): 0 in order, 26 in values, 0 needs on one side only; need pages (Historic Brawl board): 10 in order, 11 in values, 0 needs on one side only".

CI's checks on fb68b123 (`tools/ci.sh`, `ci-fb68b123.txt`: ruff, format, `uvx ty check src/` clean; mtg-utils 14,626 passed, 952 skipped; every skill's suite passed) and the standing checks (`standing-checks-fb68b123.txt`, with `standing-tree-fb68b123.json`, moved into the folder: a/b PASS 40, c PASS) pass.

G96's commit (6a4f75b8): against fb68b123, numbers none, link facts on Gourmand's Talent
alone, need pages unchanged, "VERDICT: nothing the tuner reads moved (no scoring run
needed)". Its full dump against main's baseline (`verdict-final.txt`) is the same as
fb68b123's but for that card and the two rows' scan (26 rows, none not ok): "VERDICT:
TUNER-READ VALUES MOVED (scoring run needed): yours on 1 cards; need pages (Commander board):
0 in order, 26 in values, 0 needs on one side only; need pages (Historic Brawl board): 10 in
order, 11 in values, 0 needs on one side only"; no row answer differs from main; need pages 0
of 505 / 344 changed in their top 10 or top 25. CI on 6a4f75b8 (`ci-6a4f75b8.txt`: lint,
format, ty clean; mtg-utils 14,629 passed, 952 skipped; every skill's suite passed) and the
standing checks (`standing-checks-6a4f75b8.txt`: a/b PASS 40, c PASS) pass.

### The tables, and what the slice leaves

The tables as the code has them (since G96's commit): DRAW 13 rows (eleven blocked), MANA 2
(one blocked), DEATH 9 (seven blocked), USES 2 (one blocked).

Left (the backlog's "What record fixes, part five left"): Orochi Merge-Keeper's upgrade (G57
across two abilities); Ardent Dustspeaker (G97: released by a measured input of a named kind
of card in your graveyard), Neera (G98, known wrong: released when a spell given up from the
stack is read as a card taken) and Devouring Sugarmaw (G99: released by a measured token
supply), each ruled and held at main's; a pool of exiled cards' constraint (Cosmic Cube, Kiora); Biting-Palm Ninja's exile
link of the card itself (an older misread); a decider who may be the controller on a gain
that is that player's own (Arcane Denial); the per-opponent count (MANA L7b's cards); and
three steps of the slice's process that slipped: the backlog entries closed in the docs
commit, not each fix's; one `build-card-snapshot` run overlapped another agent's dump; fix 8's
mana pin test caught only after its commit.
