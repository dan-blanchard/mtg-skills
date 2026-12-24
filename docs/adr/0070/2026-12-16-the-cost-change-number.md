## Amendment, 2026-12-16: the cost-change number

`links/cost_impact.py`, `mana_saved(card, board, deck=None)`: the mana a card's cost
changes (`links.cost_changes`) are worth to its controller over a game, per seen copy,
in MANA. Its parts are kept apart (`ManaSaved`), each a `Part` with a status
(`measured`, `carried`, `stated`, `unsized`) and its reason words. It is built as
`life_impact.life_moved` and `graveyard_impact.graveyard_cards_moved` are: the shared
use machinery and no number typed into the module but 0 and 1 (a test). Nothing reads
it.

**The rules** (`rules-lookup`):
- CR 601.2f: the total cost is the mana cost plus increases, minus reductions.
- CR 118.7a: "Effects that reduce a cost by an amount of generic mana affect only the
  generic mana component of that cost".
- CR 118.7b: a coloured reduction the cost does not ask for reduces generic mana.

**The parts and their inputs:**

| part | what | inputs | status |
|---|---|---|---|
| YOURS | your own other spells: a static while the card is out (a Medallion), a one-shot ("the next spell you cast this turn"), a reduction lasting the turn | the amount (generic plus coloured symbols, CR 118.7b) times your casts of the matching group over the card's stay; the condition value for a state condition | `stated` (the amount is a ceiling) over `carried` casts |
| ABILITIES | your abilities' costs (equip, activated abilities, an action, the card's own ability) | none | `unsized`; `deck=` counts the deck cards it touches |
| THEIRS | a symmetric reducer's saving to your opponents (their gain is your cost) | none | `unsized`: no opposing cast rate |
| TAX_THEIRS | a tax on opponents' spells (`taxes_opponents`) | none | `unsized`: no opposing cast rate |
| TAX_YOURS | a raise on your own other spells (`taxes_you`), negative | as YOURS | `stated` over `carried` |
| OWN_ARRIVAL | the card's own discount or raise (affinity, undaunted, offering, emerge, "costs {1} less for each", strive) and the pay-instead keywords | none: 0 mana | `unsized`, with "its own arrival" and where it is read |

- **Your casts by group.** `general_inputs.json`'s `cast_trigger` has two groups,
  `broad` (0.812 a turn out, 0.2558 in the arrival round) and `narrow` (0.3093, 0.192).
  They are measured on limited for triggers on your own cast and carried to Brawl and
  Commander. They are read through `impact.use_turns`
  (`triggered:cast_spell`, `rate`, `arrival_rate`) over the card's own stay
  (`impact.stays_as`).
- **The group a reduction falls in** (`cost_impact.group`) is the one
  `reads.cast_trigger_breadth` names for a cast trigger. Broad is any spell, a
  noncreature spell, or an instant or sorcery spell. Narrow is anything more specific:
  a type, colour, subtype, mana value or zone. A state condition ('the second spell
  you cast each turn') stays in its group and takes the one condition value. The
  groups' population is cast triggers with mostly rare filters (`general_inputs.json`'s
  `cast_trigger`: thin, 5 card-sets): a colour reducer in its colour's deck reads LOW,
  a rare-type reducer HIGH. (Fix round: "the second spell you cast each turn" is no
  state condition; it is read as the narrowing `NthSpellThisTurn`, below.) A
  narrowing no group places (`Targets`, `Granted`, `CastThisWay`) is unsized. The
  rate is CARRIED on every board: it was measured on cast triggers' resolutions and
  is read here for the casts a reduction touches.
- **The amount is a CEILING.** No board input holds how much generic mana your
  matching spells carry, so a reduction is read as saving its full amount on every
  matching spell. That is stated and marked by the reason word `CEILING`. A raise
  (TAX_YOURS) is no ceiling: it applies in full.
