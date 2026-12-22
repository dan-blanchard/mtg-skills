# The counted inputs of the ways to cast (slice ways-inputs, W-A)

A card can be cast in more than one way (a cost reduction, convoke or delve, a kicker or
offspring). This slice counts what a later slice needs to price those ways, and nothing
more: **no number, registry row or readout reads the file, and no figure moves.**

`data/ways_to_cast.json` (read by `links/ways_inputs.py`, which only opens it) is written by
a saved script outside the repo from 17Lands limited replays of every set but STX. COUNTS
ONLY: no game result is read. Each table's unit and population are in its `meta.tables`:

- by own turn: lands in play, your creatures, your artifacts (with and without artifact
  lands), your graveyard's cards (and its instants and sorceries), and per set the share with
  an artifact, enchantment or token (bargain);
- `off_colour`: per card with a kicker of another colour, the turns with its own lands that
  also have the extra lands AND the kicker's colour, counted jointly;
- `use_rate`: of the casts on which an extra mana cost could be paid (lands in play), the
  share that paid it, instants and sorceries by own turn (creatures as a control);
- `left_over`: the lands not spent on the turn's other casts, for casts of cards with no
  extra cost.

Two readings for whoever takes it up:

- **On instants and sorceries the lands rule reads high.** A cheap spell is mostly cast with
  what is left, so the bigger way is paid about half as often as its mana is in play (about a
  quarter on turn 4, about six in ten by turn 10). On kicked creatures the share is far higher,
  and over all casts the rule alone is already a little low there, so creatures get no factor.
- **A card listed twice in one turn is as many casts as copies left the hand** (G491): the listed
  count, or the hand before plus drawn and tutored, less discarded, less the hand after, whichever
  is smaller, and never below one. Of the doubled listings one copy left in 54.1% (one cast written
  twice, or a recast from the graveyard), two in 40.4% (two real casts) and none in 5.6%; of single
  listings two copies left in 0.0%. It holds in every table of the casts and for the instants and
  sorceries the graveyard takes.
- **A delved or convoked spell's `mana spent` is its PRINTED mana.** A Treasure Cruise on five
  lands shows 7.8 mana spent. No table here can say what such a cast really paid: a later check of
  convoke or delve uses casts and turns, never mana spent.

### BEFORE ANYTHING READS THIS NUMBER

It is no number yet. Read HIGH: `use_rate` on turns 1 to 3 takes turn 4's figure (no cell there
holds 2,000 casts); a turn's mana spent can hold another mana sink, which counts as a paid way (a
Clue's cost beside a cheap spell, most in MKM). Read LOW: `left_over` for a spell cast with mana
another card made. Read NOTHING: an `off_colour` turn with under 2,000 turns behind it (written 0);
Brawl and Commander (not counted).

## Merged (2026-12-22)

- The merge gate on `5227e8f75` (on main `e6ebecc18`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10981; boost 10981; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1059; boosts 497 cards, 1394 cells (changed status 5, changed word 375, gained a figure 255, lost a figure 2, moved 105); cost changes 40 cards, 0 cells (changed word 40); creature body 271 cards, 969 cells (changed status 178, changed word 30, gained a figure 149, moved 150); effect events 254 cards, 753 cells (changed word 21, gained a figure 163, moved 77); mana 5 cards, 0 cells (changed word 5); protection 5 cards, 27 cells (changed status 2, changed word 3, gained a figure 2, moved 2); second cast 4 cards, 30 cells (changed word 4, gained a figure 4); cards whose readout raised: base 6, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (85bb61af480c)
- CI's checks (run the way CI sees the machine): 9 suites done, 24203 tests passed (20725, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 68.6% (7,646), the land drop 0.3% (35), partly 27.2% (3,027), unread 3.9% (434), other 0.0% (0)
  - nonland, play-weighted: covered 71.3%, the land drop 1.8%, partly 23.7%, unread 3.2%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 71.9% (522), partly 23.6% (171), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 73.1% of play (7,681 of 11,142 cards)
  - PRICED (nonland): 60.1% of play (6,050 of 11,142 cards)
  - OWED (nonland): 2.6% of play (344 of 11,142 cards)
  - READ (lands): 87.6% of play (532 of 726 cards)
  - PRICED (lands): 83.2% of play (479 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 89.0% of play (5,375 of 6,832 cards)
  - limited: PRICED (nonland): 73.1% of play (4,187 of 6,832 cards)
  - limited: OWED (nonland): 4.8% of play (291 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (314 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (291 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 215 cards changed class (1.46% of play weight); covered +199 (1.40%), -3 (0.01%)
  - lands: 1 cards changed class (0.00% of play weight); covered +1 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Gated as one stack of seven slices (B6b, BB's back faces, B8c, the first sweep, the ways' counted inputs, bodies-2, the ledger): the figures above are the stack's. A separate check compared every figure of the played pool with the slice it came from: the stack is the sum of its slices. Read no longer, on purpose: Traitorous Blood (its pump lands on the stolen creature), Saurian Explorer and Svella, Ice Shaper (a permanent that taps for mana later is no filter).
