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
  a type, colour, subtype, mana value, zone, or a "second spell" condition. A
  narrowing no group places (`Targets`, `Granted`, `CastThisWay`) is unsized. The
  rate is CARRIED on every board: it was measured on cast triggers' resolutions and
  is read here for the casts a reduction touches.
- **The amount is a CEILING.** No board input holds how much generic mana your
  matching spells carry, so a reduction is read as saving its full amount on every
  matching spell. That is stated and marked by the reason word `CEILING`.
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
  - nothing prices them: 361 cards, 174 played (affinity, offering, emerge, undaunted,
    and conditional or counted discounts). This is the family's remaining gap.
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
7. Every amount is a ceiling.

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
  (artifacts, opponents, sacrificed mana value).

**BEFORE ANYTHING READS THIS NUMBER:**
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
- Vorthos, Steward of Myth and Aang, Master of Elements read five mana a spell. The
  cause is the number's rule: five coloured symbols are a ceiling, though few spells
  hold that much, and Vorthos reduces only coloured mana (also a dropped filter, so
  phase too).
- price the 361 self-discounts nothing prices, where they matter;
- STATE the worth of a mana saved (counted apart).
