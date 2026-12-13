## Amendment, 2026-12-14: a put from among the milled cards is read as the card says

The slice before ("the removal keys' part two: its odd offers fixed at their cause", fix 4)
took Lluwen, Imperfect Naturalist out of the removal row with a `misparsed_shapes` row that
wrote its put as Glowspore Shaman's "from your graveyard". The card says "from among the
milled cards": the row was wider than the card, and two readers acted on the wider wording
(the review's finding M1, `~/mtg/tuner-work/cause-graph/drafts/review-removal-keys-2-fixes.md`).
The owner ruled "Merge now, fix next" (2026-12-14, "THE REMOVAL KEYS' PART TWO, ITS ODD
OFFERS: TWO DECISIONS" in the rulings digest: "known wrong on main until the next slice
writes phase's tracked-set form and teaches the card-draw read (`draws._library_put`) and
the `topdeck_stack` lane that a set of milled cards is in the graveyard (Lluwen alone in the
bulk)"). This slice builds that, and nothing else. Outputs:
`~/mtg/tuner-work/cause-graph/impact/lluwen-milled-set/` (the census `census.txt` by
`census.py`; the quick dump `q1-d11da0c3/`; the full dump of the last code commit and its
verdict; CI and the standing checks).

### The card and the rule

"When Lluwen enters, mill four cards, then you may put a creature or land card from among
the milled cards on top of your library." (No rulings.) `rules-lookup --rule 701.17a` on the
2026-06-19 rules file: "For a player to mill a number of cards, that player puts that many
cards from the top of their library into their graveyard." So the card put is one of the
four cards Lluwen itself milled, in its owner's graveyard: no permanent, and no card that
was in the graveyard before the ability began.

### The row

`_milled_card_puts` (key, gate and canary unchanged) now writes phase's own form for "from
among the milled cards": a `TrackedSetFiltered` of the mill's set (`id` 0) whose filter is
the put's own `Or` of `Creature` and `Land`, copied from Dredger's Insight ("You may put an
artifact, creature, or land card from among the milled cards into your hand"), read from
its raw v0.133.0 record. That record carries no `caused_by`: phase stamps `caused_by:
Milled` on "milled this way" (Blanchwood Prowler, Wasteful Harvest; 17 tracked sets in the
bulk) and nothing on "from among the milled cards" (Dredger's Insight and twelve more), so
the brief's "`caused_by: Milled`" is not Dredger's Insight's form and is not written; the
read below takes both. `test_milled_card_put_canary` now checks the written target against
Dredger's Insight's record and still fails (RETIRE-READY) once phase types the put as
anything but the zoneless `Or`; tried on a copy of the snapshot with Lluwen's raw record
rewritten in phase's form: the canary fails, every Lluwen test passes.

### The reader

No shared read gave a tracked set's zone: `filter_inzone_zones`, `filter_named_zones` and
`zone_change_origins` read a filter's own zone, and `acts_on_earlier_result` finds the
clause a tracked set names. Two changes in `_card_ir/crosswalk/reads.py`:

- `milled_set(root, effect_node)`, new: the `Mill` whose cards an instruction acts on,
  where its target is a tracked set (`TrackedSet` / `TrackedSetFiltered`, stamped as
  caused by nothing or by `Milled`) and the nearest earlier clause of its chain
  (`acts_on_earlier_result`) is a mill into a graveyard (a `Mill` to another zone is no
  mill: Scroll Rack's swap, as `mill_reaches_you` says).
- `zone_change_origins(node, root=None)`, parameterised: given the ability's root, an
  instruction with no origin and no zone of its own whose target is such a set takes the
  mill's destination, the graveyard (CR 701.17a). Without the root, unchanged, so its three
  callers (`mana_and_wipes`, `death_life`, `reads`' own) move on no card.

Read by two readers, each where it lost the card:

- `draws._library_put`: a put whose filter names no zone asks `milled_set`; its zone is
  `zone_change_origins(node, root)` and who gains is the mill's own player
  (`reads.instruction_player` on the `Mill`, your library milled: yours). The link is the
  one main read off the wider form, field for field.
- the `topdeck_stack` lane (`lanes/card_advantage._topdeck_stack`): a put on top of a
  library of a milled set whose mill reaches your library (`mill_reaches_you`, CR 701.17a:
  your cards, back on your library) stacks your library, its subject the zone
  `zone_change_origins` gives (`graveyard`).

### What does not come back, and why

- `creature_recursion|you|library`: the lane reads `crosswalk.graveyard_recursion`, which
  takes a put on a library as recursion only where the put's own filter names the
  graveyard (`InZone`), and a tracked set's filter names none. The lane's own decision,
  stated here: a recursion returns a card that was in the graveyard before the ability
  began (Volrath's Stronghold, Haunted Crossroads); a card milled by the same ability was in
  the library then, so the put is no recursion.
- The commander need "Creature Land cards reaching your graveyard": it was built by
  `need_builders._graveyard_take_needs`, which reads the target filter's own `InZone`
  (`filter_inzone_zones`), which a tracked set does not name. The put picks only among the
  cards Lluwen milled, so no other card's milling, discard or sacrifice feeds it.

Tests (`tests/mtg-utils/test_links_milled_set.py`, real cards): the shared read on Lluwen's
put and Dredger's Insight's (the graveyard given the root, nothing without it) and on
Dimir Machinations and Scroll Rack (no milled set); Lluwen's one `select` link (yours,
from the graveyard, one card) and cards gained equal to Glowspore Shaman's on the three
boards; its `topdeck_stack|you|` and `|graveyard` keys; no `creature_recursion` key; no
"reaching your graveyard" need on the Commander and Historic Brawl boards. Each mutation
fails named tests (on a scratch copy): the card-draw reader off (seven), the lane's arm off
(one), the root path of `zone_change_origins` off (ten), the row writing the wider form
again (the recursion and need tests and the canary: five), the row removed (nine). Dredger's
Insight is new in the snapshot (`build-card-snapshot`: one record added, none changed).

Lluwen's second ability ("Create a 1/1 black and green Worm creature token for each land
card in your graveyard") gives it no need for land cards in the graveyard: the need
builders read a graveyard count only in a condition. Listed in the backlog; nothing built.

### The census

`census.txt` (phase's v0.133.0 card-data, every face corrected and loaded): of the eight
faces with a `PutAtLibraryPosition` after a `Mill` (four right after one) the row reaches
Lluwen alone, as before. `milled_set` holds on 67 instructions of 65 faces: 54 move cards
into a hand (`ChangeZone` 48, `ChangeZoneAll` 6), 10 onto the battlefield (8 and 2), two are
plays (`GrantCastingPermission` of a `TrackedSet`: Ark of Hunger, Tablet of Discovery) and
one puts a card on a library, Lluwen's. The two readers read only puts on a library, so
they reach Lluwen alone. (The review counted 67 raw bodies with a `TrackedSetFiltered`
after a mill anywhere earlier in the chain, 57 into a hand and 10 onto the battlefield; this
count is of the instructions whose nearest earlier clause is the mill, once corrected.)

### The proof

The in-repo kit (ADR-0072). A quick dump of d11da0c3 against main's baseline (`q1-d11da0c3/`,
`verdict-q1-d11da0c3.txt`: one dirty card per format, its clean-card samples of 300 equal),
then the full dump of d11da0c3, the last code commit (`d11da0c3/`, `SRCHASH` 6903e28a…), and
`proof-kit verdict` against main c36f13e7's baseline `96f49f39…` (`verdict-d11da0c3.txt`;
the kit's code is main's, unchanged on this branch):

- numbers: no card moves on any value (35,447 cards, 850,728 cells), so Lluwen's removal
  number stays 0 on both sides of the three boards, its cards gained 0.2069 / 0.2146 /
  0.2182 (Glowspore Shaman's), its token count 0.1713 / 0.3625 / 0.3226; card basics,
  need-read numbers and link values: none;
- link facts: no card differs (Lluwen's `select` link is the one main read off the wider
  form, field for field: yours, from the graveyard, one card, optional), none loose;
- lanes: one card, Lluwen: `creature_recursion|you|library` out, nothing in
  (`topdeck_stack|you|` and `|graveyard` kept; `lluwen-lanes-diff.txt`);
- need pages: on both the Commander and the Historic Brawl boards one need on the base side
  only, Lluwen's "Creature Land cards reaching your graveyard" (`edicts_your_cards` for
  `Creature` and `Land`), the one commander whose need list differs; no DUMPED page changes in
  order or in values (the kit dumps only the link needs). Lluwen leaves every page keyed
  on `creature_recursion` that the kit does not dump. That includes the "cards leaving
  your graveyard" need, which ten commander-eligible cards' triggers open (Quintorius,
  History Chaser checked: `satisfies` True on main, False here). By its text Lluwen does
  feed that need (the backlog);
- the table scan: 31 rows, none not ok.

VERDICT: TUNER-READ VALUES MOVED (scoring run needed): lanes on 1 cards; need pages
(Commander board): 0 in order, 0 in values, 1 needs on one side only; need pages (Historic
Brawl board): 0 in order, 0 in values, 1 needs on one side only. Every move is Lluwen's and
is the fix; no scoring deck holds Lluwen (the review's H).

CI's checks on d11da0c3 (`ci-d11da0c3.txt`: green) and the standing checks on the branch's
last commit, this documentation's (`standing-checks-b80ac9ae.txt`), are in the outputs. `misparsed_shapes` gains no row: this
slice changes one row's written form.

### The review and the scoring run

An independent review (`~/mtg/tuner-work/cause-graph/drafts/review-lluwen-milled-set.md`)
read Lluwen, Dredger's Insight and Glowspore Shaman from their text and raw records,
recounted the milled sets from the raw records (67 instructions on 65 faces, every one
naming the milled cards; none names an earlier set or is milled into exile), recomputed
Lluwen's cards gained by hand (0.91892 x 0.95 x 1/4 = 0.2182 on Commander) and ran each
mutation against a named test: MERGE AFTER TEXT FIXES, applied in ad6a1db6. Its one finding
of substance: the kit dumps only the link needs, so the proof did not see Lluwen leave the
"cards leaving your graveyard" pages, where the wrong recursion key had put it; by its
text it belongs there, as every other milled-set put does, and none was ever on them. The
coordinator's decision (a small per-card reading, under the owner's delegation): merge as
built, and read a put of milled cards as a card leaving your graveyard in a scored slice
of its own (the backlog). Scoring run N170 on ad6a1db6 against N169: 0 changed swap pairs
on the 25, the held-out 20 and the fresh decks.
