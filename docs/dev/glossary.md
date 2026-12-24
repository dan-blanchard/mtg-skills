# Glossary of the slice process

One line a term. What a tool does is in [`../slice-kit.md`](../slice-kit.md).

- **SLICE**: one decision, built, checked, reviewed and merged on its own branch.
- **WORK ORDER**: a planner's written plan a mechanical builder transcribes: the scope, the
  formulas, the edits, the tests, the checks in order, the stop conditions (the template is
  [`work-order-template.md`](work-order-template.md)).
- **PRE-REVIEW**: the mechanical check `slice-kit pre-review` runs before any review.
- **HARD FINDING**: one of the pre-review's three findings that send a slice back (exit 3).
- **MERGE GATE**: the coordinator's `proof-kit gate`: the whole pool against the baseline, the
  coverage rows and CI's checks on a frozen copy (never "the gate" bare: the tuner keeps its
  own "card gate" and "upgrade gate").
- **BASELINE**: the proof kit's whole-pool dump of main, and only that.
- **BASE RUN**: the scoring run a new one is compared with.
- **LAND**: install the merge gate's dump as main's baseline after the merge
  (`proof-kit land`); "adopt" is only for an older kit's baseline.
- **METHOD NOTE**: the half page a new parser file or data table needs before it may be committed
  ([`methods/README.md`](methods/README.md)); a method checker allows or refuses it.
- **VERDICT FILE**: a reviewer's `verdict.json`: one closed word on one commit; `slice-kit merge` asks for one
  that says `MERGE`.
- **CANDIDATE BRANCH**: `candidate/<slug>` on GitHub: the commit about to become main, there until its checks are
  green or red.
- **REPIN**: rewrite the expected values of tests after a board input moved, keeping each
  test's form (`slice-kit repin`).
- **CENSUS**: what moved, family by family and board by board, between two trees or two dumps
  (`slice-kit census`).
- **QUICK PASS**: a reading the coordinator chose for a kind with no measurement (the owner's
  decisions 74, 75 and 88); its own status "quick pass", worse than stated, counted apart on the
  coverage meter's own line.
- **RULE-CHANGING LINE**: a line that overrides a rule of the game for as long as its card is in play (cast sorceries at
  instant speed, an extra trigger, "can't gain life").
- **COUNTED ELSEWHERE**: said of a line whose worth another line of the card, or fit, already carries; it names which. _Avoid_:
  no value, worthless.
- **LEARNED WORTH**: a worth the refit takes from real games for a whole kind of line, where no number measures it.
- **READ** and **PRICED**: the coverage meter's two numbers: a line is READ when we know what it does and how often or how long;
  PRICED when it also has a worth, measured or learned.
- **OWED**: said of a line that is read and not priced because a number of our own is still to be made (the extra cost, the
  earlier cast, the body of a creature put into play, a back creature). It stands in no group; the refit is not asked. The
  third state beside PRICED and LEARNED.
