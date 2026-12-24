# Our parser reads the line, or nobody does

2026-12-23. The owner's rule, said for the third time: our own parser takes the card's printed text and whatever phase made
of it, and writes the structure phase would have written had it read the line, so that each gap we close can go back to phase.
What stood here instead rewrote what cards say.

**What was wrong.** Two tables held 176 lines of cards said in OTHER words, chosen so that phase's parser would read them
(`reworded_clauses.json`, `misread_abilities.json`), and the structure that came out was put in the card's place. Each row was
one card's; some said only nearly what the card says; nothing of it could be given to phase; and a wrong row looked exactly
like a right one. The amendments of 2026-12-22 and -23 that describe them are overturned in that.

**What holds now.**
- A card's words are never said otherwise, and no table filled by hand says what a card's clause does: the ledger of parked
  clauses is gone with the two tables (33 clauses of 28 cards, unread again under phase's own word).
  `test_no_words_said_otherwise.py` holds less than that: it catches a data file at the top of `data/` that holds typed
  nodes; it does not catch other words with no structure, a renamed tag, a table in a sub-folder, or one written in python.
- Two kinds of thing still act on one card today: the correction layer's 33 helpers that reach one card, rules over phase's
  structure with a canary each, and the bridge ledger's patterns that match one card (ADR-0048). They were first left
  standing. Since 2026-12-24 they go: all fixes that know one card (247 on 208 cards) become rules of our own parser, for
  the pattern of the sentence, ahead of its other rules; each leaves with the rule that reads its cards.
- OUR PARSER reads the PRINTED words beside phase's parse and writes phase's own typed form, by a rule for the sentence's
  PATTERN, made of the grammar's pieces as phase's own productions are (`_card_ir/_combinators.py` mirrors them), filed
  under phase's names of its files, so that a rule can be offered to phase as it stands. The whole sentence is read or
  nothing is written. An estimate belongs to a number and never to the parse.
- A line phase parks or misreads that no rule reads yet is UNREAD: its misread half is listed with its word in
  `data/open_lines.json`, no number reads it, and it is not covered. The list may only shrink. A row whose ability our own
  layer rewrites says what that mends. A field phase fills and no link reads opens its line by its shape (`links/opened.py`:
  a look's second keep, a pile put into your graveyard). A test that says what the
  right reading would give waits for its rule in `tests/fixtures/waits_for_a_rule.tsv` as a strict expected failure.
- The parser's plan: 43 rules by phase's source files, sorted by what they read (`plan-own-parser.md` beside the
  measurements), the shared core first; seven sentences need a production of their own.

**The pin moved with it**, v0.133.0 to v0.148.0 (the owner's call: simpler than a parser of ours that follows newer rules than the
pin's own): of the 176 lines the new version reads 36 right by itself, 102 it still
parks, 38 it still misreads; for all but one of the lines left it has the structure already and lacks only the sentence. What
it renamed and which read keys on it is in `docs/phase-pin-bump.md`; what it reads worse, card by card, in
`docs/plans/phase-upstream-reports.md`. Where an earlier amendment says that a row of the two tables reads a card, the row is
gone: phase reads the line, a rule for its shape does (`misparsed_shapes`), or it is open.

**What it cost.** On limited 179 of 7,226 cards move, 0.42% of nonland play: 132 whose line nobody reads any more, 15 that
phase reads now, 32 whose figure changed. Play on cards with no known fault goes from 95.7% to 94.5% (nonland) and from 98.4%
to 98.3% (lands): the difference is what the tables had claimed. The mends of the second review then make 34 more cards
unread on limited (0.37 of the nonland play share `compare.py` prints: the 26 cards the ledger read, six lines opened by
their shape, Mage's Attendant and Toph) and 2 read (0.05: Dog Umbra, Aang). 133 lines of 130 cards are open and 66 tests
wait for a rule.

**Before anything reads this:**
- No rule of the parser's plan is in this slice: it takes the tables out and moves the pin. The core the rules stand on, and
  the first rules, come next, each judged by a method checker before it is built and reviewed by someone who did not write it.
- Lines phase types right that a number of ours does not read yet are a list of their own in the backlog ("the number must
  learn": a look's second keep (Choco, Wakanda Forever!; open by its shape until then), a graveyard cast limited by source, and others).
- The signals' judgements (407 of them) and the figures' (231 cards) were made by the two builders and are checked by the
  update's reviewers; the generic ones were sorted by a script, not read one by one.

### Merged (2026-12-24)

- The merge gate on `489d037a9b97a9c766d3af9f43c5bedd7bd0d376` (on main `87acb4fa6`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 304 cards; events on 238 cards; removal_row on 69 cards; theirs on 255 cards; wipe_row on 10 cards; yours on 248 cards; label booleans on 14 cards; waits on 3 cards; lanes on 357 cards; need pages (Commander board): 185 in order, 185 in values, 639 needs on one side only; need pages (Historic Brawl board): 153 in order, 153 in values, 381 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 304, events 238, gained 581, mana 55, removal_row 69, theirs 255, wipe_row 10, yours 248
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 27498; body 2866, boost 11176, death 6279, draw 8417, labels 14, labels (link facts under a label only) 1257, leave 9826, mana 3470, protection 2414, waits 3; loose or errored: 0
  - LINK VALUES: cards differing 1216; body 282, draw 616, mana 66, removal 298; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 7838; arrivals 502 cards, 1874 cells (changed status 3, changed word 350, gained a figure 238, lost a figure 16, moved 148); bodies made (no token) 228 cards, 711 cells (changed word 110, gained a figure 165, lost a figure 2, moved 44); boosts 1999 cards, 4625 cells (changed status 133, changed word 721, gained a figure 523, lost a figure 19, moved 1276); card draw 1049 cards, 2963 cells (changed status 50, changed word 282, gained a figure 588, lost a figure 39, moved 407); cost changes 165 cards, 918 cells (changed status 5, changed word 155, gained a figure 136, lost a figure 2, moved 20); counterspells 25 cards, 87 cells (changed status 1, changed word 23, gained a figure 18, lost a figure 3, moved 1); creature body 346 cards, 1036 cells (changed status 180, changed word 107, gained a figure 116, lost a figure 4, moved 221); creature tokens' bodies 503 cards, 1458 cells (changed word 189, gained a figure 172, lost a figure 13, moved 302); creatures taken 75 cards, 290 cells (changed word 62, gained a figure 36, lost a figure 1, moved 13); effect events 975 cards, 2304 cells (changed word 259, gained a figure 318, lost a figure 24, moved 613); flash ambush 11 cards, 45 cells (changed word 9, gained a figure 6, lost a figure 2, moved 2); graveyard 135 cards, 165 cells (changed status 1, changed word 1, gained a figure 7, lost a figure 2, moved 126); life 1147 cards, 2321 cells (changed status 17, changed word 312, gained a figure 347, lost a figure 34, moved 779); locks 6 cards, 13 cells (changed word 1, moved 5); mana 269 cards, 1003 cells (changed status 6, changed word 215, gained a figure 203, lost a figure 17, moved 18); mill 137 cards, 267 cells (changed status 3, changed word 34, gained a figure 27, lost a figure 2, moved 101); protection 248 cards, 1961 cells (changed status 5, changed word 148, gained a figure 152, lost a figure 7, moved 79); removal 980 cards, 4094 cells (changed status 8, changed word 153, gained a figure 149, lost a figure 109, moved 703); second cast 133 cards, 506 cells (changed word 18, gained a figure 82, lost a figure 6, moved 52); taps 156 cards, 295 cells (changed status 4, changed word 23, gained a figure 6, lost a figure 4, moved 145); tokens 311 cards, 926 cells (changed status 3, changed word 2, gained a figure 18, lost a figure 18, moved 275); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 357 ['"Ach! Hans, Run!"', '"Zekes, Acid Rock Fan"', 'A Girl and Her Dogs', 'A Premonition of Your Demise', 'Aboleth Spawn', 'Advanced Reconstruction', 'Aegar, the Freezing Flame', 'Afterlife from the Loam', "Agadeem's Awakening // Agadeem, the Undercrypt", 'Aku Djinn', 'Amoeboid Changeling', 'Angel of Suffering', 'Angrath, Minotaur Pirate', 'Ao, the Dawn Sky', 'Approach My Molten Realm', 'Arwen, Mortal Queen', 'Ashiok, Wicked Manipulator', 'Assimilation Assessor', 'Augusta, Order Returned', 'Ballroom Brawlers', 'Benalish Partisan', 'Benthic Anomaly', 'Benthic Explorers', 'Bilbo, Thief in the Night', 'Bitter Work']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 639; pages changed in order 185; per-card values changed 185; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 381; pages changed in order 153; per-card values changed 153; commanders' need lists differ True
  - source stamp: equal (b9bc845afc08)
- CI's checks (run the way CI sees the machine): 9 suites done, 28602 tests passed (25124, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 75.5% (8,407), the land drop 0.4% (43), partly 21.3% (2,375), unread 2.8% (317), other 0.0% (0)
  - READ (nonland): 79.4% of play (8,450 of 11,142 cards)
  - PRICED (nonland): 62.7% of play (6,422 of 11,142 cards)
  - OWED (nonland): 0.1% of play (33 of 11,142 cards)
  - READ (lands): 91.9% of play (614 of 726 cards)
  - PRICED (lands): 85.3% of play (545 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 95.6% of play (5,972 of 6,832 cards)
  - limited: PRICED (nonland): 78.3% of play (4,574 of 6,832 cards)
  - limited: OWED (nonland): 0.0% of play (2 of 6,832 cards)
  - limited: READ (lands): 99.0% of play (365 of 394 cards)
  - limited: PRICED (lands): 93.8% of play (328 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 802 cards changed class (6.14% of play weight); covered +697 (5.54%), -72 (0.36%)
  - lands: 44 cards changed class (3.31% of play weight); covered +43 (3.27%), -1 (0.03%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- The card data moves from phase v0.133.0 to v0.148.0; both tables of reworded card text are gone. The standing checks pass on the gated head (40 of 40). The scoring run N236 against main's N234: 23 of 95 decks change (11 of the 25 precons, 6 of the 20 held out, 2 of the 10 fresh ones, 4 of the 40 Brawl lists; pairs, adds and cuts 84/28/4, 26/8/3, 9/5/0, 15/8/2), read deck by deck by the update's reviewers.
- How the coverage comparison reads main's rows: under today's rules. A clause that the hand-made ledger held counts as
  unread there too, so the 26 cards main's own meter called covered by such a row (12 of them played, 0.04% of play; Oath
  of Nissa and Malicious Eclipse among them) stand as "partly" on both sides and are not counted among the lost.
