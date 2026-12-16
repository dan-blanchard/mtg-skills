## Amendment, 2026-12-16: the value readout

The owner decided (2026-12-16, decision 15 of the morning's grilling) to start the readout
the ADR's point 6 promised: `deck-tune` shows, early and gating nothing, what the value's
data sources say about each card. This is its first slice, R1.

**What it prints.** `deck-tune --values` (`tune(..., values=True)`; off by default) adds a
`values` block to the result: one record a card of the counted deck (commanders and main
deck, one a distinct card), read on the format's measured board (`Format.board`,
`impact.BOARDS`; a format with none reads nothing and says so: no figure is borrowed from
another board). A record holds, for every family that has a link on the card, each part of
its number as a `Figure`: the part (theirs, yours, everyone, aimed, made, tapped entry, a
cost part), the value per seen copy over a game, ONE unit, the status (measured, carried,
stated, or `unrecorded` where the family records none for that number yet) and the
family's words; beside it, the family's words for each link it leaves at 0 (unsized,
unread, not counted, `no number yet` for a family with links and no number: the enters
family). For the card: its class in the coverage query's own words (covered, covered (the
land drop), partly, unread) and each ability no number reads (face, which ability, the
class's words). The CLI prints a markdown table, one column a family's unit (the figure, a
mark for carried, stated or unrecorded), a last column "not read" (the count of those
abilities), a legend and the deck line (how many of the deck's cards are covered, partly,
unread), beside the written JSON, or on stderr so stdout stays one JSON document.

**The units.** Creatures removed (`impact.impact`, theirs and yours); mana made
(`mana_impact.mana_made` less a tapped entry's price: a rock's or ramp's mana, not yet
scaled to a use, the owner's decision 3); mana that had a use (a land's tapped entry,
negative); mana in costs (`cost_impact.mana_saved`, by part: saved on yours, paid by
opponents under a tax, a raise on yours); cards (`draw_impact.cards_gained`); creature
tokens (`impact.bodies`); life points (`life_impact.life_moved`: yours, theirs, everyone's,
aimed); cards moved from a graveyard (`graveyard_impact.graveyard_cards_moved`); opposing
spells stopped (`counter_impact.spells_stopped`: measured, and the inferred term apart);
points of win chance (`body_presence.presence`), with haste's arrival-turn attack apart in
one opponent's life points. Arrivals (the arrivals number, another branch) has its unit
string and no row yet.

**What it does NOT do.** It adds nothing up and converts nothing: no record has a field
that sums across units or parts (a test pins the fields, and that every number of a card's
JSON record sits in a figure beside its unit). A symmetric effect's parts stay apart (the
owner's decision 11); mana made and mana that had a use are separate columns, never added
(decision 3). It gates nothing: computed after the tune's last decision and read by none;
without the flag the result and the output are what they were (below).

**One registry, two readers.** The coverage worker's registry (`FAMILIES`, `CARD_FAMILIES`,
the card row it writes) moved to `_analysis/links/families.py`, and the classification
(`classify`, `card_class`, the no-value list) to `_analysis/links/ability_classes.py`,
unchanged, so production code reads them without importing the proof kit (ADR-0072). A
family's row now also holds its card-level `read` (the number's parts, each a `Figure` in
its unit) and its readout label, and every reader takes the board (the coverage rows stay
on Brawl's). A new family is ONE row. The worker is the loop over the pool, reading the
TARGET tree's `families.card_row`; a target older than the registry is refused (its own
checkout's kit makes its rows). The row records each unit's phase description and parked
clauses through `_card_ir/unit_text.py`, so no code under `_analysis/links` reads a
clause's text (the tree guard).

**The proof.**
- Coverage rows: a clone of the baseline dump `bd63a37f` (main `dc6b44ce`), its rows
  remade by the moved registry (`proof-kit coverage-rows`): 35,447 rows, byte for byte the
  baseline's once decompressed (sha256 `40383549…563a` both; again on the final commit), the `COVERHASH` stamp alone
  changed (the worker's bytes). The coverage query over those rows (`--pool`, `--against`
  the baseline), main's kit and this branch's (classifier moved), with
  `PYTHONHASHSEED=0`: identical (main's kit alone prints one example list in another order
  run to run without a fixed seed: the backlog).
- The default output: `deck-tune --max-swaps 8 --budget 60 --output` of main `dc6b44ce`
  and of this branch on three printed precons (Abzan Armor, Ahoy Mateys, Avengers
  Assemble; the precon scoring roots' `deck.json`), each on a scratch private cache made
  by the kit's `cache.prepare` (the card data linked, every write-back sidecar cleared
  before each run, the signals index and tree store off, the network closed, so Commander
  Spellbook was skipped in both): the JSON identical (8 swaps each), stderr identical but
  its timing lines, stdout identical but the `--output` path.
- Tests on real cards (`test_value_readout.py`): a removal spell, a mana rock, a tapped
  land (mana that had a use, negative, measured on limited and carried on Commander), two
  symmetric cards, a haste creature (points and life points apart), a narrowed
  counterspell (unsized with its word), an ability with no number, the no-summing pins,
  the flag off (the tune's result equal) and on (only `values` added), and the CLI.

**Known wrong, for the owner** (seen on Abzan Armor and the tests' cards; listed, not
fixed): Goblin Guide reads 0.62 cards as YOURS (its land goes to the defending player);
a targeted kill's `yours` side reads above its `theirs` (Swords to Plowshares 0.86 of
yours, 0.78 of theirs: what it could take aimed at your own); Staff of Compleation's four
{T} abilities each read at full rate in four families (they share one tap); Mind Stone's
mana made all game beside its card from sacrificing it; a 0/3 for one mana (Arboreal
Grazer) at 15.3 points of win chance, near Zetalpa's 15.8 (the body number's known top).

**Consequences.** The next families (arrivals, the count of noncreature removals) each add
one row with its `read`. The removal, mana-made and token numbers show `unrecorded` until
they record their inputs' status (the backlog). Nothing in the swap loop reads the readout.
