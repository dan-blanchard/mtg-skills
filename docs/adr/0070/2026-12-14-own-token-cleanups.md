## Amendment, 2026-12-14: a card that only removes tokens it made itself removes nothing of anyone's

The owner's ruling of 2026-12-13 on the board-wipe family's boundaries, (4) (the rulings
digest, "THE BOARD-WIPE FAMILY'S BOUNDARIES"): "A CARD THAT ONLY DESTROYS TOKENS IT MADE
ITSELF IS NO BOARD WIPE (Saproling Burst, Drudge Spell): out of the keys, page and rows; A
SWEEP OF ONE CREATURE TYPE on the whole board IS one (Goblin Pyromancer), the row's line
deciding how much it counts." His words: "Own-token cleanups out; one-type sweeps in
(Recommended)".

The coordinator's G153 reads its examples from the cards' text and rulings: Saproling
Burst, Tombstone Stairwell, Arcane Artisan and Dual Nature say "tokens created with this
[card]", the ruling's cards; Drudge Spell's "destroy all Skeleton tokens" takes "all
Skeleton tokens from all sources" (its ruling of 2004-10-04), a sweep of one creature type,
and stays as it reads.

The rule, CR 607.2c (`rules-lookup`, the 2026-06-19 rules file): "If an object has an
activated or triggered ability printed on it that puts one or more objects onto the
battlefield and an ability printed on it that refers to objects “put onto the battlefield
with [this object]” or “created with [this object],” those abilities are linked. The second
can refer only to objects put onto the battlefield as a result of the first." And CR 111.2:
"The player who creates a token is its owner. The token enters the battlefield under that
player’s control." So the tokens such an ability takes can be any player's (Tombstone
Stairwell: "each player creates"; Arcane Artisan: "that player creates"; Dual Nature: "its
controller creates"), but only the ones the card's own ability made.

Outputs: `~/mtg/tuner-work/cause-graph/impact/own-token-cleanups/` (`census.py` and
`census.txt`, the quick comparison's verdict `quick-verdict.txt`, the job read
`jobread_dump.py` with `jobread-main.json.gz` / `jobread-new.json.gz`, the hand
recomputation `handcheck.txt`, the probe `probe.py`, the standing checks).

### The fact (6de66989)

