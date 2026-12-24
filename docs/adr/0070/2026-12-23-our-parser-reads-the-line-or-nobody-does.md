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
- Two kinds of thing still act on one card today, and stay. The correction layer's 33 helpers that reach one card are rules
  over phase's structure, each with a canary (a pattern may have one card in the pool); the parser's rule for the pattern
  takes each over where there is one. The bridge ledger's 88 patterns that match one card are the lanes' own workarounds for
  one card's oddity (ADR-0048).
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
their shape, Mage's Attendant and Toph) and 2 read (0.05: Dog Umbra, Aang). 135 lines of 132 cards are open and 66 tests
wait for a rule.

**Before anything reads this:**
- No rule of the parser's plan is in this slice: it takes the tables out and moves the pin. The core the rules stand on, and
  the first rules, come next, each judged by a method checker before it is built and reviewed by someone who did not write it.
- Lines phase types right that a number of ours does not read yet are a list of their own in the backlog ("the number must
  learn": a look's second keep (Choco, Wakanda Forever!; open by its shape until then), a graveyard cast limited by source, and others).
- The signals' judgements (407 of them) and the figures' (231 cards) were made by the two builders and are checked by the
  update's reviewers; the generic ones were sorted by a script, not read one by one.
