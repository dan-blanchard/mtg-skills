## Amendment, 2026-12-08: the token links read the record

The terms record (`links/terms.py`) says, by the card's text, what each instruction is
subject to. Slices 2 to 4 made the card-draw, mana and removal links read it, every
place a family's older reading departs from the record one named row of `links/legacy.py`.
This slice does the same for the fourth family, the token links (`links/bodies.py`,
`BodyLink`, the number `impact.bodies`), which read no term before it. A pure refactor:
every link fact that existed and every per-card number on every card the bulk holds
(35,454) is unchanged. The next slice makes the token count read the new facts. Outputs
in `~/mtg/tuner-work/cause-graph/impact/terms-5-tokens/`; card texts are `kit/card.sh`
lookups.

### What is derived

`BodyLink` gains seven facts, each derived from the record at the instruction that makes
the token (`terms.site`, on the walk `bodies.body_links` takes: an instruction of one of
the card's own units, a keyword's own trigger among them) through the existing
family-neutral views, read on the controller's share (a body link counts the controller's
tokens; on every body link of the bulk the record reads the same on either share):

| Fact | View |
|---|---|
| `conditional` | `terms.conditional` |
| `own_condition` | `terms.own_condition` |
| `cast_elsewhere` | `terms.cast_elsewhere` |
| `optional` | `terms.optional` |
| `opponent_decides` | `terms.decided` |
| `sacrifices` (the creatures given up as it resolves) | `terms.creatures_given` |
| `branch` | `legacy.branches` (`terms.outcomes`) |

`legacy.body_facts` applies the table `legacy.BODY` on a `legacy.BodyRead`, as
`death_facts` applies `DEATH`. No view was added to `terms.py`; the record is unchanged
(every record of every card hashed the same on both trees, `recordsame.txt`). A body
link with no record raises `LookupError` (the owner's ruling G50); none on the bulk. The
body links are a reader of the record now: `bodies` imports `terms` and `legacy`, and the
numbers reach them only through `deaths`, `draws`, `mana` and `bodies`.

### The table

The token count reads no term, so every row turns its shape back to none (the census's
L1, one letter a shape). Rows rewrite what the derivation reads, so a link with two
shapes is turned by either row deleted alone. Cards and links over the whole bulk,
recounted by the kit's table scan with `BODY` added (`tablescan5.py`); with `BODY` empty,
723 field differences on 482 cards' 3,063 body links (`conditional` 428,
`own_condition` 152, `optional` 46, `opponent_decides` 11, `cast_elsewhere` 2,
`sacrifices` 2, `branch` 82), every one turned by a row whose removal alone moves it.
The table as it stands after the fix rounds (below):

