## Amendment, 2026-12-08: the token count, slice 2: the condition rows

The token count (`impact.bodies`) reads a body link's record facts through the pieces the
removal, mana and card-draw numbers share (slice 0), and slice 1 turned the small rows on.
This slice, stacked on slice 1 by the owner's decision ("Hold and stack": the two are
reviewed apart, scored together and merged together), deletes the condition rows of
`legacy.BODY`, L1a, L1c, L1d and L1h, reads L1z by the coordinator's G100 as revised, and
first makes the count-once ceiling compute what the owner's ruling states. It moves the
token count on 353 cards (343 Commander-legal), every one down, and nothing else on any
card; Currency Converter is held behind a new blocked row, L1cn (G103). The outcome rows
(L1l, L1n, L1o, L1p, L1q) are the next slice's.

Design (provisional, one agent's emulation): `drafts/design-token-value.md`, Q1, Q2, Q3 and
Q8's S3c. Outputs in `~/mtg/tuner-work/cause-graph/impact/token-value-2/`: the measurement
before the build (`measure.py`, `measure2.py` on a scratch copy of slice 1's head d91bb1de,
`measure2-d91.json.gz`, `measure2-d91.log`; `analyze.py`, `show.py`; `probe_l1z.py`,
`probe_l1z2.py` for L1z's links), the kit's dumps and verdicts per commit, `movers.md` (every
mover on Commander, the thirty largest with text and a hand value), `ceiling_check.py` (part
0's independent recomputation), card texts from `kit/card.sh` (`texts.txt`), rules from
`rules-lookup` on the 2026-06-19 rules file (`rules.txt`). Hand values use the Commander
board's share of seen copies cast (`impact.cast_by`): a creature of mana value 2 0.91892, 3
0.90128, 4 0.88311, 5 0.85985, 6 0.82641; another permanent of mana value 2 0.8773, 3
0.8691, 4 0.83404, 5 0.8337, 6 0.7855; a sorcery of mana value 1 0.86051, 2 0.86717, 5
0.81727, 7 or more 0.78801; an instant of 4 0.84163; and the one condition value 0.70.

### Part 0: the ceiling as the ruling states it

The owner's G55: "A conditional repeating use reads the smaller of once and the condition
value times its repeating reading, in the token count (...)", and his decision of
2026-12-08 ("Keep today's reading"): "the token count keeps its stated event rate for a
repeating maker on an event the board has no rate for, and is NOT held to one use (...) no
count-once word beyond 'a condition' is built into the token count". Slice 1's review found
the code reached the ceiling by a path with no repeating reading for a gated trigger on an
unrated event (`impact.repeat_rated` said none, so `body_worth` took once), which could only
read higher than the ruling and equalled it on every card then. `impact.repeat_reading`
gains `stated`: every delivery has a rate, the stated one where the board measures none;
the token count's ceiling passes it, so a held repeating link always has its repeating
reading at the token count's own rate, the condition value kept or added. The other numbers
are untouched. A test pins Avacyn's Collar's two readings.

Proof: the kit's `noneeds` dump of 64f9ada1 against slice 1's dump (e53dd4bf),
`verdict-64f9ada1.txt`: "NUMBERS: 35454 cards, 744534 cells; cards moved per value: none",
link facts 0, lanes 0, both scans 45 rows, none not ok. And for every card part 1 moves,
`ceiling_check.py` recomputes the number from the ruling's words on the three boards: per
link, O (its one use) and R (its repeating reading at its stated rate), each read with the
gate taken off; a gated repeating link 0.70 x min(O, R), a carrier word alone min(O, 0.70 x
R), a one-shot 0.70 x O; the card the best of its links (`ceiling-check.txt`).

### Part 1: L1a, L1c, L1d and L1h deleted, L1z by G100 as revised

The rulings: ONE-VALUE ("Every condition in every per-card number reads ONE value, 0.70,
whoever's the condition is: the controller's own (...), another player's choice (...), a
state of the game, a count, a flip, a creature of yours given up"); COST ("A cost is priced
by supply where the board measures it, and is a condition where it does not, wherever the
card writes it and whether the ability is one-shot or repeating"); G55 above. CR 603.4: "A
triggered ability may read 'When/Whenever/At [trigger event], if [condition], [effect].'
When the trigger event occurs, the ability checks whether the stated condition is true."
CR 118.12: "The action [do something] is a cost, paid when the spell or ability resolves."

The four rows go in one commit (ec99252d), with no closure left half done: L1d was deleted
with L1c, L1c with L1z, and L48 with L1c. L48 stays (it applies G48); its `delete_with` went
with L1c, since with L1c gone the station tier the record places on D-7 Battle Cruiser's and
Type-03 Borg Vessel's granting static is read, so L48 deleted alone leaves the condition the
record gives (its count 7 to 5). L1v's count is 3 to 2 for the same reason (Riders of the
Mark's own intervening "if this creature attacked this turn" is read). With L1a gone, no row
holds a trigger at every player's step whole (`legacy._body_row` went with it), so every
other row reads those links too; the owner's G46, the count on every player's turn, is a
later slice ("hold it until the token count reads a trigger's condition and the shared step
count no longer counts the card's own upkeep on the turn it arrives": its first prerequisite
is met here).

**L1z by G100 as revised** (the coordinator's, under the owner's delegation: "an X the
caster chooses (...) is the cast turn the X needs, as the removal number reads the same
words"; "a check of the controller's OWN card or permanent they choose, or of a card in a
graveyard to exile, therefore reads NO CONDITION and nothing else"; "a quality of an
opposing target the one condition value"; "Coiling Rebirth and Sound the Trumpets keep their
other condition at the value, once"), by shape:

- *An X its caster pays* (CR 107.3a: "the controller of that spell or ability chooses and
  announces the value of X"): the body link carries it as its own fact, `BodyLink.x_needed`
  (`deaths.x_needed_of`, the removal links' shared read, made public), and reads no condition
  there (`terms.carried`, the record's one-owner rule, `BodyRead.carries`); its use comes with
  the cast of the card paid that much more, the arrival the removal number reads a timed
  sweep's X at (`cast_turn.sweep_cast_turn`: the first castable turn printed plus X, then the
  arrival table from it). Blue Sun's Twilight ("If X is 5 or more, create a token that's a
  copy of that creature") 0.867 to 0.788, a sorcery cast at mana value 7, 0.78801;
  Subterranean Tremors ("If X is 8 or more, create an 8/8 red Lizard creature token") 0.861
  to 0.788 (the table's top row is 7 or more); Finale of Glory keeps 0.867 by its first link.
  G100 quotes 0.801 for Blue Sun's Twilight, the design's hand value (its printed cast share
  times the share of games reaching turn 7, 0.86717 x 0.924), which is not how the removal
  number reads the same words; built by the words, the question is the coordinator's (below).
- *A check of an opposing target*: the one condition value. Gloomwidow's Feast 0.842 to
  0.589 (0.84163 x 0.70), Desculpting Blast 0.867 to 0.607, Containment Breach 0.857 to 0.600.
- *A check the controller meets by picking their own object*: no condition, held by L1z,
  now blocked by G100 (8 cards, each at the number it read before: Gleeful Demolition 2.582,
  Return Upon the Tide 1.635, Krothuss, Ethereal Absolution, General's Enforcer, Misfortune
  Teller, Deluge of the Dead, Coiling Rebirth's second check). By structure
  (`legacy._own_pick_checks`): every object the unit aims is a card in a graveyard, an
  object the controller controls, or an attacking creature on a trigger on the card's own
  attack (CR 508.1a: "The active player chooses which creatures that they control, if any,
  will attack"), or the check itself asks the target was theirs ("If you controlled that
  artifact"). Deleting it would read the condition value (Gleeful Demolition 1.807).
- *Two conditions, once*: Coiling Rebirth ("Then if the gift was promised and that creature
  isn't legendary") 0.817 to 0.572, the gift the controller's own condition (0.81727 x
  0.70); Sound the Trumpets 0.857 to 0.600 (the recruit's discard and the countered spell's
  mana value, one value).

**Held: L1cn** (split off L1c; the coordinator's G103: "Currency Converter and Conquest
Mission are held at main's (two complementary 'if's read as an 'otherwise' AND a
condition)"). Currency Converter ("If it's a land card, create a Treasure token. If it's a
nonland card, create a 2/2 black Rogue creature token") keeps 2.447 on Commander; with L1cn
deleted it reads 0.623 now (the condition value once, under the ceiling) and 0.187 once L1n
goes. L1cn turns the condition alone (the "otherwise" outcome on the link is L1n's while L1n
stands): the slice that deletes L1n holds the outcome there too. Conquest Mission is held by
its shape (`impact.arms_held`) and does not move.

**The movers** (`movers.md`; the three boards in `measure2-d91.log`). 353 cards (343
Commander-legal), all down; by the rows that held them on slice 1's table: L1c 241, L1d 90
(the design counted 58 of its 90 a mana payment on resolution, which costs part two keeps
at the condition value in every family), L1a 20, L1z's shapes 7, L1h 2 (a card can have
two). By reading: 134 one-shots at the value (Josu Vess, Lich Knight 7.065 to 4.945, 8 x 0.88311 x 0.70; Conqueror's Pledge
9.807 to 6.865; Hour of Promise 1.635 to 1.144), 215 repeating makers whose once reading is
the smaller under the ceiling, 3 whose repeating reading is (Wasitora, Nekoru Queen and
Necromaster Dragon 0.489 to 0.342, every combat damage to a player at the measured combat
rate at the value, below their first one; Imoen, Occult Trickster, legal nowhere), and Old
Rutstein both (its enters one-shot and its upkeep, the enters link now the larger). The ten
largest on Commander:

| Card (text, lookup) | Before | After | Hand value |
|---|---|---|---|
| Georgiou, Terran Emperor ("Then if your life total is 0 or less, create ten 1/1 red Officer creature tokens.") | 22.261 | 5.785 | 10 x 0.82641 x 0.70 (G55's own example), below 0.70 x 22.261 |
| Thopter Assembly ("At the beginning of your upkeep, if you control no Thopters other than this creature, return this creature to its owner's hand and create five") | 6.999 | 1.917 | 5 x 0.54758 x 0.70 (its first upkeep after it arrives, `impact.once_after`) |
| Faramir, Steward of Gondor ("At the beginning of your end step, if you're the monarch, create two") | 5.443 | 1.262 | 2 x 0.90128 x 0.70 |
| Siege-Gang Lieutenant ("if you control your commander, create two 1/1 red Goblin creature tokens") | 5.156 | 1.236 | 2 x 0.88311 x 0.70 |
| Éowyn, Shieldmaiden ("if another Human entered the battlefield under your control this turn, create two 2/2") | 4.823 | 1.204 | 2 x 0.85985 x 0.70 |
| Griffin Aerie, Hidden Stockpile, Lunar Convocation (an end step "if you gained 3 or more life", revolt, "if you gained and lost life") | 4.015 | 0.614 | 0.8773 x 0.70 |
| Skeletal Swarming ("create two of those tokens instead" if a creature died) | 6.441 | 3.221 | the plain Skeleton every end step, the better link while the "instead" is not weighed |
| Killer Service ("you may pay {2} and sacrifice a token. If you do, create a 4/4") | 3.801 | 0.608 | 0.8691 x 0.70 (COST: mana and a token, not measured on resolution) |

The owner's examples hold: Georgiou 5.785; Josu Vess 4.945; Thopter Assembly 1.917;
Siege-Gang Lieutenant 1.236; Ophiomancer ("At the beginning of each upkeep, if you control
no Snakes") 2.722 to 0.631, 0.90128 x 0.70, and the other every-player-step makers of L1a;
Faramir, Prince of Ithilien stays at 7.733 (its tokens are the arm of an "otherwise" the
record weighs, so the flipped "if" is no condition of its own while L1n turns the outcome
off).

### Part 2: the outcome rows stand

A link under a condition and in the arm a condition gives reads that condition once, at the
value, while the outcome rows turn the outcome off (the record files an "instead"'s or an
"otherwise"'s condition on the arm it gives, and the other arm reads none): Conqueror's
Pledge 6.865 (the twelve, 12 x 0.81727 x 0.70, the better link), Skeletal Swarming 3.221
(the plain Skeleton every end step; the two at the value under the ceiling 1.167), Brood
Birthing 1.821 (the three, 3 x 0.86717 x 0.70). The next slice's weighing adds the other arm
at the rest of the value, never below these: 8.336, 3.804, 2.081, the values slice 0 pinned
(each a test deleting L1l or L1n test-locally). An "otherwise" arm that also carries a
condition of its own is Currency Converter's alone (held, above).

### The tables

`legacy.BODY` 16 rows, ten blocked (L1z, L1aa, L1eg, L1v, L1x, L1y, L1cn, L1t, L1u, L1my);
L48, L1l, L1n, L1o, L1p and L1q unblocked. The other tables unchanged: DRAW 13 (eleven
blocked), MANA 2 (one), DEATH 8 (six), USES 3 (two).

### Proofs

Files in `~/mtg/tuner-work/cause-graph/impact/token-value-2/`; slice 1's full dump
`token-value-1/e53dd4bf/` (the same source as its head d91bb1de but for docstrings); main's
baseline `kit/baselines/c69499358f1e27d73d4c6a5d770fea4df551f556/` (65490cd2).

1. Measured before the build (`measure2.py`, `measure2-d91.log`): P0 (part 0) moves nothing;
   P1 (part 1 as built) 353 cards, 343 Commander-legal, none up; L1z at the one value on
   every check (the design's reading (i)) would be 360 (350).
2. Part 0: `verdict-64f9ada1.txt` (above): nothing moves.
3. Part 1, the last code commit ec99252d, the full dump. Against slice 1
   (`verdict-ec99252d-vs-slice1.txt`): "VERDICT: TUNER-READ VALUES MOVED (scoring run
   needed): bodies on 353 cards; need pages (Commander board): 121 in order, 121 in values,
   0 needs on one side only; need pages (Historic Brawl board): 69 in order, 69 in values, 0
   needs on one side only"; no other number on any card; lanes 0; the scan 42 rows, none not
   ok (BODY 16, every stated count ok, no unexplained atom, no pair). Link facts differ on
   every body link (2,857 cards), the new field `x_needed` (0 but on three cards). Every
   mover equals the measurement (`movers.md`: none differs). Against main
   (`verdict-ec99252d-vs-main.txt`), the two slices together: bodies on 403 cards (387
   Commander-legal), none up, the same need-page counts, nothing else.
4. Part 0's recomputation (`ceiling_check.py`): `ceiling-check.txt`, the 353 movers on the
   three boards, "card-boards differing 0"; `ceiling-check-vs-main.txt`, the 403 cards both
   slices move, 0. Every number is min(once, 0.70 x its stated-rate repeating reading) as
   the ruling states it (or its one-shot or carrier form).
5. The need pages (`topn-*.txt`). Commander, against slice 1: 121 of 505 needs change their
   top 10 and top 25 (creatures that die 79, are sacrificed 27, leave 13, are exploited 2).
   Top 10: Georgiou, Terran Emperor (97 pages), Thopter Assembly and Josu Vess, Lich Knight
   (92), Skeletal Swarming (24) leave; Chandra, Acolyte of Flame (91), Necrotic Hex (86),
   Urza, Planeswalker (63), Call to the Grave (27), Symbiotic Wurm (24), Ruthless Winnower,
   Metrognome (5), Martial Coup (2), Comet, Stellar Pup and Torsten, Founder of Benalia (1)
   enter, none a mover. Top 25: Skeletal Swarming, Thopter Assembly (92), Killer Service (91),
   Faramir, Steward of Gondor, Throne of Empires, Siege-Gang Lieutenant (87), Hidden Stockpile
   (86), Georgiou and Conqueror's Pledge (29) leave; Thomil, the Destroyer (91), Feroz,
   Ulgrotha's Warden (86), Thelonite Hermit, Koloth, Tribble Hunter (68), Magmatic Force,
   Liliana, Death's Majesty (63), Tegwyll's Scouring (52) enter. Historic Brawl: 69 of 344;
   top 10: Skeletal Swarming (69) and Hidden Stockpile (66) leave, Chandra, Acolyte of Flame
   (36), Spawn-Gang Commander (35), Ajani, Nacatl Pariah (23), Greed's Gambit (19), Comet
   (14), Grist, Voracious Larva (8) enter; top 25 in `topn-brawl-vs-slice1.txt`. Against
   main the same pages, Increasing Devotion (slice 1's) among those that leave
   (`topn-*-vs-main.txt`). Every card that leaves is a mover; none that enters is.
6. The token top 40s (`top40-vs-slice1.txt`, `top40-vs-main.txt`): Commander's loses 13
   against slice 1 (Faramir, Steward of Gondor; Gather the Townsfolk; Griffin Aerie; Hidden
   Stockpile; Intermediate Chirography; Lunar Convocation; Prismari Pianist; Rite of
   Replication; Siege-Gang Lieutenant; Skeletal Swarming; Thopter Assembly; Throne of
   Empires; Éowyn, Shieldmaiden) and 14 against main (D-7 Battle Cruiser too); Brawl's loses
   20 against slice 1, 21 against main; every card that leaves is a mover.
7. ruff, the format check and ty after each commit; CI's checks on ec99252d
   (`ci-ec99252d.txt`: every suite green, mtg-utils 14,711 passed); the standing checks
   (`standing-checks-ec99252d.txt`: "STANDING CHECKS (ec99252d): PASS", a/b 40 PASS, c PASS;
   check d's table `draw-check-ec99252d.txt`).

### For the coordinator

1. **G100's X.** Built by its words ("as the removal number reads the same words"): the
   arrival at the printed mana value plus X, the read `cast_turn.sweep_cast_turn` gives a
   timed sweep. Blue Sun's Twilight reads 0.788 on Commander, where G100 quotes 0.801 (the
   design's hand value, its printed cast share 0.86717 times the share of games that reach
   turn 7, 0.924); Subterranean Tremors 0.788, where the design's reach reading gave 0.604
   (the arrival table's top row is 7 or more, so a 9-mana X reads as a 7-drop, as the
   removal number's timed sweeps do). Recommendation: keep the words' reading (one reading
   of the same words in two numbers); the reach reading would be a change to the timed
   sweeps too.
2. **Currency Converter's outcome** stays L1n's while L1n stands (L1cn turns its condition
   alone, so no atom is turned by two rows); the outcome slice must hold it on L1cn too.

### The rebase and what the review left (2026-12-08)

The coordinator rebased the stack (slice 1 and this slice) onto main a8d28447 (record fixes,
part six): head 6aad6921; conflicts in `legacy.py` only (the docstring's table line at most
commits; its import list once, where three imports the combined code no longer uses were
dropped). Against main's baseline (`kit/baselines/f39a60a9b1786caee133a5868bd11f457c312807`;
`review-token-value-2/verdict-coordinator.txt`) the two slices together move `bodies` on 403
cards (387 Commander-legal) and nothing else; lanes 0; the scan 42 rows, none not ok; the
need pages change in order on 121 Commander and 69 Historic Brawl pages.

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-token-value-2.md`)
recomputed, with a script of its own that takes the use counts from `impact.times`, the
smaller of once and 0.70 times the stated-rate repeating reading for all 353 movers of this
slice and all 403 of the stack on the three boards: none differs from the code. No card
reads once for a reason the owner decided not to build; `stated` reaches the token count's
ceiling only. Its own hand values (Georgiou, Terran Emperor 5.785; Thopter Assembly 1.917;
Siege-Gang Lieutenant 1.236; Josu Vess, Lich Knight 4.945; Ophiomancer 0.631; Hidden
Stockpile 0.614 and six more) equal the code's. On an X its caster pays the rulings' words
give 0.788 for Blue Sun's Twilight, the removal number's reading of a timed sweep's X (the
arrival at printed mana value plus X), not the 0.801 the coordinator's G100 quoted from the
design's provisional hand value. Six mutations each fail a named test. Until the outcome
rows go, Faramir, Prince of Ithilien stays at 7.733 (second in Commander's token top 40, in
all 92 changed top 10s; 2.320 after) and Wedding Announcement is high on Brawl's pages.
Among the cards entering top 10s, Urza, Planeswalker is a meld result no deck can hold (the
backlog). Two judgment calls left for the backlog: Séance's optional exile from your
graveyard reads the condition value where Hofri Ghostforge is held at none (G105); Thopter
Assembly and Marit Lage's Slumber keep `repeatable` though each use removes the card (no
number moves: once is the smaller).

### Fix round 1: no one-use cap (the owner's ruling of 2026-12-09)

The owner's ruling, by picker, 2026-12-09 ("Condition value, no one-use cap"), shown the
scoring run N141 on the reviewed stack (decks dropping conditional token engines whose
condition is nearly always true there: Jadar, Ghoulcaller of Nephalia; Ophiomancer; Hidden
Stockpile; Siege-Gang Lieutenant): "FOR THE TOKEN COUNT ONLY, a conditional repeating maker
reads 0.70 times its repeating reading at the token count's stated rate and is NOT capped
at one use (Georgiou, Terran Emperor 15.58, not 5.785). This DEPARTS, for tokens, from 'the
count-once ceiling is one rule in the four numbers' (G55), by his own decision; the
removal, mana and card-draw numbers keep the ceiling. (...) It reaches every token link that
carries 'a condition' (a plain condition, another player's decision, an unpriced 'if you
do', an activation restriction, an event's qualifier, an Equipment's carrier): each reads
the value on a one-shot and the value times its repeating reading on a repeating maker."

Built on the rebased stack (563c143d), one commit per item:

1. 9af2dbd2: `impact.body_worth` drops the smaller-of-once step. Each route of a link reads
   its repeating reading where the link carries "a condition" (part 0's
   `impact.repeat_reading` with `stated`: the word dropped, the condition value kept or
   added, so an Equipment's carrier word alone gives the value as well), else the link as it
   is; a one-shot is unchanged. `body_readings` gives `upgrade_worths` one reading, so G57's
   add is read whole at its condition's value. Nothing shared changes but
   `repeat_reading`'s docstring: the removal, mana and card-draw numbers keep the ceiling
   (the proofs below). No body link of the bulk is a one-shot carrying the carrier's word
   alone (`measure-nocap.log`), so the value reaches every word through the repeating
   reading or the link's own condition.
2. 08b51b82: the tests' hand values of both slices, each with the cap's figure kept in its
   comment (Georgiou's 5.785, the figure slice 0 pinned, is what the other numbers' ceiling
   would read); `BodyLink.unpriced` and `bodies._count_once_words` now say what the word is
   for in the token count: it marks a link read at the condition value and caps no use.
3. `movers.md` (outputs folder), rewritten for the whole stack against main.
4. This section, the note in slice 1's amendment, the backlog, `legacy.py`'s docstring.

Measured first (`measure_nocap.py` on a scratch copy of 563c143d, `measure-nocap.log`):
against the reviewed stack 248 cards move (239 Commander-legal), every one up, none above
main's value. Hand values (Commander): Georgiou, Terran Emperor 0.70 x 22.2613 = 15.583
(5.785 capped); Thopter Assembly 0.70 x 6.9986 = 4.899; Siege-Gang Lieutenant 0.70 x 5.1556
= 3.609; Ophiomancer 0.70 x 2.7216 = 1.905; Hidden Stockpile, Griffin Aerie, Lunar
Convocation and D-7 Battle Cruiser 0.70 x 4.0147 = 2.810; Andúril, Flame of the West 0.70 x
3.1926 = 2.235; Avacyn's Collar 0.70 x 2.1334 = 1.493; Jadar, Ghoulcaller of Nephalia 0.70 x
2.8444 = 1.991. One-shots keep their values: Josu Vess, Lich Knight 4.945; Increasing
Devotion 4.086. While the outcome rows stand: Conqueror's Pledge 6.865 and Brood Birthing
1.821 (one-shots, unchanged; 8.336 and 2.081 when the next slice weighs the other arm);
Skeletal Swarming 4.509 (the two every end step at the value, 0.70 x 6.4413, now the better
link) and 5.475 once the "instead" is read (the plain Skeleton 3.2207 plus 0.70 x (6.4413 -
3.2207); 3.804 with the cap).

Three cards now read every use at the value although each use removes the card: Marit Lage's Slumber, Dark Depths and Thopter Assembly (Marit Lage's Slumber, 2.196, and Dark Depths, 1.493, read more than the one Marit Lage their text can make; Thopter Assembly, 4.899, is under one use's five tokens: its error is the repeat). Of them,
Marit Lage's Slumber ("At the beginning of your upkeep, if you control ten or more snow
permanents, sacrifice Marit Lage's Slumber. If you do, create Marit Lage") reads every
upkeep at the value, 2.196 on Commander (main 3.137, the cap 0.468), though its one use
sacrifices it; Thopter Assembly ("return this creature to its owner's hand and create five
1/1 colorless Thopter artifact creature tokens") 4.899 (main 6.999). Each link keeps
`repeatable` though its use removes the card; with the cap that did not show. Neither is
above main. A reading error for a slice of its own (`reads.unit_repeats` over
`reads.removes_its_card`), not this ruling's (the backlog).

Proofs (files in `~/mtg/tuner-work/cause-graph/impact/token-value-2/`): the full dump of the
fix round's final source (`fix1-final/`: 08b51b82 with this commit's `legacy.py` docstring,
which no value reads).

1. Against main's baseline (`kit/baselines/f39a60a9b1786caee133a5868bd11f457c312807`,
   `verdict-fix1-vs-main.txt`): "VERDICT: TUNER-READ VALUES MOVED (scoring run needed):
   bodies on 403 cards; need pages (Commander board): 121 in order, 121 in values, 0 needs
   on one side only; need pages (Historic Brawl board): 69 in order, 69 in values, 0 needs
   on one side only"; no other number (the removal number on either side, mana, cards
   gained, the removal and wipe rows) on any card: the other three numbers did not move;
   lanes 0; the scan 42 rows, none not ok. 403 cards (387 Commander-legal), none up.
2. Against the reviewed stack (`review-token-value-2/6aad6921/`,
   `verdict-fix1-vs-reviewed.txt`): bodies on 248 cards, link facts 0, lanes 0; all 248 up,
   each a repeating maker that carries "a condition"; none above main's value. They equal
   the measurement before the build.
3. `nocap_check.py` (`nocap-check.json`): for every one of the 403 cards against main on the
   three boards, the value times the stated-rate repeating reading (the value on a
   one-shot), each from the link with its gate taken off: "card-boards differing 0". By the
   class of each card's best link on Commander: 262 repeating makers at the value (251
   Commander-legal), 137 one-shots at the value (132), and 4 whose best link has no
   condition: Increasing Devotion's five Humans (slice 1's cast elsewhere), Blue Sun's
   Twilight and Subterranean Tremors (the X its caster pays), and Palani's Hatcher, whose
   enters link ("create two 0/1 green Dinosaur Egg creature tokens", 2 x 0.85985 = 1.720)
   is now above its conditional combat Dinosaur (0.70 x 2.4113 = 1.688).
4. The need pages against main (`topn-fix1-*.txt`): Commander, 121 of 505 needs change their
   top 10 or top 25 (92 in top-10 membership); top 10, Josu Vess, Lich Knight and
   Increasing Devotion (92 pages), Thopter Assembly (87), Skeletal Swarming (1) leave;
   Chandra, Acolyte of Flame (87), Necrotic Hex (86), Metrognome (68), Symbiotic Wurm (24),
   Ruthless Winnower (5), Torsten, Founder of Benalia and Comet, Stellar Pup (1) enter.
   Georgiou, Terran Emperor no longer leaves. Historic Brawl, 69 of 344; top 10, Skeletal
   Swarming (68) and Hidden Stockpile (66) leave. Every card that leaves is a mover; none
   that enters is.
5. The token top 40s against main (`top40-fix1-vs-main.txt`): Commander's loses 9 (D-7
   Battle Cruiser, Gather the Townsfolk, Griffin Aerie, Hidden Stockpile, Intermediate
   Chirography, Lunar Convocation, Prismari Pianist, Rite of Replication, Éowyn,
   Shieldmaiden), Brawl's 20. `movers.md`: every mover against main with its class and hand
   value, the thirty largest with text.
6. ruff, the format check and `uvx ty check src/` after each commit; CI's checks on the
   fix round's source (`ci-fix1.txt`: every suite green, mtg-utils 14,734 passed); the
   standing checks (`standing-checks-08b51b82-dirty.txt`, run with `--dirty` on 08b51b82
   plus this commit's `legacy.py` docstring, the source dumped: "STANDING CHECKS
   (08b51b82-dirty): PASS", a/b 40 PASS, c PASS; check d's table
   `draw-check-08b51b82-dirty.txt`).

### What the verification of fix round 1 left (2026-12-09)

The same independent reviewer (`~/mtg/tuner-work/cause-graph/drafts/verify-token-value-2-fix1.md`)
recomputed, from `impact.times`, the value on a one-shot and 0.70 times the repeating reading
on a repeating maker for the 403 movers on the three boards: none differs. Against main no
card is up, none above main's value, nothing else moved, lanes 0; the round changes only
`body_worth`, `body_readings` and `_body_routes`, which only `bodies` calls. Its hand values
on Commander equal the code's (Georgiou, Terran Emperor 15.583; Jadar, Ghoulcaller of
Nephalia 1.991, main 2.844; Ophiomancer 1.905, main 2.722; Hidden Stockpile 2.810; Siege-Gang
Lieutenant 3.609; Andúril, Flame of the West 2.235). With the cap put back nineteen named
tests fail. Of the five repeatable token links on the bulk whose use removes the card, two
read rightly (Stensia Uprising; Tellah, Great Sage: the removal is a later, optional or
conditioned step) and three are misread, all below main's value and left for a slice of
their own (the backlog): Thopter Assembly 6.999 on main, 4.899 now; Marit Lage's Slumber
3.137, 2.196; Dark Depths 2.133, 1.493.
