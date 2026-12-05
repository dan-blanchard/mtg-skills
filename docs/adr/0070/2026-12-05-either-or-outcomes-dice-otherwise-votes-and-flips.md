## Amendment, 2026-12-05: either/or outcomes: dice, "otherwise", votes and coin flips, weighed

The design's slices S4 to S7 (`~/mtg/tuner-work/cause-graph/drafts/design-b9-outcomes.md`,
section 5), after the shared fact and weighing and each arm's own link (the amendments
"either/or outcomes: the shared fact and the shared weighing" and "either/or outcomes: each
arm its own link, and a random mode"). Proofs and scripts:
`~/mtg/tuner-work/cause-graph/impact/outcomes-s4-s7/` (one folder a dump, named by the commit
as built; `verdict-<sha>-vs-<sha>.txt` each against the commit before; `item0/` the
measurement). Commits as built: a3df4b24 S4, 3da4368e S5, d2a92bab S6, 9887faec S7, 398e446d
the simplify pass.

**The rulings** (quoted from the owner's rulings as the digest records them):

- R13 (2026-12-02): "exclusive outcomes of one ability are weighed by chance, never added (...)
  an "instead" or "otherwise" the arm its condition gives at that condition's (...) value and
  the other arm at the rest of it; a vote (...) at its smaller outcome", carried to every
  number by "a ruling reaches its reason" ("A ruling reaches every case that shares its
  reason").
- G56 (2026-12-04): "A coin flip reads one half in every number." (CR 705.1: "equal likelihood
  that either side lands face up".) "The 0.70 stays for a condition whose chance nobody knows,
  winning a clash among them." (CR 701.30d fixes no chance.)
- The vote (the seventh grilling): "A vote reads its smaller outcome in every number when there
  is more than one opponent; on a two-player board it reads the outcome the controller can
  force with their own vote and the card's stated tie rule, and the smaller outcome where the
  card states none." G45: "A vote is read by the vote ruling alone (...) It is not also
  "another player decides"". Settled by rulings already made: it reads its smaller outcome in
  EACH number on a board with more than one opponent.
- The wipe row: "the wipe row is judged per use of the ability (the weighed sweep arms of one
  ability added before the line is asked)".
- A die: each row "means "If the result was in this range, [effect]."" (CR 706.3a), "the die
  must have N equally likely outcomes" (706.1a): a row at the share of the die's faces it
  covers; a modified die or more than one die at its smaller outcome (R13).
- Left as built: "Fiery Gambit's flips until a loss (row L9 stays)"; Crooked Scales is ONE flip.

### 1. The measurement, before anything was built

`item0/measure.py` emulates the rulings in memory on main 78b13d30, independently of the build
(its own copy of the weighing), over every card whose counted removal, mana or card-draw link
carries a die, "otherwise", vote, flip or "if you win" `branch` (`item0/pop.py`: 105 cards) and
the uncovered cards, on limited / Brawl / Commander. With no kind weighed it reproduces the
code on every card and value (0 differences). Tables in full: `item0/tables.txt`; each link's
reading: `item0/probe-links.txt`; texts (`kit/card.sh`): `item0/texts.txt`; rules
(`rules-lookup`): `item0/rules.txt`. Moved numbers on Commander (removal of the opponents'
creatures unless marked):

| kind | cards of the kind | movers (Commander, today to ruled) | rows crossed |
|---|---|---|---|
| die | 25 | Thunderwave 5.817 to 2.659; Myrkul's Edict 1.884 to 1.425; Comet, Stellar Pup 0.763 to 0.254; Earth-Cult Elemental 0.723 to 0.464; Power of Persuasion 0.790 to 0.750; Strategy, Schmategy* 3.717 to 0.620; mana: "Name Sticker" Goblin 3.785 to 3.154, Hoarding Ogre 2.135 to 1.139, Journey to the Lost City 3.211 to 1.445, Treasure Chest 0.834 to 0.334, Jack-in-the-Mox* 5.173 to 4.311, Druid of the Emerald Grove 4.298 to 2.149; yours: Loathsome Troll 0.518 to 0.492, Urza's Science Fair Project* | Comet leaves Commander's removal row; Myrkul's Edict Commander's wipe row |
| otherwise | 54 | Fraying Line 2.298 to 0.985; Gravelighter 1.374 to 0.589; mana: Brood Birthing 1.821 to 2.081; yours: Mistbreath Elder 2.687 to 2.227, Tunnel of Love* | Fraying Line leaves every wipe row |
| vote | 7 | Magister of Worth 6.841 to 0 (1.672 and 1.627 kept on limited and Brawl); Coercive Portal 3.070 to 0; Bite of the Black Rose 2.537 to 0; Tyrant's Choice 1.884 to 0; cards (limited / Brawl): Plea for Power 0 to 2.103 / 2.185, Coercive Portal 0 to 1.494 / 1.986, Sail into the West 1.402 / 1.457 to 2.778 / 2.825, Galadriel, Elven-Queen 0 to 0.524 / 0.561 | removal row: Bite and Tyrant's Choice leave all three, Magister Commander's; wipe row: Bite and Coercive Portal leave all three, Magister and Tyrant's Choice Commander's |
| flip | 19 | Boompile 2.872 to 2.052; Volatile Rig 2.433 to 1.738; Puppet's Verdict 2.712 to 2.909; Crooked Scales 0.524 to 0.374; Plasma Caster 0.562 to 0.401; Winter Sky 0.964 to 0.689; Creepy Doll 0.283 to 0.202; Mogg Assassin 0.401 to 0.725; Goblin Bangchuckers, Kaboomist (yours); Kerblam! Warehouse*, Mana Screw* | Mogg Assassin enters Commander's removal row; Crooked Scales, Plasma Caster, Kerblam!* leave it; Crooked Scales and Creepy Doll leave limited's; Boompile leaves Brawl's wipe row, Volatile Rig Brawl's and Commander's |

\* legal nowhere. Judged per use, Puppet's Verdict stays in Brawl's wipe row (0.656 + 0.329 =
0.985 a use against 0.75), where the design's per-link reading had it leave.

The uncovered cards (the record holds no outcome for their either/or; today's reading kept, on
Commander): Six-Sided Die (no counted link), Breeches, the Blastmaker (0.587, removal row),
Plasma Caster's lost flip (its 1 damage, 0.356 at its condition), Vault 11: Voter's Dilemma
(4.928, both rows), Scattering Stroke (mana 0.842), Crooked Scales's lost flip and Goblin
Archaeologist's (no link), Goblin Assassin (1.063) and Rakdos, the Showstopper (4.789) under
DEATH L16b.

### 2. Where it lives

- `impact.WEIGHED` names the kinds the removal number weighs (a mode chosen at random, a die,
  an "otherwise", a vote, a coin flip) and `mana_impact.WEIGHED` the mana number's (the same
  but a mode chosen at random: Typhoid Mary, Fractured's "you choose one instead" phase
  drops). Every reading of a use multiplies the arm's chance (`impact.outcomes_chance`, read by
  `impact._chance` and `mana_impact.link_mana`): a row the faces it covers of N, a flip's side a
  half, an "otherwise" arm the rest of its condition's value, a vote 1. `outcomes.arm_chance`
  reads 1 for an outcome no share is read for (a vote, a modified die), where `combine` takes
  the smaller.