| Row | Shape | Cards | Links | The next slice applies | Blocked by | Delete with |
|---|---|---|---|---|---|---|
| L1a | a token link on a trigger at a step of every player's turn, held whole (Angelic Accord) | 20 | 20 | ONE-VALUE (COST on Séance, C3 on Reservoir Kraken): deleted with L1c, L1d, L1h; G46's count on every player's turn after | | |
| L1b | an activation restriction on a state (Luminarch Ascension) | 17 | 18 | G52 | | |
| L1c | a condition the record places on the instruction (Siege-Gang Lieutenant's "if you control your commander") | 258 | 263 | ONE-VALUE | | L1z |
| L1z | a check of the instruction's own chosen target or of the X its caster pays (Gleeful Demolition, Containment Breach, Finale of Glory) | 15 | 16 | none yet: a question for the coordinator | no ruling for the token count | |
| L1aa | a first clause's condition the record carries onto a token instruction with none of its own (Springheart Nantuko's Insect) | 1 | 1 | none: held | the record's carry past the clause it opens (CR 608.2c) | |
| L1d | an "if you do" after a payment or action of the controller's the board does not price (Aether Chaser's {E}{E}; Valentin, Dean of the Vein's "you may pay {2}" after a "when you do" on a mandatory replacement) | 91 | 92 | COST | | L1c |
| L1e | an "if you do" after a mandatory give-up of the controller's the board does not price (Dreadfeast Demon) | 6 | 7 | G54 | | |
| L1v | an "if you do" after a mandatory instruction on the card itself (Riders of the Mark) | 3 | 4 | G54: the card itself, no condition | the record names nothing given up | |
| L1w | an "if they do" after another player's mandatory sacrifice (Gisa's Favorite Shovel) | 1 | 1 | ONE-VALUE: a state of the game | | |
| L1x | an "if you do" after a mandatory move of another player's card (Uchuulon) | 1 | 1 | G62, G84: the controller's option | the parse drops "up to" | |
| L1f | an "if you do" after an option under a condition of its own (Wolf-Skull Shaman) | 4 | 7 | ONE-VALUE | | |
| L1y | an "if you don't" after such an option (Fishing Gear) | 3 | 3 | FREE-DECLINE: no condition | `after_is_condition`'s free-decline test (the wait's `waits_on` and its `decider` None) | |
| L1g | an "if you do" after an option phase could not parse (Aether Refinery) | 3 | 3 | COST | | |
| L1h | another player's decision on the instruction (Charismatic Conqueror) | 5 | 7 | ONE-VALUE (C3) | | |
| L1t | another player's "unless" the record carries from a spell's first clause (Abstruse Interference) | 2 | 2 | none: held | the record's carry past the sentence (WHERE-PUT) | |
| L1u | an "unless" of either player on the trigger that makes the token (Mage's Attendant) | 1 | 1 | none: held | the parse puts the made token's own "unless" on the trigger | |
| L1i | the controller's own "you may" (Herd Baloth) | 42 | 46 | ONE-VALUE ("you may" is no condition) | | |
| L1j | a condition the counted cast never meets (Increasing Devotion) | 2 | 2 | A3 | | |
| L1k | a plain creature given up as it resolves (Caesar, Legion's Emperor) | 2 | 2 | CREATURE-COST | | |
| L1l | an "instead" (Conqueror's Pledge) | 24 | 44 | R13, either/or outcomes' S8 | | |
| L1m | an "if you don't" (Baral and Kari Zev) | 5 | 5 | R13, S8 | | |
| L1n | an "otherwise" (Brood Birthing) | 10 | 13 | R13, S5 | | |
| L1o | a die's row (Swarming Goblins) | 6 | 12 | R13, S4 | | |
| L1p | a coin flip (Bottle of Suleiman) | 5 | 5 | G56 | | |
| L1q | a mode chosen at random (Cult of Skaro) | 1 | 1 | R13, S3 | | |
| L1r | a label the controller chooses for each player (Zndrsplt's Judgment) | 1 | 1 | R13: the best outcome of a free choice | | |
| L1s | an "if you win" (Side to Side, legal nowhere) | 1 | 1 | G56 (a chance nobody knows) | | |

No body link sits in a vote. Every row but L1d and L1c gives, deleted alone, either the
token count's reading or the record's on every link; L1c deleted alone gives
`own_condition` True on Coiling Rebirth's link (its gift left as the one condition), so it is
deleted with L1z; L1d deleted alone gives `own_condition`
True on four links where both read False (Death-Priest of Myrkul's "if a creature died
this turn, you may pay {1}. If you do, create a 1/1 black Skeleton creature token",
Fathom Fleet Captain, Liliana's Devotee, Tivash, Gloom Summoner: the payment is left as
the one condition), so it is deleted with L1c. No row of another table turns a body link
(`USES` included), and no `BODY` row another family's.

L1h was first one row of eight cards; read card by card, three hold an "unless" the text
does not put on the token: "Counter target spell unless its controller pays {1}. You
create a 1/1 colorless Eldrazi Scion creature token." (Abstruse Interference; Flip the
Switch's "unless its controller pays {4}. Create a 2/2") and "create a 1/1 blue Wizard
creature token with "{1}, Sacrifice this token: Counter target noncreature spell unless
its controller pays {1}."" (Mage's Attendant). Deleting L1h would read those certain
tokens as another player's decision, so they are L1t and L1u, blocked.

### Shapes the rulings hold that have no row

Two shapes the brief named as held have no row, because the record and the token count
already agree on them (no condition) and nothing departs: a trigger's event written as a
condition (the other tables' L48 shape, 7 links: D-7 Battle Cruiser, Dark Depths, Haazda
Marshal, Mongrel Pack, Thousand Moons Smithy, Type-03 Borg Vessel, Xyris, the Writhing
Storm; the record holds no condition for the event, `terms.TRIGGER_EVENT_CONDITIONS`;
D-7 Battle Cruiser's and Type-03 Borg Vessel's carry a station tier of their own under
L1c) and an Equipment's trigger on its carrier (`deaths.waits_for_its_carrier`, 19 links
on 18 cards; no condition in the record for the carrier, the count-once whitelist's word
in the other numbers; Andúril, Flame of the West, Avacyn's Collar, Fishing Gear, Fishing
Pole, Gisa's Favorite Shovel and Slayer's Plate carry conditions of their own under L1c,
L1e, L1w or L1y). The rulings that hold them (G48:
an event's qualifier keeps the condition value; G51 and G73: an Equipment's carried
ability and its own trigger on its carrier) give a condition neither reads, so the next
slice adds them as rows on the predicates the other tables already hold
(`legacy._event_condition` with `_event_as_intervening`; `deaths.waits_for_its_carrier`),
not by deleting one. `BodyRead` carries the walk's root for the first.

### Outside the table

Counted over the bulk (`outside.py`), each with its one owner: how many tokens a use
makes (`BodyLink.count`, the record holds no amount: `None` on 355 links of 345 cards);
the delivery and use facts a body link shares with a death link (`deaths.event_facts`,
`deaths.ability_cost`, `deaths.ability_mana`; a loyalty cost on 115 links, an activated
ability's mana on 571), the link's own, where the record holds the same payments (517
links) and no derived fact reads them; exert kept as a cost (3 links, G88 "which rate");
the token's own stay (a leave link that takes only the tokens it made,
`DeathLink.tokens_only`, 117 links on 116 cards), the removal links'; the route that skips
summoning sickness (`impact.wait_routes`, 3 links), a condition the number makes for
itself that `terms.NUMBERS_OWN_CONDITIONS` does not list; the random-mode use fact
(1 link, not on `BodyLink`); and the record's free choices (139 links) and payments on
cast or resolution (64 links), read by the views but by no derived fact of their own;
and an activated ability's own cost creatures (`deaths.creatures_sacrificed`, 18 links on
17 cards: Bloodsoaked Altar, Goblin Warrens and more), which the other families add to
their `sacrifices` as a use fact, where `BodyLink.sacrifices` is the resolving part alone.

### What the next slice must do

It makes `impact.bodies` read the new facts by deleting rows with the rulings the table
names, never by a predicate of its own, and is reviewed card by card with a scoring run,
since `bodies` orders the event pages' fodder (`_tuner/issues._event_page_kind`). Checked
against the review's list on the rebased head:

1. Delete L1c together with the outcome rows L1l, L1m and L1n, and L1y with L1m, or read
   an arm's condition once: 30 links on 30 cards sit in L1c and an outcome row, 3 in L1y
   and L1m (Conqueror's Pledge's kicked twelve, Brood
   Birthing's "Otherwise", Charismatic Conqueror's "If they don't" among them), and a
   number that took the condition value and weighed the arm by the same condition would
   read it twice, which the fact-level pair scan cannot see.
2. Delete L1a with L1c, L1d and L1h (finding 1 of the review): G46's count on every
   player's turn is a later slice on top.
3. Add the event-qualifier rows (G48, 7 links) and the Equipment-carrier rows (G51, G73,
   19 links on 18 cards) on the other tables' predicates, one value on a link that already
   holds a condition.
4. Price the 18 links on 17 cards whose activated ability's cost gives up creatures
   (CREATURE-COST): `BodyLink` carries no use fact for them yet.
5. Settle L1z (16 links on 15 cards) with the coordinator, with numbers, before L1c goes
   (L1c is deleted with L1z: Coiling Rebirth's gift and its check of the target sit one in
   each). Coiling Rebirth and Sound the Trumpets are real two-condition links: the number
   reads the L1c condition at the one value and the target check by L1z's ruling, on a fact
   of its own, so neither is dropped nor read twice (today `conditional` is one true/false
   fact and cannot carry both). L1d deleted brings L1c and L1z with it, so L1a, L1c and L1d
   all wait on L1z's ruling.
6. Then G46.

L1t, L1u, L1v, L1x, L1y and L1aa stay until their gaps are closed.

### Proofs

On the last code commit (6821f7db), files in `~/mtg/tuner-work/cause-graph/impact/terms-5-tokens/`:

1. Nothing moved: the full kit dump (`6821f7db/`) against main's baseline
   `kit/baselines/719b6e82…` (238a8866), `verdict-6821f7db.txt`: "VERDICT: nothing the
   tuner reads moved (no scoring run needed)"; no number on any card on any board, lanes
   0, need pages unchanged on both boards, the scan clean. The verdict lists the body
   facts of 2,857 cards as differing: the kit's facts dump writes every field of a body
   link, so the seven new fields appear; set aside, every existing body field and every
   other family's fact is identical and every new field reads no term on all 3,063 links
   (`bodycmp.txt`).
2. Every body link has a record: loose 0 in the dump and in the table scan; `probe.py`
   finds a record at every one of the 3,063 links. A loose one would raise `LookupError`.
3. Exhaustiveness: `scan-6821f7db.txt` (the kit's scan with `BODY` added,
   `tablescan5.py`): 721 atoms with `BODY` empty, none unexplained, every row's removal
   alone moving exactly its stated cards. Against the plan's measure (454 conditional,
   9 another player's, 48 optional, 2 cast elsewhere, 82 in an outcome; now 428, 9, 46,
   2, 82 on 6821f7db, and 723 atoms with 428, 11, 46, 2, 82 after the rebase onto
   6f9ac633 (the fix round's proofs below), read on the controller's share, which reads the same as written on every body
   link): main's slices since the plan made 27 links no condition (a mandatory give-up of
   the card itself or its counters, G54; an option priced as a cost, costs part two; a
   free option, G62; an "otherwise" arm the record weighs, S5; an attack restriction the
   numbers price, P2) and one a condition, and exploit's and exert's give-up a cost (G44:
   2 links no longer optional, 1 more creature given), `plan-compare.txt`.
4. The pair scan over `BODY`: one pair, L1d with L1c (4 links); no pair atom with
   closures removed.
5. The record is unchanged: `recordsame.txt` (184,853 records of 35,454 cards hashed on
   both trees, identical). No view was added.
6. Timing (`timing.txt`, the record warm): the body links of the bulk built in 0.27 s on
   main, 0.38 s after.
7. ruff, ruff format, ty after each commit; the simplify pass reused the shared readings
   (`_drop_after`, `_dropping`); CI's checks (`ci-6821f7db.txt`) and the standing checks
   (`standing-checks-6821f7db.txt`: PASS) on 6821f7db.

The kit was not changed: extending `kit/tablescan.py` changes the kit's hash, which would
make every dump since the last baseline incomparable, while another branch's dumps were
running against it. The scan with `BODY` is `tablescan5.py`, to fold into the kit when
the next baseline is built (the backlog).

Caches: the signals index's code key and the write-back sidecars' (the card-reads
sidecar that holds `card_body_links`, the job-reads and provenance sidecars) cover
`bodies.py`, `terms.py` and `legacy.py`; the tree store's covers none of them
(`codekeys.py`).

### Fix round 1 (the independent review, `drafts/review-terms-5-tokens.md`)

The coordinator rebased the slice onto main 6f9ac633 (record fixes, part four, and costs,
part three). Record fixes, part four gave the "For each opponent who does, create" links of
Tempt with Reflections and Tempt with Vengeance a decider, so with `BODY` empty there are
723 atoms (`opponent_decides` 11, not 9) and L1h turns 7 links on its 5 cards. The review
found four rows whose cards the next ruling would read against their text, each split by
structure, one commit each:

1. L1a was blocked by G46, but reading the trigger's condition is G46's prerequisite ("hold
   it until the token count reads a trigger's condition"): unblocked, deleted with L1c (and
   L1d for Séance, L1h for Reservoir Kraken), G46's count on every player's turn after.
2. L1e's eleven cards, each read by its text: L1e keeps Alora, Cheerful Mastermind (a target
   attacking creature returned), Dalek Intensive Care, Dreadfeast Demon, Fishing Pole, Hofri
   Ghostforge and Promise of Aclazotz (a give-up the board does not price, G54); L1v takes
   Liliana, Heretical Healer, Riders of the Mark and Soundwave, Sonic Spy (the card itself:
   "always payable", but the record names nothing given up, blocked); L1w Gisa's Favorite
   Shovel (the defending player's own sacrifice, CR 701.21a: no cost of the controller's
   and no choice, a state of the game); L1x Uchuulon (its "up to" dropped by the parse,
   blocked).
3. L1f's "if you don't" links (Fishing Gear; Rulik Mons, Warren Chief; Springheart Nantuko: three cards)
   are L1y: the token comes whenever the controller declines, a free decline the record's
   view misses, blocked.
4. L1z takes L1c's 11 links on 10 cards whose condition the record marks as another
   family's link fact's words (`x_needed`: Finale of Glory, Subterranean Tremors, Blue Sun's
   Twilight; `narrowed`: Gleeful Demolition, Misfortune Teller, General's Enforcer,
   Desculpting Blast, Ethereal Absolution, Invasion of Innistrad, Return Upon the Tide),
   blocked on a question for the coordinator. Reckoner Bankbuster is not among them: the
   record marks no `read_as` on its "if there are no charge counters".

The table grows from 21 rows to 26 (six blocked). Every new fact still reads no term, so
nothing moves.

The round's proofs, on its last code commit 6445337e (files in
`~/mtg/tuner-work/cause-graph/impact/terms-5-tokens/`): the table scan with `BODY`
(`scan-6445337e.txt`; `tablescan5.py` unchanged, since it reads the rows from
`legacy.BODY`) recounts every one of the 26 rows "ok", 723 atoms with `BODY` empty as
before the round, none unexplained, and one pair (L1d with L1c, closure-neither 0); the full
kit dump (`6445337e/`) against main's baseline `kit/baselines/2b9befc6…` (6f9ac633),
`verdict-6445337e.txt`: "VERDICT: nothing the tuner reads moved (no scoring run needed)";
the body facts byte-identical to the coordinator's dump of 26c445ff on all 3,063 links
(`bodysame-r1.txt`), every new fact no term and every other family's fact identical to
main's (`bodycmp-r1.txt`); ruff, the format check and ty clean; CI's checks
(`ci-r1.txt`) and the standing checks (`standing-checks-35addebd.txt`: PASS).

