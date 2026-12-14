## Amendment, 2026-12-14: the blink family: the floor's oracle-text mark is deleted

The blink design's step 4, its first reader (`~/mtg/tuner-work/cause-graph/drafts/
design-blink-label.md`, Q6): the membership floor's LOW `blink_flicker|you|` "worth
blinking" mark, an oracle-text regex, is deleted. No number, link fact, link value, need
page or card basic changes; the lanes change on the 2,068 cards that held the mark and on
no other. Outputs: `~/mtg/tuner-work/cause-graph/impact/blink-floor/` (the quick dump
`q-fcb1b41c/` and `quick-verdict-fcb1b41c.txt`; the commander probe `commanders.py` (run
through `run.sh`, the network closed) → `commanders-fcb1b41c.json`; the scoring decks
`decks.py` → `decks.txt`; the cards that lost the mark `lost-low.txt`; the seven commanders'
texts `neither-cards.txt` (`proof-kit card`); `rules.txt` (`rules-lookup` on the 2026-06-19
rules file); `mutations.txt`; the full dump `dump-3d4b4f87/` and `verdict-3d4b4f87.txt`).

### The decision (quoted from the rulings digest)

The owner's "THE BLINK FAMILY'S BOUNDARIES", 2026-12-13: "(3) "Delete it, scored
(Recommended)": the membership floor's oracle-text "worth blinking" mark (1,979 legal
cards), which alone opens the Blink / flicker avenue, is deleted; the parsed enters-payoff
read keeps opening the "ETB value to re-deliver" avenue; a scored slice, every changed swap
shown to him before it merges."

### What was deleted, and what stays

- Deleted: the floor's cross-open in `membership_floor.apply_membership_floor` that added
  `blink_flicker|you|` LOW wherever `text_reads._self_etb_value` matched the card's
  reminder-stripped text ("when ~ enters … <payoff word>"), and the three tests that pinned
  it (`test_an_etb_body_keeps_the_bare_blink_ident`,
  `test_blink_flicker_membership_floor_payoff_is_low_and_not_a_maker`, the Fblthp case of
  `test_avenue_gaps`). The docstrings that described the mark say it is gone.
- Stays, named: `text_reads._self_etb_value` and its `_SELF_ETB_PAYOFF` pattern, still called
  by the floor's `wants_cloning` arm (a commander of mana value 5 or more whose enters or
  dies trigger is worth copying) and by `tree_synthesis.value_engines`' tail B; both are
  oracle-text reads outside this slice. The maker filter the mark made necessary
  (`lanes.blink_flicker_is_maker`, `blink_flicker_maker_present`,
  `theme_presets._blink_maker_concept`, `_blink_maker_from_signals`) is still what the
  `blink` preset calls, and now filters nothing out (the backlog). The HIGH maker key
  (`labels.blinks_others`), `self_blink`, `self_etb_payload` and every enters payoff key are
  unchanged.

### The rules

CR 603.6a (an enters ability triggers when its permanent enters), 400.7 (a blinked object is
a new object), 903.3 (a commander is a legendary creature, Vehicle or Spacecraft card). A
card's own enters value is what a blink re-delivers; the mark said so from oracle text, and
`self_etb_payload` says it from the parsed tree.

### The cards that lose the mark

2,068 cards held it (1,979 legal in some format, 1,923 in Commander), every one of them now
holds no LOW `blink_flicker` (the full dump: 0 remain). Against `self_etb_payload`: 1,983
hold both, 85 the mark alone (77 legal), as the design's census found; 13 also hold the
maker key or `self_blink`, which they keep.

### The readers, before and after

- THE "BLINK / FLICKER" AVENUE (`signal_specs` `("blink_flicker", "you")`; opened through
  `avenue_spec_for` by any `blink_flicker|you|` ident, so by the bare mark; serves the
  enabler). Only a COMMANDER's floor idents open an avenue (`_deck_signal_stats` reads the 99
  with `include_membership=False`), so the 99's cards that lose the mark open nothing
  either side. Of the 3,785 Commander-eligible cards (`commander_eligibility` over the pool),
  388 held the mark; 384 no longer open "Blink / flicker", and 4 still do by their HIGH maker
  key (Fortune, Loyal Steed; Gandalf, Shadow's Foe; Niko, Light of Hope; Oji, the Exquisite
  Blade). Of the 384, 377 open "ETB value to re-deliver" (`self_etb_payload`), as all of them
  did before, whose serve takes the blink makers with recursion and recast; Ellivere of the
  Wild Court, Admiral Brass, Unsinkable and Omo, Queen of Vesuva are among them. Seven open
  neither (their texts in `neither-cards.txt`): Ambrosia Whiteheart ("When Ambrosia
  Whiteheart enters, you may return another permanent you control to its owner's hand"),
  Candlekeep Sage (a Background: "Commander creatures you own have 'When this creature
  enters or leaves the battlefield, draw a card.'"), Garna, the Bloodflame ("return to your
  hand all creature cards in your graveyard that were put there from anywhere this turn"),
  Lobelia, Defender of Bag End ("look at the top card of each opponent's library and exile
  those cards face down", played later by its activated ability), Miles O'Brien, Transporter
  Ops ("return up to one other target creature or artifact you control to its owner's
  hand"), The Sentry, Golden Guardian ("target opponent creates The Void", a 5/5 token) and
  Tuvok, Chief Tactical Officer ("When Tuvok enters during the declare attackers step, …
  reselect which player or permanent that creature is attacking"). No other avenue opens or
  closes on any commander.
- "ETB value to re-deliver": unchanged on every commander (no card's `self_etb_payload`
  moves).
- `metrics.focus` and the primary lane: the 384 commanders no longer hold "Blink / flicker"
  as their own axis (`commander_idents`); a deck whose 99 hold a maker still opens the avenue
  by the 99's HIGH key. Which lane is primary for the scoring decks is the scoring run's.
- `has_other_plan` (HIGH signals only), the `blink` preset (the HIGH maker and `self_blink`,
  read with `include_membership=False`), the DOER role `("blink_flicker", "enabler")`, the
  serve specs and extras (the enabler and `self_blink` idents): none read the mark; nothing
  moves (the dump's lanes differ by the mark alone).
- Need pages: none moved on either board (Commander 503, Historic Brawl 342); the
  `_EVENT_MAKER_KEYS["leaves"]` fallback, which reads the key with the floor, opens no page.
- `discovery._novelty` (deck-forge's commander discovery, sorted by novelty): the 388
  commanders lose the `("blink_flicker", "")` term of their summed inverse frequency.

### Odd offers (for the owner, not decided)

The seven commanders above open neither avenue. Reading one: as built, their enters text is
no payload the parsed read takes (a bounce of your own permanent, a token for an opponent, a
combat-step condition), and no blink is offered them. Reading two: some carry a value a
blink would re-deliver (Garna's return, Lobelia's exile to play, Candlekeep Sage's granted
draw), which a wider `self_etb_payload` would take; the backlog holds the question.
Twilight Shepherd, in the 99, has Garna's shape.

### Proof

The quick dump of fcb1b41c against main's baseline (`f3e21dac…`, main 1ccaf183): lanes on
2,068 cards, the removed ident `blink_flicker|you|` LOW alone; numbers, card basics and
link facts none; need pages none on either board; the clean-card samples equal. The full
dump of 3d4b4f87 (`dump-3d4b4f87/`, SRCHASH `fa5d8cb2…`), `verdict-3d4b4f87.txt`: numbers,
card basics, link facts, need-read numbers and link values none; need pages none on either
board; the table scan 31 rows ok; `VERDICT: TUNER-READ VALUES MOVED (scoring run needed):
lanes on 2068 cards`, card for card the quick dump's lanes. Tests:
`tests/mtg-utils/test_blink_floor_mark.py` (Mulldrifter, Dragoon's Wyvern and Fblthp, the
Lost hold no `blink_flicker` and keep `self_etb_payload`; Fblthp as a commander opens "ETB
value to re-deliver" and not "Blink / flicker"; Cloudshift keeps the HIGH maker key): with
the floor's arm restored the first four fail, with the maker lane emptied the last
(`mutations.txt`). CI's checks and the standing checks on the final head:
`ci-643a896c.txt`, `standing-checks-643a896c.txt` (standing checks: PASS) in the outputs folder. Scoring decks whose
commander loses the avenue (`decks.txt`): VirtueAndValor_WOC (Ellivere of the Wild Court),
AhoyMateys_LCC (Admiral Brass, Unsinkable), TrickyTerrain_M3C (Omo, Queen of Vesuva), each
keeping "ETB value to re-deliver".

### The review, the scoring run and the reading

An independent review (`~/mtg/tuner-work/cause-graph/drafts/review-blink-floor.md`, on the
frozen copy at 643a896c): merge after text fixes, the code right. Its own queries over the
two dumps: 2,068 cards differ, by the low `blink_flicker|you|` ident alone, none still
holds it, and every other table differs by no row. Of a seeded 20 legal cards that lost
the mark none blinks another permanent and none lost `self_etb_payload`; the commander
counts (388 / 384 / 377 / 7) recount; a seeded 15 of the 377 each still open "ETB value to
re-deliver" for a reason their text gives; `metrics.focus` can no longer pick "Blink /
flicker" as a commander's own axis, which is the ruling, and `discovery._novelty` only
reorders deck-forge's commander discovery. The floor arm restored fails the same four
tests. Of the seven commanders that open neither avenue it read Candlekeep Sage and
Lobelia, Defender of Bag End as deserving one (the parsed read misses a granted enters
trigger and an exile to play), Garna, the Bloodflame as arguable, and the two
self-bounces, The Sentry's token for an opponent and Tuvok as rightly out.

Scoring run N175 (the tuner on the 55 precons at 643a896c against N173): no changed swap
on any of the three sets, the three decks whose commander loses the avenue included.

The reading (the coordinator's G135, under the owner's delegation): merged as built; the
two commanders the parsed read should take are a gap of `self_etb_payload`, a small slice
of its own (the backlog); a self-bounce on entering is no enters value to re-deliver.