- `impact.outcomes_weighed` (S3's `_random_modes_added`, generalised; both numbers) takes the
  links of each ability with such an outcome as one use (`impact.use_value`: `outcomes.combine`,
  the arms of a group added, each worth taken as it is, `reads_its_share`, now in a conditioned
  group too; links that resolve together the best).
- The wipe row (`labels.sweeps_for_a_row`) is judged per use: the ability's sweeps and its
  removal links in a weighed outcome are one use, their `card_per_use` taken together by
  `impact.use_value` before the line is asked; an ability with no weighed outcome reads its best
  sweep, as before.
- The vote: `outcomes.forced_arm`, with the board's `opponents` through `combine` (the removal,
  mana and card-draw numbers): on one opponent, where each player votes and a tie gives a named
  choice, that choice (the controller votes for it: the same vote is more votes, another a
  tie); otherwise the smaller.
- "Otherwise": `terms.weighed_otherwise`, the record's view: an "otherwise" arm the record holds
  as an outcome carries neither its flipped "if" nor the "if you do" it is the rest of
  (`open_conditions`, `after_is_condition`, `cast_elsewhere`); a parked "Otherwise" the record
  holds no outcome for keeps its condition (DRAW L33b).
- The count-once ceiling: a kind's chance is no condition for it (no ruling says so). A
  repeating ability reads its repeating reading times its chance: Boompile's "{T}: Flip a coin"
  reads 4.104 opposing creatures repeating on Commander at no chance, 0.5 x 4.104 = 2.052 (it
  read min(once, 0.70 x repeating) = 0.70 x 4.104 = 2.872, the repeating reading the smaller);
  Mogg Assassin's win, 0.725 repeating, 0.3625 (it read 0.70 x once 0.5726 = 0.401); an
  "otherwise" arm the same at the rest (Fraying Line's upkeep exile, 0.30 x its repeating
  reading, capped by the creatures ever there: 0.985); a die's row or a vote's outcome likewise
  (Hoarding Ogre's attack trigger at each row's share).

