## Amendment, 2026-12-04: the table step, phase C, part two

Part two of phase C (`~/mtg/tuner-work/cause-graph/drafts/plan-table-step.md`, section 4)
deletes three more ruled rows' worth of departures from `links/legacy.py`'s tables, one
decision a commit, each proved against the commit before it on every card the bulk holds
(35,454, one an oracle id) with the proof kit (`~/mtg/tuner-work/cause-graph/impact/kit/`;
outputs in `~/mtg/tuner-work/cause-graph/impact/table-c2/`). Every mover is named card by
card with its number before and after on the limited, Brawl and Commander boards and pinned
through the public entry against a value worked by hand from its text and the boards' inputs
(`tests/mtg-utils/test_links_table_step_c.py`, the hand scripts in `table-c2/scripts/`);
each deleted row's test became a test of the record's answer on a real card of the row
(`test_links_legacy.py::test_a_deleted_rows_card_reads_the_record`). Card texts are the
repository's own lookups (`kit/card.sh`, `table-c2/cards/`); rules are `rules-lookup` on the
2026-06-19 rules file (`table-c2/rules-*.txt`).

### C-G53: a level, a station tier or "Solved" is a condition for now (rows deleted: DRAW L31, MANA L31)

**The ruling** (ADR-0070, "four more rulings for the table step", 2026-12-04): "A level, a
station tier or "Solved" is a condition for now. The ability a card has only from a level
(Enclave Cryptologist's "LEVEL 3+ ... {T}: Draw a card", after three "Level up {1}{U}")
waits on a payment made earlier that the numbers do not price: the condition value, by the
ruling on a cost the board cannot price (0.625 to 0.437 cards on Commander). Pricing it as a
delay is left for later." The two L31 rows read such an activation restriction (the
record's `ClassLevelIs`, `LevelCounterRange`, `CounterThreshold`, `IsSolved`, placed
`restriction`) as no condition. The rules: a level symbol "means "As long as this creature
has at least N1 level counters on it, but no more than N2 level counters on it, it has (...)
[abilities]"" (CR 711.2a), and level up is "[Cost]: Put a level counter on this permanent"
(CR 702.87a); a station symbol "means "As long as this permanent has N or more charge
counters on it, it has [abilities]"" (CR 721.2a), the counters put by station's "Tap another
untapped creature you control" (CR 702.184a); "Solved" is a designation (CR 719.3b) a Case
gets by its "To solve" (CR 719.3a), and its activated ability, by the cards' ruling, means
"Activate only if this Case is solved."

**The row cards, each read** (`table-c2/cards/l31.txt`): every one is a level, a station tier
or "Solved", the ruling's three shapes; no plain counter threshold reached with no earlier
payment is among them, so neither row is split. DRAW L31 (six cards on the bulk, five
Commander-legal): Case of the Burning Masks and Case of the Stashed Skeleton (Solved),
Enclave Cryptologist (LEVEL 1-2 and LEVEL 3+), Under-Construction Skyscraper (LEVEL 8+, a
playtest card legal nowhere), Hearthhull, the Worldseed and Susur Secundi, Void Altar
(station tiers). MANA L31 (four): Joraga Treespeaker (LEVEL 1-4), Evendo, Waking Haven, The
Eternity Elevator and Uthros, Titanic Godcore (station tiers).

**What moved** (`table-c2/verdict-C-G53-vs-main.txt`): the link facts on the ten cards, in
`conditional` and the count-once word "a condition" alone; the card-draw number on six cards
and the mana number on two, each ability still counted once (its restriction stays a
count-once word, `deaths._restriction_blockers`) and now at the one condition value. The
condition is read once: its value multiplies the once reading, and where a repeating reading
is smaller the count-once ceiling takes that, times the value (the owner's ruling on the
ceiling, "the smaller of once and (...) its repeating reading"). Limited / Brawl /
Commander, before to after, by hand (`table-c2/scripts/hand_g53.py`, `hand-g53.txt`: the
arrival row summed, or for a creature's {T} ability the turn after each copy arrives while
still out; 0.95 the delivered share):

