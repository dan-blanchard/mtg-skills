## Amendment, 2026-12-12: the blocked rows of the token table: the record fixes that release them

The token table `legacy.BODY` held 13 rows, twelve of them blocked by a gap in the record or a
hold a ruling keeps. This slice closes the gaps a record fix can close, one commit each, and
deletes the rows that then turn nothing. The design (`drafts/design-token-value.md`, Q6) found
that each blocked row's ruled reading equals what the row reads today, so a fix should move no
token count; every number that moved in any family is named and worked below. Outputs in
`~/mtg/tuner-work/cause-graph/impact/body-rows/` (one `noneeds` dump per commit and its
verdict against the commit before, `verdict-<sha>-vs-<prev>.txt`; main's baseline
`kit/baselines/af0bd8ea…`, d3beb80d, 35,447 cards; probes in `probe/`). Card texts are
`kit/card.sh`'s (`cards.txt`, `cards-movers.txt`); rules are `rules-lookup` on the 2026-06-19
rules file (`rules.txt`). Every number is Commander's unless a board is named.

### The rulings used (quoted from the rulings digest)

- WHERE-PUT: "A condition gates what its sentence says it gates (...) a condition gates the
  clause it opens and what that clause goes on to do in the same sentence, and no more."
- G54: ""Do X. If you do, Y" with X mandatory is a cost priced by its supply. (...) Giving up
  the card itself is always payable and is no condition".
- G62: "An "if you do" after the controller's own free "you may" is a free choice read at its
  best, no condition".