### 3. Per slice

- **S4, a die's rows** (a3df4b24; verdict against main `verdict-a3df4b24-vs-main.txt`): movers
  exactly the die cards, every value on limited / Brawl / Commander: Thunderwave 1.906 / 1.314 /
  5.817 to 1.026 / 0.763 / 2.659 (yours 1.129 / 0.977 / 1.238 to 0.818 / 0.730 / 0.913); Comet,
  Stellar Pup 0.630 / 0.716 / 0.763 to 0.210 / 0.239 / 0.254 (yours 0.689 / 0.783 / 0.834 to 0.230 /
  0.261 / 0.278); Myrkul's Edict Commander 1.884 to 1.425 (limited and Brawl 0.789 / 0.803, each
  row one opponent's creature); Earth-Cult Elemental 0.239 / 0.286 / 0.723 to 0.153 / 0.189 / 0.464
  (yours 0.594 / 0.736 / 0.826 to 0.267 / 0.331 / 0.372); Power of Persuasion 0.725 / 0.729 / 0.790
  to 0.688 / 0.693 / 0.750; Strategy, Schmategy*; mana: "Name Sticker" Goblin 3.516 / 3.679 /
  3.785 to 2.930 / 3.066 / 3.154, Hoarding Ogre 1.478 / 2.371 / 2.135 to 0.788 / 1.265 / 1.139,
  Journey to the Lost City 1.994 / 2.572 / 3.211 to 0.897 / 1.158 / 1.445, Treasure Chest 0.689 /
  0.783 / 0.834 to 0.276 / 0.313 / 0.334, Jack-in-the-Mox*. Hand values: each row's own reading
  times its share (Thunderwave 0.45 x 3.837 + 0.5 x 1.284 + 0.05 x 5.817 = 2.659). Rows: Comet
  leaves Commander's removal row, Myrkul's Edict its wipe row (one use 0.45 x 1.0 + 0.55 x
  2.178 = 1.648 against 2). Link facts: one card (Druid of the Emerald Grove's search). No row
  gone.
- **S5, "otherwise"** (3da4368e): Fraying Line 0.621 / 0.596 / 2.298 to 0.266 / 0.255 / 0.985
  (yours 0.810 / 0.842 / 1.275 to 0.347 / 0.361 / 0.546), leaving every wipe row; Gravelighter
  0.586 / 0.613 / 1.374 to 0.251 / 0.263 / 0.589 (yours 0.631 to 0.270 on Commander); Brood
  Birthing's mana 1.643 / 1.707 / 1.821 to 1.877 / 1.951 / 2.081 (1.821 + 0.30 x 0.867); Tunnel of
  Love*. Row gone: DRAW L5. With the view it applies on 18 card-draw links and turns none on the
  bulk: every link it read sits in an "otherwise" the record holds, so the view gives its
  reading; it held nothing else. Archdruid's Charm keeps its land (3.851 on Commander), the
  deciding put's condition not taken (its searcher's free pick), the hand arm worth no mana.
- **S6, votes** (d2a92bab): Magister of Worth Commander 6.841 to 0 (yours 2.256 to 0), limited
  and Brawl unchanged; Coercive Portal 0.821 / 0.767 / 3.070 to 0 (yours 1.071 / 1.083 / 1.704 to
  0); Bite of the Black Rose 1.040 / 0.899 / 2.537 to 0; Tyrant's Choice 0.789 / 0.803 / 1.884 to
  0; cards gained as in section 1, Sail into the West's Commander 1.599 unchanged. Rows as in
  section 1. No row gone; no link fact moved.
