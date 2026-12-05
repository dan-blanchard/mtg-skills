## Amendment, 2026-12-06: record fixes, part two: eight one-card gaps in the record

Rows of `links.legacy` blocked by a one-card gap in the terms record (the table step's plan,
phase B, line B6, and the record's own gaps the plan's section 1 names). Each fix closes one
gap in the record's build (and the shared reads it calls), one commit each, and deletes the
rows that then turn nothing the text does not say. Proofs with the proof kit over every card
the bulk holds (35,454), outputs in `~/mtg/tuner-work/cause-graph/impact/record-fixes-2/`
(one `noneeds` dump per commit, `verdict-<sha>.txt` against the commit before, main's baseline
`kit/baselines/4d42e52a…` for the first; the probes in `probe/`). Card texts are the
repository's own lookups (`kit/card.sh`, `cards-*.txt`); rules are `rules-lookup` on the
2026-06-19 rules file (`rules.txt`).

### The rulings used (quoted from the rulings digest, `drafts/rulings-digest.md`)

- ONE-VALUE: "Every condition in every per-card number reads ONE value, 0.70, whoever's the
  condition is: the controller's own (...), another player's choice (a loss an opponent may
  decline, `opponent_decides`), a state of the game, a count, a flip (...)" / "A choice the
  controller makes ("you may") is NOT a condition: an optional effect reads as
  unconditional."
- G48: "An event's qualifier keeps the condition value until the event's rate reads it".
- G55: "A conditional repeating use reads the smaller of once and the condition value times
  its repeating reading".
- G58: "On your own side, "a permanent of your choice" is a creature every time. (...) an
  "unless [you do something else]" of the controller's own is the controller's option,
  declined (CR 118.12a (...))."
- G59: "A page that watches ANY creature dying reads each player's share on its own, and adds
  them."
- G60: "A granting condition on the card's own state is an ordinary condition."
- The table step's B1-3 (its amendment, "The rule"): a decider who may be the controller and is
  the instruction's own player "is the share's player: on the controller's share the
  controller's own option, no condition; on another player's share another player's
  decision."

### Fix 1: a Ring-bearer chosen is a condition, not a mode chosen as the permanent entered

CR 701.54a: "Each time the Ring tempts you, choose a creature you control. That creature
becomes your Ring-bearer until another creature becomes your Ring-bearer or another player
gains control of it." CR 603.4: "A triggered ability may read "When/Whenever/At [trigger
event], if [condition], [effect]." (...) This rule is referred to as the "intervening 'if'
clause" rule." The choice is made as the Ring tempts, not as the permanent entered, so the
record no longer files it as a free choice (`terms.MODE_AS_ENTERED` holds the chosen label
alone). `ChoseOtherRingBearer` is a condition of the game's (`target_or_event`): Galadriel of
Lothlórien's "Whenever the Ring tempts you, if you chose a creature other than Galadriel as
your Ring-bearer, scry 3." and Gandalf, Friend of the Shire's "..., draw a card." hold it, as
DRAW L12b gave it them. `ChoseRingBearer`, on Call of the Ring's "Whenever you choose a
creature as your Ring-bearer", is its trigger's event (`terms.TRIGGER_EVENT_CONDITIONS`); its
qualifier keeps the condition value by DRAW L48 (G48), which now turns 37 cards (36). Aragorn,
Company Leader and Faramir, Field Commander hold the condition in their records and have no
link that reads it. DRAW L12b is deleted. Verdict against main's baseline
(`verdict-3f590932.txt`): numbers none, link facts none, lanes 0, scan clean.

### Fix 2: a label another player chooses in the ability is their decision

"When you set this scheme in motion, target opponent chooses self or others. If that player
chooses self, the player sacrifices two creatures of their choice. If the player chooses
others, each of your other opponents sacrifices a creature of their choice." (Feed the
Machine; its ruling: "The targeted player may choose "self" even if they can't perform the
resulting action."). The record filed the label as the controller's mode chosen as the
permanent entered. Where the ability itself has an opponent choose the label (phase's `Choose`
with a `chooser` naming an opponent: the shared read `reads.chooser_tag` over
`reads.OPPONENT_CHOOSERS`, which `draws._chooser` now reads too), the instructions it gates
hold `Choice("label", "another")` and that player's decision (`Decider` how `chooses`):
another player's choice, the one condition value by ONE-VALUE, as the row's condition was
(`impact._chance` reads both at `Board.conditional`). DEATH L12c is deleted. Link facts on
exactly its two cards, Feed the Machine and May Civilization Collapse (both legal nowhere):
`conditional` and `own_condition` True to False, `certain` True to False, the word "a
condition" to "an opponent's choice"; no number (`verdict-ef8b48bc.txt`). Surrender Your
Thoughts and The Fate of the Flammable hold the same record and no link. A Siege's label
stays the controller's free choice.

