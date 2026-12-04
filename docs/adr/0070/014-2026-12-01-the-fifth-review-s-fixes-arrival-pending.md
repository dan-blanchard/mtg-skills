## Amendment, 2026-12-01: the fifth review's fixes (arrival pending)

Dan ruled on 2026-11-30 that arrival — the turn a card comes out — is to be fixed for all three
numbers in this branch, together with the use rate, and the removal floors re-fitted on the new
scale. The E29 measurement for it is running, and the use-rate path (E28 v5.1, `Board.use_grid`)
stays partway until arrival is built. Meanwhile the fifth review (`drafts/review-build-measured-3.md`,
"Fifth review") is fixed as follows:

1. **Unread counts.** A sweep sized by a count the board has no figure for (energy, cards exiled,
   lands destroyed this way) is a sweep at the measured share of a plain full sweep, not one kill
   (`Board.counted_sweep_share` 0.817; `counted_sweeps_measure.py`, `counted-sweeps-measure.txt`).
   - The figure comes from five cards with 200+ casts on the twenty-six sets, from 0.58 to 1.07 by
     card. It is limited's, carried to Brawl and Commander.
   - Such a sweep is a wipe where it reaches the line.
   - Counts the text floors are read at the floor (`DeathLink.counts` `floor:N`,
     `deaths._count_floor`): Essence Pulse's life gained before it, Swarmyard Massacre's two tokens.
   - Counts the board carries are read at the board's figure:
     - a sacrificed creature's power, at a creature's mean printed power (`Board.mean_power` from
       `power_at_most`): Fling, Heart-Piercer Manticore, Corpse Explosion;
     - a creature of yours it names, at your greatest power (Nibelheim Aflame);
     - the attacking creatures, at the card plus your others times the attack rate (Cleaving
       Skyrider).
   - The 50 cards are listed in `counted-sweeps.txt`.
2. **Tiers.** A tiered spell's tier is the mode of the link's own unit (`DeathLink.unit_index`):
   Cloud's Limit Break's Omnislash is cast at 2 + 4 + 2.79. All four tiered cards were checked.
3. **Bounds and X.**
   - "Power greater than target creature's power" (Fell the Mighty, `Power:GT:target`) is read
     above the least power among the creatures in play. There are n of them, the board's mean
     rounded, each drawn from `power_at_most`.
   - An X paid in mana is the mana you have on the cast turn (`Board.your_mana`) less the rest of
     the cost (`impact.with_x`): Wrath of the Skies' bound, Bane of the Living's and Flowstone
     Slide's -X/-X.
4. **Miracle and morph.** A miracle (CR 702.94a) is cast as it is drawn: an untimed sweep at the
   miracle cost, never above its hard cast (Terminus). A morph turned face up is an untimed sweep on
   the board and mana of the measured mean sweep turn (`impact._readings`).
5. **Summoning sickness** also reads the untap symbol (CR 107.6) and a crewed Vehicle's trigger on
   its own attack (CR 301.7, 702.122a).

Measured, not built:

- **M7.** The curve `1 - (1 - s)^k` fitted on the measured kinds, capped at 1, with flyer-only and
  the combat kinds left out:
  - k is 6.95 with kinds weighted equally and 6.62 weighted by castable games.
  - Held out, it errs 0.108, against the flat 0.9384's 0.051 and main's share's 0.253. The held-out
    kinds are all broad.
  - For a narrow kind it reads 0.30 at s 0.05 (a Wall kill), against the flat 0.94.
- **M8.** Single-target kills per castable game:

  | Delivery | Per castable game |
  |---|---|
  | Sorcery speed | 0.790 |
  | Instant or flash | 0.720 |
  | Enters trigger | 0.687 |

  The sorcery and instant figures are stable over the two halves of the sets; the enters-trigger
  figure is noisier (`m7_m8.py`, `m7-m8.txt`).