`DeathLink.tokens_only` ("only tokens it made can die": mobilize, encore) is extended; no
sibling fact. Phase has no form for "created with": it types the filter as a `Typed` filter
of tokens with no controller (or, after the `misparsed_shapes` row "tokens created with this
creature", `controller: You`: Tetravus, Faerie Artisans), every token. The recovery stage
marks the effect (`recovery.mark_created_with`, writing `ConceptNode.created_with_it`) where
its target is a filter of tokens alone (`Token`, with `Another` at most, no card type) and
the ability's own description is read by the shared clause grammar's existing reader as
naming the tokens created with the card (`clause_grammar.tokens_created_with_the_card`);
`reads.names_tokens_it_made` reads the mark, and the instruction's leave link
(`deaths._link`) carries `tokens_only`. No card name, no oracle-text match in a card read,
no number. The node is left as phase wrote it; the mark is the overlay's. Its
`retirement_canary` (`test_created_with_mark_canary`, six cards) asserts the misparse first
(phase's raw records hold the filter of tokens alone with no property linking it to the
card) and fails once phase writes such a link.
The older `misparsed_shapes` row for Tetravus and Faerie Artisans ("tokens created with
this creature" written as tokens you control) stays: all six cards carry `tokens_only`
by the mark, and that row now decides only `whose`.

The mark reaches six cards in the whole bulk, the four of the ruling and Tetravus and
Faerie Artisans, whose rewrite to "your tokens" is wider than their text on their own
side; the same mark, so they carry the fact too (their numbers below). Dual Nature's other
ability ("exile all tokens with the same name as that creature") names no "created with"
and keeps its link.

### The readers (d6349c8a)

`impact.counted_links` (`not link.tokens_only`) already refuses the link, so the removal
number, the removal row's events floor and the board-wipe row's per-use arm do. One reader
let it through: `labels.removes`, which asks only whose (`either` here: the tokens can be
any player's), the role and a blink; every view, key, row arm and search built on it (the
removal and wipe rows' label arms, `removes_one`, `exiles_one`, `commits_a_crime`, the
`removal-label` and `sweep-label` presets, `is_removal`) took these links as removal. It now
refuses a `tokens_only` link. The existing carriers are all `yours`, which `removes` never
took, so nothing else moves (the census).

### The census, whole bulk (35,447 cards)

`census.py` over main's baseline dump (`kit/baselines/4f6ddac5…`, main 0b74dc48) and the
slice's quick dump (`census.txt`; `needside.txt` by `needside.py` for the need pages):

- Link facts: 6 cards, `tokens_only` False to True on each "created with" link and nothing
  else (with the label booleans `removes` / `sweeps` it turns). Every card is legal.
- Removal number (theirs / yours, Commander; Brawl; limited), before to after:
  Saproling Burst 1.1895 / 0.6600; 0.2714 / 0.3831; 0.1938 / 0.2528 to 0 everywhere;
  Tombstone Stairwell 1.1900 / 0.6603; 0.2768 / 0.3908; 0.1996 / 0.2604 to 0;
  Arcane Artisan 1.2859 / 0.7135; 0.3098 / 0.4373; 0.2426 / 0.3165 to 0;
  Dual Nature 1.1208 / 0.6219 to 0.3250 / 0.1803 (Commander), 0.2444 / 0.3450 to
  0.0635 / 0.0897 (Brawl), 0.1595 / 0.2080 to 0.0797 / 0.1040 (limited): its same-name
  exile, which stays;
  Tetravus yours 0.8982 / 0.6964 / 0.2713 to 0; Faerie Artisans yours 0.6992 / 0.4210 /
  0.2981 to 0 (theirs 0 before and after).
- Rows: Saproling Burst, Tombstone Stairwell and Arcane Artisan leave the removal row on
  Commander, Brawl and limited (events 1.19 / 1.19 / 1.29 to 0 on Commander). Dual Nature
  stays in all three by its same-name exile (its events 1.12 to 1.00 on Commander). No wipe
  row moves (none held one).
- Lanes: no ident changes on any card (none of the six emitted a removal, exile, crime or
  wipe key on main).
- Job read (`jobread_dump.py`, copied unchanged, on the eight cards): no answer before or
  after for any of them (each link a sweep or no removal); Drudge Spell and Goblin
  Pyromancer unchanged.
- Need pages (Commander; Historic Brawl none, none of the six is legal there), 279 needs:
  a token is never the commander and never a nontoken creature (`deaths.feeds`, CR 111.1),
  so Saproling Burst and Tombstone Stairwell leave the 89 "the commander dying" and 21 "the
  commander leaving" pages and the pages whose wait asks for a nontoken creature (21 your
  "creatures that dies", 2 opponents' (Shelob, Dread Weaver; Vraska, the Silencer), Koh,
  the Face Stealer, Tokka & Rahzar, Unsupervised); Arcane Artisan, Tetravus and Faerie
  Artisans leave the 21 "commander leaving" pages and Genku's and Tokka & Rahzar's; on the
  pages they keep, the link counts 0 and the bodies they make stay: Tombstone Stairwell
  4.0678 to 3.4075 on 69 "your creatures die" pages (place 41 to 80 of 7,500 on one),
  5.2578 to 3.4075 on any-creature pages, Tetravus 2.2979 to 1.3997 and Faerie
  Artisans 1.9881 to 1.2889 on the leave pages (Super Shredder; Zenos yae Galvus).
- Drudge Spell and Goblin Pyromancer: no fact, number, row, lane or page moves (Commander
  theirs / yours 0.0626 / 0.0347 and 0.2172 / 0.1205, in no row, before and after).

### The death and leave needs: another player's tokens (STOPPED, for the coordinator)

`deaths.feeds` lets a `tokens_only` link feed any wait that does not ask for a nontoken
creature or the card itself, on the side its `whose` allows (`either` here: every side);
`need_reads._death_rung` keeps a repeatable one a supplier (rung 0); `need_reads.death_impact`
reads `impact` with `accepts=feeds`, whose `counted_links` refuses the link, and adds
`impact.bodies`, the creature tokens of YOURS the card makes, where the need has token
keys. So another player's tokens the card made are counted nowhere: Tombstone Stairwell
("each player creates … destroy all tokens created with this enchantment" at each end
step) stays a supplier on the 24 "opponents' creatures dying" pages (Chevill, Bane of
Monsters; Gimli, Counter of Kills; Glissa, the Traitor) at 0, and on 35 any-creature pages
at its own bodies alone. The candidates, with their Commander values:

- (A) As built, the existing reading: the link 0, the card's own bodies kept. Opponents'
  creatures dying 0 (place 119 to 1,237 of 3,999); any creature 3.4075.
- (B) Count a `tokens_only` link on the need pages only (main's reading): 1.1900 and
  5.2578; it counts every token on the board at the board's token share (0.29), not the
  Tombspawns the card made.
- (C) Count the tokens the card makes for each other player (a `bodies` on another
  player's share): no reader exists, so no number; building one is a decision.

Saproling Burst, whose tokens are only yours (its token instruction parked), also stays a
supplier on the opponents' pages at 0 (its `whose` is `either`), under (A) and (B) alike.

### The proof (tests e43d165a)

- Tests on real cards (`test_links_own_token_cleanups.py`): the canary; the six carry the
  fact and are no removal, sweep or row link; Saproling Burst, Tombstone Stairwell and
  Arcane Artisan read 0 on every board and side and are in no row; Dual Nature's same-name
  exile stays; Tetravus and Faerie Artisans read 0 on your side; Drudge Spell stays a sweep;
  mobilize's Warriors keep their fact and feed Zulaport Cutthroat; every counted link is a
  built one and none is `tokens_only`. With the fact removed 17 fail; with the `removes`
  change removed 7 fail. `test_links_exile_misparses.py` now pins Tetravus's and Faerie
  Artisans's own side at 0 (it pinned 0.2713 / 0.6964 / 0.8982 and 0.2981 / 0.4210 /
  0.6992). The card snapshot gains Arcane Artisan.
- The quick comparison against main's baseline (`quick-verdict.txt`): 6 dirty cards a
  format, the clean-card sample 0 of 300 differing on each, 0 loose or errored links, the
  movers exactly the census's six.
- The standing checks (`standing-checks-e43d165a.txt`, copied into the outputs folder):
  PASS (a/b 40 PASS, 0 FAIL; c PASS), every figure equal to the two runs before it
  (6c2b59c2, 0a35ceba: the files differ only in their tree and time lines).
- None of the 55 precons' decks holds one of the six.

### What stays known wrong

- Another player's tokens these cards make and remove feed the death and leave needs at
  nothing (above: the coordinator's to rule).
- Saproling Burst is a supplier on opponents' death pages though its tokens are only yours
  (its token instruction is parked, so whose stays `either`).
- `deaths.feeds` still checks no `Token` narrowing on a link that is not `tokens_only` (the
  backlog's (a), now true of Dual Nature's same-name exile, 0.1803 on Genku's and
  Tokka & Rahzar's pages, and of any other token-narrowed link).

### Odd offers (both readings; settled at merge by the coordinator's G155)

G155: Tombstone Stairwell reads (A), as built: a `tokens_only` link is counted through
the tokens its card makes, never through the board's other tokens ((B) was that
reading, and a double count beside `bodies` on pages that watch any creature); the
tokens a card makes for OTHER players have no reader yet ((C): a later slice, the
backlog), so Tombstone Stairwell is a supplier at 0 on 24 "opponents' creatures dying"
pages until then. Dual Nature's same-name exile stays removal: its text takes any
token with that name, wider than its own tokens.

- Tombstone Stairwell on "opponents' creatures dying" pages: a supplier at 0 under the
  existing reading, or no supplier until (C) exists. Both stand as candidates above.
- Dual Nature stays in every removal row and on the leave pages by its same-name exile
  ("Whenever a nontoken creature leaves the battlefield, exile all tokens with the same name
  as that creature": 0.3250 opposing creatures on Commander): it takes copies of a creature
  that just left, any player's, from any source; read as built (removal of every such
  token, in the rows), or as a cleanup of the copies its first ability makes, which its
  text does not limit it to.

### The independent review, the scoring run and the merge gate (the coordinator's, 2026-12-14)

- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-own-token-cleanups.md`):
  merge after text fixes, applied. Its hand recomputation of Dual Nature's remaining
  number on Commander, 3 x 1.64 x 0.29 x 0.29 x 0.7855 = 0.325018, equals the code's;
  both of its mutations (the mark never written; `removes` not refusing `tokens_only`)
  fail named tests, 17 and 7; a search of every card's text finds the six and no other
  "created with this card" cleanup.
- The coordinator's G153 (Drudge Spell is no own-token cleanup: its ruling, "all
  Skeleton tokens from all sources") and G155 (Tombstone Stairwell reads 0 on 24
  "opponents' creatures dying" pages, place 119 to 1,237 of 3,999, until the tokens a
  card makes for other players have a reader; Dual Nature's same-name exile stays
  removal, 0.325).
- Scoring run N193 against N186 (the 55 precons), on the head before the rebase: 0
  changed pairs (no precon holds a mover). The rebase put the slice on the board-wipe
  keys' part one, itself 0 changed pairs (N192) on other cards.
- The merge gate: the branch rebased onto main 440f8d7a; ONE full dump of the rebased
  head 74a2748f from main's checkout against main's baseline `648beba1…`
  (`~/mtg/tuner-work/cause-graph/impact/own-token-cleanups/dump-74a2748f/`,
  `verdict-mine-74a2748f.txt`): numbers on six cards (the opposing side on 4, the own
  side on 6, the events count on 4, the removal row on 3); link facts and link values
  on those six, none loose or errored; lanes and card basics none; need pages 277 on
  the Commander board by these cards' values and places, none on Historic Brawl's.
  CI's checks on that head pass (the whole mtg-utils suite 16,290 passed, deck-forge
  3,023).

