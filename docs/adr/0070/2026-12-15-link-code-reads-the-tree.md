## Amendment, 2026-12-15: link code reads the tree, never a clause's text

The owner's words (2026-12-15): "links were built on top of the IR which already has
subjects parsed out, and any gaps were addressed by adding to the parser to get the IR";
the places that do otherwise were to be fixed next "so that future agents don't see and
follow bad patterns". A refactor: **no number, link fact, lane or need page moves.**

**The layer order.** A clause phase leaves unparsed is read ONCE, where the tree is
built, and what is read goes into the tree: first a structure-keyed `misparsed_shapes`
row writing phase's own typed form (with a `retirement_canary`); else a mark the
recovery stage (`_card_ir/recovery.py`) sets on the node. Link code reads the tree by
structure and never calls a clause-grammar reader on a clause's text.

**The census** (`~/mtg/tuner-work/cause-graph/impact/links-read-the-tree/census.py`, its
output `census-before.json`): every link-time read of a clause's text, wrapped and run
over every family's entry (leave links on both shares and none, card draw, mana, bodies,
the terms record) for each of the bulk's 2,931 cards (one per oracle_id) whose trees hold
an `Unimplemented` node. "Cards" is where the read gives an answer, of those it is asked.

| site | read of the text | fact | cards | move |
|---|---|---|---|---|
| `deaths._recovered_held` | `clause_grammar.opens_on_an_event(cnode.raw)` | the clause opens on its own event (held: no link) | 16 of 154 | `ConceptNode.opens_on_event` |
| `deaths._recovered_amount` | `clause_grammar.stated_damage(cnode.raw)` | the fixed damage it states | 52 of 255 | `ConceptNode.stated_damage` |
| `deaths._recovered_fight` | `recovery.read_clause(cnode.raw, unit)` | whose a fight names, and whether it targets | 2 of 2 (Temur War Shaman; Tolsimir, Friend to Wolves) | `ConceptNode.bare_reading` |
| `supplies.unparsed_cost_read` | `clause_grammar.parse_clause` and `recovery.read_clause` of a cost leaf's `description` | an unparsed cost removing counters from another permanent of yours | 1 of 897 (Ion Storm) | `crosswalk.core.UNPARSED_COST_ATTR` |
| `draws` (one site), `legacy` (one) via `recovery.parked_discard` | `clause_grammar.parked_discard_count(found.raw)`, at call time | a parked discard's stated count | 3 of 230 (Soldevi Sage, Casting of Bones, Krovikan Sorcerer) | `ConceptNode.discard_count` |
| `legacy.drawn_escaped_discard` via `recovery.escaped_discard` | `reads.parked_unless_discard(node)` (`clause_grammar.unless_discard` of the description), at call time | a parked discard's "unless" | 5 of 234 (Timeline Inquiry, Waterbending Lesson, Wonderscape Sage, Oblivious Bookworm; Katara, Seeking Revenge) | `ConceptNode.unless_discard` |

**Each move** is a mark of the recovery stage, none a typed row: phase has no form for
any of these whole clauses (a damage clause's amount beside a parked target, an "or" of
two counter kinds on a permanent you control), and a typed row would change what every
other reader sees. `recovery._with_parked_facts` decorates every node `recover_concepts`
recovers, first instruction and later ones alike, from the node's own `raw` (the text the
link read): `opens_on_event`, `stated_damage`; on a `discard` node `discard_count` and
`unless_discard` (read off the same node the old call read); on a row marked
`TokenRule.bare_reading` (the fight row) `bare_reading`, the clause's reading with no
row's own reads, in the recovering unit. `recovery.mark_unparsed_costs` leaves on each
`Unimplemented` node under a unit (and each leaf of its costs) its reading as a cost,
`("other_counters", "RemoveCounter")` for Ion Storm, as an attribute beside the node's
fields (`UNPARSED_COST_ATTR`, as `GRANTED_RECOVERY_ATTR` is), read by
`crosswalk.core.unparsed_cost_reading`. `deaths` reads `cnode.opens_on_event`,
`cnode.stated_damage` and `cnode.bare_reading`; `supplies.unparsed_cost_read` reads the
attribute; `recovery.parked_discard` and `escaped_discard` read the node's marks. The
link modules import nothing from `clause_grammar` and no recovery reader that parses
text.

**The guard** (`tests/mtg-utils/test_links_read_the_tree_guard.py`, an `ast` scan of
`_analysis/` and `_tuner/`, never imported): a site is an import from
`_card_ir.clause_grammar`, an import of a recovery reader that parses text when called
(`read_clause`, `residue_body_keywords`, a `*_RX` regex), or a read of a node's parked
text (`.raw`, `.description`, `getattr(x, "description")`). The links hold none; every
other module is pinned in `ALLOWED` with its count, which may only shrink (a new or grown
site fails, and so does a site gone but still listed). With an import from the clause
grammar added to `deaths` and a `.raw` read added to a lane, both tests failed
(`guard-fails-on-added-import.txt`).

