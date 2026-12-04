## Amendment, 2026-12-02: the card-draw number

The card family gets its number, the sister of the mana number, built on the same
`Board`, the same arrival and stays and the same conservative rule. `links/draw_impact.py`:
`cards_gained(card, board, deck=)` is the cards a card is expected to gain its controller
over a game, per seen copy. Every input is read from `data/draws.json`, E37's data file
(`~/mtg/tuner-work/cause-graph/impact/e37/draws.json`, written by `impact/e37_draw_inputs.py`,
reviewed in `drafts/review-e37.md` and verified in two rounds, the last in
`drafts/verify-e37-round2.md`), copied byte for byte (until slice C; since then
`data/general_inputs.json`, the amendment "one general formula for every effect"); a test
pins its digest and that the module holds no number but 0 and 1. **Nothing reads the number yet**: the `card_draw` role,
its row and its search are unchanged (the row is the next slice), and `mana_made`, `impact`
and `bodies` are byte-identical over the Commander-legal pool on the three boards
(`impact/slice-b/numbers_identity.py`, 32,573 cards, 0 differences).

**What it counts** (the owner's rulings of 2026-12-01 and 2026-12-02). A link's use moves
`Cards(gained, taken, filtered)`; its worth is gained less taken plus a filtered card at the
stated quarter. Yours only (`gains_cards`, and `selects_cards` for the filtering). Links of
one ability unit are added (Opt's scry and draw; Deduce's card and Clue), exclusive outcomes
of the unit weighed, never added (R13 below), the best of its modes; units are then summed
by the shared rule (`impact.sum_by_ability`: cycling, which spends the card, is the
alternative to casting it; a trigger on cycling the card rides on its cycling and is added
to it). By route: a draw or move to hand its amount (an X at the shared stated X, any other
count at the mana number's stated `UNCOUNTED`); a wheel gives up the hand at the start of
its turn after the draw, less itself; an explore and a Map's crack a land at the deck's land
share (`DrawDeck`; with none, the card is one filtered card), the rest filtered, the land the
explore's own rule (CR 701.44a) and no condition; a Blood's crack a card drawn and one
discarded, the discard filtered; a play by its window (a static play off the top its stated
cards a turn, with no delivered share past them); a tutor to the top of its searcher's
library one filtered card (R14).

**The owner's rulings of 2026-12-02 on the review (R13, R14).** R13: exclusive outcomes of
one ability are weighed by chance, never added: a die's results table by the share of the
die each row covers (CR 706.1a: "the die must have N equally likely outcomes"; 706.3a), one
coin flip at a half (CR 705.1: "equal likelihood that either side lands face up"; 705.2), a
mode chosen at random at its share; an "instead" or "otherwise" the arm its condition gives
at that condition's measured value (`condition.own` where the condition is its controller's
own, `condition.other` otherwise, in place of the delivered share as for any conditional
link; since 2026-12-02 the delivered share times the one condition value, the amendment "one
value for every condition") and the other arm at the rest of it; a vote (will of the council: the choice with
more votes, the cards' own text; CR 701.38a defines only how players vote, "each player,
starting with a specified player and proceeding in turn order, chooses one of those
choices") at its smaller outcome, stated, nothing measuring votes. R14: a tutor to the top
counts one filtered card at the stated quarter, where the search puts the cards it finds on
top (`DrawLink.to_top`; 46 cards). The outcomes are read off phase's structure
by the shared `reads.exclusive_arms` (a `RollDie`'s rows, a `FlipCoins`' win and loss, a
`TopVotes` vote's choices, a random `modal`'s modes through `reads.random_mode_count`, which
the removal number's `random_modes` now reads too; an `*Instead` condition's sub-ability
and the instruction before it, with its `else_ability` the replaced instruction's
continuation; an "if" with an `else_ability`; an "if you don't", phase's `Not` of
`EffectOutcome`, with its chain to a new sentence as an "instead"'s (fix round 2), against
the instruction it asks about) and carried on each link as
`DrawLink.branch` (`draws.Branch`: group, kind, arm, the share where the rules fix it, whether
the condition is its controller's own). An "instead"'s replacement ends at a new sentence
(phase's `sub_link: SequentialSibling`: Take the Fall's "Draw a card." resolves in either
arm), and an instruction an "instead" asks about ("If a creature card was discarded this
way" — Lukka, Wayward Bonder) resolves in both arms. The new-sentence mark is a
heuristic: Aang's Journey's new sentence carries none and reads right only because phase
copies the continuation into `else_ability`, and Burning Curiosity's both-arm play reads
"those cards" at the taken arm's count. Where no chance is read the smaller outcome is
taken, stated and listed: a vote (R15 below), a die with a modifier or more than one die,
flips until a loss. A council's dilemma vote (each vote has its effect) has no arms. In an "if you don't", a link that already reads the doing it asks
about at its own value (an optional link, one another player decides, a play at its
window's share: Bane, Lord of Darkness) keeps that value and is not weighed twice. The
round changed 112 cards' numbers through R13 (271 in all) (`impact/slice-b-fix1/compare.py` over
`pool_after.py`, against the review's `pool-29a74729.json`), among them Contact Other
Plane 5.91 to 1.67 on limited (1.67 by hand), Fblthp, the Lost 1.71 to 1.29, Sail into the
West 6.44 to 1.43, Nothic 3.22 to 0.58, Finale of Revelation 3.93 to 1.99 and Field Research
3.26 to 2.11. The round's other fixes: an own-cast trigger ("When you cast this spell") is a
cast-delivered one-shot (`reads.is_self_cast_trigger`; Kozilek, Butcher of Truth); a step on
every player's turn that gives only the active player skips the cast turn's passed step
(Howling Mine 0.413 to 0.401); a Saga chapter goes off on its chapter's turn
(`impact.at_chapter`, shared with the removal number); a "when you cycle" trigger takes its
card's cycling keyword's share and is added to the cycling draw (Krosan Tusker 0.295 to
0.521); a static play off the top takes no further share (Future Sight 0.817 to 0.887).

**Fix round 2 (the owner's rulings R15 and R16 of 2026-12-02, and the verification's
fixes).** R15: a vote stays at its smaller outcome on every board. With two voters the
controller can force or win a tie, and Plea for Power, Coercive Portal, Galadriel,
Elven-Queen and Sail into the West's embark give a tie to the draw ("or the vote is tied",
their own text), so on the limited and Brawl boards their draw is certain where the number
reads the smaller outcome: a known limit. R16: several coin flips at once read their exact
expected value, each flip a half (CR 705.1: "equal likelihood that either side lands face
up"), the arm a flip gives resolving once a flip (`reads.flip_count`, `Branch.times`);
"Flip that many coins" after the ability's own choice of a number reads the least it can
choose, the conservative reading where no ruling reads the choice (Yusri, Fortune's Flame:
one flip, 0 to 0.285 on limited; superseded by G12, below). Friend or foe is the controller's own choice and reads as
a spell's modes do, the best label for them (Khorvath's Fury 0 to 0.654, Virtus's Maneuver
0 to 0.740). A modified die stays at its smaller outcome. The fixes: an "if you don't"'s
arm runs to the end of its sentence chain as an "instead"'s does (Covenant of Minds' five
cards weighed at `condition.other`, 3.27 to 1.68, since 2026-12-02 the one condition value; Lim-Dûl's Paladin, Braids, Arisen
Nightmare, Braids's Frightful Return, Tell Me What You See, and Cosima, God of the Voyage's
granted trigger); a search takes the outcome of the put that decides where its cards go
where the search itself sits in none (Distant Memories 1.82 to 1.46, Scholar of New
Horizons, Loyal Inventor); an "if you don't" after a dig's keep reads the dig as found, as
every typed dig is read, its own arm then giving nothing (fix G: Contagious Vorrac 0.71 to
1.42, Blossom Prancer, Rosecot Knight, Pulsar Squadron Ace, Adventure Awaits, Inscribed
Tablet; a typed dig's hit rate from the deck is the next slice's). Eighteen cards' numbers
moved, each by one of these (`impact/slice-b-fix2/compare.py` over `pool_after.py`, against
`slice-b-fix1/pool-bbe7b528.json`); `mana_made`, `impact` and `bodies` stay byte-identical
to main 2ba4d420 on the three boards.

The inputs, as corrected by slice C (the amendment "one general formula for every effect"
below; until then the number read E37's `data/draws.json`: a flat 0.97 for a cast-delivered
link, the measured cards per use 0.921 / 0.951 for every other, the Clue's cracking table
composed with the board's reaches, and cycling by route, plain 0.274 / landcycling 0.328).
Every figure is read from `data/general_inputs.json`, written by
`impact/general_inputs.py` from E37's re-derived `impact/e37/draws.json`:

| input | read as | status (limited / Brawl / Commander) | source |
|---|---|---|---|
| `delivered_share` 0.95 | the share of a gaining link's amount a use delivers, cast-delivered or not (the measured 0.968 / 0.967 / 0.976 / 0.969 of draws a cast delivers and 0.921 / 0.951 per use of a draw ability beside it as checks) | stated / stated / stated | the owner's ruling G6 of 2026-12-02 |
| `condition` 0.70 (until 2026-12-02 `condition.own` 0.780 / `.other` 0.498 / `.may` 0.90, in place of the share) | the delivered share TIMES it for a conditional link or one another player can stop, whoever's the condition; an optional link reads as unconditional (the amendment "one value for every condition") | measured, thin, on one-shot cast-delivered draws, loots and tutors, carried to every other link (`input_status` also marks a one-shot return to hand measured: a limit, the amendment "one value for every condition") / carried / carried | `e39/pooled.json` (E39) |
| `cycled.nonland` 0.3125 / `.land` 0.060 | one card at the cycled share a seen copy, plain cycling and typecycling alike | measured at {2} (both routes pooled) and on lands, carried at other costs / carried / carried | `e35a/cycling.SET.json` |
| `cast_trigger.broad` 0.812 (arrival 0.256) / `.narrow` 0.309 (0.192) | uses per turn out of a trigger on your own cast, the arrival round on the turn a copy arrives: a general input about how a trigger is delivered, resting on few cards | measured, thin, on E37's 24 card-sets, carried on every other card / carried / carried | `verify-e37/v4_cast_trig_pool.json` |
| `token_cracked` 0.698 | tokens cracked per Clue, Blood or Map token made, whatever its turn | measured on Clues, carried to Blood and Map / carried / carried | `e37/clue.*.parquet`, the crude overall share (G5) |
| `crack` | Clue 1; Blood drawn 1, discarded 1; Map an explore | stated (the rules, CR 111.10f, 111.10g, 111.10s, 701.44a) | |
| `hand_by_turn` | a wheel's hand given up, less the wheel itself | measured / carried / carried | `e35b1/e35b1.json` |
| `stated` | a filtered card 0.25; an impulse this turn 0.5; to the end of your next turn, no end or free 0.75; off the top 0.5 a turn | stated | the owner, 2026-12-01 |
| a die's row, a flip, a random mode | the chance by the rules (CR 706.1a, 706.3a, 705.1), several flips at once each a half | the rules | R13, R16 |
| friend or foe; a count the player chooses | the controller's best label, as a spell's modes; the best for the thing counted (Yusri, Fortune's Flame's five flips) | the controller's choice | R16; G12 |
| `the smaller outcome` | a vote (R13, R15), and outcomes no chance is read for (a modified die, several dice, flips until a loss) | stated | R13, R15, R16; the rest the conservative reading |

`draw_impact.input_status(name, board, link)` reads each entry's per-board flags, and an
input measured on limited is carried for a link outside the population it was measured on:
a cast-trigger group outside its card-sets, the nonland cycled share at a cost other than
{2}, the share cracked on a Blood or a Map. (Before slice C it also marked the flat cast
share carried on 2,034 of the 2,714 links reading it and the cards per use on 2,408 of
2,717: `impact/slice-b-fix1/draw-census-<sha>.txt`.)

From the `Board`: arrival and stays, the one use-rate table (ruling 9) for activated
abilities (the stated `spare_mana` where it has no kind: an X), the rules' rate for a step
trigger (a trigger on every player's step is a use a turn of each; where "that player"
gains, only yours), the measured combat, land-drop and leave rates. `step_trigger.end_step`
is marked read in the file but its status is provisional (one agent's rows): the number does
not read it, and an end-step trigger takes the rules' rate (until slice C; since then
`data/general_inputs.json`, the amendment "one general formula for every effect", which holds
no such entry).

**What it reads of a link.** `DrawLink` gains the facts the use count reads
(`deaths.unit_use_facts`: step, turns, combat, watched, landfall, the use-rate kind,
sickness, loyalty, X, sacrifices, spends, counters, a mode chosen at random, a Saga
chapter's number), its `unit`, `cast`, `cycling` (CR 702.29a, 702.29e), `branch` (R13) and
`spells`, the breadth of a trigger on your own cast
(`reads.cast_trigger_breadth`: broad for any spell, a bare noncreature or instant-or-sorcery
filter; narrow for any other, a named zone, or the second spell each turn, phase's
`NthSpellThisTurn`), which reproduces E37's 24 card-sets. A loyalty ability is priced as
the activated ability it is (CR 606.2), as in the mana family. Phase types "Whenever you
play a land or cast a spell" as two units: units next to each other that differ only in
their event are one ability, counted once (The Endstone; a limit: two printed triggers
alike in all else would merge). Plan E35's R6 words join `unpriced`: a repeatable trigger
on an event the card family did not measure, or an optional one, counts once.

**The yardstick** (`impact/draw_check.py`, in `standing_checks.sh`, reported with no
threshold; output `impact/slice-b/draw-check-<sha>.txt`): the number on `LIMITED` against
`e35b2-yardstick.r2.parquet` per seen copy, gross cards gained for the same links, with the
verification's exclusions, the backlog's misread cards and, since fix round 1, the cards of
the review's findings 2 and 7 left to the next slice (`NEXT_SLICE`: two rows, Inscribed
Tablet and Vivien Reid, out of the limited sets; 46 rows out, 757 compared). The number's
side for a row is the number's own sum over the row's links (`draw_impact._by_unit`, then
`sum_by_ability`), no longer the largest of its abilities:

| form | rows | rank agreement | predicted / measured: median (25th to 75th) |
|---|---|---|---|
| one-shot | 136 | 0.68 | 0.90 (0.86 to 0.97) |
| one-shot by use | 133 | 0.45 | 1.74 (0.90 to 2.74) |
| repeatable | 413 | 0.31 | 0.89 (0.57 to 1.40) |
| token maker | 74 | 0.64 | 0.95 (0.85 to 1.23) |
| all | 756 | 0.43 | 0.93 (0.71 to 1.41) |

(Fix round 2: two rows moved, Braids's Frightful Return's chapter III, 3.24 to 1.75, and
Braids, Arisen Nightmare, 1.57 to 0.87; `draw-check-<sha>.txt`.) 197 rows are off by more
than two times (198 at fix round 1), by cause: a one-shot use (a land or artifact that
sacrifices itself, a Saga chapter, a leave trigger) counted once at the card's arrival where
players used it far less (58); a link the conservative rule or R6 counts once (89, five of
them token makers: a condition, a count, an optional trigger, an unmeasured event), low
where the event comes often and high where seldom; a rate or cards per use (44 repeatables,
6 token makers: activated abilities whose own text lowers their cost read at full mana, the
use-rate table's cost-4+ row, a draw that is one mode of a bigger ability, a discover cast
rather than kept); an adventure's creature face (1). Inscribed Tablet's excess at 29a74729
(listed then as a one-shot use) was its "otherwise, draw a card" added to its dig with the
land taken as certain: the first is fixed by R13, the second is the typed-dig misread
(finding 7), so the row is out until the next slice. The one-shot side reads about a tenth
low, as the verification found the measured side reads a few percent high per held copy.

**E36, in sample only** (ruling 9): the 104 activated abilities that gain cards are used
1.24 times as often as a table refitted without them predicts (1.09 to 1.42; by cost row
0.80 / 1.34 / 1.13 / 1.65), measured but not shown to predict on held-out sets, so the one
pooled table stands.

**The census** (`impact/slice-b-fix1/draw_census.py`, `draw-census-<sha>.txt`; the first
run's in `impact/slice-b/`): 7,479 counted links; 6,673 cards with a number on limited
(6,672 Brawl, 6,674 Commander); 1,769 repeatable links counted once, chiefly R6's unmeasured
events (693), a condition (579), a count (259) and an optional trigger (221). **The top of
every board is mostly link misreads, not what the cards' text says.** On limited the top
ten are Tenuous Truce (11.6), Jin-Gitaxias, Core Augur (8.4, the one that reads as its
text: seven cards each end step), Curse of Obsession, Wheel and Deal, Variable Chaser // Arc
of Fortune, Super Intelligence, Well of Ideas, Jace, Memory Adept, Atraxa, Grand Unifier and
Chandra, Hope's Beacon; on Commander Tenuous Truce reads 30.3, Curse of Obsession 24.3,
Super Intelligence 16.1, Well of Ideas 16.0 and Righteous Authority 12.2. The causes, none
worked around in the number, each in the backlog with its count: a step trigger of one other
player or of an enchanted object read as yours on every turn (8 cards: those five, Oath of
Scholars, Oath of Ghouls, Asylum Visitor; the review's finding 2; they top every board until
the next slice fixes the link fact), and a discard of the whole hand in another ability of
the same card never netted (Curse of Obsession's and Song of Creation's end step); another
player's gain or cast read as yours (Wheel and Deal's targeted opponents' seven; the
opponent's free cast of Allure of the Unknown and Itazura, Lingering Wick); wheels that net
no hand, "may discard their hand" and "shuffle their hand" (7 cards: Variable Chaser // Arc
of Fortune, Raphael's Technique, Snort, Sway of the Stars, Ruin Grinder, Sail into the West's
embark, Wheel and Deal); discards missed (Breakthrough; Careful Consideration, whose
"instead that player draws" reads no player of yours since R13 weighs it, so it reads low);
"up to N" read as N (26 cards with N of three or more; Atraxa at eight); a play's amount read
as the cards exiled rather than the cards it lets you cast (Chandra, Hope's Beacon's five);
conditions near impossible read at the one condition value 0.70 (until 2026-12-02 `condition.other` 0.498; Fiery Gambit's three flips,
Heaven Sent's "an opponent has 0 or less life", Tallyman of Nurgle's seven deaths) or
dropped (Stillness in Motion, Sab-Sunen); Jace, Memory Adept's ultimate ("Any number of
target players each draw twenty cards", played as a mill) read as twenty cards of yours, a
player you pick (ruling 2); Valakut Exploration's window, Fact or Fiction's piles
and typed digs read as certain hits (Tezzeret, Agent of Bolas; Vivien Reid; Inscribed
Tablet: the review's finding 7, the next slice with finding 2).

**Known limits** (each in the backlog): the link misreads above; an "if cast from a
graveyard" condition read at the one condition value 0.70 (until 2026-12-02 `condition.own`
0.78), though a cast from the hand never meets it (From Father to Son, Plunder the
Trollshaws, Increasing Ambition, Secrets of the Key; Twinned Vision's "wasn't cast from your
hand" likewise); the smaller outcome taken where no chance is read (a modified die: Diviner's Portent, The
Deck of Many Things; a vote, though with two voters the controller can force a tie its
card gives to the draw: R15's tie case, Plea for Power, Coercive Portal, Galadriel,
Elven-Queen, Sail into the West), and a council's dilemma vote's choices read as if each
happened once; a typed dig read as a certain hit, an "if you don't" after
it then giving nothing (fix G; its hit rate from the deck is the next slice's); a one-card
look whose type check phase writes on the put ("If it's a Zombie card, you may … put it
into your hand. If you don't put the card into your hand" — Archghoul of Thraben, Cabaretti
Ascendancy, Gathering Stone, Territory Culler) still weighs the keep
by the rest of the condition value; a "you may … If you do / Otherwise" reads the condition
value for the "if you do" arm, so the "otherwise" draw keeps the rest, 0.30 (Petals of
Insight; 0.22 until 2026-12-02); an arm that puts
the cards onto the battlefield or casts them free holds no link of the family, so its other
arm is read alone at the rest of the condition's value (Beseech the Mirror, Thunderous
Debut, Zuko's Conviction, From Father to Son); R14 reads only a search put on top
(Long-Term Plans' "third from the top" reads nothing) and Green Sun's Zenith's search reads
as a selection by its put of the card itself into the library (its found card goes onto the
battlefield). **Exclusive outcomes phase leaves unstructured are still added** (the
verification's finding 2; a `misparsed_shapes` row each where fixable): Advice from the
Fae's "otherwise" is `Unimplemented`, so two cards and one are added; Reclaim the Wastes'
"instead of one" was an extra search, so one land and two (a `misparsed_shapes` row since
2026-12-02 writes it as phase's kicked "instead", weighed by R13: 1.26 on limited, not 1.78);
The Five Doctors' kicked "onto the
battlefield instead" is an extra move, its five to the hand never weighed; Sorcerer's
Strongbox's draw sits outside the flip's win and its sacrifice is dropped (three cards a
use, repeatable); Mutalith Vortex Beast's "flip a coin for each opponent you have. For each
flip you win, draw a card" is typed as one flip with no outcome and an unconditional draw,
so it reads a card on every board where R16 would read half a card an opponent, unlike
Yusri, Fortune's Flame; Covenant of Minds' opponent's choice is `Unimplemented`, so its
three cards to the hand have no link. **Arms that hold no link** (findings 6 and 7):
Careful Consideration's taken draw is a player of no side; Farsight Ritual's unbargained
dig has no link (2.02 against 2.41 by R13); Deliver Unto Evil's "otherwise" arm is missing;
Compleat Devotion is typed "instead" (`TargetHasKeywordInstead`) though its pump and draw
both happen (harmless: no link in the pump arm); Burning Curiosity's both-arm play reads
"those cards" at the taken arm's 3 (2.78 by R13). **A Saga chapter goes off on its
chapter's turn but is counted in every game that reaches the Saga's cast** (the shared
`impact.at_chapter`, in the removal number too: only 0.656 of the games reaching a
mana-value-5 Saga's cast reach its chapter III on limited, 0.782 on Commander; a fix moves
the removal number, so it is its own slice with a scoring run: All Good Things... reads
3.76; fixed by the amendment "how often and when"), and a chapter's "exile a card from your
hand" is not subtracted. **Causes in the
top 40 named nowhere else**: Shang-Chi, Aetherflux Conduit and Glorious Purpose (a
threshold near out of reach, counted once at the arrival share) and Pain's Reward (the
high bidder read as you). Counting once can outrank the priced count of the same ability (Agency Coroner's
"draw two instead" counted once at 0.73 uses against its priced draw's 0.27: the shared rule,
the owner's to read); Gamble's random discard counts as a filtered card by the loot reading;
Windfall reads nothing, its draws read as the hand given up where its text draws the greatest
number any player discarded; flashback's second cast is not counted (Faithless Looting, Think
Twice); with no `DrawDeck`, an explore's or a Map's land share is a stated nothing (the card
one filtered card); two printed triggers alike in all but their event merge as one ability
(River Kelpie, Market Gnome); `draw_impact.uses` repeats `mana_impact.uses`' opening.