- **A one-shot** reads its delivery's uses through the shared `life_impact.uses`,
  `reading` and `chance`, with the graveyard link as the use vehicle and its unit's
  use facts (`deaths.unit_use_facts`). The next spell is at most one matching cast a
  use (the group's rate capped at 1). A reduction lasting the turn takes the group's
  rate.
- **A state condition** is the one condition value (`condition`, 0.70).

**Hand recomputations** (`cost-number/hand.py`). The inputs from the board are each
card's turns out W (the sum of `impact.turn_weights`) and its arrivals A (the share
of games a copy arrives). By hand, `amount × (A × arrival_rate + (W − A) × rate)`;
for the one-shot, `uses × min(1, rate) × 0.95`. The range is ±10%.

| card | kind | board | W, A, group | hand | range | code |
|---|---|---|---|---|---|---|
| Ruby Medallion | colour | Commander | 4.0147, 0.8773, narrow | 1.139 | 1.02–1.25 | 1.139 |
| | | Brawl | 3.5557, 0.8533 | 1.000 | 0.90–1.10 | 1.000 |
| Goblin Warchief | tribal | Commander | 2.7216, 0.9013, narrow | 0.736 | 0.66–0.81 | 0.736 |
| | | Brawl | 2.9915, 0.8760 | 0.823 | 0.74–0.90 | 0.823 |
| Helm of Awakening | symmetric | Commander | 4.0147, 0.8773, broad | 2.772 YOURS, THEIRS unsized | 2.49–3.05 | 2.772 |
| | | Brawl | 3.5557, 0.8533 | 2.413 | 2.17–2.65 | 2.413 |
| Hardened Berserker | one-shot | Commander | uses 0.7645, broad | 0.590 | 0.53–0.65 | 0.590 |
| | | Brawl | uses 0.8885 | 0.685 | 0.62–0.75 | 0.685 |
| Jade Leech | tax on yours | Commander | 2.5778, 0.8831, narrow | −0.694 | −0.76 to −0.62 | −0.694 |
| | | Brawl | 2.7252, 0.8433 | −0.744 | −0.82 to −0.67 | −0.744 |
| Training Grounds | ability reducer | both | none | unsized | unsized | unsized; with a deck of Mother of Runes, Llanowar Elves (a mana ability, not counted), Sol Ring, Mind Stone, Grizzly Bears: "deck cards holding a touched ability: 1" |

As a player reads them: a Medallion saving about one mana a game on Commander is low.
A colour reducer in a deck of that colour touches nearly every spell, but it reads the
narrow group (the cause: a colour is "narrow" by the cast-trigger rule; absurd 6).

**The census** (whole bulk and the played pool; `cost-number/census/`):
- **Cards:** 981 with a cost link, 503 played.
- **Parts on Commander** (Brawl the same counts):
  - YOURS: 224 stated, 33 unsized (25 counted, 8 unplaced);
  - ABILITIES: 128 unsized;
  - THEIRS: 12 unsized;
  - TAX_THEIRS: 52 unsized;
  - TAX_YOURS: 7 stated, 1 unsized;
  - OWN_ARRIVAL: 551.
- **Played cards on Commander:** every part sized 130; own arrival only 245; nothing
  sized 122; partly sized 6.
- **Views:**
  - `reduces_your_costs`: 212 links stated, 61 unsized;
  - `reduces_everyones_costs`: 12 stated YOURS, every THEIRS unsized;
  - `taxes_you`: 7 stated;
  - unsized: `taxes_opponents` (59), `discounts_itself` (453) and `pays_instead` (160),
    the last two by design (own arrival).
- **The self-discounts by where their arrival is read:**
  - `links.cast_turn`: 2 (Blasphemous Act, Vanquish the Horde);
  - `commander_cost`: 4 (Ghalta, Primal Hunger; The Lord of the Eagles; The Pride of
    Hull Clade; Volcanic Salvo);
  - no number prices them: 361 cards; the tuner's curve cap (`costs.cast_costs`) reads
    affinity, convoke, delve, emerge, improvise and undaunted per deck. (Fix round:
    those links now say so, 100 cards with "its own arrival: priced per deck by the
    tuner's curve cap" and 159 pay-instead links with their own word; 286 links,
    139 played, read "its own arrival: unpriced": offering, strive and the
    conditional or counted discounts.)