### Fix 3: a guessed outcome is a condition of the guessing player's

"(...) an opponent guesses which number you chose, then you reveal the number you chose. If
they guessed wrong, they lose life equal to the number they guessed and you draw a card. If
they guessed right, sacrifice this enchantment." (The Toymaker's Trap). The record kept
phase's `Guessed` outcome unplaced; it now holds it as a condition another player's guess
settles (`terms._guessed`, read by the `EffectOutcome` signal's `Guessed` variant; asks
`random_or_revealed`, whose `another`). The two arms exclude each other, but the record holds
no `Outcome` for them, so no number weighs them as one: each arm reads its condition, as DRAW
L28 and DEATH L28 had it (the weighing of exclusive outcomes is another slice's). Both rows are
deleted. The Seventh Doctor's "If they guessed wrong, you may cast it without paying its mana
cost" gains the condition in its record; no link reads that instruction. Verdict
(`verdict-c60e02b8.txt`): nothing moved.

### Fix 4: an ability's own condition the record cannot place is carried

"If damage would be dealt to Outfitted Jouster while it's equipped, prevent that damage. When
damage is prevented this way, sacrifice an Equipment attached to Outfitted Jouster." CR
615.1a: "Effects that use the word "prevent" are prevention effects." phase names the
replacement's condition only by its text (`OnlyIfStatic`); the record kept it in the ability's
`unplaced` and carried it to none of its instructions. It is now also held as a condition the
record does not read (`terms._unplaced_held`: asks `unread`, placed where the ability puts
it), carried as every condition of the ability is. DEATH L28b is deleted (the Jouster's
sacrifice reads the condition as the row gave it).

The same carry reaches every ability whose own condition phase names only by its text
(`probe/unplaced-cands.txt`, 254 cards probed before the dump). Movers, each a condition by
the rulings, the one condition value:

| card | text | ruling | Commander before / after |
|---|---|---|---|
| Kosei, Penitent Warlord | "As long as Kosei is enchanted, equipped, and has a counter on it, Kosei has "Whenever Kosei deals combat damage to an opponent, you draw that many cards (...)"" | G60 | 0.856 / 0.599 cards (× 0.70; limited 0.795 / 0.557, Brawl 0.832 / 0.583) |
| Honored Hierarch | "As long as this creature is renowned, it has vigilance and "{T}: Add one mana of any color."" | G60, G55 | 3.500 / 0.511 mana (the ceiling: once at 0.70, 0.70 × 0.7306, the number's own one use; limited 2.945 / 0.484, Brawl 3.146 / 0.501) |
| Learned Learner (legal nowhere) | "As long as you have a maximum hand size other than 7, Learned Learner has "{T}: Draw a card."" | ONE-VALUE (a state of the game) | 0.891 / 0.624 cards |

Worldknit (legal nowhere) moves a mana link fact. A static toughness reduction under such a
condition keeps no condition behind the new row DEATH L28c, blocked: the record cannot say
what a condition it does not place asks, so it cannot tell a state of the game from DEATH
L32b's shape (what the creature is or does) or L32c's (whose turn). Tahngarth's Rage
("Enchanted creature gets +3/+0 as long as it's attacking. Otherwise, it gets -2/-1."), a
question for the owner: is its "Otherwise" -2/-1, which applies on every turn the creature
does not attack, a condition (theirs 0.361 on Commander) or none (0.516, kept)? Homarid's
"-1/-1 as long as there is exactly one tide counter on this creature" (G60 would read it a
condition, a link fact and no number) is held with it: neither moves. Verdict (`verdict-5b3e73af.txt`): the
three numbers above, link facts on those four cards, lanes 0, scan clean.

### Fix 5: the opponent who picked what a parked clause reaches decides it

"{T}: Target opponent chooses any number of creatures they control. During that player's next
turn, the chosen creatures attack if able, and other creatures can't attack. At the beginning
of that turn's end step, destroy each of the chosen creatures that didn't attack this turn."
(Oracle en-Vec; its ruling: "the target player chooses which creatures will attack on their
next turn."). The record held no decider for the parked destruction. The shared read
`reads.picked_by_an_opponent` (a clause phase left unparsed, the recovery's `Mass` subject, no
sacrifice of theirs, after an earlier choice of an opponent's permanents,
`reads.opponent_chose_before`, moved from `deaths._an_opponent_chose`) now names that opponent
the decider (`Decider` how `chooses`); the removal links read the same read for their reach.
DEATH L16d is deleted; nothing moved (`verdict-972f0f7c.txt`).

### Fix 6: "its controller may" is the controller of the object the ability targets

"Choose another target creature. Its controller may exile it with an aegis counter on it."
(Livio, Oathsworn Sentinel); "Whenever this creature attacks, choose up to one target nonland
permanent. Its controller may sacrifice it. If they don't, this creature deals 5 damage to
that player." (Star Athlete). CR 701.21a: "A player can't sacrifice something that isn't a
permanent, or something that's a permanent they don't control." The record wrote the "may" as
the controller's own. It now names the controller of the object the ability targets
(`terms._Builder._object_controller` over `reads.root_target_filter` and
`reads.filter_controller_side`; the actor read `reads.its_controllers`, shared with
`legacy.may_by_its_controller`): `target_controller` where that object may be yours, aligned,
so the share's reading applies (B1-3); none where the ability targets nothing (Gorbag of Minas
Morgul's "you may sacrifice it" of the creature its trigger watches, which the first build of
the fix read as another player's and the simplify commit corrected). DEATH L17b is deleted.
DEATH L17 is narrowed to an object the parse names as the controller's own: Disorienting
Choice's "choose up to one target artifact or enchantment that player controls. (...) its
controller may exile it", whose filter phase writes as `controller: You` (a link fact; it
needs a `misparsed_shapes` row).

On the controller's own share the option is theirs, no condition (B1-3; G58; G59 for the "any"
side). Movers, your side only (the opponents' side and the removal rows do not move):

| card | Commander yours before / after | hand |
|---|---|---|
| Livio, Oathsworn Sentinel | 0.508 / 0.726 (limited 0.442 / 0.632, Brawl 0.580 / 0.829) | the reading before over 0.70 |
| Star Athlete | 1.339 / 1.666 (1.200 / 1.457, 1.337 / 1.765) | the blitz sacrifice 0.9013 (unchanged) + the target sacrifice at its attack trigger's uses 0.7645 (the number's own pieces, `probe/f6-pieces.txt`) |
| Pillar Tombs of Aku | 0.423 / 2.385 (0.393 / 1.498, 0.328 / 1.530); "any" 0.766 / 2.729 | your own upkeep's "may", a creature every time (G58), at each of your upkeeps it is out, 2.5735 uses capped by your creatures (the number's own pieces); "any" adds another player's share, 0.3437 (G59) |

