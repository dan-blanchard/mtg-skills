## Amendment, 2026-12-11: the token count, slice 5: the costs already ruled (a self-supplied cost is a delay; measured shares)

The token count (`impact.bodies`) read no cost of an activated token ability beyond its mana
and its tap. This slice builds only the cost readings that rest on the owner's own rulings or
on measured inputs: an activation cost's creatures through the shared creature cap (no number
moves), a cost the card supplies itself as a delay (G85), and the measured shares of turns an
Equipment has a carrier and other creatures are there to tap. It does NOT touch an activation
cost no measured input prices (the owner's "THE TOKEN COUNT'S UNMEASURED COSTS: MEASURE
FIRST", 2026-12-10: those cards read exactly what main reads, proved below), reads no
count-once word beyond "a condition" and has no one-use cap (the owner's rulings of 2026-12-08
and 2026-12-09), and keeps exert's reading (G88: `exert_is_cost=True`).

Outputs in `~/mtg/tuner-work/cause-graph/impact/token-value-5/`: the census of every token
maker's units and use facts (`census.py`, `census-main.jsonl`, `census-p1.jsonl`,
`census-p2b.jsonl`), the probes' movers (`movers.py`, `movers-p1.txt`, `movers-p2b.txt`), the
hand values (`hand.py` / `hand-p1.txt`, `hand2.py` / `hand-p2.txt`), part 2's split
(`split2.py`, `split-p2.txt`), part 3's emulation (`emul_patch.py`, `emul_run.py`,
`emul.json`, `emul-table.txt`), card texts from `kit/card.sh` (`texts-*.txt`), rules from
`rules-lookup` on the 2026-06-19 rules file (`rules.txt`), and the kit's dumps and verdicts per
commit (`p0-2a18e9bc/`, `p1-f6688a97/`, `p2-33732e66/`). Main is 84d536c4 (baseline
`kit/baselines/59655180…`). Every number is Commander's unless a board is named.

### The rulings (quoted from the rulings digest)