- **The largest YOURS on Commander:**
  - Vorthos, Steward of Myth 8.99;
  - Avatar Aang // Aang, Master of Elements 8.01;
  - Blood Funnel 5.54;
  - Arcane Melee 4.30;
  - Fortune Teller's Talent 4.16;
  - Chatzuk, Mighty Guitarist 3.42;
  - Advanced Reconstruction 3.22;
  - Council of the Absolute 3.20;
  - Melek, Reforged Researcher 3.11.

  The smallest are Saga chapters and one-shots (The Eleventh Hour 0.22).

**ABSURD NUMBERS** (each with its cause):
1. Vorthos, Steward of Myth and Aang, Master of Elements read 5 mana a spell. The
   cause is five coloured symbols read as the ceiling. Vorthos reduces only coloured
   mana, and few spells hold five; its narrowing is also dropped.
2. Council of the Absolute and The Countering Runner read every spell, because phase
   drops the filter ("the chosen name"; "that would counter a spell"). This is listed.
3. Chatzuk, Mighty Guitarist (banding) loses its narrowing too.
4. Blood Funnel's 5.54 ignores its own drawback: a noncreature spell is countered
   unless you sacrifice a creature, a trigger this number does not read.
5. Melek, Reforged Researcher's "the first instant or sorcery spell each turn" reads
   the broad rate (under 1 a turn, so it holds), but the 3 is a ceiling over the
   first spell's generic mana.
6. A colour reducer (a Medallion) reads the narrow group (0.31 a turn) though a
   mono-colour deck casts that colour nearly every spell. Low.
