## Amendment, 2026-12-18: the count of taps

Some cards tap an opposing creature, keep it tapped through its controller's untap step, or make
the opponents' creatures enter tapped. A tapped creature can't attack or block (CR 508.1a, 509.1a).
No number counted any of it. A new link family, `taps` (`links/taps.py`, facts only), and one
EVENTS number, `tap_impact.permanents_tapped(card, board)`, per seen copy, in three units never
added: opposing permanents TAPPED, untap steps an opposing permanent skipped (KEPT DOWN), opposing
permanents made to ENTER TAPPED. No worth yet. Nothing the tuner reads moves; the lanes are not
switched.

### The owner's decisions it builds

67 (events first, as 64 for blinks); 13 (a borrowed figure is unsized: noncreature taps and
arrivals, X stuns); 14 (own timing on Brawl and Commander, no worth carried); 25 (a part's status
is its worst input); "keep own-target uses" (an either-side link keeps both sides as facts); "a
symmetric effect keeps its parts apart" (Phyrexian Censor). The coordinator's G231 (the design's
seven offers, all (a)) and the four offers of the work order's section 8, all (a), as decided.

### The facts (TapLink)

`verb rule kept kept_by who side one_player types creature narrowed count any_number x_targets
targeted granted stolen conditional unit ability back_face delivery repeatable mana_in`; the removal
number's names `on_host reach via counted_amount` for `impact.timed`; `amount` for
`life_impact.held_back`; the use facts by name as `boosts.BoostLink`'s. Verbs: `tap` (CR 701.26a),
`keeps_down` (CR 502.3, 122.1d), `enters_tapped` (CR 614.1d).

### The units

TAPPED, KEPT_DOWN, ENTERED_TAPPED, never added to each other or to any other. A family of its own:
no `DeathLink` (the removal links list `SetTapState` among the verbs that kill nothing), no
`EnterLink`, and no other family reads a tap. The rules (rules-lookup, 2026-12-18):

```
rules-lookup --rules-file /Users/danblanchard/repos/mtg-skills/rules-lawyer/comprehensive-rules-20260619.txt, 2026-12-18 (verbatim, shortened only where marked)
701.26a. To tap a permanent, turn it sideways from an upright position. Only untapped permanents can be tapped.
701.26b. To untap a permanent, rotate it back to the upright position from a sideways position. Only tapped permanents can be untapped.
502.3. Third, the active player determines which permanents they control will untap. Then they untap them all simultaneously. ... Normally, all of a player's permanents untap, but effects can keep one or more of a player's permanents from untapping.
614.1d. Continuous effects that read "[This permanent] enters . . ." or "[Objects] enter [the battlefield] . . ." are replacement effects.
614.12. Some replacement effects modify how a permanent enters the battlefield. ... Example: Orb of Dreams is an artifact that says "Permanents enter tapped." It won't affect itself ...
122.1d. One or more stun counters on a permanent create a single replacement effect that stops the permanent from untapping. That effect is "If a permanent with a stun counter on it would become untapped, instead remove a stun counter from it."
303.4b. The object or player an Aura is attached to is called enchanted. ...
508.1a. The active player chooses which creatures that they control, if any, will attack. The chosen creatures must be untapped, ...
509.1a. The defending player chooses which creatures they control, if any, will block. The chosen creatures must be untapped ...
115.1. Some spells and abilities require their controller to choose one or more targets for them. ...
```

### The formula