### Fix round 2 (the independent verification, `drafts/verify-terms-5-tokens-fix1.md`)

Three row changes, each by structure and on the whole bulk; nothing moves:

1. L1z is held for a shape, not the record's mark: a condition that checks what an
   instruction of the same unit targets (other than the card itself), phase's
   `TargetMatchesFilter` through `Not` and "instead" or a mana value of the ability's
   `Recipient`, beside the marks `x_needed` and `narrowed`. Five links move from L1c:
   Containment Breach, Gloomwidow's Feast, Runo Stromkirk // Krothuss's "instead", and
   Sound the Trumpets and Coiling Rebirth (each keeping a condition of its own in L1c).
   The other target-or-event conditions left in L1c check an event's object (Avacyn's
   Collar, Zaffai, Thunder Conductor, Obscura Ascendancy's cast spell) or the equipped
   creature (Andúril, Flame of the West, named in L1z's question). L1c is now deleted with
   L1z: deleted alone it leaves Coiling Rebirth's gift as that link's one condition.
2. L1aa (blocked) holds a first clause's condition the record carries onto a token
   instruction with none of its own: Springheart Nantuko's Insect, the only such link
   (CR 608.2c: "read the whole text and apply the rules of English to the text"; the
   attachment gates the payment). The other first-clause carries (Beza, the Bounding
   Spring; Glimmer Seeker; Saint Traft and Rem Karolus; Vito, Fanatic of Aclazotz) sit
   beside a condition of the token's own clause, which the text does gate them by.
3. Valentin, Dean of the Vein moves from L1f to L1d: its "when you do" after the mandatory
   replacement is no condition (G47), leaving the controller's "you may pay {2}" (COST).

The table grows to 27 rows (seven blocked); 723 atoms with `BODY` empty, none
unexplained; the pair scan: L1d with L1c, L1c with L1z.

### What the verification of fix round 2 left (2026-12-08)

The same independent verifier (`~/mtg/tuner-work/cause-graph/drafts/verify-terms-5-tokens-fix2.md`)
found round 2 to answer its three findings by structure, recounted all 27 rows (cards and
links exact, 723 atoms, none unexplained; removed alone only L1d and L1c give a value neither
reading has), confirmed nothing moved against the full dump of 6445337e (numbers, lanes and
facts identical) and that dropping L1aa or reverting L1z's or L1d's predicate fails named
tests. Four text corrections, made above and in `legacy.py`'s docstring. The coordinator's
full dump of the rebased slice (`review-terms-5-tokens/26c445ff/`) and of the fixed code
(`terms-5-tokens/6445337e/`) against main 6f9ac633's baseline both read "nothing the tuner
reads moved (no scoring run needed)"; round 2's last code commit was proved by a `noneeds`
dump whose numbers, lanes and facts equal 6445337e's.
