## Amendment, 2026-12-19: the quick pass: one-shot mana and sweeps

Two quick-pass readings for two words that were unsized, with no new figure. Row Q5.4 reads the
one-shot mana a permanent adds (`mana_use.ONE_SHOT`) as a ritual: at the ritual's measured pooled
share. Row Q5.5 reads, on Brawl and Commander, a sweep of the opponents' artifacts, enchantments or
lands (`noncreature_impact.SWEEP_UNSIZED`, family `leave`) off the board's own count of them, with
the new word `SWEEP_QUICK`. Read by nothing the tuner uses; NOT SCORED.

### The decisions it builds on

13 and 14 (own timing, carried worth), 25, 74, 75 and 88 (the quick pass; the coordinator's (a)s),
G303 and Q5's section 9, G291 and G296 (through `admits`), G323 (the six odd offers, each (a)).
Reading a permanent's one-shot mana as a ritual is the coordinator's quick-pass pick (G323 item 1,
under decisions 13, 74, 75 and 88), not the owner's: decision 68's words cover a land untap only.

### The units

Q5.4: mana that had a use, per seen copy. Q5.5: opposing permanents removed (events, by kind).

### The formulas

Q5.4: `sum_t u_t * min(net, R) * s_r(t)`; `u_t` the uses on own turn t (`mana_impact.link_mana`'s own
timing), `net` = `ManaLink.net` (the amount less the ability's own mana), `R` = `read_to_net` (2; the
third net mana and beyond `RITUAL_BEYOND`), `s_r(t)` the pooled ritual share of turn t clamped to the
table (`data/mana_use_share.json`, `tokens_and_rituals.rituals.cells`). Admitted: a fixed amount, front
face, delivered by a trigger of `ONCE_TRIGGERS` (`triggered:enters`, `triggered:counter_added`,
`triggered:phase`; not `delayed`: a spell's "whenever ..., add" repeats, G337 F1) or an `activated` ability with `spends_itself`, whose condition
`quick_pass.admits`.
Q5.5: one use on own turn t takes `B_k(t) / opponents` of each kind on one opponent's board,
`B_k` = `Board.their_permanents({type}, t)`; times the use's chance and the boards it reaches; summed
over the uses. Artifact and enchantment creatures are inside `B_k`; the creatures part reads 0.

| input | what | read by | file / key | limited | Brawl / Commander |
|---|---|---|---|---|---|
| `s_r(t)`, `R` | ritual share by own turn | `_RitualShares` | `mana_use_share.json` `tokens_and_rituals.rituals` | measured, pooled | carried |
| `u_t` | uses by turn | `mana_impact.link_mana` | the board | as the family | as the family |
| `B_k(t)` | opponents' permanents of kind k | `Board.their_permanents` | `impact.py` BRAWL / COMMANDER | not read (the supply) | measured on the engine's games |
| row | mark, direction | `quick_pass.row_for` | `data/quick_pass.json` Q5.4, Q5.5 | quick pass | quick pass |

### The rules

CR 714.2b (a chapter triggers as its lore counter is put on), CR 505.4 (the lore counter is put on in
the active player's precombat main phase), CR 106.4 (mana empties at the end of each step), CR 605.1a
(a mana ability; not a loyalty ability), CR 111.10a (a Treasure's own ability), CR 702.96a (overload).

### The row ids and words

Q5.4 (word `ONE_SHOT`), Q5.5 (word `SWEEP_UNSIZED`; new word `SWEEP_QUICK`).

### The census (PREDICTED; the gate confirms)

Q5.4: 18 played nonland cards (0.115% of nonland play weight); Q5.5: 17 (0.223%). NONLAND covered 5,456
(56.419%) -> 5,477 (56.683%), +21 cards, +0.264 points (predicted); 29 by a quick-pass reading; LANDS
+0. Census rerun on this build equals the plan's (`census.txt`, `census_rows.txt`). After the fix round
(below) the coverage recount (`fix1-coverage.txt`, the builder's `rows.py` and `predict.py`) is the
same +21 cards, +0.264 points, no card lost, and 28 by a quick-pass reading (was 29). Druid of
Purification is one of the 21 on phase's misparse (item 10 below): the batch's gain without it is +20
nonland cards.

### The hand examples

Burning-Tree Emissary 1.634778 / 1.414689 / 1.446492 (limited / Brawl / Commander); Goldhound 0.648340 /
0.607643 / 0.622545; The Legend of Roku 0.643316 / 0.542408 / 0.601794; Vandalblast (overload) Brawl
0.164210, Commander 1.614241; Armageddon 2.712523 / 9.415405; Shatterstorm 0.182552 / 1.708067.

### BEFORE ANYTHING READS THIS NUMBER

1. The ritual share was measured on spells its player chose to cast: a trigger that fires regardless
   reads high, a held ability low.
2. A creature that sacrifices itself reads its mana beside its body's full presence, two units never
   added (G323 item 2; the body given up is not priced, HIGH).
3. The sweep's board count holds tokens and artifact or enchantment creatures; the creatures part is 0
   on Brawl and Commander and its events sit in the kinds. It reads HIGH against limited's nontoken
   supply.
4. The board counts are the engine's AI games.
5. Your side of a symmetric sweep is unsized, so a symmetric sweep's net is unread (never netted).
6. A planeswalker, battle, narrowed or repeating sweep, and a sweep that lets each player keep a
   choice (`ChooseAndSacrificeRest`: Planetary Annihilation, Limited Resources, Natural Balance), stays
   unsized.
7. About 20 repeatable mana abilities the link reads once keep the word ONE_SHOT (G323 item 5).
8. Kind (3), a tax on the opponents' casts of a union of card types (Aura of Silence, Dovin, Hand of
   Control), is left out for its own order after Q5c merges (G323 item 4).
9. `test_links_one_shot_mana_and_sweeps`'s back-face guard has no snapshot card: its mutation survives
   (backlog).

10. Druid of Purification is read on phase's `DestroyAll` misparse of "each player may choose one"
    (G337.3): the batch's gain without it is +20 nonland cards.
11. Triggers are 83% of the read cards' weight: by weight the reading more likely errs HIGH.
12. A chapter or phase trigger is read on the card's cast-turn uses; the delay to the chapter and the
    permanent lasting to it are unread (HIGH; 5 played cards, 0.036%).
13. Restricted mana whose link records no restriction (Jeweled Lotus, Niko Defies Destiny) and a
    "Discard your hand" cost (Lion's Eye Diamond, Diamond Lion) are read as free (unplayed, HIGH).
14. On Brawl and Commander five played sweeps that also take creatures gain an "alternative" part
    (Ajani, Death Begets Life, Everything Comes to Dust, Nevinyrral's Disk, Ultima), never added;
    `uncounterable_impact.kept` repeats a leave part as INFO (Obliterate).

### The fix round (G337)

The review (`drafts/review-quick-pass-5b.md`) read 96 cards from text, 84 right. Done: F1 `delayed`
leaves `mana_use.ONCE_TRIGGERS` (a spell's "whenever ..., add" repeats; over the whole card data
Pyre Rhymer // Molten Tide, Reckless Blaze and the plane Selesnya Loft Gardens lose their figure);
F2 `noncreature_impact._board_sweep` refuses `ChooseAndSacrificeRest` (Planetary Annihilation, Limited
Resources, Natural Balance lose their Brawl and Commander figure; Planetary Annihilation read 8.86
lands on Commander); F5 three real-card tests for the counted (Glittering Stockpile), repeating-sweep
(Decree of Annihilation) and narrowed-kind (Ruination) guards, each killed by its mutation
(`fix1-mutations.txt`); T1 the rows' `decision` fields (G323.1, 2, 5, 6; G323.3) and the 68 entry
above; T2 this list. F3 is (a): Druid of Purification stays read, covered on a misparse, its own
`misparsed_shapes` slice (backlog). F4 ("an opponent lost life this turn": Famished Foragers,
Flamecache Gecko) is checked at the stack, not here. The census after the round moves only mana
(Pyre Rhymer // Molten Tide, three boards) and removal (Planetary Annihilation, Brawl and Commander).

### Merged (DATE)

(the merger fills this in)
