## Amendment, 2026-12-01: the fourth review's fixes

The fourth review (`drafts/review-build-measured-3.md`, "Fourth review"; scripts and outputs in
`impact/review-build-3/`) found six misreads in the third round's build; each is fixed by
structure (`impact/sweep-cast-turns.txt` lists the 61 cost-feature sweeps, old and new):

1. **A sweep's cast turn reads its costs** (`links/cast_turn.py`, `sweep_cast_turn`), not its
   printed mana value: a reduction per creature on the battlefield
   (`commander_cost.read_self_discount`) is castable once the board's creatures bring it within
   your lands, never under its coloured symbols (CR 118.7a: Blasphemous Act on turn 5, 7.79 with
   the delay); suspend is cast from exile N turns after its suspend cost (CR 702.62a: Living End
   on turn 7, no delay); a tiered spell's tier, a kicker (CR 702.33a), the X a sweep needs ("If X
   is 5 or more": `DeathLink.x_needed`, the caster's choice and no condition) and a cheaper curve
   cost are the cost of the mode that sweeps; convoke, improvise, emerge, miracle, a trigger on
   being cycled or turned face up, and an ability activated from the hand take the measured mean
   sweep cast turn (`Board.mean_sweep_turn` 6.93, `sweep_turn_check.py`, `sweep-turn-check.txt`;
   held out 7.54).
2. **The cast turn is not rounded**: board and reach are read at the same fractional turn
   (`reach_at`; Wrath of God in Commander 7.79, was 7.98).
3. **The one-opponent edict rule** (decision 4) takes only a fixed, read count of one per
   opponent: an unread X or a fraction (Death Cloud, Pox, Restore Balance, Season of Loss) stays a
   wipe on the two-player boards.
4. **No mode share where every mode sweeps** (`DeathLink.every_mode_sweeps`: Fire Magic's tiers).
5. **A bound its player picks is read** (`:chosen`): "all but the one chosen" (Duneblast,
   `Not:chosen`) and an upper bound name every opposing creature, a lower bound every creature
   with power above 0 (Expel the Interlopers' chosen number, Fell the Mighty's target's power,
   Wrath of the Skies' energy bought with X); stated, the player's own creatures not weighed.
6. **An amount counted off something its controller pays or has** is read AT the count where
   the board carries it (`DeathLink.counts`, `mana_impact.count_on`, the one read the mana number
   uses; Dan's decisions of 2026-11-30): your Swamps as your lands at the cast turn times the
   stated basic-type share (Mutilate), half your creatures for a tribe (Olivia's Wrath,
   Thundercloud Shaman), devotion by its stated proxy, and domain and converge as the colours
   among your permanents (stated: the deck's colours, else the card's identity; Planar Despair,
   Radiant Flames). Where the board has no figure (energy, cards exiled, a sacrificed creature's
   power, counters it did not place, snow permanents, Gates; `DeathLink.counted_amount`) it is one
   kill at the unsized share, counted once, and no wipe (Territorial Aetherkite, Specter of
   Mortality; `impact/counted-sweeps.txt`). An X its player picks, a bite and a count of every
   creature are not such a count. Tetzimoc's prey counters are its own placements, read already
   (`own_counters`).
7. **Summoning sickness** (round 9): a creature card's activated ability with {T} in its cost
   (its own or one its own static gives it) and a trigger on its own attack wait a turn after the
   cast unless the card has haste (CR 302.6, 702.10b, 702.10c; `deaths.summoning_sick`,
   `has_haste`), in `impact.use_turns`' `wait`, which the removal number, `bodies` and the mana
   number all take; a noncreature permanent's {T} ability does not wait. 542 cards move
   (`impact/sickness-moves.txt`; Novablast Wurm 5.31 to 3.25 in Commander, Witch Hunter 3.08 to
   2.01; a haste creature's attack trigger in the mana number no longer waits: Goldspan Dragon
   2.85 to 3.27).
8. **Cards the replay data cannot see** (`end_turn_check.py`, `end-turn-check.txt`), listed apart
   in both standing checks: a card that ends the turn (Ultima: the log's end-of-turn snapshot is
   unchanged on 0.80 of its casts though 1.85 creatures a cast are logged killed outside combat;
   the read, destroy all artifacts and creatures, is right), and removal cast only in combat that
   destroys or deals damage (Knockout Blow: 1.18 killed in combat a cast, 0.10 counted; the log
   files those kills as combat kills); an exile in combat is seen (Elspeth's Smite 0.99).

Measured and not built (M5, `narrow_kinds.py`, `narrow-kinds.txt`): per game in which it could be
cast, every narrowing kind with pure single-mode cards on the twenty-six sets reads 0.84 to 1.12
of a plain kill except flying (0.33), blocking (0.11) and attacking-or-blocking (0.24), where
today's reading is 0.25 to 1.0. The model 1 - (1 - s)^k fitted on the odd thirteen sets runs k to
its bound (a narrowed kill is a plain kill); on the even thirteen its error is 0.167 against
today's 0.366 and equal to reading every narrowed kill as a plain kill, and it misses the flying
and combat-state kinds. Why Slagstorm reads under its measurement in limited
(`slagstorm_why.py`, `slagstorm-why.txt`): its casts came later (6.42 against rule C's 5.79) into
smaller creatures (0.93 of toughness 3 or less against the board's 0.80).

Against main (`impact/measured-values-diff-15-review.txt`, `impact/measured-values-rowcause.txt`):
Commander's removal row 4,711 to 4,765, wipe row 627 to 612; Brawl's 4,815 to 4,815 and 572 to
566; limited's 4,847 to 4,854 and 657 to 582.
