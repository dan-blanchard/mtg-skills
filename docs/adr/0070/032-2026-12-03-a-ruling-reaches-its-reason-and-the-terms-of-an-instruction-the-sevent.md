## Amendment, 2026-12-03: a ruling reaches its reason, and the terms of an instruction (the seventh grilling)

The owner asked to be questioned on everything that had been reported as reading wrongly and
kept because a decision already covered it. Fourteen such items were listed; the facts are in
`~/mtg/tuner-work/cause-graph/drafts/grill-facts-2026-12-02.md` and `grill-facts-2026-12-03.md`.
His rulings, each with its reason. NOTHING in this amendment is built yet except where it says
so; the order of work is at the end.

**How rulings and tests are applied from now on.**

- *A ruling reaches every case that shares its reason.* Each ruling is recorded with one
  sentence saying why, applied to every card that reason covers, and the cards that moved are
  listed afterwards; anything that crosses a row line or changes a swap is still flagged.
  Reason: three rulings of 2026-12-02 had each been built on one sentence shape and left its
  twin (an optional creature sacrifice on a trigger but not on a loyalty ability; "if you
  don't" but not "otherwise"; "you may" no condition, yet an optional trigger a count-once
  reason).
- *On a near-tie, the general formula's reading holds.* When a test compares two readings
  that both exist and adds no input, the reading the one formula gives is the default; a
  special reading has to earn its place at the owner's bar (about 1.5 times, 20 cards, both
  halves of the sets), even when it is what the code does today. Reason: the rule fixed
  before E42 kept "one certain use" for a one-shot ability on a near-tie, though the
  use-rate table is what the formula gives an activated ability.
- *The terms of an instruction are normalized once.* The owner asked why readings key on a
  sentence's wording at all. They key on phase's shapes, which mirror the sentence: a cost
  before the colon; "you may … If you do" as an optional effect and a condition on its
  outcome; "When you do" as a reflexive trigger; "unless" as a wrapper mark; "if you don't" as
  a negated condition; "otherwise" as an else branch. About twenty shared reads and about
  eighty sites in the four link modules each work out part of it. Ruling: ONE record per
  instruction in our own meaning layer over the parse, its **terms** (who decides; what it
  takes: nothing, a cost and the thing given up, a condition and what it asks about; which of
  several exclusive outcomes and what sets its chance), read first by the per-card numbers
  only; the signal lanes move later, as their own step with a scoring run. Step 1 is a pure
  refactor that reproduces today's numbers exactly on every Commander-legal card; step 2
  applies the rulings as changes to one table from the terms' kinds to values. The remaining
  read slices on conditions, choices and outcomes fold into it. The vocabulary is in
  `mtg-utils/GLOSSARY.md`, "Derived links and per-card numbers".

**What the table will say (rulings on values).**

