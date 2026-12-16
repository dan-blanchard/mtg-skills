## Amendment, 2026-12-16: the value readout

The owner decided (2026-12-16, decision 15 of the morning's grilling) to start the readout
the ADR's point 6 promised: `deck-tune` shows, early and gating nothing, what the value's
data sources say about each card. This is its first slice, R1.

**What it prints.** `deck-tune --values` (`tune(..., values=True)`; off by default) adds a
`values` block to the result: one record a card of the counted deck (commanders and main
deck, one a distinct card), read on the format's measured board (`Format.board`,
`impact.BOARDS`; a format with none reads nothing and says so: no figure is borrowed from
another board). A record holds, for every family that has a link on the card, each part of
its number as a `Figure`: the part (theirs, yours, "yours, if aimed at your own",
everyone, aimed, made, tapped entry, a cost part), the value per seen copy over a game, ONE
unit, the status (measured, carried, stated, `inferred` for a modelled part beside a
measured one, or `unrecorded` where the family records none for that number yet) and the
family's words; beside it, the family's words for each link it leaves at 0 (unsized,
unread, not counted, `no number yet` for a family with links and no number: the enters
family). For the card: its class in the coverage query's own words (covered, covered (the
land drop), partly, unread) and each ability no number reads (face, which ability, the
class's words). The CLI prints a markdown table, one column a family's unit (the figure, a
mark for carried, stated, inferred or unrecorded), a last column "not read" (the count of those
abilities), a legend and the deck line (how many of the deck's cards are covered, partly,
unread), beside the written JSON, or on stderr so stdout stays one JSON document.

**The units.** Creatures removed (`impact.impact`, theirs and yours; the own side of a
kill whose every counted link is a target its controller picks is named "yours, if aimed
at your own": what it COULD take of yours, an alternative, not a loss); mana made
(`mana_impact.mana_made` less a tapped entry's price: a rock's or ramp's mana, not yet
scaled to a use, the owner's decision 3); mana that had a use (a land's tapped entry,
negative); mana saved (from your side) (`cost_impact.mana_saved`, by part, each signed
from your side: + saves you mana or costs the opponents, - saves the opponents mana or
costs you; what opponents save or pay is a part of its own); cards (`draw_impact.cards_gained`); creature
tokens (`impact.bodies`); life points (`life_impact.life_moved`: yours, theirs, everyone's,
aimed); cards moved from a graveyard (`graveyard_impact.graveyard_cards_moved`); opposing
spells stopped (`counter_impact.spells_stopped`: the measured stops, and the inferred term
apart, marked inferred: the number gives both parts the curve's status, which the
registry's read first carried onto the inferred term, showing it as measured on limited:
the review's D, fixed in the read);
points of win chance (`body_presence.presence`), with haste's arrival-turn attack apart in
one opponent's life points; arrivals (`arrivals_impact.arrivals`: events, creatures and
noncreatures, yours and theirs apart), with the arriving creatures' presence beside them
in points of win chance, never added (the owner's decision 6); permanents removed
(noncreature) (`noncreature_impact.permanents_removed`: by side and kind, events), in the
removal row beside its creatures, with the artifact and enchantment creatures those
links take in creatures removed and the removal number's own links' noncreature reading
as parts labelled "alternative to its creature", never added to its creature (the
removal number's own figures keep `unrecorded`: the count's statuses are its own). The
two numbers merged to main while this slice was open, their rows in the kit's worker;
the rebase ported them to the registry, one declaration each. Each family's row names its units (`Family.units`), pinned by a test
one family at a time.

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
- After the rebase over main `21bbbfe5` (the two numbers' rows ported): a clone of main's new
  baseline `b89d7829` (its rows made by main's kit at `21bbbfe5`), its rows remade by this
  branch's kit: 35,447 rows, byte for byte main's once decompressed (sha256 `1daa7d01…2608`
  both); `deck-tune` of main `21bbbfe5` and of this branch on the same three precons: the
  JSON identical (8 swaps each), and with `--values` the result is the same but the
  `values` block (arrivals and noncreature removals among its columns).
- Coverage rows: a clone of the baseline dump `bd63a37f` (main `dc6b44ce`), its rows
  remade by the moved registry (`proof-kit coverage-rows`): 35,447 rows, byte for byte the
  baseline's once decompressed (sha256 `40383549…563a` both; again on the final commit),
  the `COVERHASH` stamp alone changed (the worker's bytes). The coverage query over those rows (`--pool`, `--against`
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
- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-value-readout.md`):
  2,000 cards classified by main's kit and by the moved code, 0 differences; the cache
  closures and the tree guard unchanged; five cards' figures equal each family's own entry.
- Tests on real cards (`test_value_readout.py`): a removal spell, a mana rock, a tapped
  land (mana that had a use, negative, measured on limited and carried on Commander), two
  symmetric cards, a haste creature (points and life points apart), a narrowed
  counterspell (unsized with its word), an ability with no number, the no-summing pins,
  the flag off (the tune's result equal) and on (only `values` added), the CLI, each
  family's units, the inferred mark, and the own side's name.

**What the readout already shows that looks wrong** (in plain words; each fault is its
family's or the value layer's, shown faithfully here):
1. Goblin Guide "draws you" 0.62 cards, though the land goes to your opponent: the card-draw
   links read the defending player's land as yours (who gains).
2. Swords to Plowshares shows more of your own creatures than of theirs (0.86 against
   0.78): the removal number's yours side of a targeted kill is what it could take aimed at
   your own (the table now names that part so).
3. A card with several tap abilities (Staff of Compleation) is counted as if it used them all
   every turn: the value layer's (one tap shared across families).
4. Mind Stone is counted making mana all game and also drawing its card, though drawing ends
   the mana: the value layer's (a sacrifice ending the card's mana).
5. A 0/3 for one mana (Arboreal Grazer) is worth almost as much as Zetalpa: the body
   number's early turns (cheap above big, kept by the owner until the refit).

Nothing here is added up, so none of it moves a swap yet.

**Consequences.** The next families (arrivals, the count of noncreature removals) each add
one row with its `read`. The removal, mana-made and token numbers show `unrecorded` until
they record their inputs' status (the backlog). Nothing in the swap loop reads the readout.

## Merged (2026-12-16)

- The independent review (`drafts/review-value-readout.md`, by a reviewer who did not write
  the slice) and its two verifications: every item fixed and confirmed; the registry's move
  classifies 2,000 cards the same with main's kit and with the moved code (0 differences);
  the last finding (the "alternative" noncreature parts summed into the removal figure
  passed every test) is closed by a test on Vindicate.
- The merge gate on `980aa586` (on main `d8b2a147`): the whole pool compared with main's
  baseline: no number, link fact, link value, lane or need page moved on any of 35,447 cards;
  the source stamp equal; the coverage rows made with the moved registry BYTE-IDENTICAL to
  the baseline's; CI's checks passed.
- A quick scoring run (N211 against N210): 0 changed swaps on the 25 precons, the held-out
  20 and the fresh set: `deck-tune` without `--values` is unchanged.
- From this merge a link family is declared ONCE, in `_analysis/links/families.py`; a slice
  that adds a family or a number adds its declaration there, and both the coverage meter and
  the readout read it.