- G85 (the owner's, 2026-12-07; G90 withdrawn, "All three, as first ruled"): "a cost a card
  supplies itself (its own counters, its own tokens, its own energy) reads as a DELAY, not a
  chance".
- "THE TOKEN COUNT'S UNMEASURED COSTS: MEASURE FIRST" (the owner's, 2026-12-10): "NOTHING
  about those cards is built until then. What IS built meanwhile, being his own earlier ruling
  (G85) and measured inputs: a cost the card supplies itself is a delay (...) and the measured
  shares for an Equipment's carrier and other creatures to tap".
- CREATURE-COST: a plain creature of yours given up is priced by your supply.
- G88, which rate: "The token count (`bodies`) keeps its present reading".

The rules (`rules-lookup`): CR 107.14, "To pay {E}, a player removes one energy counter from
themselves"; CR 118.3, "A player can't pay a cost without having the necessary resources to pay
it fully"; CR 500.1, each phase "takes place every turn"; CR 301.5a, "The creature an Equipment
is attached to is called the "equipped creature.""; CR 702.6a, "Equip [cost]" means "[Cost]:
Attach this permanent to target creature you control. Activate only as a sorcery."

### Part 0: an activation cost's creatures (2a18e9bc)

A body link's `sacrifices` adds the creatures an activated ability's cost sacrifices
(`deaths.creatures_sacrificed`, the one owner of an activation cost's creatures, read through
`deaths.unit_use_facts`) to those the record gives up as it resolves, as the removal and
card-draw links add them (`draws._tree_links`); `impact.bodies` caps a repeating maker's uses by
the creatures you have and that arrive through the shared `impact.paced` (CREATURE-COST). 18
body links on 17 cards gain the fact (Bloodsoaked Altar, Tooth and Claw, Goblin Warrens,
Retrofitter Foundry's two). The cap binds on no measured board, so no number moves on any
card: the kit's dump against main's baseline (`p0-verdict.txt`) moves no value and changes
the body facts of 17 cards. Test: Tooth and Claw ("Sacrifice two creatures: Create a 3/1 red
Beast creature token named Carnivore."), 1.1638 on Commander as before, one Carnivore on a
board of two creatures and none arriving.

### Part 1: a cost the card supplies itself is a delay (f6688a97)

A body link carries its activated ability's `counter_uses` (`deaths.counter_uses` through
`deaths.unit_use_facts`, the removal and card-draw links' fact), and `impact.bodies` reads the
card's own refill (`deaths.own_refill`, a `supplies.Refill`: its own counters, tokens of a
kind it makes, its own energy, made by a trigger the board rates) through the pieces the
other numbers use: `use_turns`' `refill` (the use waits, copy by copy, for the turn the refill
first pays it, `refill_wait`) and `paced`'s `counter_bound` (the uses it pays for while the
copy is out). `impact.refill_of` now takes a body link too. The counters a card enters with
(the other branch of `counter_uses`: 11 token makers, Pentavus, Triskelavus, Spike Breeder,
Marath ...) are carried as a fact and NOT read: no ruling in the brief builds them for the
token count.

The movers (`movers-p1.txt`; the dump `p1-f6688a97`, verdict `p1-verdict.txt` against part 0:
bodies on these 18 cards and nothing else): 18 cards, all down, 17 Commander-legal (Cat Oven is
not), every one equal to its hand value to the third decimal on the three boards (`hand.py`,
`hand-p1.txt`: each copy's arrival share x reach x stay, the refill's expected supply turn by
turn, the use rate from the turn it first pays, the smaller of that and the uses the refill
pays for):

| card | refill | limited | Brawl | Commander |
|---|---|---|---|---|
| Golem Foundry | a charge counter on each artifact spell you cast, three a Golem | 0.984 → 0.014 | 1.122 → 0.028 | 1.298 → 0.038 |
| Architect of the Untamed | {E} on each landfall, eight a Beast | 0.776 → 0 | 1.022 → 0 | 0.930 → 0 |
| Thallid, Utopia Mycon | a spore counter each upkeep, three a Saproling | 1.160 → 0.453 | 1.190 → 0.444 | 1.014 → 0.312 |
| Deathspore Thallid, Elvish Farmer, Mycologist, Thallid Shell-Dweller, Vitaspore Thallid | the same, mana value 2 | 0.946 → 0.310 | 1.107 → 0.387 | 0.971 → 0.287 |
| Psychotrope Thallid, Thallid Devourer, Thallid Germinator | the same, mana value 3 | 0.776 → 0.205 | 1.022 → 0.333 | 0.930 → 0.261 |
| Pallid Mycoderm | the same, mana value 4 | 0.658 → 0.144 | 0.931 → 0.281 | 0.880 → 0.231 |
| Savage Thallid | the same, mana value 5 | 0.551 → 0.102 | 0.838 → 0.236 | 0.824 → 0.200 |
| Zektar Shrine Expedition | a quest counter on each landfall, three (and the card) a 7/1 | 0.830 → 0.178 | 0.853 → 0.216 | 0.877 → 0.251 |
| Baku Altar | a ki counter on each Spirit or Arcane spell, one a Spirit | 0.715 → 0.355 | 0.883 → 0.475 | 1.043 → 0.591 |
| Cat Oven (not Commander-legal) | the Food its enters trigger makes, one a Cat | 0.889 → 0.769 | 1.139 → 0.873 | 1.262 → 0.891 |
| Whirler Virtuoso | {E}{E}{E} as it enters, three a Thopter | 0.776 | 1.022 → 0.876 | 0.930 → 0.901 |

What the brief asked to watch:
(a) No mover's refill is the token it makes itself. Utopia Mycon, Pallid Mycoderm and Savage
Thallid sacrifice their Saprolings to another ability ("Sacrifice a Saproling: Add one mana of
any color"), whose cost is not the token link's.
(b) The Thallids: by the text a Saproling comes three upkeeps after each copy arrives and every
third upkeep while it is out (CR 500.1), 0.4363 tokens a seen copy for Thallid on Commander (the
backlog's "0.436"); the number reads 0.3120, because the "other cost" use rate from that turn
(the measured activation table) gives fewer uses and `paced` takes the smaller, as the removal
number reads Thorn Thallid (costs, part three). The text's own ceiling is 0.436; the number is
the shared reading.
(c) Golem Foundry's and Baku Altar's refill comes at the narrow cast-trigger rate
(`cast_trigger/narrow`: 0.3093 a turn out, 0.192 in the arrival round), measured on limited
(thin: 19 card-sets) and carried to Brawl and Commander, the rate the card-draw and removal
numbers already read for a narrow cast trigger (the `cast:` branch of `impact.refill_paid`): so
followed, and said. No rate is measured for "an artifact spell" in particular; an artifact deck
casts more of them, so 0.038 is low there, a floor made by the pooled narrow rate, as the
removal number's refill cards are read.
(d) Energy makers: Architect of the Untamed (0 on every board: the expected landfalls from its
cast never reach eight within the board's 21 turns; hand 0.0000, the Brawl bound 0.0001) and
Whirler Virtuoso (one Thopter from its three energy) move. Three energy token makers keep
main's reading, their producer being an event the board has no rate for, so `own_refill` gives
none, as in the removal number: Automated Assembly Line ("Whenever one or more artifact
creatures you control deal combat damage to a player, you get {E}"), Phyrexian Ironworks
("Whenever you attack", a player's attack) and Stone Idol Generator ("Whenever a creature you
control attacks").

### Part 2: the measured shares of a carrier and of others to tap (33732e66)

A body link carries its unit's `hosted` (an Equipment's trigger on the creature it equips,
`deaths.event_facts`) and `spends` (`deaths.use_record_facts`' `cost_spends`), and
`impact.bodies` reads, through `impact.paced` and `impact._share` as the removal number reads
them, the share of turns you have a creature to carry the Equipment (`Board.carried`) and the
share of turns other untapped creatures are there to tap (`Board.untapped_others`, the
`"tapped"` spend), each turn's share weighted by that turn's uses. Both shares come from
`Board.your_spread`: measured on limited (E25, 17Lands replays, fit) and on Commander and Brawl
from E24's engine games (rough); the removal number reads them on all three boards, so the
token count follows. What is NOT read (held): the other supplies a cost spends (cards, life,
lands, the graveyard: Bloodsoaked Altar's discard and life), and the equip mana as the turn the
first carrier can come, which the other three numbers read as the link's `start`
(`max(mana value, equip mana)`); see "Questions".

The movers (`movers-p2b.txt`; the dump `p2-33732e66`, verdict `p2-verdict-vs-p1.txt`: bodies on
these 20 cards and nothing else): 20 cards, all down, 19 Commander-legal (Sword of Dungeons &
Dragons is not). Hand values (`hand2.py`, `hand-p2.txt`: main's per-use worth times the turns'
weights and each turn's share from the spread table) equal the number to the fourth decimal:

| card | limited | Brawl | Commander |
|---|---|---|---|
| Andúril, Flame of the West | 1.693 → 1.597 | 1.931 → 1.362 | 2.235 → 1.962 |
| Avacyn's Collar, Fishing Pole | 1.052 → 0.920 | 1.348 → 0.881 | 1.493 → 1.198 |
| Captain's Claws, Gisa's Favorite Shovel, Infested Fleshcutter, Inquisitorial Rosette, Seraphic Greatsword, Staff of Titania | 0.915 → 0.847 | 1.045 → 0.718 | 1.180 → 0.998 |
| Slayer's Plate | 1.008 → 0.950 | 1.150 → 0.811 | 1.330 → 1.168 |
| Sigiled Sword of Valeron, The Spear of Leonidas | 0.847 → 0.798 | 0.966 → 0.681 | 1.117 → 0.981 |
| Fishing Gear, Scepter of Celebration, Sword of Body and Mind, Sword of Dungeons & Dragons, Wand of Orcus | 0.635 → 0.599 | 0.724 → 0.511 | 0.838 → 0.736 |
| Moonsilver Spear | 0.657 → 0.623 | 0.845 → 0.609 | 1.002 → 0.909 |
| Skirsdag High Priest ("Tap two untapped creatures you control") | 0.401 → 0.193 | 0.484 → 0.189 | 0.399 → 0.174 |
| Selesnya Evangel ("Tap an untapped creature you control") | 0.641 → 0.502 | 0.793 → 0.505 | 0.653 → 0.449 |

The Equipment's trigger still carries "a condition" (G73, reaching G51), so it reads the one
condition value AND the carried share, as the removal number reads both on the same link.
Grove of the Guardian (two others tapped, and it sacrifices itself) does not move: a one-shot
reads no share, as in the removal number. The pinned values of Captain's Claws, Gisa's Favorite
Shovel and Avacyn's Collar in the token count's tests move with the share.

### Part 3: what is not built, measured (97cc85cb, tests only)

**The unmeasured costs read main, cell for cell.** By structure, from the link facts: every
card with a body link whose unit is an activated ability with a non-empty
`deaths.use_record_facts(...)["cost_words"]` (the record's unmeasured activation payments in the
count-once whitelist's words): 72 cards (69 Commander-legal). On each of the three boards their
token count after this slice equals main's baseline and the slice's last dump in every cell
(`emul_run.py`, `emul.json`, `emul-table.txt`). The refill makers carry no cost word (the refill
prices the leaf), so this list and part 1's are disjoint.

**The reconciled counts (PROVISIONAL, a scratch emulation, never committed).** `emul_patch.py`
patches a scratch copy of 97cc85cb's source: `BodyLink` gains `cost_words` (the list above), and
`impact._body_routes` reads such a link, where it repeats as read or in its repeating reading,
at the smaller of its one use and its repeating reading, each at the same chance: the removal
number's count-once ceiling for the cost words alone, with no condition added (G85's "one use at
full value"). Nothing else changes; with the flag off the copy reads 97cc85cb exactly.

| | cards | Commander-legal | differ on Commander | differ on any board |
|---|---|---|---|---|
| a token maker's activated ability carries an unpriced cost word | 72 | 69 | 31 (30 CL) | 37 (36 CL) |
| by kind (first match: X, artifact, type, graveyard, taps, else) | | | | |
| an X (a count the cost leaves open) | 3 | 3 | 1 | |
| an artifact sacrificed | 6 | 6 | 3 | |
| a sacrifice naming a type or quality | 15 | 15 | 7 | |
| a card exiled from a graveyard | 14 | 14 | 6 | |
| others' taps (not plain creatures) | 5 | 4 | 0 | |
| anything else (counters it cannot count 13, a discard 4, energy 3, an effect as a cost 3, an exile it cannot type 2, a return, an untap, an unparsed leaf, a reveal) | 29 | 27 | 14 | |

No card goes up. The five largest falls on Commander (now → one use, limited | Brawl |
Commander): Lazotep Quarry 1.161 → 0.669 | 1.694 → 0.767 | 2.129 → 0.834 (a Desert); Drudge
Spell, Night Soil (a creature card exiled from a graveyard), Spawning Pit (counters its own
activated ability puts there), Thopter Foundry (an artifact) 1.049 → 0.830 | 1.228 → 0.853 |
1.424 → 0.877; then Goblin Warrens 3.134 → 2.607, Automated Assembly Line and Ominous Seas
1.371 → 0.877.

Reconciled: the 30 Commander-legal cards that differ on Commander ARE the planner's 30
(`token-costs/plan/s10_reach_by_kind.txt`), the same names. The design's "about 52 (37 down on
Commander)" was read on the design's emulated whole (W, every BODY row deleted before slices 1
to 4 were built and merged), not on today's main; today the count is 37 on any board, 31 on
Commander. Part 1 moved NONE of the planner's 30: a refill prices its leaf, so a part 1 card
carries no cost word. The checker's "about 11 of those 30 supply their own cost" stay in the
question: each refill is held by `deaths.own_refill`'s rules, the removal number's (Titan
Forge's and Spawning Pit's counters and Conversion Chamber's and Retrofitter Foundry's come
from an activated ability of the card; Ominous Seas' and Hoofprints of the Stag's from a draw;
Automated Assembly Line's, Phyrexian Ironworks' and Stone Idol Generator's energy and Magda,
the Hoardmaster's Treasures from an event the board has no rate for (combat damage by your
artifact creatures, a player's attack, any creature's attack, a crime); Drake Hatcher's
"put that many incubation counters" an amount not fixed).

**Exert (3 cards)** keeps its reading (G88, "which rate"): Steward of Solidarity 0.569, Pride
Sovereign 1.265, Basri, Tomorrow's Champion 0.654 on Commander, as main. G88's skipped-untap
reading would give 0.558, 0.938 and 0.491 (the design's Q5, provisional, not re-measured here).

**Dark Depths** ("Dark Depths enters with ten ice counters on it. {3}: Remove an ice counter
from Dark Depths. When Dark Depths has no ice counters on it, sacrifice it. If you do, create
Marit Lage ...") reads 0.623 on Commander (the land's share of copies played at the one
condition value, L48). G85's delay does not reach it: its counters are REMOVED by its own
activated ability, which asks {3} each, and no trigger of the card makes them; the cost of the
token is thirty mana of activations, a delay of the card's own activated cost (the backlog's
words), which no ruling prices. Rough sizes from the board's mana (stated, for the
coordinator only): all your mana from your first turn reaches thirty on own turn 7 (reach
0.924), half of it (the stated `spare_mana` share) on own turn 11 (reach 0.459); nothing is
built.

### The proof on the last code commit (33732e66; 97cc85cb adds tests only)

`p2-33732e66/`, the kit's full dump, verdict `final-verdict.txt` against main 84d536c4's
baseline: `bodies` moves on 38 cards (part 1's 18 and part 2's 20, `final-movers.txt`), all
down, and no other value on any card (the removal number on either side, mana, cards gained,
the removal and wipe rows: 0 cells); link facts differ on the body links of 2,855 cards (the new
fields on every body link; 17 cards' `sacrifices`); lanes 0; the table scan clean (39 rows, not
ok 0). Each part's dump against the commit before moved exactly its cards (`p0-verdict.txt`: no
value; `p1-verdict.txt`: bodies 18; `p2-verdict-vs-p1.txt`: bodies 20). The need pages change in
order on 121 Commander and 69 Historic Brawl pages, none in its top 10 or top 25
(`final-topn-commander.txt`, `final-topn-brawl.txt`); the token top 40s of Commander and Brawl
are unchanged (`top40-vs-main.txt`). The kit's line: "VERDICT: TUNER-READ VALUES MOVED (scoring
run needed): bodies on 38 cards; need pages (Commander board): 121 in order, 121 in values, 0
needs on one side only; need pages (Historic Brawl board): 69 in order, 69 in values, 0 needs on
one side only". CI's checks (`ci-97cc85cb.txt`) and the standing checks
(`standing-checks-97cc85cb.txt`: a/b PASS 40, c PASS) pass on 97cc85cb. The tables are
unchanged: DRAW 13 rows (eleven blocked), MANA 2 (one blocked), DEATH 8 (six blocked), USES 3
(two blocked), BODY 13 (twelve blocked).

### Held, and the questions handed back

- THE EQUIP MANA AS THE FIRST CARRIER'S TURN. The removal, mana and card-draw numbers read an
  Equipment's `hosted` both as the share of turns it has a carrier and as the turn its first
  use can come (`start = max(mana value, equip mana)`); the token count now reads the share
  alone. With the start too (`split-p2.txt`, `hand-p2.txt`): Avacyn's Collar and Fishing Pole
  (mana value 1, equip {2}) 1.198 → 1.188 on Commander, 0.881 → 0.855 on Brawl, 0.920 → 1.008 on
  limited (UP: limited's stay of a two-mana permanent is longer than a one-mana one's, and the
  start reads the card as a two-mana card); Gisa's Favorite Shovel and Seraphic Greatsword
  (mana value 2, equip {4}) 0.998 → 0.909, 0.718 → 0.609, 0.847 → 0.623; Moonsilver Spear,
  Infested Fleshcutter, Inquisitorial Rosette, Staff of Titania, Sigiled Sword of Valeron and
  Scepter of Celebration likewise. It is no measured share, so it is not built.
- THE OTHER SUPPLIES A COST SPENDS (cards, life, lands, the graveyard), priced by measured
  supplies in the other numbers (COST): read as the removal number reads them they would move
  three cards (`emul-spends.txt`, scratch only): Momir Vig, Simic Visionary Avatar ("discard a
  card") 3.104 → 1.476 on Commander (a card legal nowhere), Zombie Infestation 1.371 → 0.740
  (the one Commander-legal mover), Ib Halfheart, Goblin Tactician 1.315 → 0.967 on limited
  only. Not built here; by the review's reading of the owner's COST ruling (a plain discard is
  priced "wherever the card writes it", and "MEASURE FIRST" covers only costs no input
  prices) it can be built without a new question: the next slice.
- THE COUNTERS A CARD ENTERS WITH (Pentavus, Triskelavus, Spike Breeder ...): read as the
  removal number reads them they move no card on any board (`emul-enter.txt`); not built, a
  no-op if turned on.
- G73'S "UNTIL": an Equipment's trigger on its carrier keeps the condition value "until an
  Equipment's carrier is read as a supply" (G73); the carried share is now read beside it, as in
  the removal number. If the share discharges G73's word, Captain's Claws reads 0.998 / 0.70 =
  1.426 on Commander. A question for all four numbers.
- ARCHITECT OF THE UNTAMED reads 0: by the board's expected landfalls its eight energy never
  come within 21 turns. The shared refill reads the expected supply, not its spread, so games
  with more land drops are not credited (as the removal number's refill cards).

### What the review left (2026-12-11)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-token-value-5.md`) worked
its hand values from the board's own inputs before reading the builder's (equal to the dump
to four places on all three boards: the Thallids, Golem Foundry, Baku Altar, Architect of the
Untamed, Zektar Shrine Expedition, Whirler Virtuoso, nine Equipment, Selesnya Evangel,
Skirsdag High Priest), rebuilt the line from structure (the same 72 makers with an unpriced
cost word, 69 Commander-legal, and the three exert makers: each equal to main cell for
cell; no mover among them), found the 2,855 cards' fact differences to be the three new
fields on every body link plus part 0's `sacrifices` on 17 cards, and each of four
mutations failing named tests. What it adds to the text above:

- GOLEM FOUNDRY AND BAKU ALTAR read their refill at the narrow cast-trigger GROUP's rate
  (0.3093 a turn out), measured on limited only, over a population with no artifact, Spirit
  or Arcane filter, and marked `carried` on Brawl and Commander: 1.298 to 0.038 and 1.043 to
  0.591 on Commander. The brief said to hold a refill whose event has no measured rate; the
  builder read that as "say". The coordinator's call (G112, on the reviewer's
  recommendation): the built reading is kept, because it is the one line
  (`deaths._refill_event`: the card's own enters, a step of your turns, landfall, its own
  combat, your own cast as broad or narrow) the removal and card-draw numbers already read
  for Thalia's Geistcaller, Glóin, Dwarven Emissary, Quest for the Holy Relic and Brigone,
  Soldier of Meletis, and holding the two would make a token-count-only exception. For an
  artifact deck 0.038 is a floor: both cards go on the measurement stage's per-event rates.
- ARCHITECT OF THE UNTAMED's 0 is what the board gives (7.82 expected landfalls by turn 20
  against the eight its ability asks; 0.0011 read with the landfall spread); Roil
  Cartographer took the same reading in the removal number (0.007) and the owner accepted
  that slice. Not held.
- PART 0 ALSO REACHES HELD CARDS, with no number moving: 12 of the 17 cards that gain
  `sacrifices` are among the 72 makers with an unpriced cost word (Goblin Warrens,
  Retrofitter Foundry, Skeletal Vampire, Marrow-Gnawer, Homarid Spawning Bed, Geralf,
  Visionary Stitcher, Ooze Garden, Korozda Guildmage, Extricator of Sin, Knight of the Last
  Breath, Pashalik Mons, Weirding Shaman): the shared `deaths.creatures_sacrificed` counts
  their typed sacrifice ("two Goblins", "a Servo", "another nontoken creature") as
  creatures, capped by all your creatures, and the cap never binds (Goblin Warrens on
  limited: 0.604 uses against a cap of 1.86). The owner's line holds.
- G73'S "UNTIL" IS NOT MET BY THE CARRIED SHARE: the figures the owner was shown when he ruled
  G73 already included it (Mask of Memory 0.889 with the share, 1.042 without; Sword of the
  Animist 4.164 with, 4.904 without), so the condition value and the share both apply, in
  the token count as in the other three numbers. The two overlap in substance: a question
  for all four numbers when an Equipment's carrier is measured as a supply.
- THE EQUIP START as the other numbers read it treats a one-mana Equipment as a two-mana card
  for both its arrival and its stay (why Avacyn's Collar would go UP on limited): not to be
  copied into the token count as it stands.
- THE THIRTY Commander-legal makers a one-use reading would move split as 19 truly unpriced
  and 11 self-supplied with no rate on the board (an unrated trigger: Automated Assembly
  Line, Phyrexian Ironworks, Stone Idol Generator, Magda, Brazen Outlaw, Ominous Seas,
  Hoofprints of the Stag; the card's own activated ability: Spawning Pit, Titan Forge,
  Conversion Chamber, Retrofitter Foundry; an amount not fixed: Drake Hatcher); none is a
  measured supply left unread. Ayula's Influence (a land card from the hand) is borderline.

### The owner's decision on the unmeasured costs (2026-12-11)

The measurement the owner had asked for could not be made on limited's replays (the plan
`~/mtg/tuner-work/cause-graph/drafts/plan-token-costs.md`; its independent check
`check-plan-token-costs.md`: do not run: 11 readable makers, 7 and 4 a half against a
minimum of 20; the two readings differ on 4; one use is 0.944 of today's over the 11).
Shown that and the thirty Commander-legal makers above, he decided: "Keep today's reading".
In the token count an activation cost no measured input prices is no count-once reason;
those makers keep repeating at the use-rate table, and they go on the measurement stage's
list (engine games on Commander-like boards). The removal number keeps its one-use reading
for the same costs: the two numbers differ on purpose until measured.
