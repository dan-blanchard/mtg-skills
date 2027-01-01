# The builder's map: read FIRST, explore after

Paths are repo-relative. `SRC` = `mtg-utils/src/mtg_utils/`; `links/` =
`mtg-utils/src/mtg_utils/_analysis/links/`. Line numbers were taken on main `5d69c7991`
(2026-12-17); if a name moved, `grep -n "^def NAME"`. `tests/mtg-utils/test_dev_map.py` checks
that every `file:line` below names a file that exists with at least that many lines, and
that every backticked repo path exists: an entry that moves or is deleted fails it, so
update this page in the commit that moves it.

## 1. A link family (example `links/enters.py`, 1267 lines)
- Record: `@dataclass(frozen=True) class EnterLink` (enters.py:403). A FACT is a field saying what
  the tree says (`verb`, `from_zone`, `zone_whose`, `under`, `itself`, `types`, `creature`,
  `narrowed`, `count`:441), never a verdict or number; each has a `#:` comment naming its read.
- Builder: `_link` (1055) from a `_Read` (564); `_unit_links` (1142) per unit; `_tree_links`
  (1189) adds the ability key, the use facts (`deaths.unit_use_facts` deaths.py:6403,
  `USE_FACTS` :6375, `ability_key` :6439) and the conservative rule's words (`unpriced`).
- Memo: `enter_links(tree)` (1245) = `memo_on(tree, "_xw_enter_links", fn)`
  (`_card_ir/crosswalk/reads.py:12832`); `card_enter_links(card)` (1252, `@card_read`,
  `_analysis/card_reads.py:76`) walks faces by `_card_ir/trees.py:1141 trees_for`.
