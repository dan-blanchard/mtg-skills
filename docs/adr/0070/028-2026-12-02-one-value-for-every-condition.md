## Amendment, 2026-12-02: one value for every condition

**The owner's rulings of 2026-12-02** (slice D). Every condition in every per-card number reads
ONE value, 0.70, whoever's the condition is: the controller's own (raid, kicker, bargain, "if
you do" after their own "you may"), another player's choice (a loss an opponent may decline,
`opponent_decides`), a state of the game, a count, a flip, a creature of yours given up. An
additional-cost condition reads the same value (the owner: apply the bar as written). A choice
the controller makes ("you may") is NOT a condition: an optional effect reads as unconditional.
The value MULTIPLIES the rest of the number, the `kill_level` of a timed kill included. That is
not exactly how it was measured: E39 measured removal against a kill's level by the cast's
timing, and the code multiplies by the flat level (the unit gap, under "What it replaced"). A
conditional repeatable link still counts once, under the count-once rule of 2026-11-29 (its
whitelist has no condition), so the value multiplies a single use. Only the card-draw number
weighs the arms of an "instead" or "otherwise" (R13): the arm the condition gives reads the
value and the other the rest. The mana and removal numbers never weigh them; they take the
better arm as each reads. Cabal Ritual reads 0.70 x 3 net mana a cast, where weighing would
give 2.4 (0.70 x 3 + 0.30 x 1), and Fatal Push likewise takes the better of its two arms.

