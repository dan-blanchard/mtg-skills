## Amendment, 2026-12-14: the board-wipe lanes become labels, part one: the mass-bounce and population-shrink keys

The first two board-wipe keys become thin emitters over the views ADR-0070's amendment
"the board-wipe labels: a view per key" built and nothing read: `mass_bounce|any|` on
`labels.bounces_en_masse` and `population_shrink|any|` on `labels.shrinks_en_masse`, one
key per commit, as the removal keys did ("the removal lanes become labels", parts one to
three). Outputs: `~/mtg/tuner-work/cause-graph/impact/wipe-keys-1/` (card texts
`cards.txt` by `uv run proof-kit card`; rule texts `rules.txt` by `rules-lookup` on the
2026-06-19 rules file; the quick comparison `quick-6c2b59c2/` and
`verdict-quick-6c2b59c2.txt`; the lanes diff `lanes_diff.py` →
`lanes-diff-6c2b59c2.txt`; the recount `recount.py` → `recount-6c2b59c2.txt`; the
readers `readers.py` → `readers-6c2b59c2.txt`; the scoring decks `precons.txt`).

### The decisions it builds on

- The owner's "THE BOARD-WIPE FAMILY'S BOUNDARIES" (2026-12-13), (2): "a same-name or
  attached-to-it rider makes no board wipe ... out of the wipe row's noncreature arm and
  the wipe searches"; (4): "own-token cleanups out; one-type sweeps in".
- The views' own split of the family between its keys (that amendment, no ruling): a
  return to hand is `mass_bounce`'s, a continuous toughness change `population_shrink`'s.
- Strict membership (2026-11-28): by the rules alone; relevance is asked only where a
  count or an offer is made.

### The two switches