Verdict (`verdict-30ae6867.txt`): numbers on exactly those three cards, your side. The
`test_links_terms_deciders` pins that held the reading before are updated in the commit.

### Fix 7: an "or" of the zones an ability works from is its zone fact

"{2}{W}: Return Skyblade's Boon to its owner's hand. Activate only if Skyblade's Boon is on
the battlefield or in your graveyard." CR 113.6b: "An ability that states which zones it
functions in functions only from those zones." The shared read `reads.is_zone_fact` settled
one such zone but held an "or" open; it now settles an `Or` of `SourceInZone` among whose zones
are all the ability is otherwise known to work from (`reads._either_zone`). DEATH L3b is
deleted. The same read settles an eminence trigger's "if ~ is in the command zone or on the
battlefield" (thirteen cards write such an "or"): Sidar Jabari of Zhalfir's "Eminence —
Whenever you attack with one or more Knights, if Sidar Jabari is in the command zone or on the
battlefield, draw a card, then discard a card." loses the one condition value, 0.147 / 0.210
cards on Commander (limited 0.131 / 0.187, Brawl 0.140 / 0.200: the reading before over
0.70); link facts of Hex, Kellan's Companion and Inalla, Archmage Ritualist
(`verdict-f8542a70.txt`).

### Fix 8, stopped: phase's `up_to` where the text has none (MANA L10)

