## Amendment, 2026-12-18: the count of blinks

A blink exiles a permanent of yours and puts it straight back (now, at the next end step, or at
your next upkeep): it comes back a new object (CR 400.7), so its "when this enters" abilities
fire again (CR 603.6a). `links/blink_impact.permanents_reentered(card, board)` counts HOW MANY
TIMES a card re-enters a permanent of yours per seen copy, as events, with no worth yet
(decision 64). It is the removal number's own reading on your side (`blinks=True`), one link at a
time, reported in a unit of its own. A card that returns ITSELF to your hand is not a re-entry
(it comes back only by being cast again, CR 601.2): counted apart, as re-uses. 116 played cards
(75 re-entered, 22 aimed at your own, 19 back in hand; nothing counted twice; 1.157% of nonland
play weight by the builder's census, 1.168% by the reviewer's recount with `ladder_weight`; the
scope's census counted 103: see The census). Read by the registry alone; not scored.

### The owner's decisions it builds

64; 13 (a borrowed figure is unsized); 14 (own timing); 25 (a part's status is the worst of its
links'); "keep own-target uses"; 62 (transformed returns stay out). The coordinator took each odd
offer of the work order's section 8 as (a), and the self-return to hand as its own unit.

### The unit

Two, never added to each other or to any other: `BLINKS` ("permanents of yours re-entered") and
`REUSES` ("cards of yours back in hand for re-use"), in `families.UNITS`, reported by the leave
family beside `NONCREATURE_REMOVED`. Not arrivals: `enters.py` builds no `EnterLink` for a blink's
return on purpose (the exile and the return are one `DeathLink`), so counting there would need a
second link type and could count one event twice (one exception: Sword of Hearth and Home's "put
both cards onto the battlefield" builds one, unsized in arrivals, "in no enters view"; when the
arrivals number sizes that link, the blink's re-entry must not be counted in both: backlog).

### The rules

400.7 (a new object); 603.6a (enters triggers fire again); 603.7a (a delayed return at the next
end step); 610.3 ("until" exiles: out of scope); 110.2a (a put enters under that player's control:
an opponent's permanent returned under yours is removal, refused by `labels.blinks`); 111.7 and
111.8 (a blinked token does not come back); 601.2 (a card back in hand returns by a cast); 702.88a
(rebound's second cast: left out). Looked up with `rules-lookup` 2026-12-18.

### The formula

Facts of the number (not of the build):

1. THE PARTS' NAMES. The three figures are `"yours: re-entered"`, `"yours, if aimed at your own:
   re-entered"` (unit `BLINKS`) and `"yours: back in hand"` (unit `REUSES`): `families.REENTERED`,
   `REUSED`; a part named `"yours"` would share a name with the removal number's own figure in the
   same family.
2. THE RE-USE PREDICATE takes a link of the card itself returning to hand that is not a creature
   and not a transformed return: a creature's own return to hand is a loss of yours the removal
   number already counts, and one link must sit in one number only (test: Blinking Spirit).
3. A LINK OF THE CARD ITSELF takes no condition value (`impact.per_use` returns 1 for `whose self`).

One link on board `b`, side yours: `E(link) = card_link_impact(card, link, b, "yours")` (the
count-once ceiling over the wait routes of uses by turn times `per_use` times the one condition
value); a timed link is held for a creature of yours (`Board.timed_takes`), an untimed one reads
`1 - none_named`; a blink of the card itself lifts the "leaves once" cap through
`leaves_once=False` (default keeps today's cap, so no existing value moves). The card, per part:
`yours` = the blinks of another of yours (B1-B5), `aimed_at_your_own` = either side's blinks (an
alternative, never added), `reuse` = the self-returns to hand. Status: measured only on limited
for an untimed, priced, unconditional, creature-only link; else stated.

### Built from the shared reads, extended, never cloned

`labels.blinks`, `deaths.kept_by_you`, `impact.card_link_impact` / `uses_by_turn` / `per_use` /
`sum_by_ability`, `Board.your_spread`, the noncreature number's word pattern. The only change to a
shared module is the `leaves_once` keyword on `link_impact`, `card_link_impact`, `_ceilinged` and
`_card_link_impact`.

### The registry and the coverage words

The leave `Family` gains units `BLINKS, REUSES` and figures `"yours: re-entered"`,
`"yours, if aimed at your own: re-entered"` (BLINKS) and `"yours: back in hand"` (REUSES);
`families.REENTERED`, `REUSED`. Words: `TEMPO` (an opponent's permanent returned), `NONCREATURE_UNREAD`,
`NONCREATURE_FLOOR`, `AS_ONE` (any number read as one, a floor), `COUNTED_ONCE` (a sized link held to
once, with its unpriced reason). Two coverage tests that used Cloudshift as the "not counted" example
move to Stick Together; Cloudshift is now class A. A link the count of blinks reads takes its word from that number (`OTHER_SIDE` on the side it does not read, `TEMPO` for an opponent's permanent alone); the leave words keep every other link, and on the played pool no link carries the leave words' blink or return-to-hand word any more.

### The census

`impact/blink-events/census.txt` and `census_leave.txt` (this folder's outputs): no old cell moved;
the new figures sit on 116 cards: the scope's 103 and 13 the scope's census missed because it read
only abilities no number counted (Blur, Charming Prince, Corpses of the Lost, Disorder in the Court,
Illusionist's Stratagem, Kykar, Nurgle's Rot, Personify, Phelia, Scrollshift, Siren's Ruse, Splash
Portal, Sword of Hearth and Home); each of their other figures counts a different event.

### Hand values

From `impact/blink-events/hand.txt` (equal to the plan's; `proto_check.txt`: rows 36; differing 0):

```
Ephemerate               limited   yours  0.7808
Cloudshift               limited   yours  0.7808
Restoration Angel        limited   yours  0.7758
Oath of Teferi           limited   yours  0.6687
Ghostly Flicker          limited   yours  1.2889
Eerie Interlude          limited   yours  0.7628
Soulherder               limited   yours  2.2711
Obzedat, Ghost Council   limited   yours  1.6136
Flickerwisp              limited   aimed  0.8372
Parting Gust             limited   aimed  0.7307
Batterskull              limited   reuse  0.6687
Estrid's Invocation      limited   yours  0.8056
(Obzedat capped once)    limited   yours  1.0000
(Soulherder uncapped)    limited   yours  2.2711
(Ghostly Flicker 1 pick) limited   yours  0.7628
(Restoration no non-A)   limited   yours  0.7885
(Batterskull uncapped)   limited   reuse  0.6687
Ephemerate               brawl     yours  0.6484
Cloudshift               brawl     yours  0.6484
Restoration Angel        brawl     yours  0.5659
Oath of Teferi           brawl     yours  0.5121
Ghostly Flicker          brawl     yours  0.9381
Eerie Interlude          brawl     yours  0.5950
Soulherder               brawl     yours  2.1166
Obzedat, Ghost Council   brawl     yours  1.4679
Flickerwisp              brawl     aimed  0.6539
Parting Gust             brawl     aimed  0.5345
Batterskull              brawl     reuse  0.5121
Estrid's Invocation      brawl     yours  0.6724
(Obzedat capped once)    brawl     yours  1.0000
(Soulherder uncapped)    brawl     yours  2.1166
(Ghostly Flicker 1 pick) brawl     yours  0.5950
(Restoration no non-A)   brawl     yours  0.5785
(Batterskull uncapped)   brawl     reuse  0.5121
Ephemerate               commander yours  0.7269
Cloudshift               commander yours  0.7269
Restoration Angel        commander yours  0.6166
Oath of Teferi           commander yours  0.5927
Ghostly Flicker          commander yours  1.1464
Eerie Interlude          commander yours  0.6816
Soulherder               commander yours  2.0690
Obzedat, Ghost Council   commander yours  1.6335
Flickerwisp              commander aimed  0.6852
Parting Gust             commander aimed  0.6055
Batterskull              commander reuse  0.5927
Estrid's Invocation      commander yours  0.7176
(Obzedat capped once)    commander yours  1.0000
(Soulherder uncapped)    commander yours  2.0690
(Ghostly Flicker 1 pick) commander yours  0.6816
(Restoration no non-A)   commander yours  0.6269
(Batterskull uncapped)   commander reuse  0.5927
```

### What the fix round changed

The reviewer's two test gaps: a creature's own return to hand is no re-use (Blinking Spirit; kills
the mutation of `is_reuse` without `not link.creature`) and an untimed blink naming noncreatures
reads stated on limited (Teleportation Circle, a new snapshot name; kills the mutation of
`link_status` without "creatures alone"). Text: the figures, the formula section, the list below.

### Left out

"Until this leaves" exiles of yours only (Glorious Protector, Idris: read today as your loss);
an opponent's permanent returned under your control; transformed returns; another permanent of
yours returned to hand (replay engines); rebound's and flashback's second cast (CR 702.88a, 702.34a: Ephemerate, Momentary Blink); Lae'zel's Acrobatics' second exile and return on 10-20.

### BEFORE ANYTHING READS THIS NUMBER

1. "Another" is no `DeathLink` fact (`deaths._NOT_NARROWING` drops it): a creature's repeating blink
   of "another" creature counts the card itself as a target (Soulherder, Thassa, The Mind Stone): an
   upper end. The same reading feeds the need pages' leave waits.
2. A token blinked does not come back (CR 111.7, 111.8): `your_spread` counts tokens, so "a creature
   of yours there" is an upper end on token boards.
3. Every timed blink is held for a target of yours (a stated rule, checked only on opposing kills);
   the noncreature permanents a "permanent" blink can take are not read (a floor).
4. Glorious Protector's exile of your own creatures "until this leaves" reads as your LOSS in the
   removal number (tuner-read); a scored slice moves it here.
5. The `poolx` / need-page reading caps a self-blink at once; this number does not: the two differ
   on the seven self-blink cards alone.
6. No worth: a re-entry is worth its permanent's enter abilities, read by nothing yet.
7. A trigger on an event the board does not read is counted once, stated, with `COUNTED_ONCE` naming
   the event (G225 (2)).
8. Any number of yours is read as one, a floor (`AS_ONE`); "X target" is read as one with no word
   (Disorder in the Court: backlog).
9. An either-side blink: your side an alternative, never added; the opponent's side 0 with `TEMPO`
   (Koya's paid exile, {3}{B} to keep it exiled, is a removal at a cost, read as tempo for now:
   backlog).
10. Brawl and Commander are stated (own timing; no worth carried).
11. A card with exclusive uses (modes, Spree, channel or cast: Charming Prince, Kykar, Eldrazi
    Confluence, Touch the Spirit Realm) is read in each unit as if that use were always chosen,
    never added.
12. A re-use counts at most once a copy cast (a floor for Conviction, Cryptic Coat).
13. Item 1 above also holds for every enter or attack trigger of a creature (Ennis, Charming
    Prince, Flickerwisp, Phelia); Thassa, seldom a creature, is read as one.
14. Sword of Hearth and Home builds an `EnterLink` for the creature's return, unsized in arrivals
    today (see The unit).
15. A lifted re-use cap does not bind on Batterskull: its figure is the same capped or uncapped, so
    its range cannot show the cap (the review's mutation R2 is equivalent on the probe card).

## Merged (2026-12-18)

- The merge gate on `9aead629c` (on main `6352bf709`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 0; none; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 232; removal 232 cards, 684 cells (changed word 232, gained a figure 228); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (43bbfb568f01)
- CI's checks (run the way CI sees the machine): 9 suites done, 21742 tests passed (18264, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 41.6% (4,638), the land drop 0.3% (29), partly 48.7% (5,431), unread 9.4% (1,044), other 0.0% (0)
  - nonland, play-weighted: covered 47.4%, the land drop 1.7%, partly 42.1%, unread 8.7%, other 0.0%
  - lands, cards (726): covered 1.2% (9), the land drop 65.2% (473), partly 29.9% (217), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 0.9%, the land drop 83.0%, partly 14.0%, unread 2.1%, other 0.0%
  - nonland: 80 cards changed class (0.67% of play weight); covered +63 (0.50%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Built from a split work order (two Opus planners, a Sonnet builder), pre-reviewed, reviewed by an independent Opus reviewer who recomputed five cards by hand (7 faults: the scope's census short by 13 cards, 2 readings, 2 test gaps, 2 text; no formula fault, nothing counted twice: G227), fixed by a Sonnet fixer and verified; rebased over the leave words, where a counted blink now takes its word from this number (an integration fix by a Sonnet fixer, read by the coordinator).
