## Amendment, 2026-12-01: the seventh review's fixes (arrival read by real cards)

1. **An instant or sorcery reads the instant-or-sorcery row.** `stays_as` now gives `spell`. Its
   stay is read on the noncreature curve, as before. Effects, limited / Commander:
   - Wrath of God 1.955 / 6.497 (it had read 1.747 / 5.703; superseded by item 8's sweep row:
     1.925 / 6.188);
   - Murder 0.763 (superseded by item 8's removal row: 0.792);
   - Rampant Growth 2.90.

   Checks b and c now take each card's class from `stays_as`.
2. **A stock a cost spends (life, lands) is counted from each arrival turn.**
   `impact.arrival_profiles` and `supply_over`. Vona on the Commander board 0.001 → 0.53 (0.456 since a {T} in any cost is one use a turn: the
   eighth review's amendment). The rest
   of Vona's fall from main's 2.84 is the use rate.
3. **An X in an activated ability is paid on the turn after the card arrives**, against the
   ability's other mana only. Karn's Sylex 0.009 → 3.81.
   - An X paid in life (Vicious Rivalry) is picked to fit, as the number reads a picked X:
     1.955 in limited against 1.79 measured per seen copy (1.925 on item 8's sweep row).
4. **Brawl's and Commander's mana value 0, 7+ and adventure rows come from the model**
   (`e29_board_tables.py`):
   - the model's own row, its nearest row for a mana value it lacks, its instant-or-sorcery row for
     adventure faces;
   - marked `modelled_notes`, with the known weakness (cost-reduced cards) in the JSON;
   - with E29 v1.2 the model's 7+ and 0 rows are its own: a Commander 7-drop is cast 0.825 as a
     creature, 0.785 as another permanent and 0.788 as an instant or sorcery, about as often as a
     6-drop.
5. **A shifted first castable turn.** The hold belongs to the card's own class and cost; the shift
   moves the turn it is counted from.
   - Suspend reads its suspend cost's row with the cast N turns later (`DeathLink.cast_shift`).
     Living End limited 1.23, Commander 5.51 (row 4 shifted 3; superseded by item 8's sweep row:
     1.04 / 4.59).
   - Blasphemous Act keeps the board-discounted castable turn as its row (fair, by the review):
     1.91 / 6.72 (superseded by item 8's sweep row: 1.99 / 6.43).
6. **A {T} in the cost is at most one use a turn** (CR 107.5): no uses-on-a-used-turn factor for
   `tap_*` and `mana_tap`.
   - An ability an Aura or Equipment gives its host takes its cost's use rate. A creature host
     waits out summoning sickness (`deaths._granted_use`).
   - Lavamancer's Skill 0.66 / 1.11.
   - What keeps the old reading: X abilities and loyalty abilities, because E28's population left
     them out (loyalty is one a turn by CR 606.3 on the walker's schedule). So does the one land
     (Desert), whose tap is its mana: untested.
7. **Tests.** Real-board tests on real cards go through `impact` and `mana_made` for each class
   (`test_links_arrival.py`). The mechanics suites stay on curve.
8. **Removal spells and sweeps read E29 v1.2's own rows**, chosen by structure
   (`impact.spell_class`):
   - A timed creature sweep reads `sweep`.
   - A single-target removal of a creature reads `removal`. Fixed-size damage is excluded, because
     E29 left it out of its removal population: it is also aimed at players.
   - Any other instant or sorcery reads the spell class.
   - A creature's removal enters trigger reads its creature's row. E29 v1.2 measured those
     creatures held longer than other creatures (1.41 / 1.53 / 1.15 turns at mana value 2 / 3 / 4,
     against 0.80 / 0.86 / 0.79); this is recorded, not built.
   - Limited's removal row casts 0.79 / 0.79 / 0.79 / 0.75 / 0.75 / 0.65 at mana value 1 to 6.
