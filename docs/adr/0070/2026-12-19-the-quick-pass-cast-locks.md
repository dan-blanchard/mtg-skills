## Amendment, 2026-12-19: the quick pass: cast locks

The quick pass's batch A6 builds ONE kind: a cast lock's opposing casts forbidden ("your opponents
can't cast spells during your turn"), as EVENTS in the protection family's "answers stopped", quick
pass, never added to the points or to any other figure. Slice quick-pass-a6; not scored: nothing on
the tuner's path imports `links.protection`. The other seventeen rows of the batch are sorted in the
work order's section 0: four scored kinds (S1 a creature blanked, S2 a permanent stolen, S3 bare zone
moves, S4 damage the readers miss), each a later slice of its own (see the backlog); four rows the
generic events family already holds (ChangeTargets, ExchangeControl, EachDealsDamageEqualToPower,
EachSourceDealsDamage); PhaseOut, Regenerate and CantBeTargeted stay out.

### The owner's decisions it builds

13 (no borrowed figure kept as stated), 14 (own timing on Brawl and Commander), 67 (events first, no
worth), 74 and 75 (the quick pass, counted on its own line), 82, 88; the coordinator's ruling G326:
each odd offer decided as its (a): Teferi's "only as a sorcery" read as a floor (`LOCK_FLOOR`); the
unit the protection family's own `ANSWERS_STOPPED` as a figure of its own; no `quick_pass.json` row
(the reading lifts no condition; it is declared in the registry); Brawl and Commander own timing,
limited's per-opponent rate carried, times the opponents.

### The facts (`ProtectionLink`)

Verb `cast_lock`; `stops` is `OPPOSING_CAST`; new fields `locks` (phase's `who`) and `window` (phase's
`when`). Sized: `locks == "Opponents"`, `window` in {`DuringYourTurn`, `NotSorcerySpeed`}, not
conditional, not parked, front face. Unsized, 0 with a word: `LOCK_OWN` (your own casts), `LOCK_EVERYONE`
(every player), `LOCK_CONDITIONAL`, `LOCK_WINDOW` (another window), and the back face.

### The rules

Text as printed by `rules-lookup` (comprehensive-rules-20260619):
- 101.2: "When a rule or effect allows or directs something to happen, and another effect states that it
  can't happen, the 'can't' effect takes precedence."
- 604.2: static abilities create continuous effects, "active as long as the permanent with the ability
  remains on the battlefield and has the ability".
- 307.1: "A player who has priority may cast a sorcery card from their hand during a main phase of their
  turn when the stack is empty."
- 117.1a: an instant any time with priority; a noninstant during a main phase with an empty stack.
Rulings: Teferi, Time Raveler (2024-01-12: his restriction takes precedence over a flash permission);
Grand Abolisher (2011-09-22: it does not affect triggered or static abilities).

### Built from the shared reads, extended, never cloned

`reads.static_mode_tag` and `reads.static_mode_field` read the static; `cost_impact._measured` and
`cost_impact._turns_out` give the rate and the weight out (the precedent: `uncounterable_impact`).
No new number is typed; the module holds 0 and 1 only.

### The formula

E = opponents(B) x SUM over own turns t of out_B(t) x r(t). `out_B(t)` the card's weight out on your
turn t after its arrival turn (the arrival turn reads 0); `r(t)` an opponent's mean casts on your own
turn t, `own_cast_rates.json` `theirs/other/all/mean` (measured on limited, 17Lands, 25 sets; carried
on Brawl and Commander; "a floor (flash permanents unseen)").

### The registry and the coverage words

`families._protection_read` gains the figure "opposing casts a cast lock forbids" (`ANSWERS_STOPPED`,
`QUICK`), words from `_lock_words`. Coverage, PREDICTED: nonland 5 cards to covered (Dragonlord
Dromoka, Grand Abolisher, Kutzil, Myrel, Voice of Victory), +0.219 points of nonland play weight;
lands 0; both Teferis and Jennifer Walters gain a part and stay partly.

### The census

`slice-kit census b80f45d5a <head> --played` (`a6/build-census.txt`): cells compared 102089, differ 33;
protection alone, 11 cards a board on limited, Brawl and Commander (gained 8, lost 0, 11 word changes
each); every other family unmoved.

### Hand examples (`a6/hand.py`, `hand.txt`)

Grand Abolisher / Voice of Victory 0.16607 (limited), 0.15491 (Brawl), 0.41509 (Commander); Kutzil
0.13513; Myrel 0.11187; Dragonlord Dromoka 0.0685 (limited), 0.25415 (Commander); Teferi, Time
Raveler 0.15154 (limited); Teferi, Mage of Zhalfir 0.08874.

### BEFORE ANYTHING READS THIS NUMBER

1. It counts EVENTS, no worth: a forbidden cast is often made on the opponent's own turn instead.
2. LOW: the arrival turn reads 0; flash permanents are unseen in the rates; Teferi's own-turn part
   (CR 307.1, 117.1a) is unread.
3. Brawl and Commander carry limited's per-opponent rate on your turn times the opponents:
   direction unread (each opponent's off-turn casts are spread over three other turns: high; a
   Commander deck holds more instants: low). The frequency is CARRIED, not read on the
   board's own timing (decision 14 asks for it; inside G326 and decision 88).
4. Grand Abolisher's and Myrel, Shield of Argive's "or activate abilities of artifacts,
   creatures, or enchantments" is dropped by phase from the same static (no node, no parked
   mark): unread, and invisible to the coverage meter. Both cards read COVERED on a half-read
   static (0.066 points of play weight between them): the batch's gain without them is +3
   nonland cards, +0.153 points (G333). The mark is the correction layer's to set (backlog).

## Merged (2026-12-19)

- The merge gate on `1930431b748f9aac67de77cd10eb9f796f5072c5` (on main `73892863d`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 12065; boost 10806, protection 2366; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 4583; arrivals 931 cards, 1935 cells (changed status 3, changed word 931, gained a figure 589, moved 2); bodies made (no token) 109 cards, 132 cells (changed word 65, gained a figure 44); boosts 2075 cards, 4685 cells (changed status 77, changed word 2057, gained a figure 1027, lost a figure 7, moved 85); counterspells 61 cards, 343 cells (changed word 61, gained a figure 54); effect events 1467 cards, 4461 cells (changed word 110, gained a figure 1370); protection 28 cards, 87 cells (changed status 1, changed word 14, gained a figure 15, lost a figure 3, moved 1); second cast 20 cards, 75 cells (changed word 18, gained a figure 20); cards whose readout raised: base 0, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (8857d25410ca)
- CI's checks (run the way CI sees the machine): 9 suites done, 22922 tests passed (19444, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 57.0% (6,354), the land drop 0.3% (32), partly 36.7% (4,090), unread 6.0% (666), other 0.0% (0)
  - nonland, play-weighted: covered 62.3%, the land drop 1.8%, partly 30.8%, unread 5.2%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 753 cards changed class (5.73% of play weight); covered +663 (5.12%), -1 (0.07%)
  - lands: 22 cards changed class (1.51% of play weight); covered +19 (1.47%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Merged as one of seven batches stacked on main 73892863d (arrivals, one-turn boosts, counters, bodies no number read, lasting boosts, cast locks, the generic events family; the stack's own review: drafts/review-stack2.md, G340); the gate's figures are the whole stack's, against the baseline e73334c6.
