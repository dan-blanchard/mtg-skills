## Amendment, 2026-12-06: an optional trigger is no count-once reason

Card draw's count-once word "an optional trigger (plan E35 R6)" (row DRAW L2) held every
repeating trigger whose link says "you may" to one use a game, however often its event comes.
Three more rows moved that "you may" between instructions (DRAW L10, L10c, L45; MANA L45). This
amendment is the table step's C13, part one, built from the design
`~/mtg/tuner-work/cause-graph/drafts/design-c13-optional.md` (its S0 to S3) and the owner's
rulings G72, G73 and G74 of 2026-12-06, which answered the design's three questions. Proofs
with the proof kit over every card the bulk holds (35,454), outputs in
`~/mtg/tuner-work/cause-graph/impact/c13-part1/` (one `noneeds` dump per commit,
`verdict-<sha>.txt` against the commit before; main's baseline
`kit/baselines/37b47f4f…`, 413fd526). Card texts are the repository's own lookups
(`kit/card.sh`, `c13-part1/cards/`); rules are `rules-lookup` on the 2026-06-19 rules file
(`c13-part1/rules.txt`).

### The rulings used (quoted from the rulings digest, `drafts/rulings-digest.md`)

- ONE-VALUE: "A choice the controller makes ("you may") is NOT a condition: an optional effect
  reads as unconditional."
- REACH: "A ruling reaches every case that shares its reason. (...) three rulings of
  2026-12-02 had each been built on one sentence shape and left its twin (...; "you may" no
  condition, yet an optional trigger a count-once reason)."
- G55: "A conditional repeating use reads the smaller of once and the condition value times
  its repeating reading".
- G69 (MANA L10 deleted): the record's "up to" is the link's option; two cards read it wrongly
  until a parser-correction row tells the forms apart.
- G72: "A repeating optional trigger that needs a supply no input measures counts once (...):
  a card of a named kind in a graveyard to return, in a library to find, or in the card's own
  exile pile. (...) until an input for that supply is measured".
- G73: "The ruling on an Equipment's carried ability (G51) reaches a trigger printed on the
  Equipment itself (...): it needs a creature wearing it as a carried ability does, so it
  reads the one condition value under the count-once ceiling until an Equipment's carrier is a
  supply."
- G44 and G74: "Exploit and exert are optional costs, priced by the ruling on costs. (...) the
  card-draw row L10c is deleted as a cost with its supply, never as a plain "you may"." /
  "Exert's give-up is already priced by the number's exert reading (...): the slower attack
  rate is the cost, and "When you do" adds no condition. (...) With exploit's creature held as
  a cost (G44), this releases DRAW L10c."

CR 603.5: "Some triggered abilities' effects are optional (they contain "may," as in "At the
beginning of your upkeep, you may draw a card"). These abilities go on the stack when they
trigger, regardless of whether their controller intends to exercise the ability's option or
not. The choice is made when the ability resolves."

### The design's emulation, re-run first

The design was measured on main `7a2a9ae2`; main has since gained either/or outcomes S8. Its
emulation (`design-c13/emul.py`, unchanged) was re-run on this branch's S0 copy
(`c13-part1/emul/`): with the nine holds (`hold=H1,…,H9`) 26 cards move, card draw up only,
the design's list less Yennett, Cryptic Sovereign. Yennett no longer moves: since S8 its free
decline is weighed at its better arm, the "If you don't cast it, draw a card" draw at its
rate (0.6190 cards on Commander), above the cast arm even uncapped. The holds reading main's
option (`holdm=`) equal `hold=` byte for byte, and with L10, L45 and MANA L45 then dropped
move no number (facts only, 356 cards). The other way, holds reading the finished link's
option with the same rows dropped (`hold=…+drop=L10,L45,M45`, `emul/otherway.txt`), moves 7
cards: Party Thrasher 0.610 to 1.829, Lim-Dûl's Paladin 0.577 to 1.610, Redcap
Gutter-Dweller 0.289 to 0.805, Ardent Dustspeaker 0.553 to 0.619, The Vast Scrier 0.289 to
0.338 up (released: L45 no longer wrote their trigger's "may"), Conjurer's Mantle 3.048 to
1.875 and Adaptive Omnitool 2.996 to 1.858 down (caught: L10's "up to" digs made optional);
so the holds read the option as tabled (`legacy.tabled_option`).

### S0: a word row reads the records its link was read at (18435f40)

`draws._record_facts` records each `DrawRead` it reads a unit's links at (a context variable
set while `_tree_links` walks the unit); `legacy.draw_words(link, reads)` adds a word row's
words where its predicate holds on one of the link's reads (its unit's, at its verb), given
the finished link (`DrawRead.link`). A link read at no record raises (G50). Verdict against
main's baseline: numbers none, link facts none, lanes 0, scan clean.