- FREE-DECLINE: "An "if you don't" after the controller's own free option is no condition".
- G105 (the coordinator's): "Hofri Ghostforge's token reads no condition: 1.141 on Commander,
  main's reading (...) what it gives up is the creature card that just died, a card in your
  graveyard (...) this one is there whenever the trigger resolves."
- G100 as revised: "a check of the controller's OWN card or permanent they choose, or of a
  card in a graveyard to exile, therefore reads NO CONDITION and nothing else".
- The owner's token decisions of 2026-12-08 to 12-11: no one-use cap; no count-once reason
  beyond "a condition"; unmeasured activation costs keep today's reading.

The rules (`rules-lookup`): CR 118.12a, ""[Do something] unless [a player does something
else]" means the same thing as "[A player may do something else]. If [that player doesn't],
[do something]""; CR 118.12, "The action [do something] is a cost, paid when the spell or
ability resolves"; CR 601.2c, "If the spell has a variable number of targets, the player
announces how many targets they will choose"; CR 603.3d (a trigger's targets as for a spell,
601.2c-d); CR 700.4, "The term dies means "is put into a graveyard from the battlefield""; CR
701.28a, a convert "follows rules 701.27a-f"; CR 508.1a, "The active player chooses which
creatures that they control, if any, will attack".

### Fix 1, L1t: a first-clause "unless" gates its own sentence (e005e32f)

"Counter target spell unless its controller pays {1}. You create a 1/1 colorless Eldrazi
Scion creature token." (Abstruse Interference; its ruling: "You get the Eldrazi Scion even if
the controller of the spell pays {1}"). The record carried a spell's or an activated ability's
first-clause "unless" to every instruction of the ability; it now carries it only where the
gating chain (`reads.gating_wrappers`) reaches the root with no new sentence between. L1t
deleted. The lanes' read (`reads.effect_decided_by_another`) still carries it to every
instruction (two readings of one text: the backlog).

Movers, card draw only (a number the tuner does not read), each the one condition value
lifted (x 1/0.70), the draw or scry now happening whatever the other player pays: Condescend
0.280 to 0.400 ("Scry 2": two filtered cards at the stated quarter, the delivered share 0.95,
the cast share, the number's own), Disrupt 0.572 to 0.817 ("Draw a card": 1 x 0.95 x the cast
share 0.8605), Runeboggle, Force Void and Spell Contortion 0.570 to 0.814, Broken Ambitions
0.140 to 0.200, Stymied Hopes; facts only on Sage's Dousing (its own Wizard condition stays)
and Tibalt, Wicked Tormentor. The token counts of Abstruse Interference and Flip the Switch
stay 0.857 (0.600 at the value).

### Fix 2, L1u: a made token's own "unless" (a5dae529)

"When this creature enters, create a 1/1 blue Wizard creature token with "{1}, Sacrifice this
token: Counter target noncreature spell unless its controller pays {1}."" (Mage's Attendant):
phase drops the token's ability and writes its "unless" on the enters trigger, paid by
`TriggeringSpellController`. A `misparsed_shapes` row removes that `unless_pay` from a trigger
whose `execute` chain counters nothing, with its retirement canary
(`test_token_trigger_unless_canary`). Census (`probe/census-unless.txt`): nine triggers name
that payer; eight counter the spell or ability they watch (Frost Titan, Strict Proctor,
Complicate, Silumgar Spell-Eater, Amulet of Safekeeping, Diffusion Sliver, Unsettled Mariner,
Valkmira, Protector's Shield) and are left alone. L1u deleted. Nothing moved (no number, no
link fact, no lane): the token count stays 0.901.

### Fix 3, L1v: a mandatory give-up of the card itself is named (0abf0495)

Liliana, Heretical Healer's "exile Liliana, Heretical Healer, then return her to the
battlefield transformed (...) If you do"; Soundwave, Superior Captain's "convert Soundwave. If
you do"; Riders of the Mark's "return it to its owner's hand. If you do". The record named
nothing given up (the "if you do" asks about the return, which holds no payment; a convert
and an "it" placed nowhere hold none). `terms._Builder._gives_up_itself` names the card itself
(`After.what` `the_card`) where a mandatory instruction with no payment acts on the card
(`SelfRef`, or an "it" the anaphora walk places nowhere on an ability watching no other
object) and moves it off the battlefield, turns it over, or returns it where an earlier
clause of its sentence gave it up; `paid_mandatory` reads G54. L1v deleted. Token counts
stay: Liliana 1.287, Soundwave 1.289, Riders of the Mark 1.491 (its intervening "if this
creature attacked this turn" still the value).

Movers in other families, each x 1/0.70, by G54's words: Cartographer's Hawk's mana 3.761 to
5.373 ("return it to its owner's hand. If you do, you may search your library for a Plains
card": the card itself returned; mana, not read by the tuner), The Spot, Living Portal's card
draw 0.344 to 0.492 ("put him on the bottom of his owner's library. If you do, return the
exiled cards": the card itself from the graveyard, as G81 reads the card given up from a
graveyard).

### Fix 4, L1x: an "if you do" after up to N targets waits on a free option (3e6aa8ba, 982c073d)

Uchuulon's "exile up to one target creature card from an opponent's graveyard. If you do".
Phase does NOT drop the "up to" (the row's `blocked_by` said so): it types it as the wrapper's
`multi_target` from 0, which the record leaves out as a term, so the wait read as on a
mandatory instruction. No `misparsed_shapes` row is right for it. `terms._Builder.
_mandatory_referent` reads the wait as the controller's own free option where the instruction
chooses up to N targets (`reads.effect_targets_optional`, `reads.effect_targets`) and no
other player chooses them (CR 601.2c, 603.3d); G62 reads no condition. L1x deleted; Uchuulon
stays 2.578 (1.805 at the condition value).

The first build (3e6aa8ba) asked no `effect_targets` and reached "Tap any number of untapped
creatures you control. When you do" (Teferi Akosa of Zhalfir's -3; Yotia Declares War's
chapter II), which costs, part one, left read as mandatory (G47, no condition): their removal
numbers fell by the value (Yotia 0.737 to 0.516 theirs, 0.643 to 0.450 yours), numbers the
tuner reads with no ruling for it. The fix round (982c073d) asks for a target, and both read
main's numbers again (pinned in `test_any_number_untargeted_stays_mandatory`). Facts only:
Gilded Drake's "up to one target creature (...) If you don't or can't make an exchange"
(no number moves).

The question for the coordinator (both numbers): with "up to" read, G62 gives Uchuulon no
condition every end step, 2.578, the owner's token decisions (no count-once reason beyond a
condition) keeping it repeating; G84's and G72's reason (a supply no input measures, a
creature card in an opponent's graveyard) and the coordinator's G104 ("Uchuulon (...) counts
once in full (0.883) by G84") give 0.883. G104's "one use" was replaced for the token count
by the owner's later decisions, so the build keeps 2.578; that the G104 sentence on Uchuulon
is retired with it is the coordinator's to confirm.

### Fix 5, L1y, L1my, L1aa: an "if you don't" after an option under its own condition (ad0354c1)

Fishing Gear's "If it's a permanent card, you may put it onto the battlefield under your
control. If you don't, create a 1/1 blue Fish creature token." and Rulik Mons, Warren Chief's
the same shape: where the option's condition fails it cannot be taken and the arm happens, so
the decline is free. The view `terms.free_conditional_option` reads an "if you don't" after the
controller's own option under a condition of its own that gives nothing up as it is done as
a free decline (FREE-DECLINE), in `after_is_condition`. The condition of an ability's first
clause no longer reaches its own option's "if you don't" arm (WHERE-PUT: Springheart
Nantuko's Insect). L1my and L1aa deleted. Token counts stay: Fishing Gear 0.736 (its carrier
word), Rulik Mons 0.712.

L1y narrows to Springheart Nantuko (1 card, blocked): its option is a payment ("you may pay
{1}{G} if this permanent is attached to a creature you control"), and the record's view reads
an "if you don't" after a payment as a condition, as it reads one after a payment under no
condition. The question for the coordinator: the Insect reads 1.197 on Commander with the
decline free (today's, the row's), 0.838 at the condition value (limited 1.243 / 0.870,
Brawl 1.458 / 1.021). Recommended: free (FREE-DECLINE's reason: declining a payment gives
nothing up), which would also reach the unconditional "you may pay. If you don't" decline the
view reads as a condition today, a change to measure on its own.

Movers in card draw (FREE-DECLINE, the decline's arm now no condition; under the count-once
ceiling each reads the smaller of once and its repeating reading): N'Yami-Class Mother Ship
0.522 to 0.595 (Brawl 0.460 to 0.477; limited unchanged, once already the smaller), Parcelbeast
(Brawl 0.412 to 0.443), The Seventh Doctor 0.270 to 0.303 ("If you don't cast a spell this
way, investigate"); facts only on Risen Reef, Skyclave Aerialist and Whiskervale Forerunner.

### Fix 6, L1eg: the card that died is the trigger's own object (a821dcd0)

Hofri Ghostforge's "Whenever another nontoken creature you control dies, exile it. If you do,
create a token that's a copy of that creature". `terms._event_object` now names a mandatory
move of the card a dies trigger (watching another creature of the controller's) put into the
graveyard, to a zone other than the battlefield or the graveyard, as `event_object` (G105;
CR 700.4), which `paid_mandatory` prices as it prices the trigger's own sacrificed object
(record fixes, part seven). L1eg deleted, with the mandatory-shape helpers no row reads. Hofri
stays 1.141 (0.602 at the value). Nothing moved (no number, no link fact).

### Held, not built

- L1z with L1lz (the controller's own pick, G100 as revised). Built as a trial (the shared
  read `met_by_own_object_pick`, the record settling such a check `always` and an "instead"
  under it held; `probe/l1z-trial.diff`, dumped with the rows kept): the eight cards' token
  counts stay (Krothuss, Lord of the Deep 1.529 with the "instead" held, 1.758 without), but
  the record is family-neutral and other numbers move (`verdict-a18c806f…-vs-ad0354c1.txt`;
  its table scan finds L1z and L1lz turning nothing, recount 0): Krothuss's own-side
  removal 0.112 to 0.146 (a number the tuner reads, no ruling gives it), Klothys, God of
  Destiny's mana 0.487 to 2.983 ("exile target card from a graveyard. If it was a land card,
  add {R} or {G}", every first main phase), Misfortune Teller's mana 0.992 to 1.417 (a
  Treasure every use; G84's reason gives once), and card draw on Boomerang Basics and
  Geistwave 0.572 / 0.577 to 0.817 / 0.824 ("If you controlled that permanent, draw a
  card"). Reverted; the rows stay. The question: does G100's "no condition" reach the other
  numbers, and with what count-once word for a repeating one (G84)?
- L1cn (Currency Converter, G103): released when the record reads two complementary "if"s
  as one condition each. L1pn (Mirror March, Flock of Rabid Sheep, G102): released when the
  record reads the share of flips until a loss or of X flips. Not built (ruled holds).
- L48 (the one unblocked row) stays: the owner's G48, "until the event's rate reads it".

### The simplify pass (2e599053)

One reviewer over the slice's source diff, quality only, no value moving: L1y's predicate is
one function (the helpers that served deleted rows go); `_event_object` shares its tail with
the move case, and `_gives_up_itself` its bare-"it" and watched-object tests (`_bare_it`,
`_watches_another`); the carried "unless" tests the root's own before walking the chain.
Skipped: the BODY condition kinds no row reads and a per-read memo of the own-pick checks
(both older than the slice), the shared dies-event read (it would admit more triggers), and
the lanes' carried "unless" (backlog).

### The proof

Per commit (`verdict-<sha>-vs-<prev>.txt`, every one: lanes 0 changed, link facts loose or
errored 0, the table scan's rows all ok): e005e32f, card draw on 7 cards, link facts 9;
a5dae529, nothing; 0abf0495, card draw 1 and mana 1 (The Spot, Living Portal; Cartographer's
Hawk); 3e6aa8ba, removal on Teferi Akosa of Zhalfir and Yotia Declares War (undone by
982c073d, above); ad0354c1, card draw on 3 cards, body facts on 3; a821dcd0, nothing.

The full dump of 982c073d against main's baseline (`verdict-982c073d-full-vs-af0bd8ea….txt`):
numbers moved on 12 cards, card draw on 11 (the seven counterspells of fix 1, The Spot,
N'Yami-Class Mother Ship, Parcelbeast, The Seventh Doctor) and mana on 1 (Cartographer's
Hawk), each named above; no token count, no removal number on either side, no removal or
wipe row answer; link facts on 24 cards (draw 20, body 3: Fishing Gear, Rulik Mons and
Springheart Nantuko's outcomes, no number; mana 1); lanes 0; the table scan 31 rows, none
not ok; the need pages unchanged (Commander 503 needs, Historic Brawl 342: 0 pages changed in
order, 0 per-card values; top 10 and top 25 0 of 503 and 0 of 342, `topn-commander.txt`,
`topn-brawl.txt`). VERDICT: "nothing the tuner reads moved (no scoring run needed)". 74d8697d
changes a test only.

The standing checks on 982c073d (`standing-checks-982c073d.txt`, `standing-tree-982c073d.json`,
moved into the folder): PASS. CI's checks (`tools/ci.sh`) on 982c073d stopped on
`test_the_alignment_fact` (Condescend's scry, fixed by 74d8697d); the mtg-utils suite on
74d8697d under an empty HOME and cache: 14,943 passed; CI on the docs commit: `ci-<sha>.txt`.

### The tables

As the code has them: DRAW 12 rows (ten blocked), MANA 2 (one blocked), DEATH 8 (six
blocked), USES 3 (two blocked), BODY 6 (five blocked: L1z, L1lz, L1y, L1cn, L1pn; L48
unblocked).

### What the review left (2026-12-12)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-body-rows.md`) compared the
two dumps itself (32 cells on 12 cards, all card draw or mana; no token count, no removal
number on either side and no row answer; lanes unchanged), worked the movers by hand before
reading the builder's (Disrupt 1 x 0.95 x 0.8605 = 0.8175; Condescend 2 x 0.25 x 0.95 x
0.8417 = 0.3998; The Spot, Living Portal 0.4917; Cartographer's Hawk 5.373: both give up
the card itself with no "may", and all eight cards that read reaches are mandatory by
text), found the L1x fix round and the L1z trial reverting exactly, and each of seven
mutations failing a named test. CORRECTIONS to the text above, none changing a number:

- THE RECORD differs from main on 53 cards, 33 of them not named above: by fix, sixteen more
  cards for L1t; Bob, Cyclonus and Etrata for L1v; Blue Mage's Cane, Jacob Frye, Legion
  Reconsecrator, Thief of Existence, Jalira's Show, Dimension X Pizzasaur, Nyla, Puppet
  Raiser and Roll-Roll-Roll-Roll for L1x; Shiko and Narset, The Creation of Avacyn and
  Trade Route Envoy for the first clause's condition; Kinzu of the Bleak Coven and
  Timothar, Baron of Bats for L1eg (the review's `mine/` folder holds the full list).
  Gilded Drake's record equals main's on the final build (it changed on the first L1x
  commit only).
- KNOWN WRONG, facts no number reads (the backlog): Dimension X Pizzasaur's single mandatory
  target reads as the controller's free option (phase marks the counters' wrapper
  `optional_targeting`; both readings give no condition); Kinzu and Timothar hold an
  `event_object` payment though their exile is optional ("you may pay ... and exile it":
  `_moves_the_card_that_died` misses the carried "may").
- FREE-DECLINE REACHES CARD DRAW ONLY PARTLY: "the decline's arm now no condition" is wrong
  for card draw: `reads.free_decline` / `Branch.held` do not see an option under its own
  condition, so the decline arm still takes the condition value through its "if you don't"
  branch; the three movers rose only because their count-once word went. Carried through,
  N'Yami-Class Mother Ship would read 0.850, not 0.595. On limited its repeating reading
  was already the smaller (0.304 against 0.366). The Seventh Doctor also moves on Brawl,
  0.265 to 0.322.
- "The lanes' read" above is the SHARED read `effect_decided_by_another`: no lane calls it
  (its callers are `reads.choice_before`, feeding the `own_condition` fact no number reads,
  and `terms._departs`); it still disagrees with the record on 27 cards.
- CARTOGRAPHER'S HAWK reads 5.373 by G54; its "a player who controls more lands than you"
  is a qualifier written as a target filter that no number reads now (with the event
  qualifier's condition value it would read 3.761): the backlog.
- A TEST GAP: no test reaches the convert branch of `_gives_up_itself`, so Soundwave, Sonic
  Spy's token count (1.289, tuner-read) is pinned by nothing: the backlog.
- THE COORDINATOR'S G115 follows the owner's token decisions (Uchuulon 2.578). Held, both
  numbers kept: Springheart Nantuko (1.197 read as a free decline, the reviewer's
  recommendation; 0.838 by the record); G100 for the other three numbers (its words cover
  the token count; carried further it would move Krothuss, Lord of the Deep's own-side
  removal 0.112 to 0.146, a number the tuner reads, and Klothys, God of Destiny's mana
  0.487 to 2.983).

The same code was rebased onto the edict label (main 28653423) and dumped again by the
coordinator before the merge.
