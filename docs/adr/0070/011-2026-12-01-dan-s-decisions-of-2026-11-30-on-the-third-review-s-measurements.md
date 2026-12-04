## Amendment, 2026-12-01: Dan's decisions of 2026-11-30 on the third review's measurements

Dan ruled on the six questions the third review left (`drafts/review-build-measured-3.md`), from
the measurements of `impact/` (17Lands replays of twenty-six sets through the tidy tables, re-run
on the corrected tables of 2026-12-01, `strict_only` where turn order matters; no figure moved
but the other-condition share, 0.68 to 0.67):

1. **Per game, not per cast** (`per_game_casts.py`, `per-game-casts.txt`: of the games in which a
   card was in hand and castable, the share it was cast times its removals per cast). A bite
   counts as a plain kill (0.746 against 0.751 per castable game: `Board.timed_bite` 1.0). A
   fight takes its measured share of a plain kill (0.652 / 0.751 = 0.867, `timed_fight`). A
   narrowed timed kill keeps main's reading, the share of creatures it can hit (flyer-only 0.25
   measured, 0.21 read). The standing check moves to per castable game
   (`measured-values-tools/e15_per_game.py`, `e15-per-game.txt`: the number and the measurement
   each over its plain-kill group's mean), with the per-cast table beside it for one round. The
   cast share (0.795) is not built into every one-shot: it would rescale the floors, undecided.
2. **Conditions** (`cond_kinds.py`, `cond-kinds.txt`): 0.86 where the card's controller meets
   the condition (29 cards, 305,515 casts) and 0.67 where they do not (9 cards, 41,742 casts:
   thinly measured), in place of the stated 0.9 and 0.5 (superseded on 2026-12-02 by the one condition value, the amendment "one value for every condition").
3. **Sweeper timing, rule C**: a timed sweep is cast `timed_sweep_delay` (2.79 of your turns,
   limited's, carried unscaled to Brawl and Commander and stated there) after the turn it can
   first be, takes that turn's mean times the same-turn ratio (1.233), and counts in the games that
   reach that turn (`sweep-timing.txt`: on the twenty new sets the casts found 3.13 creatures and
   removed 1.63 a game; rule C reads 3.23 and 1.82). The threshold rule and its constant are gone.
4. **An edict on a board of one opponent** ("each opponent sacrifices a creature") is removal and
   no board wipe; with more than one opponent it is a wipe where it reaches the line
   (`labels.sweeps_for_a_row`, from `Board.opponents`).
5. **A modal spell with a sweep mode** is a timed sweep times the share of casts that take the
   sweep mode (`modal_sweeps.py`, `modal-sweeps.txt`: 0.747 cast-weighted over 18 cards); the card
   still takes the best of its modes.
6. **The six nontoken each-opponent edicts** (Accursed Marauder, Chain Devil, Danse Macabre, In the
   Pale Moonlight, Sins of the Father, Susurian Dirgecraft) stay under Commander's wipe line of two:
   the line decides.

Against main (`impact/measured-values-diff-13-review.txt`, causes in
`impact/measured-values-rowcause.txt`): Commander's removal row 4,711 to 4,776, wipe row 627 to
647; Brawl's 4,815 to 4,823 and 572 to 594 (75 each-opponent edicts leave by decision 4); limited's
4,847 to 4,863 and 657 to 612 (83 by decision 4).
