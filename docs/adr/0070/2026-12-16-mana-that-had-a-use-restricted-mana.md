## Amendment, 2026-12-16: mana that had a use: restricted mana

Slice M4's first half of `drafts/design-mana-that-had-a-use.md` (section 2.9; the owner's
question Q1), after "mana that had a use: tokens and rituals" (M2).
`mana_use.mana_with_a_use` now sizes RESTRICTED mana (CR 106.6: "Some spells or abilities
that produce mana restrict how that mana can be spent"), which read 0 with "unsized:
restricted mana: not in the table" before. Symmetric sources (Mana Flare), the design's
other M4 half, are not in this slice. `mana_made` is unchanged on every card. Read by
nothing the tuner uses; not scored.

### The owner's decision it builds

The rulings digest, "THE OWNER'S DECISIONS OF 2026-12-16, MIDDAY", 20: "Restricted mana
reads the unrestricted use share times the share of your casts the restriction allows,
marked STATED, counted apart; a restriction to abilities or to a kind the cast-rate file
has no row for stays unsized." With 13 (no borrowed figure: a deliberate stated reading
chosen for this kind), 14 (own timing, carried worth) and 3 (never added to
`mana_made`). Decision 25 (the 1% status rule) is its own later slice: not built here.

### What the tree gives

`reads.mana_spend_alternatives` (the shared walk, beside `mana_spell_types`) reads a
`Mana` effect's restriction as its alternatives, any one sufficing: a spell type
(`"spell:Creature"`, the string split at its "or" as `mana_spell_types` splits it), any
spell (`SpellOnly`), an ability (`ActivateOnly`, or a `SpellTypeOrAbilityActivation`'s
ability arm), each choice of an `Any` list, and any other restriction as its own key
(`ChosenCreatureType`, `XCostOnly`, `SpellWithManaValue`, `SpellFromZone`, ...). Of more
than one restriction together, every key, none an alternative (no played card has one).
`ManaLink.spend_on` carries it; a Powerstone's and a Vibranium's come from their rule (CR
111.10h / 111.10w: "This mana can't be spent to cast a nonartifact spell", so an
artifact spell or any ability).

### The number

`mana_use.spend(link)` names the cast-rate file's rows (`data/own_cast_rates.json`, read
by `cost_impact.kind_of`, the cost-change number's own reader, and
`cost_impact.own_casts`):

- a spell type the file has a row for (creature, artifact, enchantment, planeswalker,
  battle, instant, sorcery, noncreature, colorless, multicolored, historic) its row; any
  spell the `all` row;
- instant or sorcery spells their union's row, `instant_sorcery` (phase writes "instant
  and sorcery spells" and "instant and/or sorcery spells" as one name; `_SPELL_KINDS`
  reads either as both types);
- another union no row gives (creature or enchantment spells: Open the Omenpaths) its
  larger single kind on each turn, marked `LARGER_KIND`;
- mana that may also pay for abilities (a Powerstone, Gwenna, Eyes of Gaea) by its spells
  alone; its ability spending is unread, marked `ABILITY_PART`.

The reading is the same source's unrestricted reading (M1's and M2's: the timing, the
share of the j-th extra mana, a ritual's pooled share, a held stock) with each turn's
share times

    kind_share(t) = min(1, c_kind(t) / c_all(t))

where `c` is `own_cast_rates.json` `yours.own.<kind>.mean[t]`, your mean casts of the
kind on your own turn t (measured on limited, carried to Brawl and Commander, its last
turn past 20). STATED, with the word `KIND_SHARE`. The `min(1, ...)` never binds: every
kind is a subset of every spell.