- **S7, coin flips** (9887faec): Boompile 0.776 / 0.745 / 2.872 to 0.554 / 0.532 / 2.052 (yours
  1.013 / 1.052 / 1.594 to 0.723 / 0.751 / 1.138); Volatile Rig 0.835 / 0.682 / 2.433 to 0.597 /
  0.487 / 1.738; Puppet's Verdict 0.820 / 0.641 / 2.712 to 0.880 / 0.688 / 2.909 (0.5 x 3.874 + 0.5
  x 1.943); Crooked Scales 0.206 / 0.259 / 0.524 to 0.147 / 0.185 / 0.374; Plasma Caster 0.532 /
  0.506 / 0.562 to 0.380 / 0.362 / 0.401 (its lost flip's damage, in no outcome, 0.356); Winter
  Sky 0.336 / 0.350 / 0.964 to 0.240 / 0.250 / 0.689; Creepy Doll 0.181 / 0.293 / 0.283 to 0.129 /
  0.209 / 0.202; Mogg Assassin 0.332 / 0.383 / 0.401 to 0.261 / 0.274 / 0.362 (yours 0.363 / 0.461
  / 0.438 to 0.301 / 0.431 / 0.371); Goblin Bangchuckers 0.317 to 0.227 (yours 0.899 to 0.816);
  Kerblam! Warehouse*, Mana Screw*. Rows: Crooked Scales leaves limited's and Commander's removal
  rows, Plasma Caster and Kerblam!* Commander's, Creepy Doll limited's; Boompile leaves Brawl's
  wipe row, Volatile Rig Brawl's and Commander's. Rows gone: MANA L5 (it turned The Gold Saucer
  and Mana Screw*, now weighed at the half; The Gold Saucer's mana number is 0 with the row and
  without it); DEATH L5 narrowed to an "if you win" whose chance nobody knows (19 cards to 6: Fire
  Juggler, Fiery Gambit, Ringskipper, Mirror March, Spring Cleaning, Eye to Eye*): a clash keeps
  the one condition value there. DEATH L16b stays, blocked: the record still types Goblin
  Assassin's flip with no outcome. The last slice's flip movers: Mogg Assassin moves to its half
  (yours 0.371, theirs held, below); Goblin Kaboomist's and Bangchuckers' lost flips damage the
  card itself and stay whole (below).

### 4. Held, and left on today's reading

- A search whose found lands arrive by moves in more than one arm takes no arm
  (`mana._deciding_put`): Druid of the Emerald Grove ("10—19 | Put one of those cards onto the
  battlefield tapped (...) 20+ | Put those cards onto the battlefield tapped"): its one link
  stands for the 10—19 land; weighed it would read 2.149 on Commander where the text gives about
  0.5 x 4.298 + 0.05 x two lands (2.58); it keeps 4.298 until each move is a link of its own.
- A link of the card itself reads the whole card a use and no chance of a use, as it reads no
  condition (`impact.per_use`): its arms are not weighed. Loathsome Troll (yours 0.518; 0.492
  weighed), Mistbreath Elder (2.687; 2.227 weighed: its "otherwise" returns the card), Goblin
  Kaboomist (1.018; 0.698 weighed), Goblin Bangchuckers' lost flip (0.816; 0.512 weighed),
  Urza's Science Fair Project*. Weighing them is the self-leave reading's change, not the
  weighing's.
- A coin flip whose arms take creatures of different sides is not added (`impact.
  _chooser_unread`): Mogg Assassin ("You choose target creature an opponent controls, and that
  opponent chooses target creature"): the record holds no chooser for the loss's target, the
  opponent's pick, so added it would read 0.725 on Commander and enter the removal row; held, the
  better arm at its half, 0.362, the win alone by the text.
- Kinds that do not occur among counted removal or mana links: a vote among more than two
  choices or whose tie rule names no one outcome, a modified die or several dice, several flips
  at once.

### What the whole of it moved

The kit's full dump of the docs commit 53823d03 (its source tree the simplify pass's but the
legacy docstring) against main's baseline (`verdict-final-vs-main.txt`): numbers move on 33
cards, exactly the cards above (removal of the opponents' creatures 22, of yours 17, mana 7,
cards gained 4; the removal row 8 cards, the wipe row 8); lanes 0 changed; the table scan 55
rows, all ok (DRAW 19, MANA 11, DEATH 23, USES 2); link facts on 22 cards, the die, otherwise
and flip cards only (conditions dropped by the view and the narrowed row, their count-once
word with them, and Druid of the Emerald Grove's search's `branch`). Need pages
(`topn-commander.txt`, `topn-brawl.txt`, ranks 1 to 12 of the three most changed pages in
`top12-commander.txt`, `top12-brawl.txt`): on Commander no page changes its top 10; 65 of 505
reorder their top 25 (52 "creatures that dies", 11 "leaves", 2 of the commander's toughness
change), two swapping a card (Bite of the Black Rose out; Choking Miasma, Eyeblight Massacre in).
On Historic Brawl 52 of 344 pages change their top 10, every one by Comet, Stellar Pup leaving
it (its 4-or-5 row at a third), Greed's Gambit or Hidden Stockpile entering; 54 reorder their
top 25, none changing its members.