### S1a: Yennett, Cryptic Sovereign's parse: not built

The design asked for "if its mana value is odd" written as the cast's `constraint`. Phase's
`CastFromZone.constraint` has one variant on its whole card-data, `ManaValue {comparator,
value}` (28 casts); a parity is only a filter property (`ManaValueParity`), and the strict
loader refuses an unknown tag under a content key. Phase's own form for the meaning is a
condition on the cast (Aid from the Cowl's "If it's a permanent card, you may put it onto the
battlefield": `TargetMatchesFilter`); written so (`c13-part1/s1a/`: the grammar reads one
description on the whole card-data, Yennett's), the record reads both the cast and the "If you
don't cast it" draw as conditional and adds the arms: 0.3685 / 0.6594 / 0.6190 to 0.4514 /
0.6638 / 0.6773 (limited / Brawl / Commander). The card's ruling: "If the revealed card doesn't
have an odd mana value or if that card does but you choose not to cast it, you draw a card":
one card an attack either way, which main's reading (the draw at its rate) is closer to. Not
built; with S8 Yennett does not move in S1, so no known-wrong number is carried. Left for the
owner (below).

### S1: DRAW L2 narrowed (65ef3f70)

A free "you may" on a repeating trigger the board rates is no count-once reason (ONE-VALUE,
REACH, CR 603.5). L2 (182 cards) is replaced by nine word rows, one a family of the design's
section 4, each by structure, each holding only where the link is optional as the table read it
before C13 (`legacy.tabled_option`: L10's, L10c's and L45's readings frozen), a link two
families hold being the first's (Elfhame Sanctuary L2c's, Neyam Shai Murad L2a's, Intet, the
Dreamer L2d's), so every word is one row's:

| row | family | holds | blocked by | Commander-legal cards |
|---|---|---|---|---|
| L2a | a card returned from a graveyard | `route` to_hand from Graveyard | RULED (G72): an input of the graveyard's stock by kind | 17 |
| L2b | a card returned from the card's own exile pile | to_hand from Exile | RULED (G72): the pile's size | 4 |
| L2c | a library searched or revealed for a named kind | to_hand from Library, not a dig | RULED (G72): the deck's count of the kind | 10 |
| L2d | a clause phase parked in the ability | an `Unimplemented` node in the unit | the clause read | 4 |
| L2e | an "if you do" the record does not carry | its record waits on nothing, an earlier instruction does | two record fixes | 4 |
| L2f | a draw only with the card's own removal | `reads.with_its_removal` | card draw reading it | 1 |
| L2g | a cast's unread constraint or cost | `CastFromZone` with a constraint or alternative/additional cost | the record reading them | 6 |
| L2h | an Equipment's trigger on its creature | `hosted` | G73 (built: see below) | 7, then 6 |
| L2i | a noncreature's own combat | combat trigger watching the card itself (`reads.trigger_watched`), no Creature, no Vehicle (a Vehicle reads as a creature at its combat rate, its crew unpriced: G78) | the animation read | 1 |

`reads.trigger_watched` is the shared read of the object a trigger watches (`deaths._watched`
calls it). L10's and L10c's `delete_with` L2 went (the holds read the frozen option); L45's
named L10 alone. Verdict against S0: 26 card-draw numbers up, nothing else; link facts 145
cards (`unpriced`); lanes 0; scan clean; the numbers equal the emulation's cell for cell.

The 26 movers, card draw on limited / Brawl / Commander (one value where it did not move; `c13-part1/s1-movers.txt`):

| card | limited | Brawl | Commander |
|---|---|---|---|
| Peace in Our Time | 0.654 to 2.122 | 0.744 to 2.73 | 0.792 to 3.237 |
| Mirri's Guile | 0.421 to 1.593 | 0.469 to 2.122 | 0.486 to 2.406 |
| The Second Doctor | 0.749 to 1.829 | 0.801 to 2.589 | 0.839 to 2.449 |
| Shadrix Silverquill | 0.693 to 1.533 | 0.76 to 2.33 | 0.817 to 2.291 |
| Bringer of the Blue Dawn | 0.611 to 1.387 | 0.87 to 2.362 | 1.012 to 2.481 |
| Sylvan Library | 0.296 to 1.109 | 0.303 to 1.284 | 0.318 to 1.49 |
| Jeskai Ascendancy | 0.191 to 0.455 | 0.198 to 0.523 | 0.206 to 0.618 |
| Sentry Oak | 0.173 to 0.383 | 0.19 to 0.582 | 0.204 to 0.573 |
| Smuggler's Copter | 0.197 to 0.307 | 0.203 to 0.354 | 0.208 to 0.408 |
| Academy Wall | 0.199 to 0.333 | 0.208 to 0.461 | 0.214 to 0.406 |
| Isperia, Supreme Judge | 0.512 | 0.699 to 0.86 | 0.785 to 0.888 |
| Hakbal of the Surging Soul | 0.621 to 0.655 | 0.789 to 0.951 | 0.787 to 0.886 |
| Gate to the Afterlife | 0.191 to 0.228 | 0.117 | 0.206 to 0.303 |
| Aesi, Tyrant of Gyre Strait | 0.296 to 0.326 | 0.482 to 0.623 | 0.52 to 0.617 |
| Daredevil, Man Without Fear | 0.375 to 0.384 | 0.401 to 0.544 | 0.419 to 0.514 |
| Wanda's Vision | 0.339 | 0.525 | 0.594 to 0.64 |
| Underdark Beholder (legal nowhere) | 0.215 | 0.362 to 0.425 | 0.39 to 0.419 |
| Blurry Beeble (legal nowhere) | 0.16 to 0.189 | 0.169 to 0.191 | 0.152 |
| Daring Saboteur | 0.141 to 0.145 | 0.163 to 0.175 | 0.144 |
| Jeskai Elder | 0.141 to 0.145 | 0.163 to 0.175 | 0.144 |
| Moon-Circuit Hacker | 0.187 to 0.189 | 0.199 to 0.222 | 0.192 |
| Neurok Commando | 0.441 | 0.625 to 0.633 | 0.545 |
| Ninja of the Deep Hours | 0.509 | 0.73 to 0.74 | 0.692 |
| Ohran Viper | 0.441 | 0.625 to 0.633 | 0.545 |
| Shadowmage Infiltrator | 0.441 | 0.625 to 0.633 | 0.545 |
| Wharf Infiltrator | 0.141 to 0.145 | 0.163 to 0.175 | 0.144 |

Hand values on Commander (`c13-part1/pieces-s1.txt`; the uses are the number's use profile,
`draw_impact.uses`): Bringer of the Blue Dawn ("At the beginning of your upkeep, you may draw
two cards.") 1.3057 uses x 2 x 0.95 = 2.4808; Peace in Our Time (your own "may" on your turn)
3.4075 x 0.95 = 3.2371; Mirri's Guile (look at three, put back) 3.3762 x 3 x 0.95 x 0.25 =
2.4055; Jeskai Ascendancy (a loot on each noncreature cast) 2.6029 x 0.95 = 2.4728 drawn and
discarded, x 0.25 = 0.6182; Hakbal of the Surging Soul (the free decline at its better arm)
0.7118 x 0.95 = 0.6762 plus its explores 0.2097 = 0.8859. Each of the 26 read: a free "you
may" (or the controller's own share of "each player may" / "that player may": Peace in Our
Time, The Second Doctor; or a free decline: Hakbal) on a trigger whose event the board rates
(a step, its own combat, a landfall, a cast of yours, a creature of yours dying, a creature
attacking you), giving nothing up and needing no supply; Peace in Our Time's "If they do, they
can't attack this turn" and Sylvan Library's "pay 4 life or put the card on top" are no card
given up (the second read as the put-back, a filter).

### S2: DRAW L10 deleted (7733eb3b)

The record's "up to" is the controller's option (G69 by REACH; CR 107.1c). No number moves;
`optional` on 188 links of 181 cards. Inscribed Tablet's put ("Put a land card from among them
into your hand", no "may") reads `optional`: KNOWN WRONG, pinned
(`test_known_wrong_inscribed_tablets_put_reads_optional`), on the backlog beside G69's two
cards. Verdict against S1: numbers none, facts 181 cards (draw), lanes 0; the scan found L45's
stated count stale (162 stated, 161: Trail of Crumbs no longer turned once L10 went), so that
verdict reads PROOF NOT VALID; S3 deleted L45, and S3 against S1 is clean (below).

### S3: DRAW L45 and MANA L45 deleted (8d1a6dc2)

A trigger's "may" is held once, where the record writes it, and an "if you do" waits on it. No
number moves: card draw's `optional` on 177 cards, mana's on 15; `mana_impact.chooses` reads
nothing differently (its floor never binds on a use that adds mana: every mana number equal,
and Larval Scoutlander and Done for the Day pinned). Done for the Day's Treasure reads no option
against its text ("you may get {TK} or create a Treasure token": the record holds the "may" on
the ticket): KNOWN WRONG, pinned, on the backlog. Knollspine Dragon's draw is no option of its
own (its "may" is the discard's, carried). Verdict S3 against S1 (`verdict-8d1a6dc2-vs-
65ef3f70.txt`): numbers none, facts 370 cards (draw 358, mana 15), lanes 0, both scans clean.

### G73: an Equipment's own trigger at the condition value (537c47d7)

Row L2h words such a link "a condition" (`legacy.A_CONDITION`, the word card draw gives a
conditional link) in place of the optional trigger's word: the one condition value under the
count-once ceiling. Seven cards down, card draw only (limited / Brawl / Commander): Mask of
Memory 0.986 / 0.913 / 1.042 to 0.754 / 0.639 / 0.889; Rogue's Gloves and Mask of Riddles
0.788 / 0.731 / 0.833 to 0.603 / 0.512 / 0.711; Sword of Light and Shadow 0.765 / 0.693 /
0.826 to 0.569 / 0.485 / 0.699 (also held by L2a); Infiltration Lens 0.524 / 0.502 / 0.683 to
0.367 / 0.352 / 0.478; Skeleton Key 0.197 / 0.183 / 0.208 to 0.151 / 0.128 / 0.178; Bob the
Claymore (legal nowhere) 0.529 / 0.451 / 0.650 to 0.370 / 0.316 / 0.455. By hand, Commander:
Mask of Memory ("you may draw two cards. If you do, discard a card"): 1.0693 uses at its combat
rate x 0.95 x 0.70 = 0.7111; 2 drawn, 1 discarded: 0.7111 + 0.7111 x 0.25 = 0.8889, under once
(0.8773 x 0.95 x 1.25 = 1.0418); Skeleton Key (a loot): 0.7111 x 0.25 = 0.1778. The commit
stated L2h's count as 7; the scan recounts 6 (Foot Chopper's and Saw's links read "a
condition" already), so its verdict reads PROOF NOT VALID on that row alone (numbers: the
seven; facts 9 cards; lanes 0); S5 states 6.

### S5: a keyword action's give-up is a cost; DRAW L10c deleted (bdfab69f)

The owner's G44 and G74 (CR 702.110a: ""Exploit" means "When this creature enters, you may
sacrifice a creature.""; CR 701.43a: "To exert a permanent, you choose to have it not untap
during your next untap step."). The record already held the action's "you may" (written
`keyword`) and its payment on each instruction the action buys; `terms.keyword_action_paid`
reads that payment as a cost: exploit's creature a plain creature given up
(`creatures_given`, the links' `sacrifices`), exert's give-up priced by the number's own
exert reading, and the action's "may" no option of the instruction, whose own "may" stands
(Sidisi, Undead Vizier's "you may search your library"; a first build that dropped it too
moved that link's `optional`, caught by the dump and fixed before the commit). L10c then
turns nothing and goes. No number moves: Watchful Naga 0.363 and Anep, Vizier of Hazoret
0.545 on Commander (main's, G74), Vulturous Aven's draw `sacrifices` 1 (its trigger is once:
an exploit is the card's own entering). Link facts: `sacrifices` 0 to 1 on 14 cards' links
(draw 6, leave 8, death 4: Silumgar Butcher, Loathsome Curator, Minister of Pain,
Rot-Tide Gargantua, …), each a one-shot whose number reads no supply cap.Verdict against the G73 commit: numbers none, link facts 14 cards (the `sacrifices` above),
lanes 0, this commit's scan clean (the verdict line reads PROOF NOT VALID only for the G73
commit's stale L2h count).

### What is left, and what it needs

- S1a (Yennett, Cryptic Sovereign): carried as a known-wrong fact (G77): phase drops 'if its
  mana value is odd' and its cast constraint has no parity form; no number moves (each attack
  gives one card either way). Pinned by
  `test_known_wrong_yennetts_cast_has_no_parity_constraint`, on the backlog.
- The nine rows' blockers (their `blocked_by`); L2a, L2b, L2c are ruled (G72) and wait on a
  measured supply; L2h is ruled (G73) and waits on an Equipment's carrier read as a supply.
- G73 by its reason reaches an Equipment's trigger with no "may" (29 cards on the bulk with
  such a repeating card-draw link: Skullclamp, Sword of Fire and Ice, Trepanation Blade, …),
  not built: to measure and confirm first (backlog).
- Known-wrong facts, no number: Inscribed Tablet's `optional` (S2), Done for the Day's
  Treasure (S3); Moon-Circuit Hacker's discard "unless this creature entered this turn" read
  always (pre-existing, the design's section 4).
- G62 (an "if you do" after a free "you may") is its own slice (the design's S6).

### The checks on the last code commit (bdfab69f)

- The kit's full dump against main's baseline (`verdict-bdfab69f-vs-main.txt`): numbers moved
  `gained` only, on 33 cards (S1's 26 up, G73's 7 down); link facts 479 cards (draw 459,
  mana 15, leave 8, death 4); lanes 0; need pages, Commander (505 needs) and Historic Brawl
  (344): none changed in order or value; scans clean. VERDICT: nothing the tuner reads moved
  (no scoring run needed).
- CI's checks (`tools/ci.sh`, `ci-bdfab69f.txt`): ruff, format, ty clean; every suite passes
  (mtg-utils 14,409 passed).
- The standing checks (`standing-checks-bdfab69f.txt`, moved into `c13-part1/` with
  `standing-tree-bdfab69f.json` and `draw-check-bdfab69f.txt`): a/b PASS (40), c PASS. The
  card-draw check: rank agreement 0.471 over 756 rows (0.470 before), median predicted over
  measured 0.912 (0.911), 198 rows off by more than a factor of two (198); of the movers only
  Academy Wall (1.511) and Wharf Infiltrator (0.750) are among its rows.
- The tables (from the code): DRAW 19 rows (seventeen blocked), MANA 8 (seven blocked), DEATH
  21 (eighteen blocked), USES 2 (one blocked) on main 413fd526, where the slice was built
  and reviewed; rebased by the coordinator onto main 195180e4 ("five rulings built", which
  deleted DRAW L64 and DEATH L5c and L17b): DRAW 18 rows (sixteen blocked), MANA 8 (seven
  blocked), DEATH 19 (sixteen blocked), USES 2 (one blocked). The dumps, scans, CI and
  standing checks named above are of the commits before that rebase; the coordinator's CI
  and whole-bulk verdict on the rebased head are in `impact/review-c13-part1/`.

### What the review left (`drafts/review-c13-part1.md`, MERGE AFTER TEXT FIXES)

- F1: G77 (the coordinator's, under the owner's delegation) carries Yennett, Cryptic
  Sovereign's dropped parity as a known-wrong fact: phase drops 'if its mana value is odd' and
  its cast constraint has no parity form; no number moves (each attack gives one card either
  way). A test pins it; the backlog holds it until phase types the parity.
- F2: W9 and L2i said "no Vehicle (whose crew the number reads)"; the card-draw number does not
  read crew (`draws._tree_links` does not hold "it needs crew"), so a Vehicle's trigger reads
  as a creature's at its combat rate, crew unpriced, as mandatory Vehicle triggers already did
  on main (Great Gilded Boat, Boosted Sloop). Smuggler's Copter's 0.208 to 0.408 on Commander
  is that reading, by G78 ("A Vehicle's own optional trigger repeats as every other Vehicle's
  trigger already does in card draw; its crew stays unpriced there for now"). Corrected in the
  row's reason and W9's docstring; "crew unpriced in card draw" is on the backlog.
- F3: L2b's family (`to_hand` from exile) misses a cast from the card's own exile pile
  (Kylox's Voltstrider, Goliath Daydreamer, Jeleva, Nephalia's Scourge, Boiling Rock Rioter:
  "you may cast ... from among cards exiled with it"), G72's reason; "an amount counted off
  the board" holds them today, so no number moves. On the backlog.
- F4: Isperia, Supreme Judge's "Whenever a creature attacks you or a planeswalker you control"
  is rated as its own attack; the text needs the rate at which opponents' creatures attack
  you: an undercount. On the backlog.
- The reviewer read all 26 risers and found each a free "you may" on a rated trigger, nothing
  given up, no supply needed. The yardstick (limited, predicted over measured) has no rows for
  the big step-trigger risers (Peace in Our Time, Mirri's Guile, Bringer of the Blue Dawn,
  Sylvan Library); the kinds it does measure read at or under measured: combat damage to a
  player 0.75 (17 rows), attack triggers 0.78 (16), narrow cast triggers 0.80 (14), end step
  0.90 (5), broad cast triggers 1.06 (7); the two beginning-of-combat rows lean high (1.33,
  1.45).
- Sylvan Library's number reads only the put-back arm (2 drawn, 2 put back: filtered) and never
  "pay 4 life"; Shadrix Silverquill's reads the draw mode targeting you and leaves unpriced the
  mode another player must get ("Each mode must target a different player."). Both on the
  backlog.
