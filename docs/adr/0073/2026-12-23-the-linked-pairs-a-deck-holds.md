## Amendment, 2026-12-23: the linked pairs a deck holds

The owner's decision 205; the fit track's item F2. COUNTS ONLY: no worth, nothing the tuner, a lane, a label or the
coverage meter reads. Unscored.

### What is counted

A kind of pairing is worth something only when both halves are in the deck. `links/pairs.py`'s `linked_pairs(deck)`
(the main deck and the commanders, one record a copy, never the sideboard: in limited that is the whole unused pool)
counts, for each of the fifteen kinds of `data/fit_kinds.json`, over the lists `wants.kind_lists` puts each copy in. A
LIST is one thing wanted (Elves, Bats):

- inside one list, W copies want, S supply and B do both, and the pairs are `W x S - B`: a copy never pairs with itself;
- a card that wants is not listed as a supplier of the same list in any of the fourteen kinds (0 of 3,349 names; the
  pairing test's lists the same), so B is 0 there and copies of one payoff never pair with each other: two Dwynen's
  Elites are 0 pairs, though in play they feed each other. Only the clash has copies on both sides;
- a kind's pairs are the sum over its lists, so a copy in two lists is counted in each, and the same two cards can make
  two pairs (Frantic Firebolt beside Candy Grapple: "cards" and "instants and sorceries" in the graveyard);
- the clash has one list a legendary name, both sides, so n copies read `n x (n - 1)` and names add up; a two-faced
  card is spelled by its front face;
- a changeling supplies every creature type the deck wants but a type it wants itself (CR 702.73a). No real card both
  is a changeling and wants a type today, so that exception is tested on made-up lists.

Beside the pairs, each kind carries the copies that want and that supply in any of its lists, each copy once, and WHO
FEEDS WHOM: for every list a payoff here wants, its payoffs and its suppliers by name with their copies (the sentence
"six cards here gain life for it"). A supplier of a list nobody wants is counted among the suppliers and named nowhere.

One card's difference (the deck with it less the deck without one copy of it) is every pair it is in, as payoff or as
supplier. So the copies' differences add up to TWICE the deck's pairs and are not to be summed; a legendary's second
copy reads 2, its third 4.

### What is not counted

- Games: not how often both halves are drawn, seen or cast together.
- Hands and tutors: a card that finds a supplier is no supplier.
- How much one card supplies: a card that makes three tokens counts as one, as a card that makes one does.
- Worth: a pair of one kind is worth nothing here; its worth is F4's, learned from games.

### BEFORE ANYTHING READS THIS NUMBER

- The lists' own faults ("the wants and the supplies", under the same heading) are carried whole.
- THE SEARCHERS. The pairing test kept 77 names out of both halves on purpose: a partner fetched from the library is
  never "seen" by the replay data, so a payoff that searches reads falsely low. This module lists them. At the test's
  worths the module's pairs are worth .087 points a deck more than the test's lists give, over half a point in 195 of
  3,600 decks, at most 4.29. Whoever multiplies the pairs by a worth says whether the worth is carried to them, and
  counts the average deck's pairs with the same lists.
- The test had no commanders: how often both halves of a pair are seen is not a commander's.

### The check

`impact/fit-pairs/known.py` (outside the repo; output `known.txt`), on 300 decks of each of the pairing test's twelve
sets (one real game in ten, seed 20261223; the decks' cards and copies only): with the test's frozen lists put in
`kind_lists`' place, the module's pairs by kind equal the query's on every one of the 54,000 deck-kind cells.

With the module's own lists the mean pairs a deck move by -1.8% to +5.8% of the frozen lists' (largest: instants and
sorceries +0.29 on 5.06, creatures there +0.27 on 9.61, graveyard counted +0.22 on 4.26). The 18 cards that the wants'
check named explain little of it. Most comes from cards the frozen lists never read: the test left the searchers out,
and the module lists them. With both groups read as the frozen lists have them, no cell differs.

## Merged (2026-12-23)

- The merge gate on `3d80934e61048c1112a76b6dec2b0e97d8231eae` (on main `ae478989f`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 190 cards; events on 8 cards; removal_row on 3 cards; theirs on 6 cards; yours on 9 cards; need pages (Commander board): 311 in order, 316 in values, 0 needs on one side only; need pages (Historic Brawl board): 185 in order, 189 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 190, events 8, mana 38, removal_row 3, theirs 6, yours 9
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 17913; body 2860, boost 52, death 6267, draw 8103, labels (link facts under a label only) 1257, leave 9808, mana 38; loose or errored: 0
  - LINK VALUES: cards differing 214; body 176, mana 38; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1606; arrivals 14 cards, 36 cells (changed word 10, gained a figure 4, lost a figure 4, moved 1); bodies made (no token) 2 cards, 0 cells (changed word 2); boosts 69 cards, 239 cells (changed word 50, gained a figure 9, lost a figure 17, moved 16); card draw 150 cards, 483 cells (changed word 1, gained a figure 138, lost a figure 21, moved 3); cost changes 4 cards, 0 cells (changed word 4); creature body 3 cards, 9 cells (changed status 3, moved 3); creature tokens' bodies 72 cards, 221 cells (changed word 12, gained a figure 6, lost a figure 18, moved 50); creatures taken 1 cards, 9 cells (lost a figure 1); effect events 18 cards, 51 cells (changed word 1, gained a figure 1, lost a figure 14, moved 2); flash ambush 1 cards, 6 cells (moved 1); graveyard 3 cards, 12 cells (gained a figure 1, lost a figure 3); life 889 cards, 2451 cells (changed status 498, changed word 373, gained a figure 17, lost a figure 365, moved 402); mana 38 cards, 114 cells (changed status 7, gained a figure 31, moved 7); mill 36 cards, 108 cells (changed word 2, gained a figure 34, lost a figure 2); protection 1 cards, 0 cells (changed word 1); removal 238 cards, 715 cells (changed word 227, gained a figure 4, lost a figure 209, moved 18); second cast 13 cards, 39 cells (changed word 1, gained a figure 4, lost a figure 5, moved 4); tokens 193 cards, 561 cells (gained a figure 6, lost a figure 18, moved 172); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 311; per-card values changed 316; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 185; per-card values changed 189; commanders' need lists differ False
  - source stamp: equal (26b91b3b750d)
- CI's checks (run the way CI sees the machine): 9 suites done, 26084 tests passed (22606, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 68.8% (7,671), the land drop 0.4% (41), partly 27.0% (3,011), unread 3.8% (419), other 0.0% (0)
  - READ (nonland): 72.9% of play (7,712 of 11,142 cards)
  - PRICED (nonland): 58.8% of play (5,965 of 11,142 cards)
  - OWED (nonland): 0.1% of play (31 of 11,142 cards)
  - READ (lands): 84.5% of play (511 of 726 cards)
  - PRICED (lands): 78.7% of play (453 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.6% of play (5,502 of 6,832 cards)
  - limited: PRICED (nonland): 75.6% of play (4,269 of 6,832 cards)
  - limited: OWED (nonland): 0.0% of play (1 of 6,832 cards)
  - limited: READ (lands): 89.6% of play (306 of 394 cards)
  - limited: PRICED (lands): 86.3% of play (284 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 91 cards changed class (0.54% of play weight); covered +16 (0.11%), -69 (0.42%)
  - lands: 10 cards changed class (3.35% of play weight); covered +5 (0.84%), -9 (3.35%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- stack 12, gate N232
