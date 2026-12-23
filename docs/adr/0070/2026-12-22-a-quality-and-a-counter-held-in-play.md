## Amendment, 2026-12-22: a quality, and a counter held in play

The small families' open lines, second half, its first two pieces: protection or hexproof from
a colour on the card's own creature, and a counter its permanent holds up and gives itself for.
Both are readings of figures that exist; nothing was counted from the play data. Hand figures
came before the code (`impact/small-families-2/handB.py`, `handC.py`; Glen Elendra's and Akroma's after it, `handC2.py`, `ha.py`).

### The readings

- **Row S2.1, a quality's share of the answers.** Protection from a quality stops the spells,
  abilities, damage and blocks of that quality alone (CR 702.16a, 702.16b); hexproof from one,
  the spells and abilities of that quality your opponents control (CR 702.11d). The keyword's own
  measured shares of each step's departures are multiplied by the share of the answers that have
  the quality and, for protection, of the creatures that kill it in combat, taken as the same
  fifth (damage from a source of the quality is prevented, CR 702.16e), INSIDE the stay (a share applied to the finished figure reads a quarter high).
  STATED: one colour in five, two colours two in five, all five every answer. A creature type
  hardly any answer has (Coyotes) stops none: a chosen 0, counted quick pass and never stated
  (`ability_classes.QUICK_ZEROS`). The link's `quality` now carries hexproof's colour, which was
  lost ("Color"). A quality with no share (instants, abilities, multicoloured, everything) keeps
  its word; so do a grant to another creature and a colour chosen for a turn.
