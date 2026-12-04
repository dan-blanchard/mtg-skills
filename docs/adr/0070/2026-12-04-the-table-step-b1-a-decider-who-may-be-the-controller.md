## Amendment, 2026-12-04: the table step, B1: a decider who may be the controller

The table step's slice B1 (the plan's GAP-DECIDER,
`~/mtg/tuner-work/cause-graph/drafts/plan-table-step.md` section 4; the design `~/mtg/tuner-work/cause-graph/drafts/design-b1-decider.md`), its first two
parts: B1-0 fixes the record where it names another decider than the text, B1-1 plumbs the
decider rule in and leaves it switched off. No per-card number moved on any of the 35,454 cards
the bulk holds. Scripts and outputs: `~/mtg/tuner-work/cause-graph/impact/table-b1a/` (card text
from `scryfall-lookup`, `out/lookup-texts.txt`; rulings from `rulings-lookup`,
`out/lookup-rulings.txt`; rules from `rules-lookup` on the 2026-06-19 rules file,
`out/lookup-rules.txt`).

### The rule (the design's §2; not built on yet)

The terms record writes down who decides each "may", "unless" and "if they do". Some of those
players may be the controller or another player, by the use: each player in turn
(`each_player`), either player, a player the controller picks (`chosen_player`), the controller
of an object the ability names (`target_controller`): `terms.MAY_BE_YOU`. Any player
(`any_player`: "any player may", "unless any player pays") is not one of them: an opponent can
always take it, so it is another player's decision on every share.

A link is counted for a player, its **share**: the card-draw and mana numbers count the
controller's gain, the removal number is asked per side. **Where the decider who may be the
controller is the instruction's own player** (the one it acts on or for: the player who gains,
who receives, whose permanent leaves), **that decider is the share's player**: on the controller's
share the controller's option, no condition (the owner's ruling "one value for every condition":
"A choice the controller makes ("you may") is NOT a condition"; its declined arm a free decline,
the amendment "a condition is read where the text puts it", fix round 1); on another player's
share another player's decision. **Where the decider is not the instruction's own player**, it is
another player's decision on every share, as today.

The rules and rulings it stands on:
- CR 101.4: "If multiple players would make choices and/or take actions at the same time, the
  active player (the player whose turn it is) makes any choices required, then the next player in
  turn order ... makes any choices required, followed by the remaining nonactive players in turn
  order." Its example: "A card reads "Each player sacrifices a creature." First, the active player
  chooses a creature they control. Then each of the nonactive players, in turn order, chooses a
  creature they control." CR 608.2e: "the choices for the first action are made in APNAP order".
  So "Each player may search their library ..." (Weird Harvest) is, on the controller's share, the
  controller's own choice.
- CR 500.1: "Each of these phases takes place every turn, even if nothing happens during the
  phase." CR 102.1: "The active player is the player whose turn it is." So "that player" at each
  player's upkeep is the active player, the controller on their own turn.
- CR 118.12a: "Some spells, activated abilities, and triggered abilities read, "[Do something]
  unless [a player does something else]." This means the same thing as "[A player may do
  something else]. If [that player doesn't], [do something]."" So "Return target creature to its
  owner's hand unless its controller pays {1}." (Crystal Shard) is the option of the creature's
  controller.
- CR 701.21a: "A player can't sacrifice something that isn't a permanent, or something that's a
  permanent they don't control." So whoever may sacrifice decides about a permanent of their own.
- Edric, Spymaster of Trest's rulings: "A creature controlled by an opponent that deals combat
  damage to another opponent will cause Edric's ability to trigger. The creature's controller
  chooses whether to draw a card." and "When a creature you control deals combat damage to one of
  your opponents, you may draw a card." (the decider is the one who gains: aligned).
- Pandemonium's ruling: "If player A controls Pandemonium when a creature enters under player B's
  control, player A controls the triggered ability even though player B chooses the target and
  chooses whether to have the creature deal damage" (the decider is the entering creature's
  controller, not the controller of the permanent hit: not aligned).
- Condescend's ruling: "You scry 2 even if the spell's controller pays {X}." (the scry is the
  controller's whoever pays: not aligned).

### B1-0: the record names the decider the text names