- Case of the Burning Masks ("Solved — Sacrifice this Case: Exile the top three cards of
  your library. Choose one of them. You may play that card this turn."): 1.1481 / 1.1901 /
  1.2385 to 0.8036 / 0.8331 / 0.8669; on Commander 0.8691 x 3 x 0.5 x 0.95 x 0.70 (the number
  reads three cards played this turn at the stated half each, where the text lets one be
  played: its reading, unchanged, the backlog).
- Case of the Stashed Skeleton ("Solved — {1}{B}, Sacrifice this Case: Search your library
  for a card, put it into your hand"): 0.7885 / 0.8106 / 0.8334 to 0.5519 / 0.5674 / 0.5834;
  0.8773 x 0.95 x 0.70 on Commander.
- Enclave Cryptologist ("LEVEL 3+ ... {T}: Draw a card."; LEVEL 1-2's loot shares the tap,
  the better taken): 0.6382 / 0.6771 / 0.6249 to 0.4467 / 0.4740 / 0.4374 (the ruling's
  0.625 to 0.437); 0.6578 x 0.95 x 0.70 on Commander.
- Hearthhull, the Worldseed ("2+ | {1}, {T}, Sacrifice a land: Draw two cards."): 1.1936 /
  1.4873 / 1.5847 to 0.8355 / 1.0411 / 1.1093 (the plan's 1.585 to 1.109); 0.8340 x 2 x 0.95
  x 0.70 on Commander; on limited the repeating reading at the measured use rate, 1.1936, is
  below once and is taken, times 0.70.
- Susur Secundi, Void Altar ("12+ | {1}{B}, {T}, Pay 2 life, Sacrifice a creature: Draw cards
  equal to the sacrificed creature's power."): 0.6889 / 0.8106 / 0.8334 to 0.4822 / 0.5674 /
  0.5834 (a counted amount read as one card, the number's stated reading; on limited the
  repeating reading taken).
- Under-Construction Skyscraper (legal nowhere): 0.1889 / 0.2072 / 0.2115 to 0.1323 /
  0.1451 / 0.1481.
- Joraga Treespeaker ("LEVEL 1-4 ... {T}: Add {G}{G}." beside "LEVEL 5+ ... Elves you control
  have "{T}: Add {G}{G}.""): `mana_made` 2.3497 / 2.4321 / 2.4839 to 1.9350 / 2.0029 /
  2.0456 (the plan's 2.484 to 2.046); two abilities added, each once the turn after each
  copy arrives (0.7306 uses on Commander, a mana creature's curve), two mana: the LEVEL 5+
  grant read the condition value already (MANA L56), now LEVEL 1-4 does too, 0.70 x 2 x
  0.7306 x 2.
- Evendo, Waking Haven ("12+ | {G}, {T}: Add {G} for each creature you control."):
  `mana_made` 0.0998 / 0 / 0.7285 to 0.0699 / 0 / 0.5100: once on own turn 2 with the land
  still out (0.998), worth the board's creatures of yours (2.1 / 1.92 / 2.73) less the {G}
  paid and the land's own {G}; on Brawl a use is worth less than none and is declined, both
  before and after.

The Eternity Elevator and Uthros, Titanic Godcore turn `conditional` with no number moving:
the Elevator's "{T}: Add {C}{C}{C}." is the better of its two {T} abilities, and Uthros's
counted ability is worth nothing on any board before or after. Nothing the tuner reads moved:
the card-draw and mana numbers have no reader outside `_analysis/links/`; no removal number,
row answer, lane or label moved, and no leave or death link (the need pages read none, so they
were not dumped for this slice). The tables hold every row's recount equal to its stated
count, closures and pairs clean, no loose link: DRAW 21 rows (eight blocked), MANA 19 (ten
blocked), DEATH 27 (eighteen blocked), USES 2.
