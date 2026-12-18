## Amendment, 2026-12-18: the count of blinks

A blink exiles a permanent of yours and puts it straight back (now, at the next end step, or at
your next upkeep): it comes back a new object (CR 400.7), so its "when this enters" abilities
fire again (CR 603.6a). `links/blink_impact.permanents_reentered(card, board)` counts HOW MANY
TIMES a card re-enters a permanent of yours per seen copy, as events, with no worth yet
(decision 64). It is the removal number's own reading on your side (`blinks=True`), one link at a
time, reported in a unit of its own. A card that returns ITSELF to your hand is not a re-entry
(it comes back only by being cast again, CR 601.2): counted apart, as re-uses. 103 played cards
(1.031% of nonland weight). Read by the registry alone; not scored.

### The owner's decisions it builds

64; 13 (a borrowed figure is unsized); 14 (own timing); 25 (a part's status is the worst of its
links'); "keep own-target uses"; 62 (transformed returns stay out). The coordinator took each odd
offer of the work order's section 8 as (a), and the self-return to hand as its own unit.

### The unit

Two, never added to each other or to any other: `BLINKS` ("permanents of yours re-entered") and
`REUSES` ("cards of yours back in hand for re-use"), in `families.UNITS`, reported by the leave
family beside `NONCREATURE_REMOVED`. Not arrivals: `enters.py` builds no `EnterLink` for a blink's
return on purpose (the exile and the return are one `DeathLink`), so counting there would need a
second link type and could count one event twice.

### The rules

400.7 (a new object); 603.6a (enters triggers fire again); 603.7a (a delayed return at the next
end step); 610.3 ("until" exiles: out of scope); 110.2a (a put enters under that player's control:
an opponent's permanent returned under yours is removal, refused by `labels.blinks`); 111.7 and
111.8 (a blinked token does not come back); 601.2 (a card back in hand returns by a cast); 702.88a
(rebound's second cast: left out). Looked up with `rules-lookup` 2026-12-18.

### The formula

`$PLAN` = `~/mtg/tuner-work/cause-graph/impact/blink-events/plan`. Nothing in the formula changed;
every hand value and every known answer equals the prototype (section 4). Details the build fixed:

1. THE PARTS' NAMES. The three figures are `"yours: re-entered"`, `"yours, if aimed at your own:
   re-entered"` (unit `BLINKS`) and `"yours: back in hand"` (unit `REUSES`): `families.REENTERED`,
   `REUSED`. Part 1's `"yours"` / `AIMED_AT_YOUR_OWN` would share a part name with the removal
   number's own figure in the same family (the readout's tests key figures by part).
2. THE RE-USE PREDICATE adds `not link.creature` and `not link.transformed`: a creature's own
   return to hand is a link the removal number already counts (a loss of yours); without it a link
   would sit in two numbers. All 17 S cards have `creature` false (census rows).
3. A LINK OF THE CARD ITSELF takes no condition value: `impact.per_use` returns 1 for `whose self`
   before `_chance` (impact.py:2736), so B4's `E = count` (part 1 wrote `* chance`). None of the
   7 B4 links is conditional (census rows), so nothing differs on the pool.
4. `AS_ONE` is the number's own word ("stated: any number of yours read as one (a floor)"), not
   `noncreature_impact.AS_ONE` (importing it would add a reader to nc's `test_nothing_reads_the_
   number` list). Words: `TEMPO`, `NONCREATURE_UNREAD`, `NONCREATURE_FLOOR`, `AS_ONE`,
   `COUNTED_ONCE` (a sized link's mark reads `f"{COUNTED_ONCE}: {its unpriced reason}"`).
5. The opponents' side of B6 IS counted (value 0, row "unsized", word `TEMPO`), as the registry
   row says: `blink_impact.reads_link(link, "theirs")` is an either-side blink.
6. `NONCREATURE_UNREAD`'s only played card (Don & Leo, Problem Solvers) is not in the snapshot: its
   test is machinery (a real Ephemerate link with `creature` false). No `build-card-snapshot` run.
7. Two coverage tests used Cloudshift as THE example of a "not counted" leave link; Cloudshift is
   now covered (class A). They move to Stick Together (`# invariant:`), and a new test pins
   Cloudshift's class A.
8. Hand example 2: Soulherder's mana value is 3 ({1}{W}{U}); the per-link ceiling (the creatures of
   yours ever there, impact.py:4786) does not bind on it (`hand.txt`: capped = uncapped).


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
move to Stick Together; Cloudshift is now class A.

### The census

`impact/blink-events/census.txt` and `census_leave.txt` (this folder's outputs): no old cell moved;
the new figures sit on the 103 cards of the scope alone.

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

Nothing yet (first build).

### Left out

"Until this leaves" exiles of yours only (Glorious Protector, Idris: read today as your loss);
an opponent's permanent returned under your control; transformed returns; another permanent of
yours returned to hand (replay engines); rebound's second cast.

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
