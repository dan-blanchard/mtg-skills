## Amendment, 2026-12-04: the table step, phase C, part one

Phase C of the table step (`~/mtg/tuner-work/cause-graph/drafts/plan-table-step.md`, section 4)
deletes the rows of `links/legacy.py`'s tables the owner has ruled on, from the smallest effect
up; unlike phase A, each deletion moves per-card numbers. Part one is six slices, one commit
each, each proved against the commit before it on every card the bulk holds (35,454, one an
oracle id) with the proof kit (`~/mtg/tuner-work/cause-graph/impact/kit/`: `dump.sh`,
`verdict.py`; outputs in `~/mtg/tuner-work/cause-graph/impact/table-c1/<commit>/`). Every mover
is named card by card with its number before and after on the limited, Brawl and Commander
boards; each mover's new number is pinned through the public entry against a value worked by
hand from its text (`tests/mtg-utils/test_links_table_step_c.py`), and each deleted row's test
became a test of the record's answer on a real card of the row
(`test_links_legacy.py::test_a_deleted_rows_card_reads_the_record`). Card texts are the
repository's own lookups (`kit/card.sh`); rules are `rules-lookup` on the 2026-06-19 rules file
(`table-c1/rules.txt`). The tables' row counts are those of the branch as rebased onto
main's `a97cb0dc`, where the table step's B1-0 d deleted DEATH L25 (blocked until then), so each
slice's DEATH count is one row and one blocked row fewer than its first proof stated.

### C1: a condition gates what its sentence says (row deleted: MANA L7g)

**The ruling** (the amendment "a condition is read where the text puts it"): "A condition gates
what its sentence says it gates (...) a condition gates the clause it opens and what that clause
goes on to do in the same sentence, and no more." CR 608.2c: "The controller of the spell or
ability follows its instructions in the order written." L7g read a condition on a clause after
the link's own instruction as gating the link (the mana family's chain walk reads the chain to
the first instruction of its own verbs, and a reveal-until is none); the record places the
condition on the clause it opens, so the row goes.

**What moved**: Recross the Paths alone ("Reveal cards from the top of your library until you
reveal a land card. Put that card onto the battlefield and the rest on the bottom of your library
in any order. Clash with an opponent. If you win, return Recross the Paths to its owner's
hand."): its land's mana link is no longer `conditional`, and its `mana_made` rises by 1/0.70,
2.347 / 2.726 / 3.295 to 3.352 / 3.895 / 4.707 on the limited, Brawl and Commander boards (the
plan's 3.295 to 4.707 on Commander). By hand: one land put onto the battlefield untapped, once,
on the turn the sorcery is cast, worth one mana each later turn it stays; on Commander, 0.0933 x
8.454 + 0.0909 x 7.462 + 0.1143 x 6.469 + 0.1200 x 5.593 + ... = 4.707 (the per-turn inputs in
`table-c1/probe-c1-worktree.txt`). The mana number has no reader outside `_analysis/links/`, so
nothing the tuner reads moved: no removal number, row answer, lane or label (the need pages
were not dumped for this slice, which touches only the mana links). The tables hold DRAW 23
rows, MANA 23, DEATH 26, USES 2.

### C2: the controller's own "you may" is no condition (no row deleted: DEATH L17c stays, blocked)

**The ruling** ("one value for every condition", 2026-12-02): "A choice the controller makes
("you may") is NOT a condition: an optional effect reads as unconditional." L17c read the
controller's own punisher option ("you may sacrifice ... If you don't, ...") as another
player's decision (the link not `certain`, so the removal number took the condition value and
held the repeating trigger to one use, "an opponent's choice"); the record reads the
controller's "you may", no other player's decision.

**Why the row stays.** Deleted, it moves one number, Devouring Sugarmaw's ("At the beginning of
your upkeep, you may sacrifice an artifact, enchantment, or token. If you don't, tap this
creature."; a nontoken Creature — Horror whose adventure, Have for Dinner, makes a Human token
and a Food), the removal number on your side, 0.320 / 0.434 / 0.425 to 1.173 / 1.882 / 1.695 on
the limited, Brawl and Commander boards (the plan's 0.425 to 1.695; Yawgmoth Demon, the row's
other card, "At the beginning of your upkeep, you may sacrifice an artifact. If you don't, tap
this creature and it deals 2 damage to you.", moves no number: its link reads no creature
(`creature` False, `types` Artifact), though by its text an artifact creature can be sacrificed,
the opposite of how Sugarmaw's "token" is read: the same missing narrowing for the kinds of
permanent a sacrifice names; this sentence corrected by the fix round). Worked by hand
(`table-c1/probe_leave.py`, `probe-c2-before.txt`, `probe-c2-after.txt`): after, the trigger
goes off at each of your upkeeps the card is out (Commander: 0.0847 + 0.2073 + 0.2525 + 0.2553
+ 0.2302 + 0.1872 + 0.1495 + ... = 1.695 uses), and each use takes one creature of yours with
certainty (`impact.per_use` 1.000 on every turn), capped by every creature you have over the
game (5.566 on Commander: 2.730 on the battlefield and 2.836 arriving over its 2.578 turns
out); before, the trigger counted once (0.607 uses, the share of games that reach its first
upkeep), each use at the condition value: 0.607 x 0.70 = 0.425. The new value takes a creature at every upkeep because the link holds
no narrowing for "an artifact, enchantment, or token" (`narrowed` is empty; its `types` name
artifact, enchantment and permanent) and `per_use` counts the card itself among the creatures
of yours a use can take (its `out`: on the turns a creature card of yours is out, one of your
creatures is there), though a nontoken Horror is none of the three. By the text a creature of
yours leaves only when the controller picks an artifact or enchantment creature or a creature
token, and the controller may pick a noncreature one (the Food). That value cannot be justified
from the card's text, so, as the brief for this part requires, the row is not deleted: it is
back, with a `blocked_by` naming the gap (the link reads no narrowing for the kinds of permanent
a sacrifice names, and the number counts the card itself), and the gap is pinned by
`test_the_removal_rows_a_gap_blocks`. Nothing moved: the commit changes no code a fact or a
number reads. The tables hold DRAW 23 rows, MANA 23, DEATH 26 (fifteen blocked), USES 2.