7. Since 2026-12-23 a REDUCTION saves no more than the generic mana its kind's casts hold
   (`_each_cast`; every spell's for a kind nobody counts), and a cut in COLOURED mana one
   symbol more, which the spell holds (CR 118.7a to 118.7c: a generic reduction
   touches only generic mana, a coloured one spills only up to the spell's cost); a
   RAISE applies in full. Jade Leech still reads small (-0.69 on Commander) for the
   rate: the narrow group's population (BEFORE ANYTHING READS THIS NUMBER, first).
8. Morophon, the Boundless (2.81): five shards for the chosen type, coloured only (as
   Vorthos). Fix round: unsized (`coloured_only`).
9. Fortune Teller's Talent (4.16) and Advanced Reconstruction (3.22): 'from anywhere
   other than your hand' dropped (phase), so every spell.
10. Change the Narrative and The Ur-Sphinx: the narrow rate over-reads a rare spell
    type.
11. Highspire Bell-Ringer (1.20): 'the second spell each turn' read as the broad rate
    times 0.70, about twice the share of turns with two spells. Fix round: narrow, no
    condition value: 0.736.
12. A symmetric tax (Thalia, Sphere of Resistance, Trinisphere) has no TAX_YOURS,
    though a symmetric reducer has YOURS. Fix round: TAX_YOURS sized, Trinisphere's
    floor unsized.

**What this number is not:**
- It is no worth: mana saved is mana, not a chance of winning.
- It counts no card's own arrival: a self-discount is 0 here and read by
  `cast_turn` / `commander_cost`, or by nothing.
- It counts no opponent's mana: THEIRS and TAX_THEIRS are unsized.
- It counts no ability use.

**What stays known wrong:**
- The absurd numbers above.
- A face's links are added and the best face taken by YOURS alone.
- The one-shot's next spell is read as one matching cast whenever the group's rate
  reaches it.
- `this_turn` reductions read one turn's matching casts per use.

**Odd offers (both readings; nothing decided):**
1. *A colour reducer's group*:
   - (a) as built: narrow, by the cast-trigger rule;
   - (b) broad for a colour the deck is mostly made of (a deck fact the number does
     not take).
2. *The amount ceiling*:
   - (a) as built: the full amount on every matching spell, stated;
   - (b) capped by a stated mean generic mana of a matching spell (no board input
     today).
3. *A symmetric reducer's YOURS*:
   - (a) as built: in full, THEIRS apart and unsized;
   - (b) YOURS net of THEIRS once THEIRS is sized.
4. *Own arrival*:
   - (a) as built: 0 mana, its arrival read elsewhere;
   - (b) the mana it saves on its own cast (amount once, at its cast).

THE REVIEW'S LIST FOR THE OWNER (what "what a cost reducer saves" would not lead a
player to expect; at the review's frozen copy, before the fix round):
- Ruby Medallion saves 1.1 mana a game on Commander, a quarter of a Mind Stone (4.8).
- Helm of Awakening saves you 2.8 and is credited no cost for helping three opponents.
- Jade Leech costs only 0.7 mana a game in a green deck.
- Highspire Bell-Ringer (1.2) beats Goblin Warchief (0.7). (Fix round: 0.74.)
- Fortune Teller's Talent (4.2) and Morophon (2.8) are among the largest. (Fix
  round: Morophon unsized.)
- Thalia taxes only opponents here; your own noncreature spells pay nothing. (Fix
  round: -1.80 for you.)
- Treasure Cruise's delve reads as "its own arrival: unpriced" though the tuner's
  curve cap prices it. (Fix round: its own word.)

**What the number will need** (do NOT build or measure here):
- an opposing cast rate by group (THEIRS, TAX_THEIRS). It now exists as a measurement,
  not yet an input file: `~/mtg/tuner-work/cause-graph/impact/counterspell-inputs/report.txt`
  (the opponent casts a spell on 0.67 to 0.84 of its turns, by kind and turn). The tax
  parts can be sized from it in a later slice, once it is pinned as an input; it is not
  wired in here;
- the generic mana of a matching spell, for the ceiling;
- for ABILITIES, the touched abilities' presence beside the reducer, a per-game
  deck fact, with their use rate (`Board.use_rate`);
- for a counted amount, the board count on the turns it is out;
- for OWN_ARRIVAL, `cast_turn`'s arrival read extended to every counted kind
  (artifacts, opponents, sacrificed mana value);
- the share of turns with two or more spells (a 'second spell' reducer);
- the colour share of a deck's spells (a colour reducer).

**BEFORE ANYTHING READS THIS NUMBER:**
- FIRST, the rate's population. The cast rates are the cast-TRIGGER groups'
  (measured on triggers with mostly rare filters; the broad group thin: five
  card-sets), CARRIED to a different population, your casts of the spells a reducer
  names. So colour reducers read LOW (Ruby Medallion 1.139 where a hand range is 1.40
  to 2.08; a Mind Stone's mana number is 4.842, a ratio of 0.24 that is not believable)
  and rare-type reducers HIGH. The fix is a measurement of your own casts per turn by
  kind and colour (the `casts` fact table), planned next, which replaces these rates.
  Until then every YOURS and TAX_YOURS value is STATED (the reason word
  `RATE_POPULATION`) and known to mis-size in those directions.
- settle odd offers 1 and 2 (the group and the ceiling);
- size THEIRS and TAX_THEIRS from the opposing cast rate once it is a pinned input
  (`counterspell-inputs/report.txt`);
- size ABILITIES, or keep it out of any reader;
- Blood Funnel: its drawback (a noncreature spell countered unless you sacrifice a
  creature) is a trigger this number does not read. The cause is the number's rule,
  which reads the reduction alone.
- Council of the Absolute ("the chosen name"), The Countering Runner ("that would
  counter a spell") and Chatzuk, Mighty Guitarist ("with banding") read every spell.
  The cause is phase, which drops the spell filter, so the link holds no narrowing.
- Aang, Master of Elements reads five mana a spell (8.01). The cause is the number's
  rule: five coloured symbols are a ceiling (CR 118.7c lets them spill into generic
  mana), though few spells cost that much. (Vorthos and Morophon, coloured only, are
  unsized since the fix round.)
- Fortune Teller's Talent and Advanced Reconstruction ('from anywhere other than your
  hand'), Captain Eberhart ('you drew'), Curse of Silence and Disruptor Flute ('the
  chosen name'), Defense Grid ('except during its controller's turn'): phase drops the
  filter or condition and the tree marks nothing, so the link holds none and the part
  is sized over every spell. A tree row would change the `cost_reduction` lane's
  subject, another family's tree: listed. Since the fix round three of them carry a
  large TAX_YOURS (Defense Grid -8.32, Disruptor Flute -8.32, Curse of Silence -5.94
  on Commander: the curse taxes the enchanted player, not you).
- Change the Narrative and The Ur-Sphinx: the narrow rate over-reads a rare type (the
  rate's population, first above).
- `group()` takes `Non:Creature` as broad but `Non:Artifact` as narrow: Lodestone
  Golem's tax reads -0.69 where a nonartifact share of 0.7 to 0.9 gives -1.1 to -1.4.
- A symmetric tax charges your own casts at the group's rate whatever the deck holds
  (Gloom -3.22 though a Gloom deck casts few white spells).
- Acolyte of Bahamut's grant needs your commander on the battlefield, unread.
- THE NEXT SLICE HOLDS THE ABSURD TAXES BY STRUCTURE (the verification's
  recommendation): a TAX_YOURS is unsized with a word where the card makes a card-name
  choice and the cost link holds no name narrowing (Disruptor Flute, Curse of
  Silence), or the card is an Aura that enchants a player (Curse of Silence: the
  enchanted player is taxed); Defense Grid's dropped "except during its controller's
  turn" has no mark in the tree and stays known wrong (-8.32) until a tree row closes
  it. Until then Curse of Silence counts as covered in the coverage query on a value
  known wrong.
- price the 361 self-discounts nothing prices, where they matter;
- STATE the worth of a mana saved (counted apart).

### Fix round (2026-12-16; the coordinator's G188 on the review's B to G)

Commits 9965e14b, 00b2b8dd, 30c11e0d, de702310 (as rebased onto main `f2fd9921`). Nothing reads the number.

1. *A symmetric tax costs you too.* A tax whose link reaches every player
   (`symmetric`) now has a TAX_YOURS part, sized as a tax on you alone: negative, at
   your matching casts. The opponents' share stays unsized. A floor (Trinisphere,
   `minimum`) is unsized on your side as well (`MINIMUM`: the touched spells' costs are
   unread). 23 cards gain the part, 8 of them played:
   - Thalia, Guardian of Thraben −1.80 and Captain Eberhart −1.80;
   - Sphere of Resistance, Thorn of Amethyst and Charitable Levy −2.77;
   - Vryn Wingmare −1.71; Lodestone Golem −0.69; Arachne, Psionic Weaver −0.74;
   - Curse of Silence −5.94, Defense Grid −8.32 and Disruptor Flute −8.32 (the
     dropped filters above);
   - Trinisphere, Damping Sphere and Hum of the Radix unsized (a floor; counted
     amounts).
2. *The Bell-Ringer contradiction.* The code was wrong. By the amendment's own rule,
   and by the cast trigger's (`reads.cast_trigger_breadth`: a trigger on the second or
   Nth spell a turn is narrow), the Nth-spell count is no state condition but which
   spell the change touches. A static whose condition only counts the spells cast this
   turn (`reads.spells_cast_this_turn`) now carries the narrowing `NthSpellThisTurn`,
   with no condition value: the narrow group. The cards sharing the shape (Commander,
   before → after):
   - Highspire Bell-Ringer 1.196 → 0.736;
   - Melek, Reforged Researcher 3.107 → 1.935;
   - Monk Class 1.940 → 1.139;
   - Raging Battle Mouse 1.259 → 0.772;
   - Uthros Psionicist and Alisaie Leveilleur 2.392 → 1.472.

   Already narrow, a condition value lifted: Acolyte of Bahamut 1.594 → 2.278,
   Artificer Class, Conduit of Ruin, Heartwood Storyteller Avatar, Hymn of the Wilds,
   Kadena, Slinking Sorcerer, Radagast of Rhosgobel, Serah Farron, Shadow in the Warp,
   Vine Gecko. Bard Class, Edgewalker, Nekrataal Avatar and Ragemonger read unsized
   (coloured only).
3. *A pay-instead link's word.* Convoke, delve and improvise read "pays part of its own
   cost another way: priced per deck by the tuner's curve cap (costs.cast_costs)".
   Affinity, emerge and undaunted read "its own arrival: priced per deck by the
   tuner's curve cap". Both are read from the code: `costs.cast_costs` reads its
   `SELF_PAYING_KEYWORDS` (affinity, convoke, delve, emerge, improvise) and an undaunted
   arm. The coverage class stays "a link no number counts" (G187).
4. *Dropped filters, link or number:*
   - Morophon and Vorthos: the LINK lacked a fact phase holds (`ModifyCost.reach`
     `ColoredManaOnly`). `CostLink.coloured_only` carries it, and the number leaves the
     part unsized (`COLOURED_ONLY`).
   - Fortune Teller's Talent, Advanced Reconstruction and the others above: phase drops
     the filter and the tree marks nothing. Listed, not built (a tree row would change
     another family's lane).
   - Change the Narrative and The Ur-Sphinx: the link holds the type, and the rate's
     population over-reads it. Listed.
5. *Text.* A raise is no ceiling (the `CEILING` word now goes on reductions alone).
   Every sized part carries `RATE_POPULATION` (stated). The review's section I wording
   is applied above, and the rate's population comes first in "BEFORE ANYTHING READS
   THIS NUMBER".

**Census after the fix round** (`cost-number/census-after/`, movers in `movers.txt`):
- played cards on Commander: every part sized 128, partly sized 13, nothing sized 117,
  own arrival only 245;
- `taxes_opponents` links: 20 stated (their TAX_YOURS), 62 unsized.

**The proof:** 31 tests; 8 scripted mutations for the round, each failing its test
(`mutations-fix.txt`) (the cost family is not in the proof kit's link-facts dump; its
facts are compared by the census before and after).

### Merged (2026-12-16)

- The independent review (`drafts/review-cost-number.md`) with five hand recomputations
  and its verification of the fix round, by a reviewer who did not write the slice: MERGE
  AFTER TEXT FIXES both times, the wording applied. The reviewer's hand ranges on
  Commander beside the code: Ruby Medallion 1.40 to 2.08 against 1.139 (low); Goblin
  Warchief 0.60 to 0.86 against 0.736; Helm of Awakening 2.3 to 2.8 against 2.772 (yours
  alone); Thalia, Guardian of Thraben -1.1 to -1.7 against -1.80; Sphere of Resistance
  -2.7 to -4.0 against -2.77; Lodestone Golem -1.1 to -1.4 against -0.69 (low); Highspire
  Bell-Ringer 0.41 to 0.68 against 0.736. Every value is STATED on a carried rate and
  mis-sizes as the first item of "BEFORE ANYTHING READS THIS NUMBER" says; the measurement
  that replaces the rate (your own casts per turn by kind, `impact/own-cast-rates/`) is
  running as this merges.
- The merge gate on `add987fd` (on main `f2fd9921`): the whole pool compared with main's
  baseline: no number, link fact, link value, lane or need page moved on any of 35,447
  cards (no scoring run); the source stamp equal; CI's checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): played nonland cards covered by a number 32.8% to 33.5% of cards
  (3,657 to 3,729) and 38.2% to 39.4% of play weight: 72 cards newly covered (62 from
  partly, 11 from unread: the five Medallions), all on stated inputs, none leaving; one
  land. A card's own discount stays "a link no number counts" (the coordinator's G187).
- Nothing reads `mana_saved`.