- **TURNS IN FORCE**: how long a rule-changing line's card is out, per seen copy; the amount the refit reads for such a line.
- **NO-VALUE LIST**: the old name (until 2026-12-22) for the lines that are now counted elsewhere or wait for a learned worth;
  in the code class N is now COUNTED ELSEWHERE and class W LEARNED. No line is worth nothing by decree (ADR-0073's amendment of that name).
- **SCORED SLICE**: a slice that changes what the tuner reads, so a scoring run is needed.
- **FALL-THROUGH**: when the tuner's guard refuses a pick (the deck would fall under its removal floor), the next candidate for
  the same place is tried, not the place left empty.
- **DECLARATION**: the slice's small `slice.toml` outside the repo: its name, base, the
  families it moves, whether it is scored, its amendment and its token budgets.
- **the quick pass's table**: `data/quick_pass.json`, one ROW a reading (a word its number gives now, a family, a formula, a lift, a factor's path, a direction, why), read by the DISPATCHER `links/quick_pass.py` (`reread`): the family's own reading of the link with its condition lifted, times the row's factor, status quick pass.
- **SECOND CAST**: a card cast again from a graveyard or exile by its own keyword (flashback, escape, jump-start, retrace, harmonize, rebound, paradigm, warp, buyback); its own part, the card's figures read again on the second cast's board (the owner's decision 83).
- **CARDS LOST**: the draw family's part for a card an opponent's hand loses (a discard, a pick from a revealed hand); never added to cards gained.
- **USES BY RULE**: decision 79's quick-pass reading of a triggered one-turn boost: one use an
  arrival (or a Saga chapter's turn), one a turn out for a step trigger, `Board.event_rate` a
  turn out for any other event, each worth half a round; `ability_boost_impact.use_rule` names
  the row.
- **plain counter**: the HARD group's reading at a card's mana value, never its own curve (the quick pass's narrowed and returning counters).
- **MADE BODY**: a creature of yours a card's text makes that is no token (an earthbend's land, a face-down card); the token count reads tokens only.
- **a static on itself**: a static ability whose subject is the card's own body ("as long as ..., this creature gets +2/+2 / has flying"), read in the boost family on the body's own rents; under a condition it is a quick-pass reading.
- **GENERIC EVENTS**: the effects no family reads, counted as events (decision 82).
- **A STATIC NO FAMILY READS**: the E sub of a static or replacement no family reads.
- **LOCK**: the locks family's link: a static that keeps another creature from attacking or
  blocking, or BLANKS it (removes all its abilities, CR 613.1f), counted as events
  (`links/lock_impact.py`: kept from attacking, kept from blocking, blanked, turns locked).
- **count level**: one value of a counted amount, with its share over the turns it is read on.
- **WAIT**: one trigger of a card whose event another card of the deck can make happen
  (`links/waits.py`: a `WaitLink`, facts only); a step trigger is none (no card supplies a step).
- **STRENGTH**: what a card is worth on its own in a format, whatever deck it is in (ADR-0073's own
  value); shown as 0 to 100 among the cards played in that format, in five tiers.
- **FIT**: what a card adds to this deck beyond its strength: the PAIRINGS it completes and the deck's SHAPE.
- **READ (strict)**: every effect of every line of the card is answered for: priced, learned, or counted elsewhere.
- **SILENT**: an effect of a counted line that nobody reads (a family's word for it is no reading, but for the closed
  list of `answers.CLOSED`); it makes the line, and so the card, not read.
- **READ-THROUGH**: agents compare a card's own text, its rulings beside it, with what the code says the card does.
- **MISREAD**: said of a line the code reads otherwise than the card says it, found by the read-through and confirmed by a judge
  against the text, the rulings and the rules. A stated limit of a reading is no misreading.
- **OPENED LINE**: a line known to be misread and not mended yet: its card does not count as READ, and a figure of it stands only
  where it does not flatter the card. A mend closes it.
- **CHECK-READ**: said of the share of play whose cards the read-through has compared with their own text; given beside the meter.
- **LINKED**: a card that waits for something is linked when the cards that supply it are found from their parsed text.
- **PAIRING**: two cards of a deck, one of which supplies what the other wants; a KIND of pairing (one theme, one
  wait) has one worth, learned from games.
- **PAIR SIZE**: that worth: what one more linked pair of the kind adds to the chance to win when both are drawn, cut by how well
  sizes learned from some sets foretell a set they have not seen.
- **FIRST and FURTHER PARTNER**: the first card that completes a pairing for a card, and any beyond it; whether the first counts
  more is a question put to the games.
- **FEW-SET THEME**: a kind of pairing seen in one to three of the practice sets; it counts wherever its mechanic returns, at a
  size cut for having been seen so seldom.
- **LINKED PAIR**: one copy that wants and another copy that supplies it, in one list of a kind of pairing, both in one
  deck; a copy never pairs with itself. A deck's count is by kind, summed over the kind's lists.
- **CLASH**: a kind of pairing named, before any result is read, as one that may hurt (a board wipe beside your own token
  makers). It is measured like any other and lowers a value only where games show harm; one that cannot be proven is a note.
- **DECK SHAPE**: how many of each thing a deck holds (lands, creatures, removal, each mana value), and so what one
  more of it is worth.
- **DECK SCORE**: the model's estimate of how often this whole list wins against the format's usual opponents; what
  judges a switch.
- **LIKE PLAYERS**: players of 100 or more recorded games in the same band of long-run win rate and at the same rank;
  rank alone says who was played, never how good a player is.
- **VALUE**: strength and fit together. These three are the words a person sees; module names keep
  the older ones.
- **SWITCH**: the moment a format's tuner starts to order cards by strength or value (ADR-0073's
  amendment "limited switches first"); before it the numbers are only shown.
- **PLAN VALUE**: what a deck's cards add to its payoffs' waits beyond the average deck, per
  seen copy, one part per family, side and unit; netted, so it can be negative (the owner's
  decision 104; `links/plan_value.py`).
- **PARKED CLAUSE**: text phase leaves as `Unimplemented`. Our parser reads it by a rule
  for its pattern, or it stays unread under phase's own word; no table says what it does.
- **WAY / EARLIER CAST**: one way a card can be cast and the mana it asks for on a turn; a card whose own cost a
  count cuts (convoke, delve, affinity) has one way, whose mana falls with the count (`links/ways.py`).
  A card with one optional extra cost in mana (kicker, offspring) has TWO ways, paid and not, which
  share out its casts (`ways.card_ways`); each family reads each way's record and the figures add.
  A card with more ways (modes at a cost, two kickers, a cost paid N times, overload: `ways.card_casts`) gives each
  FIGURE the best way its turn's mana pays (`ways.best_ways`).
- **CHOICE / OPTION**: things a card prints of which one use does some and not the others (a modal
  spell's or ability's modes, a walker's plus and zero loyalty abilities); each is an OPTION, at
  its full number, marked on its links and never added to the others (`links/choices.py`; the
  owner's decisions 122 and 125).
- **WANT / SUPPLY** (fit, `links/wants.py`): a want is a place where a card's own text pays when a thing happens, is
  there or is counted; a supply is a way a card is, makes, puts or does that thing. The two sides of a LINKED PAIR
  (above), under one list of one KIND (`data/fit_kinds.json`: fourteen kinds and one clash). A list is one thing wanted
  (Elves, Bats), and a card that wants is no supplier of its list (in the fourteen kinds; in the clash every copy is
  both). The same two cards count once in each list they share; two copies of one legendary count twice.
- **THE LADDER**: the three stated steps (seldom .1, sometimes .3, even .5; `data/quick_pass.json`, `ladder`) for a
  condition nobody counts that is plainly rarer than the one condition value (.7). A row names the counted neighbour.
- **GATE** (`links/gates.py`): what a whole line waits for (a death this turn, a level, mana beside the arrival), as a
  counted chance by own turn that every family asks in the same place.
- **FED EVENT** (`links/fed.py`): an event the card's own lines bring about, read at the rate its makers bring it.
- **HONEST LOOK**: a reader who built nothing works cards the meter calls read by hand, from their text and rulings;
  its share of wrong ones is the meter's own error.
- **BREAK**: a change a reviewer makes on purpose; one that no test catches is a test owed.

## Guards (ADR-0075)

- **GUARD**: a program that refuses a wrong step and says what is missing ([`guards.md`](guards.md),
  ADR-0075). Not a "check" (which reports) and not the MERGE GATE (which proves a commit).
- **HOOK**: a place where Claude Code or git runs a guard by itself. Never a word for the guard.
- **GUIDE**: a skill of this repo (`.claude/skills/`): know-how given to an agent when it starts;
  nothing depends on its having been read.
- **METHOD NOTE**: the half page a new parser file or hand-made table brings
  ([`methods/`](methods/README.md)).
- **METHOD CHECKER**: the agent that rules on method notes and may let one refused step through
  once; never the author, never the coordinator.
- **VERDICT**: a reviewer's or the method checker's closed word on ONE commit or note, in a file.
- **PASS**: one refused step let through once; written down, reported to the owner.
- **CANDIDATE BRANCH**: the temporary branch on GitHub a commit is checked on before `main` moves.
- **SHORT PATH**: a small change's way (builder, one independent review, no planner); a program
  decides what is small.
