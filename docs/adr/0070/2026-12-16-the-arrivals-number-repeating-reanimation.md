## Amendment, 2026-12-16: the arrivals number: repeating reanimation

The second piece of the enters family's number (the design
`~/mtg/tuner-work/cause-graph/drafts/design-counter-and-arrivals-numbers.md`, PART B, B2.2
and B2.9, slice A2): `arrivals_impact.arrivals(card, board)` sizes a REPEATING reanimation
(a step trigger, an activation, a repeatable trigger) from a graveyard, with the supply's
cap. Before it, 255 such links (246 cards, 133 played) read 0 with "unsized: a repeating
reanimation (slice A2)". Read by nothing: no lane, existing number, need page or swap moves,
and it is not scored.

### The rules

`rules-lookup` on `comprehensive-rules-20260619.txt`, beside slice A1's (CR 110.2a, 603.6a,
400.7, 111.7):

- CR 603.2: "Whenever a game event or game state matches a triggered ability's trigger
  event, that ability automatically triggers." (Each upkeep or end step a repeating
  trigger's card is out is a use.)
- CR 503.1a: "Any abilities that triggered during the untap step and any abilities that
  triggered at the beginning of the upkeep are put onto the stack before the active player
  gets priority" (an upkeep use reads the graveyard as the turn starts: the supply's
  START).
