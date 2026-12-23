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
