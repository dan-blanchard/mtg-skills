## Amendment, 2026-12-01: the eighth review's fixes

1. **A cost with {T} in it is at most one use a turn**, whatever else it asks (CR 107.5;
   `deaths.ability_use_kind`'s `other_cost_tap`, the other-cost class's rate with one use a used
   turn). Vona, Butcher of Magan ("{T}, Pay 7 life") limited / Commander: 0.323 / 0.527 → 0.280 /
   0.456, against the reviewer's hand 0.311 / 0.433.
2. **Grandeur's second copy is read on every board** (`Board.second_copy`): none in a singleton
   deck (CR 903.5b), else the share of games that see a second copy, measured on limited at
   0.029 for an uncommon (`second_copy.py`, `second-copy.txt`; rares 0.010, Skoa itself 0.024).
   Rarity is a printing's fact and the link has none, so the uncommon's, the larger, is used.
   Skoa, Embermage's grandeur link in limited falls from 0.42 a turn out to that share of it, and
   Korlash's mana likewise.
3. **The real-board tests are two-sided** around the computed values (Wrath of God 1.85–2.0,
   Vona 0.42–0.50, Karn's Sylex 3.6–4.0, Living End 0.95–1.15, Banisher Priest 0.80–0.87,
   Rampant Growth 2.75–3.05, Mind Stone 3.6–3.95).
4. **The figures as merged** (limited / Commander, on opponents' creatures): Wrath of God
   1.925 / 6.188; Murder 0.792 / 0.863; Living End 1.04 / 4.59; Blasphemous Act 1.99 / 6.43;
   Karn's Sylex 1.16 / 3.81; Vicious Rivalry 1.925 / 6.188; Lavamancer's Skill 0.66 / 1.11; the
   mana of Rampant Growth 2.90 / 4.15 and Mind Stone 3.78 / 4.84.
