## Amendment, 2026-12-18: the mill events

Some cards mill a library: yours, the opponents', each player's or a target player's. No number
counted it. A new link family, `mill` (`links/mill.py`: `MillLink`, `card_mill_links`, facts only),
and one EVENTS number, `mill_impact.cards_milled(card, board)`, CARDS MILLED per seen copy over a
game: yours and the opponents' parts never added, and a target player's mill aimed at your own
beside as information. No worth; nothing the tuner reads reads it.

### The owner's decisions it builds

76 (events first, both sides; an opponent's mill counts); 64 and 67 (the precedents: blinks, taps);
13 (a borrowed figure is unsized); 14 (own timing, carried worth); 25 (a part's status); G255 (the
eight offers, all (a)); G260 (a mill in an ability the card hands out is unsized).

### The facts (MillLink)

`side` (yours, theirs, each, target_player), `one_player`, `count`, `how_many` (fixed, X, half,
counted), `replacement`, `then_takes`, `conditional`, `granted`, `opponent_decides`, `unit`,
`ability`, `back_face`, `delivery`, and the record and use facts by name as `taps.TapLink`'s.

| rule | what it says here |
|---|---|
| 701.17a | the player named mills their own library (the sides) |
| 701.17b | as many as possible: no library cap here |
| 701.17c | milled cards are found in the graveyard (`then_takes`) |
| 701.25a | surveil is a look and a choice: no link |
| 614.1a | "instead" is a replacement: unsized |
| 107.3a | X chosen as cast: unsized |
| 802.2a | a defending player is one player (`one_player`) |

### Built from the shared reads, extended, never cloned

`reads.mill_reaches_you`, `mill_reaches_opponent`, `effect_player_reach`, `milled_set`,
`fixed_count`, `chosen_x_sign`, `ref_qty_tag`, `iter_typed_nodes`, `memo_on`, `ability_cost`;
`boosts._record_facts`, `boosts._with_use_facts`; `taps._stated_condition`, `taps._decided`;
`life._unit_way`, `deaths.ability_key`. G260 parameterised one walk: `reads.granted_effect_nodes(node,
matches)` returns the matching nodes inside an ability the card grants; `granted_target_taps` is a
thin call of it (unchanged results) and `granted_mills` the new one.

### The registry and the coverage words

The unit `MILLED = "cards milled"`; the row `Family("mill", ...)` after `taps`; three parts
(`yours`, `theirs`, `yours, if aimed at your own`), a link's coverage value the larger of its parts.
Words: X_COUNT, COUNTED_AMOUNT, HALF_LIBRARY, REPLACEMENT, UNREAD_SIDE, OPPONENT_DECIDES, GRANTED,
TARGET_PLAYER, COUNTED_ONCE.

### The census

Predicted (`impact/mill/plan/predict.txt`): a figure on 234 nonland cards and 8 lands on each
board; unsized: counted 23 nonland, half library 8, replacement 6, another player decides 2, X 2;
new covered: nonland 82 (0.561%), lands 4. Built: 242 cards with a nonzero mill figure on each
board (after G260; 244 before it, the two extra being Mole Man, Moloid Master's token and Jace,
Vryn's Prodigy's emblem); `boosts` moves for Kagha, Shadow Archdruid alone. Census file:
`impact/mill/census.txt`.

### Hand values

`impact/mill/plan/hand.txt` (limited / Brawl / Commander): Acolyte of Affliction 1.5771 / 1.1571 /
1.2538; Stitcher's Supplier 4.1509 / 3.8911 / 4.4160; Dredger's Insight 3.3198 / 3.1310 / 3.2686;
Overwhelmed Apprentice 1.8033 / 1.6857 / 5.1304; Maddening Cacophony 6.2581 / 4.9056 / 16.4208;
Ruin Crab 5.2952 / 4.6639 / 11.0559; Glimpse the Unthinkable (theirs = aimed) 7.8226 / 6.1320 /
6.8420; Breach the Multiverse yours 5.2645 / 4.5496 / 6.4457, theirs 5.2645 / 4.5496 / 19.3370;
Syr Konrad, the Grim yours 0.3274 / 0.3627 / 0.4229, theirs 0.3274 / 0.3627 / 1.2688.

### Left out

Surveil and a look (the draws family's); a cost's mill; X, counted amounts, half a library and
replacements (unsized); worth; granted abilities (unsized, G260).

### BEFORE ANYTHING READS THIS NUMBER

1. EVENTS, NO WORTH: a mill's worth is read by other cards (a graveyard's readers, an empty
   library: CR 121.4, 704.5b); none is counted.
2. NO LIBRARY CAP (CR 701.17b; G255 (8)): Glimpse the Unthinkable's ten, Archive Trap's 13 and
   every repeat read as if the library holds them: an upper end, most on limited.
3. A TARGET PLAYER'S MILL is read as ONE OPPONENT's, stated (G255 (5)); the same figure beside as
   "yours, if aimed at your own", information, never added.
4. A trigger on an event no board rates counts ONCE (stated, COUNTED_ONCE), and so does a
   conditional repeat; a condition reads `Board.conditional` (stated).
5. Brawl and Commander: own timing, stated; nothing measured there.
6. A mill feeding a selection counts every card milled (G255 (1)); the card taken is the draws or
   enters family's: never net them.
7. A mill another player decides (Combustible Gearhulk, Palantir of Orthanc) is unsized.
8. THE NEW LINKS MOVE ONE CARD'S BOOST READING: Kagha, Shadow Archdruid's attack-trigger deathtouch
   now sits beside another family's link (`trick_impact.other_families` reads the registry at call
   time): MIXED, 0 (was 0.3287 / 0.2828 / 0.2987); K.trig keeps no hand-valued card in the
   snapshot (offer 8.1; the tap events' precedent).
9. A step trigger "at the beginning of each player's upkeep, that player mills" reads both sides
   as a target player's (one library a use): no played card seen; disclosed.
10. A mill in an ability the card hands out (a created token's, an emblem's, a granted trigger or
    activated ability) is unsized with GRANTED, never the card's own mill (G260): Mole Man,
    Moloid Master and Jace, Vryn's Prodigy read 0. The same holds for a static's grant
    (Phenax, Screeching Sliver, Stern Mentor, Imperious Mindbreaker; CR 113.1a "has / have").
11. READINGS BELOW THE CARD: a mill that repeats on a condition ("repeat this process":
    Grindstone, Sphinx's Tutelage, Grist, the Hunger Tide) is read as ONE pass, and "any number
    of target players" (Tinybones Joins Up) as ONE library: both undercount.
12. A mill whose player is the controller of the TRIGGER EVENT's object, with no target chosen
    ("that permanent's controller mills": Mesmeric Orb) is unsized with EVENT_PLAYER ("the
    mill's player is the event's (whose library is not read)"): the typed recipient
    `ParentTargetController` with no instruction in front of it, in its `sub_ability` chain's
    ancestry, carrying a target (`links/mill.py` alone). It is neither yours nor an
    opponent's scope (every player's permanents untap, CR 701.17a, so Mesmeric Orb is mostly
    your own mill). Where an instruction of the ability targets the object ("Counter target
    spell. Its controller mills three cards": Didn't Say Please, Thought Collapse) the miller
    is the controller of a targeted object and reads THEIRS, stated as a target player does
    (G266). The shared read `reads.mill_reaches_you` still returns False for the
    recipient and is not changed here: the lanes, `need_reads` and `_tuner.curve_cap` read it,
    so a fix is a scored slice of its own (backlog). Tibalt's Trickery keeps its
    counted-amount zero and word.

## Merged (2026-12-19)

- The merge gate on `4bcdb4a08` (on main `1493a2b55`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 0; none; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 590; boosts 1 cards, 3 cells (changed word 1, lost a figure 1); mill 590 cards, 1875 cells (changed word 111, gained a figure 483); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (526760551ae2)
- CI's checks (run the way CI sees the machine): 9 suites done, 22191 tests passed (18713, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 44.7% (4,980), the land drop 0.3% (30), partly 46.7% (5,203), unread 8.3% (929), other 0.0% (0)
  - nonland, play-weighted: covered 50.6%, the land drop 1.7%, partly 39.7%, unread 8.0%, other 0.0%
  - lands, cards (726): covered 1.2% (9), the land drop 65.8% (478), partly 29.2% (212), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 0.9%, the land drop 83.1%, partly 13.8%, unread 2.1%, other 0.0%
  - nonland: 102 cards changed class (0.64% of play weight); covered +81 (0.54%), -0 (0.00%)
  - lands: 4 cards changed class (0.10% of play weight); covered +4 (0.10%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- The gate's coverage (nonland +81 cards, 0.54%) is one card under the plan's 82 (0.561%): a mill whose player an event names with no target (Mesmeric Orb) reads unsized since the review (the coordinator's G264, G266).