`q(t)` a link's uses on own turn `t` (`life_impact.uses` on the count-once ceiling's reading
`life_impact.reading`); `c` = `Board.conditional` if the terms record (`terms.conditional`) says the tap is
conditional (an open condition, or an "if you do" after an option or a payment), 0 for a cast from
elsewhere, else 1; `P` = 1 if `one_player` (a target player, a target opponent or "defending
player", CR 802.2a) else `Board.opponents`; `nm` = `Board.names(narrowed)`;
`k` its picks (1 for "any number", `AS_ONE`); timed = `impact.timed`.

| unit | link | formula per seen copy |
|---|---|---|
| TAPPED | group | `c x sum_t q(t) x P x Board.mean_on("theirs", t) x nm` |
| TAPPED | timed one | `c x sum_t q(t) x Board.timed_takes((("theirs", P),), nm, k)` |
| TAPPED | repeating one | `c x sum_t q(t) x (1 - Board.none_named("theirs", nm, P, turn=t)) x (timed_takes if k > 1 else 1)` |
| KEPT DOWN | a tap's riders | `TAPPED x kept` (`kept` None: 0, `X_COUNT`) |
| KEPT DOWN | `attached` lock | `impact.turns_out(mv, board, stays, 1)` |
| ENTERED TAPPED | `enters_tapped` | `c x P x Board.arrivals x nm x impact.turns_out(mv, board, stays)` |

A card's part: `impact.sum_by_ability` over its links' values. Status: MEASURED on limited for a
TAPPED link that is not timed, unconditional, unnarrowed, of creatures alone, priced, not "any
number", not a target player's; ENTERED TAPPED measured on limited for an unconditional,
unnarrowed static of creatures alone on side `theirs`; KEPT DOWN always STATED; everything on Brawl
and Commander STATED.

Changes to the design's part 1: (1) ENTERED TAPPED reads `impact.turns_out` directly (the removal
number's static reading); `life_impact.uses` of Authority of the Consuls' replacement sums to
0.8806 / 0.8217 / 0.8461 where `turns_out` gives 3.0056 / 3.4341 / 4.0539. (2) No delivered share:
`life_impact.chance` (G6's 0.95) is not called; the condition value alone. (3) A lock "for as long
as you control" the card reads one step, a floor, `ONE_STEP_FLOOR`. (4) The card's own stun
counters are out of the family. (5) A granted tap is unsized `GRANTED`. (6) An Aura's lock with no
tap of its own is `UNTAPPED_UNREAD`. (7) `UNREAD_SIDE` comes before `OPPONENT_DECIDES`.

### Built from the shared reads, extended, never cloned

`boosts._with_use_facts` (the use facts by name: one walk, shared), `boosts._object`,
`_bearer_side`, `_record_facts`, `terms.conditional` (the condition, as `deaths` reads it), `deaths._narrowing`, `ability_key`,
`life._unit_way`, `terms.site` / `decided`, `reads.settap_state`, `node_duration`, `counter_kind`,
`fixed_count`, `iter_static_defs`, `static_mode_tag`, `granted_target_taps`,
`names_attached_object`, `controller_side`, `or_arms`, `filter_can_name_creature`,
`skipped_step` and `effect_targets_x` (the two reads this round added to `_card_ir/crosswalk/reads.py`); the number on `life_impact.uses` / `reading`,
`impact.timed`, `turns_out`, `sum_by_ability`, the `Board`'s `timed_takes`, `none_named`,
`mean_on`, `names`, `arrivals`, `conditional`. The lane `lanes/stax_and_tempo.py`'s `_tap_lanes` is
neither cloned nor called.

### The registry and the coverage words

The row `Family("taps", ...)` after protection, units TAPPED, KEPT_DOWN, ENTERED_TAPPED, figures
`theirs: tapped`, `theirs: kept down`, `theirs: entered tapped`. Words (cards on the played pool, limited, after the fix round): `NONCREATURE_TAP` 6; `OWN_TAP` 6;
`NO_ARRIVAL_INPUT` 5; `UNTAPPED_UNREAD` 3 (Empty City Ruse no longer holds a link; Cryogen Relic,
Frozen in Ice and Blossombind left it); `STOLEN` 2; `UNREAD_SIDE` 2; `SYMMETRIC` 1;
`UNREAD_OBJECT` 1; `OPPONENT_DECIDES` 1; `GRANTED` 1; `TARGET_TAPPED` 1 (Cryogen Relic);
`NARROWING_UNREAD` and `X_COUNT` on no whole link (X_COUNT leaves Chandra's kept part alone
unsized); `OWN_ENTRY_TAPPED` the yours part of Phyrexian Censor. Stated readings: `AS_ONE X_TARGETS
CREATURES_ALONE TARGET_PLAYER ONE_STEP_FLOOR COUNTED_ONCE`. (The words' weights were measured
before the round: not re-stated.)

### The census

Re-stated after the fix round (`fix-round/census-taps.txt`, `census-taps-all.txt`; the played pool,
limited): 181 cards hold a taps link (182 before: Empty City Ruse holds none); 152 hold a part
(0.924% of play weight, as before); TAPPED 143 cards, KEPT DOWN 57 (53 before: Blossombind,
Frozen in Ice, Hapatra, Lost in the Maze gain one), ENTERED TAPPED 9; TAPPED measured on limited for
18 (19 before: Aetherstorm Roc's condition made it stated). In the played pool only `taps` moves against
main but for one word (item 27). From the merge gate's dump (`coverage-39f2b3b6b.txt`, against
main's baseline): 87 nonland cards change class (0.69% of play weight): partly to covered 61,
unread to covered 10, unread to partly 16; 71 cards newly covered (0.64%), none lost.

### Hand values

From `impact/tap-events/hand.txt` (equal to the plan's; `proto_check.txt`: rows 45; differing 0):

```
Ephemerate (KNOWN ANSWER, blink)     limited   yours      0.7808  ONCE instant mv1
Dispatch                             limited   tapped     0.7808  ONCE instant mv1, held x 1
Cryptic Command                      limited   tapped     1.5859  GROUP instant mv4 x P=1
Sleep                                limited   tapped     1.5859  GROUP sorcery mv4 x 1 player (target player)
Sleep                                limited   kept       1.5859  its tapped x 1 (next untap step)
Gideon's Lawkeeper                   limited   tapped     0.6339  EACH TURN creature mv1, {W} {T}, sick: wait 1
Icy Manipulator                      limited   tapped     0.5572  EACH TURN artifact mv4, {1} {T}; creatures alone
Floodpits Drowner                    limited   tapped     0.8713  ONCE creature mv2 enters trigger
Floodpits Drowner                    limited   kept       0.8713  its tapped x 1 stun counter
Dungeon Geists                       limited   tapped     0.7885  ONCE creature mv4 enters trigger
Dungeon Geists                       limited   kept       0.7885  its tapped x 1 (while controlled: one step, a floor)
Bind the Monster                     limited   tapped     0.8806  ONCE Aura mv1, its creature held x 1
Bind the Monster                     limited   kept       2.2362  LOCK the Aura's turns out after its cast (wait 1)
Authority of the Consuls             limited   entered    1.6831  ENTER P=1 x arrivals 0.56 x turns out (enchantment mv1)
Imposing Sovereign                   limited   entered    1.5516  ENTER x turns out (creature mv2)
Thalia, Heretic Cathar               limited   entered    1.2718  ENTER creature arm x turns out (creature mv3)
(input) turns out, enchantment mv1   limited   -          3.0056  impact.turn_weights summed (Authority's replacement)
Ephemerate (KNOWN ANSWER, blink)     brawl     yours      0.6484  ONCE instant mv1
Dispatch                             brawl     tapped     0.6484  ONCE instant mv1, held x 1
Cryptic Command                      brawl     tapped     0.8658  GROUP instant mv4 x P=1
Sleep                                brawl     tapped     0.8658  GROUP sorcery mv4 x 1 player (target player)
Sleep                                brawl     kept       0.8658  its tapped x 1 (next untap step)
Gideon's Lawkeeper                   brawl     tapped     0.4127  EACH TURN creature mv1, {W} {T}, sick: wait 1
Icy Manipulator                      brawl     tapped     0.3747  EACH TURN artifact mv4, {1} {T}; creatures alone
Floodpits Drowner                    brawl     tapped     0.7530  ONCE creature mv2 enters trigger
Floodpits Drowner                    brawl     kept       0.7530  its tapped x 1 stun counter
Dungeon Geists                       brawl     tapped     0.5785  ONCE creature mv4 enters trigger
Dungeon Geists                       brawl     kept       0.5785  its tapped x 1 (while controlled: one step, a floor)
Bind the Monster                     brawl     tapped     0.8217  ONCE Aura mv1, its creature held x 1
Bind the Monster                     brawl     kept       2.6125  LOCK the Aura's turns out after its cast (wait 1)
Authority of the Consuls             brawl     entered    2.4382  ENTER P=1 x arrivals 0.71 x turns out (enchantment mv1)
Imposing Sovereign                   brawl     entered    1.8365  ENTER x turns out (creature mv2)
Thalia, Heretic Cathar               brawl     entered    1.5028  ENTER creature arm x turns out (creature mv3)
(input) turns out, enchantment mv1   brawl     -          3.4341  impact.turn_weights summed (Authority's replacement)
Ephemerate (KNOWN ANSWER, blink)     commander yours      0.7269  ONCE instant mv1
Dispatch                             commander tapped     0.7269  ONCE instant mv1, held x 1
Cryptic Command                      commander tapped     3.8523  GROUP instant mv4 x P=3
Sleep                                commander tapped     1.2841  GROUP sorcery mv4 x 1 player (target player)
Sleep                                commander kept       1.2841  its tapped x 1 (next untap step)
Gideon's Lawkeeper                   commander tapped     0.5531  EACH TURN creature mv1, {W} {T}, sick: wait 1
Icy Manipulator                      commander tapped     0.8185  EACH TURN artifact mv4, {1} {T}; creatures alone
Floodpits Drowner                    commander tapped     0.7728  ONCE creature mv2 enters trigger
Floodpits Drowner                    commander kept       0.7728  its tapped x 1 stun counter
Dungeon Geists                       commander tapped     0.6269  ONCE creature mv4 enters trigger
Dungeon Geists                       commander kept       0.6269  its tapped x 1 (while controlled: one step, a floor)
Bind the Monster                     commander tapped     0.8461  ONCE Aura mv1, its creature held x 1
Bind the Monster                     commander kept       3.2078  LOCK the Aura's turns out after its cast (wait 1)
Authority of the Consuls             commander entered   13.3780  ENTER P=3 x arrivals 1.1 x turns out (enchantment mv1)
Imposing Sovereign                   commander entered    7.8941  ENTER x turns out (creature mv2)
Thalia, Heretic Cathar               commander entered    6.8277  ENTER creature arm x turns out (creature mv3)
(input) turns out, enchantment mv1   commander -          4.0539  impact.turn_weights summed (Authority's replacement)
```

### What the fix round changed

Review of the first build (19 faults; `drafts/review-tap-events.md`; the coordinator's G235): 12 fixes,
each a commit with its test on real cards and a mutation that fails it (`fix-round/mutations.txt`).
(1) main's Authority of the Consuls test asserts no MANA link. (2) A `skip` kept-down link only for
the untap step (`reads.skipped_step`; Empty City Ruse skips combat phases). (3) A stun counter put by
`PutCounterAll` on the tapped set keeps it down (Hapatra, the Desert Frost; Lost in the Maze).
(4) "Tap X target creatures" read as one with `X_TARGETS` (`reads.effect_targets_x`). (5) `conditional`
from `terms.conditional`. (6) "Defending player" is one board (`_ONE_PLAYER`). (7) Cryogen Relic's stun
carries its facts and is unsized with `TARGET_TAPPED`. (8) The clones `_arms` and `_names_creatures`
are `reads.or_arms` and `reads.filter_can_name_creature`; no played card moved from this alone. (9) A
plain "can't become untapped" replacement of an Aura's creature is a lock link (Frozen in Ice,
Blossombind). (10) Teferi and Turnabout: no code, backlog and disclosed. (11) Hand-valued tests for a
narrowed entry (Phyrexian Censor) and a conditional tap (Roc). (12) This text. Hand values:
`fix-round/hand_fix.py`.

### Left out

Untaps (TS3, TS5); the card tapping itself; its own tapped entry (TS1); its own stun counters and
"doesn't untap"; detain; "can't attack or block"; the stolen bearer's control change; noncreature
taps and arrivals; granted taps; the three parse gaps (backlog); Turnabout and Teferi (items 18, 19).

### BEFORE ANYTHING READS THIS NUMBER

1. EVENTS, NO WORTH: a tapped creature misses one combat (CR 508.1a, 509.1a).
2. Tapped state is not recorded: a tap counts where an opposing creature is there, tapped or not
   (CR 701.26a: only an untapped permanent can be tapped): an upper end.
3. Every timed tap is held for a target (a stated rule checked only on kills).
4. A mixed filter is read on creatures alone (a floor); noncreature taps and arrivals unsized.
5. KEPT DOWN counts each rider's steps as if the permanent is still there (an upper end); a stun
   counter is spent by any untap (CR 122.1d); a lock while you control the card is one step (a
   floor).
6. An Aura lock reads the Aura's own stay (stated).
7. ENTERED TAPPED reads every opposing creature arrival the board counts (`Board.arrivals`, tokens
   as it counts them), one opposing turn per own turn out (measured on limited for an unconditional,
   unnarrowed static of creatures alone, as the status rule above says; stated otherwise); it reads
   `impact.turns_out`, not the use machinery (which counts a replacement once).
8. Exclusive uses (modes, "tap or untap") read as if always chosen, never added.
9. "Target player" read as an opponent, one board; Juvenile Mist Dragon's "for each opponent ...
   that player controls", typed `TargetPlayer`, reads one board: an under-read on Commander; so does
   Hapatra, the Desert Frost's ("for each opponent, tap up to one target creature that player
   controls": a third of its taps on Commander).
10. Brawl and Commander stated (own timing; engine spreads and arrivals, rough).
11. No delivered share (G6's 0.95) is applied: the removal number's reading.
12. The lanes (`tap_down`, `tapper_engine`) are not switched; nothing the tuner reads reads this
    number.
13. The stolen bearer's control change is read by no number.
14. "Any number" read as one (a floor); X stun counters unsized; "tap X target creatures" (Lost in the
    Maze, Crashing Wave) read as one target (`X_TARGETS`, a floor).
15. "Defending player" (Aetherstorm Roc, Captain America's Shield, Elite Scaleguard, Karazikar,
    Strategic Intervention, The Wasp, Thunder Lasso) is ONE player's board on every board (CR 802.2a:
    the player the creature is attacking). You choose whom to attack, so the average opponent's
    board is a LOWER end of a chosen one (G235.1).
16. Two taps in one ability (Hidden Strings: "tap or untap target permanent, then ... another") are
    counted once: `sum_by_ability` takes the best within an ability: a lower end.
17. Marooned's lock is read at the Aura's full stay though its tap is optional (an upper end).
18. TURNABOUT is known WRONG: phase types "the chosen type" (a card type) as a chosen creature type
    (`IsChosenCreatureType`), so it reads 0.046 for about 1.5. A correction-layer slice (backlog).
19. TEFERI, WHO SLOWS THE SUNSET is known wrong: its "choose up to one target artifact, creature and
    land ... tap the chosen permanents you don't control" is typed with only the artifact target
    (`TargetOnly`) and the tap on `ParentTarget`, so the tap is read on the artifact (a
    noncreature tap, unsized) and the creature it taps is not read. A correction-layer slice.
20. A tap's condition is read from its terms record and the ability's restrictions
    (`terms.conditional`, not `boosts._conditional`), which moved five cards in the fix round. UP:
    Faebloom Trick ("when you do": a reflexive trigger after a mandatory action), which has no
    condition at all and is no longer read as if it had one; and Strategic Intervention ("attacks
    alone") and Tamiyo, Upriser Crowned ("while you're the monarch"), whose trigger's own gate is
    read once, by the count-once ceiling (the word "counted once: a condition"), and no longer also
    multiplied by the condition value. DOWN: Aetherstorm Roc
    ("you may pay {E}{E}. If you do") and Kelpie Guide (0.522 -> 0.363 on limited: its activation
    restriction is now read, by the condition value and the count-once word).
21. A symmetric "each" tap is unsized whole (`SYMMETRIC`), not its opposing part.
22. A stun counter on a target that must already be tapped (Cryogen Relic) is unsized
    (`TARGET_TAPPED`): one kept-down step IF a tapped target exists (CR 122.1d); how many opposing
    creatures are tapped is not recorded.
23. A lock that holds only under a condition (Winter's Rest: "as long as you control another snow
    permanent"; Fall from Favor, Tangle Kelp, Venarian Gold: none played) is unsized
    (`CONDITIONAL_LOCK`): how often the condition holds is not read; the card's own tap is counted.
    Cocoon (not played) reads 0 by the same word, though its true reason is that the lock is on
    your OWN creature: the lock branch never reads which side the bearer is on (backlog).
24. A SILENT ZERO: Crashing Wave's "distribute three stun counters among" tapped creatures your
    opponents control has no kept-down part and no word (backlog).
25. LATENT, no played card: the tapped part applies the ORIGINAL link's condition, where the life
    number applies the chosen reading's (`chance(reading)`); a gate-held link whose repeat reading
    wins would drop the condition value (backlog).
26. A tap at sorcery speed counts as any other, though it cannot stop an attack: a matter of the
    event's worth (backlog (4)).
27. THE NEW LINKS MOVE FOUR CARDS' BOOST READING (the whole pool; the gate's family values): a
    one-turn boost in an ability that now also holds a tap link reads "beside another family's
    effect" (the ability boosts' rule: its use rate was measured on abilities with no other
    family's effect). Avizoa (not played) LOSES its boost figure (0.828 on limited): the untap step
    its ability skips is a link of this family now, unsized. Earthlore, Veteran's Voice and
    Strategic Intervention (the one played card of the four; unsized before and after) change word.

## Merged (2026-12-18)

- The merge gate on `39f2b3b6b` (on main `63b741903`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 0; none; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 811; boosts 4 cards, 3 cells (changed word 4, lost a figure 1); taps 811 cards, 2373 cells (changed word 217, gained a figure 605); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (6545efe743de)
- CI's checks (run the way CI sees the machine): 9 suites done, 21935 tests passed (18457, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 42.8% (4,766), the land drop 0.3% (29), partly 47.8% (5,331), unread 9.1% (1,016), other 0.0% (0)
  - nonland, play-weighted: covered 48.8%, the land drop 1.7%, partly 40.8%, unread 8.6%, other 0.0%
  - lands, cards (726): covered 1.2% (9), the land drop 65.2% (473), partly 29.9% (217), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 0.9%, the land drop 83.0%, partly 14.0%, unread 2.1%, other 0.0%
  - nonland: 87 cards changed class (0.69% of play weight); covered +71 (0.64%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- a new link family, taps (decision 67): what a card does to another permanent's tapped state, counted as events per seen copy (tapped, kept down, made to enter tapped), no worth; the lanes not switched