Limited's shares (`probe_hand.txt`): creature spells 0.7264 at turn 3, 0.6221 at turn 5
(the design's "about 0.62"); artifact 0.1312 / 0.1036; instant or sorcery 0.1328 /
0.2371; noncreature 0.2736 / 0.3779; colorless 0.0534 / 0.0355; planeswalker 0.0008 /
0.0018.

What stays unsized, each with its word:

- `ABILITIES` ("unsized: restricted mana only for abilities: no casts to read"): the
  file counts casts, never activations (Shang-Chi, Master of Kung Fu; The Enigma Jewel;
  Pit Automaton);
- `NO_ROW` ("unsized: restricted mana: a kind of spell the cast-rate file has no row
  for"): a creature type (Giada's Angels, Flamebraider's Elementals), legendary spells
  (Delighted Halfling: `historic` is wider, a borrowed figure), a type pair phase writes
  as one name with a type the file lacks (Séance Board's "instant, sorcery, Demon, and
  Spirit"), a mana value with no band row (Helga's creature AND mana value; Troyan's mana
  value or {X}); Ashling, Rimebound's mana value 4 or greater has the file's `mv_ge4` row
  and is left unsized here, against decision 20 (the backlog), a zone, a chosen type, {X} costs, kicked spells, an equip
  ability (Freya Crescent), and a restriction with no alternative read.
- A restriction that also GRANTS something: phase types no grant on any played source's
  `Mana` effect (Delighted Halfling's "that spell can't be countered" is not on the
  node); its mana is read by its kind (here no row), and the rider is protection's (the
  owner's decision 16), not read here.
- A land's own restricted mana: the land drop, nothing by the definition (Cavern of
  Souls, Plaza of Heroes), or, past it, slice M5's word (Eldrazi Temple's {C}{C}, Castle
  Garenbrig, Sunken Citadel): M1 reads no land's own extra mana, so no land changes here.
- A restricted link the slice's earlier words already hold keeps them (Food Chain's
  counted amount is read as M1 reads a counted amount; a one-shot permanent's mana keeps
  `ONE_SHOT`).

### Hand values beside `mana_made` (`hand_m4.py`, `hand_m4.txt`; tests within 0.5%)

The hand reading takes each use's unrestricted reading on its turn (M1's reviewed share
and timing, the link with its restriction taken off) times the kind share read straight
from the file. Mana that had a use / mana made, limited then Commander:

| card | kind | limited | Commander |
|---|---|---|---|
| Adherent's Heirloom | creature | 0.6026 / 3.3778 | 0.7637 / 4.5609 |
| Beastcaller Savant | creature | 0.6856 / 3.4697 | 0.7544 / 4.1514 |
| Gwenna, Eyes of Gaea | creature (+ abilities) | 0.9221 / 4.4392 | 1.1467 / 5.9656 |
| The Mightstone and Weakstone | artifact (+ abilities) | 0.1378 / 4.7907 | 0.2095 / 7.6297 |
| Thran Spider (Powerstones) | artifact (+ abilities) | 0.0662 / 2.2941 | 0.0831 / 3.1366 |
| Powerstone Engineer | artifact (+ abilities) | 0.0252 / 1.0240 | 0.0414 / 1.8744 |
| Delighted Halfling | legendary: no row | 0.9009 / 2.9452 | 0.9904 / 3.5000 |

Delighted Halfling reads its {C} alone, as Llanowar Elves reads its {G} (the M1 hand
figure 0.901 / 0.990). Every hand figure equals the entry's to the fourth place.

### The census (`census.py`, `census.txt`: the coverage rows of this slice's `--noneeds` dump against the baseline's, main `ef512960d`)

- Mana links sized in the baseline (M1, M2): 2,187; **0 differ**.
- Newly sized, stated: 95 links on 51 played nonland cards, 0.518% of played nonland
  weight (The Mightstone and Weakstone, Tablet of Discovery, Chandra, Chill of
  Compliance, Herd Heirloom, Gwenna, Paradigm Shifter the heaviest).
- Still unsized, in the played nonland pool: `NO_ROW` 34 cards (0.517%: Delighted
  Halfling, Freya Crescent, Heartwood Crafter, Giada); `ABILITIES` 7 (0.039%: Shang-Chi,
  The Enigma Jewel). Six restricted links now carry `ONE_SHOT` (a permanent's one-shot
  mana, M2's word: Eager Flameguide). Five read 0 as the unrestricted reading does (a
  filter's net 0, Hydro-Channeler; a land's Powerstone maker, Hall of Tagsin).