- A family on the shared use machinery (the newest, 2026-12-18): `links/taps.py` (`TapLink`,
  `card_tap_links`) carries the use facts by name (`boosts.BoostLink`'s) and fills them by
  `boosts._with_use_facts`, so `life_impact.uses` and `impact.timed` read the link as it is; its
  events number `links/tap_impact.py` (`permanents_tapped`: three units never added).
- The newest events family (2026-12-18): `links/mill.py` (`MillLink` :99, `card_mill_links`
  :304) reads whose library by `reads.mill_reaches_you` / `mill_reaches_opponent`; its number
  `links/mill_impact.py` (`cards_milled` :236: yours and theirs, one unit, never added).
  A look's rest (`LOOK`) and manifest dread's other card (`DREAD`) are links of it too.
- The generic events family (2026-12-19): `links/effect_events.py` (`EffectEventLink`, `card_effect_event_links`, the table
  `data/effect_events.json`); its number `links/effect_events_impact.py` (`events`); the units it reads,
  whole or, beside a counted effect, for what nobody answers (`alongside`), are `families.effect_event_links`'s (class E without it, at call time).
  A condition phase dropped from a line: `_card_ir/dropped_conditions.py` (and the table's `open` rows).
- The locks family (the quick pass, 2026-12-19): `links/locks.py` (`LockLink` :90,
  `card_lock_links` :272) reads a static's combat restriction or ability removal on an Aura's
  creature or a group by `taps._object_facts`; its number `links/lock_impact.py`
  (`creatures_locked` :197: four units never added; `zero_word` :124).
- RULE: link code reads the TREE, never a clause's text, `.raw` or `.description`. Guard:
  `tests/mtg-utils/test_links_read_the_tree_guard.py` (`test_the_links_read_no_clause_text`
  :187, `test_the_links_keep_the_rule` :195, `test_the_rest_only_shrinks` :229). A parse gap is
  closed in `_card_ir/` by a RULE for the sentence's pattern, read from the printed words and phase's parse
  (`_card_ir/oracle/`, our own parser: `instruction`, `condition`, `one_thing`, `RULES`; `slots.py`, the facts phase's types have no place for; a `misparsed_shapes` row for a shape phase misreads, + `retirement_canary`,
  else a recovery mark), or it stays unread: never the card's words said otherwise, never one card's structure.
- Lines read wrongly (`_card_ir/open_lines.py`): `data/open_lines.json` (`open_words`, keyed on phase's whole reading; `holds`: found by its place, `only`: on one card) leaves one open
  with its word (`links/opened.py`: `open_lines`, by row or by shape; `as_read` takes them out of
  every number; `families._open_faces`); tests `tests/mtg-utils/test_misreads_third_part.py`.
- Shared reads: `_card_ir/crosswalk/{reads,boosts,protection,core,perpetual}.py`. `reads.py` has
  ~800 defs: never Read it; `grep -n "^def .*<word>" SRC/_card_ir/crosswalk/*.py`. Examples:
  `graveyard_recursion` (reads.py:3096), `puts_under_your_control` (:3046),
  `recursion_card_types` (:3189), `filter_can_name_creature` (:16158), `boosts.boost_recipient`
  (boosts.py:511). Extend by a parameter; never clone. A name bound twice in `links/`, `lanes/`
  or `crosswalk/` fails `tests/mtg-utils/test_no_duplicate_bindings.py`.

## 2. A number (example `links/arrivals_impact.py`, 1071 lines; also `links/mana_use.py`)
- Docstring (1-130): unit, CR lines, owner decisions. Words are module constants (`WATCHED` :144
  ... `NO_VIEW` :158, `CAPPED` :217, tuple `WORDS` :181): why a link counts 0 ("unsized: ...").
  Statuses `MEASURED`/`CARRIED`/`STATED` :235-237; input names `SUPPLY`..`MIX` :225-230.
- Record: `Part` (306: `value`, `status`, `why`, `inputs`); `Arrived` (321: four event parts,
  `presence`, `left` = links counted 0 with word, `reading`, `supply_status`; `.events()`,
  `.worth`); `Events` (273). Entry: `arrivals(card, board, *, timed=TIMED)` (989); per link
  `link_arrivals` (used families.py:446); timing `arrival_rows` (530).
- `quick_reading` (the quick pass's rows Q4.1-Q4.7 for the arrivals words, a noncreature card's by its own kind in `_of_a_kind`; `_supply_word` is link_word's tail)
- mana_use.py: `ManaUsed` 179, `card_link_word` 601, `link_used` 610, `mana_with_a_use` 647;
  a cast at another cost: `cost_changes.OTHER_COSTS` (keyword, rule, what else it takes), its share `data/cheaper_casts.json`,
  a saved mana that had a use (decision 114): `cost_impact.USED` (`yours_used`, `own_arrival_used`),
  `_with_a_use`, read through `mana_use.saved_share` (its walk `_Shares.spent`);
  `mana_impact.uses` :313. Extra land plays (slice M3) read the land lead:
  `mana_impact.lead_kind` :795, `_land_lead` :831 (from `_had_a_use` :728), inputs
  `data/land_lead.json` (`impact.land_lead_input` :419).
  A land drop's lost mana: `mana.TAPPED_ENTRY` links (`_tapped_entry_links`, `_fetched_entry_links`,
  `_kept_entry_links`), priced by `mana_impact.tapped_entries_price` / `_played_price` (rows LP.1, LP.2).
  Batch Q5b: `mana_use.reads_as_a_ritual` :558, `_as_a_ritual` :574 (row Q5.4);
  `noncreature_impact._board_sweep` :666 (row Q5.5, `SWEEP_QUICK` :263).
- "No numeric literal but 0 and 1": `test_the_code_holds_no_input_number_of_its_own`
  (`tests/mtg-utils/test_links_arrivals_impact.py:521`, an `ast` walk, `numbers <= {0, 1}`);
  each number module has a copy (`test_links_mana_use.py`, `test_links_draw_impact.py`, ...).
- Inputs: `data/*.json` through `impact._figure(*path)` (impact.py:329) and typed readers
  `power_kept_input` 341, `body_presence_input` 359, `graveyard_supply_input` 378,
  `mana_use_input` 399, `counter_input` 419; `arrivals_impact.inputs_value` (355) reads
  `data/general_inputs.json`.
  A removal spell of size 2 or less held until such a creature is there:
  `impact.held_for_its_size` (which spells), `size_wait_read` (the figure, limited alone),
  `DeathLink.size_wait`; `general_inputs.json` `waits_for_its_size`, row R3.3.

## 3. The board: `links/impact.py` (6142 lines: Read ranges only)
`Board` frozen dataclass :802. `LIMITED` :2080 (measured), `BRAWL` :2134, `COMMANDER` :2227
(modelled; "own timing, carried worth"; inputs limited's STATED unless commented at the board).

| field (line) | meaning | marks |
|---|---|---|
| `reaches` 814 | index N: share of games lasting N own turns | L measured; B engine; C `impact/reaches.py` |
| `survives_creature/_other` 828 | share in play K own turns after cast | L measured (E19); B/C creature modelled, other limited's |
| `survives_rock/_mana_creature/_land/_planeswalker` 893-920 | mana number's per-kind stay | L measured; B/C stated |
| `opponents`, `creatures`, `your_creatures`, `arrivals` 830-843 | counts at end of own turn | per board |
| `your_spread`, `their_spread` 858 | creature-count spreads (`links/spreads.py`) | L fit; B/C rough |
| `token`..`other_narrowing` 931-986; `toughness_at_most`, `cards_seen`, `removal_*` 862-877; `timed_*` 1002-1018; `presence` 1054; `your_deaths`, `attack_rate` 1179-1207 | narrowing shares (`Board.reads` :1580), template rows, timed removal, body presence, event rates | limited's / pinned data |
| `arrival` 1022 (`Arrival` :534), `stay_by_copy` 1036, `stay_by_cast_turn` 1046 | when cast (the two halves of an Adventure or Omen card apart: `as_permanent`, `as_spell_half`); stay | L E29 (`arrival.json`, its block `halves`, its block `past_seven` for a card of eight mana and more that nothing makes cheaper: `past_the_table`, asked by `ways._at_its_price`; `stay.json`); B/C "limited's hold (stated)" |
| `your_mana`, `use_grid`, `spare_mana`, `activations`, `event_rate` 1125-1167 | mana/use | L measured, others carried |
| `your_life`, `life_kept`, `their_hand`, `your_greatest_power`, `all_greatest_power` 1223-1306 | life, hand, power | B/C engine, rough |
| `hand_land_share` (the share of lands among an opponent's held cards: reads `general_inputs.json` `stated.hand_land_share`) | draws' hit share | stated, every board |
| `their_artifacts`..`their_lands`, `tapped_land_cost`, `singleton`, `second_copy_seen` 1269-1338 | noncreature supply, land price, deck rules | pinned data |
Shared machinery (each the ONE place):
- `draw_impact.cards_lost(card, board)`: the discard parts, uses by `life_impact.uses`.
- Life on the card's own combat damage: `life_impact._routes` (the draw's `skip_wait`), `left_word` (every word of a life link), `condition_word`;
  what the controller of an object draws: `draw_impact.theirs_alone`, `theirs_drawn`; tests `test_links_combat_life.py`, `test_links_theirs_drawn.py`.
- An amount an instruction counts (life first): `how_many.amount_key` / `amount_on` (another creature's toughness, a mana value by where the object is, excess damage; `makes_its_own`), carried by `LifeLink.amount_key`, read by `life_impact._counted_amount` (rows LA.1, LA.2; words `amount_word`); tests `test_links_life_amounts.py`.
- A replacement that does its own event again: `DrawLink.repeats_event`, `draw_impact._past_the_event`; a target's loss beside its draw: `LifeLink.with_a_draw`, read by `life_impact._side`; tests `test_links_that_many.py`.
- `uses(link, mana_value, board, side=None, stays="", made=None)` impact.py:4072: expected uses
  over a game; a link counts every turn only if `unpriced` is empty and every narrowing token is
  read, else once. Family copies: `life_impact.uses` :451, `mana_impact.uses` :313,
  `draw_impact.uses` :491.
- `use_turns(delivery, mana_value, board, *, repeatable, ...)` :3522: the own turns a use
  can fall on, weighted. `paced(count, link, mana_value, board, *, repeatable, start, ...)`
  :3846: holds `count` to what the link's facts allow (counter-fed uses).
- `Board.arrival.turns(first, reaches, cls)` :583; `cast_by(mana_value, board, stays=None)`
  :3117 (here, NOT `cast_turn.py`, which holds `sweep_cast_turn` :105, `cost_feature` :193,
  `miracle_cost` :242, `suspend_turns` :277). `reaches` is the Board field (814).
- The options of a choice (decisions 122 and 125): `links/choices.py` (`Option`: which choice, which
  option, how many one use takes of how many printed; `option_of(tree, unit, mode=, node=)`,
  `card_options(card)`, `spell_modes`, `loyalty_of`; `is_given_up`: a Spawn's body or its mana, no mode), carried as `option` by every link class but the
  locks' and the waits'; how many a use takes: `core.modal_choices`. A mark: no number divides by it. A card read for
  one option: `card_reads.part_of` (`whole`, `of_part`; `impact.as_chosen`); its figures by option
  `value_readout.option_readouts`, the uses by turn beside them `Family.turns` (`UseTurn`); tests
  `tests/mtg-utils/test_links_choices.py`, `tests/mtg-utils/test_links_walker_turns.py`.
- `count_once_ceiling(once, again, used)` :6093: a held-back link takes the repeat reading only
  where it has fewer expected uses.
- `life_impact.reading(link, card, board)` :590. One condition value: `draw_impact._condition
  (note)` :405; `delivered_share(link, note=)` :411 multiplies it in (one general share).

## 4. An inputs file (example `data/graveyard_supply.json`)
1. A SAVED script outside the repo writes it from a measurement's outputs under
   `~/mtg/tuner-work/cause-graph/impact/<slice>/`: here `impact/graveyard-supply/arrivals_inputs.py`
   (`meta.written_by`); also `impact/body-slice-2/body_inputs.py`, `impact/e29_board_tables.py`;
   a RE-CUT of a measured table by a new script, its known answers first:
   `impact/narrowed-boosts/b7a/recut.py` (M-B0's per-id table into `boost_inputs.json`'s `narrow.printed`).
2. JSON `meta`: `what`, `unit`, `population`, `boards`, `statuses`, `sets`, `sources` =
   `[{"path", "sha256"}]` per source file, `written_by`. (`arrival.json` uses `source`; there is
   no `provenance` key.) Never hand-edit.
3. Pin test `tests/mtg-utils/test_links_graveyard_supply.py`: `test_the_data_file_is_the_scripts_
   byte_for_byte` :34 (sha256 of the file), `test_the_input_says_what_it_is` :41 (checks sources'
   digests), `test_three_cells_against_the_run_json` :90. Same shape: `test_links_body_presence_
   inputs.py` :34/:178/:192.
4. Read it by a typed reader in `impact.py` (section 2). Never append to a measurement's files:
   a new run is a new folder.
## 5. Registry and readout
- `links/families.py` (1343 lines). Units are constants gathered in `UNITS`; `Figure(part, value,
  unit, status, words)` :204; `Read` alias.
- `Family(...)` :224 arguments: `name`; `built(card, side)` all links; `counted(card, side)` the
  ones the number counts (None: no number); `value(card, link, side, board, note)` one link's
  number; `status(input, link, board)` measured/carried/stated; `why(card, link, board)` word for
  a link counted 0; `unit(link)` key `<face>|<index>`; `role(link)` "effect"/"cost"; `sides`;
  `read(card, board, deck)` the card's figures; `label`; `units`; `note(card, link, board)`;
  `left(card, link, side)` the word for a built link its number does not count (the leave
  family's `_leave_left`; else "not counted").
- `CardFamily(name, row, read, label, units)` :875 (whole-card number); `FAMILIES` :717,
  `CARD_FAMILIES` :1008; arrivals `_arrivals_value` :446, `_arrivals_read` :557; `card_row` :1203
  is the coverage row. A new number = ONE new row, same slice.
- A card-level number is ONE `CardFamily` row (its `row` goes into `card_row` under its name; a
  keyword row it answers is classed in `ability_classes`): `body` (`_body`, `_presence_read`) and
  `ambush` (`_ambush` families.py:1400, `_ambush_read` :1417; the keyword row
  `ability_classes._ambush_keyword` :632). The flash ambush `links/ambush_impact.py`:
  `ambush(card, board)` :224, the population `ambush_row` :192, inputs `data/flash_ambush.json`
  (`ambush_inputs` :123).
- Bodies made that are no token (batch A5): links `links/bodies.py` (`MadeBodyLink` :539, `card_made_body_links` :593), number `links/made_body_impact.py` (`made_bodies(card, board)` :171, `link_value` :161, `zero_word` :138, words `WORDS` :83); rows A5.1 and A5.2 of `data/quick_pass.json`; reads `arrivals_impact.stock` / `arrival_rows`.
- HOW OFTEN AN EVENT COMES, for every family: `links/how_often.py` (`event_of` names a
  trigger's row, `sides` its counted rate on your turn and after it, `over` its uses over a
  stay); `links/fed.py`: what the card's own lines bring beside it (`_KINDS`: a family's
  number counts it); `links/aimed.py`: a spell of yours aimed at a creature. A hand check: `tests/mtg-utils/test_links_readers_pins.py`.
- HOW OFTEN A CONDITION HOLDS, for every family: `links/holds.py` names what a typed condition asks (`turn_asks`, `asked`: one key, a number, "another"); `links/gates.py` gives its counted chance by own turn (`when`; `Gate`) and hands it to a link: `on` (draws, life, mana: the line's gates, both arms of an "instead"), `by_turn` (taps, mills, takes), `lifted` / `share` / `settled` / `arm_share` (one share over the card's turns: arrivals, cost changes, removal, tokens), `on_its_attack` (a body's "can't attack unless"). Test `test_links_reads_cond.py`.
- A LINE THAT COUNTS THE COUNTERS ITS OWN EARLIER USES PUT ("a burden counter, then a card for each"): `links/growing.py` (`of_line`, `grown`), a gate of its own kind in `links/gates.py` (`by_its_uses`); tokens ask it in `impact._body_routes`. Test `test_links_readers_code.py`.
- HOW OFTEN A LINE'S CONDITION WAS MET BY ITS OWN LOG (the second of a turn, a forage, a hand played out, a hit or a spell a line waits for, the size of
  a use two creatures make): `own_counts.second_share` / `followed_up` / `small_hand`, `Use.accepted` / `size`; without a count the deck's share and a word
  of `errs` (`A_SECOND_LAND`, `AN_EMPTY_HAND`); tests `test_links_how_often_a_line_comes.py`.
- A TRIGGER HANDED TO THE CREATURE A CARD IS ON ("Equipped creature has 'Whenever this creature attacks, ...'"): `how_often.of_its_bearer`, `boost_impact.bearer_turns` / `bearer_fires` / `on_its_bearer`, the door `impact.given_fires`, the links' `given_event`; its own count on limited `own_counts.handed_lines`, `handed` in the file; tests `test_links_granted_lines.py`.
- WHICH WAY A COUNTED READING ERRS, said beside the figure in the readout (HIGH, LOW, STATED): `links/errs.py` (`of_link`, `of_event`, `of_gate`, `said`), the table's rows with an `asks` block (`R2E.*.j2`: keys of `how_often` and `holds`, and the `amounts` an amount counts), read by `value_readout._said` alone; no figure or status moves. Test `test_links_errs.py`: a new key of either reader takes a row there.
- How many tokens a use makes and how often a repeating maker's condition holds: `links/token_counts.py` (`number_on`, `holds`, `unread`, `cast_for`; facts `BodyLink.counts`, `asks`, `price`), read by `impact.body_worth`; test `test_links_token_counts.py`. How a card's makers come together: `impact.makers_added`, `BodyLink.uncounted_event` (an alternative, no addend; whether a row holds an event: `how_often.row_holds`), `token_counts.given_to_another` (a token given up for another), `token_counts.used_share` (how many of a card's Foods, Clues or Treasures are used for themselves: a Food by its sets, less where the card gives Foods up, `gives_up`), `token_body_impact._one_of_a_name` (a legendary token made twice); test `test_links_makers_added.py`.
- A made token's body, copy and own one-turn boost (rows TK.1 to TK.3): facts `links/token_bodies.py` (`TokenBodyLink`, `token_face`), number `links/token_body_impact.py` (`token_bodies(card, board)`; `impact.body_worth`'s `price`); tests `tests/mtg-utils/test_links_token_bodies.py`. A creature token of an unread size leaves its line open (`links/answers.py`: `NO_SIZE`).
- Read wrongly, fourth part (`misreads-4`): counters a creature arrives with `arriving_bodies.arrives_with`, what a bearer must be `boost_impact.bearer_fits` (`BoostLink.bearer_is`), `deaths.already_left`, `deaths.lowers_itself_by_choice`, `creature_body.CHANGES_HANDS`; tests `tests/mtg-utils/test_misreads_fourth_part.py`.
- A creature put into play, its body (batch arriving-bodies): `links/arriving_bodies.py` (`arrivals(card, board)`, `link_arrived`, `way`, `returns`, `body_worth`, `asked`); counted shares `data/returns.json` (`impact.returns_input`); rows AB.1-AB.7; test `test_links_arriving_bodies.py`.
- Bodies that are not the creature printed (batch B1): facts `creature_body._own_size`, `_station_tier`, `_lifted_by`; readings `body_presence`
  `_bodies`, `_crewed` (`crewable`, `crew_rent`), `_charged`, `_held_back`, the one fixed body others read `usual`; rows B1.1 to B1.5; tests
  `tests/mtg-utils/test_links_bodies_unread.py`.
- Batch B3 (rows `B3.1`-`B3.6`): amass, incubate, a target player's token and later bodies in the same two modules
  (`bodies._counted_bodies`, `made_body_impact._army`, `use_profile`; the use facts on `MadeBodyLink.use`); an Aura's
  lock in points `links/lock_impact.py` `body_locked` (times the share of the turns its Aura stays,
  `data/lock_auras.json` by `lock_inputs`); tests `tests/mtg-utils/test_links_bodies_made_locked.py`.
- An exile until the card leaves (Banisher Priest): `links/impact.py` `kept_away` (the share of the creature's turns it
  lasts, `data/exile_until.json` by `exile_until_input`), read by `impact` on the opponents' side and by the registry's
  link rows; tests `tests/mtg-utils/test_links_exile_until.py`. A return to hand (Unsummon) and airbend: the same
  `kept_away`, until the creature is cast again (`_away_until_cast_again`, `data/bounce_away.json` by
  `bounce_away_input`); tests `tests/mtg-utils/test_links_bounce_away.py`. Put into its owner's library (Griptide): the
  same `kept_away` by the place (`reads.library_place`, `DeathLink.place`, `impact.library_row`), the draw it costs them
  `draw_impact.theirs_not_drawn`; tests `tests/mtg-utils/test_links_tuck_away.py`. A card exiled from a HAND until the
  permanent leaves (Deep-Cavern Bat): `impact.withheld`, off the same file, for `draw_impact.link_lost`.
- Cast face down (batch B5): `links/face_down.py` (`presence(card, board)`, the registry's body: the better of a morph's two castings,
  `Presence.castings`; `turning`, `turned_up`), row B5.1; the castings as options `choices.CASTINGS`, `turning_cost`, `_cast_options`; a creature that
  enters tapped `body_presence._entered_tapped` (row B5.2); tests `tests/mtg-utils/test_links_face_down.py`.
- An opponent's creature taken (batch CT): the facts `links/takes.py` (`TakeLink`, `card_take_links`: how long it is held, whether it
  fights), the number `links/takes_impact.py` (`creatures_taken(card, board)`: four parts never added; `held_share`; `zero_word`), rows
  CT.1 and CT.2; a card exiled from an opponent's own hand `draws._named_player_before`; tests `tests/mtg-utils/test_links_takes.py`.
- Spells cast from a graveyard, counted mills (batch CT, second part): `draws._spell_from_a_graveyard` (a `play` link), what a mill counts `mill._counts_what`, read by `mill_impact._amount`; rows CG.1, CM.1; a creature's own graveyard cast is an enter link of route `cast` (`enters._cast_itself`, price `arriving_bodies.price`); the lines
  the removal number carries `ability_classes._ends_its_exile` (N23), `families._ended_and_gone` (N24); tests `tests/mtg-utils/test_links_used_again.py`.
- A size by the cards in graveyards (batch BB, second part): `creature_body._buried` (the key `grave:<whose>:<kind>`), `_laid` (Toph's own
  counters); `body_presence.buried` reads `data/graveyard_counts.json`; rows BD.1, BD.2; tests `tests/mtg-utils/test_links_body_counts.py`.
- A permanent that becomes a creature, a copy (batch BB, third part): `links/animated.py` (`presence(card, board)`, the registry's body in front of
  `back_face`'s; `becomes` the typed shape, `asked` its mana), rows BF.1 to BF.3; tests `tests/mtg-utils/test_links_animated.py`.
- A land that is a creature for good: `animated.LAND`, `_land_for_good` (R8.2); a land's own attack trigger, `ability_boost_impact.WOKEN_ATTACK` (R8.1); a keyword choice,
  `_best_keyword` (R8.4); tests `tests/mtg-utils/test_links_road_boost_keywords.py`.
- A permanent that becomes a creature for a while (slice `becomes`): `bodies._animated_bodies` (kind `ANIMATED`, how long `lasts`), read by
  `made_body_impact._bodies_worth`; a Vehicle woken without its crew `animated._woken`; craft and a Vehicle on the back `back_face.way`
  (`CRAFT`); another size on your turn `creature_body._own_turn`; rows BC.1 to BC.5; tests `tests/mtg-utils/test_links_becomes.py`.
- A land that fights for a turn: `bodies._animates_itself` (`MadeBodyLink.itself`, `brings`), row R6.3; a land found tapped that its use untaps:
  `mana.UNTAPS_WORD`, `mana_impact._stays_tapped`, rows R6.1, R6.2; tests `tests/mtg-utils/test_links_road_lands_mana.py`.
- The creature on the back face (batch BB): `links/back_face.py` (`presence(card, board)`, the registry's body: the card's two faces as one
  permanent; `turning` what turns it, `turned` the share of copies turned over, `back`), rows BB.1 to BB.7, the counted shares `data/back_faces.json`;
  its size `creature_body.back_body`; tests `tests/mtg-utils/test_links_back_face.py`. A card counted on its OWN cell (the file's `cards`):
  `back_face.counted`, `stands`, `back_stays` (a back that leaves again), `chapters_reached` with `impact.chapter_share`, how often it comes `impact.comings`, `faces._again_boards`, one that turns by rule `nth_event.at_your_end_steps`, rows C3E.stays and C3E.again; a craft by its own returns `Turning.crafted`, `_crafted_by`; the line that turns the card over `impact.as_it_turns` (`Face.lines`); tests
  `tests/mtg-utils/test_links_own_cell_backs.py`.
- A two-faced card's lines (slice `back-lines`): `links/faces.py` (`reads(card, board)`: each face a card of its own with its board, `TurnedOver`),
  `impact.Face` on the board (`Board.face`, read by `_still_out`, `once_after`, `leave_turns`), `back_face.way`, `deaths.turning_counted`; the registry
  reads by it in `families.rows_by_face`, `read_by_face`, `learned.learned_lines` and `impact.impact` (a face at a time); tests `tests/mtg-utils/test_links_faces.py`.
- A prepare spell on the turns its card's line prepares it (row PS.1): `faces._prepared`, `faces.Prepared`; tests
  `tests/mtg-utils/test_links_prepared_spells.py`.
- A Room's two doors (row R2W.doors.w4): `faces._doors`, `door_first` (which half is cast, `data/back_faces.json` `door_first`), `_door_board`
  (cast outright or opened later, one arrival `DoorOpens`, one stay `DoorStays`); tests `tests/mtg-utils/test_links_room_doors.py`.
- Another copy of the card in the library (rows R2N.G4, R2D.G4): `reads.asks_own_name`, `EnterLink.own_name`, `DrawLink.own_name`,
  `card_kinds.own_copies`, `no_second_copy` (`data/kinds_in_decks.json` `named`); tests `tests/mtg-utils/test_links_own_copies.py`.
- A body by its size (2026-12-24): `body_presence.rent_of`, `stock_of`, `size_worth`, `figures_of` (`_by_size`, `_listed`; the inputs
  file's `curve`), `keyword_rent_of`; by kind still, beside a boost, `rents_by_kind`; tests `tests/mtg-utils/test_links_body_curve.py`.
- Hard to block, slow to untap (batch B5b): facts `reads.own_evasions`, `own_untap_units`, `untaps_each_step`; readings
  `body_presence.evasion_share`, `_premium`, `_held_back` (rows B5b.1 to B5b.3); inputs `impact.evasion_input`
  (`data/evasion.json`); tests `tests/mtg-utils/test_links_evasion.py`.
- The one-shot saves (slice P3a) `links/save_impact.py`: `saves(card, board)` :805, `link_save`
  :731, the row rule `save_row` :320 (words `WORDS` :156), the per-seen read `per_seen` :541,
  inputs `data/protection_saves.json` (`save_inputs` :274); a save an ability brings `use_word` :479, `_by_use` :595 (rows B9.1 to B9.3, B9.7: what a use gives up `_to_give` :414); a mode, a group, an adventure `_alone_row` :405 (rows B9.8 to B9.10; tests `tests/mtg-utils/test_links_saves_paid.py`); dispatched from
  `protection_impact.link_protected` (:810), its points added in `protected` (:846, `_with_saves`
  :885); the kept creature's worth `protection_impact.kept_worth` (:584); a board's casts by turn
  `impact.cast_turns` (impact.py:3162).
- A price of several at once, and waterbend: `links/at_once.py` (`spends`, `held`, `most`, `on_turns`), read by `impact.paced`;
  tests `tests/mtg-utils/test_links_at_once.py`.
- A land's own ability whose cost is the land (slice shapes-lands): `links/land_uses.py` (`kind` puts the counted cell on the use kind, `uses` its turns, `cycled` a land cycled from the hand), read by `impact.use_turns`, `paid` and `draw_impact`; data `data/land_uses.json` (`given_up` by the mana asked, `given_up_with` by a second permanent given up, `beside_fetch`, `cycled`); tests `tests/mtg-utils/test_links_shapes_lands.py`.
- A spell that pumps EVERY creature of yours: `links/trick_impact.py` (`_for_all` says which spell, `_of_all` reads the `ALL|...` rows of `data/trick_inputs.json`, once a cast; rows PA.1 to PA.7); test `test_links_pump_of_all.py`.
- What a one-turn pump does by what it gives: `links/trick_impact.py` (`Given`; `_kept` by toughness, `_dealt` by power and keyword, `_keyword_beside`
  for a keyword on one creature its row does not know; rows PG.1 to PG.6; several raises on one creature or each on its own `_wide`, the modes one cast takes
  `_over_modes`, both by `_rank`, points in one unit, row B6.13; modes a cast pays for together `_of_one_cast`; a second effect given "instead" `_takes_its_place`; lifelink by all the power given `_power_given`), the cells `rows.*.split` of `data/trick_inputs.json`; an Equipment's equips
  beside a triggered boost `boost_impact.equip_mana`; tests `test_links_what_a_pump_gives.py`, `test_links_boost_attached.py`.
- Your own creature in the fight your card starts: `links/fight_impact.py` (`fighter_lost(card, link, board)`, a loss a cast; its cells `data/own_fighter.json`; rows FI.1, FI.2), read by `families._leave_read` as the part `yours: your creature in the fight`; test `test_links_own_fighter.py`.
- Every price no effect's number holds (slice prices-1): `links/prices.py` (`prices`, `no_figure_says`; the card family `prices`): creatures tapped before combat, enlist, +1/+1 counters taken off, cumulative upkeep, a land that exiles itself. What an equip's price is paid for `boost_impact.equips_paid`; a price given in place of mana `ways.beside_price`, its way `value_readout.way_readouts` (`gives`, `saves`); the prepared copy's own mana `faces.copy_mana`; test `test_links_prices.py`.
- What a player gives up who may choose among kinds of permanent: `links/picks.py`, data `ways_given.json` (`picked`, `unless_paid`) through
  `links/ways_inputs.py`; tests `tests/mtg-utils/test_links_judged_prices.py`, `test_links_terms_deciders.py`.
- What an ability gives up of yours, once a use (slice paid-uses): `links/paid.py` (`is_payment`, `bought`, `counted`), read by `families._leave_read` as the part `yours: paid` and by `draw_impact.cards_lost`; how often a family uses a link: `Family.used` / `families.times_used`. A land, token, artifact or enchantment given up (slice given-up): `paid.split` / `paid.given`, the parts `yours: paid <kind>`; life paid: `paid.of_a_life`, read by `life_impact.life_moved(paid=)`. What is given in place of mana or by a kicker for its size: `families.price_paid`, `_casts_in_place_of_mana`, `ways.asked_for_its_size`; the counted shares: `ways.given_up_at`, `_as_often_as_given`; a price with no figure is said by `prices.no_figure_says`.
- "Can't be countered" (slice P4) `links/uncounterable_impact.py`: `kept(card, board)`,
  `link_value`, `own_figures`, words `WORDS`; data `data/countered_share.json`; dispatched from
  `protection_impact.link_protected`. Ward (slice P5): `protection_impact.ward_drop`,
  `ward_inputs` (data `data/ward_share.json`), `shares` / `_stopped`.
- A card kept from the cards looked at (row LK.1) or milled (row MT.1), by its kind: `DrawLink.takes` (`draws.take_arms`), `draw_impact.take_share`, `cards_kept`, `draws._of_a_dig` (the look's kind on a second instruction's put), `draw_impact.milled_word` (the looks with no number), `_finds` (an "if you didn't" after it); a subtype's share of its own sets' decks `card_kinds.of_spells` / `of_lands` (`data/kinds_in_decks.json`); a card the same line sets aside to play `draws._just_set_aside`; tests `tests/mtg-utils/test_links_cards_later.py`; `DrawLink.milled`; counters on the token just
  made (row BT.1): `boost_impact._on_token`, `BoostLink.on_made`.
- A card's OWN SETS on limited: `Board.sets`, put on the board by `card_kinds.at_home` in `links/ways.py`; a reader of a share of a kind
  takes that board (`having`, `how_often.casts_on`, `cost_impact`), never the card's name (`card_kinds.asker` where only a name is
  at hand); data `data/casts_by_set.json`, `kinds_in_play_by_set.json`, `kinds_by_set.json`; tests `tests/mtg-utils/test_links_judged_mana.py`.
- What a deck plays, by kind (batch B7): `links/card_kinds.py` (`played`, `spell_share`, `stands`; limited
  alone), data `data/card_kinds.json`; read by `noncreature_impact._narrowed` (a fixed mana value, row B7.1),
  `mana_use._by_what_is_played` (row B7.2) and `draw_impact._types_share`; an artifact token's own count
  `noncreature_impact._TOKEN_COLUMN`; tests `tests/mtg-utils/test_links_answers_of_a_kind.py`.
- Damage that may hit a planeswalker (a battle's is nobody's loss: `NO_LOSS`): `noncreature_impact._small_enough`, `_dealt_on`
  (how much), `_beside_a_kill` (an alternative to the creature it kills, where it hits one thing), data `data/loyalty_in_decks.json`; tests
  `tests/mtg-utils/test_links_damage_on_walkers.py`.
- The last owed numbers: `ways.must_pay` (a cost every cast pays), `ways.emerge_price` (read beside the plain card, by `given_ways` only), `having.spread` / `counted_kind` (a cut by one kind), `links/arriving_bodies.py` rows AB.8 to AB.10 (`reads_the_back`), a {C} kicker's own count (`ways.paid_shares`, `data/ways_to_cast.json` `colourless_kicker`); tests `tests/mtg-utils/test_links_owed_last.py`, `test_links_owed_last_review.py`.
- Limited's owed lines: `ways.any_number_price` / `beside_price` (read beside the plain card, as emerge), `cost_changes.CostLink.total_of` with `ways._summed` (a cut by your creatures' total power or toughness), `links/arriving_bodies.py` (a return face down, a body barred from the fight while its card stays); test `tests/mtg-utils/test_links_owed_limited.py`.
- The ways to cast: `links/ways.py` (`as_cast(card, board)`: the board with the arrival of a card cast for less, `AsCast`;
  `link_cut`, `card_cuts`, `count_spread`, `printed_mana`), its counted inputs `links/ways_inputs.py` (`table`), data
  `data/ways_to_cast.json`; tests `tests/mtg-utils/test_links_ways.py`, `tests/mtg-utils/test_links_ways_inputs.py`.
  A card cast for more: `ways.card_ways(card, board)` (each way as a card and its board), `extra_cost`, `paid_shares`; its record on a way
  `_card_ir/paid_costs.py` (`settled`, `way_id`), built by `trees.trees_for`; summed by `families.rows_by_way`, `figures_by_way`; tests
  `tests/mtg-utils/test_links_ways_paid.py`.
  A card paid for by giving something up: `ways.other_payment`, `mana_arm`, `given_ways` (the two policies, `Given`), `families.price_paid`
  (`yours: paid`), `value_readout.way_readouts`, `ways.is_price` / `price_share` (the price's sacrifice, once), data `data/ways_given.json`; tests `tests/mtg-utils/test_links_ways_given.py`.
  More ways than two: `ways.card_casts`, `best_ways`, `option_ways`; the floor over a card's ways, removal family only, `ways.alone_above` by `impact.whole_way`; one way read alone, never cast oftener than a cheaper one, `ways.alone`; summed by `families.rows_of`, `figures_of`; tests `tests/mtg-utils/test_links_ways_modes.py`.
- The quick pass's counters (Q5a): `links/counter_impact.py` `plain_parts`, `arm_shares` (rows Q5.1, Q5.2 of
  `data/quick_pass.json`); `link_inferred` and `families._counter_value` (a quick reading's sized inferred
  part counts a card whose measured part is 0); a hand or suspended return keeps `RETURNS_LATER`.
- A return of what was just chosen: `reads.just_chosen` (one of the reads behind `reads.chosen_group`: what a `TrackedSet` names), `deaths._chosen_a_side`; one card under a narrowing the supply holds no cell for (row S3.1):
  `arrivals_impact._one_card`, `EnterLink.own_bound`, the cap by the bound in `_repeating`; tests `tests/mtg-utils/test_links_small_families_3.py`.
- A quality's share (row S2.1): `protection_impact._quality_share`; a counter held in play (row S2.2):
  `counter_impact.held_stops`, what its body given up counts (`paid`).
- Cast locks (batch A6): `protection._cast_lock_links`, `protection_impact.cast_lock` / `cast_lock_word`,
  the figure 'opposing casts a cast lock forbids'; tests `tests/mtg-utils/test_links_cast_lock.py`.
- What a card brings (batch B4, rows B4.1 to B4.4): the facts `BoostLink.first_bearer` (`boosts._made_bearer`), `token` (`boosts._token_link`, the table
  `data/rule_tokens.json`: one row a token the rules define); the number `boost_impact._with_first`, `_token_part`; tests `tests/mtg-utils/test_links_brought.py`.
- One-turn boosts, the other half (B6b): enlist `ability_boost_impact._helped`, haste given `boost_impact.haste_part`, a set base `BoostLink.base_set` (`boosts._base_of_mods`), `ability_boost_impact._based`, `trick_impact._raised`; tests `tests/mtg-utils/test_links_one_turn_boosts_2.py`.
- Saves and keywords for a turn (words-7): what a counted save holds beside it `save_impact.holds_beside`; a quality given to a bearer or a group `protection_impact._given_quality`; an opponent's creature phased out `phased_impact.py` (never in `deaths.card_leave_links`); haste on arrival `boost_impact._as_it_enters`, `_worn_haste`, `_bought_haste`; a sorcery's keyword `ability_boost_impact.spell_keyword`; rows W7.*; tests `test_links_saves_beside.py`, `test_links_quality_given.py`, `test_links_phased_out.py`, `test_links_haste_given.py`, `test_links_spell_keyword.py`.
- What grows (B4b): `boost_impact._grows`, `_growth_part`, `_walk` (a repeating trigger's +1/+1 counters on its own body, at its event's count), the facts `BoostLink.event_row` / `event_once` / `event_narrowed` / `event_of`, the kind of creature asked (`boosts._event_facts`; its counted share `how_often.asked_kind`, `narrow_share`), `data/event_rates.json` (written by `impact/growth/event_rates.py`); tests `tests/mtg-utils/test_links_growth.py`.
- A boost by a choice of types, a state or a doubling (rows R7.1, R7.2): `having.type_arms`, `boost_impact._state_share`, `_unlocks`, `boosts._double_link`; tests
  `tests/mtg-utils/test_links_road_boost_counts.py`.
- Conditions on boosts (road-boost-conditions): an attachment its own ability sacrifices `boost_impact._spent`, a conditional rider beside a one-turn boost `opened._rider`; tests `tests/mtg-utils/test_links_road_boost_conditions.py`.
- Which attack a later counter reaches: `boost_impact._before_you_attack`, `_new_that_turn`, `_own_turns_attack`; a save's round, `save_impact._round_before`; tests `tests/mtg-utils/test_links_own_turns_2.py`.
- Counted boosts (Q6a): `boost_impact.count_levels`, `_counted_part` (the hook at the top of `link_boosted`), the facts
  `BoostLink.counts` / `count_per` (`boosts._counted`), row Q6.1
- WHAT HAPPENS IN A TURN, one count for every family: `links/turn_events.py` (`per_turn` for a trigger, `at_least` for a
  condition on "this turn", `as_cast` for one looked at as its card is cast or enters; `data/turn_events.json`, in the average
  deck of the sets that ask for the event, ruling G723); `test_links_turn_events.py`.
- Counts by the turn (slice `counts-tail`): `links/having.py` (`counted`, `chance`, `chosen_share`) reads
  `data/graveyard_levels.json` (cards in a graveyard) and `data/kinds_of_land.json` (lands of a nonbasic type, the
  chosen creature type); tests `tests/mtg-utils/test_links_counts_tail.py`.
- How many of a kind you have, for every family (slice `board-counts`): `links/how_many.py` (`key_of`, `levels`, `levels_of`, `x_paid`, `answered`, the power that hit for "draw that many cards" `of_its_own_hit`; data
  `data/board_counts.json`), asked by `boosts._count_key`, `boost_impact._levels_on` and `x_counters`, `body_presence._size_levels`,
  `made_body_impact.levels`, `cost_changes._kind_count`, `ways.count_spread`; tests `tests/mtg-utils/test_links_how_many*.py`.
- How often a thing happens in a turn (the second round, ruling G723): `links/turn_events.py`; data `data/turn_events.json`; by turn, for a trigger and a condition alike: `having.event_curves`. Casts of a kind only some sets have: `how_often.casts_by_set` (`data/casts_by_set.json`); by turn, for a number that reads casts and no trigger: `cost_impact.casts_by_turn`. An event the card's own lines feed ("whenever you sacrifice a Clue"): `links/fed.py` (`may_be`, `beside`, `on`); what its own body brings as it fights: `hits_itself`, `drinks`. The Nth event of its kind: `links/nth_event.py` (`reached`, `Nth`). Your spells aimed at a creature (heroic, valiant, repartee): `links/aimed.py` (`event_of`, `a_round`; data `data/aimed_casts.json`).
- Basic land types among your lands by own turn: `how_many.basic_types` (`data/board_counts.json` `basic_types`; tests `tests/mtg-utils/test_links_basic_land_types.py`). A dungeon completed: `gates.dungeon_completed`, `asked_by`
  (`data/turn_counts.json` `dungeon`; tests `tests/mtg-utils/test_links_completed_dungeon.py`).
- What a whole line waits for, one gate every family asks: `links/gates.py` (`Gate`, `when`, `on`, `beside` for mana paid beside an arrival; a Class's level, data `data/class_levels.json`). When a card may be cast at all: `links/cast_when.py`. A condition no count holds as printed (the ladder's steps): `links/rare_conditions.py` (`chance`). A choice a player makes as a line resolves, there too: what an opponent gives to be spared it (`their_answer`; `reads.given_instead`), a card in hand for a discard you may make (`a_card_to_discard`; `reads.bought_with_a_card`), both from `data/general_inputs.json`.
- All five colours in an ability's cost: `links/five_colours.py` (`kind`, `used_by`; data `data/five_colours.json`). A cut of your spells by a count: `links/counted_cuts.py`.
- A body its own text ends or holds back: `links/own_limits.py`; sizes no table holds: `links/own_sizes.py`, `links/star_sizes.py`; another creature for good: `links/new_shape.py`; what wakes a permanent: `links/waking.py`; a token that copies the card itself: `links/copy_again.py`; counters a card gathers at each death: `links/grown.py`.
- What a token you make has of its own that is learned: `links/token_learned.py` (`kinds_at`, `amount`). One effect, one learned line: `learned._permission_said_twice`;
  none where another number holds it: `_weighed_by_the_body`, `_held_by_the_lock`.
- Whom a line takes, how many, how large (2026-12-26, `tests/mtg-utils/test_links_judged_top_does.py`): what blocks your creature
  `reads.filter_controller` (`reads.in_combat_with_the_source`); any number, each paid for `reads.every_one_chosen`; X of each of X `BodyLink.each_of_x`; your half of
  "each player who casts on another's turn" `life_impact.yours_to_hold` at `turn_events.off_turn`; the attacker a sneak
  gives back `turn_events.given_back`, the token a woken land's attack leaves `turn_events.woken_attack` (`data/sneak_and_off_turn.json`); what its
  own statics give an attacker `boost_impact.its_own_statics`; a sweep as large as a count `impact.sized_by_its_count`; a die's row on a learned line `tap_impact.row_chance`; a kill
  bound to a power held for one that is there `Board._at_its_bound`.
- The round's owed tests: `tests/mtg-utils/test_links_finish_round_2.py`.
- The chance that you have a kind (batch B8): `links/having.py` (`chance`, `creatures`, `creature_share`; inputs
  `data/kinds_held.json`, the counts on limited; `boost_inputs.json`'s `narrow`, `noncreature_supply.json` off it); asked by `BoostLink.asks`, read by
  `boost_impact.holding` / `pick_reach` and `ability_boost_impact`; rows B8.1 to B8.4; off limited `data/kinds_played.json`;
  lands, attackers, kinds entering and saddled attacks `data/turn_counts.json`; what stands beside a creature that asks, a lord's
  share of a type (`group_share`), a one-coloured card's own lands (`own_basics`; a land of a named type entering: `of_a_land_type`, `how_often`'s row
  `land_enters:<Type>:<colours>`) `data/kinds_beside.json`; `test_links_having.py`,
  `test_links_own_kinds.py`.
- An explore's, a connive's and a Map's counter (`boosts.BY_A_CARD`, `_by_a_card_link`; `boost_impact._by_a_card`, `nonland_share`; row KC.1;
  `data/connive.json`); `answers.COUNTER_HALF`: an effect's second half, a row of its own in the `answers` table; tests
  `tests/mtg-utils/test_links_by_a_card.py`.
- The quick pass (batch Q1) `links/quick_pass.py`: `reread` (`grep -n "^def reread"`), `admits`,
  `lifted`, `quick`, `row`, `marked` (a row of another formula: batch Q2), the table
  `data/quick_pass.json` (rows, `out`); called from
  `boost_impact.link_boosted`, `ability_boost_impact.link_ability_boost`,
  `protection_impact.link_protected` (`_quick_read`, `_quick_grants`), `mana_use.link_used`,
  `trick_impact.link_trick` (`_alone`), `ability_boost_impact._by_rule` / `use_rule`; tests
  `tests/mtg-utils/test_links_quick_pass.py`, `tests/mtg-utils/test_links_quick_pass_boosts.py`.
- What `quick_pass.admits` reads (`condition`, `condition_reads`) is carried by every link class a row hands to it
  (`ManaLink`, `CounteringLink`, `DeathLink` too: `boosts._condition` / `_condition_reads`, set only on a conditional link);
  the walk over the table's families: `tests/mtg-utils/test_links_quick_pass_conditions.py`; the two class guards (every class built from `boosts._with_use_facts` holds every key it passes; every object `admits` / `row_for` is handed carries the two fields): `tests/mtg-utils/test_links_class_guards.py`.
- Quick pass Q3 (`boost_impact`): `own_haste`, the boost figure "theirs, its own haste's arrival attack" (life points).
- Quick pass A1 (prowess, adapt, endure): the links `boosts._keyword_links` (a printed prowess, keyed `<face>|kw:Prowess`) and `boosts._action_link` (`SELF_COUNTER_ACTIONS`); the prowess rule `ability_boost_impact.PROWESS_RULE` (row A1.1, `_casts_on` over `data/own_cast_rates.json`), endure's word `boost_impact.ENDURE_ARM` (row A1.2); tests `tests/mtg-utils/test_links_quick_pass_a1.py`.
- The second casts (decision 83): `families._second_cast_read` (every family's read again on
  `impact.cast_again`'s board: `impact.Again`), how often and when it comes: the card's own copies'
  (`own_counts.Own.again`), else the counted share of its kind and cost (`cast_turn.comes_again` over
  `data/second_casts.json`; `cast_turn.again_words` says what it is); the row `families._second_cast`, the
  keyword rule `ability_classes._second_cast_keyword`, the kinds and costs `cast_turn.second_cast`; which casts
  of a warp card stay: `own_casts.for_its_stay`; a body's timing (a second cast's
  included) through `body_presence.profiles`: the board's own arrival, the worth board
  `body_presence.read_on`'s (decision 94, "own timing, carried worth").
- FIT, the wants and the supplies (ADR-0073's amendment "the wants and the supplies"; facts, no
  number, no registry entry): `links/wants.py` (`WantLink`, `SupplyLink`, `card_want_links`,
  `card_supply_links`, `kind_lists(card)`, `fit_kinds()`), the fifteen kinds' rows
  `data/fit_kinds.json`; read by `links/pairs.py` and `links/fit.py` alone; tests
  `tests/mtg-utils/test_links_wants.py`.
- FIT, the linked pairs a deck holds (ADR-0073's amendment "the linked pairs a deck holds"; counts,
  no worth): `links/pairs.py` (`linked_pairs(deck)`, `LinkedPairs`; one record a copy); read by
  `links/fit.py` alone; tests `tests/mtg-utils/test_links_pairs.py`.
- Plan value, the payoff waits (ADR-0073's amendment "the payoff waits: casts"): the
  facts `links/waits.py` (`WaitLink`, `card_wait_links`, `CastSupply`, `card_cast_supply`,
  `feeds_cast`, `FEEDS`); the number `links/plan_value.py` (`plan_value(card, deck, board,
  commanders=)`, `deck_plan`, words `WORDS`); the registry's `PlanFamily` / `PLAN_FAMILIES`
  in `links/families.py`, apart from `FAMILIES` (the coverage meter does not read a wait);
  no column of the readout since the fit number; tests
  `tests/mtg-utils/test_links_waits.py`, `tests/mtg-utils/test_links_plan_value.py`.
  The deaths (the amendment "the payoff waits: deaths"): `waits.unit_death_wait_links`
  wraps each `deaths.DeathWait` (`WaitLink.death`, `carrier`), `waits.feeds_death`
  (`deaths.feeds`, no target picked), `DEATH_EVENTS`; `plan_value`'s `events=`
  (`CAST_EVENTS`, `DEATH_EVENTS`), `_caused` (the removal number on your side),
  `_creature_casts` (the deaths anyway scaled); the registry row `PlanFamily("deaths")`.
  A part carries its side (the amendment "a plan part carries its side"): each family's
  `Family.parts` (`card_row(..., parts=True)`, read by `plan_value._worths` alone; life,
  draw, mill, graveyard, cost, effect events), an `any` wait read on your side
  (`plan_value._any`: `cost_impact.their_casts`, `Board.your_deaths` any
  player's), a Curse's cast wait `WaitLink.carrier`; the readout's cell names the side.
- Readout `_analysis/value_readout.py`: `card_readout(card, board, deck=None)` :130 (what tests
  call), `deck_values` :321, `render_markdown` :275. Tests `tests/mtg-utils/test_value_readout.py`
  (helper :32); a pinned row goes beside `test_a_reanimation_reads_arrivals_...` :243.
- Your side of the removal figures (`families._your_side`): `"yours"` is a LOSS, over the links
  `labels.taken_from_you(card)` admits (taken whatever you choose), the rest `AIMED_AT_YOUR_OWN`; the
  facts `DeathLink.avoidable` (`terms.avoidable`, `deaths._avoidable`) and `paid_on_resolution`
  (`terms.paid_on_resolution`: an "if you do" or "when you do" waits on it, so it stays a loss); tests
  `tests/mtg-utils/test_links_chosen_loss.py`.
- Coverage classes `links/ability_classes.py`: class N, `COUNTED_ELSEWHERE` (keys N1d to N17, each with its carrier),
  class W, `LEARNED` (`data/learned_lines.json`: kind, group, side, measure), OWED (`OWED`: a number of our own still to
  make), `priced` / `not_priced`; filed by structure in `_no_value` / `_no_value_kind` / `_learned_static`, by a family's
  word in `NO_VALUE_LINKS`, by a keyword's name in `KEYWORD_NO_VALUE`; the zero answers and double listings
  (`ZERO_ANSWERS`, `LISTED_ELSEWHERE`, `_sorted_out`), the counter keywords' own rule (`_keyword_rule`), the status
  `QUICK` (`WORST`; `families.RANK`).
- Who answers for an effect of a counted or learned line (G553): `links/answers.py` (`typed`, `unanswered`, `said`), the table
  `data/effect_events.json`'s `answers` block, a link's `folds` (`Family.folds`); `Ability.silent` opens the card
  (`ability_classes._silent`, `card_class`); tests `tests/mtg-utils/test_links_silent_clauses.py`. A word beside a figure:
  `_left_open`, `_carries`, `YARD_HALVES`; test `tests/mtg-utils/test_links_word_answers.py`.
  What a learned kind is made of, which it answers (G568): `reads` / `hands_out` in `data/learned_lines.json`.
- FIT, the number (ADR-0073's amendment "the fit number"; points on limited, names elsewhere):
  `links/fit.py` (`deck_fit(deck, board)`, `DeckFit`, `CardFit`, `Partners`; `usual(card)`, the
  one line of a card's usual partners, for fit and for a strength alike; `shape_groups(card)`,
  its removal the learned one; over counts alone `pairs_worth`, `pairs_fit`, `shape_worth`,
  `shape_line`, `shape_fit`), its files `data/fit_worths.json`, `fit_average_deck.json`,
  `fit_shape.json`, `fit_words.json` (the readout's plain words); read by the readout alone
  (`fit_cell`, the `fit` column); tests `tests/mtg-utils/test_links_fit.py`.
- A card's learned lines and their amounts for the refit: `links/learned.py` (`learned_lines(card, board)`). Add amounts within one
  `unit` alone, and never those of two options of one choice (`option`, and `within`, the choice it stands inside).
- Uses that ask energy: `links/energy.py` (`data/energy_uses.json`; `counted`, `by_event`, `uses_on`;
  `supplies.Refill.counted`, read by `impact.use_turns`); energy left over: `learned.energy_left`.
## 6. Tests
- `from mtg_utils import testkit` (`SRC/testkit.py`): `test_card` :158, `test_card_ir` :298,
  `test_phase_records` :320, `test_signals` :336; data `tests/fixtures/card_snapshot.json`. A NEW
  name is a literal `test_card("...")` argument, then `cd mtg-utils && uv run build-card-snapshot`.
  Never type oracle text.
- A number's test: a real card, the PUBLIC entry, a real board, a two-sided range around a hand
  value (written in the test); an unsized card reads 0 with its word; show each test fails with
  its condition removed (name the mutation).
- Targeted run, empty HOME and cache (`docs/dev/rules.md`): `cd
  mtg-utils && T=$(mktemp -d); HOME=$T MTG_SKILLS_CACHE_DIR=$T/cache UV_CACHE_DIR=<the real uv
  cache> uv run pytest ../tests/mtg-utils/test_links_enters.py -q -p no:cacheprovider; rm -rf
  $T`. Whole suites only at
  the end (`../tests/mtg-utils/`, and from `deck-forge` `../tests/deck-forge/`); plus `uv run ruff
  check src/ ../tests/mtg-utils/`, `ruff format`, `uvx ty check src/`.
- CI runs every test file in one of twelve parts side by side: `tests/ci_parts.py` finds the files and splits them by the seconds the slow ones take (`SLOW`); a new test file runs without a change there.
## 7. Commands (from `mtg-utils/`)
- Cards: `uv run proof-kit card "<name>" "<name>"` (text and rulings; batch).
- Rules: `uv run rules-lookup --rule <n>` (or `--grep`; in a worktree add `--rules-file` the
  Comprehensive Rules text in your main checkout's `rules-lawyer/` folder). Cite only what it
  printed.
- Quick: `uv run proof-kit quick <worktree> <out> <baseline>`, then `quick-verdict <baseline>
  <out>` (docs/proof-kit.md:32-33; `_proof_kit/verdict.py:440-462`). Lines:
  `VERDICT: nothing the tuner reads moved (no scoring run needed)`; `VERDICT: TUNER-READ VALUES
  MOVED (scoring run needed): ...` (name what); `VERDICT: PROOF NOT VALID: ...` (always, for a
  quick dump; the `QUICK READING:` line says what is left). No merge proof. It does not dump
  every family's link facts (boost links are absent).
- Coverage: `proof-kit coverage-rows <worktree> <dump copy>`, then `proof-kit coverage <copy>
  --pool <the played pool> --against <baseline> --summary` (`docs/proof-kit.md`); `--board
  limited` on both for limited's figure.
- A builder NEVER runs `proof-kit dump / baseline / adopt / cleanup`, scoring or CI.
- `slice-kit` (`docs/slice-kit.md`): `prove` (`_slice_kit/prove.py`: a work order's
  `proof.toml`, its checks and build in one command), `card`, `sample`, `values`, `census`, `mutate`,
  `pre-review` (the coordinator's, before a review), `repin`, `tune-diff`, `rebase` (replay on
  main, keeping both sides of a backlog conflict), `tokens`, `merge-text`, `merge` (the guarded merge; `_slice_kit/candidate.py` asks GitHub), `measure`. The merge
  gate (`proof-kit gate`) and what follows a merge (`proof-kit land`) are the coordinator's.
- The guards ([`guards.md`](guards.md), ADR-0075; `dev-guards`): `_guards/hook.py` is the one entry of every Claude Code
  hook; `launch.py`, `handback.py`, `rulings.py`, `commands.py` each refuse their own steps, `lookups.py` says what
  counts as a look-up, `passes.py` lets one refused step through once, `selftest.py` feeds each guard a step it must
  refuse and one it must not, `install.py` puts them in place, `state.py` and `config.py` are their memory and limits.
  `commands.py` reads a shell text with `shell.py` (which commands run, on which paths), never a script or Python.
- The checks of files (`dev-guards check`): `_guards/files.py`; a new file under `data/` needs a
  method note under `docs/dev/methods/` (its `README.md` says which), read by `_guards/methods.py`; a
  reviewer's verdict file is read by `_guards/verdicts.py`; git's commit hook is `_guards/githooks/pre-commit`.

## 8. Docs a slice writes
- ONE new `docs/adr/0070/YYYY-MM-DD-<title>.md`, never an append. Headings (model
  `2026-12-17-the-protection-links.md`): `## Amendment, DATE: title`, an opening paragraph;
  `### The owner's decisions it builds`; `### The facts (`XLink`)`; the rules table (every
  line from `rules-lookup`); `### Built from the shared reads, extended, never cloned`;
  `### The registry and the coverage words`; `### The census`; `### What the fix round changed`;
  `### Left out`; `### BEFORE ANYTHING READS THIS NUMBER`; `### Merged (DATE)`.
- `docs/plans/backlog.md`: add what you find, delete what you close, same commit.
- Do NOT edit `AGENTS.md`, or `links-map.md` (only for a new module/entry/unit), or ADR-0070's index (the merger adds
  the line; give your title in the hand-back).

## 9. Traps
- A number reads a link's FACT, never its coverage word or a lane's output.
- A shared read changed in `crosswalk/` moves lanes and need pages. "No other fact moved" needs
  a field compare (B1 review: `repeatable` moved on 52 links of 31 cards; LINK FACTS misses it).
- phase's untargeted `Any` filter is not `chosen` (P0 review: Fog; "Creatures have..." is
  everyone's, not `yours`). A named "unsized" reason must hold for EVERY card listed: probe each.
- A figure measured on one kind of card is never "stated" for another: unsized with a word;
  symmetric parts stay apart; Brawl/Commander: own timing, carried worth.
- Throwaway scripts: the one shared environment (`docs/dev/rules.md`), never `uv run x.py`. Big output to a file, print `tail`/`grep`. Never Read whole `impact.py`/`deaths.py`/`reads.py`.
- No oracle-text match, card name or typed number in link or number code. `df -h
  /System/Volumes/Data` before a dump or suite: stop under 8 GB free.