1. `mass_bounce|any|` (`lanes.mana_and_wipes._mass_bounce`) emits where a leave link of the
   face is in `bounces_en_masse`: a return to hand (`bounces`: CR 402.1, the hand) that the
   board-wipe row reads as a sweep (`sweeps_for_the_row`), of every permanent its filter
   names (`reach` `all`), not lands alone. Two bridge-ledger rows pinned by the key keep
   the legal cards the links cannot read, twins of their `bounce_tempo` rows:
   `negated_type_mass_bounce_unread` (Raise the Palisade: "Return all creatures that aren't
   of the chosen type to their owners' hands", the `Not` arm
   `deaths._names_a_permanent` reads as naming none) and `parked_mass_bounce_unread`
   (Consuming Tide: "Return all nonland permanents not chosen this way to their owners'
   hands", parked whole). The `parked_bounce_unread` row's regex is split so the twin reads
   Consuming Tide's clause alone: Psychic Pickpocket's parked return of "up to one target
   nonland permanent" is no sweep and takes no twin.
2. `population_shrink|any|` (`_population_shrink`) emits where a leave link of the face is
   in `shrinks_en_masse`: a sweep the row reads, reach `all`, the `shrink` route (CR
   704.5f: "If a creature has toughness 0 or less, it's put into its owner's graveyard"),
   one-shot or continuous (CR 613.4c, layer 7c). No ledger row: no lane-only card is one
   the links cannot read.

Hand code deleted: the two lane bodies only. Their walks stay, each with another caller:
`mass_bounce_effects`, `mass_shrink_effects` and `static_population_shrinks` are the
board-wipe job read's (`job_quality/board_wipe.py`), and `_mass_shrink` is the
`mass_removal` lane's. The emitters quote no text, as the removal keys' do.

### The recount and the lanes diff (`lanes-diff-6c2b59c2.txt`; every card the bulk holds, 35,447)

| key | holders before / after (legal) | both | out | in |
|---|---|---|---|---|
| `mass_bounce|any|` | 54 / 58 | 53 (51 by the view, 2 by the ledger) | 1 | 5 |
| `population_shrink|any|` | 147 / 146 | 145 | 2 | 1 |

The census's counts on today's main: `mass_bounce` both 51, lane only 3, label only 5;
`population_shrink` 145, 2, 1. Every card whose idents change, each read from its text:

- `mass_bounce`, IN by the label, a mass bounce of a type the old lane did not name (it
  read creatures and permanents only): Rebuild ("Return all artifacts to their owners'
  hands"), Reduce to Dreams ("Return all artifacts and enchantments to their owners'
  hands"), Hurkyl's Recall ("Return all artifacts target player owns to their hand"), Cut
  the Tethers ("For each Spirit, return it to its owner's hand unless that player pays
  {3}": one creature type, ruling (4)), Remove Enchantments (it returns "all Auras you own
  attached to attacking creatures your opponents control"; see the odd offers).
- `mass_bounce`, OUT by ruling (2): Echoing Truth ("Return target nonland permanent and
  all other permanents with the same name as that permanent"); it keeps `bounce_tempo`
  and `crime_makers`.
- `mass_bounce`, kept by the ledger: Raise the Palisade, Consuming Tide (Consuming Tide's
  signal moves by its text alone: the old lane quoted the parked clause).
- `population_shrink`, IN by the label: Gloomdrifter (threshold grants "When this
  creature enters, nonblack creatures get -2/-2 until end of turn").
- `population_shrink`, OUT by ruling (2): Bile Blight and Echoing Decay ("Target creature
  and all other creatures with the same name as that creature get -3/-3 [-2/-2] until end
  of turn"). They hold no `removal` key before or after (the `removal` preset counts
  them as targeted removal by its toughness arm, `labels.shrinks`) and keep that preset, `crime_makers`,
  `debuff_makers` and, until the `mass_removal` slice (R2), `mass_removal|you|` and its
  `creature` subject.
- No continuous shrink leaves: the two OUT cards are one-shot. No other ident moves on any
  card: `mass_land_denial|each|bounce` (the Commander Brackets read), `bounce_tempo` and
  `mass_removal` answer as before on every card.

### Every reader, its offers before and after

- The "Mass bounce" serve (`signal_specs/data_3.py`, `mass_bounce|any|` and
  `mass_land_denial|each|bounce`): serves the five INs, no longer Echoing Truth.
- The "Shrink sweeps" serve (`population_shrink|any|`, its search the `board-wipe`
  preset): serves Gloomdrifter, no longer Bile Blight or Echoing Decay.
- The `board-wipe` preset (`mass_removal`, `mass_bounce`, `population_shrink`): matches
  the five mass-bounce INs, no longer Echoing Truth; Gloomdrifter, Bile Blight and Echoing
  Decay hold `mass_removal|you|`, so the preset is unchanged on them. Through it
  `roles.is_board_wipe` where no board is measured (60-card formats, `set_scan`) counts the
  five INs as board wipes and no longer Echoing Truth; the `board_wipe` role search
  sources them there. On a measured board the row reads the links
  (`sweeps_for_a_row`), unchanged: Rebuild, Reduce to Dreams, Hurkyl's Recall and Remove
  Enchantments are in the Commander and Brawl wipe rows before and after; Cut the
  Tethers and Echoing Truth in neither. The `_BOARD_WIPE_EXTRA` search, which pages the
  preset under `mass_removal|you|creature`'s serve, finds the five INs and not Echoing
  Truth.
- The `bounce` and `removal` presets (both read `mass_bounce`; `is_interaction` reads
  both): unchanged on every mover (each IN and Echoing Truth holds `bounce_tempo`).
- `_tuner/metrics._SPINE_AVENUE_KEYS` (holds `population_shrink`, not `mass_bounce`):
  unchanged on every mover (Gloomdrifter, Bile Blight and Echoing Decay hold
  `mass_removal`).
- The board-wipe job read (`job_quality/board_wipe.py`): reads neither key. It takes its
  sweeps from the walks named above, whose code this slice leaves as it was (one
  docstring changed), and its only key reads are `plus_one_makers` and the token keys:
  no card's job read changes.
- `crosswalk` (`reads.py`, `core.py`), the membership floor and the need reads: neither
  key is read there; the quick comparison found no need page moving.

### Proof

- The quick comparison of 6c2b59c2 against main 0b74dc48's kit baseline
  (`verdict-quick-6c2b59c2.txt`): numbers none on 35,447 cards, card basics 0, link facts
  0 cards and 0 loose or errored links, lanes on 10 cards (the nine of the diff and
  Consuming Tide by its text), need pages 503 (Commander) and 342 (Historic Brawl) with
  none changed, 10 dirty cards each, the clean-card sample 0 of 300 differing, the table
  scan 31 rows ok. QUICK READING: "tuner-read values moved: lanes on 10 cards". A quick
  dump is no merge proof: the full dump is the coordinator's.
- Tests (`test_links_wipe_keys.py`, real cards): per key the INs (Rebuild, Reduce to
  Dreams, Cut the Tethers; Gloomdrifter), the cards both sides hold (Evacuation; Languish,
  Massacre Wurm, and two continuous shrinks, Elesh Norn, Grand Cenobite and Night of
  Souls' Betrayal), the OUTs (Echoing Truth, keeping `bounce_tempo`; Bile Blight and
  Echoing Decay, keeping the `removal` preset, `crime_makers` and `debuff_makers`), the
  ledger-kept cards and their rows' pins, Psychic Pickpocket taking no twin, and the lane
  against its view on every snapshot card. `uv run build-card-snapshot` added Rebuild,
  Reduce to Dreams and Echoing Decay. The flagship
  `tests/deck-forge/test_signal_keys_real_cards.py` proves both keys (Evacuation, Massacre
  Wurm).
- Lint, format and `uvx ty check src/` clean; both whole suites under an empty HOME and
  cache (`suite-mtg-utils.txt`, `suite-deck-forge.txt`): mtg-utils 16,264 passed, 973
  skipped; deck-forge 3,023 passed. The standing checks (`standing-checks-6c2b59c2.txt`):
  a/b PASS (40), c PASS.
- Scoring decks holding a card whose idents change: none of the 55 (Raise the Palisade,
  kept by its row, is in AvengersAssemble_MSC).

### What stays known wrong

- Bile Blight and Echoing Decay hold `mass_removal|you|` and its `creature` subject, and so
  the `board-wipe` preset and the 60-card board-wipe role, until the `mass_removal` key
  slice (R2 of the views' census).
- Raise the Palisade and Consuming Tide keep the key by ledger rows until the links read a
  `Not` arm and a recovered return to a hand.

### Odd offers (both readings; settled at merge by the coordinator's G154: each as built, (a))

G154: the key says what the card's text does, and how much it counts is a row's or a
number's question. A mass bounce of artifacts or enchantments is a board wipe for the
60-card role as a mass destroy of them already is (the `board-wipe` preset reads the
whole `mass_removal` key); Cut the Tethers is a one-type sweep by ruling (4);
Gloomdrifter's condition is its number's; Remove Enchantments is in, known wrong in its
bounce half (the cards it returns are its controller's own: a link's `whose`, the
backlog).

- Remove Enchantments, newly served on "Mass bounce" and counted as a board wipe on a
  60-card deck: it returns enchantments "you both own and control" and Auras you own, and
  destroys only enchantments and Auras on your side or on attacking creatures your
  opponents control. (a) As built: an Aura you own can be controlled by an opponent, so a
  permanent another player controls can leave (the label's reading; the Commander and
  Brawl wipe rows already count it). (b) It clears nothing of an opponent's board a
  player would sweep for: no board wipe and no mass bounce.
- Hurkyl's Recall, newly a mass bounce and a 60-card board wipe: (a) every artifact one
  player owns returns, a sweep of that player's artifacts (as the measured rows count
  it); (b) a targeted play against one player's artifacts, a tempo card more than a
  board wipe.
- Cut the Tethers, newly a mass bounce and a 60-card board wipe: (a) one creature type,
  in by ruling (4); (b) a Spirit-only return each controller can pay {3} to stop, a
  hate card rather than a board wipe the 60-card role should count (the Commander and
  Brawl rows do not count it).
- Rebuild and Reduce to Dreams, newly 60-card board wipes: (a) a noncreature sweep, as
  the measured rows already count it; (b) the 60-card board-wipe role means clearing
  creatures, and an artifact or enchantment bounce fills no such slot.
- Gloomdrifter, newly on "Shrink sweeps": (a) a mass shrink of nonblack creatures, as
  built; (b) it sweeps only with seven cards in your graveyard as it enters, a
  conditional body more than a shrink sweep.

### The independent check, the scoring run and the merge gate (the coordinator's, 2026-12-14)

- The independent check (`~/mtg/tuner-work/cause-graph/drafts/review-wipe-keys-1.md`, a
  checklist: lanes on ten cards, no number): merge. The eleven cards read from their
  text land where their words put them (Remove Enchantments returns only its
  controller's own cards: the known wrong above); the lanes diff holds no other ident;
  each emitter is a thin read of its view; the deleted code had no other caller; both
  ledger rows are pinned, and Psychic Pickpocket takes no `mass_bounce` twin; no reader
  of either key is missing from the list, and the board-wipe job read reads neither.
- Scoring run N192 against N186 (the 55 precons): 0 changed pairs (no precon holds a
  card whose idents change).
- The merge gate: the branch on main 0b74dc48; ONE full dump of the head f33125c0 (its
  source tree equal to the scored 8edc4bd4's) from main's checkout against main's
  baseline `4f6ddac5…` (`~/mtg/tuner-work/cause-graph/impact/wipe-keys-1/dump-f33125c0/`,
  `verdict-mine-f33125c0.txt`): lanes on 10 cards (Bile Blight, Consuming Tide, Cut the
  Tethers, Echoing Decay, Echoing Truth, Gloomdrifter, Hurkyl's Recall, Rebuild, Reduce
  to Dreams, Remove Enchantments); numbers, card basics, link facts, link values and
  need pages on both boards none. CI's checks on that head pass (the whole mtg-utils
  suite 16,264 passed, deck-forge 3,023).