The record takes an "up to" option from phase's effect-level `up_to`. For the 19 cards of MANA
L10, by their texts: a "you may" on 8 (Bounty of Skemfar, also "up to one"; Eivor,
Wolf-Kissed; Elvish Rejuvenator; Freestrider Lookout; Ignis Scientia; Kaslem's Stonetree;
Shigeki, Jukai Visionary; Silverback Elder); an "up to" on 5 (Cartographer's Survey, Expand the
Sphere, Mind Roots, Patron of the Moon, Worldsoul's Rage); "any number" on 4 (Choco, Seeker of
Paradise; Famished Worldsire; Through the Forest Gate; Wrenn and Seven's 0: CR 107.1c, "that
player may choose any positive number or zero"); none on 2 (Cavalier of Thorns; Hit It!, whose
ruling reads "If there is at least one land card among the top five cards of your library,
you must put one onto the battlefield."). The row reads all 19 as no option (wrong on 17); the
record reads all 19 as optional (wrong on 2). phase types the two shapes field for field alike
(a `Dig` with `up_to: true`; Cavalier of Thorns and Elvish Rejuvenator differ only in `reveal`
and where the rest go), so the record cannot take an option only from the text without
reading the description: it needs a `misparsed_shapes` row, outside this slice, and the fix is
stopped. `mana_impact.chooses` reads `optional` only as a floor (a use worth no less than
declining it leaves, which is nothing for a land put onto the battlefield): with the row
deleted every one of the 19 cards' mana numbers is unchanged on the three boards and only
`optional` turns (`probe/f8-with.jsonl`, `f8-without.jsonl`). A question for the owner: delete
MANA L10 now (17 links right, Cavalier of Thorns' and Hit It!'s wrong, no number moves) or
keep it until the `misparsed_shapes` row?

### The simplify pass

One reviewer over the combined source diff (quality only): the actor read lives once
(`reads.its_controllers`); the picked read runs only on a clause phase left unparsed;
`terms._label_deciders` and `terms._unplaced_held` take what they need. Skipped as minor: a
per-tree cache for `_label_choice` (rare: only `ChosenLabelIs`), the second scan
`deaths._recovered_link` makes through `opponent_chose_before` (kept for one shared
definition).

### The proof

Per commit, against the commit before (`verdict-<sha>.txt`, `noneeds` dumps; `facts-<sha>.txt`
and `pool-<sha>.txt` list every difference): fix 1 (3f590932, against main's baseline) and fix
3 (c60e02b8) and fix 5 (972f0f7c) moved nothing; fix 2 (ef8b48bc) link facts on its two cards;
fix 4 (5b3e73af) numbers on Kosei, Penitent Warlord, Learned Learner and Honored Hierarch,
link facts on those and Worldknit; fix 6 (30ae6867) your side on Livio, Oathsworn Sentinel,
Star Athlete and Pillar Tombs of Aku, and Gorbag of Minas Morgul's link facts, which the
simplify commit (befa972c, `verdict-befa972c-vs-f8542a70.txt`: numbers none, link facts on
Gorbag alone) put back; fix 7 (f8542a70) Sidar Jabari of Zhalfir's card draw, link facts on it,
Hex, Kellan's Companion and Inalla, Archmage Ritualist. Lanes 0 and the table scan clean on
every commit.

The full dump of befa972c against main's baseline (`verdict-final.txt`): numbers moved on
exactly the seven cards above (card draw: Kosei, Learned Learner, Sidar Jabari; mana: Honored
Hierarch; your side: Livio, Star Athlete, Pillar Tombs of Aku); link facts on nine cards (Feed
the Machine, Hex, Honored Hierarch, Inalla, Kosei, Learned Learner, May Civilization Collapse,
Sidar Jabari, Worldknit; the share-built facts of fix 6 are not in the no-share dump); lanes 0;
the Historic Brawl need pages unchanged; the Commander pages change on 285 needs, none in its
top 10, 116 in its top 25 (`topn-final.txt`): Pillar Tombs of Aku enters the top 25 of 116
pages ("the commander dying" 90, "creatures that dies" 21, "creatures that sacrificed" 4,
"creatures that exploited" 1), Jaya Ballard, Task Mage leaves 111. VERDICT: "TUNER-READ VALUES
MOVED (scoring run needed): yours on 3 cards; need pages (Commander board): 285 in order, 285
in values". No removal or wipe row answer moved.

CI's checks on befa972c (`tools/ci.sh`, `ci-befa972c.txt`: ruff, format, `ty` clean; mtg-utils
14,295 passed, every skill's suite passed) and the standing checks
(`standing-checks-befa972c.txt`: a/b PASS 40, c PASS) pass.

### The tables, and what the slice leaves

The tables as the code has them: DRAW 15 rows (eight blocked), MANA 11 (nine blocked), DEATH
18 (fourteen blocked), USES 2 (one blocked).

Left, each a question for the owner with both numbers or a gap outside the record's build:
DEATH L28c (Tahngarth's Rage, 0.516 kept or 0.361 as a condition, theirs on Commander); DEATH
L17 (Disorienting Choice's target, a `misparsed_shapes` row); MANA L10 (a `misparsed_shapes`
row, or delete it now: no number moves); the "any" side of a decider who may be the
controller reads another player's share where the link is not each player's (Livio's "any"
0.508 below its your side 0.726), as built in the table step's B1-3; the hand values of Star
Athlete's and Pillar Tombs of Aku's your side rest on the removal number's own uses and cap
(`probe/f6-pieces.txt`), not a hand count of the board's turns.