Four kinds of record error, each found on every card the bulk holds; three kept, one put back (`scan_b10.py` →
`out/scan-b10-main.txt`, `scan_step_pay.py` → `out/scan-step-pay-main.txt`), each its own
commit, each proved against the commit before (`kit/verdict.py`, `out/verdict-*.txt`; the
records' deciders card by card, `records.py` + `recdiff.py`, `out/recdiff-*.txt`). No number,
lane or table row moved on any; the link facts that moved are named.

- **a. "unless any player pays" is any player's** (`terms._Builder._payer`,
  `terms.ANY_PAYERS`). phase writes the payer `AllPlayers`, which the shared player read takes
  for each player in turn; by the text any one player may pay, an opponent always can (CR
  118.12a, above). Nine cards: Aether Rift, Barbarian Bully ("unless a player has this creature
  deal 4 damage to them"), Cleansing, Icy Prison, Nakaya Shade, Rhystic Shield, Rhystic Tutor
  ("Unless any player pays {2}, search your library for a card, put that card into your hand,
  then shuffle."), Soul Strings, Wild Might: `each_player` → `any_player`. Link facts moved:
  none (the views read every decider but the controller alike).
- **b. "target opponent may" is another player's** (`terms._declared`). phase names the
  player of "Target opponent may draw a card." by the player the clause declares
  (`DeclaredPlayer`), which the shared read takes for a player the controller picks; the record
  now reads it at the target of the clause that declares it, else at the clause's own player
  slot. Six cards: Kuroki, Thief of Talents; Phelddagrif; Questing Phelddagrif; Soldevi
  Heretic; Tataru Taru ("When Tataru Taru enters, you draw a card and target opponent may draw
  a card."), and Undercity Plunder ("Target opponent discards a card. Then they may discard an
  additional card."): `chosen_player` → `another`, and the "if they do" waiting on it. Mishra's
  Command ("Choose target player. They may discard up to X cards.") stays a player the
  controller picks. Link facts moved: none; the five draw cards move from DRAW L25c to DRAW L25
  (20 and 19 Commander-legal cards).
- **c. "that player may pay" at each player's upkeep: built, proved, and put back.** phase
  writes "At the beginning of each player's upkeep, that player may pay {2}." with the payer
  `Controller`, so the record reads the payment as the controller's option. The fix read such a
  payment (an optional `PayCost` with payer `Controller`, in a trigger at a step of every
  player's turn, whose "if the player does" / "if they don't" clause acts for that player) as
  each player's on their own turn (CR 500.1, 102.1, above), on three cards of the bulk: Fraying
  Line, Emberwilde Djinn ("that player may pay {R}{R} or 2 life. If the player does, they gain
  control of this creature."), Umbilicus ("that player may pay 2 life. If they don't, they
  return a permanent they control to its owner's hand."); Kitt Kanto, Mayhem Diva ("you may tap
  two untapped creatures you control. When you do, ...") was the look-alike its "when you do"
  told apart. It moved no number and only Fraying Line's two leave links ("Otherwise, exile
  this artifact and each creature without a rope counter on it": `certain` True → False, "an
  opponent's choice" added), but the commander need pages read `certain` (`need_reads
  .death_strength`): Fraying Line's place and values moved on 36 need pages and its order on 4
  (`out/needdiff-b84020de-vs-baseline.txt`). A tuner-read value moved, so the fix was put back
  (its own commit) and stays in the backlog with that measurement: whose decline Fraying Line's
  "otherwise" is on your own upkeep is the design's Q1.
- **d. "that permanent's controller may sacrifice" is that controller's** (`terms._departs`).
  The record's one departure from the shared read named Chain of Vapor's "Then that
  permanent's controller may sacrifice a land of their choice." another player's, where Chain
  of Silence's "That creature's controller may sacrifice a land of their choice." is
  `target_controller`: one reading for one wording now, the controller of the object the
  ability names, who may be the controller (CR 701.21a). One card: Chain of Vapor, `another`
  → `target_controller`. Link facts moved: none; it moves from DEATH L25 to L25c (3 cards).
  **DEATH L25 then turned no fact on any card** (its predicate, another player's "may" on the
  instruction's own clause, held on four links and moved nothing there): the table's own rule
  is that every row turns a card (`test_the_removal_table_is_well_formed`), so it was deleted
  with the fix, and L17b, which named it in `delete_with`, is deleted with L25c alone. L17b's
  own count falls from 6 to 2 (Pillar Tombs of Aku, Star Athlete): on the four cards whose
  other player's "may" the record already names (Braids, Arisen Nightmare; Braids's Frightful
  Return; Fandaniel, Telophoroi Ascian; Rakdos, Patron of Chaos) it now sets the record's own
  decision (a follow-up commit, as the table scan recounted it).
- **e. A check, no fix**: `reads.optional_clause_actor` answers every player for a sentence of
  its own under an optional clause (The Second Doctor's "Each opponent who does can't attack
  you or permanents you control during their next turn."; Zagorka, Mother of Sanctum's the same
  shape). The record's alignment fact asks the shared player read about such a node on three
  cards of the bulk: The Second Doctor's, Zagorka's and City Hall's (a plane, legal nowhere:
  "Each player who does can't attack you during their next turn.") `AddRestriction`, where the
  read answers `each`
  (`reach.py` → `out/reach-*.txt`: every call on a node where `optional_clause_actor` answers
  every player and the owner names no actor; the others are the eight wheels' draws and the
  each-player searches, right by the text). The text names the opponents who did; no link of
  any family is built from a restriction, so no fact reads the answer today. To settle before
  B1-3 turns the share on (the backlog). `reads.instruction_player` is unchanged.

### B1-1: the share, plumbed in and switched off

Where the rule lives is the design's choice (a): **the record's views take the share as an
input**, so the record stays literal ("each player") and every family resolves a decider the
same way.

- **The record** (`terms.Decider.aligned`, `terms.After.aligned`, set by
  `terms._Builder._align` once every record and wait is settled; `None` for a decider who
  cannot be the controller): whether the deciding player is the instruction's own, the one it
  acts on or for (`_Builder._aligned`). An "unless" is the payer's own where the instruction
  acts on a permanent or player other than the card and the controller (Crystal Shard; not
  Condescend's scry, not Carrionette's own exile); a "may" carried from an earlier clause, and
  an "if they do" on another player's option, where the instruction acts for that player by
  the shared player read (Snort's draw, Curse of Chaos's draw; not Pillar Tombs of Aku's own
  sacrifice, not Divert Disaster's Lander); any other "may" is offered to the player who acts,
  save where the instruction acts on a permanent that player picks from anyone's (Pandemonium,
  Death Match), and a sacrifice is always its decider's own (CR 701.21a).
- **The views** (`terms.resolved(record, share)`; the `share` keyword of `conditional`,
  `own_condition`, `after_is_condition`, `decided`, `optional`, `your_option`,
  `option_deciders`): on a share, each aligned decider who may be the controller is that
  share's player (`you` / `another`); a decider that is not aligned is read as written.
  `share=None` is the record as written. `terms.reads_by_share(tree)`: whether any record of
  the tree holds an aligned such decider (a tree with none reads the same on every share).
- **The derived-fact step** (`legacy._read_for`, `draw_facts`, `mana_facts`, `death_facts`):
  takes the share and resolves after the rows' rewrites, so a standing row still turns what it
  turned. `legacy.MAY_BE_YOU` is `terms.MAY_BE_YOU`.
- **Removal**: the leave and death links are built per share where a tree's record reads by
  share (`deaths.leave_links(tree, share)`, `card_leave_links(card, share)`,
  `card_death_links(card, share)`, the share threaded through every builder to
  `deaths._record_facts`), one build otherwise. The removal number reads the build of its
  side's share where asked to read by side (`impact.impact(..., by_side=True)`,
  `impact.SIDE_SHARE`: yours `you`, theirs `another`, any none, the design's Q2); the two rows
  read the opposing side's (`labels.removes_for_a_row` / `sweeps_for_a_row(...,
  by_side=True)`); the need pages read each wait's side (`need_reads.supplies_deaths`,
  `supplies_one_death`, `supplies_deaths_surely`, `death_impact`, `death_strength`,
  `kills_gained`, `by_side=True`).
- **Card draw and mana**: the share reaches them only through `legacy.draw_facts` /
  `mana_facts`; their builders (`draws._record_facts`, `mana._record_facts`) pass none. Not
  built: choosing it per link. The share a card-draw link is counted for follows from who gains
  (`whose` in `labels`' gaining set: yours, every player's, a player you pick), but the card-draw
  facts are worked out per instruction (`draws._base`) before the link knows who gains, so B1-3
  must build them after `whose` (the design's §3 item 4 says so); a mana link knows its `whose`
  (`mana_impact.counts_as_yours`) where its facts are built.
- **Switched off**: every caller passes no share and reads by no side, so every fact and number
  is today's. The caches: the leave and death links' card reads (the write-back sidecar
  `<bulk>.card-reads.pkl`) keep each share in its own namespace (`leave_links`,
  `leave_links:you`, `leave_links:another`; `death_links` likewise), under a key covering
  `deaths`' import closure (`terms` and `legacy` with it); the tree memo keeps each share's
  build under its own key (`_xw_leave_links`, `_xw_leave_links:<share>`); the terms record's
  memo holds no share (the alignment is a fact of the record, the share read per call); the
  signals index's key covers `terms` and `legacy` and re-keys; the tree store's covers neither,
  as before.

**The alignment fact on the design's population** (`align_check.py` → `out/align-check-*.txt`;
the design's census re-run on main, `out/census-main.json`, 181 links, of which 111 have a
decider who may be the controller): 100 links agree with the design's §3 item 1 split (the
11 carried "unless its controller pays" riders, ten counterspells' and Tibalt, Wicked
Tormentor's, Divert Disaster's Lander, Death Match,
Pandemonium and Immersturm, Pillar Tombs of Aku's and Carrionette's own links not aligned;
everything else aligned); 9 left the population with B1-0 (Rhystic Tutor, Soul Strings,
Cleansing, Icy Prison: any player; the five "target opponent may draw" cards: another player);
2 differ, both where the record follows a parse that is wrong by the text (no number reads the
fact while the share is off):
- Mind Whip's "If they don't, this Aura deals 2 damage to that player": phase writes the damage
  on `ParentTarget`, so the instruction acts on the enchanted creature, not on the player who
  declined (not aligned); by the text the damage is to the decider (aligned), and the leave link
  itself should not exist (the backlog). The design read it aligned by decider kind.
- Soul Tithe's "that player sacrifices it unless they pay {X}": phase writes the sacrifice on
  `SelfRef`, the Aura, so the payer does not control it (not aligned); by the text "it" is the
  enchanted permanent and the payer its controller (aligned).

**Proved** (`~/mtg/tuner-work/cause-graph/impact/table-b1a/out/`; the kit,
`impact/kit/`): every B1 commit against the one before and the last against main's baseline
(the source tree of 818ac186): no number, row answer, lane or table row moved; the link facts
moved nowhere on the last commit; the need pages, dumped on the last commit, are identical in
full order (its verdict, `out/verdict-<last commit>-vs-baseline.txt`).

**What the review left** (`~/mtg/tuner-work/cause-graph/drafts/review-table-b1a.md`: merge
after text fixes; card text from the coordinator's lookups). For the slice that turns the
share on (B1-3):

- *The "unless" payers who control the object the ability names are in.* The design left
  them as a choice; the build put `target_controller` in `terms.MAY_BE_YOU`, so turning the
  share on moves them too: on your own side on Commander, Carrionette 1.092 to 1.285, Crystal
  Shard 0.528 to 0.755 ("Return target creature to its owner's hand unless its controller
  pays {1}."), Erratic Portal 0.584 to 0.988, Excise 0.589 to 0.841, Fade Away 0.109 to 0.156
  (the review's whole-bulk run with every row standing). That is the ruling's reach, not a new
  one (CR 118.12a makes an "unless" the payer's option, and on your own share the payer is
  you; "a ruling reaches every case that shares its reason"): the coordinator's reading,
  recorded so it can be disputed. B1-3 lands them as a commit of their own, each worked by
  hand.
- *On your own share, "a permanent of their choice" is still read as a victim's pick.* Aether
  Barrier ("that player sacrifices a permanent of their choice unless they pay {1}.") and
  Possessed Portal ("each player sacrifices a permanent of their choice unless they discard a
  card.") keep the 0.25 share a victim gives up a creature at (`impact._victim_picks_another`)
  where the picker is you; the glossary's free choice reads the outcome best for the thing
  counted. B1-3 settles it with the share, measured.
- *Two tests to write first in B1-3*: one that resolves an aligned "if they do" (deleting
  `terms.resolved`'s `After` branch fails no test today: Curse of Chaos, Pillar Tombs of
  Aku), and `test_no_share_changes_no_fact` against literal values (it compares a call with
  itself).
- *Record facts wrong by the text that no link reads today* (the backlog): the alignment of
  41 follow-on instructions with no player slot of their own (Weird Harvest's put and
  shuffle); "target opponent ... unless they" payers still recorded as a player the controller
  picks (Thornplate Intimidator: "target opponent loses 3 life unless they sacrifice a nonland
  permanent of their choice or discard a card."), and an opponent-only payer recorded as each
  or either player (Hope-Ender Coatl: "counter target spell an opponent controls unless they
  pay {1}."); `your_option` resolving the share on a path of its own.
