## Amendment, 2026-12-11: the token count, slice 6: a cost in a measured supply, every player's upkeep, and a Saga's chapter at its turn

The token count (`impact.bodies`) lacked three readings the other per-card numbers already
have, each resting on a ruling or an amendment already decided. This slice brings each to it
through the shared pieces, and holds the cards where the shared piece would read more than the
text can make. It reads no count-once word beyond "a condition" and keeps no one-use cap (the
owner's rulings of 2026-12-08 and 2026-12-09), keeps exert's reading (G88), and leaves an
activation cost no measured input prices as it was (the owner's "THE TOKEN COUNT'S UNMEASURED
COSTS: KEEP TODAY'S READING", 2026-12-11: the 72 makers equal main cell for cell, part 4).

Outputs in `~/mtg/tuner-work/cause-graph/impact/token-value-6/`: the census of every token
maker's links and step units with who creates the token (`census6.py`, `census-p1*.jsonl` to
`census-p3.jsonl`), the movers per part (`movers-p1b.txt`, `movers-p2.txt`, `movers-p3.txt`),
the hand values (`hand_p1.py` / `hand-p1.txt`, `hand_p2.py` / `hand-p2.txt`, `hand_p3.py` /
`hand-p3.txt`), the held step triggers' unbuilt values (`held-p2-unbuilt.txt`), part 4
(`part4.py`, `part4.txt`), card texts from `kit/card.sh` (`texts-p2.txt` to `texts-p4.txt`),
rules from `rules-lookup` on the 2026-06-19 file (`rules.txt`), the record probes
(`probe.py`, `probe2.py`, `probe-*.txt`, `conds-p2.txt`), and the kit's dumps and verdicts per
commit (`p1-7c2bd574/`, `p2-e74a1bcb/`, `p3-62beadca/`). Main is 11708156 (baseline
`kit/baselines/27b5e8de…`). Every number is Commander's unless a board is named.

### The rulings and rules (quoted)

- COST: "A cost is priced by supply where the board measures it, and is a condition where it
  does not, wherever the card writes it and whether the ability is one-shot or repeating.
  Measured supplies (...): mana (the use-rate table), plain creatures, lands, spare cards to
  discard, life above the winners' lower quartile, untapped creatures to tap, cards in the
  graveyard."
- G46: "A trigger at each upkeep in the token count is held (...) hold it until the token
  count reads a trigger's condition and the shared step count no longer counts the card's own
  upkeep on the turn it arrives".
- The amendment "how often and when", slice 2a: "a Saga's chapter N counts only in the games
  that reach its turn (`impact.at_chapter`, the removal and card-draw numbers; `bodies` and
  mana read no chapter)".
- CR 500.1: "Each of these phases takes place every turn, even if nothing happens during the
  phase." CR 603.2b: "When a phase or step begins, all abilities that trigger "at the
  beginning of" that phase or step trigger." CR 111.2: "The player who creates a token is its
  owner. The token enters the battlefield under that player's control." CR 714.3a: "Each Saga
  without read ahead has the intrinsic ability "This Saga enters with a lore counter on it.""
  CR 714.3c: "As a player's precombat main phase begins, that player puts a lore counter on
  each Saga they control with one or more chapter abilities." CR 714.3b / 702.155b: a Saga
  with read ahead enters with the chosen number of lore counters.

### Part 1: a cost in a measured supply (7c2bd574)

A body link carries the supplies the board measures that its activation cost spends
(`deaths.use_record_facts`' `cost_spends`, as before) and those a cost paid as it resolves
gives up (`terms.supplies_given`, now in `legacy.BODY_DERIVED`), added
(`supplies.add_spends`), and the counters either removes (`terms.counters_given`,
`supplies.fewer_uses`): the removal and card-draw links' facts, built the same way
(`deaths`' unit links, `draws._tree_links`). `impact.bodies` passes `spends` and
`counter_uses` whole to `impact.paced`, so spare cards, life above the quartile, lands past
those kept and cards in the graveyard bound a repeating maker's uses through `Board.supply`
on every board, as the removal number reads them. Brawl's and Commander's spare cards are
limited's, carried (stated in `Board`); the removal number reads them there, so the token
count follows. The counters a card enters with bound the uses through `counter_bound`, the
same path: no card moves by it (Pentavus, Triskelavus, Spike Breeder: the counters pay for
more uses than the use rate gives).

Four body links gain a resolving fact (Elenda and Azor's 4 life; Rank Officer's discard;
Noosegraf Mob's and Tetravus's counters); four cards move, all down, each equal to its hand
value to four places (`hand-p1.txt`: the use-rate or once-a-turn reading against the supply
over each copy's turns out, divided by what a use spends):

| card | supply | limited | Brawl | Commander |
|---|---|---|---|---|
| Zombie Infestation ("Discard two cards: Create a 2/2 black Zombie creature token.") | spare cards, two a use | 1.063 → 0.539 | 1.214 → 0.634 | 1.371 → 0.740 |
| Elenda and Azor ("you may pay 4 life. If you do, create (...)") | life above the quartile, four a use, paid as it resolves | 1.283 → 0.670 | 2.155 → 1.272 | 2.226 → 1.960 |
| Ib Halfheart, Goblin Tactician ("Sacrifice two Mountains: Create two 1/1 red Goblin creature tokens.") | lands past five, two a use | 1.315 → 0.967 | 1.861 | 1.761 |
| Momir Vig, Simic Visionary Avatar (legal nowhere) | spare cards, one a use | 2.131 → 0.783 | 2.541 → 1.270 | 3.104 → 1.476 |

### Part 2: every player's step (e74a1bcb)

`impact.step_turns` is the removal number's count of how many turns of a round a step trigger
goes off on, made one function (`impact._turns` calls it with its combat and active-player
refinements; no removal number moves). `impact.bodies` reads a repeating step trigger of
every player's turn on each of them (the board's players: 2 / 2 / 4), and of each opponent's
on each of theirs, through it, and the shared `impact.passed_step_share` for the arrival round
(a step the cast has passed, upkeep, draw step or first main phase, is gone on your own turn).
The steps the shared read covers: the upkeep (15 cards), the end step (16, nothing passed as
it arrives) and the beginning of combat (Reservoir Kraken). A step on its controller's turns
or one player's is unchanged (`turns` `""` / `"one"`: Bitterblossom 3.137, the proof below).

Who receives: every one of the 37 such body links names you through the shared
`reads.instruction_player` on the token's `owner` slot under its wrapper's scope (`census6.py`'s
`who`; CR 111.2). Tombstone Stairwell's "each player creates a 2/2 black Zombie" counts your
own Zombies on every upkeep, as the text gives; Verdant Kraken's and The Cobra King's "At the
beginning of each player's upkeep, (you) create" are yours. No "that player creates" maker is
among them.

32 cards move, all UP (`movers-p2.txt`), each equal to its hand value to four places
(`hand-p2.txt`: per copy and own turn out, reach x stay x the round's turns, the arrival round
one fewer at a passed step), and every one scales simply (x the round's turns, the arrival
round less one at the upkeep); the ten largest on Commander:

| card | step | limited | Brawl | Commander |
|---|---|---|---|---|
| Sentinel Dispatch (a Conspiracy, legal nowhere) | upkeep | 2.332 → 3.986 | 3.850 → 6.828 | 4.267 → 16.176 |
| Tombstone Stairwell | upkeep | 2.233 → 3.806 | 2.873 → 4.964 | 3.408 → 12.796 |
| Intermediate Chirography | end, a condition | 2.178 → 4.356 | 2.489 → 4.978 | 2.810 → 11.241 |
| Oath of Liliana | end, a condition | 2.016 → 4.032 | 2.299 → 4.598 | 2.661 → 10.642 |
| Vren, the Relentless | end | 1.925 → 3.850 | 2.725 → 5.450 | 2.578 → 10.311 |
| Octomancer, Thalisse, Reverent Medium | end | 1.614 → 3.227 | 2.452 → 4.905 | 2.411 → 9.645 |
| Angelic Accord | end, a condition | 1.563 → 3.127 | 2.011 → 4.023 | 2.385 → 9.541 |
| First Response | upkeep, a condition | 1.563 → 2.664 | 2.011 → 3.475 | 2.385 → 8.957 |
| Illustrious Wanderglyph, Tendershoot Dryad | upkeep | 1.614 → 2.537 | 2.452 → 4.105 | 2.411 → 8.785 |
| Koma, Cosmos Serpent, Verdant Force, Verdant Kraken, Beledros Witherbloom | upkeep | 1.310 → 2.040 | 1.929 → 3.172 | 2.130 → 7.697 |

**Held at once a round** (`BodyLink.once_a_round`, from the record at the token instruction;
read only where the step comes round on more than one turn), where the count on each turn
would read more than the text can make (`held-p2-unbuilt.txt`, built → as held):

- a condition on your own board, which the tokens it makes change (`Condition.asks`
  `your_board`): Ophiomancer ("if you control no Snakes"), Pest Rescuer ("if you don't control
  a Pest creature token"): 6.990 built, 1.905 held, its own token keeping the next from
  coming (your creatures leave at 0.593 a round on Commander); Keeper of the Accord ("if that
  player controls more creatures than you", each opponent's end step): 5.413 built, 1.804 held.
- a wait on giving up something of yours as it resolves (`After.what`): Séance's creature card
  exiled from your graveyard, a supply no input measures (8.957 built, 2.385 held: 2.8 cards a
  round against 1.04 cards of every kind reaching your graveyard a round); Elenda and Azor's
  4 life (7.840 built, 1.960 held): the shared order caps one turn's uses by the supply
  (`impact.paced`) before multiplying by the turns of the round (as `impact.uses_by_turn` does
  for the removal number), so 31 life would be paid from 7.8 above the quartile.

Left for the coordinator (not held, by ONE-VALUE): 14 of the 32 read a condition about this
turn (`Condition.asks` `action_this_turn`: "if you gained 4 or more life this turn") at the
one value on every player's turn, which mostly holds on their controller's own; Vren and
Thalisse read a count of this turn's events as one token a use, and Octomancer copies a token
that entered this turn; Sentinel Dispatch's
"At the beginning of the first upkeep" is typed by phase as each upkeep (a card legal
nowhere): the backlog.

### Part 3: a Saga's chapter at its turn (62beadca)

A body link carries its chapter (`BodyLink.chapter`, `deaths.event_facts`, as
`DeathLink.chapter`) and `impact.bodies` reads it through the same `impact.at_chapter`:
chapter N N - 1 of your turns after the Saga enters, in the games that reach that turn.

19 cards move, all down (`movers-p3.txt`), each equal to its hand value to four places
(`hand-p3.txt`: tokens x chance x the arrival shares x the reach N - 1 turns on); a Saga whose
best token link is its chapter I does not move (the token count takes the best link):

| card | chapter | limited | Brawl | Commander |
|---|---|---|---|---|
| Oath of the Grey Host (three Spirits) | III | 2.066 → 1.450 | 2.348 → 1.737 | 2.502 → 2.021 |
| The Coming of Galactus | IV | 0.669 → 0.329 | 0.767 → 0.427 | 0.834 → 0.550 |
| In the Pale Moonlight (two Romulans, a condition) | III | 0.936 → 0.614 | 1.074 → 0.753 | 1.167 → 0.913 |
| Battle at the Helvault | III | 0.550 → 0.328 | 0.691 → 0.456 | 0.785 → 0.584 |
| Ral and the Implicit Maze, There and Back Again | III | 0.669 → 0.438 | 0.767 → 0.538 | 0.834 → 0.652 |
| Chainer's Torment | III | 0.689 → 0.483 | 0.783 → 0.579 | 0.834 → 0.674 |
| Origin of the Hidden Ones (two) | II | 1.378 → 1.176 | 1.566 → 1.370 | 1.668 → 1.515 |
| Of Herbs and Stewed Rabbit | III | 0.806 → 0.601 | 0.835 → 0.655 | 0.869 → 0.726 |
| Waking the Trolls (a condition) | III | 0.385 → 0.229 | 0.484 → 0.319 | 0.550 → 0.409 |
| The Battle of Dragon Brothers // Fate Reforged (legal nowhere) | II | 0.549 → 0.418 | 0.647 → 0.519 | 0.785 → 0.672 |

and nine chapter II makers 0.834 → 0.748 to 0.877 → 0.812 on Commander.

**Held**: a read-ahead Saga lets its controller have it enter at a later chapter (CR 714.3b,
702.155a), which `at_chapter` does not read (the backlog's question to the owner), so the
token count keeps its chapter at the arrival (`BodyLink.read_ahead`, phase's `ReadAhead`
keyword): Love Song of Night and Day and The Weatherseed Treaty 0.869 (0.800 read at their
turn), The Elder Dragon War 0.834 (0.674). No other route to a later chapter moves a body
link.

### Part 4: measured and handed back, nothing built (`part4.py`, `part4.txt`)

(a) **Makers that transform after a fixed number of uses.** Wedding Announcement ("Then if this
enchantment has three or more invitation counters on it, transform it": at most three Humans,
and a Human only where you did not attack with two) reads 0.864 / 0.985 / 1.140 (limited /
Brawl / Commander), its "Otherwise" arm at the rest of the condition value: under the text's
three. Edgar Markov's Coffin (the back face of Edgar, Charmed Groom: three Vampires, then it
transforms back into Edgar, who returns as the Coffin when he dies) reads 1.173 / 1.882 /
1.695: three a stint, more than one stint possible. Kuja, Genome Sorcerer (Kuja is a Wizard;
four Wizards transform it: three tokens while they stay) reads 1.925 / 2.725 / 2.578. None
reads above what its text allows. The one shared read of the shape is the mana number's
`mana._transforms_itself`, true for Edgar Markov's Coffin and Kuja and false for Wedding
Announcement (its transform sits under a condition); the count-once whitelist
(`deaths.ability_blockers`) gives none of the three units a word, so the removal and card-draw
numbers do not count them once either.

(b) **Belfry Spirit** ("When this creature enters or the creature it haunts dies, create two
1/1 black Bat creature tokens"; at most four Bats a copy) reads 1.614 / 2.452 / 2.411, its
trigger a repeating maker at the stated event rate; its enters alone, once at the cast share,
is 1.460 / 1.600 / 1.720.

(c) **Dark Depths** ("{3}: Remove an ice counter (...) When Dark Depths has no ice counters on
it, sacrifice it. If you do, create Marit Lage") reads 0.557 / 0.611 / 0.623 today (the land's
share at the one condition value). Waiting for ten {3} activations of its own, from each copy's
arrival (Marit Lage a seen copy, then times the condition value 0.70): at the use-rate table
for its {3} (the `mana` row, `deaths.ability_use_kind`) the ten never come within the board's
turns on any board, 0; with all your mana spent on it each turn in whole {3}s, from own turn 9:
0.141 / 0.242 / 0.338 (0.099 / 0.169 / 0.237); with the stated half of your mana
(`Board.spare_mana`), from own turn 11 or 12: 0.033 / 0.116 / 0.161 (0.023 / 0.081 / 0.113).
Your mana is the board's measured mana, which counts no mana of Dark Depths itself (it has no
mana ability). Nothing is built: no ruling prices thirty mana of a card's own activations.

(d) **The line holds.** The 72 makers whose activation cost carries a cost word no measured
input prices (`token-value-5/emul.json`) and the three exert makers (Steward of Solidarity,
Pride Sovereign, Basri, Tomorrow's Champion) read main's number in every cell on the three
boards after the slice (0 of 225 cells differ: `part4.txt`).

### The proof on the last code commit (62beadca; e2a47972 rewraps docstrings only)

`p3-62beadca/`, the kit's full dump, verdict `final-verdict.txt` against main 11708156's
baseline: `bodies` moves on 55 cards (part 1's 4, part 2's 32, part 3's 19,
`final-movers.txt`), 32 up and 23 down, and no other value on any card (the removal number on
either side, mana, cards gained, the removal and wipe rows: 0 cells); link facts differ on the
body links of 2,855 cards (the new fields `once_a_round`, `chapter`, `read_ahead` on every body
link; four cards' resolving `spends` / `counter_uses`); lanes 0; the table scan clean (39 rows,
not ok 0). Each part's dump against the commit before moved exactly its cards
(`p1-verdict.txt`: bodies 4; `p2-verdict-vs-p1.txt`: bodies 32; `p3-verdict-vs-p2.txt`: bodies
19). The kit's line: "VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 55 cards;
need pages (Commander board): 121 in order, 121 in values, 0 needs on one side only; need pages
(Historic Brawl board): 69 in order, 69 in values, 0 needs on one side only".

The need pages (`final-topn-commander.txt`, `final-topn-brawl.txt`): every page that reads the
token count changes in its top 10 and top 25, 121 on Commander and 69 on Historic Brawl. On
Commander the top 10s gain Intermediate Chirography, Tombstone Stairwell, Oath of Liliana and
Vren, the Relentless (121 pages each), Octomancer and Thalisse, Reverent Medium (92), Angelic
Accord and First Response (87), and lose Elspeth, Sun's Champion, Chandra, Acolyte of Flame,
Tevesh Szat, Doom of Fools and Conqueror's Pledge (92 each), Symbiotic Wurm and Torsten,
Founder of Benalia (87), Necrotic Hex (86), Chandra, Flamecaller (63) and others fewer. On
Historic Brawl the top 10s gain Vren and Oath of Liliana (69), The Raven Man (57), and lose
Ajani, Nacatl Pariah (59), Greed's Gambit (54), Chandra, Acolyte of Flame (50). The token top 40
(`top40-vs-main.txt`): on Commander 29 of the 32 step makers enter it and 29 leave (Deranged
Hermit, Siege-Gang Lieutenant, Throne of Empires, Increasing Devotion ...); on Brawl 16 enter
and 16 leave. Most of what enters is a condition about this turn read on every player's turn
or a count of this turn's events read as one: the question handed back.

CI's checks (`ci-e2a47972.txt`) and the standing checks (`standing-checks-e2a47972.txt`: a/b
PASS 40, c PASS) pass on e2a47972. The tables are unchanged: DRAW 13 rows (eleven blocked),
MANA 2 (one blocked), DEATH 8 (six blocked), USES 3 (two blocked), BODY 13 (twelve blocked).

### Held, and the questions handed back

- THE STEP TRIGGERS THAT ASK ABOUT THIS TURN (answered by the owner's ruling of 2026-12-11
  and built by fix round 1, below). 14 of the 32 read a condition about the turn
  ("if you gained 4 or more life this turn", "if a planeswalker entered the battlefield under
  your control this turn") at the one condition value on every player's turn; most can hold
  only rarely on another player's turn. Built as G46 and ONE-VALUE give them; they take most
  of the new top-10 places (Intermediate Chirography 2.810 → 11.241, Oath of Liliana 2.661 →
  10.642, Angelic Accord 2.385 → 9.541). Vren, Thalisse and Octomancer read a count of this
  turn's events as one token a use on every turn (Vren 2.578 → 10.311). For the coordinator:
  whether the owner should see these before the scoring run, as N102 showed him.
- THE FIVE HELD STEP TRIGGERS (part 2): Ophiomancer and Pest Rescuer 1.905 against 6.990,
  Keeper of the Accord 1.804 against 5.413, Séance 2.385 against 8.957, Elenda and Azor 1.960
  against 7.840 on Commander.
- THE SHARED ORDER, a supply cap before the turns of the round: `impact.uses_by_turn` caps a
  repeating link's uses by its supply (`paced`) and then multiplies by `_turns`, so a step
  trigger of every player's turn that spends a supply is capped per turn of the round, not
  over the game: Elenda and Azor here, any such removal link there.
- READ AHEAD (part 3): three Sagas held at their arrival, the backlog's question to the owner.
- SENTINEL DISPATCH ("At the beginning of the first upkeep", a Conspiracy legal nowhere) is
  typed by phase as each upkeep: 4.267 → 16.176; a `misparsed_shapes` row to write.
- TRIBUTE TO HOROBI's "Each opponent creates a 1/1 black Rat Rogue creature token" is two body
  links counted as yours (the shared `reads.instruction_player` names the opponents,
  `probe-3.txt`; `deaths.makes_creature_tokens` reads the token's `owner` alone): an older
  misread, unchanged by this slice (its chapters I and II; chapter I is its best link).

### Fix round 1: a "this turn" condition counts on your own turn only (0ae9f1f2, 49502dd7)

The owner's ruling of 2026-12-11 ("A 'this turn' condition on an every-turn token maker counts
on your own turn only, until measured", by picker: "Own turn only, until measured"), which
completes G46: "A step trigger of every player's turn with NO condition is counted on each of
those turns (...). One whose condition asks what happened 'this turn' by the controller's doing
(...), and one whose amount counts this turn's events (Vren, the Relentless; Thalisse, Reverent
Medium), keeps the once-a-round reading at the one condition value". Refused: the flat value on
every turn; holding every maker at once a round. Outputs in
`~/mtg/tuner-work/cause-graph/impact/token-value-6/fix1/`.

**The class, by structure** (`bodies._held_once_a_round`, the existing `BodyLink.once_a_round`
hold, read only where the step comes round on every player's or each opponent's turn): the
record's open condition at the token instruction asks `action_this_turn` (`Condition.asks`), or
the link's counted amount does (the new `BodyLink.count_asks`, `terms.amount_asks`: the groups a
condition's quantity takes, read on the token's `count`), or, by the coordinator's G114 on the
round's hand-back, an instruction of the ability targets a filter that asks something of this
turn (`bodies._targets_this_turn`: `terms.THIS_TURN_PROPERTIES`, phase's eleven `...ThisTurn`
filter properties, among `reads.filter_predicates` of the target; 49502dd7). On the whole bulk (`kind_scan.py`,
`kind-scan.txt`) the kind's open conditions on token instructions are 66, over `SpellsCast`,
`LifeGainedThisTurn`, `ZoneChangeCountThisTurn`, `BattlefieldEntriesThisTurn`,
`AttackedThisTurn`, `LifeLost`, `CardsDiscardedThisTurn`, `DescendedThisTurn`,
`SacrificedThisTurn`, `CounterAddedThisTurn`, `CardsDrawnThisTurn`, `DamageDealtThisTurn` and
an "instead" or "or" over them; on an every-turn step there are 14 cards and seven shapes:
life gained this turn (Angelic Accord, Crested Sunmare, Gwaihir, Greatest of the Eagles, Ob
Nixilis, the Ascended, Regal Bloodlord, Resplendent Angel, Valkyrie Harbinger), a card to a zone
this turn (Intermediate Chirography's modified creature died, Raphael, Fiendish Savior's
creature card to your graveyard), a planeswalker entered (Oath of Liliana), cards drawn (Lyra,
Tolarian Archangel), a card discarded by any player (The Raven Man), a counter put on the card
(Fractal Tender), and life lost LAST turn (First Response: phase's `LifeLost` with `window:
LastTurn`, which the kind's table holds beside `CardsDrawnLastTurn`; it is the one token maker
on the bulk whose tree reads the last turn). The counted amounts that ask the kind on an
every-turn step: Vren, the Relentless (`ZoneChangeCountThisTurn`), Thalisse, Reverent Medium
(`TokensCreatedThisTurn`) and Elenda and Azor (`CardsDrawnThisTurn`, already held). The
target rule reaches one every-turn token link on the bulk (all 37 cards with such a link read
before and after, `every-turn-pre.txt`, `every-turn-b.txt`): Octomancer ("create a token that's
a copy of target creature token that entered the battlefield this turn", `EnteredThisTurn`).

**Back at main's numbers, cell for cell on the three boards** (`movers-f1.txt`,
`movers-f1b.txt`): the 14 conditioned makers, Vren and Thalisse, and Octomancer (1.614 / 2.453 /
2.411; 9.645 on Commander as part 2 built it), among them Oath of Liliana 2.016 / 2.299 / 2.661
(limited / Brawl / Commander; 10.642 on Commander as part 2 built it), Angelic Accord 1.563 /
2.011 / 2.385 (9.541), Intermediate Chirography 2.178 / 2.489 / 2.810 (11.241; its enters
trigger's Inkling, its other link, has no condition and is a one-shot, unchanged), Vren 1.925 /
2.725 / 2.578 (10.311), Thalisse 1.614 / 2.452 / 2.411 (9.645); each equals its hand value at
once a round (`hand_f1.py`, `hand-f1.txt`: part 2's formula with one use a round, 0 cells off
by 0.0005 or more).

**Held at once a round, with both numbers** (held / counted on every turn, on Commander; the
coordinator's G114 keeps all three held):

- First Response ("At the beginning of each upkeep, if you lost life last turn, create a 1/1
  white Soldier creature token"): the ruling's reason is the controller's own turn's doings,
  and the last turn before each upkeep is mostly another player's, on which you lose life
  often; the ruling's words do not place it. Held by the same code (the record's kind):
  2.385, 8.957 (limited 1.563 / 2.664, Brawl 2.011 / 3.475).
- Reservoir Kraken ("At the beginning of each combat, if this creature is untapped, any
  opponent may tap an untapped creature they control. If they do, tap this creature and create
  a 1/1 blue Fish"): once tapped it stays so until its controller's untap step (CR 502.3, "the
  active player determines which permanents they control will untap"), so it makes one Fish a
  round at most, and the count on each turn read more than its text can make. Held by
  structure (an open condition that the card is untapped, the record's `Not(SourceIsTapped)`,
  on an ability that taps the card, `bodies._taps_its_card`): 1.804, 7.218 (limited 1.348 /
  2.695, Brawl 1.908 / 3.815).
- Tombstone Stairwell ("At the beginning of each end step and when this enchantment leaves the
  battlefield, destroy all tokens created with this enchantment"): its Zombies do not stay, and
  no number reads that (the token count counts tokens made). Held by structure (a repeatable
  leave link of the card's own, at a step, reach all, narrowed to tokens alone, yours among
  them, `bodies._its_tokens_leave` over `deaths.leave_links`): 3.408, 12.796 (limited 2.233 /
  3.806, Brawl 2.873 / 4.964).

**Not reached by the ruling, read as part 2 built them:**

- Ginger, Queen of Sweets ("if you're the monarch", `your_resources`; kept so by G114): a
  state, not this turn's doings, that holds alike on every turn; the text can make a
  Gingerbrute each upkeep while you are the monarch: 5.655 at the one condition value.
- Dreampod Druid ("if this creature is enchanted", `the_card`): a state of the card no use
  changes: 7.321.
- The unconditioned makers keep the every-turn count: Verdant Force, Koma, Cosmos Serpent,
  Beledros Witherbloom, Verdant Kraken 7.697; Tendershoot Dryad and Illustrious Wanderglyph
  8.785; Dragon Broodmother and Wolverine Riders 8.078.
- Ophiomancer, Pest Rescuer, Keeper of the Accord, Séance and Elenda and Azor stay held (part
  2).

**What still moves by part 2**: 13 cards, all up, each equal to its hand value
(`hand-f1.txt`; the ten largest on Commander, limited / Brawl / Commander):

| card | main | after |
|---|---|---|
| Sentinel Dispatch (legal nowhere; phase's "each upkeep", the backlog) | 2.332 / 3.850 / 4.267 | 3.986 / 6.828 / 16.176 |
| Illustrious Wanderglyph, Tendershoot Dryad | 1.614 / 2.452 / 2.411 | 2.537 / 4.105 / 8.785 |
| Dragon Broodmother, Wolverine Riders, The Cobra King (legal nowhere) | 1.283 / 2.155 / 2.226 | 2.003 / 3.574 / 8.078 |
| Beledros Witherbloom, Koma, Cosmos Serpent, Verdant Force, Verdant Kraken, Koma and Toski, Compleated (legal nowhere) | 1.310 / 1.929 / 2.130 | 2.040 / 3.172 / 7.697 |
| Dreampod Druid | 1.940 / 2.269 / 1.991 | 3.297 / 3.905 / 7.321 |
| Ginger, Queen of Sweets | 0.898 / 1.509 / 1.558 | 1.402 / 2.502 / 5.655 |

**The proof** (`fix1b-49502dd7/`, the kit's full dump of the last code commit; `verdict-b.txt`
against main 11708156's baseline): `bodies` moves on 36 cards (part 1's 4, part 3's 19, these
13) and no other value; link facts differ on the body links of 2,855 cards (the fields
`once_a_round`, `chapter`, `read_ahead`, `count_asks` on every body link, and part 1's resolving
facts); lanes 0; the table scan clean (39 rows, not ok 0). The kit's line: "VERDICT: TUNER-READ
VALUES MOVED (scoring run needed): bodies on 36 cards; need pages (Commander board): 121 in
order, 121 in values, 0 needs on one side only; need pages (Historic Brawl board): 69 in order,
69 in values, 0 needs on one side only". Against part 3 (62beadca) exactly the 19 cards above
move, each to main's value (`fix1-0ae9f1f2/`, `verdict.txt`: 18; `verdict-b-vs-a.txt`:
Octomancer alone between the two code commits).

The need pages against main (`topn-b-commander.txt`, `topn-b-brawl.txt`): on Commander 92 pages
change in their top 10 and 121 in their top 25 (part 2 alone: 121 and 121). The top 10s gain
Illustrious Wanderglyph, Koma, Cosmos Serpent, Tendershoot Dryad, Wolverine Riders and Dragon
Broodmother (92 pages each), Beledros Witherbloom (87) and Verdant Force (1), and lose Elspeth,
Sun's Champion and Chandra, Acolyte of Flame (92), Torsten, Founder of Benalia and Symbiotic
Wurm (87), Necrotic Hex (86), Chandra, Flamecaller (63), Possessed Portal (23) and others on six
pages or fewer. On Historic Brawl 50 pages change in their top 10 (part 2: 69) and 69 in their
top 25: the top 10s gain Tendershoot Dryad (50) and lose Ajani, Nacatl Pariah (35) and L'Rell,
Fierce Visionary (14). The token top 40 against main (`top40-b-vs-main.txt`): on Commander 10
enter (Beledros Witherbloom, Dragon Broodmother, Dreampod Druid, Ginger, Queen of Sweets,
Illustrious Wanderglyph, Koma, Cosmos Serpent, Tendershoot Dryad, Verdant Force, Verdant Kraken,
Wolverine Riders) and 10 leave (Alien Invasion, Breeding Pit, Concord with the Kami, Deep
Forest Hermit, Deranged Hermit, Helm of the Host, Promise of Bunrei, Stensia Uprising, The
Fantasticar, Thelonite Hermit); on Brawl 5 enter (Beledros Witherbloom, Koma, Cosmos Serpent,
Tendershoot Dryad, Verdant Force, Verdant Kraken) and 5 leave (Cubwarden, Devils' Playground,
Hornet Queen, Mass Production, Myr Battlesphere).

Tests (`test_links_token_count.py`): Octomancer at main's value on the three boards, and its
every-turn value when the hold is turned off (dropping the target rule fails all three);
Angelic Accord, Vren, Thalisse and First Response at
main's value with `once_a_round` and the amount's `count_asks`, and their every-turn value
when the hold is turned off; Reservoir Kraken and Tombstone Stairwell beside the five held;
Verdant Force at the every-turn value. Dropping the "this turn" hold fails four; dropping the
Kraken and Stairwell holds fails two. The snapshot gains First Response, Reservoir Kraken and
Tombstone Stairwell. CI's checks and the standing checks pass on 0ae9f1f2
(`ci-0ae9f1f2.txt`, `standing-checks-0ae9f1f2.txt`: a/b PASS 40, KNOWN FAIL 0, FAIL 0; c PASS)
and on the docs commit after 49502dd7 (`ci-fix1b.txt`, `standing-checks-fix1b.txt`). The tables are unchanged.

### What the review left (2026-12-11)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-token-value-6.md`) worked
its hand values before reading the builders' (the players of a round times the turns out,
less the arrival turn's share at the step: equal on all three boards for all 13 risers:
Verdant Force 2.130 to 7.697 on Commander, 3.172 on Brawl, 2.040 on limited), found the
token count alone moving, on 36 cards (4, 13 and 19 by part), every other value equal on
all 35,447 cards and the lanes unchanged, every token counted on another player's turn the
controller's by its card's text (a "that player creates" card reads none: Rite of the
Raging Storm, Goblin Spymaster), every hold stated by structure with each held card equal
to main in every cell, the 72 unmeasured-cost makers and the three exert makers equal to
main, and each of six mutations failing named tests. Corrections to the text: Brawl's
value for Octomancer and Thalisse is 2.452 (made above). On the coordinator's G114: the
hold of First Response is the coordinator's own, kept on the ruling's reason at main's
value; the owner's words ("this turn", what the controller did) do not place "if you lost
life last turn". For the owner, numbers only, nothing decided: Ginger, Queen of Sweets
("if you're the monarch") and Dreampod Druid ("if this creature is enchanted") count on
every turn at the one condition value, 5.655 and 7.321 on Commander against 1.558 and 1.991
at once a round: right by the one-value ruling and within what their texts can make, but
Dreampod Druid, a two-mana creature that needs an Aura, now ranks above Elspeth, Sun's
Champion and enters 92 Commander top 25s; Ophiomancer and Pest Rescuer (1.905 held, 6.990
every turn) and Keeper of the Accord (1.804, 5.413) are held on the builder's judgement
(a board condition the maker's own tokens end); Octomancer reads main's 2.411 with no
condition, where its target read as a condition would give 1.688. Older misreads this
slice did not cause (the backlog): Verdant Embrace, Predatory Advantage, Regna, the
Redeemer and Spiny Starfish have no token link and read 0; Age of Ultron and Sins of the
Father read "for each opponent" as one token; Sentinel Dispatch (legal nowhere) is a
"first upkeep" trigger phase types as every upkeep.