### C4: a free decline is no condition (row deleted: MANA L7d)

**The ruling** (the amendment "a condition is read where the text puts it", fix round 1,
2026-12-02): "An "if you don't" after the controller's own free option is no condition (the
owner's ruling, "No condition: a free choice")." L7d read such an "if you don't" on the unit's
clause chain as a condition of every link the unit delivers; the record reads it as none
(`reads.free_decline`), so the row goes.

**What moved**: the plan's two cards, in `conditional` and the count-once word "a condition"
that reads it, and their `mana_made`, each up by 1/0.70 on the limited, Brawl and Commander
boards. Vaan, Street Thief ("Whenever one or more Scouts, Pirates, and/or Rogues you control
deal combat damage to a player, exile the top card of that player's library. You may cast it.
If you don't, create a Treasure token."): 0.586 / 0.613 / 0.631 to 0.837 / 0.876 / 0.901 (the
plan's 0.631 to 0.901); by hand, a Treasure, one mana once, made once (the trigger's event has
no measured rate) in the share of games reaching each turn after the 3-drop arrives: on
Commander 0.0866 + 0.2082 + 0.1212 + 0.0988 + ... = 0.901. Kellan, the Kid ("... you may cast a
permanent spell with equal or lesser mana value from your hand without paying its mana cost. If
you don't, you may put a land card from your hand onto the battlefield."): 0.466 / 0.530 /
0.536 to 0.666 / 0.757 / 0.766 (the plan's 0.536 to 0.766); by hand, a land played early, the
share of the turn a spare land is in hand times its mana over the turns counted: on Commander
0.0866 x 1.799 + 0.2082 x 1.423 + 0.1212 x 1.015 + 0.0988 x 0.682 + ... = 0.766 (the per-turn
inputs in `table-c1/probe-c1-worktree.txt`). The land's own "you may" is an option, no
condition. Nothing the tuner reads moved (the mana number has no reader outside
`_analysis/links/`). The tables hold DRAW 23 rows, MANA 22, DEATH 26, USES 2.

### C7: a static's or a granted trigger's own condition on a state of the game (rows deleted: MANA L39, DEATH L32 by its state shape; split: DEATH L32b, L32c stay)

**The ruling** ("one value for every condition"): "Every condition in every per-card number
reads ONE value, 0.70, whoever's the condition is: the controller's own (...), another player's
choice (...), a state of the game, a count, a flip, a creature of yours given up." MANA L39 read
a granted trigger from its body with its own intervening "if" unread; DEATH L32 built every
static toughness reduction with no condition at all.

**First, the measure** (`table-c1/probe_c7.py`, `probe-c7-measure.txt`, on the tree before the
slice). L32's 13 cards hold three shapes, told apart by what the record's condition on the
static asks (`terms.Condition.asks`); no link of them carries a `narrowed` today:

- a state of the game (`your_board`, `your_resources`): Precipitous Drop ("Enchanted creature
  gets -2/-2. It gets -5/-5 instead as long as you've completed a dungeon."), Patriarch's Desire
  ("Threshold — Enchanted creature gets an additional +2/-2 as long as there are seven or more
  cards in your graveyard."), and Goham, Halam, Ruham, Sulam and Zanam Djinn ("This creature
  gets -2/-2 as long as black is the most common color among all permanents or is tied for most
  common."). The ruling's condition: the row for them is deleted.
- a characteristic of the creature the card is put on (`target_or_event`, phase's
  `RecipientMatchesFilter`): Clutch of Undeath ("Enchanted creature gets +3/+3 as long as it's a
  Zombie. Otherwise, it gets -3/-3."), Gift of Fangs (a Vampire), Nyx Infusion (an
  enchantment), Phyrexian Boon (black) and Serra's Boon ("Enchanted creature gets +1/+2 as long
  as it's white. Otherwise, it gets -2/-1."). The caster picks the creature, so the "otherwise"
  says what the creature it shrinks is: a narrowing. On Commander, theirs / yours, today (no
  condition), as a condition, and as a narrowing (the link narrowed to the creature the
  "otherwise" names: `Non:Zombie`, `Non:Vampire`, `Non:Enchantment`, `NotColor:Black`,
  `NotColor:White`): Clutch of Undeath 0.701 / 0.698, 0.491 / 0.489, 0.701 / 0.683; Gift of
  Fangs 0.665 / 0.612, 0.465 / 0.428, 0.665 / 0.595; Nyx Infusion 0.649 / 0.597, 0.454 / 0.418,
  0.649 / 0.583; Phyrexian Boon 0.649 / 0.597, 0.454 / 0.418, 0.649 / 0.519; Serra's Boon 0.504
  / 0.421, 0.353 / 0.295, 0.504 / 0.353 (the three boards in `probe-c7-measure.txt`). Read as a
  narrowing their number barely moves on the opponents' side (a timed Aura is aimed at a
  creature it can shrink) and moves on yours by the share of your creatures that are not of the
  kind; read as a condition it falls by 0.70 on both. That is the plan's B7 question (one owner
  for one text: `narrowed` or the condition, as Hydroblast's L8b), so this shape stays as
  **L32b**, `blocked_by` naming it.
- whose turn it is (`turn_or_phase`): Vibrating Sphere ("During your turn, creatures you
  control get +2/+0. During turns other than yours, creatures you control get -0/-2."). The
  brief for this part named it a state of the game; its -0/-2 applies on every turn that is not
  its controller's, with certainty, and the record files it with timing, which the owner's
  latest rulings read as no condition for an activation restriction ("one on timing is none",
  "four more rulings for the table step"). The slice's ruling does not plainly cover it, and
  read as a condition its number (your side 1.507 / 2.113 / 2.205 to 0.547 / 0.684 / 0.654, the
  count-once ceiling holding it to one use: `probe-c7-left-rows.txt`) is not what its text
  does, so it stays as **L32c**, for the owner.

**What moved** (DEATH L32's state shape and MANA L39): two numbers. Guild Artisan ("Commander
creatures you own have "Whenever this creature attacks a player, if no opponent has more life
than that player, you create two Treasure tokens.""): `mana_made` 1.660 / 1.707 / 1.755 to
1.162 / 1.195 / 1.228 (the plan's 1.755 to 1.228): two Treasures, counted once (a granted
ability), now at the condition value: on Commander 0.70 x 2 x (0.0226 + 0.1845 + 0.1086 + ...)
= 0.70 x 2 x 0.8773 = 1.228 (`probe-c7-artisan.txt`). Precipitous Drop: its -5/-5 now reads the
condition value and the -2/-2 none, and the removal number takes the better arm (it does not
weigh exclusive outcomes), now the -2/-2: theirs 0.731 / 0.736 / 0.784 to 0.547 / 0.619 /
0.649, yours 0.801 / 0.806 / 0.839 to 0.624 / 0.682 / 0.597 (the plan's yours 0.839 to 0.597);
on Commander theirs, 0.8691 uses (the Aura on the creature it is aimed at, once, in the share of
seen copies cast) x 0.7462 (the creatures a -2/-2 takes there) = 0.649, against the -5/-5's
0.8691 x 0.70 x 0.9028 = 0.549 (`probe-c7-drop-theirs.txt`, `probe-c7-drop.txt`). That value is
below the weighed reading (0.743 theirs, 0.767 yours on Commander, the owner's ruling G57) and
further from it than main's: the fix round below holds the shape back as DEATH L32d, and the card
reads main's values again. Patriarch's Desire and the five Djinns turn `conditional` (and the
count-once word "a condition") with no number moving. Patriarch's Desire's two reductions add up
("Enchanted creature gets +2/-2. Threshold — Enchanted creature gets an additional +2/-2 as long
as there are seven or more cards in your graveyard."): they are no exclusive arms, but the number
keeps the larger of two -2 links under one key and never reads the -4 under threshold, an
under-read older than this slice, so the threshold link's condition moves nothing. A Djinn's
-2/-2 on itself reads the same either way because `impact.per_use` returns a certain death for
a link on the card itself before reading its size or condition (the backlog, by the fix round).
Row crossings: none (the plan's "Serra's Boon
leaves Commander's removal row" belongs to the characteristic shape, which stays: by
`probe-c7-left-rows.txt` it would leave it at 0.353 as a condition). Of the plan's "8 down", this
slice keeps Guild Artisan and Precipitous Drop; Clutch of Undeath, Gift of Fangs, Nyx Infusion,
Phyrexian Boon and Serra's Boon stay behind L32b, and Vibrating Sphere behind L32c. The proof
(`table-c1/verdict-C7-vs-C4.txt`): numbers moved on Guild Artisan (mana) and Precipitous Drop
(theirs, yours) alone; link facts on the eight cards above alone, in `conditional` and the
count-once word; no lane, label or wait; every row's recount equal to its stated cards. The
commander need pages (against main's, `needs-C7.txt`: C1, C2 and C4 moved no leave or death
link, which is all the pages read): no page changes in its top 10 or top 25; Precipitous Drop's
per-card value changes on the 283 pages that list it, below their top 25, shifting the cards
between its old and new place by one on 278 of them. The tables hold DRAW 23 rows, MANA 21,
DEATH 27 (sixteen blocked), USES 2.

### C8: a mode chosen as the card enters is a free choice (rows deleted: DRAW L12, MANA L12, DEATH L12 but its new L12c)

**The ruling** ("rulings for the table step", 2026-12-04, G19): "A mode chosen as the permanent
enters (...) is covered by the earlier ruling that such a mode is a free choice, like a modal
spell's." The glossary's "Free choice": "a mode, a mode chosen as the card enters, declining an
option. The number reads the outcome that is best for the thing it counts." CR 614.1c: "Effects
that read (...) "As [this permanent] enters . . . ," (...) are replacement effects." The three
L12 rows read the label chosen as an own condition; the record reads it as a free choice.

**Split first.** DEATH L12's five cards hold a shape the ruling does not cover: Feed the Machine
and May Civilization Collapse, Schemes ("When you set this scheme in motion, target opponent
chooses self or others. If that player chooses self, the player sacrifices two creatures of
their choice. If the player chooses others, each of your other opponents sacrifices a creature
of their choice."), whose label another player chooses in the ability itself (phase's `Choose`
with `chooser: TargetOpponent` in the same unit; a Siege's is a replacement of its own with no
chooser: `table-c1/probe-c8-ir.txt`), which the record nonetheless files as a mode the
controller chose as the permanent entered. That is another player's choice, the one condition
value by "one value for every condition", which the row's reading already gives; deleted, it
would read as the controller's free choice (Feed the Machine theirs 1.038 to 1.483 on Commander,
the plan's figure). So it stays as **DEATH L12c**, blocked by that record error.

**What moved** (each figure before over 0.70; each trigger still counts once, see below):
- card draw, `cards_gained`, limited / Brawl / Commander: Frostcliff Siege ("• Jeskai —
  Whenever one or more creatures you control deal combat damage to a player, draw a card.")
  0.536 / 0.555 / 0.578 to 0.765 / 0.793 / 0.826; Hollowmurk Siege 0.552 / 0.567 / 0.583 to
  0.789 / 0.811 / 0.833; Mirrodin Besieged 0.134 / 0.139 / 0.145 to 0.191 / 0.198 / 0.206;
  Monastery Siege 0.100 / 0.103 / 0.110 to 0.143 / 0.147 / 0.157; Outpost Siege 0.170 / 0.188 /
  0.208 to 0.242 / 0.268 / 0.296; Palace Siege 0.282 / 0.359 / 0.410 to 0.402 / 0.513 / 0.585;
  Struggle for Project Purity 0.339 / 0.375 / 0.415 to 0.485 / 0.536 / 0.593 (the plan's seven,
  its Commander figures). By hand: the uses over a game x 0.95 (the delivered share) x the cards
  a use moves; Frostcliff on Commander 0.8691 x 0.95 x 1 = 0.826 (`probe-c8-draw.txt`).
- mana: Frontier Siege ("• Khans — At the beginning of each of your main phases, add {G}{G}.")
  0.964 / 1.096 / 1.168 to 1.378 / 1.566 / 1.668: 2 x 0.8340 uses on Commander.
- removal: Frontier Siege ("• Dragons — Whenever a creature you control with flying enters, you
  may have it fight target creature you don't control.") theirs 0.313 / 0.251 / 0.529 to 0.447
  / 0.359 / 0.755, yours 0.369 / 0.302 / 0.397 to 0.527 / 0.431 / 0.567; Outpost Siege ("•
  Dragons — Whenever a creature you control leaves the battlefield, this enchantment deals 1
  damage to any target.") theirs 0.158 / 0.159 / 0.344 to 0.2255 / 0.227 / 0.491, yours 0.198 /
  0.193 / 0.205 to 0.283 / 0.276 / 0.292; Phenomenon Investigators ("• Doubt — At the beginning
  of your end step, you may return a nonland permanent you own to your hand. If you do, draw a
  card.") yours 0.552 / 0.590 / 0.618 to 0.789 / 0.843 / 0.883 (a creature of yours returned a
  use, always one there: the card itself is a nonland permanent you own). By hand, uses x what a
  use takes: Outpost Siege theirs on Commander 0.8340 x 0.5892 = 0.491 (`probe-c8-leave-*.txt`).
- Row crossings: Outpost Siege enters Commander's removal row (0.344 to 0.491; it was in the
  limited and Brawl rows already), the plan's crossing. No wipe row moves.

**Free choice read at its best in each number: the known over-count of a pair.** A card whose
label opens one ability in one number and another in another reads each at its best, so the pair
counts both modes, where the card has one: Frontier Siege (Khans' mana and Dragons' fight),
Outpost Siege (Khans' card play and Dragons' damage), Mirrodin Besieged (Mirran's Myr tokens in
the token count and Phyrexian's loot in the card-draw number), Phenomenon Investigators (Believe's
Horror tokens and Doubt's return and draw). Listed, not fixed here.

**Left as it was, and a gap the slice shows.** Each trigger a label opens still counted once:
the count-once whitelist's word "a condition" for an ability's own condition
(`deaths._condition_blockers`, outside the tables) read the `ChosenLabelIs` on the trigger, the
owner's ruling applied by half. The word alone held Outpost Siege, Palace Siege, Monastery Siege,
Mirrodin Besieged and Phenomenon Investigators to one use; Frontier Siege's mana ("the step
None") and fight ("a watched object the rate does not read"), Frostcliff Siege's and Hollowmurk
Siege's draws ("the event deals_damage" / "the event counter_added", "no measured rate for its
event") and Struggle for Project Purity's ("an amount counted off the board") are held by words
of their own. The slice did not touch it (the tables' rows only); the fix round below does. Feed the Machine and May Civilization Collapse (DEATH
L12c, blocked) move nothing. The proof (`table-c1/verdict-C8.txt`, against C7's dump): the
numbers moved on the nine cards above alone (eleven entries: Frontier Siege and Outpost Siege
in two numbers each), the link facts on nine (`conditional` and
`own_condition`; Feed the Machine and May Civilization Collapse unchanged), the removal row on
Outpost Siege alone, no lane, label or wait, every row's recount equal to its stated cards. The
commander need pages (`needs-C8.txt`, `needs-C8-movers.txt`): no page changes in its top 10 or
top 25; the three removal movers' values rise on the pages that list them (Outpost Siege on
283, Frontier Siege on 278, Phenomenon Investigators on 36), each far below the top 25 (the
largest move, Phenomenon Investigators on a "creatures that leaves" page of 8,444 cards, rank
2,012 to 1,127), every move up as the ruling says. The tables hold DRAW 22 rows, MANA 20, DEATH
27 (seventeen blocked), USES 2.

### C9: the legend rule's link reads the copy's terms (row deleted: DEATH L15)

**The ruling** ("one value for every condition"): every condition, whoever's, reads the one
value. CR 704.5j: "If two or more legendary permanents with the same name are controlled by the
same player, that player chooses one of them, and the rest are put into their owners'
graveyards. This is called the "legend rule."" The legend rule's link stands for the copy that
makes the second legendary permanent, so it happens only when the copy does; L15 built it with
no terms at all, and the record reads the copy instruction's, so the row goes.

**What moved**: the removal number on your side, down by 0.70, on the plan's ten cards (limited /
Brawl / Commander): Aurora Shifter ("you may pay {E}{E}. When you do, this creature becomes a
copy of another target creature you control"; energy, a cost the board does not price) 0.174 /
0.165 / 0.225 to 0.122 / 0.115 / 0.158; Dutiful Replicator ("you may pay {1}. When you do,
create a token that's a copy of target token you control not named Dutiful Replicator") 0.0149 /
0.0205 / 0.0333 to 0.0104 / 0.0144 / 0.0233; Elvish Hydromancer ("if it was kicked") 0.181 /
0.182 / 0.221 to 0.127 / 0.127 / 0.155; Esix, Fractal Bloom ("The first time you would create
one or more tokens during each of your turns, you may instead ...") 0.118 / 0.134 / 0.203 to
0.083 / 0.094 / 0.142; Felhide Spiritbinder ("you may pay {1}{R}. If you do") 0.157 / 0.154 /
0.216 to 0.110 / 0.108 / 0.151; Saheeli, Radiant Creator ("you may pay {E}{E}{E}. When you do")
the same; Shifting Woodland ("Activate only if there are four or more card types among cards in
your graveyard", a restriction on a state, a condition by the ruling of 2026-12-04) 0.172 /
0.181 / 0.218 to 0.120 / 0.127 / 0.153; Sliver Queen Avatar (legal nowhere: "exile that spell.
If you do, create a token that's a copy of ...") 0.140 / 0.109 / 0.158 to 0.098 / 0.076 /
0.111; The Disciple of Nissa (an Un-card, legal nowhere; "you may pay {X}{X}{X}{G}{G}. When you
do") 0.103 / 0.120 / 0.153 to 0.072 / 0.084 / 0.107; Thousand-Faced Shadow ("When this
creature enters from your hand, if it's attacking") 0.124 / 0.117 / 0.168 to 0.087 / 0.082 /
0.118 (the plan's Aurora Shifter 0.225 to 0.158). By hand, the copy's uses times the creatures a
use takes (a legendary creature of yours there, at the condition value): Aurora Shifter on
Commander 0.9189 x 0.1715 = 0.158 (`probe-c9-after.txt`). The row's other three cards keep their
numbers while their legend links turn conditional: Rite of Replication's kicked "create five of
those tokens instead" and Krothuss's "create two of those tokens instead" beside a plain copy
that is not, the number taking the better; Call Up Emrakul to Help's one copy is the kicked one
("If Call Up Emrakul to Help was kicked, instead create a token that's a copy of Emrakul, the
Promised End"), and its number on your side is its exile of a nonland permanent, the larger. Two of the movers wait on an optional mana payment,
Dutiful Replicator's {1} and Felhide Spiritbinder's {1}{R}, which the ruling on costs prices by
the board's supply of mana; the record reads such a payment on resolution as a condition for
every link of the card today, so the legend link now agrees with the copy it stands for, and
both rise together when that pricing is built. No row crossing. The proof
(`table-c1/verdict-C9.txt`, against C8's dump): the removal number on your side moved on the
ten cards alone, the link facts (`conditional`, `own_condition`, the count-once word) on the
thirteen cards of the row alone, no lane, label or wait, every row's recount equal to its stated
cards. The commander need pages (`needs-C9.txt`, `needs-C9-movers.txt`): no page changes in its
top 10 or top 25; the movers' values fall on the 252 pages that list them, far below the top 25
(the largest move, Aurora Shifter on "the commander leaving the battlefield", 6,657 cards,
rank 5,671 to 5,800), each down as the ruling says. The tables hold DRAW 22 rows, MANA 20,
DEATH 26 (seventeen blocked), USES 2.

### Fix round 1

An independent review of the part (`~/mtg/tuner-work/cause-graph/drafts/review-table-c1.md`,
outputs in `impact/review-table-c1/`) passed C1, C2, C4 and C9 and found two faults that move
numbers (F1, F2) and six of text and tests (F3 to F8). The round's proofs are in
`~/mtg/tuner-work/cause-graph/impact/table-c1-fix1/` (the proof kit, every card the bulk
holds; card texts from `kit/card.sh`, rules from `rules-lookup`, `rules.txt`).

**Fix 0: the rebase holds.** On the branch as rebased onto main's `a97cb0dc` (`3d334930`), the
dump against main's baseline (`verdict-3d334930-vs-main.txt`) moves exactly the review's
cards (24 by name: one in C1, two in C4, two in C7, nine in C8, ten in C9), and the table scan
is clean. The tables are DRAW 22 rows (eight blocked), MANA 20, DEATH 26 (seventeen blocked),
USES 2, main having deleted DEATH L25: the counts above and in `legacy.py`'s docstring say so.
A fragment the rebase left in the backlog is gone.

**Fix 1: an "instead" upgrade's condition, DEATH L32d (review F1).** C7 made Precipitous
Drop's "-5/-5 instead as long as you've completed a dungeon" conditional, and the removal
number, which takes the better of two links under one key and weighs no "instead", then read
the card as if no dungeon were ever completed: below the reading the owner's ruling G57 gives
("A repeating ability with a better version "instead": the plain part in full, the ceiling on
what the upgrade adds": 0.743 theirs on Commander) and further from it than main's. Row
**L32d** holds that shape out of the deleted state shape: a static toughness reduction under a
condition on a state of the game that takes more than a reduction of the same creatures with
no condition beside it on the card (`legacy._upgrades_a_plain_reduction`), reading no
condition, blocked until the removal number weighs an "instead" (the plan's B9). The whole-bulk
scan (`scan-static-instead-3d334930.txt`) finds 13 conditional static toughness reductions;
two sit beside a plain one of the same creatures, Precipitous Drop's (-5 beside -2) and
Patriarch's Desire's ("an additional +2/-2" beside "+2/-2", which phase types the same way but
which takes no more than the plain one, so the number's better link is the plain one either
way): the row holds Precipitous Drop alone. Precipitous Drop reads main's values again
(`verdict-86a233c1-vs-3d334930.txt`: it alone moved; `fix1-precipitous-values.txt`): theirs
0.547 / 0.619 / 0.649 to 0.731 / 0.736 / 0.784, yours 0.624 / 0.682 / 0.597 to 0.801 / 0.806 /
0.839 on the limited, Brawl and Commander boards. By hand (`hand-fix1.txt`): the Aura cast once
in the share of seen copies cast (0.8060 / 0.8352 / 0.8691), aimed at a creature of toughness 5
or less (`toughness_at_most[5]` 0.98 / 0.92 / 0.90): theirs at the level 0.915 over the
opponents' pooled spreads, 0.9078 / 0.8810 / 0.9019 a use; yours 0.9937 / 0.9646 / 0.9659. No
row crossing.

**Fix 2: a label chosen as the permanent enters is no count-once word (review F2).** C8 applied
the owner's ruling ("A mode chosen as the permanent enters (...) is covered by the earlier
ruling that such a mode is a free choice") to the condition value but not to the count-once
whitelist's word "a condition" (`deaths._condition_blockers`), which read the label and held
each trigger it opens to one use: the half-application the amendment "a ruling reaches its
reason" names. The word no longer reads a label (`deaths._chosen_as_it_entered`: phase's
`ChosenLabelIs`, alone or with other labels; an "And" with a state keeps it, Barrensteppe
Siege's Mardu), in the removal, card-draw and mana numbers alike. The record's other
mode-as-entered tags, a Ring-bearer's choice (CR 701.54a: "Each time the Ring tempts you,
choose a creature you control"), are no label chosen as the permanent enters and keep the word
(no number moves either way: `condition-word-fix2-wip.txt`, the tree that also lifted them,
moved the same five cards). The word now stands on 4,072 abilities of 3,550 Commander-legal
cards (`condition-word-ecdc35d0.txt`; was 4,110 on 3,567). On the whole bulk five cards move
(`verdict-ecdc35d0-vs-86a233c1.txt`, `pool-ecdc35d0-vs-86a233c1.txt`), each worked by hand from
its text and the board's inputs (`scripts/hand_fix2.py`, `hand-fix2.txt`: the share of games
the permanent is out on each turn from the arrival table, the reach and the stay tables; every
hand value equals the public entry), limited / Brawl / Commander:

- Outpost Siege, "• Dragons — Whenever a creature you control leaves the battlefield, this
  enchantment deals 1 damage to any target.": at the measured rate your creatures leave the
  battlefield (`Board.your_leaves`), 1.2555 / 0.8821 / 2.0207 uses, each destroying a creature
  of toughness 1 when one is there (CR 704.5g; `toughness_at_most[1]` over the spread of the
  turn, never above the mean creatures of toughness 1): theirs 0.2255 / 0.227 / 0.491 to
  0.533 / 0.342 / 1.521, yours 0.283 / 0.276 / 0.292 to 0.687 / 0.396 / 0.970. "• Khans — At
  the beginning of your upkeep, exile the top card of your library. Until end of turn, you may
  play that card.": half a card each upkeep after the cast, 0.242 / 0.268 / 0.296 to 0.747 /
  0.993 / 1.222 cards. It stays in the removal row on every board (it entered Commander's with
  C8): no row crossing.
- Palace Siege, "• Khans — At the beginning of your upkeep, return target creature card from
  your graveyard to your hand.": one card each upkeep after the cast, 0.402 / 0.513 / 0.585 to
  1.095 / 1.811 / 2.268 (the number reads no supply of creature cards in the graveyard for a
  return, here as for every return it counts).
- Mirrodin Besieged, "• Phyrexian — At the beginning of your end step, draw a card, then
  discard a card. (...)": a loot each end step, 0.191 / 0.198 / 0.206 to 0.684 / 0.780 / 0.903.
- Monastery Siege, "• Khans — At the beginning of your draw step, draw an additional card, then
  discard a card.": a loot each draw step after the cast, 0.143 / 0.147 / 0.157 to 0.503 /
  0.582 / 0.696.
- Phenomenon Investigators, "• Doubt — At the beginning of your end step, you may return a
  nonland permanent you own to your hand. If you do, draw a card.": a creature of yours
  returned at each end step it is out, 0.789 / 0.843 / 0.883 to 1.925 / 2.725 / 2.578. One is
  always there, since the text names no "other" and the card itself is a nonland permanent
  you own; on the turns it is your only creature (0.361 / 0.972 / 0.738 of those uses) the use
  returns it, and it is out at the next end step only if cast again, which the number does not
  price (the backlog).

Frontier Siege, Frostcliff Siege, Hollowmurk Siege and Struggle for Project Purity lose the
word and keep their numbers: other words hold them (Frontier Siege's mana "the step None", its
fight "a watched object the rate does not read"; Frostcliff's and Hollowmurk's "the event
deals_damage" / "the event counter_added" and "no measured rate for its event"; Struggle's "an
amount counted off the board"). The free choice read at its best in each number over-counts
Outpost Siege's pair more now that both its modes repeat (listed in C8, not fixed here).

**Fix 3: text and tests (review F3, F5 to F8).** C2's sentence on Yawgmoth Demon, C7's on
Patriarch's Desire ("the better arm"; the two reductions add up), C8's count ("nine cards",
eleven entries) and its "Left as it was" (which words hold which Siege), and the tests'
comments that gave the code's own intermediates as hand values (re-derived for C8 in fix 2;
C9's named as the number's own, Commander's re-derived) are corrected. The C9 test drops Sliver
Queen Avatar (a Vanguard, legal nowhere) for Rite of Replication, a legal card of the row, its
kicked copy's legend link conditional beside the plain one's (the snapshot keeps Sliver Queen
Avatar's record until the next `build-card-snapshot` run).

**Fix 4: the backlog.** The entry "What the review of the table step's phase C, part one left"
holds, each with the card's text: `impact.per_use`'s certain death for a link on the card
itself, before any size check or the condition value (the five Djinns 0.826 and Homarid 0.901
creatures of yours a game on Commander; older than the table step, its own slice); Devouring
Sugarmaw's text-supported value and the two gaps that hold DEATH L17c (no narrowing for "an
artifact, enchantment, or token"; the count takes in the card itself); Vibrating Sphere's
whose-turn duration, which no ruling settles (DEATH L32c, one card, left as built); and Struggle
for Project Purity's one card a use where three opponents give three, added to the
per-opponent gap already on the backlog.

**The round's proof against main** (`verdict-1b37ed39-vs-main.txt`, the full dump of the
round's source, need pages included, against main's `a97cb0dc`): the part's movers less
Precipitous Drop (23 cards), with Outpost Siege, Palace Siege, Mirrodin Besieged, Monastery
Siege and Phenomenon Investigators at their fix 2 values; the removal row on Outpost Siege
alone; no lane; the link facts on 32 cards, no loose link; every table row's recount equal to
its stated cards (DRAW 22 rows, MANA 20, DEATH 27 with eighteen blocked, USES 2). The need pages
(`needtop-commander.txt`, `needtop-brawl.txt`): 279 Commander pages change in order and 283 in
values, none in its top 10; 23 change in their top 25, each by Phenomenon Investigators
entering at 19 on "the commander leaving the battlefield" (21 pages, from 891) or at 25 on
"creatures that leaves" (2 pages, from about 2,000), at 2.578, the value of Thassa,
Deep-Dwelling and Silverquill, the Disputant beside it: its Doubt can return the commander, a
nonland permanent you own, at each end step, which is what those pages ask. On the Historic
Brawl board 168 pages change in order and 171 in values, none in its top 10 or top 25.

**What the verification left** (`~/mtg/tuner-work/cause-graph/drafts/verify-table-c1-fix1.md`:
merge after text fixes; the five movers' and Precipitous Drop's values re-derived by hand from
the boards' inputs, equal to the public entries on the three boards). Two readings the round
did not make and did not mend, both in the card-draw number, which nothing reads yet, and both
on the backlog. Palace Siege's Khans ("At the beginning of your upkeep, return target creature
card from your graveyard to your hand.") counts a card at every upkeep and reads no graveyard
supply, where a trigger with no legal target "is simply removed from the stack" (CR 603.3d); the
verifier's stated estimate, counting only your own nontoken creatures that died, is 0.70 / 0.86
/ 1.73 cards against the number's 1.09 / 1.81 / 2.27 (limited, Brawl, Commander). Phenomenon
Investigators's Doubt ("you may return a nonland permanent you own to your hand. If you do, draw
a card.") now returns at every end step (2.578 on Commander) while its draw stays counted once
(0.587): the draw waits on an optional cost that is no plain creature of yours, which the ruling
of 2026-12-02 on a cost paid as a trigger resolves keeps a condition; the card itself is always
there to return, so the ruling on a mandatory "Do X. If you do, Y" (a cost always payable is no
condition) would read about 2.449. Which of the two reaches an optional cost that can always be
paid is the owner's to say when the card-draw row is built. The row DEATH L32d tells an
"instead" from an "additional" reduction by size alone, phase typing both the same way; no card
of today's bulk is caught wrongly (Patriarch's Desire's "an additional +2/-2" takes no more than
its plain +2/-2 and stays outside).
