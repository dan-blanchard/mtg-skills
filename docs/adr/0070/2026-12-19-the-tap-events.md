## Amendment, 2026-12-19: the count of taps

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

`verb rule kept kept_by who side one_player types creature narrowed count any_number targeted
granted stolen conditional unit ability back_face delivery repeatable mana_in`; the removal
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
`life_impact.reading`); `c` = `Board.conditional` if the ability states a condition, 0 for a cast
from elsewhere, else 1; `P` = 1 if `one_player` else `Board.opponents`; `nm` = `Board.names(narrowed)`;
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
`_bearer_side`, `_conditional`, `_record_facts`, `deaths._narrowing`, `ability_key`,
`life._unit_way`, `terms.site` / `decided`, `reads.settap_state`, `node_duration`, `counter_kind`,
`fixed_count`, `iter_static_defs`, `static_mode_tag`, `granted_target_taps`,
`names_attached_object`, `controller_side`; the number on `life_impact.uses` / `reading`,
`impact.timed`, `turns_out`, `sum_by_ability`, the `Board`'s `timed_takes`, `none_named`,
`mean_on`, `names`, `arrivals`, `conditional`. The lane `lanes/stax_and_tempo.py`'s `_tap_lanes` is
neither cloned nor called.

### The registry and the coverage words

The row `Family("taps", ...)` after protection, units TAPPED, KEPT_DOWN, ENTERED_TAPPED, figures
`theirs: tapped`, `theirs: kept down`, `theirs: entered tapped`. Words (links / cards / weight of
nonland play): `NONCREATURE_TAP` 6 / 6 / 0.031%; `OWN_TAP` 6 / 6 / 0.019%; `NO_ARRIVAL_INPUT` 5 / 5
/ 0.040%; `UNTAPPED_UNREAD` 5 / 5 / 0.028%; `STOLEN` 3 / 2 / 0.009%; `UNREAD_SIDE` 3 / 3 / 0.007%;
`SYMMETRIC` 1 / 1 / 0.002%; `UNREAD_OBJECT` 1 / 1 / 0.002%; `OPPONENT_DECIDES` 1 / 1 / 0.000%;
`GRANTED` 1 / 1 / 0.001%; `NARROWING_UNREAD` and `X_COUNT` on no whole link (X_COUNT leaves
Chandra's kept part alone unsized); `OWN_ENTRY_TAPPED` the yours part of Phyrexian Censor. Stated
readings: `AS_ONE CREATURES_ALONE TARGET_PLAYER ONE_STEP_FLOOR COUNTED_ONCE`.

### The census

182 cards hold a taps link; 152 gain a part (0.933% of nonland play weight; base classes 117
partly, 26 unread, 9 covered); TAPPED 143 cards, KEPT DOWN 53, ENTERED TAPPED 9; TAPPED measured
on limited for 19. Class moves: partly to covered 61, unread to covered 10, unread to partly 16:
71 cards, 0.639% newly covered; no card leaves covered.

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

None yet.

### Left out

Untaps (TS3, TS5); the card tapping itself; its own tapped entry (TS1); its own stun counters and
"doesn't untap"; detain; "can't attack or block"; the stolen bearer's control change; noncreature
taps and arrivals; granted taps; the three parse gaps (backlog).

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
   as it counts them), one opposing turn per own turn out (stated); it reads `impact.turns_out`,
   not the use machinery (which counts a replacement once).
8. Exclusive uses (modes, "tap or untap") read as if always chosen, never added.
9. "Target player" read as an opponent, one board; Juvenile Mist Dragon's "for each opponent ...
   that player controls", typed `TargetPlayer`, reads one board: an under-read on Commander.
10. Brawl and Commander stated (own timing; engine spreads and arrivals, rough).
11. No delivered share (G6's 0.95) is applied: the removal number's reading.
12. The lanes (`tap_down`, `tapper_engine`) are not switched; nothing the tuner reads reads this
    number.
13. The stolen bearer's control change is read by no number.
14. "Any number" read as one (a floor); X stun counters unsized.

### Merged (DATE)