- CR 602.1: "Activated abilities have a cost and an effect." (An activation's uses are the
  shared machinery's: the measured use-rate table at its cost, paced by what it spends.)

### The owner's decisions it follows

From `drafts/rulings-digest.md`: the arrivals number is events with the worth beside,
never summed (THE OWNER'S THIRTEEN DECISIONS, 6); a symmetric effect keeps its parts apart
(11); a figure is used only for the kind of card it was measured on, else unsized with a
word (13); on Brawl and Commander, own timing, carried worth (14); a reanimation's own value
counts the AVERAGE creature card a graveyard holds, and a graveyard return counts once only
"until its supply is measured" (THE ZONE MOVES, 1): it is measured, so it repeats. Q4
(TIMED) is a one-shot's and does not apply to a repeating use: its turns are the
machinery's.

### The formula (the design's B2.2, B2.9), as built

For each repeating link the number sizes (the same graveyards, counts, mana value bounds
and narrowings slice A1 reads; `link_word` gives it no word):

- **Uses.** The count-once ceiling's reading (`life_impact.reading`) and its uses by own
  turn (`life_impact.uses`): a step trigger at the rules' rate, an activation at the
  measured use-rate table paced by its cost, a trigger on an event at the board's rate, each
  turn the card is out; a use the conservative rule holds back counts ONCE (marked "counted
  once: the count-once ceiling"). `EnterLink` now carries the life number's amount facts
  (`route`, `amount_kind`, `board_count`, `rated_by`, `surface`, `whose`, `per_player`), as
  `GraveyardLink` does, and the machinery reads the link with its count's amount (one where
  the count names none: a put's count is read off the supply's `count_dist`, never "counted
  off what no board carries").
- **Each use** on own turn `t` takes `min(p(t) c(t), left / out) * uses(t)` creature cards
  (`p` the share whose graveyard(s) hold one the link can take, `c` the count given one,
  slice A1's `_read`), the uses together at most `left`.
- **The cap** (`_cap`): `graveyard_impact._held`, now taking a graveyard's count before a
  round and the round's flow as parameters (its own reading unchanged), on the graveyard
  supply's creature cards: as each copy arrives its graveyards hold the supply's `mean`,
  and each round it is out they gain the supply's `refill.creature`; `left` is that less
  the arrivals the card's uses took before; `out` is the share of games the card is out
  (`impact.turn_weights`). One cap a (graveyard, moment), carried across the card's uses and
  its links, turn by turn (B2.9). Yours: your graveyard; an opponent's the caster picks:
  `n` opponents' graveyards; any graveyard: yours and each opponent's; an each-player put's
  opponents: one opponent's own cap, times `n`.
- **The moment:** the supply's END for an end-step trigger, the START otherwise (the file's
  `meta.moments`: START for an upkeep trigger or a sorcery-speed use); a use at no upkeep
  or end step (an activation, a trigger on attacking, dying, damage) is read at its turn's
  START, marked stated.
- **Presence:** each arrival at `S(t)`, the average graveyard creature's worth at that turn
  (slice A1's), yours only; a stay that ends with the turn reads presence 0.
- **Times the chance** (`life_impact.chance` on the reading: the delivered share, and the
  condition value where the reading is conditional).
- **A card's sum:** slice A1's, the best mode within a unit, added over abilities, the best
  face (`impact.best_by_ability`); one-shot links keep slice A1's reading untouched.

No numeric literal but 0 and 1 in the module; every figure from `graveyard_supply.json`,
`body_presence.json`, `general_inputs.json` and the board.

### The hand values (`impact/arrivals-number-a2/hand.py`, `hand-values.txt`)

From the data files alone; the shared machinery's uses and out-shares by turn are its
inputs (`machinery.json`, written by `machinery.py`). Per seen copy, your arrivals (cards) /
presence (points), after the chance:

| card | limited | Commander | the cap |
|---|---|---|---|
| Meren of Clan Nel Toth (yours, END; counted once, x 0.95 x 0.70) | 0.3291 / 3.317 | 0.3564 / 3.554 | binds a little (limited 0.3355 uncapped) |
| Portal to Phyrexia (any graveyard, upkeep) | 0.7903 / 6.830 | 1.7911 / 15.373 | does not bind |
| Chainer, Dementia Master (any graveyard, an activation) | 0.2530 / 2.274 | 0.5605 / 5.090 | does not bind |
| Dawn of the Dead (yours, upkeep; exiled at the end step: presence 0) | 0.9202 / 0 | 1.6449 / 0 | BINDS: 1.9709 uncapped on Commander |

The code reads every one inside its two-sided range (`test_links_arrivals_impact.py`).
Theirs is 0 on each (no each-player repeating put is sized among played cards).

### The census (`census.py` on main `f565b7bbf` and on the slice, `compare.py`, `compare.txt`, `words.py`, `words.txt`)

- **A1's cards unmoved:** 1,504 cards with an enter link and no sized repeating link: 0
  differ from main on any part, on limited or Commander. The one card with both
  (U.S.S. Reliant, From Hell's Heart) keeps its one-shot link's slice A1 reading.
- **Sized:** 103 repeating links on 101 cards (53 played, 0.68% of play weight; 100 read 0
  on main). 63 links (33 played cards) read repeating, 40 links (20 played cards, 0.29%)
  read once by the count-once ceiling: "a condition" alone 15 links (9 played), an event
  with no measured rate (cast, specialize, deal damage, mutate, class level, dungeon) 16, a
  condition beside another word 4, and one each of the emblem delivery, a transform first,
  counters it cannot count, an ability on another permanent, an effect cost.
- **The cap binds** on 25 cards on limited (12 played: Archpriest of Shadows, Dawn of the
  Dead, Journey to Eternity, Liliana, Death Wielder, Nethroi, Apex of Death, Shilgengar,
  Meren a little) and 13 on Commander (8 played). Most bound: Dawnbreak Reclaimer 1.266 of
  5.137 (a misread, below).
- **What stays unsized, by word** (the 255 links main read as "a repeating reanimation";
  links / played cards / play weight): a narrowing the supply does not read (a name, a
  subtype, "this turn", a power bound, an equality, a bound beside a count above one) 53 /
  31 / 0.17%; THE CARD A TRIGGER WATCHED (new: "When enchanted creature dies, return that
  card", a granted "return it", Tergrid) 52 / 29 / 0.29%; a noncreature put 34 / 17 /
  0.10%; another zone (graveyard and library, hand and graveyard) 10 / 3 / 0.03%; every
  graveyard's cards 3 / 2 / 0.02%. No sized repeating link reads 0 uses on either board.
- **The twenty largest by presence on Commander** (cards / points): Death Is Irrelevant 2.535
  / 22.55; Captain N'ghathrod 2.256 / 21.79; Debtors' Knell, Portal to Phyrexia, Virtue of
  Persistence 1.791 / 15.37; Battle of Hoover Dam 1.661 / 13.67; U.S.S. Reliant 1.475 /
  12.98; "The Ignoble Serpent" 1.385 / 12.78; Chorale of the Void 1.296 / 12.15; Dawnbreak
  Reclaimer 1.266 / 12.04; Shilgengar 1.162 / 10.08; Reya Dawnbringer, Sheoldred,
  Whispering One 1.126 / 9.78 (the rest in `compare.txt`).

THE ENTER-LINK MISREADS SIZED AS READ (slice A1's rule: a link that misreads its card is
sized as read, `proof-kit card` text read for each): Captain N'ghathrod ("artifact or
creature card ... put there from their library this turn": no narrowing on the link),
"The Ignoble Serpent" ("sea monster creature card": no subtype), Bloodbond March ("all
cards with the same name as that spell": no name), Dawnbreak Reclaimer (one card from an
opponent's graveyard and one an opponent picks from yours, "under their owners' control":
read as "all" from yours, under you; the cap holds it to 1.27 of 5.14).

### Odd offers (for the owner; nothing decided here)

1. **A repeating use the conservative rule holds back** (40 links, 20 played cards, 0.29%
   of play weight; Meren's "if that card's mana value is less than or equal to the number
   of experience counters", The Soul Stone's harness). (a) AS BUILT, the design's B2.2:
   the count-once ceiling, once. (b) Repeating at its own rate times the condition value
   where its delivery has a rate (`impact.repeat_reading`): Meren 0.6215 / 6.127 on
   limited and 0.8051 / 7.845 on Commander (built: 0.3291 / 3.317, 0.3564 / 3.554); The
   Soul Stone 1.1455 / 10.667 on Commander (built 0.2333 / 2.252); 8 of the 20 played
   cards move (`offers.txt`). (c) Unsized with the conservative rule's word: the 20
   played cards read 0 (the brief's "a cost the machinery cannot pace, a condition
   unread").
2. **The cap of a mana value bound** (Sun Titan's "mana value 3 or less") pools every
   creature card's `mean` and `refill` (a ceiling, marked): the file holds no bounded mean.

### BEFORE ANYTHING READS THIS NUMBER

Slice A1's list holds (the supply neither a floor nor a ceiling, the presence gross and
carried on Commander, the kind mix stated there, graveyards independent, misreads sized as
read), and:

1. The cap's refill is the supply's gross inflow; the graveyard's other outflows between
   uses (exiles, the opponents' own returns) are in its `mean` only as each copy arrives
   (stated).
2. "Any graveyard" and an opponent's graveyard pool `n` opponents' graveyards in the cap
   (stated, as the one-shot's independence).
3. A use at no upkeep or end step reads the supply at its turn's START (stated).
4. A held-back use counts once (odd offer 1).
5. A mana value bound's cap is every creature card's (odd offer 2).
6. The four misreads above are sized as read.

### Coverage

`proof-kit coverage --summary --against` main `f565b7bbf`'s baseline, on this slice's own
full `--noneeds` dump with its coverage rows made by this slice's kit
(`arrivals-number-a2/coverage-summary.txt`, `entering.txt`): played nonland cards covered by
a number 34.6% to 34.7% of cards (3,851 to 3,870) and 40.7% to 41.0% of play weight: 28
nonland cards change class (0.30% of play weight), 19 newly covered (+0.25%), none leaving.
Partly to covered: Portal to Phyrexia, Virtue of Persistence, Liliana, Waker of the Dead,
Sun Titan, Cauldron of Essence, Liliana, Death's Majesty, Rat King, Verminister, Archpriest
of Shadows, Olivia, Crimson Bride, Xu-Ifit, Osteoharmonist, Teshar, Ancestor's Apostle,
Scion of Darkness, Reaping Willow, Shilgengar, Whisper, Blood Liturgist, Altar of Bhaal,
Liliana, Death Wielder, Order of Whiteclay, Redemption Choir; unread to partly: Death Is
Irrelevant, Ajani, Adversary of Tyrants, Vat of Rebirth, Tyvar, Jubilant Brawler, Chorale of
the Void, Illicit Masquerade, The Cauldron of Eternity, Deadbridge Chant, Out of the Tombs;
Emeria, the Sky Ruin partly to the land drop. Meren, Chainer and The Soul Stone stay partly
(other abilities). The new word "the card a trigger watched" holds 27 played cards (0.20%
of play weight) in the readout's table. Every newly covered card is covered on a STATED
input (the delivered share).

### The proof

- Lint, format and `uvx ty check src/`: clean.
- The whole mtg-utils suite under an empty HOME and cache: 17,545 passed, 973 skipped; the
  whole deck-forge suite: 3,023 passed.
- `test_links_arrivals_impact.py`: the four cards' hand values inside their two-sided
  ranges on limited and Commander; the cap binding on Dawn of the Dead (1.645 against 1.971
  lifted) and never past the supply plus its refill; the cap carried across Archpriest of
  Shadows' two links; any graveyard pooling yours and each opponent's; Tergrid unsized;
  U.S.S. Reliant's one-shot uncapped. Eleven mutations, each caught (`mutations.txt`): the
  cap lifted, the per-use bound dropped, the refill dropped, an end-step trigger at the
  START, any graveyard's cap as yours alone, the cap not carried across links, the
  count-once mark never set, the uses vehicle with no amount, a repeating link read as a
  timed one-shot, the watched word dropped, a stay ending with the turn keeping its
  presence.
- The quick comparison against main `f565b7bbf`'s baseline: NUMBERS none moved; CARD
  BASICS 0; LINK FACTS 0 cards; LANES 0 changed; NEED PAGES 0 changed on both boards; the
  clean-card samples 0 differ; "QUICK READING: nothing the tuner reads moved, as far as a
  quick dump can see" (`quick-verdict.txt`).
- The standing checks (`standing-checks-667f188e6-dirty.txt`, the docs uncommitted): a/b
  PASS (40), c PASS.
