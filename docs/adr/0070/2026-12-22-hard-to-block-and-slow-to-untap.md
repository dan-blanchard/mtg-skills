## Amendment, 2026-12-22: hard to block, and slow to untap

A creature whose own body is hard to block reads the body design's stated evasion line, one
that does not untap during its untap step reads the share of a plain body that its plays show,
and one that untaps during each other player's untap step reads vigilance's rent. Quick pass,
rows B5b.1 to B5b.3 of `data/quick_pass.json`; nothing the tuner reads moves.

### The owner's decisions it builds
14, 74 and 75 (quick readings, marked), 88, 156, G448 and G474 (each partial kind at its own
blocked share).

### The facts
`reads.own_evasions` (`CantBeBlocked`, `...By`, `...ExceptBy`, `...ByMoreThan` on the card
itself, the static or a modification it hands itself; skulk, intimidate, fear, landwalk, shadow
and horsemanship; "not by creatures with greater power" among the power kinds; a filter nobody
counted, a colour, a toughness, artifact creatures or one phase left empty, is no kind and its
unit stays open, as does "by more than one creature"), `own_untap_units` (`CantUntap` on itself, and the triggers whose whole
effect is to untap it) and `untaps_each_step`, on `CreatureBody`. Menace has a rent of its own.

### The inputs
`data/evasion.json`, written by `impact/evasion/evasion_inputs.py` (counted over 26 sets, both
sides; no result column read): gamma by band of own turn, fitted on flying (less reach's part)
and menace, and each kind's `x` (always 0.959, condition 0.617, three or more 0.585, one quality
0.489, weak 0.332, strong 0.273, named (tokens or a subtype) read 0, landwalk 0.384 stated), and
the share a creature that does not untap still is (0.720). Every `x` is against this script's
plain body; another definition of it moves three or more, one quality and condition by 3 to 10
points.

### The readings
- B5b.1: each own turn, gamma x the greatest `x` of its evasions x the plain body's rent of its
  size, a source of its own ("evasion"). A flier or menace creature reads it on the attacks still
  blocked (the smaller of the two shares). A partial kind under a condition reads the board's
  condition value of its `x` (none of the two cards' conditions is one `having.py` counts).
  "Named" reads 0: the unit is covered, the figure and its status do not move. "By more than one
  creature" is no zero by decree (decision 159): learned, group "limits the opponent".
- B5b.2: the whole body times 0.720; entering tapped (B5.2) is then in the count.
- B5b.3: vigilance's rent where it prints none.

The fix round after review, over the played pool against the reviewed head, limited / Brawl /
Commander: 16 creature bodies move and no other family's figure but one protection (Hierophant
Bio-Titan, through its body's points). Greater power now read: Prehistoric Pet 11.31 to 12.20,
Ant-Man 6.53 to 7.04, Locke 10.28 to 11.09 (limited). The other thirteen read the weak kind's
corrected `x`, down by under 0.1 points (Questing Beast 17.08 to 17.01, Rust-Shield Rampager
13.90 to 13.83). A filter nobody counted and "by more than one creature" move no figure (they
read 0 before) and leave their units open.

### BEFORE ANYTHING READS THIS NUMBER
- HIGH for cheap creatures: on turns 1 and 2 the line gives a creature blocked as seldom as a
  flier 10.70 where the flier itself reads 9.61, so at one and two mana every kind but "strong"
  passes the flier of its size. Turns 1 to 3 take turns 4 to 6's gamma, which is fitted on the
  premium of a body's whole remaining worth and applied to one turn's rent; refitting it is the
  backlog's, before the refit.
- HIGH: "can't be blocked" (Bilbo, Luckwearer stands 1.7 above a flier of its size) and a
  condition (Haunting Figment above a flier too); shadow (its lost blocks unread); a creature
  that does not untap but has a dear way to untap. Nothing stands behind gamma on a result of
  play.
- LOW: Bombur and Grimgrin (a cheap untap); a group's evasion that includes the card itself
  (Tetsuko Umezawa, Marrow-Gnawer, Shadow Sliver, Serpent of Yawning Depths: unread); "except by
  creatures with flying" (Silhana Ledgewalker reads one quality's 0.489 where fliers count
  0.726); "except by six or more" (reads three or more's).
- NOTHING: evasion given to another creature, back faces, "can't be blocked unless all
  creatures block it", and "can block only creatures with flying" and "must be blocked" (learned
  kinds of the slice `read-and-priced`), "by more than one creature", a filter nobody counted,
  and Hazezon's desertwalk (not in phase's keywords, and nothing flags it).
- Haste's arrival-turn attack reads no evasion of its own.

## Merged (2026-12-22)

- The merge gate on `e7f7e0923` (on main `8c9cbc4ef`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 13879; boost 10935, mana 3445; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1268; arrivals 23 cards, 117 cells (changed word 1, gained a figure 17, lost a figure 22); boosts 666 cards, 1958 cells (changed status 46, changed word 308, gained a figure 199, lost a figure 5, moved 383); creature body 499 cards, 1497 cells (changed status 482, changed word 1, gained a figure 1, moved 498); graveyard 12 cards, 72 cells (gained a figure 12, lost a figure 12); life 1 cards, 6 cells (gained a figure 1, lost a figure 1); mana 88 cards, 54 cells (changed word 88, gained a figure 18); protection 16 cards, 114 cells (changed status 10, moved 16); second cast 3 cards, 15 cells (changed word 1, gained a figure 2, moved 1); cards whose readout raised: base 4, head 6 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (3411f8bd2a7e)
- CI's checks (run the way CI sees the machine): 9 suites done, 23963 tests passed (20485, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 66.4% (7,395), the land drop 0.3% (35), partly 29.2% (3,252), unread 4.1% (460), other 0.0% (0)
  - nonland, play-weighted: covered 69.5%, the land drop 1.8%, partly 25.4%, unread 3.3%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 70.0% (508), partly 25.3% (184), unread 3.3% (24), other 0.0% (0)
  - nonland: 123 cards changed class (0.49% of play weight); covered +118 (0.46%), -3 (0.03%)
  - lands: 2 cards changed class (0.03% of play weight); covered +2 (0.03%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Gated as one stack of six slices (B7's second half, B8's two parts, B5b, the misread links, read and priced): the figures above are the stack's. A separate check compared every figure of the played pool with the slice it came from: the stack is the sum of its slices. Read no longer, each on purpose but the last: Diamond Weapon and Fog Bank (damage prevented to the card itself: batch B9), Obosh and Goldnight Castigator (the parser drops whose damage: batch P), Attentive Skywarden, Toby, Beastie Befriender; Aquatic Alchemist by a missing rate, mended in the next stack.
