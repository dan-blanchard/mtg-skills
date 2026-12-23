## Wordings that follow a pattern (slice `parser-patterns`; decision 199 d)

**OVERTURNED 2026-12-23 by the owner** (the amendment "our parser reads the line, or nobody does"): the two tables
of words said otherwise this section describes are deleted. What it says of a card's reading stands as a target for a
rule; what it says of the tables is history.

Twenty-two cards get rows in `data/reworded_clauses.json` (`_card_ir/reworded_clauses.py`): the clauses phase parked,
said in words its own parser types, one rewording a pattern. Patterns: "and" joining two instructions said as two
sentences ("draw a card and blight 1", "... each gain ...", "each have cascade", two costs less to cast, two counters);
"pay one or more {E}" as "pay any amount of {E}"; "dealt to and dealt by" as two preventions; "it deals" on an
equipped attacker as "that creature deals"; a cost written as symbols; "for each" energy.

Each row was graded against a second engine's shared pieces (kind, amount, side): a reading that disagreed is not
written. What phase's form drops is named in the row's `errs`; 11 of the 22 new rows carry none. A wording that
loses a condition is not written (Multiple Choice's "If X is 1": cut in after the "if", the tool's own check passed it).

Not written, with both readings: `impact/parser-patterns/disagree.md` (beside the measurements).

Coverage on limited and on Brawl's pool (the meter's rows, these cards spliced into main's): 8 cards go unread to
covered and 8 more are read (limited 7,988 nonland cards, Brawl 7,946), none lost (0.01% of play weight).

Moved figures on limited against `ae99d60f1`, from each card's text:

- removal: the two Chandras' ultimates (10 damage to one player and to their creatures, planeswalkers too for Bold
  Pyromancer) remove 1.61 opposing creatures (0.57 and 0.99 before); yours is read only "if aimed at your own"
  (1.156). The Fall of Kroog's "yours" (0.384) reads the same way.
- tokens: Daxos's token (0.389) reads for the first time.
- card draw: Unstable Experiment's one card (0.929) reads for the first time.
- life and others: Simian Sling 0.282 and Tormentor's Helm 0.183 (1 damage to the defender, once a block), Ursine
  Monstrosity's mill (2.27) and indestructible, Smoldering Stagecoach's grants.

A player a clause of the ability declares ("target player and each creature that player controls") is one player
(`deaths._ONE_PLAYER`, `DeclaredPlayer`): on Commander the sweeps read one opponent of three. A reconfigure body's
"this creature or equipped creature" trigger is the card's own combat (`deaths._combat_event`).

Shatterskull Charger's return to its own hand is typed and left unsized (G585): a kicked cast never returns, and how
often it is kicked is not on the line (`deaths.waits_on_an_unpaid_cost`: a self-return while it has no counters,
whose counters a paid cost puts on).

## Merged (2026-12-22)

- The merge gate on `77d687022` (on main `e72db804a`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 1 cards; events on 3 cards; theirs on 5 cards; yours on 21 cards; lanes on 14 cards; need pages (Commander board): 365 in order, 368 in values, 0 needs on one side only; need pages (Historic Brawl board): 204 in order, 208 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 1, events 3, gained 42, theirs 5, yours 21
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 17706; body 2, boost 11015, death 7, draw 8093, labels (link facts under a label only) 1, leave 43, protection 2; loose or errored: 0
  - LINK VALUES: cards differing 79; body 1, draw 50, removal 28; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1699; arrivals 36 cards, 252 cells (changed word 15, moved 35); boosts 796 cards, 2770 cells (changed status 1, changed word 70, lost a figure 21, moved 731); card draw 50 cards, 129 cells (changed status 2, changed word 6, gained a figure 39, lost a figure 1, moved 3); effect events 740 cards, 2130 cells (changed word 60, gained a figure 684, moved 3); life 21 cards, 60 cells (changed word 18, gained a figure 2, lost a figure 16, moved 2); mill 3 cards, 6 cells (changed word 1, gained a figure 2); protection 10 cards, 30 cells (changed word 2, gained a figure 8, moved 1); removal 105 cards, 312 cells (changed word 36, gained a figure 3, lost a figure 34, moved 56); second cast 9 cards, 33 cells (gained a figure 8, moved 1); tokens 1 cards, 3 cells (gained a figure 1); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 14 ["Chandra, Flame's Fury", 'Daxos the Returned', 'Emrakul, the World Anew', 'Monstrous War-Leech', 'Rise and Shine', 'Shaile, Dean of Radiance // Embrose, Dean of Shadow', 'Shatterskull Charger', 'Simian Sling', 'Smoldering Stagecoach', "Tormentor's Helm", 'Unstable Experiment', 'Urborg Lhurgoyf', 'Ursine Monstrosity', 'Venerable Warsinger']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 365; per-card values changed 368; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 204; per-card values changed 208; commanders' need lists differ False
  - source stamp: equal (cc7b4e3c22c5)
- CI's checks (run the way CI sees the machine): 9 suites done, 25060 tests passed (21582, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 67.9% (7,567), the land drop 0.4% (39), partly 28.1% (3,132), unread 3.6% (403), other 0.0% (1)
  - READ (nonland): 71.6% of play (7,606 of 11,142 cards)
  - PRICED (nonland): 58.9% of play (5,965 of 11,142 cards)
  - OWED (nonland): 0.4% of play (91 of 11,142 cards)
  - READ (lands): 86.0% of play (514 of 726 cards)
  - PRICED (lands): 81.5% of play (458 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 90.3% of play (5,416 of 6,832 cards)
  - limited: PRICED (nonland): 75.5% of play (4,269 of 6,832 cards)
  - limited: OWED (nonland): 0.8% of play (60 of 6,832 cards)
  - limited: READ (lands): 89.6% of play (306 of 394 cards)
  - limited: PRICED (lands): 84.2% of play (284 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 398 cards changed class (3.57% of play weight); covered +10 (0.01%), -388 (3.56%)
  - lands: 19 cards changed class (1.94% of play weight); covered +0 (0.00%), -19 (1.94%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
