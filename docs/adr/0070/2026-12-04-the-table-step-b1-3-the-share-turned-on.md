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
- the glossary's "Free choice" (`mtg-utils/GLOSSARY.md`): "a mode, a mode chosen as the card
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
   0.573 on Commander, `verdict-wip-item4-nohold-vs-8a22ebca.txt`). Fix round 1 (below)
   deleted that name map: two reads fixed, Strangling Grasp held by structure.
5. Q1 keeps today's reading (another player's decision on every use); Q2 is built on the
   cautious reading, another player's share (`impact.SIDE_SHARE["any"]`), which with the rows
   gone reads every fact as the record as written (a test over every testkit card). (c): no
   link's share asks about The Second Doctor's, Zagorka's or City Hall's "Each opponent who
   does ..." record: the only read of it is the card-draw outcomes' (`branch`, no share, no
   decider: `reach_c.txt`).
6. `terms.your_option` reads a decider through `terms._on_share`, the one reading
   `terms.resolved` gives; on your share `resolved` renames an aligned wait's decider and
   keeps its `waits_on`, `what` and `supply`: 10 aligned waits on 10 cards, every one stored
   with no payment (`what` empty, `scan_afters.txt`). That is what the record stores, not
   what the cards give up (the review's F2, corrected in fix round 1): `_settle_afters`
   writes no payment for an option that is not the controller's alone, and by the text five
   of the ten give something up, a cost paid as the ability resolves (CR 118.12: "The action
   [do something] is a cost, paid when the spell or ability resolves."): Curse of Chaos
   ("that attacking player may discard a card. If the player does, they draw a card."),
   Gix, Yawgmoth Praetor ("its controller may pay 1 life. If they do, they draw a card."),
   Unifying Theory ("that player may pay {2}. If the player does, they draw a card."), The
   Death of Gwen Stacy ("Each player may discard a card.") and Pillar Tombs of Aku ("that
   player may sacrifice a creature of their choice."). On your share they read the
   condition value, as main did, so no number moved; pricing them by supply is the
   backlog's.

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
| 25 more Commander- or Brawl-legal cards | | each x 4 | 4 (Balancing Act, Blood Clock, Braids, Cabal Minion, Catch // Release, Crack the Earth, Curse of the Cabal, Doom Foretold, Dystopia, Earth-Cult Elemental, Essence Leak, Hit // Run, Misguided Rage, Nature's Wrath, Nettlevine Blight, Omen of Fire, Phyrexian Obliterator, Pox Plague, Renounce the Guilds, Reweave, Smokestack, Tainted Aether, Umbilicus, Undercity Plague, Words of Wind, World Queller) |
| legal nowhere | | | Tradewind Rider Avatar (1, 4), Handcuffs, Largepox, The Five Stages of Grief, Unleash the Flux (4) |

### The open questions, measured

- Q1 (a decision that falls to whichever player's turn it is, on a link not that player's
  own: Pillar Tombs of Aku's own sacrifice, Carrionette's own exile, Fraying Line's record)
  keeps today's reading. Pillar Tombs's own sacrifice reads `certain` False on every share
  since DEATH L43c went (it read True with the row), no number moving (a self link reads no
  chance).
- Q2 (a need page on any creature dying): built on another player's share, the cautious
  reading. Read on your share instead (`q2-your-share/`, a scratch tree with only
  `SIDE_SHARE["any"]` changed; `topn-*-q2-your-share-vs-6962e9bf.txt`, measured before the
  rebase onto phase C part one): on Commander 45 of 505 distinct need pages differ in their
  top 10 and the same 45 in their top 25 (36 "creatures that dies", 5 "sacrificed", 2
  "exploited", 2 "leaves"), every one by Possessed Portal entering the top 10 (its
  sacrifice repeating on your share), the rest moving down within the page (Martial Coup
  leaves the top 10 on 27, Magus of the Abyss on 8); on Historic Brawl none. No number, fact
  or lane differs between the readings. On the rebased code (the review's whole-bulk
  `shareall.txt`, at bbec470b) the "any" number differs between the two readings on five
  cards, Commander / Brawl: Possessed Portal 0.640 to 12.384 / 0.328 to 3.652, Aether
  Barrier 0.142 to 0.202 / 0.088 to 0.125, Fade Away 0.151 to 0.216 / 0.139 to 0.199, Plague
  Fiend 0.341 to 0.487 / 0.399 to 0.570, Slow Motion 0.608 to 0.869 / 0.585 to 0.835. The
  owner answered Q2 with neither reading (G59, fix round 1's fix 2, below).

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

DRAW 20 rows (six blocked), MANA 23 (nine blocked), DEATH 24 (twelve blocked), USES 2 on the main the slice was built on (a97cb0dc); rebased onto the table step's phase C parts one and two, which deleted and split rows of their own, DRAW 20 (ten blocked), MANA 18 (eleven blocked), DEATH 28 (twenty-one blocked), USES 2 (one blocked). The
proof kit's table scan builds the removal links with no share, so DEATH L17b, which turns
Pillar Tombs of Aku on the controller's share only, recounts 1 against its stated 2 (Star
Athlete and Pillar Tombs, counted per share by `variants_b13.py`, `analyze-rel-wip2.txt`).
Star Athlete reads two ways on your share (the review's T3): its target link takes your own
pick (item 4, times 4), while its sacrifice still reads "an opponent's choice" there, set by
DEATH L17b, which stands blocked by the record writing the "may" of the controller of the
object the instruction names as the controller's own "you may" (the row's `blocked_by`).

### Fix round 1

The review (`~/mtg/tuner-work/cause-graph/drafts/review-table-b1-3.md`) found one code
fault, F1: `impact.FREE_CHOICE_HELD` held three cards by name, where a read is keyed on
structure. It found text faults (T1 to T4, F2, all corrected above), and older faults left
for the backlog (F3 to F5, and the "commander dying" pages' own side). The owner ruled on
the two questions it raised (the owner's words, from the rulings digest):

- **G58.** "On your own side, "a permanent of your choice" is a creature every time. Where
  a card makes its controller sacrifice (or otherwise give up) "a permanent of their
  choice", the count of the controller's own creatures leaving reads the controller picking
  a creature each time, capped by the creatures they have, and an "unless [you do something
  else]" of the controller's own is the controller's option, declined." The owner's words:
  "Yes, a creature (Recommended)". Item 4 stands as built.
- **G59.** "A page that watches ANY creature dying reads each player's share on its own, and
  adds them. For a link where each player decides for their own permanents, the "any" side
  is the controller's share read as the controller's own option plus every other player's
  share read as theirs (the one condition value, their pick), never the whole link as
  another player's (the build before: Possessed Portal 0.64) and never the whole link as the
  controller's (12.4)." The owner's words: "Each share on its own (Recommended)".

Scripts and outputs: `~/mtg/tuner-work/cause-graph/impact/table-b1-3-fix1/` (card text
`cards-fix1-2.txt`, `cards-fix3-4.txt`; rules `rules.txt`; censuses `census/`; probes
`probe/`; hand values `hand/`; one kit dump per code commit, its `verdict-*.txt`).

1. The name-keyed hold went, three commits.
   - a. The shared read of who sacrifices (`reads._sac_actor_scope`, read by
     `sacrificing_side`): in a trigger whose sacrifice names a permanent of phase's
     `ParentTargetController` and no instruction before it names an object, the parent is
     the watched object, and where the trigger's filter gives that object to an opponent
     the sacrifice is theirs (`_parent_is_an_opponents_watched_object`, over
     `_names_the_watched_object` and `_watched_object_side`, the reads `instruction_player`
     resolves the same player by; CR 701.21a: "A player can't sacrifice ... something
     that's a permanent they don't control"). Every card of the shape on the bulk
     (`census/ptc_census.txt`, 15 nodes): Michiko Konda, Truth Seeker ("Whenever a source an
     opponent controls deals damage to you, that player sacrifices a permanent of their
     choice") moves; Burning Sands, Earthlink, Tainted Aether (a watched creature of no
     stated controller), Phyrexian Obliterator ("Whenever a source deals damage to this
     creature": no controller), Lava Runner (watches only the card), Funeral March (its
     enchanted creature, "Enchant creature") stay either; Strangling Grasp stays (below);
     the rest are spells or a targeted ability, not the shape.
   - b. Dispersal is no phase misparse: its record carries the spell's `player_scope:
     Opponent` (the review read a truncated print) and writes "they control" as the scoped
     player's (`controller: ScopedPlayer`). The gap was in the removal links' read of whose
     permanent such a filter names (`deaths._chosen_by_a_scoped_player`, extended): the
     scoped player's own permanent, theirs under an opponent scope, either under each
     player's, and either where a vote or a friend-or-foe label picks the players
     (Zndrsplt's Judgment's ruling: "You make this choice for yourself as well as each other
     player."). No correction row, so no retirement canary. Every leave instruction whose
     filter names the scoped player under a wrapper's scope (`census/scoped_census.txt`):
     Dispersal and Gilded Ambusher ("each opponent exiles a nonland, nontoken permanent they
     control") turn theirs; Curfew, Words of Wind, Tradewind Rider Avatar, Unexplained
     Absence, The Great Aurora, Demonic Junker, Krenko's Buzzcrusher and the Sagas under an
     every-player scope stay either, Zndrsplt's Judgment stays either. "Target opponent
     exiles a creature they control" (Blot Out, End of the Hunt, Strategic Betrayal, Debt to
     the Kami, Doomfall, Early Winter: no wrapper scope) is another shape, on the backlog.
   - c. Strangling Grasp cannot be built: phase's record gives the face no `Enchant` keyword
     ("Enchant creature or planeswalker an opponent controls" dropped, as on 66 other Aura
     faces at v0.133.0, `census/aura_noenchant.txt`), so whose the enchanted permanent is
     cannot be read (CR 303.4: "What an Aura can be attached to is defined by its enchant
     keyword ability"). A legacy row cannot hold it: the rows set the record's derived facts,
     and the pick is none of them. Its hold is structural, behind a retirement canary:
     `deaths.sacrificer_unread` (an Aura face with no enchant restriction whose trigger,
     watching no object but the card and naming none before, sacrifices a permanent of the
     parent's controller: `reads.names_no_watched_object`), which `impact.impact` passes to
     `per_use` as `yours_to_pick` False on your side; `test_an_unread_host_keeps_the_victims_share`
     fails once phase types the enchant line. `impact.FREE_CHOICE_HELD` and its test are gone.
   Movers (the kit: `verdict-3715c185-vs-bbec470b.txt`, `verdict-65488e4b-vs-3715c185.txt`,
   `verdict-6b5bf8bd-vs-65488e4b.txt`; "any" from `probe/anyside-*.txt`), limited / Brawl /
   Commander:

   | card | side | before | after |
   |---|---|---|---|
   | Michiko Konda, Truth Seeker | yours | 0.1971 / 0.2108 / 0.2208 | 0 / 0 / 0 |
   | | theirs | 0.1382 / 0.1055 / 0.2054 | unchanged |
   | | any | 0.1971 / 0.2108 / 0.2208 | 0.1382 / 0.1055 / 0.2054 (theirs alone) |
   | Dispersal | yours | 0.1213 / 0.1073 / 0.1433 | 0 / 0 / 0 |
   | | theirs | 0.1632 / 0.1516 / 0.1888 | unchanged |
   | | any (leaves) | 0.1385 / 0.1185 / 0.1758 | 0.1632 / 0.1516 / 0.1888 (theirs alone) |
   | Strangling Grasp | every side | 0.1480 / 0.1720 / 0.1604 yours | unchanged (held) |
   | Gilded Ambusher | every side | | unchanged: its exile link's facts only |

   Dispersal's "any" rises: as an either-side link it read one creature from both sides'
   boards together; as a theirs link it reads the opponents' side as their number does.
2. The "any" side reads each share on its own and adds them (G59). `impact.impact` on the
   "any" side builds a card's links on both shares (one walk, position for position); where
   the two shares build a link apart and one use takes from each side on its own
   (`impact._each_side`: a sweep, or a sacrifice each player it names makes, the path
   `link_impact` already sums over the sides), the value is your side's as the "yours" number
   reads it (G58's pick) plus the opponents' as the "theirs" number reads it, each capped at
   what its side ever holds (`impact._each_share`); every other link reads exactly as before,
   on another player's share. Possessed Portal ("At the beginning of each end step, each
   player sacrifices a permanent of their choice unless they discard a card.") is the one
   mover: on Commander your share is 5.6683 (four end steps a round, CR 513.1 and 603.2b,
   over its 2.6712 turns out, capped at the creatures you ever have, 2.73 + 1.1 x 2.6712) and
   the three opponents' share 0.2425 (each opponent's own decision, the one condition value
   0.70, and their pick at the victim's 0.25, counted once by the ceiling: cast by 0.7846 of
   games x 3 opponents x 0.5887 with a creature x 0.25 x 0.70; `hand/hand_portal.txt`):
   "any" 0.6401 to 5.9108. Brawl: 2.9855 + 0.0567 (0.6471 x 1 x 0.5003 x 0.25 x 0.70),
   0.3277 to 3.0422; limited 2.6137 + 0.0673, 0.3804 to 2.6810. The four other cards whose
   "any" differed between the two readings (Aether Barrier, Fade Away, Plague Fiend, Slow
   Motion) do not move: the fix acts only where the two shares build a link differently and
   one use takes from each side on its own, which on the whole bulk is Possessed Portal alone.
   They keep another player's share on the "any" side. That is right for two of them and an
   under-count for two (the verification, below): Plague Fiend's damaged creature is always
   another player's, and Slow Motion takes the one creature it is on; Aether Barrier's and
   Fade Away's uses are each player's own, and the ruling's reading adds yours (the backlog). A link the shares
   build alike reads the code path of before, unchanged; the need pages' dumps against
   bbec470b (below) show the movers.
3. Text (this section, T1 to T4, F2 above; the item 4 test table's comment; `terms.resolved`'s
   comment and `test_resolved_keeps_a_waits_payment_fields`'s docstring).
4. The backlog: the review's F3 to F5, the "commander dying" pages' own side, F2's pricing,
   and fix 2's one-creature links.

The need pages, from the kit's full dump of the final source (`final/`;
`verdict-final-vs-bbec470b.txt`, `verdict-final-vs-main-a400514f.txt`; top N by `topn.py`,
`topn-*-final-vs-bbec470b.txt`; the cards whose page values moved, `needmovers-*.txt`, a
reader of the two kit dumps as `topn.py` is). Against bbec470b, Commander: 285 of 505
distinct needs change in order and values, by three cards alone: Michiko Konda, Truth
Seeker leaves 240 pages of your side and drops to its opponents' value on the 45 "any"
pages (0.2208 to 0.2054); Possessed Portal rises on the same 45 "any" pages (0.6401 to
5.9108); Dispersal leaves 34 leave pages of your side and drops on 2. Top 10: 2 needs change
("creatures that sacrificed" 1, "exploited" 1), Possessed Portal entering both, Promise of
Aclazotz leaving both. Top 25: 15 ("creatures that dies" 8, "sacrificed" 5, "exploited" 2),
Possessed Portal entering all 15; Sheoldred, Whispering One leaves 8, Comet, Stellar Pup 5,
Silverquill, the Disputant 2. Historic Brawl: 20 pages, Dispersal alone, none in its top 10
or 25. Against main (a400514f): the removal number on your side moved on 42 cards; Commander
pages 285 in order, 314 in values; Historic Brawl 169 and 169. Aether Barrier, Fade Away,
Plague Fiend and Slow Motion moved on no page (fix 2's one-creature links). The kit's verdict
is "PROOF NOT VALID" for the table scan's DEATH L17b alone (the scan builds the removal links
with no share; the review's section G).

### What the verification left

`~/mtg/tuner-work/cause-graph/drafts/verify-table-b1-3-fix1.md`: merge after text fixes.
Every number the round moves equals the verifier's hand value (Possessed Portal on Commander:
yours 5.6683 + theirs 0.2425 = any 5.9108; on Brawl 2.9855 + 0.0567 = 3.0422); each code fix
disabled makes exactly its own test fail; no lane changed on any card; the slice's movers move
by the same amounts before and after the rebase onto phase C part two. Rebased, one more card
moves against main c51a0045: My Forces Are Innumerable (legal nowhere), yours 0.4512 to 0.6446
on Commander, through an older misread on the backlog (its "they may sacrifice two creatures of
their choice", the opponents', read as a sacrifice of yours). Left for a slice of its own:

- **The ruling on the "any" side reaches further than fix 2 built.** It was built where the
  two shares build a link differently, Possessed Portal alone. But the ruling is about any link
  where each player decides for their own permanents, and older links read "any" below or above
  yours plus theirs (Commander): below, Smokestack 2.916 against 4.431, Doom Foretold 2.654
  against 4.002, Braids, Cabal Minion 2.357 against 3.196, Woebringer Demon 1.720 against
  2.226; above, with no cap per side, Call to the Grave 11.027 against 10.020, Defiler of Souls
  8.078 against 6.342; and on triggers each of whose events is one player's (Aether Barrier,
  "Whenever a player casts a creature spell, that player sacrifices a permanent of their choice
  unless they pay {1}.": 0.142 where the ruling reads 0.771; Tainted Aether 0.419 against 1.965)
  and "each player" texts read as one take (Fade Away, "For each creature, its controller
  sacrifices a permanent of their choice unless they pay {1}.", whose ruling has each player
  count their own creatures: 0.151 where the ruling reads 0.776; Words of Wind).
- **Plague Fiend's own side should be nothing** ("Whenever this creature deals combat damage
  to a creature, destroy that creature unless its controller pays {2}."): the creature it
  damages in combat is one blocking it or blocked by it, another player's (CR 509.1a: "The
  defending player chooses which creatures they control, if any, will block."), where its link
  reads either side and its yours 0.487 on Commander. Older than the slice.
- Strangling Grasp keeps 0.1604 on your side on Commander behind the structural hold, where
  its text ("Enchant creature or planeswalker an opponent controls") gives nothing: the
  cautious interim until phase types the face's enchant restriction (67 Aura faces lack it at
  phase v0.133.0; not in `dropped_keywords`: the backlog).
