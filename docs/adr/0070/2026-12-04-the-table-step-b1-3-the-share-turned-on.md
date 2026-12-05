## Amendment, 2026-12-04: the table step, B1-3: the share, turned on

The table step's slice B1 (the design `~/mtg/tuner-work/cause-graph/drafts/design-b1-decider.md`),
its last part: the share plumbed in by B1-1 is switched on, and the rows it replaces go.
Scripts and outputs: `~/mtg/tuner-work/cause-graph/impact/table-b1-3/` (card text and
rulings from `kit/card.sh`, `cards-*.txt`; rules from `rules-lookup` on the 2026-06-19 rules
file, `rules.txt`; whole-bulk proofs from the proof kit, `impact/kit/`, one folder per commit
with its `verdict-*.txt`).

### The rule

A link is counted for a player, its share. A decider who may be the controller (each player,
either player, a player the controller picks, the controller of an object the ability names:
`terms.MAY_BE_YOU`) who is the instruction's own player (`Decider.aligned`, `After.aligned`)
is the share's player: on the controller's share the controller's own option, no condition;
on another player's share another player's decision. A decider who is not the instruction's
own player reads as written, another player's decision on every share. It rests on:

- the owner's ruling "one value for every condition": "A choice the controller makes ("you
  may") is NOT a condition: an optional effect reads as unconditional", and "another player's
  choice (a loss an opponent may decline, `opponent_decides`)" reads the condition value;