- The old word is on no link.

By restriction kind (`restricted_table.py`, `restricted_table.txt`, the played pool;
nonland weight):

| restriction | state | cards | weight |
|---|---|---|---|
| artifact, with abilities (Powerstones, Mightstone) | sized | 25 | 0.167% |
| instant or sorcery | sized | 10 | 0.124% |
| creature | sized | 6 | 0.090% |
| noncreature | sized | 2 | 0.064% |
| creature, with abilities | sized | 2 | 0.045% |
| planeswalker | sized | 2 | 0.018% |
| artifact | sized | 2 | 0.004% |
| any spell | sized | 1 | 0.003% |
| creature or enchantment (larger kind) | sized | 1 | 0.002% |
| a spell type with no row | unsized | 19 | 0.415% |
| another restriction (zone, mana value, X, Any with no row) | unsized | 15 | 0.102% |
| abilities only | unsized | 7 | 0.039% |
| a land's own mana | the land drop | 24 | (lands) |
| a land's own extra mana | M5's word | 4 | (lands) |

### Tests and mutations

`test_links_mana_use.py` holds the M4 tests: the hand values (six cards, two boards,
within 0.5%, `mana_made` beside them, the status stated, the word); the kind share against
the file at turns 1, 3, 5, 20 and 25; what the tree gives and how it reads (creature,
creature and abilities, a Powerstone, instant or sorcery, abilities only, legendary, an
`Any` list); abilities only unsized (Pit Automaton); a type no row names (Delighted
Halfling's equals Llanowar Elves', Intrepid Stablemaster's its {G} alone); a union read as
its larger kind; the formula as built; a restricted ritual at its pooled share times the
kind share. Séance Board and Pit Automaton join the unsized words' table.
`test_value_readout.py` pins a restricted source's figure marked stated, with its words.
`test_proof_kit_coverage.py` carries the Halfling's new word.

`mutations.txt`: 14 mutations, 13 caught (the kind share read as 1; the reading not
stated; abilities-only sized; a type with no row sized; a union read as the sum; instant
or sorcery not read as its union's row; the ability part's word dropped; a Powerstone's
`spend_on` dropped; an `Any` list read by its first choice; the ability arm dropped; the
old word kept; the casts read on the opponent's turn; a restricted ritual not scaled).
The fourteenth, `min(1, .)` dropped, cannot be caught: every kind is a subset of every
spell, so the cap never binds.

### The proof (`~/mtg/tuner-work/cause-graph/impact/mana-with-a-use-m4-restricted/`)

- ruff, format and `uvx ty check src/` clean.
- The whole mtg-utils suite under an empty HOME and cache: 17,604 passed, 973 skipped.
- The deck-forge suite: 3,023 passed.
- The quick comparison against the baseline `2db98450` (main `ef512960d`): "QUICK
  READING: nothing the tuner reads moved, as far as a quick dump can see"; cards moved
  per value: none; LINK FACTS differ on 3,445 cards, all mana: every mana link carries the
  new `spend_on` fact.
- The standing checks (`standing-checks-e6964baf3.txt`): PASS (a/b 40 PASS, c PASS).

### BEFORE ANYTHING READS THIS NUMBER

1. **The kind share is your casts of the kind over all your casts, on limited.** It
   says how often a turn's spending could have gone to the kind, not how often a deck
   built around the restriction spends it there: a Powerstone in an artifact deck, Herd
   Heirloom in a creature deck read low. Brawl and Commander carry limited's kind mix
   (creature-heavy): a noncreature kind likely reads low there, a creature kind high.
   The product spreads a turn's spending over its casts by count. Mana is fungible, so
   restricted mana pays the kind spell while the lands pay the rest. On a turn with two or
   more casts, the honest condition is that a kind spell was cast at all, so for a
   spell-only kind the reading errs low there. It errs high by the ability spending the use
   share counts (item 3).
2. **The ability part is unread.** Mana that may also pay for abilities (a Powerstone,
   Gwenna, Dalakos) is read by its spells alone. Reading the kind's cast share alone is a
   floor for such mana: the share of uses it could pay for, (c_kind + abilities) / (c_all +
   abilities), is at least c_kind / c_all.
3. **Any spell reads the unrestricted share** (Leyline Immersion, kind share 1), though
   that share counts ability spending the restriction forbids.
4. **A union no row gives reads its larger single kind**, a floor of the union (Open the
   Omenpaths: creature).
5. **A source with an unrestricted twin reads the better of the two per use.** Delighted
   Halfling and Tablet of Discovery read their unrestricted ability on every turn,
   whatever the restricted one reads (`probe_offers.txt`: the Halfling's legendary mana
   read at the historic row, or Tablet's read as no row, changes neither figure). Its
   status and words are still stated / `KIND_SHARE` when the restricted arm never wins
   (Tablet of Discovery's figure is wholly its measured {R}: the backlog).
6. **A grant on restricted mana is unread** (phase types none on a played source).
7. Never added to `mana_made` (the owner's decision 3). Decision 25 (a status by the
   worst input carrying at least 1% of the value) is its own slice.

### Coverage

`proof-kit coverage` with this slice's kit on its own `--noneeds` dump, `--against` the
baseline (`coverage-summary.txt`, `coverage-full.txt`, `entering.txt`): played nonland
covered **42.0% -> 42.3%** of play weight (cards 3,942 -> 3,964, +22, all stated: stated
2,704 -> 2,726); lands unchanged (0.9%). 28 nonland cards changed class (19 partly ->
covered, 3 unread -> covered, 6 unread -> partly); **none left covered**. Entering
covered, heaviest first: The Mightstone and Weakstone, Herd Heirloom, Isolinear
Processor, Resonating Lute, Somberwald Sage, Food Chain, Menagerie Curator, Automated
Artificer, Inga and Esika, Thran Spider, Hydraulic Helper, Cormela, Glamour Thief, Oaken
Siren, Repair and Recharge, Galazeth Prismari, Leyline Immersion, Purple Dragon Punks,
Abstract Paintmage, La Forge, Perceptive Engineer, Renowned Weaponsmith.

### Merged (2026-12-17)

- The owner's decision 20 is built: restricted mana reads the unrestricted use share times
  the share of your casts the restriction allows, marked STATED, counted apart; a
  restriction to abilities, or to a kind the cast-rate file has no row for, stays unsized.
- The independent review (`drafts/review-mana-m4-restricted.md`), by a reviewer who did not
  write the slice: MERGE AFTER TEXT FIXES, applied by the coordinator. Four hand values
  equal the code's to four places (Herd Heirloom 0.7007 / 0.8324 on limited / Commander;
  Gwenna, Eyes of Gaea 0.9221 / 1.1467); the new `spend_on` field is read off phase's typed
  restrictions and nothing in the source reads it; three mutations fail named tests. Listed
  for the owner and in the backlog: the product errs low on turns with two or more casts
  and high by ability spending (a later "turns with a cast of the kind" reading); Ashling,
  Rimebound's mana value row is unread; Commander reads limited's mix of kinds.
- The merge gate on `17a9546ac` (on main `ef512960d`): the whole pool compared with main's
  baseline: no number the tuner reads, lane or need page moved; the mana link facts differ
  on 3,445 cards, by the new field alone (no scoring run); the source stamp equal; CI's
  checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): played nonland by a number 42.0% -> 42.3% of play weight (22 cards
  enter, 0.24%, all stated: The Mightstone and Weakstone, Herd Heirloom, Isolinear
  Processor; none leave). Delighted Halfling stays partly covered (its legendary-only mana
  has no row).
- `mana_made` is unchanged on every card; none of the 2,187 links slices M1 and M2 sized
  moved.

