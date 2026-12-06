## Amendment, 2026-12-08: the token count, slice 1: the small rows

The token count (`impact.bodies`) reads a body link's record facts through the pieces the
removal, mana and card-draw numbers share since slice 0 ("the token count, slice 0: the
machinery, and the rows that move nothing"), but `legacy.BODY` still turned every fact back to
none where a number would move. This slice turns the first facts on: it deletes L1j, L1b, L1e,
L1w, L1f and L1g, adds the event-qualifier row L48 the other three tables already hold, and
gives an Equipment's trigger on its carrier the count-once word the shared whitelist gives the
other numbers. It moves the token count on 52 cards (46 Commander-legal; Fishing Pole and
Gisa's Favorite Shovel move in two parts), every one down, and nothing else on any card; one card is held behind a new blocked row (L1eg). The big condition
rows (L1a, L1c, L1d, L1h, L1z) and the outcome rows are the next slices'.

Design (provisional, one agent's emulation): `drafts/design-token-value.md`, Q1, Q4 and Q8's
S1, S2, S3a, S3b. Outputs in `~/mtg/tuner-work/cause-graph/impact/token-value-1/`: the
measurement before each part (`measure.py` on a scratch copy of main 65490cd2,
`measure-main.json.gz`, `measure-main.log`, `movers-table.txt`; `show.py` prints a part's
links with their records and readings), the kit's dumps and verdicts per commit, card texts
from `kit/card.sh` (`texts-l1b.txt`, `texts-p5.txt`, `texts-p5b.txt`), rules from
`rules-lookup` on the 2026-06-19 rules file (`rules.txt`). Hand values use the Commander
board's share of seen copies cast (`impact.cast_by`): a creature of mana value 4 0.88311, of 5
0.85985, of 7 0.8248; another permanent of mana value 0 or 1 0.89054, 2 0.8773, 3 0.8691, 4
0.83404, 5 0.8337, 6 0.7855; a sorcery of 5 0.81727; and the one condition value 0.70.

### Part 1: L1j deleted (a cast elsewhere)

A3, with the owner's G70 for its reason ("Never, like flashback": the cast the numbers count is
the one from the hand). CR 702.34a: flashback means "You may cast this card from your graveyard
(...) by paying [cost] rather than paying its mana cost". One card moves: Increasing Devotion
("Create five 1/1 white Human creature tokens. If this spell was cast from a graveyard, create
ten of those tokens instead.") 8.173 to 4.086 on Commander (7.278 to 3.639 Brawl, 6.744 to
3.372 limited): hand value 5 x 0.81727 = 4.0864, its ten never come. The Final Days shows the
fact on its graveyard arm and does not move (its two Horrors are its larger link).

### Part 2: L48 added, an event's qualifier a condition

The owner's G48: "An event's qualifier keeps the condition value until the event's rate reads
it (...) A state condition written on a trigger stays a condition for good". The other three
tables hold it as a row named L48, unblocked, whose predicate (`legacy._event_condition`: the
trigger's own condition, where `terms.trigger_event` says it is the event) and reading
(`_event_as_intervening`: the condition added as an intervening "if") give the condition the
record does not place (the record reads the event as no terms, `terms.TRIGGER_EVENT_CONDITIONS`).
The token count's L48 is the same row on the same predicate and reading: the one BODY row that
ADDS a fact rather than turning one back, so the day the event's rate reads a qualifier one
deletion reaches all four numbers. It stands after the rows that drop a condition (L1z, L1aa,
L1c), which would drop it too. On a link that already holds a condition the value is applied
once (`conditional` is one fact).

Seven cards move, all down (Commander; the three boards in `movers-table.txt`):

| Card (text, lookup) | Before | After | Hand value |
|---|---|---|---|
| D-7 Battle Cruiser ("3+ \| At the beginning of combat on your turn, create a 2/1 red Klingon Warrior creature token with haste.") | 4.015 | 0.614 | 0.8773 x 0.70 (once on the turn it arrives, smaller than every combat at the value, 2.810) |
| Dark Depths ("When Dark Depths has no ice counters on it, sacrifice it. If you do, create Marit Lage") | 2.133 | 0.623 | 0.89054 x 0.70 (a state trigger, CR 603.8, no rate: once) |
| Type-03 Borg Vessel ("7+ \| (...) Whenever you cast a spell, create a 1/1 colorless Borg") | 1.704 | 0.584 | 0.83404 x 0.70 (once: the cast event has no rate in the token count) |
| Mongrel Pack ("When this creature dies during combat, create four 1/1 green Dog creature tokens.") | 3.532 | 2.473 | 4 x 0.88311 x 0.70 |
| Thousand Moons Smithy // Barracks of the Thousand (the back face's "Whenever you cast an artifact or creature spell using mana produced by Barracks of the Thousand") | 1.704 | 0.834 | the back face's 0.834 x 0.70 = 0.584 is now below the front face's enters Gnome, 0.8337 |
| Xyris, the Writhing Storm ("Whenever an opponent draws a card except the first one they draw in each of their draw steps") | 1.206 | 0.602 | 0.85985 x 0.70 |
| Haazda Marshal ("Whenever this creature and at least two other creatures attack") | 0.852 | 0.460 | 0.65769 x 0.70 (once, its first attack after summoning sickness, `impact.once_after`; every attack at the value 0.597) |

On D-7 Battle Cruiser and Type-03 Borg Vessel the trigger's EventTime is the station tier: phase
writes it on the trigger (`terms._station_tier`; CR 721.2a: "'{N+}[abilities]' means 'As long
as this permanent has N or more charge counters on it, it has [abilities]'"), the record places
it on the granting static, where L1c holds it. G48's second sentence ("a state condition written
on a trigger stays a condition") and G53 ("a station tier (...) is a condition for now") read it
alike, so the two read the value here, once, and do not move again when L1c goes (the design's
W: 0.614, 0.584). L48 is therefore deleted with L1c (`delete_with`): deleted alone it would
leave those two tiers held, a fact neither the whole table nor the empty one gives; L1c now
turns 256 cards alone (258 before, the two Station cards no longer among them). Part 2's
commit kept the stale 258, which its table scan reported; part 3's commit corrected it.

### Part 3: the carrier word, an Equipment's trigger on its carrier

The owner's G51 ("An Equipment's carried ability keeps the condition value (...) until an
Equipment's carrier is read as a supply") and G73 ("it needs a creature wearing it as a carried
ability does, so it reads the one condition value under the count-once ceiling"). CR 301.5a:
"The creature an Equipment is attached to is called the 'equipped creature.'" The other numbers
read it as a count-once word, not a row: `deaths.ability_blockers` adds "a condition" where
`deaths.waits_for_its_carrier` holds. The token count does the same through the same predicate
(`bodies._count_once_words`): the word alone holds a link to the smaller of once in full and its
repeating reading at the value (`impact._held_at_its_rate`), and a link a condition also gates
reads the value once. Eighteen cards (19 links) move, all down:

| Card | Before | After | Hand value |
|---|---|---|---|
| Andúril, Flame of the West ("Whenever equipped creature attacks, create two tapped 1/1 white Spirit creature tokens with flying. If that creature is legendary, instead create two of those tokens that are tapped and attacking.") | 3.193 | 1.738 | 2 x 0.8691 (once in full), smaller than every attack at the value (2.235) |
| Avacyn's Collar ("Whenever equipped creature dies, if it was a Human, create a 1/1 white Spirit") | 2.133 | 0.891 | 0.89054 (once: the equipped creature's death has no rate on the board) |
| Fishing Pole ("Whenever equipped creature becomes untapped, remove a bait counter from this Equipment. If you do, create a 1/1 blue Fish") | 2.133 | 0.891 | 0.89054 (once: no rate) |
| Slayer's Plate ("Whenever equipped creature dies, if it was a Human, create a 1/1 white Spirit") | 1.900 | 0.869 | 0.8691 |
| Captain's Claws ("Whenever equipped creature attacks, create a 1/1 white Kor Ally creature token that's tapped and attacking.") | 1.686 | 0.877 | 0.8773, smaller than 0.70 x 1.686 = 1.180 |

The rest: Gisa's Favorite Shovel, Infested Fleshcutter, Inquisitorial Rosette, Seraphic
Greatsword, Staff of Titania 1.686 to 0.877; Sigiled Sword of Valeron, The Spear of Leonidas
1.596 to 0.869; Moonsilver Spear 1.431 to 0.834; Fishing Gear, Scepter of Celebration, Sword of
Body and Mind, Wand of Orcus (and Sword of Dungeons & Dragons, legal nowhere) 1.197 to 0.838
(every combat damage to a player at the value: 0.70 x 1.197, below once, 0.8691). Avacyn's
Collar and Fishing Pole read once because their event has no rate: the token count's stated
event rate would give 0.70 x 2.133 = 1.493, above once, so the ceiling reads the same either
way, as slice 0's reviewer found for the gated unrated triggers. The word is a condition by
G51 and G73, the one count-once reason the owner has allowed the token count; no event or limit
word is read.

### Part 4: L1b deleted, an activation restriction on a state

The owner's G52: "An activation restriction on a state is a condition in every number; one on
timing is none." The record's restriction parts (`terms.restriction_parts`) already hold no
timing (`terms.TIMING_RESTRICTIONS`) and no attack the cost prices
(`terms.ATTACK_RESTRICTIONS`), so each of the 17 cards' conditions was checked against its
text: every one is a state, none a timing. Essence Anchor's "Activate only during your turn and
only if a card left your graveyard this turn" reads its second part alone; Speaker of the
Heavens' and Heron-Blessed Geist's "only as a sorcery" and Security Detail's "only once each
turn" are not read (a timing; a limit, no count-once reason). Kazandu Tuskcaller's level (CR
711.2a) and Kavaron, Memorial World's station tier are conditions by G53 as well. Fifteen
cards move, all down; Defenders of Humanity and Deviant Skytech (legal nowhere) show the fact
and keep their larger enters links.

| Card | Before | After | Hand value |
|---|---|---|---|
| Essence Anchor | 2.180 | 0.608 | 0.8691 x 0.70 (once, below the use-rate table's every turn at the value, 1.526) |
| Detective's Satchel ("Activate only if you've sacrificed an artifact this turn.") | 1.954 | 0.584 | 0.83404 x 0.70 |
| Master's Guide-Mural // Master's Manufactory ("Activate only if this artifact or another artifact entered the battlefield under your control this turn.") | 1.847 | 0.834 | the back face 0.8337 x 0.70 = 0.584 below the front face's enters Golem, 0.8337 |
| Kazandu Tuskcaller ("LEVEL 6+ (...) {T}: Create two 3/3 green Elephant creature tokens.") | 1.570 | 0.898 | 2 x 0.64164 x 0.70 (once, its first {T} after summoning sickness, CR 302.6) |
| Luminarch Ascension ("Activate only if this enchantment has four or more quest counters on it.") | 1.159 | 0.614 | 0.8773 x 0.70 |

The rest: Kavaron, Memorial World 1.125 to 0.614, Security Detail 0.991 to 0.584, Speaker of
the Heavens 0.827 to 0.460, Heron-Blessed Geist 1.035 to 0.725, Xerex Strobe-Knight 0.742 to
0.438, Sliver Hive 0.743 to 0.520, Skirsdag High Priest 0.569 to 0.399, Arnim Zola,
Bio-Fanatic 0.489 to 0.343, Goro-Goro, Disciple of Ryusei 0.395 to 0.276 ("an attacking
modified creature": not the card's own attack, so no attack its cost prices), Dragon Whisperer
0.310 to 0.217.

### Part 5: L1e, L1w, L1f, L1g deleted (the small "if you do" rows), L1eg held

The owner's G54 ("'Do X. If you do, Y' with X mandatory is a cost priced by its supply. CR
118.12: 'The action [do something] is a cost, paid when the spell or ability resolves.' (...)
what the board cannot price keeps the condition value"), ONE-VALUE and COST ("a condition where
it does not [measure the supply]"). The token count now reads the record's wait as a condition
where the record does (`terms.after_is_condition`, `terms.paid_mandatory`), as the other
numbers read the same record. Thirteen cards move, all down (8 Commander-legal; Dalek
Intensive Care, Plane-Merge Elf, Alora, Cheerful Mastermind, Boulder Jockey and Squirrel Dealer
are legal nowhere):

| Row | Card (text) | Before | After | Hand value |
|---|---|---|---|---|
| L1e | Dreadfeast Demon ("At the beginning of your end step, sacrifice a non-Demon creature. If you do, create a token that's a copy of this creature.": a sacrifice naming a quality, COST) | 2.130 | 0.577 | 0.8248 x 0.70, below every end step at the value (1.491) |
| L1f | Wolf-Skull Shaman ("you may look at the top card of your library. If it shares a creature type with this creature, you may reveal it. If you do": an option under a condition) | 1.926 | 0.449 | 0.64171 x 0.70 (once, its first upkeep after it arrives) |
| L1g | Aether Refinery ("you may pay one or more {E}. If you do": energy, COST; an option phase could not parse) | 1.628 | 0.550 | 0.7855 x 0.70 |
| L1e | Fishing Pole ("remove a bait counter from this Equipment. If you do": counters its own granted ability puts there, which it does not enter with: G54's "the card's own counters are read by that supply" reaches the counters it enters with, and a supply the card makes itself is G85's delay, the token count's later cost slice, G104) | 0.891 | 0.623 | 0.89054 x 0.70 (its carrier word and the condition, the value once) |
| L1w | Gisa's Favorite Shovel ("defending player sacrifices a creature of their choice. If they do": whether they have one, a state of the game) | 0.877 | 0.614 | 0.8773 x 0.70 (the condition and the carrier's word, the value once, not 0.70 twice, 0.430) |

The rest: Promise of Aclazotz // Foul Rebirth ("Sacrifice a non-Demon creature. If you do")
0.877 to 0.614, The Misty Mountains Cold ("Then if you control four or more Treasures,
sacrifice this Saga. If you do") 0.869 to 0.608, Leonardo da Vinci ("If the discarded card was
an artifact card, exile it from your graveyard. If you do") 0.490 to 0.343. (Part 5's commit
message says nine Commander-legal: eight, Hofri Ghostforge being held.)

**Held: L1eg.** Hofri Ghostforge ("Whenever another nontoken creature you control dies, exile
it. If you do, create a token that's a copy of that creature") was L1e's sixth card. The record
reads the wait as a condition (`After.what` `graveyard_cards`, which `terms.paid_mandatory`
does not price on a mandatory instruction), but the owner's COST names "cards in the graveyard"
a measured supply, and the card exiled is the one whose death set the trigger off, the reason
G54 gives for the card itself ("always payable"). Deleted, it reads the condition value under
the ceiling: 1.141 to 0.602 on Commander (0.495 to 0.347 Brawl, 0.698 to 0.489 limited);
neither reading is plainly the rulings', so it stays at its reading behind L1eg, split off L1e
by structure (`legacy._mandatory_from_a_graveyard`: a mandatory wait giving up cards from a
graveyard), blocked on a question for the coordinator. Recommendation: no condition (the
reading it keeps), by G54's reason; the alternative, COST's graveyard supply priced as the
removal number prices it, waits for the token count's cost slice (G104).

### The tables

`legacy.BODY` 19 rows, nine blocked (L1t, L1u, L1v, L1x, L1y, L1my, L1z, L1aa, L1eg); L48 the
one row that adds a fact. The other tables unchanged: DRAW 13 (eleven blocked), MANA 2 (one),
DEATH 8 (six), USES 3 (two) (as rebased onto main a8d28447; DEATH 9 (seven), USES 2 (one) when the slice was built).

### Proofs

Files in `~/mtg/tuner-work/cause-graph/impact/token-value-1/`; main's baseline
`kit/baselines/c69499358f1e27d73d4c6a5d770fea4df551f556/` (65490cd2).

1. Each part measured before it was built (`measure.py`, cumulative scenarios P1 to P5 on
   main's source: the movers, their three boards and their links' records and readings), then a
   `noneeds` dump of its commit against the commit before: part 1 (78b5ed4a,
   `verdict-78b5ed4a.txt`) `bodies` on Increasing Devotion alone; part 2 (516de20b,
   `verdict-516de20b.txt`) on the seven cards above alone (its scan reported L1c's stale count
   of 258, corrected in part 3); part 3 (e58e727d, `verdict-e58e727d.txt`) on the eighteen;
   part 4 (4138d65c, `verdict-4138d65c.txt`) on the fifteen; part 5 with the format and
   simplify commit (e53dd4bf against 4138d65c, `verdict-e53dd4bf-vs-4138d65c.txt`) on the
   thirteen. Every dump: no other number (removal on either side, mana, cards gained, the
   removal and wipe rows) on any card, lanes 0, the facts of the body links of exactly the
   cards named, the table scan clean on the head. Each part's movers equal the measurement's.
2. The last code commit (e53dd4bf), the full dump against the baseline (`verdict-e53dd4bf.txt`):
   "VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 52 cards; need pages
   (Commander board): 121 in order, 121 in values, 0 needs on one side only; need pages
   (Historic Brawl board): 69 in order, 69 in values, 0 needs on one side only"; lanes 0; the
   scan 45 rows, none not ok (BODY 19). None up.
3. The need pages (`table-b1-3/topn.py`, `topn-commander.txt`, `topn-brawl.txt`). Commander:
   92 of 505 needs change their top 10 and top 25 (creatures that die 52, are sacrificed 27,
   leave 11, are exploited 2). Top 10: Increasing Devotion leaves all 92; Metrognome (63),
   Skeletal Swarming (23), Thopter Assembly (5) and Chandra, Acolyte of Flame (1) enter, none of
   them a mover (each keeps its token count; they rise as Increasing Devotion falls). Top 25:
   Increasing Devotion leaves 92; Hidden Stockpile (63), Thelonite Hermit (23), Comet, Stellar
   Pup (5) and Urza, Planeswalker (1) enter, none a mover. Historic Brawl: no top 10 changes;
   67 of 344 top 25s: D-7 Battle Cruiser leaves 67; Burn Down the House (35), Mysterio's Mirage
   (13), Lunar Convocation (10), Ocelot Pride (7), Saproling Migration and By Elspeth's Command
   (1 each) enter, none a mover. Of the 121 and 69 pages that change at all, the other 29 and
   2 change only below their top 25.
4. The token top 40s (`top40.py`, `top40.txt`): Commander's (Commander-legal) loses D-7 Battle
   Cruiser and gains Skittering Invasion (3.940, tied with Goldwardens' Gambit); Increasing
   Devotion stays in it at 4.086. Brawl's (Historic Brawl-legal, the Brawl board) loses D-7
   Battle Cruiser and gains Thrumming Hivepool (3.175).
5. ruff, the format check and ty after each commit (part 5 was committed with the format check
   unseen; the next commit formats it); a simplify pass over the combined diff (two comment
   fixes, in the same commit); CI's checks on e53dd4bf (`ci-e53dd4bf.txt`: every suite green)
   and the standing checks (`standing-checks-e53dd4bf.txt`: PASS, a/b 40 PASS, c PASS; check
   d's table `draw-check-e53dd4bf.txt`).

### What the review left (2026-12-08)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-token-value-1.md`) read
every mover, worked the hand values before reading the builder's (all equal), and found each
of eight mutations caught by a named test. Its most important check: NO card reads once for
a reason the owner decided not to build into the token count. For the 53 cards whose token
links carry "a condition" it recomputed the ceiling the ruling's way on the three boards,
the smaller of once and 0.70 times the token count's own stated-rate repeating reading, and
the result equals the code on every card and board. So where the tables above say "once:
(...) no rate" (Avacyn's Collar, Fishing Pole, Dark Depths, Type-03 Borg Vessel), read: the
smaller of once and 0.70 times its stated-rate reading (Avacyn's Collar 0.8905 against 0.70
x 2.133 = 1.493; Andúril, Flame of the West 1.738 against 2.235; Captain's Claws 0.877
against 1.180; the narrowest margin Xyris, the Writhing Storm, 0.602 against 0.844). The
code reaches that number by a path that has no repeating reading for a gated trigger on an
unrated event; it can only read higher than the ruling, never lower, and each later
condition slice re-runs this comparison (the backlog).

The movers are 52 cards (46 Commander-legal), none up; the parts sum to 54 because Fishing
Pole and Gisa's Favorite Shovel move in two parts. Hofri Ghostforge is no longer an open
question: the coordinator's G105 holds it at no condition (1.141 on Commander) behind L1eg
until the record prices a graveyard card given up on resolution. The need pages: 92
Commander pages change inside their top 10 as Increasing Devotion leaves them; Thopter
Assembly's rise is interim (L1c still holds its condition); D-7 Battle Cruiser leaves 67
Historic Brawl top 25s, fair by the rulings though by its text it is under-read. Two notes
for the costs slice (G104): Aether Refinery pays with energy it makes in the same ability,
and Fishing Pole with its own counters: the owner's G85 reads a self-supplied cost as a
delay, which points to main's readings (1.628; 0.891), not the built 0.550 and 0.623.
The reviewer judged G101, G102, G103 and G105 to follow the owner's words, and flagged that
G100's "one use on a repeating link" and G104's "every other unmeasured cost one use" are
count-once words beyond "a condition": neither is built here, and both go to the owner
before the slices that would build them.

### After slice 2's fix round 1: no one-use cap (the owner's ruling of 2026-12-09)

The owner's ruling of 2026-12-09 ("Condition value, no one-use cap"; quoted in the amendment
"the token count, slice 2: the condition rows", its section "Fix round 1") removes, for the
token count only, the count-once ceiling this slice's carrier, qualifier and restriction
rows read under: each repeating link that carries "a condition" now reads the condition
value times its stated-rate repeating reading. Their numbers on Commander (main, this
slice as built, now): D-7 Battle Cruiser 4.015, 0.614, 2.810; Andúril, Flame of the West
3.193, 1.738, 2.235; Avacyn's Collar and Fishing Pole 2.133, 0.623, 1.493 (each with a
condition beside the word since slice 2); Captain's Claws 1.686, 0.877, 1.180; Gisa's
Favorite Shovel 1.686, 0.614, 1.180; Essence Anchor 2.180, 0.608, 1.526; Dreadfeast Demon
2.130, 0.577, 1.491; Wolf-Skull Shaman 1.926, 0.449, 1.348; Aether Refinery 1.628, 0.550,
1.140; Type-03 Borg Vessel 1.704, 0.584, 1.193; Xyris, the Writhing Storm 1.206, 0.602,
0.844; Haazda Marshal 0.852, 0.460, 0.597. The one-shots keep theirs (Increasing Devotion
4.086; Mongrel Pack 2.473). Dark Depths reads 1.493 (0.70 x 2.133), every such state at the
stated event rate, though its one use sacrifices it: a link that keeps `repeatable` where
each use removes the card, which the cap hid (the backlog). Where the tables above say
"once" or "the smaller", read the value times the repeating reading.