**The guard's rule for the links** (its fix round 1, closing the side door the review
found: `from mtg_utils._card_ir import recovery` then `recovery.read_clause(...)`
passed the count): under `_analysis/links/` no module binds the `clause_grammar` or
`recovery` modules themselves (no `import`, no `import ... as`, no `from
mtg_utils._card_ir import`, no module name as a string for `importlib`), nothing is
imported from the clause grammar, and what a link module imports from `recovery` is one
of an explicit set (`LINKS_RECOVERY_NAMES`), each a constant (`SAME_NAME_AS_TARGET`,
`TARGET_OBJECT`, `TARGETED`, `YOUR_TARGET`, `UNLESS_BY_ITS_CONTROLLER`, the type
`EscapeRead`) or a reader of a node's field (`parked_discard`: `discard_count`;
`escaped_discard`: `unless_discard`). A new name fails with "put the reading into the
tree as a mark and read the mark". With the review's case added to `draws` and `import
mtg_utils._card_ir.clause_grammar as cg` to `supplies`, the guard failed on both
(`guard-fails-on-module-binding.txt`).

Two questions the round answered. `mark_unparsed_costs` runs after
`apply_unimplemented_recovery`'s empty-table return, which the tree build never takes:
it passes no table, so the stage reads the non-empty `ALLOWLIST` (only a test passing an
empty table takes it; a test pins `ALLOWLIST` non-empty). A granted body's recovered
nodes are read with no unit (the stage has none for them), and `read_clause`'s unit
peels a player subject off the unit's description (`_peeled_subject`: "target
player" adds `Targeted`) and lets a back-reference name the card (`_it_names_self`:
`Self`); no link reads them (a granted trigger's link unit, `core.trigger_def_unit`,
walks the body unrecovered), and the bulk holds no recovered fight in a granted body
(`granted_fights.py`, `granted-fights.json`; the own-unit fights read in their own
unit, among them Tolsimir, Friend to Wolves and Temur War Shaman, which the equivalence
run covered).

**What is LEFT** (`ALLOWED`, 47 entries, 358 sites; not moved: no existing mark or the
reading just added stands in for any of them, and the lanes are being replaced by views
over the links family by family): `lanes/` 291 (`card_advantage` 36, `keyword_mechanics`
36, `graveyard_lifeloss` 42, `triggers_damage` 42 with the two recovery regexes
`OWN_POWER_RX` and `POWER_TO_CREATURE_RX`, `stax_and_tempo` 31, `counters_voltron` 30,
`mana_and_wipes` 25, `core_makers` 19, `protection_and_sweep` 12, `board_and_ramp` 10,
`_shared` 4, `removal_tutors` 2, `boosts` 1, `animate_land_types` 1);
`tree_synthesis/` 46 (`spells_casting` 17, `control_stax` 10, `combat` 5,
`value_engines` 6, `mana_ramp_lands` 3, `types_tribal` 3, `counters_tokens` 1,
`mechanics_misc` 1); `bridge_ledger` 12; `ranking` 6; `commander_need` 1;
`ident_provenance` 1; `_tuner/ability_quality` 1. The scan counts every `.raw` and
`.description`, some of them no parked text (a ledger row's own description); per-site
card counts for these were not taken. Inside `_card_ir`, shared reads the links call
still read text at call time (`reads.parked_unless_discard` under `reads.exclusive_arms`,
`clause_grammar.unread_limits` over the `unread` mark): the backlog.

**The proof.** Every wrapped site, run over the same 2,931 cards on the after tree
beside the old reading of the same node (`census.py --compare`, `census-compare.json`):
no answer differs. Tests on real cards (`test_links_read_the_tree.py`: Karn, Living
Legacy's stated 1 damage; Keranos, God of Storms's clause opening on its own event,
held; Tolsimir, Friend to Wolves's fight, either side's and targeted; Ion Storm's
counter removal; Soldevi Sage's count; Timeline Inquiry's "unless"), each failing with
the marks removed (`tests-with-marks-removed.txt`, with record fixes part six's Ion Storm
test). The quick comparison against baseline `0d884746` (`quick-verdict.txt`): on 35,447 cards no number, card basic, link fact or lane moved, 0 loose or errored links, no need page changed on the Commander and Historic Brawl boards, the 300-card clean samples equal; the standing checks pass (`standing-checks-*.txt`). No precon holds a card whose score appears, disappears or moves.

### The review and the merge gate (the coordinator's, 2026-12-15)

- The owner asked for this slice (2026-12-15: fix the other places "so that future agents
  don't see and follow bad patterns") after the mana links' parked reads were found reading a
  clause's text in link code.
- The checklist review (`~/mtg/tuner-work/cause-graph/drafts/review-links-read-the-tree.md`): all
  six steps pass (each mark set once with the same reader and argument the link code used;
  the guard fails on an added grammar import, a `.raw` read, a deleted and an invented
  allowlist entry; 47 entries, 358 sites). It found one gap, a `recovery` module binding in a
  link module, closed in fix round 1 by rule (no link module binds `clause_grammar` or
  `recovery`; names imported from `recovery` are pinned).
- No scoring run: the merge gate's verdict is that nothing the tuner reads moved. The gate:
  the branch on main 6a902718; ONE full dump of 63fb542e (the merged head's source tree is
  equal to it; tests and text followed) from main's checkout against main's baseline
  `0d884746…` (`~/mtg/tuner-work/cause-graph/impact/links-read-the-tree/dump-63fb542e/`,
  `verdict-mine-63fb542e.txt`): no number, link fact, link value, lane, need page or card
  basic moved. CI's checks pass on the final head (16,529 passed in the mtg-utils suite).

