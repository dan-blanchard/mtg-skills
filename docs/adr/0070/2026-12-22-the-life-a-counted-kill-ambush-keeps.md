## Amendment, 2026-12-22: the life a counted-kill ambush keeps

A flash creature whose kill the removal number counts read nothing from the ambush. The run
M-F had measured these cards as a row of their own, kept as information (`data/flash_ambush.json`,
`info`, `K|ALL`: 592,707 seen copies, 138,751 arrivals while the opponent attacked, 1.18 life
kept each). Its **life kept** now reads that row, its own life kept per seen
copy (the MAIN rows' formula: each timing's share of seen copies, over the ids with no life link,
times the life kept per arrival at that timing): 0.355 per seen copy on limited. Brawl and Commander are carried on their own casts, as MAIN's are. Quick
pass (row `B10.1` of `data/quick_pass.json`). Its kills stay 0 with their word (never counted by
two numbers) and its creatures kept 0, inside the control's error. MAIN's other rules hold: a
life link of its own, a countering link or a star body reads nothing.

The protection family moves on one card with it: Hullbreaker Horror ("This spell can't be
countered"). `uncounterable_impact.kept` repeats each of a card's own numbers at the countered
share, kept as information and never added, so the new life line is repeated too (0.00535 on
limited); its points do not move.

### BEFORE ANYTHING READS THIS NUMBER

Row K was never re-derived. Its life errs HIGH where part of the life kept is the kill's own
work: a counted kill that never touches an attacker (Cathar Commando's, of an artifact or
enchantment) keeps less, and MAIN's small bodies keep 0.313, not 0.355. Its kills part, which
reads 0, errs LOW for a body whose counted kill is of an artifact and could kill a creature
too. One row for every size of body: no band.

## Merged (2026-12-22)

- The merge gate on `9e9076df6` (on main `f32f2024a`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 12248; body 5, boost 10935, death 8, draw 41, leave 21, mana 2, protection 2377; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 2083; boosts 1047 cards, 5226 cells (changed status 192, changed word 839, gained a figure 684, lost a figure 6, moved 239); card draw 29 cards, 57 cells (changed word 29, gained a figure 27); creature body 191 cards, 557 cells (changed status 191, lost a figure 1, moved 191); flash ambush 36 cards, 108 cells (changed word 36, gained a figure 36); mana 18 cards, 15 cells (changed word 18, gained a figure 15); protection 749 cards, 2137 cells (changed status 7, changed word 736, gained a figure 292, moved 8); removal 47 cards, 227 cells (changed word 14, gained a figure 46); second cast 14 cards, 96 cells (changed word 10, gained a figure 14); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (e1a050179bfe)
- CI's checks (run the way CI sees the machine): 9 suites done, 23755 tests passed (20277, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 62.9% (7,013), the land drop 0.3% (35), partly 32.1% (3,582), unread 4.6% (512), other 0.0% (0)
  - nonland, play-weighted: covered 66.5%, the land drop 1.8%, partly 27.8%, unread 3.9%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.6% (505), partly 25.8% (187), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.6%, partly 11.0%, unread 2.1%, other 0.0%
  - nonland: 236 cards changed class (1.30% of play weight); covered +228 (1.22%), -3 (0.03%)
  - lands: 1 cards changed class (0.02% of play weight); covered +1 (0.02%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Gated as one stack of six half batches (B6, B10, B7, B4's growth half, B5, B9): the figures above are the stack's. A separate check compared every figure of the played pool with the batch it came from: the stack is the sum of its batches. Three cards are read no longer, each on purpose: Case of the Locked Hothouse and Case of the Lost Witness (a dropped permission is said to be unread), Fire Lord Zuko (casts no file counts).