- *A cost is priced by supply where the board measures it, and is a condition where it does
  not*, wherever the card writes it and whether the ability is one-shot or repeating. Measured
  supplies (the count-once whitelist's, `deaths.SUPPLIES`): mana (the use-rate table), plain
  creatures, lands, spare cards to discard, life above the winners' lower quartile, untapped
  creatures to tap, cards in the graveyard. Everything else (an artifact, energy, a sacrifice
  naming a type or quality, counters the read cannot count, tapping other kinds of permanent,
  an exile from a hand) reads the one condition value. (The question put to the owner listed a
  discard and life among the unpriced; that was the coordinator's error, corrected by the
  census of `drafts/design-proviso-record.md` §1.2: the ruling's principle is unchanged, the
  measured list is longer.) The record's design was checked before anything was built
  (`drafts/design-check-terms.md`: build with changes; twelve adopted, the design's §8), and
  step 1 is cut into slices: the record and its census with no reader, then card draw, mana
  and removal reading it one at a time, token makers left to step 2. Reason: the rules call an optional payment made as an effect
  resolves a cost (CR 118.12), so it is the same cost in another sentence; and a cost nobody
  prices was being read as free (1,366 cards carry one, 1,092 as an activation cost and 276
  as an additional cost to cast, by the design check's recount; about 620 links held to one
  full use: Aetherflux Conduit's fifty energy) while a mere condition took 0.70. Springbloom Druid's "you may sacrifice a
  land. If you do" reads by the supply of lands again (about 3.4 mana on limited, from 2.37).
- *A vote reads its smaller outcome in every number when there is more than one opponent; on a
  two-player board it reads the outcome the controller can force with their own vote and the
  card's stated tie rule*, and the smaller outcome where the card states none. Reason: the
  card-draw number took the smaller outcome and the removal, mana and token numbers counted
  every outcome in full (Magister of Worth 6.8 removals on Commander); and the rules define no
  tie (CR 701.38), so a card's own tie rule is what decides between two players (Plea for
  Power: 0 to about 2.1 cards there).
- *"You pick the player" stays your gain, less what the same card takes from that player.*
  Reason: you can pick yourself, so the gain is real; what was wrong is that Curse of
  Obsession's end-step discard of that player's hand was not subtracted.
- *One-shot abilities wait for a measurement.* The use-rate table's rows for abilities costing
  four or more are re-measured first, then E42's comparison is run again; until then a
  spend-the-card ability keeps one certain use. Reason: the table reading is the general one
  and was closer overall, but it is suspected of reading costly abilities low, which is
  exactly where the two readings disagree most.
- *Conditions are measured by what they ask.* One measurement splitting conditions into kinds
  (an added cost such as kicker, a count or type, an action this turn or this resolution, the
  target or a revealed card, and a condition on a repeating trigger per turn out), with token
  makers added to reach 20 cards a kind; a kind earns its own value only at the owner's bar,
  and reads 0.70 otherwise. Reason: four places lean away from 0.70 and only one had the cards
  to test.

**Row targets.**

- *The removal floor is re-derived once the reads settle*: the limited curve re-read at its
  knee on the corrected number, what the printed precons hold, and the row's line (half a
  plain kill spell in Commander, a fifth on two-player boards) re-read with it; the ten
  removal cards the count-once ceiling took out of the row are its test cards, and they leave
  the row meanwhile. Reason: the floor of 5 was set when the 55 printed precons held a median
  of 5.6 expected removals a game with 22 under it; on today's number they hold 4.2 with 42
  under it (3.7 and 47 with the upgrade guides' swaps applied), so the floor had become much
  stricter with no change in evidence.
- *A stopgap until then*: Commander's floor sits where it sat among the printed precons, the
  level 22 of the 55 fall under on today's number: 3.76 (the next amendment). Scoring run
  N90 against N89: swaps made for the interaction floor 42 to 22 over the 55 tunes;
  plan-consistent adds 494 / 391 / 153 to 505 / 411 / 162 and guide adds 109 / 105 / 49 to
  114 / 113 / 51 on the 25, the held-out twenty and the fresh ten (reported, never a gate).
  The two-player floor of 2 waits for the re-derivation. Left: the row shows a deck's
  removals rounded down to a tenth, so one deck of 110 (Blood Rites, 3.760028) displays
  "3.7 removals a game, floor 3.76 ok" (`drafts/review-floor-stopgap.md`).
- *Commander's carried rates stay carried, and say so.* Of the Commander board's 91 inputs 22
  are measured on engine games, 48 carried from limited, 13 stated. The removal row is
  sensitive to two of the carried ones (when a card is cast: a quarter either way moves the
  precons' median by about 0.22; what a timed sweep takes: about 0.6) and hardly at all to
  attack rates, combat shares or use rates. One check of those two against Playgroup's
  published figures is planned after the measurements above; the rest are no longer raised as
  defects.

**Order.** The terms record (scouted, then the pure refactor, then the table); the remaining
reads outside it (one summoning-sickness read for all three numbers, who gains the cards and
the card-draw shapes, costs that reduce themselves and keyword copies); then the three
measurements (costly ability rates and E42 again; conditions by what they ask; the removal
floor and line); then the card-draw row.

**Left as decided, and no longer raised:** kicker at 0.70 until its kind is measured;
conditional timed kills about 5% low; a typed dig read as a certain hit until the deck's hit
rate is read (queued); exact order on the pages until every number is read by the tuner.

### The record, slice 1 (2026-12-03): built, read by nothing

**What exists.** `mtg-utils/src/mtg_utils/_analysis/links/terms.py`: `terms(tree)` returns, once
per parsed tree (an in-memory `_xw_terms` memo, never persisted), one frozen `Terms` record per
instruction (an effect node, a cost leaf, a static definition, the ability root, the card's own
cast, a keyword whose links have no node), keyed by POSITION (`TermsKey`: the face, the unit's
origin and index, the field path from the unit's node; a cost `("costs", i, j)`), never by
`id()`. The fields are the design's after its check (`drafts/design-proviso-record.md` §8):
`decides`, `gives_up` (keys into `TreeTerms.payments`, each `Payment` held once with its
`what`, `when`, `surface`, `count` and the count-once whitelist's own `supply` standing and
`pool`), `conditions` (what each asks, whose, where the text puts it, settled always / never /
open), `after` (what an "if you do" waits on: a
free option, a payment, an action, a mandatory instruction, another player's option), `outcome`
(with `held`, `own`, `voters`, `tie_rule`), `choice` and `unplaced`. It differs from the design in
three places, each because one record has to say more than one thing: `decides`, `outcome` and
`choice` are tuples (Rhystic Study's "you may" and its opponent's "unless" on one instruction);
`After` tells a payment by a "pay" instruction from an action that gives something up;
`Payment.pool` names the supply. It is built over every root the link modules walk (the units, granted
definitions and triggers, tokens' and `GenericEffect`'s statics, emblems, delayed bodies, the
arms the shared walk prunes, kept as `unplaced`, and `decline` / `on_decline`); a nested ability
carries the conditions of what grants it (`placed: granting`). It calls the shared reads and
changes none of their answers; it reads no oracle text and states no number.

**Nothing reads it.** No lane, `card_classify`, `theme_presets`, `roles`, tuner or link module
imports it, directly or through another module (`test_nothing_reads_the_record`, the parsed
import closures); it sits in none of the tree store's, the signals index's or the card-reads
sidecar's code keys.

**The gates and tests** (`tests/mtg-utils/test_links_terms.py`): roster gates over the mirror
schema (every condition, quantity, cost leaf, wrapper / trigger / replacement field, player
reference and outcome container has a place or a stated reason it has none; a payment's
standing is the whitelist's reading of the same leaf); every raw gating feature of the scout's
census, regenerated at this base (1,006, `tests/fixtures/terms_raw_features.json`), has a place;
every link and wait the four families make on the testkit's cards has a record at its key;
65 golden records on 61 real cards, each the whole record of one instruction worked from its oracle
text; two loads of a card give equal keys and records.

**The departure census** (`~/mtg/tuner-work/cause-graph/impact/terms-1/census.py`,
`derive.py`, `flags.py`): every link of every Commander-legal card in the four families,
26,920, each found its record (no loose link). Each condition, option, decider, cost and outcome
fact was derived from the record by the design's §4.3 rules and compared with the link's own;
every one of the 1,526 differences sat under a named legacy flag, none under no flag (the
counts as built: `impact/terms-1/census-5f0e5a1b/census.txt`; after the fix round below, the
census's own section).

### The record, slice 1, fix round 1 (2026-12-03): right by the text

An independent review (`~/mtg/tuner-work/cause-graph/drafts/review-terms-1.md`) read 55 cards'
records against their oracle text and found the record wrong in a few systematic places the
census could not see, because each sat in a field the census did not compare or behind
`Condition.read_by`. Agreement with today's link facts is not the record being right: the record
is checked against the text (golden records, the review's card list), the census against the
record. After the fix round:

- **By the text.** A plus or zero loyalty ability gives up nothing, a minus one its count (CR
  606.4: Thomil, the Destroyer). One "you may" is recorded once: the trigger's own "may" (CR
  603.5) stays on the trigger's record and the clause that writes it, and an "if you do", "if you
  don't" or "when you do" arm carries no copy (its `After` points at the option; Magmasaur's
  decline arm no longer carries the option taken). The arm another player takes in an "unless"
  has its decider (CR 118.12a: Blazing Salvo's 5 damage). A tap of N creatures has its count
  (Heritage Druid). An effect's "up to" is its actor's option (Faerie Mechanist's "you may
  reveal"). A trigger's EVENT written as a condition is no condition (CR 603.4: battalion's
  `MinCoAttackers`, Boros Strike-Captain; `ExceptFirstDrawInDrawStep`; an `EventTime` "while" or
  "during", an event count, a state trigger's state, CR 603.8), but a STATE written on a trigger
  is one: phase writes a station tier in the same `EventTime` ("As long as this permanent has N
  or more charge counters on it, it has [abilities]", CR 722.2a), and the record keeps it, as the
  condition of what grants the trigger (fix round 2). Who ACTS is what the shared player reads
  name (`reads.instruction_player`, `lanes._shared.sacrifice_actor`); the record's decider is who
  is OFFERED the option (fix round 2): the offer phase writes (`reads.effect_offered_to`, a
  named player, the clause's own actor, a payment's payer), the player who sacrifices only where
  the text names that player back, else the controller ("you may look at the top card of target
  opponent's library" is yours: Precognition). Peace in Our Time's "that player may draw" is
  each player's, you on your turn; a player tag the shared read leaves with no side is
  `either_player` (`terms.UNSIDED_PLAYERS`).
- **`read_by` is gone.** A condition is in the record only where it reaches the instruction by
  the text: its own clause's; another clause's where the as-written read reaches it (Admiral's
  Order's counter, Baleful Mastery's exile, Burnout's draw and Ancient Animus's fight carry none).
  The two places the record departs from a shared read are one method each, with their cards
  and a census flag: `_departs` (who: an "unless" payer the player read names as you, a
  sacrifice the edict read keeps as yours; L46) and `_reaches` (a first clause's condition
  carried to the rest of its own sentence: A Killer Among Us; L47).
- **Keyword payments** take their standing from the count-once whitelist: a keyword's record
  gives up the cost leaves phase writes for it (Encore, Casualty, Bargain: one payment with the
  leaf); a keyword with no leaf (exploit, devour, emerge, blitz, offering, champion, gift, exert)
  has its own payment, "unread" since fix round 2 (the record cannot say: phase writes no cost
  for it; not "unmeasured", since a creature and mana are supplies the board measures), with
  what it gives up by its defining rule quoted in `terms.UNREAD_KEYWORD_PAYMENTS` for the table
  step to price.
- **The numbers' own conditions** (the design check's change 9) are listed beside the record as
  data, `terms.NUMBERS_OWN_CONDITIONS` (site, link fact, what it asks): `x-targets`, a delayed
  amount's later event, `declined`, a held-back use's condition word, another player stopping
  a draw, the other arm, a dig's found keep, the smaller outcome, a second copy.
- **"You pick the player" is no term.** The player a gain or a loss goes to is a link fact (who
  receives); the ruling's subtraction of what the card takes from that player is the card-draw
  links' to make (`DrawLink.compensates`, `target_side`). It is outside the record by design.
- **Shared reads, no cycle.** The builder calls the shared reads, made public where it needed a
  private one (the old names kept: `reads.present`, `gating_reads`, `choice_before`,
  `owner_index`, `instead_kind`, `DONE_CONDITIONS` and others; `core.watches_your_casts`;
  `sacrifice_actor`, since slice 2 in `reads`), and imports no link module it will be read by: the count-once
  whitelist's cost reads and supplies moved unchanged from `links.deaths` to `links.supplies`,
  which both import (`deaths` keeps every old name). No link fact, number or lane moves (the
  whole-pool identity).

**The census after the fix round** (`~/mtg/tuner-work/cause-graph/impact/terms-1/`, run on the
branch; output `impact/terms-1-fix1/census-<commit>/census.txt`, the before/after table
`impact/terms-1-fix1/census-compare.txt`). Every open condition the record holds is compared
(no `read_by` filter); new facts compared: `loyalty_given` and the count-once `cost_words`. The
catch-all flags were tightened to one site and the exact shape each (L1, L6, L15, L16, L19, L25,
L35). 1,898 differences on 26,920 links, every one under a named flag, none unflagged, no loose
link. New flags: L45 card draw's trigger-level "you may" on every instruction (243), L48 a
trigger's event read as an intervening "if" (97), L50 a -X loyalty read as -1 (15), L51 cost
words read for the card's own activated abilities only (15), L52 a made token's mana link with
its maker's words (1); L46, L47 and L49 file none. What the census compares, and each reading it
states as outside the record with the reason and the module that owns it (the removal number's
`x`, `spares` / `keeps`, `random_target`, `attacked`; card draw's `chooser`, `discards`,
`costs`, `delivered_share`; mana's `lands_lost`, `restricted`, `delay`, `chosen`; a condition's
`asks`; a vote's voters and tie; card-level and keyword payments; the use-fact `unpriced`
words), is in the census's `README.md`.

**Open, both facts recorded and the cards listed:** whether a carried "you may" reaches a
"then shuffle" tail; whether a class level, level counters, a counter threshold and "solved"
are restrictions or a payment made before (L31's 9 cards); whether the "otherwise" of an "if you
do" on an own option is an own condition, as the shared read takes it, where its "if you don't"
twin is not (L36: Fraying Line).

### The record, slice 1, fix round 2 (2026-12-03): four record fixes

The fix round's verification (`drafts/review-terms-1.md`, "Follow-up: the fix round") found
three of its changes wrong by the text, and one standing wrong. After fix round 2:

- **A station tier stays a condition** (CR 722.2a): `terms.TRIGGER_EVENT_CONDITIONS` is a table
  by tag of the event qualifiers, each with why and a card; a station tier, the same
  `EventTime(HasCounters)` as Bristlebane Battler's "while" and Darksteel Reactor's state
  trigger, is told by the card's station keyword (CR 702.184a) and the charge counter its rule
  counts (`terms._station_tier`), and kept as a `granting` condition: 16 triggers on 15 cards
  (H.M.S. Bounty, D-7 Battle Cruiser).
- **Who decides is who is offered the option** (above): 3 deciders change, all to you
  (Precognition, Predatory Nightstalker, Xanathar, Guild Kingpin).
- **An arm follows its decider.** An optional trigger's "may" is whoever's the "may" phase also
  writes on its first clause (6 trigger records: Horn of Plenty, Jace, Multiverse Architect).
  Once every record is built, each `After` says whose option it waits on as that option's
  record does (`terms.option_deciders`, `terms.AFTER_DECIDER`): 21 arms now wait on another
  player's option (Chain Lightning, Horn of Plenty, Charismatic Conqueror; Peace in Our Time's
  is among them though its option is each player's, yours on your own turn: the arm's value
  is two-valued where the decider's is not, a gap listed for the next slice),
  5 on one of yours (Slicer, Hired Muscle; Superior Spider-Man). The "if you do" reads walk the
  chain the arm is in: 25 of the 26 arms that pointed at no instruction now point at theirs (a
  delayed trigger's "pay … If you don't": Pact of Negation); Lukka, Wayward Bonder's "otherwise"
  arm says why in `unplaced` (`terms.UNPLACED_AFTER`). A test over every testkit card holds that
  no record contradicts its own option.
- **A keyword payment with no cost leaf is "unread"** (above): exploit 23, devour 23, emerge 15,
  blitz 18, exert 28, gift 25, champion 12, offering 6, a handed-out casualty 3.

Nothing moves (the whole-pool identity) and nothing imports the record. The census
(`impact/terms-1-fix2/census-compare.txt`): 1,895 differences on 26,920 links (1,898 before),
none loose; 5 under no flag, each a link read the corrected record now shows: card draw reads an
"if the player does" after another player's payment as an own condition (`reads.condition_owned`
through `reads.choice_before`, which reads the offer by `player_scope` and `optional_for` only:
Curse of Chaos, Gix, Yawgmoth Praetor, Unifying Theory), and none after a mode's own option (the
same read walks the chain from the ability's `execute` only: Lord Skitter's Butcher, twice).

### The record, slice 2, part 1 (2026-12-03): an arm carries its option's decider

The third verification's first item. An `After` now says who decides the option it waits on
(`After.decider`, `Decider.who`'s vocabulary), not "yours" or "another player's":
`waits_on` says only what the instruction is (an option, a payment, an action, a mandatory
instruction, an option under a condition of its own; "another_option" is gone), and an option
not yours alone names nothing of yours given up. On the Commander-legal pool (1,877 arms;
`~/mtg/tuner-work/cause-graph/impact/terms-2/afters-part1.txt`): 1,401 wait on an option of
yours, 45 on another player's, and 47 whose decider may be you or another now say so: 21 each
player's on their own turn (Curse of Chaos, Gix, Yawgmoth Praetor, Unifying Theory, Peace in Our
Time, Horn of Plenty, Pillar Tombs of Aku), 13 any player's (Argothian Wurm, Browbeat), 7 a
chosen player's (Apathy, Dance of the Dead), 6 the controller of what the ability names (Chain
Lightning). Golden records pin Curse of Chaos, Gix, Unifying Theory and Peace in Our Time. The
departure census (`impact/terms-2/census-part1/`, the same comparison as fix round 2 with the
derivation reading the decider: an option is the controller's own only where its decider is
you) files the five differences fix round 2 left under no flag: L53, card draw reads an "if you
do" on an option that may be yours as your own (Curse of Chaos, Gix, Unifying Theory); L54, card
draw's read never reaches a mode's clause chain (Lord Skitter's Butcher, twice). 1,895
differences, none under no flag. Who sacrifices (CR 701.21a, `sacrifice_actor` and the
`TARGETED_PLAYERS` it returns) moved from `lanes._shared` to `_card_ir/crosswalk/reads.py`,
re-exported from the lanes module, so the record imports no lane module.

### The record, slice 2 (2026-12-03): card draw reads the record

The card-draw links are the first family to read the record, as a pure refactor: every field
of every link and wait of the four families, and every per-card number, is byte-identical on
the Commander-legal pool (proofs in `~/mtg/tuner-work/cause-graph/impact/terms-2/`).

**What is derived.** `draws` reads each link's facts off the record at the key of the
instruction it is built from (`terms.site`; a keyword's own link, cascade's cast, at its
keyword's record, `terms.keyword_site`), by the design's §4.3 views at the end of `terms.py`.
The views are literal and family-neutral (fix round 1, below): each is the §4.3 rule as
written, holds no card-draw rule, and is what the mana and removal slices will read as it is.
`conditional` (an open condition the counted cast does not settle, wherever the text places
it, an "otherwise" arm's flipped "if" and an activation restriction included; or an "if you
do" / "if you don't" / "when you do", or its "otherwise", that is no free decline of the
controller's own option and no creature priced on a repeating trigger), `own_condition`
(every such condition the controller's, an "if you do" on an option whose decider is the
controller), `cast_elsewhere` (a condition settled never), `optional` (a "you may" of the
controller's taken for it, wherever the record writes it, not carried, no creature priced
for it), `opponent_decides` (a decider not the controller, or an "if you do" on an option not
the controller's alone), the resolving part of `sacrifices` (`terms.creatures_given`; an
activation cost's stay the use facts', `deaths.unit_use_facts`, the removal slice's) and each
instruction's `branch` (the record's outcomes, `terms.outcomes`, an "if you win" among them,
read through `legacy.draw_outcomes`; a group numbered where the walk first meets it; a search
whose card a later put decides keeps that put's branch, `_deciding_put_branch`, as before).
Deleted from `draws`: `_opponent_pays` (now L20's predicate), `_gated`, `_base`'s condition /
option / paid block and its six shared-read calls (`effect_conditional`, `effect_gated`,
`effect_condition_owned`, `effect_cast_elsewhere`, `creatures_paid_for`,
`restricting_conditions`), `_whose`'s decider (it now gives only whose), the gift's and
hideaway's forced `conditional`, and `_steps`' own arms walk (`open_arms` and the `Branch`
built from `exclusive_arms`, which `_steps` still asks only whether an "else" continues an
"instead"). `chooser` stays computed as before: the record holds a pile's chooser only for
`SeparateIntoPiles`, and no term for who splits a search's or a reveal's cards (the census's
"outside the record"). A card-draw link with no record at its key raises (`LookupError`): it
is a root the record's builder does not walk (the design check's change 8), and a default
would be a fact read from nothing. No card hits it on the whole pool (0 of 35,454 cards, 8,075
card-draw links, `impact/terms-2-fix1/loose.py`), and nothing outside `_analysis/links/`
builds card-draw links yet, so it can stop a tool or a test, not a tune.

**The legacy table** (`_analysis/links/legacy.py`, `DRAW`, applied in one place:
`legacy.draw_facts`, and `legacy.draw_outcomes` for `branch`): 29 rows, each a flag of the
departure census (a letter added where one census flag holds several shapes; L5 and L9b are
the design's L5 exclusive outcomes and L9 activation-restriction gate), the facts it turns,
its predicate as code naming one shape, a reason, the cards it changes (removing the row alone
changes a link of theirs, measured by `impact/terms-2-fix1/shadow.py`) and `blocked_by`: what
must be fixed before the row can be deleted without a wrong answer by the card's text, empty
where it can simply be deleted once ruled on. A row rewrites what the derivation reads
(`reads`), sets a value after it (`sets`) or adds a count-once word (`words`):

| flag | facts | predicate | cards | blocked by |
|---|---|---|---|---|
| L5 | conditional, own, cast_elsewhere | an "otherwise" arm (its flipped "if", the "if you do" it is the rest of): weighed as a branch | 17 | |
| L9 | conditional, own, branch | a flip with no share, an "if you win" (its "won" outcome dropped) | 1 | |
| L12 | conditional, own | a label chosen as the permanent entered | 7 | |
| L12b | conditional, own | a Ring-bearer chosen, filed as a mode chosen as it entered | 3 | no condition in the record (Galadriel, Gandalf) |
| L27 | conditional, own | a condition of what grants the ability (`granting`) | 15 | |
| L28 | conditional | an `unplaced` condition (unparsed, a guessed outcome) | 1 | The Toymaker's Trap's guess unplaced |
| L31 | conditional, own | an activation restriction on the card's own state | 5 | |
| L9b | own | an "Activate only if" condition of the controller's | 1 | |
| L33 | conditional | the recovery stage's "a condition" mark | 5 | |
| L34 | conditional, own | a condition settled never | 5 | |
| L48 | conditional, own | the trigger's event written as its condition | 39 | |
| L53 | own | an "if you do" on an option of each / a chosen / any player | 3 | |
| L25 | opponent_decides, optional | another player's "may" on the clause itself or a named player's | 39 | |
| L25b | opponent_decides | a "may" carried from an earlier clause, its decider not the controller alone | 9 | each player's decider not resolved against the link's own player (Snort, Wheel of Potential) |
| L49 | opponent_decides | another player's "up to" | 1 | |
| L43 | opponent_decides | an "if you do" on another player's option | 13 | |
| L10 | optional | an "up to" of the controller's | 178 | |
| L10b | optional | cascade's "You may cast" (the keyword's record) | 37 | |
| L10c | optional | exploit's or exert's "may" on the instructions its trigger buys | 8 | |
| L10d | optional | a replacement's "you may … instead" (dredge, Abundance) | 17 | |
| L45 | optional | the controller's own trigger "you may" | 237 | |
| L45b | optional | another player's trigger "may" | 1 | Horn of Plenty's delayed body |
| L19 | conditional | a gift's delivery | 11 | no "if its gift cost was paid" |
| L19b | conditional | a hideaway's link | 16 | keyed at the trigger's conceal (the play's condition and "You may play" option unread) |
| L41 | own | a static's play permission (holds on 67 cards, changes 1) | 1 | |
| L54 | own | an "if you do" whose option sits in a mode with it, not found from the root | 1 | |
| L20 | opponent_decides | another player's payment anywhere in the unit | 7 | Horn of Plenty's delayed body |
| L20b | opponent_decides | `instruction_player`'s decider on a draw | 4 | |
| L2 | unpriced | R6 on an optional rated repeating trigger | 210 | |

With the table emptied, the facts are the literal views' alone: 1,055 field differences from
main on the pool's 7,615 card-draw links (771 cards), every one named by a row. The departure
census's `derive.py` holds the rules the views held before fix round 1, so the
census's card-draw differences (768: conditional 105, own_condition 29, decided 64, optional
283, option_held 210) are 287 fewer: optional 251 (L10 to L10d), conditional 18, own 2 and
count-once words 14 (L5), own 1 (L9b), branch 1 (L9). The census's other card-draw rows are
outside this slice (L35 branch 4: the search's put, unchanged; L22 / L23 sacrifices 15 and
L51 cost words 1: the activation cost's use facts, `deaths`). `draws.py` is 30 lines shorter
(3,061 to 3,031); `legacy.py` (844 lines with the table) is new.

**What reads the record now.** `draws` and `legacy` import `terms`, nothing else. By the import
graph, removal (`deaths`, `impact`), mana (`mana`, `mana_impact`) and `bodies` reach `terms`
only through `draws` (`labels`' card-draw views, reached by way of `card_reads` and
`theme_presets`, and the numbers' type hints of `DrawLink`), never by importing it (a test).
`terms` and `legacy` sit in the signals index's code key and in the card-reads write-back
sidecar's (`card_reads._READERS`, walked by `write_back.content_key`), so both invalidate by
themselves, and in none of the tree store's. No lane's value moved (production
`extract_signals`, `card_classify` and the tuner reads on the whole pool).

**Fix round 1** (2026-12-03; the independent review `drafts/review-terms-2.md`). Three card-draw
readings sat inside the views: `optional` counted a "you may" only where written on the
instruction, the trigger or a named player (now L10 to L10d), `outcomes` dropped the "won"
outcome (now L9's, through `draw_outcomes`), and `own_condition` read an activation restriction
as never the controller's own (now L9b); `open_conditions`, `after_is_condition` and
`cast_elsewhere` left out an "otherwise" arm (now L5). Rows wider than their reason were split
(L12 / L12b, L25 / L25b / L49, L45 / L45b, L20 / L20b, L19 / L19b) and every row says what
blocks its deletion; the gaps are in the backlog with the review's record errors (Trynn,
Champion of Freedom; Gollum, Scheming Guide; Call of the Ring), none fixed here. The moved
`sacrifice_actor` code cites annihilator as CR 702.86a and the edict actors as CR 701.21a
alone. No link fact, number or lane value moved.

**Fix round 2** (2026-12-03; the verification `drafts/verify-terms-2-fix1.md`). A row can be
deleted alone as a visible change only where no other row hangs on it. A pair scan over every
two rows (`impact/terms-2-fix2/pairscan.py`: each row deleted alone, and where that gives a
fact that is neither card draw's reading nor the record's, every other row deleted with it; a
count-once word of `unpriced` is a fact apart, each added by its own reader) finds six rows
that cannot be: L20b undoes L25 on all four of its cards (Tell Me What You See, Palantír of
Orthanc, Combustible Gearhulk, Bane, Lord of Darkness), L20 undoes L43 on two (Gix, Yawgmoth
Praetor; Unifying Theory), L48 undoes L27 on four Station cards (Starship Enterprise), L45
undoes L10 (Trail of Crumbs) and L10c (Battlefield Scavenger), and L10 (15 cards) and L10c
(3) turn the `optional` L2 reads, so either deleted alone gives L2's count-once word to
triggers neither reading words (Weatherlight, Watchful Naga). Each names those rows in
`delete_with`; deleted with them, closed (`legacy.deleted_with`: L45 takes L10, L10c and L2),
no row gives such a fact on any Commander-legal card, and a test states it on a witness card
of each pair. Every row's count is unchanged. L25b names its gap (a seventh `blocked_by`):
the record's decider of Snort's "Each player may discard their hand and draw five cards" and
Wheel of Potential's "Each player may exile their hand and draw …" is `each_player` (Oath of
Scholars' `either_player`), never resolved against the link's own player, so with L25b deleted
the views give the controller's own draw `opponent_decides` True and `optional` False. L19b's
gap also loses Mosswort Bridge's "You may play the exiled card" option. The table is not
the only place card draw departs from the record: the two departures this section names as
outside the slice stay outside the table, and the legacy docstring and CLAUDE.md now say so
with their counts on the Commander-legal pool, measured by patching each away
(`impact/terms-2-fix2/outside.py`): the search's `branch` from its deciding put
(`_deciding_put_branch`, L35) on 2 links and 1 card's link count (Distant Memories, Loyal
Inventor, Scholar of New Horizons), and the activation cost's `sacrifices` from the use facts
(`deaths.unit_use_facts`) on 65 links of 63 cards.

### The record, slice 3 (2026-12-03): mana reads the record

The mana links are the second family to read the record, as a pure refactor: every field of
every link and wait of the four families, and every per-card number, is byte-identical on the
Commander-legal pool (proofs in `~/mtg/tuner-work/cause-graph/impact/terms-3/`).

**What is derived.** `mana` reads each link's `conditional`, `own_condition`,
`cast_elsewhere`, `optional`, `opponent_pays` (`terms.decided`: another player decides it) and
the resolving part of `sacrifices` (`terms.creatures_given`) off the record at the key of the
instruction it is built from (`terms.site`; firebending's own link at its keyword's record,
`terms.keyword_site`), through the same literal, family-neutral views card draw reads; no view
was added and the record is unchanged (its dump byte-identical to main's). Each link is built
with where it is read (`mana._Built`: the instruction, the root the old reading started from,
the activated ability whose restriction it read on a `Mana` effect, whether a conditional grant
hands it out) and its facts come from `legacy.mana_facts` on a `legacy.ManaRead`, which also
carries the unit's chain walk (`mana._chain_gate` and the wrappers it reads,
`mana._chain_to_mana`) for the rows that stand for it. A mana link with no record at its key
raises, as a card-draw link does: none on the whole pool, and nothing outside
`_analysis/links/` builds mana links yet.

**The table** (`legacy.MANA`, 29 rows, the `Departure` shape of `legacy.DRAW`; a row may now
set one value per fact or a value it computes from the read). Flags are the census's where it
filed the shape for mana, its card-draw flag where mana departs the same way (L10, L45), the
design's L5 for a flip, and new numbers where the census compared no such fact (it never
compared mana's `optional`):

| flag | facts | predicate | cards | blocked by |
|---|---|---|---|---|
| L5 | conditional, own | a coin flip's arm or an "if you win": a condition of chance | 1 | `ManaLink` holds no outcome fact: the flip's Treasure would be certain (The Gold Saucer); the same gap leaves a die roll's row certain with the table or without it, no row standing for it (Journey to the Lost City's "1—9 \| You may put a land card from among those cards onto the battlefield.") |
| L12 | conditional, own | a label chosen as the permanent entered | 1 | |
| L48 | conditional, own | a trigger's event written as a condition ("while you're the monarch") | 1 | |
| L27 | conditional, own | a condition of what grants the ability (`granting`) unread | 6 | |
| L39 | conditional, own | a granted trigger's own intervening "if" unread | 1 | |
| L31 | conditional, own | an activation restriction on the card's own state (station, level) | 4 | |
| L42 | conditional, own | an "Activate only if" read only on a `Mana` effect, not a token or land the ability makes | 3 | |
| L10 | optional | an "up to" of the controller's; on eight of its cards the text says "You may put" the land (Bounty of Skemfar, Eivor, Wolf-Kissed, Elvish Rejuvenator, Freestrider Lookout, Ignis Scientia, Kaslem's Stonetree, Shigeki, Jukai Visionary, Silverback Elder), where the record's optional is the right one by the text | 19 | the record's up_to where the text has none (Cavalier of Thorns, Hit It!: "Put a land card from among them onto the battlefield") |
| L45 | optional | the trigger's own "you may" read on every link it delivers | 20 | |
| L55 | optional | a "you may" in a mode or a die's row, off the trigger's clause chain | 2 | |
| L25 | opponent_pays | a "may" of a player who may be the controller (each, either, a target's controller) | 9 | the decider never resolved against the link's player (Kynaios and Tiro of Meletis, Oath of Lieges, Natural Balance); the row also turns Demolition Field, where its reason is not true: "That land's controller" of "target nonbasic land an opponent controls" is always an opponent, and the fault there is outside the record (below) |
| L44 | opponent_pays | an "unless" another player pays on the spell's first clause | 1 | |
| L19 | conditional | a gift's delivery, by its verb | 2 | no "if its gift cost was paid" at the delivery (card draw's L19) |
| L56 | conditional, own | a grant with a condition of its own: conditional, never own | 5 | |
| L7 | conditional | an "if you do" on the chain after an instruction no other player pays (`_chain_gate` "other"; both its cards "you may pay"), the link's own record waiting on nothing | 2 | the record does not carry it past "Then" (Canoptek Wraith, two readings) or to the tokens' ability (Vile Redeemer) |
| L7d | conditional | an "if you don't" on the chain after the controller's own free option (Vaan, Street Thief; Kellan, the Kid), which the record reads as none | 2 | |
| L7e | conditional | a condition the counted cast always meets (Apex of Power's "If this spell was cast from your hand") | 1 | |
| L7f | conditional | a target chosen by a count of what a player controls (`ControlsCount`; its one card counts lands): a target only some games hold | 1 | no condition for it in the record; with no legal target the trigger is removed (CR 603.3d), so the search would be certain (Oath of Lieges) |
| L7g | conditional | a condition on a clause after the link's own instruction (Recross the Paths's clash, after its land is put) | 1 | |
| L7b | conditional, own | another player's option on the chain (`_chain_gate` "opponent"): a condition, not the controller's | 5 | no condition on an amount others' choices count: Tempting Contract's Treasure would be unconditional; and neither the derived `conditional` nor the mana number reads another player's decision as a condition (`made()` takes the condition value only on `conditional`): Terrapact Intimidator's Landers ("target opponent may have you create two Lander tokens", the record holding the opponent's decision and no condition) would be counted as certain |
| L7h | opponent_pays | the same option: every link the unit delivers is that player's to decline (the predicate is L7b's, holding on 6 cards; it changes one, and on the rest sets what the record gives) | 1 | no decider for an amount others' choices count: Tempting Contract's Treasure would be no one else's decision |
| L4 | conditional | a reflexive "when you do" after an instruction that is no choice, read as holding whenever the ability resolves (`reads.reflexive_holds`; CR 603.12 says only that a reflexive trigger triggers on whether its event occurred earlier in the resolution) | 6 | |
| L7c | conditional, own | a counter threshold the card's own step trigger counts to: a delay | 1 | `delay`, outside the record, reads the same condition (Replicating Ring) |
| L21 | conditional | "Activate only during an opponent's turn": a timing | 1 | `lasts`, outside the record, reads the same restriction (Lavinia, Foil to Conspiracy) |
| L57 | optional | a "you may" on a link no trigger delivers itself (a spell's, an activated, loyalty, delayed or granted body's) | 33 | |
| L58 | optional | the controller's option on the trigger's clause chain, read on every link it delivers | 3 | |
| L58b | optional | another player's option on the chain read as the controller's (Smothering Tithe, Snowfall) | 2 | |
| L59 | optional | the option a creature is given up for on a repeating trigger | 3 | |
| L29 | sacrifices | a creature given up as any unit's option resolves, not only a repeating trigger's | 2 | |

With the table emptied, the facts are the literal views' alone: 170 field differences
(conditional 41, opponent_pays 11, optional 80, own_condition 1, sacrifices 2, count-once
words 35) on 126 of the pool's cards (3,668 mana links), each explained by a row whose
removal alone moves it, one of them by two (Oath of Lieges's count-once word "a condition":
L7f sets the condition it needs, L25 drops the `opponent_pays` that would withhold it), and each
row's removal alone moves exactly its stated cards (`impact/terms-3/shadow.py`; again after
fix round 1, `impact/terms-3-fix1/`). The pair scan (`impact/terms-3/pairscan.py`) finds two rows that
undo another: L45 undoes L10 on Rampant Frogantua and The Gitrog, Ravenous Ride, L56 undoes L27
on four cards (Alchemist's Talent, Joraga Treespeaker, Sorcerer Class, The World Tree); each
names it in `delete_with`, and deleted with it no row gives a fact neither reading has. After
fix round 1 split L7b, the scan (`impact/terms-3-fix1/proof/pairscan-*.json`) finds a third:
L7h deleted alone leaves L7b's condition on Tempting Contract's Treasure with no other player
deciding it, so `_link_words` adds "a condition", which neither reading has; L7h names L7b. No row
of one table turns a link of the other family, so no pair across `DRAW` and `MANA` does.

**What was deleted.** From `mana.py` (2,782 to 2,764 lines; 245 removed, 227 added, the most
of them docs): the condition, own-condition and cast-elsewhere reads at eight link
constructors, the gift's forced `conditional`, `_gated`, `_stated_condition` (the record's
"a condition" mark gives the same answer), `_creatures_given` (the record's payments, L29),
`_chooses` and `_controllers_option` (L58's predicate in `legacy`), `_opponent_pays` (the
record's decider gives the same answer), and `_unit_facts`' condition, opponent and option
overrides. The chain walk stays (`_chain_gate`, now over `_chain_to_mana`): `delay` reads
it. `lands_lost` reads the unit's clause chain (`mana._chain`) and `_waits_on` (whether the
next clause is an "if you do" on the instruction that takes the land), not the gate walk. The
derived facts read the walk only through rows: its verdict (`ManaRead.gate`) in L4 and L7 to
L7h, the wrappers it reads (`ManaRead.chain`) in L7, L7d, L7f, L7g, L55, L58 and L58b.

**What stays outside** (`impact/terms-3/outside.py`). An activation cost's
creatures in `sacrifices` (`deaths.creatures_sacrificed`, a use fact added to the record's
resolving ones, as card draw's: 24 links on 24 cards). The lands a use takes: `lands_lost` is
the owner of a land the record also holds as a payment (15 links on 15 cards: Springbloom
Druid's "you may sacrifice a land. If you do", Harrow's additional cost, Knight of the
Reliquary's activation cost); no derived mana fact reads a land payment as a cost (the "if you
do" on it is still a condition), the mana number subtracts `lands_lost` once, and a table step
that prices a land by supply reads one of the two, never both; an activation cost's land is
also in `spends`, the cap on uses, which is no second loss. The facts the record does not hold:
who receives (`whose` other than yours on 130 links, 31 of them a token's; `chosen` on 42),
how much (`amount` none on 279, `counts` on 40), what the mana pays for (`restricted`, 200),
how long it lasts (`lasts` past a step, 50), when it starts and stops (`delay` 1, `temporary`
4), what a use asks (`mana_in` on 575, `spends` on 87), and the count-once words of cost,
delivery and amount. Of the pool's 3,668 mana links, 511 are a token maker's.

**What the verification of fix round 1 found outside the table**
(`~/mtg/tuner-work/cause-graph/drafts/verify-terms-3-fix1.md`; older than the slice, moved by
none of it, each in the backlog). Two kinds of outside fact are no settled design. A use's mana
(`mana_in`), `spends` and the activation cost's creatures in `sacrifices` are costs the record
also holds as payments, the trap `lands_lost` is: the mana number reads the link's fact and
never the record's, so the four are settled together before a number reads the record's
payments (on 23 of the 24 creature links the counts agree; Springjack Pasture's "{T},
Sacrifice X Goats: Add X mana of any one color." is 3 on the link and has no count in the
record; `mana_in` and `spends` were not compared). And `whose` is wrong by the text on three
cards: Tempting Contract's "each opponent may create a Treasure token" reads yours; Rootweaver
Druid's search reads theirs, though "They each put one of those cards onto the battlefield
tapped under your control"; Demolition Field has one search link, "That land's controller may
search", marked yours though the land is "target nonbasic land an opponent controls", and no
link for "You may search your library for a basic land card, put it onto the battlefield, then
shuffle". L25's example there was that wrong `whose`; its blocker now names Natural Balance.
One question for the owner is recorded undecided in the backlog: whether the Hideouts'
mandatory "sacrifice it. When you do" is a condition when L4 is ruled on.

**What reads the record now.** `draws`, `mana` and `legacy` import `terms`; removal (`deaths`,
`impact`), the numbers and `bodies` reach it only through `draws` or `mana` (a test). The
signals index's and the card-reads sidecar's code keys (`card_reads._READERS` holds
`links.mana`) cover `terms` and `legacy`, so both invalidate by themselves; the tree store's
covers neither. No lane value moved.

### The record, slice 4 (2026-12-03): removal reads the record

The leave and death links are the third family to read the record, as a pure refactor: every
field of every link and wait of the four families, every per-card number on the three boards,
the four labels, the removal and wipe row answers, every commander need page that reads the
links and every lane value are byte-identical on the Commander-legal pool (proofs in
`~/mtg/tuner-work/cause-graph/impact/terms-4/`).

**What is derived.** Every builder of `deaths` reads its link's `conditional`,
`own_condition`, `cast_elsewhere`, `certain` (`terms.decided` turned over; on a route that is
not certain at all, damage, fight, shrink, loyalty and defense, `certain` is False whoever
decides, so the record's decider there turns no fact: 8 link builds on 5 cards), the resolving
part of `sacrifices` (`terms.creatures_given`) and `random_modes` (`legacy.random_modes`, the
record's `random` outcome) off the record at the key of the instruction it is built from: an
instruction or cost leaf (`_link`), a made object (`_made_link`), a planeswalker or battle
damaged (`_counter_damage_links`), the legend rule (`_legend_link`), a clause phase left
unparsed (`_recovered_link`, at its node), a static or handed-out toughness reduction (at the
static's definition), a keyword's own sacrifice (its keyword's record; a token's keyword at the
instruction that makes the token) and a Saga creature's own sacrifice (its rule's record,
`terms.rule_site`). The facts come from `legacy.death_facts` on a `legacy.DeathRead` (the
site, the builder, the unit, the root the old reading started from, the instruction, its role,
route and whether it names a creature; for a parked clause the recovery's reading and whether
an opponent picks). A leave link with no record at its key raises: none on the whole pool.

The count-once whitelist's cost reads, which the card-draw and mana links share
(`deaths.ability_blockers`, `unit_use_facts`), read the record of the card's own activated
ability (`deaths.use_record_facts`): the measured supplies a cost spends
(`terms.supplies_spent`: the removal and card-draw links' `spends`) and the cost leaves the
whitelist does not price, in its words and order (`terms.unmeasured_costs`,
`supplies.cost_word`), each departure a row of `legacy.USES` naming the families it turns. The
record and its payments are unchanged (the dump byte-identical to main's); the new views
(`creatures_paid`, `supplies_spent`, `unmeasured_costs`, `activation_payments`, `rule_site`,
`legacy.random_modes`) are literal, each tested on five cards whose value was written from the
text first.

**The table** (`legacy.DEATH`, 30 rows; `legacy.USES`, 2; `cards` counts every card the bulk holds
whose links the row changes, 35,454 cards, since the fix round below):

| flag | facts | shape | cards | blocked by | delete with |
|---|---|---|---|---|---|
| L5 | conditional, own | a coin flip's or clash's arm: a condition of chance | 19 | `DeathLink` holds no outcome fact (Boompile's destroy-all would be certain) | |
| L48 | conditional, own | a trigger's event written as a condition: an intervening "if" | 51 | | L27 |
| L12 | conditional, own | a label chosen as the permanent entered: an own condition | 5 | | |
| L3 | conditional, own | an activation restriction: no condition (the whitelist's word) | 70 | the whitelist's restriction word and `attacked` read it outside the record (Ancient Hellkite, Greater Gargadon) | |
| L27 | conditional, own | what grants the ability, its conditions unread | 19 | | |
| L4 | conditional, own | a reflexive "when you do" after an instruction that is no choice: holds | 25 | | |
| L8 | conditional, own | "If X is N or more" on the clause: the X paid (`x_needed`) | 4 | `x_needed` reads it outside the record (Martial Coup) | |
| L8b | conditional, own | `TargetMatchesFilter` on the clause: a narrowing | 15 | `narrowed` reads it outside the record (Hydroblast) | |
| L8c | conditional, own | an "instead" with no base form beside it (the unit's one instruction) | 1 | the record's "instead" a condition of the one instruction for both forms (Cut Propulsion) | |
| L8e | conditional, own | an "instead" beside its base form under another verb, read as one with none | 14 | | |
| L8d | conditional, own | how a spell was paid for, a rider of its first instruction | 1 | | |
| L13 | conditional, own | a condition that holds whenever the target is a creature | 1 | one condition for every permanent the link names (Mythos of Nethroi) | |
| L26 | conditional, own | a cost leaf read under its ability's first-clause conditions | 3 | | |
| L61 | conditional, own | a stated condition no node carries, unread on the planeswalker / battle damage | 6 | | |
| L62 | conditional, own, cast_elsewhere, decided | a handed-out ability's cost and planeswalker / battle damage: no terms | 10 | | |
| L15 | the four | the legend rule's link (CR 704.5j): no terms | 13 | | |
| L32 | the four | a static or handed-out toughness reduction: no condition | 13 | | |
| L16 | the four | a parked clause reads none of the record's terms but a stated condition | 7 | | |
| L16b | conditional | a parked clause after a flip typed with no outcome: a condition | 2 | no outcome in the record (Goblin Assassin's sacrifice would be certain) | |
| L16c | conditional | a parked "sacrifice it" of a card that is no creature | 2 | | |
| L16d | decided | a parked clause reaching what an opponent chose: theirs to decide | 1 | no decider in the record (Oracle en-Vec) | |
| L36 | own | the "otherwise" of an "if you do" on the controller's option: own | 2 | | |
| L28 | conditional | a condition the record cannot place (a guessed outcome) | 1 | no condition in the record (The Toymaker's Trap) | |
| L28b | conditional | the ability's own condition the record cannot place (`OnlyIfStatic`), kept on the ability's record only | 1 | not carried to its instructions (Outfitted Jouster) | |
| L25 | decided | another player's "may" on the clause: no other player's decision | 3 | | |
| L37 | decided | a pile another player splits: no other player's decision | 2 | | |
| L43 | decided | after another player's option declined: no one else decides | 2 | | |
| L17 | decided | "Its controller may exile it": that player decides | 2 | the record's "its controller may" is the controller's (Livio, Oathsworn Sentinel) | |
| L17b | decided | a sacrifice another player may decline at a penalty (`punisher_choice`): another's decision | 6 | the same, Star Athlete | L25 |
| L17c | decided | a sacrifice of your own permanent you may decline at a penalty, read as another's decision | 2 | | |
| L30 (USES) | cost words | the mana number's land of any land type: measured | 1 | | (mana) |
| L60 (USES) | cost words | a cost leaf phase could not parse: "unimplemented" | 13 | no payment in the record | (removal, card draw, mana) |

With `DEATH` emptied, the facts are the literal views' alone: on every card the bulk holds, 668
field differences (conditional 336, own_condition 38, certain 15, count-once words 279) on 291
cards (13,626 leave links), each explained by a row whose removal alone moves it, and each row's
removal alone moves exactly its stated cards (on the Commander-legal pool, as the slice first
measured with `shadow.py`, 614 on 270 cards of 12,765 leave links). With `USES` emptied, 14
cards' links move (removal 6, card draw 4, mana 5; Commander-legal, 7), each by a row naming
that family (the review's `scan.py --all --uses`, `impact/terms-4-fix1/`). The pair scan
(`pairscan.py`, and the same scan over the whole bulk) finds two rows that undo another: L48 undoes L27 on D-7 Battle
Cruiser and Dawnsire, Sunstar Dreadnought; L17b undoes L25 on five cards (Braids's Frightful
Return; Braids, Arisen Nightmare; Fandaniel, Telophoroi Ascian; Pillar Tombs of Aku; Rakdos,
Patron of Chaos). Across the tables, on the 2,578 trees with links of two or more families, no
row of `DEATH`, `DRAW` or `MANA` turns another family's link.

**What was deleted.** From `deaths.py` (5,864 to 5,812 (285 removed, 233 added, most of them docs) lines): `_conditional`,
`_carried_gate`, `_COST_RIDERS`, `_holds_for_a_creature`, `_wrapper_before`,
`_after_an_open_flip`, `_link`'s decider block, the condition reads at seven builders
(`effect_conditional`, `effect_condition_owned`, `effect_cast_elsewhere`,
`effect_decided_by_another`, `punisher_choice`), `_with_unread`'s condition lines (the record
holds the stated condition), `death_links`' `creatures_paid_for`, `activation_blockers`, and
the `cost_spends` and `cost_blockers` imports; `may_by_its_controller` moved to `legacy`. The
shared reads they called stay in `reads.py` (lanes call them).

**One owner each, and what stays outside** (`outside.py`). An activation cost's creatures are
`deaths.creatures_sacrificed`'s (the use fact the removal, card-draw and mana numbers read);
the record's plain-creature payments are the other side and no number reads them: they agree
on 12,111 of 12,256 activated abilities and differ on 145 of 140 cards (199 leave, 15 card-draw,
8 mana links): a sacrifice named by a type or quality the use fact counts ("Sacrifice a Goblin
creature" — Airdrop Condor), an X ("Sacrifice X creatures" — Krav, the Unredeemed), a filter
the record files as a plain creature and the use fact does not ("Sacrifice one or more
artifacts" — Radiant Lotus). A loyalty ability's cost is `deaths.ability_cost`'s; the record
holds only a minus ability's payment and no count for a -X (15 leave links on 9 cards). The
whitelist's "a condition" for an ability's own condition (`_condition_blockers`) stays a use
fact: the record files that condition on each instruction (4,110 abilities on 3,567 cards); so
do the restriction, event, limit, card and delivery words (the design check's change 2), the
card-draw and mana links' `random_modes` (3 card-draw links), and the mana number's `spends`
(slice 3's). An exclusive outcome no derived fact reads (an "instead", a die's row, a vote, an
"if not", labels, an "otherwise" the link reads as no condition) is L5's gap: 219 link builds.

**The proofs** (`terms-4/proof/`, main 3de045d1 against 50eedf73, the shared scratch cache):
`linkfacts` (every field of 12,765 leave, the card-draw, mana and body links and every wait),
`pool` (removal theirs and yours, `mana_made`, `bodies`, `cards_gained`, the removal and wipe
rows, three boards), `labels` (`removes`, `sweeps`, `makes_you_sacrifice` per link,
`pays_off_your_sacrifice` per wait, the card-level views, the two rows and
`creature_removals` on three boards) and `needs` (the 320 distinct needs of 3,790 commanders
that read the links, every read's value on the 9,240 cards with a leave link and each page's
full order) are byte-identical; `lanes` changes 0 of 32,573 cards; the record dump (189,078
lines) is byte-identical; no link of the whole pool (13,626 on 35,454 cards) is loose. Building
the leave links over the pool takes 3.32 s on main and 2.79 s on the branch with each tree's
record already built (6.28 s, once a tree, shared with the card-draw and mana links); one
`impact` pass over the pool 7.35 s and 7.88 s, likewise measured with every tree's record
already built: in a cold process nothing else builds the record first (no tuner path reads the
card-draw or mana links), so its first `impact` over a tree pays the record's build too, up to
about 6.3 s more over the whole pool, once a process (the card-reads sidecar's persisted leave
links spare a warm run).

**What reads the record now.** `deaths`, `draws`, `mana` and `legacy` import `terms`; the
numbers, `bodies` and `labels` reach it only through them (a test), and so does everything that
reads a leave link (`need_reads`, the lanes over `labels`, the card reads). The signals index's
code key covers `terms` and `legacy` and changes with this slice (the index is rebuilt in the
scoring run); the card-reads sidecar's (`card_reads._READERS` holds the leave links) covers
them; the tree store's covers neither. No lane value moved.

### The record, slice 4, fix round 1 (2026-12-04): every card the bulk holds

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-terms-4.md`) proved the
slice on every card the bulk holds, not only the Commander-legal ones, and found a link fact
that moved on a card the tuner serves: Outfitted Jouster (legal in Historic Brawl, Competitive
Brawl, Historic and Timeless): "If damage would be dealt to Outfitted Jouster while it's
equipped, prevent that damage. When damage is prevented this way, sacrifice an Equipment
attached to Outfitted Jouster." Its sacrifice link went from `conditional` True to False while
its count-once words still said "a condition". The old reading took the ability's own
condition (phase's `OnlyIfStatic`, "while it's equipped") from its root
(`reads.effect_conditional`): a prevention effect (CR 615.1a: "Effects that use the word
“prevent” are prevention effects"), which phase writes as a replacement; the record keeps a
condition it cannot place on the ability's own record (`unplaced`) and carries to the
ability's instructions only the conditions it places.
That is row L28b (1 card, none Commander-legal), blocked by the gap. From this round on, a
removal or use row's `cards` and every proof cover every card `CardPool.by_name` holds (35,454,
one an oracle id), against main: the whole-bulk facts dump (the review's `facts.py`: every field
of every leave, death, card-draw, mana and body link, every wait and the labels) differs, after
this round's fixes, on 0 cards in every family.

**The count-once words keep their order.** A row of `legacy.USES` added its word after the
record's, where the whitelist wrote each word in its cost leaf's order; on Mijo, the Bull (legal
nowhere), whose first cost leaf phase could not parse, the words went from ('unimplemented',
'effectcost') to ('effectcost', 'unimplemented'). A use row's word now carries its leaf's key
and takes that leaf's place (`legacy._in_cost_order`): on every activated ability of the bulk,
with and without the mana number's `any_land_type`, the record's words with the rows' equal
`supplies.cost_blockers`' walk word for word and in order (26,024 readings,
`impact/terms-4-fix1/wordsorder.py`; before the fix, Mijo's two differed).

**A row whose deletion would read one text twice says so.** On four rows that named no blocker,
a fact kept outside the record already reads the same text, so deleting the row would count it
twice or give a condition the text does not have; each now has a `blocked_by` naming that fact
and what must be settled first (which one owns the text), pinned by
`test_the_removal_rows_a_gap_blocks`. Measured on the Commander board with the row removed
(the review's `probe.py`, re-run at `impact/terms-4-fix1/out/probe-fix3.txt`, the removal
number theirs): L8b, Hydroblast ("Destroy target permanent if it's red.") is narrowed to red by
`deaths._target_check` and would also be conditional, 0.590 to 0.413; L8, Martial Coup ("If X
is 5 or more, destroy all other creatures.") waits for the X by `x_needed` and would also be
conditional, 7.153 to 5.007; L3, Ancient Hellkite ("Activate only if this creature is
attacking.") is used at the attack rate by `attacked` and would also be conditional, 0.181 to
0.127, and Greater Gargadon ("Activate only if this card is suspended.") would carry the
restriction word and "a condition" (yours 0.728 to 0.509); L13, Mythos of Nethroi ("Destroy
target nonland permanent if it's a creature or if {G}{W} was spent to cast this spell.") would
be conditional on a creature too, which always meets "if it's a creature", 0.790 to 0.553: a
link holds one condition for every permanent it names.

**L8c was two shapes.** Its reason, an "instead" phase types with no base form beside it that
stands for the instruction either way, is true of Cut Propulsion alone ("Target creature deals
damage to itself equal to its power. If that creature has flying, it deals twice that much
damage to itself instead.": one `DealDamage` under `TargetHasKeywordInstead`, beside only the
target it names); there deleting the row would make the damage conditional (0.790 to 0.553), so
L8c is now that one card, blocked by the gap. On the other 14 cards (Consign to Dream, Dark
Temper, Divine Smite, Expel from Orazca, Golden Demise, Grey Knight Paragon, Kellan's
Lightblades, Marsh Casualties, Rona's Vortex, Sweep Away, Toxic Stench, Twinstrike, Wildfire
Howl, Withering Curse; 15 links) the moved link is the "instead" result, whose base form is
another instruction of the unit under another verb ("Dark Temper deals 2 damage to target
creature. If you control a black permanent, destroy the creature instead."), which the old
reading's count of instructions of the same verb missed: row L8e, no blocker, deleted with
nothing once it is ruled on (the record reads the result conditional).

**L17b was two shapes.** Its reason, a punisher sacrifice is another player's decision, is true
where another player sacrifices (Braids, Arisen Nightmare's and Fandaniel's "each opponent
may", Braids's Frightful Return's and Rakdos, Patron of Chaos's "target opponent may", Pillar
Tombs of Aku's "that player may" on each player's upkeep, Innocent Traveler's "any opponent
may", and Star Athlete's "Its controller may sacrifice it", whose blocker stays). On Yawgmoth
Demon ("At the beginning of your upkeep, you may sacrifice an artifact. If you don't, tap this
creature and it deals 2 damage to you.") and Devouring Sugarmaw ("At the beginning of your
upkeep, you may sacrifice an artifact, enchantment, or token. If you don't, tap this
creature.") the option is the controller's own, as the record reads it: row L17c (2 cards, no
blocker), the record's "you may" on the clause over permanents named as the controller's
(`reads.filter_controller`), which Star Athlete's "it" (phase's `ParentTarget`) is not. L17b
keeps 6 cards (Innocent Traveler's link it holds on and does not move: the record already
reads another player's option there) and its `delete_with` L25.

The table after the round: `DEATH` 30 rows, `USES` 2; with `DEATH` emptied the 668 differences
on 291 cards are each named by a row whose removal alone moves exactly its stated cards, and the
pair scan over the whole bulk finds no pair of closures that gives a fact neither reading has
(`impact/terms-4-fix1/out/scan-all-*.txt`).

**A loose link raises on the tuner's own path.** A leave, death, card-draw, mana or body link
with no record at its key raises `LookupError` (`deaths._record_facts`,
`deaths.use_record_facts`, `draws`, `mana`), and nothing catches it: one loose link would stop
`extract_signals` for its card (the lanes over `labels` read the leave links), with it the
signals-index build, and every `deck-tune` whose pool holds the card. There are 0 on the whole
bulk today (every link of the five kinds on all 35,454 cards, the review's `facts.py`, re-run
on this round's code); card trees move only with a phase pin bump or a correction-layer edit,
and the pin bump's regeneration steps (the signals index over the whole pool) are where a new
one would show (`docs/phase-pin-bump.md`'s report sections). `test_no_link_of_the_snapshot_is_loose`
walks every card of the test snapshot.

**Citations.** `legacy._cost_rider` (moved from main's `deaths._conditional`) called Baleful
Mastery's "If the {1}{B} cost was paid" a kicker's, CR 118.9. CR 118.9 is alternative costs ("a
cost ... that its controller may pay rather than paying the spell's mana cost"), which Baleful
Mastery's "You may pay {1}{B} rather than pay this spell's mana cost" is; a kicker is an
additional cost (CR 118.8: "a cost listed in a spell's rules text ... that its controller must
pay at the same time they pay the spell's mana cost"; CR 702.33a: "'Kicker [cost]' means 'You
may pay an additional [cost] as you cast this spell.'"). The docstring now cites each for what
it is.

**Four questions for the owner, undecided** (each an unblocked row whose deletion would be a
ruling; the backlog lists them with the cards' text): L4, is a reflexive "when you do" after a
mandatory instruction a condition (Auron, Venerated Guardian; Back for More; Kraven's Last
Hunt)? L37, does an opponent splitting piles decide whether a creature dies, or only which (Make
an Example; Boneyard Parley)? L16c, is a parked self-sacrifice on a card that is no creature (an
Equipment's granted "Sacrifice [this]": Blazing Torch, Ninja's Kunai) a condition? L12, is a
mode chosen as the permanent entered (a Siege's "choose Khans or Dragons") a condition of the
mode's instructions?
