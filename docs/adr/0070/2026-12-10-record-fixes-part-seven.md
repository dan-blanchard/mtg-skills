## Amendment, 2026-12-10: record fixes, part seven: a recovered discard, a keyrune's animation, a Goblin given up, and the facts logged known wrong

The rows part six measured and stopped on (DRAW L2d, L2i, DEATH L16e) and the link facts
parts four to six logged known wrong. Each built fix is one commit. Proofs with the proof
kit over every card the bulk holds (35,447 in this bulk's `CardPool.by_name`), outputs in
`~/mtg/tuner-work/cause-graph/impact/record-fixes-7/` (one `noneeds` dump per commit,
`verdict-<sha>-vs-<prev>.txt` against the commit before, main's baseline
`kit/baselines/c0914da8…` (30df13b3) for the first; probes in `probe/`). Card texts are the
repository's own lookups (`kit/card.sh`, `cards/`); rules are `rules-lookup` on the
2026-06-19 rules file (`rules.txt`).

### The rulings used (quoted from the rulings digest, `drafts/rulings-digest.md`)

- ONE-VALUE: "Every condition in every per-card number reads ONE value, 0.70, whoever's
  the condition is" / "The link facts (`own_condition`, `gives_up`, `Branch.own`) stay as
  facts; nothing reads them for a value."
- G54: ""Do X. If you do, Y" with X mandatory is a cost priced by its supply. (...) Giving
  up the card itself is always payable and is no condition".
- G107 (the coordinator's): "Ib Halfheart, Goblin Tactician's trigger reads no condition, by
  the owner's G54 (what it gives up is the trigger's own blocked Goblin): 0.181 opposing
  creatures on Commander, today's reading, not 0.127. Held behind DEATH L16e until the record
  names that Goblin as what is given up."
- G58: "an "unless [you do something else]" of the controller's own is the controller's
  option, declined (CR 118.12a ...)".
- R13: "an "instead" or "otherwise" the arm its condition gives at that condition's (...)
  value and the other arm at the rest of it".
- G95 (the coordinator's): Bounty of the Luxa "reads as the rulings on an "otherwise" and the
  count-once ceiling give it, known wrong".

### Fix 1: card draw reads a recovered discard of a stated count (891d44b5)

The recovery stage reads a parked discard (its `discard` token); card draw read only typed
`Discard` nodes (`draws._takes`). The census (`probe/recdiscard.txt`): 19 cards on the bulk
hold a recovered discard and a card-draw link. A discard is a card taken from the hand (CR
701.9a: "To discard a card, move it from its owner's hand to that player's graveyard") where
the shared clause grammar reads a count the clause states alone
(`clause_grammar.parked_discard_count`: "discard a card", "discard one of them", "discard
two cards"), through `recovery.parked_discard` (the recovered node, not another player's
cards, `recovery.is_theirs`). Not read: a discard under a condition ("discard a card unless
..."), beside an alternative ("discard a card or sacrifice a permanent" — Eumidian
Wastewaker), of no number ("discard the rest" — Breakthrough; "one or more land cards" —
Loamcrafter Faun), another player's (Fall, Khorvath's Fury), or in another ability or a
delayed trigger's body (Heightened Awareness, Indominus Rex, Alpha, Kardum, Patron of Flames).
DRAW L2d's family W4 skips a parked clause card draw now reads; no card leaves the row.

Movers, limited / Brawl / Commander (card draw, read by nothing in the tuner; the uses and
the delivered share the number's own, a loot's discard 1 taken and 1 filtered at 0.25):

| card | text | main | now | hand |
|---|---|---|---|---|
| Soldevi Sage | "Draw three cards, then discard one of them." | 1.3066 / 1.9700 / 1.6227 | 0.9800 / 1.4775 / 1.2170 | main x 2.25 / 3 |
| Casting of Bones | "When enchanted creature dies, draw three cards, then discard one of them." | 2.2961 / 2.3803 / 2.4769 | 1.7221 / 1.7852 / 1.8577 | main x 2.25 / 3 |
| Krovikan Sorcerer | "{T}, Discard a black card: Draw two cards, then discard one of them." | 0.5180 / 0.7429 / 0.6392 | 0.2072 / 0.2971 / 0.2557 | main x 0.5 / 1.25 (its two {T} abilities alternatives) |

Verdict (`verdict-891d44b5-vs-c0914da8….txt`): numbers on those three cards, link facts on
the same three, lanes 0, the table scan clean.

**Handed back, not built: a discard under an "unless".** CR 118.12a: "[Do something]
unless [a player does something else]" means the same thing as "[A player may do something
else]. If [that player doesn't], [do something]." Five cards, read today with no discard
(Commander; a use's cards per reading; the other boards scale alike):

| card | the "unless" | today | discard in full (a loot) | discard at 0.70 | discard at 0.30 |
|---|---|---|---|---|---|
| Oblivious Bookworm (L2d, one use) | "unless a permanent entered the battlefield face down under your control this turn or you turned a permanent face up this turn" | 0.873 | 0.675 (repeating) | 1.283 (repeating) | 2.094 (repeating) |
| Timeline Inquiry | "unless this spell was cast using teamwork" (an optional additional cost) | 2.399 | 1.799 | 1.979 | 2.219 |
| Katara, Seeking Revenge | "unless her additional cost was paid" | 0.839 | 0.210 | 0.399 | 0.650 |
| Waterbending Lesson | "unless you waterbend {2}" (a payment as it resolves) | 2.399 | 1.799 | 1.979 | 2.219 |
| Wonderscape Sage | "unless that land had a nonbasic land type" (the land its own cost returned) | 0.541 | 0.135 | 0.257 | 0.419 |

Readings beside the rulings' words: G58 reads the controller's own "unless" as declined
(the discard in full); the count-once ceiling ("a condition or an unread limit never
raises a number") caps a reading and gives no floor: the floor, the loot with the escape
never met, is the owner's G57 ("A card never reads below what it does with no condition
met"; corrected in fix round 2); ONE-VALUE read on the escape (CR
118.12a's "[may do something else]") puts the discard in the rest arm at 0.30 (R13), as
an "unless" of another player's is built (the instruction at the condition value, 0.70)
puts it at 0.70; an optional additional cost is a kicker, a condition (either/or outcomes'
S8); the land Wonderscape Sage's own cost returns is the controller's own pick
(`reads.met_by_own_pick`). Recommendation: G58's words, the discard in full, for the
controller's own escape (Waterbending Lesson, Katara, Timeline Inquiry) and the game-state
escape (Oblivious Bookworm, a repeating loot 0.675, L2d deleted then); Wonderscape Sage no
discard by its own pick. The coordinator's question; L2d holds Oblivious Bookworm,
Academy Loremaster (its "spells they cast this turn cost {2} more" a tax no ruling
prices) and Elfhame Sanctuary (its skipped draw step, CR 614.10 and 504.1, a card taken no
link fact carries; L2c's too).

### Fix 2: a noncreature's own combat trigger goes off on its animated turns (443d11cc)

"{U}{R}: Until end of turn, this artifact becomes a 2/1 blue and red Elemental artifact
creature. Whenever this artifact deals combat damage to a player, you may draw a card. If
you do, discard a card." (Izzet Keyrune). CR 208.3: "A noncreature permanent has no power
or toughness"; CR 302.6: a creature "can't attack unless it has been under its controller's
control continuously since their most recent turn began". The census of noncreature,
non-Vehicle cards with a trigger on their own combat (`probe/animcombat-main.txt`): twelve
legal cards animate themselves by their own activated ability, Izzet Keyrune, Frostwalk
Bastion and the ten Restless lands (Ebony Fly's animation, an X a die roll gives, is not
read; its trigger has no link); Spacecraft are creatures by a station tier (a
condition, G53), and the rest watch another creature. Of them, only card-draw links exist
(Izzet Keyrune; Restless Vents, Spire, Anchorage); no removal, mana or token link has the
shape (Frostwalk Bastion's tap and the other Restless lands' triggers read nothing).

The trigger now carries its card's own animation (`deaths.animated_by`: the cheapest own
activated ability whose `GenericEffect` lasting until end of turn makes the card itself a
creature, `reads.animates`; its mana and use-rate kind), a use fact the removal and
card-draw links carry; `impact.use_turns` reads it as the animation's measured use rate
each turn (E28's table at its mana) times the trigger's own rate that turn, from the turn
after the card arrives (`deaths._can_be_sick` reaches such a card). DRAW L2i and its family
W9 go. The mana number and `bodies` do not read the fact (nothing on the bulk needs it).

| card | main (L / B / C) | now | hand (C: animations over a game x rate x 0.95 x cards a use) |
|---|---|---|---|
| Izzet Keyrune | 0.1913 / 0.1984 / 0.2064 | 0.0491 / 0.0598 / 0.0725 | 0.9690 x 0.315 x 0.95 x 0.25 |
| Restless Vents ("Whenever this land attacks, you may discard a card. If you do, draw a card.") | 0.2371 / 0.3016 / 0.3507 | 0.0520 / 0.0804 / 0.0976 | 0.9780 x 0.42 x 0.95 x 0.25 |
| Restless Spire ("scry 1") | 0.2837 / 0.3841 / 0.4256 | 0.0620 / 0.0901 / 0.1051 | 1.0538 x 0.42 x 0.95 x 0.25 |
| Restless Anchorage ("create a Map token") | 0.1981 / 0.2682 / 0.2972 | 0.0363 / 0.0561 / 0.0681 | 0.9780 x 0.42 x 0.95 x 0.6983 x 0.25 |

The animations are the number's own profile on the card's own stay (`stays_as`: an
artifact's `other`, a land's `other_land`), from the turn after it arrives; part six's
probe read 0.112 for the Keyrune with no stay and no wait (1.4929 animations). Stated, not
measured: the attack and combat rates are a creature's (E20), so a land its player animates
(mostly to attack) is read attacking no more often than any creature.

Verdict (`verdict-443d11cc-vs-891d44b5.txt`): numbers on those four cards; the new field
`animation` is on every leave, death and card-draw link (15,464 cards differ in the raw
diff), and with it set aside the facts differ on the four cards alone
(`probe/factsdiff.py`); lanes 0; the scan clean (38 rows).

### Fix 3: the record names the trigger's own object given up (2ee83716)

"Whenever another Goblin you control becomes blocked, sacrifice it. If you do, it deals 4
damage to each creature blocking it." (Ib Halfheart, Goblin Tactician; CR 701.21a: "A
player can't sacrifice (...) something that's a permanent they don't control"). Phase types
the "it" as `ParentTarget` naming no earlier object (the shared anaphora walk,
`boosts.named_object`, names none: the trigger's own object). A mandatory sacrifice of the
permanent a trigger's event names, named as the controller's own, is the payment
`event_object` (`terms._event_object`), which `terms.paid_mandatory` prices as it prices the
card itself (G54, G107): no condition. DEATH L16e no longer turns the card; its predicate
skips a wait `paid_mandatory` prices, and the row narrows (3 to 2) to Giant Albatross and
Which of You Burns Brightest? (mana paid as a trigger or a spell resolves, held until a rate
is measured; DEATH L64 keeps Winter's Chill and Boulder Jockey). No number moves: Ib
Halfheart 0.1617 / 0.1729 / 0.1810 opposing creatures as before (0.127 on Commander at the
condition value, out of the limited and Brawl removal rows).

### Fix 4: three facts logged known wrong (fea92ea4)

- (a) `terms.gated_by_its_trigger` writes a hideaway play's gating event as the
  controller's own where the trigger names them as the event's player
  (`reads.triggering_player_side`): Widespread Thieving's "Whenever you cast a
  multicolored spell" `own_condition` False to True; Smuggler's Buggy's and Watcher for
  Tomorrow's stay the game's.
- (b) `reads.acts_on_earlier_result` walks past an earlier clause that itself acts on a back
  reference (it names no object of its own) or that phase parked (no back reference can
  name what it made): Break Out's and Whiskervale Forerunner's "Put the rest on the bottom
  of your library in a random order" (the cards looked at, phase's `TrackedSet`) and
  Forgotten Lore's and Shrouded Lore's "Then put the last chosen card into your hand"
  (which happens whether or not {G} was paid) carry no wait; Party Thrasher, Canoptek
  Wraith and Redcap Gutter-Dweller still carry theirs. One number moved, by the carry's
  own rule (record fixes, part five, fix 5, the coordinator's G92: "it acts on the objects
  that clause made, so it happens only if that clause did"), and was not in the brief's
  list: Intet, the Dreamer ("Whenever Intet deals combat damage to a player, you may pay
  {2}{U}. If you do, exile the top card of your library face down. You may look at that
  card for as long as it remains exiled. You may play that card without paying its mana
  cost ..."), whose play the walk reached past the "look" clause to the exile that waits
  on the payment: mana paid as a trigger resolves reads the one condition value (ONE-VALUE;
  no rate measured for it), card draw 0.1616 / 0.3186 / 0.3141 to 0.1131 / 0.2230 / 0.2199
  (main x 0.70, one use: DRAW L2d). Read by nothing in the tuner; the brief asked for no
  mover here, so the coordinator may hold it (by the text the play does wait on the
  payment).
- (c) Another player's "may" is aligned by the side the instruction's player slot names
  (`terms._Builder._gains_for`, `reads.instruction_player`'s `side`), not by who decides:
  Bane, Lord of Darkness's "target opponent may have you draw a card" False, as Shakedown
  Heavy's; Harbor Guardian's "defending player may draw a card" stays True. Covenant of
  Minds's "Target opponent may choose to put those cards into your hand", a clause phase
  parked, stays True, known wrong.
- (d) Measured and handed back (each moves a number; no ruling settles the text's reading):

| card | text | today (Commander) | the text's reading | what it needs |
|---|---|---|---|---|
| Bounty of the Luxa | "remove all flood counters (...) If no counters were removed this way, put a flood counter on this enchantment and draw a card. Otherwise, add {C}{G}{U}." | cards 0.415, mana 2.903 | the arms alternate: about half each repeating reading, cards about 1.22 (2.445 / 2), mana about 4.84 (2.903 / 0.30 / 2) | an alternation outcome (a condition on a counter the same ability places and removes); G95 keeps today's |
| Candles of Leng | "If it has the same name as a card in your graveyard, put it into your graveyard. Otherwise, draw a card." | 0.236 (the rest arm at 0.30 of 0.788) | in a singleton deck a revealed nonbasic card rarely shares a name, a basic land often: between 0.236 and 0.788 | a measured share of revealed cards that match the graveyard (basics by the deck); ONE-VALUE gives today's |
| Rose Room Treasurer | "create a Treasure token if this is the first or second time this ability has resolved this turn. Otherwise, you may pay {X}. When you do, this creature deals X damage to any target." | mana 0.618; removal theirs 0.575, in every board's removal row | a per-turn cap of two nearly always met: mana about 1.289, the damage arm nearly never (out of the removal rows) | the cap read as a limit (`use_turns`' `cap`), a reading of "the first or second time this turn" no ruling gives; tuner-read (its removal row) |

Recommendation: keep all three as built until the coordinator rules (Rose Room Treasurer
moves a removal row).

Verdicts: fix 3 (`verdict-2ee83716-vs-443d11cc.txt`) no number and no link fact the kit
dumps (the record's payment is not one), the scan clean with L16e at 2; fix 4
(`verdict-fea92ea4-vs-2ee83716.txt`) card draw on Intet, the Dreamer alone, link facts on
Intet and Widespread Thieving, lanes 0, the scan clean.

### The remaining blocked rows (item 5: measured, handed back)

Every row still blocked in the four older tables after this slice, what it waits on, and
whether a record fix could release it. "Ruled" is a hold the rulings make; "measurement" a
supply or rate the board does not have; "record" a gap a record or grammar fix could close.

- DRAW L2a (17 cards, Ravos, Soultender), L2b (4, Endless Horizons), L2c (10, Ratcatcher;
  Elfhame Sanctuary): ruled (G72), released by a measured stock of the named kind in the
  graveyard, the card's own exile pile, the library. No record fix.
- DRAW L2d (4 as the row stands after fix round 2: Oblivious Bookworm, Academy
  Loremaster, Intet, the Dreamer, Shanna, Purifying Blade): for Oblivious Bookworm, a
  number's read: card draw weighing the owner's G57 on a repeating ability's escape (fix
  round 2 holds it at main's reading); for Academy Loremaster, a ruling on its tax; for
  Intet, the Dreamer, its parked "look at that card" (its play's wait is read, G111); for
  Shanna, Purifying Blade, a grammar read of its parked limit on X. Elfhame Sanctuary's
  skipped draw step (a link fact, once ruled) is L2c's. (Corrected in fix round 2: the
  entry before named fix 1's question for Bookworm, and fix round 1 had left the row 3.)
- DRAW L2e and L65 (1: Ardent Dustspeaker): ruled (G97), a measured stock of instant and
  sorcery cards in the graveyard.
- DRAW L2g (2: Cosmic Cube; Kiora, Sovereign of the Deep): record: a constraint on which of
  a pool of exiled cards may be cast (a filter on a pool); no number moves either way.
- DRAW L2j (1: Lynde, Cheerful Tormentor): ruled (G84), a measured stock of the controller's
  Curses.
- DRAW L19b (2: Evercoat Ursine, Dragon-Kami's Egg): record: phase names no
  `ExiledBySource` for these plays (a link to the hideaway pile the record cannot make).
- DRAW L33b (2: Advice from the Fae, Matter Reshaper): record: an outcome kind for a
  parked "Otherwise" whose arms share one `Dig`, and one that is also a decline.
- MANA L27b (1: Orochi Merge-Keeper): the mana number weighing an upgrade granted beside a
  plain ability in another unit (G57 across two abilities): a number's read, not the record.
- DEATH L5 (6: Fire Juggler and the clash cards): ruled (G56 keeps the one condition value
  for a clash); a number reading "won" outcomes would release it.
- DEATH L5b (1: Crooked Scales): ruled (G93), the repeats a {3} buys.
- DEATH L64 (2: Winter's Chill, Boulder Jockey): record (the payer of "its controller may
  pay {1} or {2}" for each chosen attacker) and Boulder Jockey's unparsed {D} (legal
  nowhere).
- DEATH L28c (2: Tahngarth's Rage, Homarid): ruled for Tahngarth's Rage (G68); record: a
  condition the record cannot place (`terms._unplaced_held`).
- DEATH L16e (2: Giant Albatross, Which of You Burns Brightest?): deferred, not waiting on
  a measurement: by the ruling G111 applies to Intet, the Dreamer (costs, part two: mana
  paid on resolution on a trigger or a spell keeps the one condition value until a rate is
  measured), its reading is the one condition value already (Giant Albatross 0.132 to
  about 0.092 opposing creatures on Commander): a removal-number move the tuner reads,
  left to a slice with a scoring run. (Corrected in fix round 2.)
- DEATH L17c (1: Devouring Sugarmaw): ruled (G99), a measured supply of creature tokens.
- USES L60 (7, all legal nowhere): record: costs outside the game's actions; no legal card.
- USES L60b (1: Soul Diviner): grammar: a list of card types; no number moves.

So the record step is nearly done for the four older tables: three rows (L2g, L19b, L33b)
and parts of L2d, L64 and L28c wait on a record or grammar fix; the rest wait on a
ruling or a measured supply or rate.

### The simplify pass

One reviewer over the slice's source diff, quality only (eeb1986a, no value moving):
`deaths._self_animations` memoized on the tree (`reads.memo_on`), its duration test on the
effect; `deaths.animated_by` returns first where the card animates itself not at all;
`terms._align`'s docstring names `_gains_for`; `terms._event_object` reads the watched
filter's controller with its unit. Skipped: folding `_gains_for` into `_who` with a flag
(two readings kept apart by name).

### The proof

The full dump of eeb1986a against main's baseline
(`verdict-eeb1986a-full-vs-c0914da8….txt`): numbers moved on 8 cards, all card draw (Soldevi
Sage, Casting of Bones, Krovikan Sorcerer; Izzet Keyrune, Restless Vents, Spire,
Anchorage; Intet, the Dreamer); link facts differ on 15,464 cards in the raw diff, all by
the new `animation` field on every leave, death and card-draw link, and with it set aside
on 9 cards (the eight and Widespread Thieving's `own_condition`; `probe/factsdiff.py`);
lanes 0; the table scan 38 rows, none not ok; the need pages unchanged in their top 10 and
top 25 on both boards (`topn-commander.txt`: 0 of 503; `topn-brawl.txt`: 0 of 342); no
removal or wipe row answer differs. VERDICT: "nothing the tuner reads moved (no scoring
run needed)".

The standing checks on eeb1986a (`standing-checks-eeb1986a.txt`,
`standing-tree-eeb1986a.json`, moved into the folder): a/b PASS 40, c PASS. CI's checks
(`tools/ci.sh`) on the docs commit: `ci-<sha>.txt`.

### The tables

As the code has them: DRAW 12 rows (ten blocked), MANA 2 (one blocked), DEATH 8 (six
blocked), USES 3 (two blocked), BODY 13 (twelve blocked).

### Fix round 1: a discard "unless ..." in card draw (1c8e10e9; the coordinator's G110)

The ruling, quoted from the digest: "G110 (the coordinator's, under the owner's delegation;
card draw only, a number nothing in the tuner reads; from record fixes, part seven). A
discard "unless ..." in card draw is a discard the escape's condition removes at the one
condition value." It reads ONE-VALUE's "an additional cost" (Timeline Inquiry's teamwork,
Katara, Seeking Revenge's waterbend additional cost), costs, part two's "mana paid on
resolution on a trigger, a spell or a static" (Waterbending Lesson's "unless you waterbend
{2}") and a state of the turn (Oblivious Bookworm) as conditions, so "the discard happens
in the rest of the value (0.30)"; "The link carries the word "a condition", so a REPEATING
one (Oblivious Bookworm) is under the count-once ceiling"; Wonderscape Sage's "unless that
land had a nonbasic land type" "checks the controller's own pick of what the cost returns:
no discard is read".

CR 118.12a (`rules.txt`): "Some spells, activated abilities, and triggered abilities read,
"[Do something] unless [a player does something else]." This means the same thing as "[A
player may do something else]. If [that player doesn't], [do something].""

What is built, by structure:

- The shared clause grammar reads a clause phase parks as `Unsupported unless clause`
  ("discard a card unless this spell was cast using teamwork (unless: …)") as a discard of
  a stated count with what its escape is (`clause_grammar.unless_discard`):
  `additional_cost` ("this spell was cast using teamwork", "her additional cost was paid"),
  `paid` ("you waterbend {2}"), `this_turn` (each "or" part ends on "this turn"),
  `that_object` ("that land had …"), or none of these.
- The shared walk (`reads.exclusive_arms`, through `reads.parked_unless_discard`, read on
  the node's name) puts a discard whose escape is one of the three conditions
  (`reads.UNLESS_CONDITIONS`) in the `rest` arm of an "otherwise" whose `taken` arm holds no
  instruction, so the record holds the outcome (`terms.Outcome`, `legacy.branches`; `own`
  for the two payments, not for the state of the turn).
- Card draw has no way to carry a take with a chance on one link: a take is a fact of the
  gaining link, and the outcome weighing reads a link's arm. So the gain is read once in
  each arm (`draws._in_each_arm`, from the hand facts `_takes` files under `_Hand.escaped`
  where the take sits in an arm of a group the gain is outside of, `draws._escaped_arm`):
  in the `taken` arm as it is, in the `rest` arm with the discard. The number is unchanged:
  `draw_impact.delivered_share` reads the `taken` arm at the one condition value and
  `outcomes.combine` the `rest` at the rest of it. Both links carry "a condition".
- An escape that checks an object one of the ability's own costs gives up, of a type that
  cost names and of the controller's choosing, is met (`recovery.escaped_discard`): no
  discard, Wonderscape Sage as before. Any other escape is not read (DRAW L2d's W4 holds it;
  none on the bulk has a card-draw link: `probe/f1r1-unless.txt`, every parked unless clause).
- DRAW L2d's W4 skips a discard `recovery.escaped_discard` reads: L2d narrows from 4 to 3
  (Academy Loremaster's parked tax, Intet, the Dreamer's parked "look at that card",
  Shanna, Purifying Blade's parked limit on X; Elfhame Sanctuary is L2c's).

Movers, limited / Brawl / Commander (card draw only; a use's worth 1 - 0.30 x (1 - 0.25) =
0.775 for one card, 2.775 for three; the uses and the delivered share the number's own):

| card | main | now | hand |
|---|---|---|---|
| Timeline Inquiry | 2.1034 / 2.1851 / 2.3986 | 1.9457 / 2.0212 / 2.2187 | main x 2.775 / 3 |
| Waterbending Lesson | 2.1034 / 2.1851 / 2.3986 | 1.9457 / 2.0212 / 2.2187 | main x 2.775 / 3 |
| Katara, Seeking Revenge | 0.7491 / 0.8011 / 0.8390 | 0.5806 / 0.6209 / 0.6502 | main x 0.775 |
| Oblivious Bookworm | 0.8277 / 0.8582 / 0.8730 | 0.6415 / 0.6651 / 0.6766 | main x 0.775 (one use) |

Oblivious Bookworm's two readings under the count-once ceiling (`probe/f1r1_ceiling.py`):
one use (main's 0.8730 uses on Commander, x 0.775) 0.677; the repeating reading at the
condition value, the arm the escape gives 1.8915 plus 0.30 x the rest arm's 0.4729, 2.033
(1.8915 uses). One use has fewer uses on every board (0.8277 / 0.8582 / 0.8730 against
1.8426 / 2.1553 / 1.8915), so one use is taken: 0.677, where the builder's table read the
bare repeating 2.094. The other figures equal the builder's probe (2.219, 0.650; Wonderscape
Sage 0.541 unchanged).

Not built (the backlog): a TYPED discard "unless" the controller pays (Tragic Lesson, Read
the Runes, Urza's Tome, Rush of Inspiration // Crackling Falls; Compulsive Research's target
player) is a decider in the record and its discard is read in full, and a typed take in an
"otherwise" arm the gain is outside of is read in full too: whether G110's reason reaches
them is unmeasured.

Proof: the full dump of 1c8e10e9 against main's baseline
(`verdict-fix1-1c8e10e9-vs-c0914da8.txt`, dump `fix1-1c8e10e9/`): numbers moved on 12
cards, all card draw (the slice's eight and the four above); link facts against eeb1986a
differ on those four alone (`probe/f1r1-facts-vs-eeb1986a.txt`: their card-draw links, two
for one); lanes 0; need pages unchanged on both boards; the table scan 38 rows, none not
ok, L2d 3. VERDICT: "nothing the tuner reads moved (no scoring run needed)".

The tables as the code has them: DRAW 12 rows (ten blocked), MANA 2 (one blocked), DEATH 8
(six blocked), USES 3 (two blocked), BODY 13 (twelve blocked).

### Fix round 2: what the review found (99d86c0c, e91e8a5f, 1adcdbe8; G110 as revised, G57, G58, G92)

The review of fix round 1 (`drafts/review-record-fixes-7.md`) found two places where G110's
first text did not follow the owner's words, and fix 4(b)'s walk dropping waits the text
gives. The rulings, quoted from the digest: G110 REVISED (1): "An "unless YOU [do or pay
something]" on the controller's own discard (Waterbending Lesson's "unless you waterbend
{2}") is the owner's G58 shape word for word (...) So the discard is read IN FULL"; (2): "A
repeating link is NOT put under the ceiling on both arms: the owner's G57: "the plain part
in full, the ceiling on what the upgrade adds. A card never reads below what it does with
no condition met"". G58: "an "unless [you do something else]" of the controller's own is
the controller's option, declined (CR 118.12a ...)". G92: an instruction acting on what a
paid-for instruction chose "happens only if that was paid". CR 701.67a (`rules-lookup`):
""Waterbend [cost]" means "Pay [cost]. ...""

- **Item 1 (99d86c0c).** An escape that is the controller's own payment as the ability
  resolves (`reads.UNLESS_DECLINED`, the grammar's `paid`) is no exclusive outcome; card
  draw reads its discard in full, as a parked discard of a stated count
  (`recovery.escaped_discard`'s `declined`). An additional cost paid and a state of this turn
  stay conditions (`reads.UNLESS_CONDITIONS`). The scan of every card the read gives two arms
  (the full dump's card-draw link counts, `fix2/factdiff-noanim.txt`): Timeline Inquiry and
  Katara, Seeking Revenge only, both an additional cost paid, unchanged; every parked
  "unless" clause on the bulk is listed in `probe/f1r1-unless.txt` (five discards of the
  controller's own, none other with a card-draw link).
- **Item 2 (e91e8a5f): Oblivious Bookworm held.** The shared upgrade path
  (`impact.upgrade_worths`) is typed for the removal, mana and token links and weighs an
  "instead", not an "otherwise"; card draw never calls it (either/or outcomes' S8: "Not
  built: G57 on card draw's repeating "instead""). So it does not give G57's reading here
  without a new mechanism, and the card is held: card draw does not read a discard whose
  escape is a condition in an ability that repeats (`legacy.drawn_escaped_discard`, read by
  `draws._takes` and by DRAW L2d's W4 alike), L2d holds the trigger to one use, main's
  reading, and L2d is back to four cards. The review's flaw (the rest-arm twin read at the
  condition value and then weighed at the rest in its repeating reading) is unreachable: the
  twins are built only on a one-shot, where the word "a condition" reaches no count-once
  ceiling. The record keeps the discard's "otherwise" outcome (a fact no number reads).
- **Item 3 (1adcdbe8).** `reads.earlier_clause` walks past a clause that makes nothing: an
  instruction that only moves what a back reference of its own names (Break Out's and
  Whiskervale Forerunner's "put it into your hand") and a parked "repeat this process"
  (`clause_grammar.repeats_the_process`: Forgotten Lore's and Shrouded Lore's last chosen
  card is chosen whether or not the process repeats); not past "copy it" (Jacob Frye,
  Blue Mage's Cane) nor any other parked clause. The record
  (`terms._Builder._carry_result_waits`) walks on past a parked clause that holds no wait of
  its own, which carries none: Intet, the Dreamer's "look at that card" (G111's 0.220 kept),
  Richlau, Headmaster's "it perpetually gets +2/+2", Rock Star's "Ask a person outside the
  game to choose which of them ...". The six cards the review named read main's wait again
  (Jacob Frye, Blue Mage's Cane, Suppression Ray, Hollow Specter pinned by test; The
  Mysterious Sphere and The Highland Runner, legal nowhere by `kit/card.sh`, by the diff),
  and Timmerian Fiends.

Movers against main 84d536c4 (card draw only, limited / Brawl / Commander; the whole slice):

| card | main | now | hand |
|---|---|---|---|
| Waterbending Lesson (item 1) | 2.1034 / 2.1851 / 2.3986 | 1.5776 / 1.6388 / 1.7989 | main x 2.25 / 3: three cards less a loot's discard (1 taken, 0.25 back filtered) |
| Oblivious Bookworm (item 2) | 0.8277 / 0.8582 / 0.8730 | the same | main's: held by L2d; fix round 1 had 0.6415 / 0.6651 / 0.6766, below the loot 0.6581 / 0.7698 / 0.6756 |
| Timeline Inquiry | 2.1034 / 2.1851 / 2.3986 | 1.9457 / 2.0212 / 2.2187 | main x 2.775 / 3 (fix round 1, unchanged) |
| Katara, Seeking Revenge | 0.7491 / 0.8011 / 0.8390 | 0.5806 / 0.6209 / 0.6502 | main x 0.775 (fix round 1, unchanged) |
| Soldevi Sage, Casting of Bones, Krovikan Sorcerer, Izzet Keyrune, the three Restless lands, Intet, the Dreamer | as fixes 1, 2 and 4 above | unchanged by this round | |

The terms record over the whole bulk (`fix2/terms_all.py`, `terms_diff.py`, run through
`terms-1/run.sh` on main 84d536c4 and on 1adcdbe8: `fix2/terms-diff-wt3.txt`) differs from
main on 16 cards, each a fix of this slice: Bane, Lord of Darkness, Combustible Gearhulk,
Palantír of Orthanc and Tell Me What You See (`aligned` True to False, fix 4(c), as Bane);
Ib Halfheart, Goblin Tactician (fix 3's `event_object`); Break Out, Whiskervale Forerunner,
Forgotten Lore and Shrouded Lore (no carried wait, fix 4(b)); Intet, the Dreamer, Richlau,
Headmaster, Rock Star and Tempest Efreet (a carried wait the text gives: Tempest Efreet,
legal nowhere, "If that player doesn't, they reveal a card at random from their hand (...)
Put the revealed card into your hand"); Timeline Inquiry, Katara, Seeking Revenge and
Oblivious Bookworm (the discard's "otherwise" outcome, fix round 1). The six and Timmerian
Fiends read main's record; Waterbending Lesson's outcome is gone with item 1. (The 16 are
the review's 19, counted with a scan that held no outcome, less its six regressions and
Timmerian Fiends, plus Tempest Efreet, new in this round, and the three outcome cards:
19 - 7 + 1 + 3.)

Proof: the full dump of 1adcdbe8 against main's baseline (`verdict-1adcdbe8-vs-84d536c4.txt`,
dump `fix2-1adcdbe8/`): numbers moved on 11 cards, all card draw (the table above, Bookworm
no longer among them); link facts, with the `animation` field set aside, on 12 cards
(`fix2/factdiff-noanim.txt`: the eleven number movers and Widespread Thieving's `own_condition`;
two links for one on Timeline Inquiry and Katara alone); lanes 0; need pages unchanged on
both boards; the table scan 38 rows, none not ok. VERDICT: "nothing the tuner reads moved
(no scoring run needed)". The standing checks on 1adcdbe8 (`fix2/standing-checks-1adcdbe8.txt`):
a/b PASS 40, c PASS. CI's checks: `fix2/ci-1adcdbe8.txt`.

Text corrected in this round: fix 1's "the count-once ceiling also gives the loot as the
floor" (it gives no floor; G57 does), item 5's L2d and L16e entries.

The tables as the code has them: DRAW 12 rows (ten blocked), MANA 2 (one blocked), DEATH 8
(six blocked), USES 3 (two blocked), BODY 13 (twelve blocked).

### What the verification left (2026-12-11)

The independent verification of fix rounds 1 and 2
(`~/mtg/tuner-work/cause-graph/drafts/verify-record-fixes-7.md`) found the review's two
"must change" items gone (Oblivious Bookworm reads main's 0.8277 / 0.8582 / 0.8730, above
its no-condition floor, and `legacy.drawn_escaped_discard` holds it alone of the five
escaped discards on the bulk; the whole-bulk record diff, rerun, is byte-identical to the
fixer's: 16 cards, the six waits back), G110 as revised built as written (Waterbending
Lesson main x 2.25 / 3 = 1.7989 on Commander, no arm and no condition word; Timeline Inquiry
2.2187 and Katara, Seeking Revenge 0.6502 the only two-arm links; the typed twins in full),
cards gained moving on exactly eleven cards with nothing else, and each of three mutations
failing its named tests. Two corrections to the text, made above. One left as it is: DEATH
L16e's `blocked_by` string in `links/legacy.py` still opens "a rate for mana paid ..." and
ends "not a wrong answer", where item 5 above says it plainly (the reading is already the
one condition value by the ruling G111 applies to Intet; the move is a removal-number
change deferred to a slice with a scoring run): the string is reworded when that slice
touches the row (the backlog). The same code was rebased onto the token count's slice 5
(main 11708156) and dumped again by the coordinator: cards gained on the same eleven cards,
nothing the tuner reads, CI green.