**The measurement** (E39, `~/mtg/tuner-work/cause-graph/e39-conditions-pooled.md`; plan
`drafts/plan-e39-conditions-pooled.md` and its check; re-derived independently in
`drafts/review-e39.md`). The value is the share of an effect's unconditional yield that one
cast delivers when a stated condition gates it. It is counted per single cast from the hand on
the caster's own turn, not busy, as the yield over the family's own number for the same link
with every condition value at 1 (card draw: the amount times the measured unconditional share
of its shape; removal: the number at 1 times E31's level by the cast's timing). Pooled over the
conditional one-shot card-draw (draw, loot, tutor) and removal links of 47 card-sets on 26
limited sets, 639,595 casts: **0.696 by casts** (a ratio of sums; 95% bootstrap over card-sets
0.61 to 0.80; over sets, which share a control and players, 0.59 to 0.84), 0.751 by card-set;
re-derived at 0.694 on 46 card-sets. The file holds it rounded, 0.70, with the unrounded
figure, the interval, the weighting and the card-set count beside it. **Thin**: under 20
card-sets in a half (FIT 19, HELD 28), one card-set (DMU's Ghitu Amplifier) holds 11% of the
casts, the halves read 0.81 against 0.63 by casts (0.77 against 0.74 by card-set), and the value
lies between about 0.68 and 0.81 by which 2 to 14 card-sets are in. Status: measured on
limited's one-shot cast-delivered draws, loots and tutors. `draw_impact.input_status` marks it
carried for any other link except a one-shot move to hand a cast or the card's enters trigger
delivers: it marked every such link measured, a graveyard return included (Deliver Unto Evil),
though E39 left returns and digs out; since slice 2b only draws and library searches. It is **carried** to mana, token makers, repeatable and by-use links, a use on the
opponent's turn, a declined loss, a delayed amount, another player's choice to stop a draw, and
to Brawl and Commander. No family or group reached 20 card-sets in a half, so no split passed
the owner's bar: own against another's read 0.708 against 0.667 by casts (1.06 times), and 0.700
against 0.699 once the five card-sets whose group contradicts their text are moved.

**What it replaced.** The removal number's `Board.own_conditional` 0.86, `conditional` 0.67 and
`sacrifice_conditional` 0.768 were stated since 2026-12-01, first measured on a count since found
biased, and read divided by `kill_level`. They are now one field, `Board.conditional`, read from
`data/general_inputs.json` (`condition`, written by `impact/general_inputs.py` from E39's
`impact/e39/pooled.json`; no number typed into code). `_chance` no longer divides it by the
level, so a conditional timed kill reads its level times 0.70: 0.6405 a cast, where it read
0.86, 0.67 or 0.768. That leaves a unit gap. E39 measured the value against the number at 1
times E31's level by the cast's timing, 0.915 on a turn with no attack and 1.000 on an attack
turn, while the code multiplies the value by the flat `kill_level` 0.915. Over E39's 20
levelled removal card-sets the measured denominators are 1.050 times the number at 1 times
0.915 (`drafts/review-e39.md`, F4), so a conditional timed kill reads about 5% low, and a raid
card, whose condition holds only on attack turns, about 9% low. The standing check shows it:
the conditional group reads 0.923 of measured (below), an under-read of that size. It is left
as it is: a difference under about 1.5 times does not earn an input of its own (the owner's bar
for a measured input). Whether an attack-gated condition should read E31's attack-turn level of
1.000 is the owner's question. The file's `reads_rule` and `Board.conditional`'s comment
state the gap since slice 2b. The mana number's own / other pair is the same one field. The card-draw
number read `condition.own` 0.78, `condition.other` 0.498 and `condition.may` 0.90, each IN
PLACE OF the delivered share. These are now one `condition` entry the delivered share is
multiplied by (0.95 x 0.70 = 0.665 a card), and `condition.may` is deleted: an optional link
reads the delivered share alone. In an "if you don't", the controller's own optional link no
longer reads a value of its own, so it is weighed by the rest like any other (no card's number
moved by that). The link facts (`own_condition`, `gives_up`, `Branch.own`) stay as facts;
nothing reads them for a value. The slice's first commit (19c5f905) changed only two key names
in the file's `reads_rule` strings, and no number. Its file (sha256 b88c3bd5…) was written by
`impact/general_inputs.py` as it stood between the two commits: slice C's script with those two
strings renamed. No copy of that version was kept, so no saved script regenerates the file:
`impact/general_inputs.py.bak-slice-d` regenerates 85b29fb9's (18e2a829…), and the current
script regenerates f4c25d07's byte for byte (35f72644…, the digest the test pins). 19c5f905's
file differs from 85b29fb9's in those two strings alone.

**Before and after** (85b29fb9 against slice D; `impact/slice-d/pool.py` and `compare.py` over
the 32,573 Commander-legal cards, one per oracle id). Cards that move by more than 5% / 10% /
25%:

| number | limited | Brawl | Commander | direction |
|---|---|---|---|---|
| `impact` theirs | 132 / 118 / 43 (294 move) | 131 / 117 / 43 | 133 / 117 / 42 | an own condition down (-25.5% levelled, -18.6% not); a creature given up down (-16.6% / -8.9%); another's condition and a declined loss +4.5% unlevelled, -4.4% levelled |
| `impact` yours | 102 / 83 / 0 (245 move) | 103 / 82 / 0 | 103 / 84 / 0 | the same ratios, unlevelled |
| `mana_made` | 11 / 11 / 0 (117 move) | 11 / 11 / 0 | 11 / 11 / 0 | own -18.6% (11 cards), another's +4.5% |
| `bodies` | 0 | 0 | 0 | reads no condition |
| `cards_gained` | 1,473 / 950 / 611 (1,503 move) | 1,471 / 946 / 611 | 1,473 / 948 / 611 | another's +33.6% (0.4977 to 0.665), an option +5.6% (0.90 to 0.95), own -14.7% (0.78 to 0.665); an "instead" or "otherwise" rest arm -40.3% after another's condition, +36.4% after an own one |

Every mover carries a condition, an option or a weighed branch (no fault). The removal row
(`Board.removal_line`): limited gains Raka Sanctuary; Brawl gains Raka Sanctuary and Clockwork
Hydra; Commander loses Ambulatory Edifice, Embersmith, Ruthless Sniper, Voldaren Ambusher and
Wolf in _____ Clothing. The wipe row (`Board.wipe_line`): limited and Commander lose Oros, the
Avenger; Brawl gains Arcbond, Ashling the Pilgrim and The First Eruption. Embersmith, Ruthless
Sniper and Oros, the Avenger leave their rows because of the count-once rule, not because of the
value: each is a repeatable trigger by its text, read as one use because its link is
conditional. Against measured play the standing checks pass. The removal number over measured,
per seen copy, moves from 1.144 (85b29fb9, `impact/standing-checks-85b29fb9.txt`; main
57679109's is 1.145, the figure `standing-checks-f4c25d07.txt` prints beside 0.923) to 0.923
for its 27 conditional card-sets (measured 0.519), the unit gap's under-read, 0.889 to 0.876 for the sweep group and 1.063
to 1.043 for the modal or multi group; its rank agreement on the twenty new sets goes 0.488 to
0.501 (main 0.477). The card-draw number's fit (`draw_check.py`, 756 rows; `slice-c/fit.py`):
mean absolute log error +0.0003 (-0.0084 to +0.0087), rank agreement -0.004 (-0.020 to +0.011),
rows off by more than two times 199 to 206; the one-shot rows do not move.

**Leads, not built** (each in the backlog). Additional-cost conditions read 0.55 on their five
card-sets (kicker, bargain; all in the HELD half) against 0.76 for the rest. A split by what a
condition asks ("after an action" 0.82 against an added cost 0.55) is the one the data hints
at; whose it is turned out a poor guide. Token makers' conditions are not read at all
(`BodyLink` carries none). Some card-sets E39 found in the wrong group. The slice's review
(`drafts/review-slice-d.md`) found the code does what the rulings say and left limits for the
next slices, none fixed here: the unit gap above; a mode the controller picks as a permanent
enters still read as a condition (the Siege cycle); another player's "unless" on a damage,
fight or shrink route never read (Blazing Salvo); another player's choice between two outcomes
read at 0.70 on both arms (Tell Me What You See); no condition read on a static play off the top
of a library (The Lunar Whale); a condition every counted cast meets, "if you cast it from your
hand", still read at 0.70 (Coal Stoker); and returns marked measured.