- **Row S2.2, a counter held in play.** "{U}, Sacrifice this creature: Counter target instant or
  sorcery spell unless its controller pays {3}" is read as the plain counter of its kind, a card of
  its cast plus its use (activating is casting's own procedure, CR 602.2b), times its arms' share of
  the spells (row Q5.1's shares), soft where a payment lets the spell go. At most one: it gives
  itself up. A CHANNEL counter (Mirrorshell Crab, Ghost-Lit Warder) is discarded from the hand,
  never held in play, and is read all the same at cast + use (10 and 6 mana) where the channel
  costs 3 and 4; the figure (.587) is right only because the soft counters have no supported cell
  at any of those values and all read the pooled curve.
- **Three lines read wrongly are opened** (`data/open_lines.json`): phase drops the narrowing of
  Frontline Medic's counter (only a spell with {X} in its cost) and of Mindreaver's and Grimoire
  Thief's (only a spell with the same name as a card exiled with it), so each reads nothing, with
  its word, and gives up nothing for it.
- **The body given up counts as often as the stop, never more** (`paid`): the countering family now
  says how often a counter held in play is used (`counter_impact.held_stops`). Where no stop is
  counted (Fugitive Droid, whose target's kind no file counts; a counter of abilities, Ouphe
  Vandals and Adric, Mathematical Genius), nothing is charged. Until now
  Diversion Unit was charged .87 of its body, and Fugitive Droid .90, for a counter that read 0.

| card | base, limited / Brawl | now |
|---|---|---|
| Breaker of Creation (hexproof from each colour), points | 0 | 1.564 / .863 |
| Master of Waves (protection from red), points | 0 | .434 / .357 |
| Ureni, the Song Unending (two colours), points | 0 | 1.556 / .855 |
| Akroma, Angel of Fury (two colours, on its face-up body), points | 0 | 1.675 / .920 |
| Resilient Roadrunner (Coyotes) | unread | 0 / 0, quick pass |
| Diversion Unit, spells stopped | 0 | .101 / .093 |
| Diversion Unit, its body given up | .871 / .753 | .101 / .093 |
| Fugitive Droid, its body given up | .902 / .843 | 0 / 0 |
| Glen Elendra Archmage, spells stopped | 0 | .224 / .209 |
| Carnage Tyrant, Essence Scatter, Elenda (must not move) | 1.988; .658; unread | the same |

### The registry

`countering` gains `used` (the stops of a counter held in play); no new family, unit or module.

### The census

Ten coverage rows differ from the base, the same ten on limited and on Brawl (7,226 cards):
Blood Baron of Vizkopa, Breaker of Creation, Diversion Unit, Master of Waves, Mausoleum
Wanderer, Mistcutter Hydra, Resilient Roadrunner, Skylasher, Stormbreath Dragon, Ureni. No other
zero answer changed its status; on Skylasher and Mistcutter Hydra the "can't be countered" line
keeps its measured input, and only its list of the card's inputs now names S2.1. Nothing the
tuner reads moves (650 cards compared, 0 differ).

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a colourless answer is counted as stopped under "each color"; an answer of two colours is
  counted once for each of two protections; your own Auras and Equipment of the colour, which
  protection keeps off (CR 702.16c, 702.16d), are unread; a counter of S2.2 is read as if its creature were
  still there (it can die first); a payment of {1} (Mausoleum Wanderer) is read as the soft
  counters' share.
- LOW: harder to block is unread for every quality; with one colour, an answer of two colours
  makes a fifth low; the even split says nothing about a set whose
  removal sits in two colours; a counter that waits on the battlefield is there for the right
  spell, where the plain counter's share is of the casts of a card in hand; Glen Elendra Archmage's
  persist gives it a second use; a counter nothing counts (Fugitive Droid, Siren Stormtamer, Ouphe Vandals)
  charges nothing, so the card reads a little high by a body it does give up at times.
- NOTHING: qualities with no share; protection from a colour chosen for a turn (Cartel Aristocrat,
  Mondo Gecko); a counter that turning face up, or a watched cast, brings (Kheru Spellsnatcher,
  Boromir).

## Merged (2026-12-22)

- The merge gate on `38058ad39` (on main `d72f1250d`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 162 cards; events on 330 cards; removal_row on 146 cards; theirs on 539 cards; wipe_row on 1 cards; yours on 108 cards; label booleans on 2 cards; lanes on 1 cards; need pages (Commander board): 314 in order, 319 in values, 0 needs on one side only; need pages (Historic Brawl board): 186 in order, 188 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 162, events 330, gained 23, mana 2, removal_row 146, theirs 539, wipe_row 1, yours 108
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 20091; body 2860, boost 11039, death 6267, draw 33, labels 2, labels (link facts under a label only) 1257, leave 9808, mana 3, protection 23; loose or errored: 0
  - LINK VALUES: cards differing 290; body 167, draw 24, mana 2, removal 107; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1691; arrivals 112 cards, 379 cells (changed status 1, changed word 99, gained a figure 27, lost a figure 5, moved 54); boosts 157 cards, 331 cells (changed status 14, changed word 130, gained a figure 52, lost a figure 12, moved 30); card draw 23 cards, 69 cells (changed word 13, lost a figure 12, moved 12); cost changes 1 cards, 0 cells (changed word 1); counterspells 20 cards, 116 cells (changed word 19, gained a figure 17); creature body 1 cards, 3 cells (changed word 1, lost a figure 1); creature tokens' bodies 507 cards, 1023 cells (changed word 347, lost a figure 61, moved 304); creatures taken 1 cards, 9 cells (changed word 1, lost a figure 1); effect events 132 cards, 381 cells (changed word 14, gained a figure 109, lost a figure 5, moved 4); flash ambush 23 cards, 36 cells (changed status 1, changed word 22, gained a figure 9, moved 1); life 5 cards, 18 cells (changed word 3, lost a figure 3, moved 2); mana 2 cards, 9 cells (changed word 1, lost a figure 1, moved 2); protection 150 cards, 1737 cells (changed status 5, changed word 139, gained a figure 141, moved 16); removal 695 cards, 2151 cells (changed status 2, changed word 104, gained a figure 2, lost a figure 110, moved 579); second cast 17 cards, 69 cells (changed word 2, gained a figure 1, moved 15); taps 4 cards, 10 cells (changed word 3, gained a figure 2, moved 2); tokens 162 cards, 432 cells (changed status 1, changed word 2, lost a figure 1, moved 161); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 1 ['Run Away Together']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 314; per-card values changed 319; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 186; per-card values changed 188; commanders' need lists differ False
  - source stamp: equal (5ed7901cbd4d)
- CI's checks (run the way CI sees the machine): 9 suites done, 25623 tests passed (22145, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 70.0% (7,801), the land drop 0.4% (41), partly 26.2% (2,915), unread 3.5% (385), other 0.0% (0)
  - READ (nonland): 73.6% of play (7,842 of 11,142 cards)
  - PRICED (nonland): 59.7% of play (6,103 of 11,142 cards)
  - OWED (nonland): 0.2% of play (42 of 11,142 cards)
  - READ (lands): 87.1% of play (517 of 726 cards)
  - PRICED (lands): 81.2% of play (456 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.7% of play (5,612 of 6,832 cards)
  - limited: PRICED (nonland): 77.4% of play (4,399 of 6,832 cards)
  - limited: OWED (nonland): 0.2% of play (14 of 6,832 cards)
  - limited: READ (lands): 89.7% of play (308 of 394 cards)
  - limited: PRICED (lands): 84.1% of play (283 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 128 cards changed class (1.14% of play weight); covered +91 (0.89%), -35 (0.24%)
  - lands: 2 cards changed class (0.06% of play weight); covered +1 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