- CR 118.12a: "Some spells, activated abilities, and triggered abilities read, "[Do
  something] unless [a player does something else]." This means the same thing as "[A player
  may do something else]. If [that player doesn't], [do something].""
- CR 101.4: "If multiple players would make choices and/or take actions at the same time,
  the active player (the player whose turn it is) makes any choices required, then the next
  player in turn order ... makes any choices required, followed by the remaining nonactive
  players in turn order." CR 102.1: "The active player is the player whose turn it is."
- CR 701.21a: "A player can't sacrifice something that isn't a permanent, or something
  that's a permanent they don't control."
- the rulings: Plague Fiend, "The creature's controller gets the option to pay when the
  triggered ability resolves."; Slow Motion, "You choose whether to pay or not on resolution.
  If not, then you sacrifice the creature."; Excise, "The creature's controller gets the option
  to pay when this spell resolves."
- the glossary's "Free choice" (`mtg-utils/CONTEXT.md`): "a mode, a mode chosen as the card
  enters, declining an option. The number reads the outcome that is best for the thing it
  counts." (item 4).

Each family passes the share its link is counted for: card draw by who gains
(`draws.counted_share` over `draws.YOURS`, the gaining set `labels.gains_cards` reads; a
granted body's "you" its holder's), worked out before the record facts (`draws._base` takes
`whose`); mana by who receives (`mana.counted_share` over `mana.counts_as_yours`, moved from
`mana_impact`); removal by the side asked (`impact.side_share`: yours your share, theirs and
any another player's; the removal and wipe rows another player's; the commander need pages
the side each wait watches). The `by_side` switch is gone.

### What changed, per item (each its own commit)

0. Tests first (the review's F3, F4): an aligned "if they do" resolved on each share (Curse of
   Chaos, Pillar Tombs of Aku; it fails with `terms.resolved`'s wait branch deleted,
   `item0-mutation.txt`), and the no-share test on literal values. No source change.
1. The switch, and DRAW L25c, L25b, L49, MANA L25, DEATH L25c and L43c deleted. DRAW L20 and
   DEATH L17b lose their `delete_with`; DRAW L43 turns 10 cards (13). A transient row, DEATH
   L63, held the item-3 payers as written. Measured with the rows standing and without
   (`verdict-wip-switch-rows-standing-vs-baseline.txt`, `verdict-wip-rows-deleted-vs-wip-switch-rows-standing.txt`;
   per row, the design's `variants.py` re-run on the branch, `variants_b13.py`,
   `analyze-rel-wip1.txt`, `analyze-rel-wip2.txt`): the switch moved five numbers, the
   deletions none. No card-draw or mana number moved, as the design expected.
2. Mind Whip and Soul Tithe (links wrong by the text, the backlog): the switch moves neither.
   Mind Whip's wait and Soul Tithe's payer are not the instruction's own player in the parse,
   so each reads as written on every share; pinned by a test. No source change.
3. An "unless" of the controller of the object the ability names (Crystal Shard's "Return
   target creature to its owner's hand unless its controller pays {1}."): DEATH L63 deleted.
4. On your own share a permanent "of their choice" is yours to pick: the per-use read takes
   no victim's share (`Board.victim_creature`, 0.25) where you are the player who picks
   (`impact.per_use`'s `yours_to_pick`); the "any" side keeps it. Three links whose `whose`
   reads either side where the text names only an opponent's permanent are held at the
   victim's share (`impact.FREE_CHOICE_HELD`, a test that fails once the read is fixed):
   Michiko Konda, Truth Seeker; Strangling Grasp; Dispersal (with the free choice 0.883, 0.642,
   0.573 on Commander, `verdict-wip-item4-nohold-vs-8a22ebca.txt`).
5. Q1 keeps today's reading (another player's decision on every use); Q2 is built on the
   cautious reading, another player's share (`impact.SIDE_SHARE["any"]`), which with the rows
   gone reads every fact as the record as written (a test over every testkit card). (c): no
   link's share asks about The Second Doctor's, Zagorka's or City Hall's "Each opponent who
   does ..." record: the only read of it is the card-draw outcomes' (`branch`, no share, no
   decider: `reach_c.txt`).
6. `terms.your_option` reads a decider through `terms._on_share`, the one reading
   `terms.resolved` gives; on your share `resolved` renames an aligned wait's decider and
   keeps its `waits_on`, `what` and `supply` (a free option giving up nothing): measured, 10
   aligned waits on 10 cards, every one a free option giving up nothing (`scan_afters.txt`).

### Every mover, removal number on your side (limited / Brawl / Commander)

Nothing else moved on any of the 35,454 cards: no other number, no row answer, no lane
(`movers-table.txt`, from the kit's dumps; the hand values in the tests and `handwork.txt`).

| card | main | after | item, hand |
|---|---|---|---|
| Aether Barrier | 0.115 / 0.087 / 0.110 | 0.656 / 0.500 / 0.629 | 1: / 0.70; 4: x 4 |
| Plague Fiend | 0.336 / 0.399 / 0.341 | 0.481 / 0.570 / 0.487 | 1: / 0.70 |
| Slow Motion | 0.460 / 0.350 / 0.440 | 0.656 / 0.500 / 0.629 | 1: / 0.70 |
| Possessed Portal | 0.078 / 0.068 / 0.099 | 2.614 / 2.986 / 5.668 | 1: count once to every end step; 4: x 4, Commander capped at the creatures you ever have (10.017 to 5.668) |
| Crystal Shard | 0.279 / 0.322 / 0.528 | 0.399 / 0.459 / 0.755 | 3: / 0.70 |
| Excise | 0.523 / 0.534 / 0.589 | 0.748 / 0.763 / 0.841 | 3: / 0.70 |
| Fade Away | 0.113 / 0.083 / 0.109 | 0.645 / 0.477 / 0.625 | 3: / 0.70; 4: x 4 |
| Erratic Portal | 0.419 / 0.445 / 0.584 | 0.599 / 0.636 / 0.988 | 3: the use repeats at its measured rate, no ceiling |
| Carrionette | 0.787 / 0.814 / 1.092 | 0.926 / 0.957 / 1.285 | 3: x 2 / 1.70 |
| Star Athlete | 0.928 / 0.991 / 1.011 | 1.200 / 1.337 / 1.339 | 4: its target sacrifice x 4 |
| 24 more Commander- or Brawl-legal cards | | each x 4 | 4 (Balancing Act, Blood Clock, Braids, Cabal Minion, Catch // Release, Crack the Earth, Curse of the Cabal, Doom Foretold, Dystopia, Earth-Cult Elemental, Essence Leak, Hit // Run, Misguided Rage, Nature's Wrath, Nettlevine Blight, Omen of Fire, Phyrexian Obliterator, Pox Plague, Renounce the Guilds, Reweave, Smokestack, Tainted Aether, Umbilicus, Undercity Plague, Words of Wind, World Queller) |
| legal nowhere | | | Tradewind Rider Avatar (1, 4), Handcuffs, Largepox, The Five Stages of Grief, Unleash the Flux (4) |

### The open questions, measured

- Q1 (a decision that falls to whichever player's turn it is, on a link not that player's
  own: Pillar Tombs of Aku's own sacrifice, Carrionette's own exile, Fraying Line's record)
  keeps today's reading. Pillar Tombs's own sacrifice reads `certain` False on every share
  since DEATH L43c went (it read True with the row), no number moving (a self link reads no
  chance).
- Q2 (a need page on any creature dying): built on another player's share, the cautious
  reading. Read on your share instead (`q2-your-share/`, a scratch tree with only
  `SIDE_SHARE["any"]` changed; `topn-*-q2-your-share-vs-6962e9bf.txt`): on Commander 45 of
  505 distinct need pages differ in their top 10 and the same 45 in their top 25 (36 "creatures
  that dies", 5 "sacrificed", 2 "exploited", 2 "leaves"), every one by Possessed Portal
  entering the top 10 (its sacrifice repeating on your share), the rest moving down within
  the page (Martial Coup leaves the top 10 on 27, Magus of the Abyss on 8); on Historic Brawl
  none. No number, fact or lane differs between the readings.

### The need pages, against main (the kit's last-commit dump)

`verdict-6962e9bf-vs-baseline.txt`; top 10 and top 25 by `topn.py` (a reader of the kit's
two need dumps), `topn-commander-6962e9bf-vs-baseline.txt`,
`topn-brawl-6962e9bf-vs-baseline.txt`.

- Commander: 285 pages change in order, 314 in values. 154 of 505 distinct needs change in
  their top 10 ("the commander dying" 90, "creatures that dies" 38, "the commander leaving
  the battlefield" 21, "sacrificed" 3, "leaves" 2), every one by Possessed Portal entering
  (item 1 made its sacrifice repeat on your share, item 4 your own pick of a creature: 5.668
  creatures of yours on Commander), Plague Reaver, Dire Fleet Warmonger, Braids, Arisen
  Nightmare and Electric Seaweed leaving the top 10 below it. 240 change in their top 25:
  Possessed Portal again, Smokestack entering 114 ("that player sacrifices a permanent of
  their choice for each soot counter": your own pick, item 4), Heart of Bogardan, Eye of
  Singularity and Hidden Stockpile leaving. Right by the rules the number reads: on your
  share the end step's sacrifice is your option and its permanent your pick (CR 118.12a,
  101.4, 701.21a; "Free choice"); the number counts the deaths, not whether a deck wants an
  8-mana artifact that also stops its draws.
- Historic Brawl: 169 pages change in order; none in the top 10; 62 in the top 25, by Doom
  Foretold entering ("At the beginning of each player's upkeep, that player sacrifices a
  nonland, nontoken permanent of their choice": your own pick, item 4) and Vraska, Golgari
  Queen leaving.

### Timing and caches

One whole-bulk pass (`timing.py`; `timing-main-a97cb0dc.txt`, `timing-head-6962e9bf.txt`):
the leave links with no share 26.7 s on main, 28.0 s here; the two shares' builds on top 3.1 s
and 3.3 s; the removal number on three boards, yours and theirs, 23.4 s and 23.9 s. The caches
are B1-1's: each share's leave and death links in their own write-back namespace and tree
memo, under keys covering `deaths`' import closure (`terms` and `legacy` with it); the card-draw
and mana links are built once a tree as before (their share is a fact of each link, read as
the link is built), under the card-read key covering their closure; the signals index re-keys
on `terms` and `legacy`; the tree store's key covers neither, as before.

### The tables

DRAW 20 rows (six blocked), MANA 23 (nine blocked), DEATH 24 (twelve blocked), USES 2 on the main the slice was built on (a97cb0dc); rebased onto the table step's phase C part one, which deleted rows of its own, DRAW 19 (six blocked), MANA 19 (nine blocked), DEATH 25 (sixteen blocked), USES 2 (one blocked). The
proof kit's table scan builds the removal links with no share, so DEATH L17b, which turns
Pillar Tombs of Aku on the controller's share only, recounts 1 against its stated 2 (Star
Athlete and Pillar Tombs, counted per share by `variants_b13.py`, `analyze-rel-wip2.txt`).
