## Wordings that follow a pattern (slice `parser-patterns`; decision 199 d)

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
