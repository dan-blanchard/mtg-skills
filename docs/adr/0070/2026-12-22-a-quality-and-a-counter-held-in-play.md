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

### Merged (2026-12-22)
