## Amendment, 2026-12-15: before the ramp lanes become labels: the parked mana and land clauses

The ramp design (`~/mtg/tuner-work/cause-graph/drafts/design-ramp-row.md`, §5 slice 0 (i))
found mana and land clauses that phase PARKS (leaves as unparsed text, an `Unimplemented` node,
beside a card's tree): the mana family's links (`links/mana.py`) cannot read them, and today's
ramp lanes reach most of those cards by oracle-text bridges. The slice before
("before the ramp lanes become labels: three small link gaps") stopped on two of them, Smoke
Spirits' Aid and the parked die results. This slice is facts only: **nothing in the tuner reads
the mana links or the mana number yet**.

### The census of shapes (main `6a902718`, before any fix)

Recounted on main by `~/mtg/tuner-work/cause-graph/impact/ramp-parked-clauses/census.py` (every
card whose corrected phase records park a text, an `Unimplemented` node's description or an
`unparsed_*` field, that names mana, a mana token or lands: 296 cards) and grouped by SHAPE by
`shapes.py` with the shared clause grammar's own reading of each parked text (`parse_clause`,
the anchored imperative; `scan_clause`, the last-resort verb scan); output `shapes-base.txt`.
Legal cards only, Un-cards (set type `funny`) and cards legal nowhere apart. "Bridge" is what the
lanes read today. Shapes in order of cards covered:

| shape | legal cards | three read from their text | lanes today, by | layer of the fix |
|---|---|---|---|---|
| **A. "Add <mana>" as the ability's own instruction** (`parse_clause` reads `ramp`) | 17 | Benthic Explorers ("{T}, Untap a tapped land an opponent controls: Add one mana of any type that land could produce"), Kyren Toy ("Add an amount of {C} equal to X plus one"), Conduit of Storms ("add {R} at the beginning of your next main phase this turn") | `ramp\|you\|` by `tree_synthesis/mana_ramp_lands._arm_ramp_dropped_add_mana_clause` and `_arm_ramp_grant_unimplemented_body` (a regex over the parked description, `_ADD_MANA_CLAUSE_RX`); lands (Cryptic Spires, Desert Cenote, Plaza of Harmony) none | a clause-grammar reader of the parked add and a link read of the parked node (no tree change) |
| **B. A mana token made in a parked clause** (the recovery stage's `make_token`, a mana token named) | 9 | Luxurious Locomotive ("Whenever this Vehicle attacks, create a Treasure token for each creature that crewed it this turn"), Visions of Phyrexia ("At the beginning of your end step, if you didn't play a card from exile this turn, create a tapped Powerstone token"), Erestor of the Council ("each opponent who voted for a choice you voted for creates a Treasure token") | `treasure_makers\|you\|` by the lanes' read of the recovered `make_token` node (`lanes/counters_voltron.py`), `ramp\|you\|` on Visions by its recovered Powerstone (`lanes/board_and_ramp.py`) | a link read of the recovery stage's `make_token` decoration, its count by a clause-grammar reader (no tree change) |
| **C. Another subject adds mana** (`scan_clause` reads `ramp`; "would add" and the scan's "additional" false hits out) | 4 of 7 hits (Drought and Mr. House's roll are the scan's "additional"; Vigorous Farming is a perpetual grant) | Victory Chimes ("{T}: A player of your choice adds {C}"), Drain Power ("Then that player loses all unspent mana and you add the mana lost this way"), Snowfall ("If that Island is snow, its controller may add an additional {U}{U} instead") | `ramp\|you\|` by the same text bridge | the same reader, its subject read ("you", "a player of your choice"); Snowfall's "instead" and Chancellor of the Tangle's whole parked opening-hand ability are other shapes |
| **L. A land card put onto the battlefield or searched for in a parked clause** | 5 | Averna, the Chaos Bloom ("As you cascade, you may put a land card from among the exiled cards onto the battlefield tapped"), Gate to the Aether ("that player reveals the top card of their library. If it's an artifact, creature, enchantment, or land card, the player may put it onto the battlefield"), Travel Through Caradhras ("For each Redhorn Pass vote, search your library for a basic land card and put it onto the battlefield tapped") | `extra_land_drop\|you\|` on Averna by `_EXTRA_LAND_DROP_PUT_RE` (`tree_synthesis/mana_ramp_lands._arm_extra_land_drop`); `ramp\|you\|` on Travel Through Caradhras by the text bridge; Gate to the Aether none | one shape each (a cascade's put, each player's upkeep reveal, a vote's count): a `misparsed_shapes` row writing phase's typed put or search; Borderland Explorer's search goes to a hand (no mana link kind), Pendant of Prosperity's put already has a typed link |
| **Aura token** | 1 | Smoke Spirits' Aid ("create a red Aura enchantment token named Smoke Blessing attached to that creature. Those tokens have … 'When enchanted creature dies, … you create a Treasure token'") | `treasure_makers` none; its Treasure reads `either` | a `misparsed_shapes` row writing phase's `Token` with `attach_to`, which every token lane would read |
| **Perpetual grants** (digital-only) | 2 | Vigorous Farming, Racketeer Boss | `ramp` / `treasure_makers` by the text bridge | no phase form: a perpetual grant of a triggered ability to a card in a library or hand |

Not parked clauses at all (the design's K4, recounted: their land put is typed but loses its land
filter or controller; stop rule (d), not this slice's): Kamahl's Druidic Vow, Nissa, Genesis Mage,
Planar Genesis, Boreas Charger, Omenpath Journey (typed, no parked text naming lands), Starfleet
Communicator (a parked `where X` binding only).

Out of the family (the census's other 100-odd legal hits): spend restrictions ("Spend this mana
only to …", which also sit beside typed mana: Anina, Natural Parallelist), "lose all unspent
mana" (Mana Short), permissions to play lands from another zone (Coram, the Undertaker; Serra
Paragon: no extra land play, CR 305.2), land-play locks (City in a Bottle) and mana-colour
replacements (False Dawn, Pale Moon).

**The rules**, each looked up with `rules-lookup` (the 2026-06-19 Comprehensive Rules):

- CR 106.1: "Mana is the primary resource in the game. Players spend mana to pay costs, usually
  when casting spells and activating abilities." 106.3: "Mana is produced by the effects of mana
  abilities (see rule 605). It may also be produced by the effects of spells, as well as by the
  effects of abilities that aren't mana abilities. A spell or ability that produces mana
  instructs a player to add that mana." 106.4: "When an effect instructs a player to add mana,
  that mana goes into a player's mana pool. … Each player's mana pool empties at the end of each
  step and phase."
- CR 111.2: "The player who creates a token is its owner. The token enters the battlefield under
  that player's control." 111.10a: "A Treasure token is a colorless Treasure artifact token with
  '{T}, Sacrifice this token: Add one mana of any color.'" 111.10h: "A Powerstone token is a
  colorless Powerstone artifact token with '{T}: Add {C}. This mana can't be spent to cast a
  nonartifact spell.'"
- CR 305.2: "A player can normally play one land during their turn; however, continuous effects
  may increase this number." 305.4: "Effects may also allow players to 'put' lands onto the
  battlefield. This isn't the same as 'playing a land' and doesn't count as a land played during
  the current turn." (the land shapes, left)
- CR 614.1a: "Effects that use the word 'instead' are replacement effects."
- CR 706.1: "An effect that instructs a player to roll a die will specify what kind of die to roll
  and how many of those dice to roll." 706.2: "… After considering all applicable modifiers, the
  final number is the result of the die roll." (Reckless Endeavor, Luck Bobblehead, Mr. House)

What each shape needs: A and C an add the link can size (106.3) and the player who adds (106.4:
"a player's mana pool"); B the token's maker (111.2) and its kind (111.10a, 111.10h); an
"instead" is an outcome of another instruction (614.1a), not a second one.

### Shape A and C: a parked add of mana (commit `1140c0ee`)

**The fix, at the clause-grammar layer, no tree change.** `clause_grammar.parked_mana(clause)`
reads a parked clause that adds mana: the ability's own instruction to add (`parse_clause`'s
existing `ramp` reading, the `_ADD_MANA` arm), or an add by a player the clause names ("a player
of your choice adds": `chosen`; "you add" after another instruction). Its `amount` is the mana
the words after "add" state: a run of symbols (`{C}{C}` 2; "{U} or {C}{U}" the smaller), or
"<number> mana" ("one mana of …" 1); `None` (counted) where the clause counts ("for each", "equal
to", an X, "this way"). `None` for a clause with "instead" (another add's outcome, CR 614.1a) or
"would" (a recolouring, False Dawn). `links/mana.py` reads it through `_parked_add(node)`, an
`Unimplemented` node's description, which `_produces` now accepts beside a typed `Mana`, so the
existing walks (the card's own chain, a granted body's `_grant_links`, the left-over walk) build
the link with `_mana_link`: the parked amount, `counted` where none, no restriction, no colours,
`verb` `Unimplemented`; `_recipient` reads the chosen player as `either`, `chosen`. A clause
opening on an event of its own (`clause_grammar.opens_on_an_event`) is held, as
`deaths._recovered_held` holds one. The record (`links.terms`) has a site at the parked node, so
every link's record facts come from it as for a typed one (no `LookupError` on the bulk).

Shape-mates (legal): Adarkar Unicorn, Benthic Explorers, Charmed Pendant, Conduit of Storms //
Conduit of Emrakul (both faces), Cryptic Spires, Desert Cenote, Elemental Resonance, Ice Cauldron,
Katilda, Dawnhart Prime, Kyren Toy, Plaza of Harmony, Pygmy Hippo, Runaway Growth, Spoils of Evil,
Summitfest Closing Ceremony, Tazri, Stalwart Survivor (A); Victory Chimes, Drain Power (C).
Plasm Capture (opens on "At the beginning of your next first main phase") is held.

No canary: no phase node is rewritten (the reader runs on phase's own `Unimplemented`
description, as `parked_discard_count` does); once phase types an add, the node is a `Mana` and
the typed read takes it with no change here.

### Shape B: a mana token a parked clause makes (commit `fb6d4207`)

**The fix, at the recovery-token and link layer, no tree change.** The recovery stage already
decorates a parked creation (`make_token`, its token types in `ConceptNode.reading`, another
player's creation marked `OtherPlayer`). `mana._parked_token_link` reads such a node naming a
mana token (`MANA_TOKENS`: Treasure, Powerstone, Gold), its count by
`clause_grammar.parked_token_count` (the stated number after "create", else counted; `tapped`
where it says so; `None` for a creation only inside a quoted ability, Racketeer Boss's perpetual
grant, and for an "instead", Mr. House), `theirs` where the recovered clause is another player's
(`recovery.is_theirs`, CR 111.2), held where the clause opens on its own event. The token link's
constructor is shared with `_token_links` (`mana._token_link`). A parked creation's stated
condition ("if you didn't play a card from exile this turn") takes the recovery stage's existing
`a condition` mark: `recovery._VERB_FAMILIES["create"]` now names `make_token` beside `Token`, so
the record holds the condition (`terms.UNREAD_CONDITION`), read by no lane (no lane reads
`ConceptNode.unread`).

Shape-mates (legal): Visions of Phyrexia, Reckless Endeavor, Luck Bobblehead (its Treasure arm),
Erestor of the Council (theirs). Held: Luxurious Locomotive (opens on "Whenever ~ attacks"), Mr.
House ("instead"), Racketeer Boss (inside a quoted grant). Not reached: Drowner of Truth (an
Eldrazi Spawn is a creature token the recovery's reading does not name), Ingenious Mastery (the
opponent's Treasure is the parked clause's second instruction, recovered as `draw`).

### The census of effects (the whole bulk, 35,447 cards)

`effects.py` (every card's mana links, every field, and `mana_made` on the three boards) on main
and on `fb6d4207`, compared by `diff.py`, tabled by `effects_table.py` (`effects-table.txt`): 46
cards' mana links move, every one by a gained link and none by a lost one; 22 are legal, the
other 24 Un-cards or legal nowhere (Rainbow Dash, Guilded Lotus, Mox Lotus …: the same shapes).
`mana_made` on Commander, before → after (every other number, lane and page: the proof below):

| shape | card | link gained | Commander |
|---|---|---|---|
| A | Adarkar Unicorn | mana 1, tap | 0 → 2.983 |
| A | Benthic Explorers | mana 1, tap (its cost counts once) | 0 → 0.675 |
| A | Charmed Pendant | mana, counted | 0 → 0.834 |
| A | Conduit of Storms // Conduit of Emrakul | mana 1 (front), 2 (back), attack trigger | 0 → 1.998 |
| A | Cryptic Spires, Desert Cenote, Plaza of Harmony | mana 1, a land's own | 0 → 0 |
| A | Elemental Resonance | mana, counted | 0 → 0.624 |
| A | Ice Cauldron | mana, counted | 0 → 0.834 |
| A | Katilda, Dawnhart Prime | mana 1, granted | 0 → 0.713 |
| A | Kyren Toy | mana, counted | 0 → 0.869 |
| A | Pygmy Hippo | mana, counted | 0 → 0.499 |
| A | Runaway Growth | mana, counted | 0 → 0.834 |
| A | Spoils of Evil, Summitfest Closing Ceremony | mana, counted, a spell | 0 → 0 |
| A | Tazri, Stalwart Survivor | mana 1, granted | 0 → 0.695 |
| C | Victory Chimes | mana 1, `either`, chosen | 0 → 4.561 |
| C | Drain Power | mana, counted, a spell | 0 → 0 |
| B | Reckless Endeavor | Treasure, counted | 0 → 0.788 |
| B | Visions of Phyrexia | Powerstone 1, tapped, a condition | 0 → 1.801 |
| B | Luck Bobblehead | Treasure, counted (beside its typed add) | 4.561 → 4.561 |
| B | Erestor of the Council | Treasure 1, `theirs` | 0 → 0 |

A counted amount no board carries reads :data:`mana_impact.UNCOUNTED` (1) and counts once; a
spell whose counted add is no more than its cost nets 0; a land's own mana is 0 (the land rule).
No lane ident moved (no tree changed: the proof kit's lanes, 0 changed). `card_land_costs` is
equal on all 46 cards (`landcosts-*.txt`). No card of the 55 precons (`deck.txt` under
`~/mtg/tuner-work/precons`, `heldout`, `fresh`) holds a card whose number moved.

### The hand recomputations (Commander; `handcalc.txt`, the board's printed inputs)

- **A, Charmed Pendant** ({4}, an artifact: "{T}, Mill a card: For each colored mana symbol in
  the milled card's mana cost, add one mana of that color"): a count the board does not carry
  reads 1 (`UNCOUNTED`) and counts once ("an amount counted off the board"), so one use as each
  seen copy arrives: the arrival row of a mana-value-4 rock times the share of games reaching each
  turn, summed, times 1 = 0.8340 (the test `test_a_parked_counted_add_counts_once_as_the_card_
  arrives` holds 0.8340 ± 0.5% and `mana_made` to the same sum on all three boards).
- **B, Reckless Endeavor** ({5}{R}{R}, a sorcery): one uncounted Treasure (1 mana) a cast, in the
  share of games each seen copy is cast: Σ arrival(t) × reaches(t) over turns 3 to 20 (turn 6:
  0.1193 × 0.978 = 0.1167; turn 7: 0.2129 × 0.924 = 0.1967; turn 8: 0.1921 × 0.835 = 0.1604; …)
  = 0.7880; `mana_made` 0.78804.
- **C, Victory Chimes** ({3}, an artifact: "{T}: A player of your choice adds {C}"): a {T}
  ability with no other cost, one use on each turn a copy is out: uses(t) = Σ_{s≤t} arrival(s) ×
  reaches(t) × stay(t−s) (turn 2: 0.0684 × 1.0 = 0.0684; turn 3: 0.0684 × 0.944 + 0.1718 =
  0.2364, where 0.944 is the share of a copy that arrived on turn 2 still out on turn 3, the
  one input not printed beside the arrival row), summed over turns 2 to
  20 = 4.5609, times 1 mana; `mana_made` 4.560905. The untap in each other player's untap step is
  not read as more uses (known wrong).

### The proof

- Tests (`tests/mtg-utils/test_links_ramp_parked_clauses.py`, real cards through `testkit`, 11
  new names in the snapshot): per shape a card and a contrast that must not gain a link (Snowfall's
  "instead", False Dawn's "would add", Mr. House's "instead", Racketeer Boss's quoted grant,
  Luxurious Locomotive's own event). Each was shown to fail with its condition removed
  (`mutations.txt`, `mutations2.txt`: the parked add's read, the parked token's read, the
  condition mark on a parked creation, the event-opening hold, the chosen recipient, another
  player's creation, the "instead" exclusions; each removal fails at least one test).
- The quick comparison against main's baseline (`quick-verdict.txt`): link facts differ on 46
  cards, all mana, 0 loose or errored; numbers moved: `mana` on 30 cards (the 46 less the 16 that
  stay 0); lanes 0 changed; need pages (Commander, Historic Brawl) 0 changed; no removal,
  card-draw or token number. Its reading: "nothing the tuner reads moved".
- The standing checks (`standing-checks.txt`, on `fb6d4207` with this file uncommitted): a/b PASS
  (40), c PASS.
- Whole suites under an empty HOME and cache: mtg-utils 16,549 passed, 973 skipped; deck-forge
  3,023 passed. Lint, format and `ty` clean.

### The shapes left (with counts, legal cards)

- **L, the parked land puts** (3): Averna, the Chaos Bloom (a put "as you cascade"), Gate to the
  Aether (each player's upkeep reveal, an artifact, creature, enchantment or land), Travel Through
  Caradhras (a vote's count of searches). Each is its own shape, and typing any of them writes a
  put or search every lane reads (the cheat and tutor lanes, the graveyard return beside
  Caradhras's search): stop rule (c), not built. Borderland Explorer's search goes to a hand (no
  mana link kind); Pendant of Prosperity's put is already typed.
- **The Aura token** (1): Smoke Spirits' Aid (stop rule (c), as the slice before).
- **Perpetual grants** (2): Vigorous Farming, Racketeer Boss (no phase form).
- **A parked "instead"** (2): Snowfall's "{U}{U} instead", Mr. House's "instead create that token
  and a Treasure token" (odd offers below).
- **A clause opening on its own event** (2): Luxurious Locomotive ("Whenever ~ attacks, create a
  Treasure token for each creature that crewed it"), Plasm Capture ("At the beginning of your next
  first main phase, add X mana"): held, as `deaths._recovered_held` holds one.
- **A whole parked ability** (1): Chancellor of the Tangle's opening-hand reveal.
- **Not reached by the recovery's reading** (2): Drowner of Truth's Eldrazi Spawn (a creature
  token's name), Ingenious Mastery's opponent's Treasures (a second instruction).
- **Not parked at all** (6, stop rule (d)): Kamahl's Druidic Vow, Nissa, Genesis Mage, Planar
  Genesis, Boreas Charger, Omenpath Journey, Starfleet Communicator.

**The bridges these fixes make redundant** (not deleted: each goes in the key slice that switches
its key): `tree_synthesis/mana_ramp_lands._arm_ramp_dropped_add_mana_clause` and
`_arm_ramp_grant_unimplemented_body` with `_ADD_MANA_CLAUSE_RX`, for every card of shapes A and C
(Chancellor of the Tangle, Plasm Capture, Snowfall and Vigorous Farming still need them or a
ledger row when `ramp|you|` switches); the lanes' reads of a recovered `make_token` Treasure or
Powerstone (`lanes/counters_voltron.py`'s `treasure_makers`, `lanes/board_and_ramp.py`'s
recovered Powerstone) for Visions of Phyrexia, Reckless Endeavor and Luck Bobblehead.
`_EXTRA_LAND_DROP_PUT_RE` is not made redundant (shape L is left).

### What stays known wrong

- **Parked spend restrictions are unread**: "Spend this mana only to pay cumulative upkeep costs"
  (Adarkar Unicorn, 2.983 on Commander where its mana pays only cumulative upkeep), Tazri's, Ice
  Cauldron's; the same as a typed add's parked restriction today (Anina, Natural Parallelist).
- **Counted amounts read 1** (`UNCOUNTED`) and count once: Kyren Toy's X plus one, Spoils of
  Evil's, Charmed Pendant's, Elemental Resonance's, Pygmy Hippo's and Drain Power's lost mana,
  Ice Cauldron's noted mana, the intensity adds; a spell's counted add nets 0 against its cost.
- **Conduit of Storms's mana comes at the next main phase**, read as at once.
- **Victory Chimes's untap in each other player's untap step** gives no more uses.
- **Luck Bobblehead's Treasure arm** is the alternative to its typed add within one ability (its
  number unchanged), its count (the even results of X dice) uncounted.
- **Visions of Phyrexia counts once** under the count-once ceiling on "a condition" (1.801), as
  every conditional repeating mana link does.

### Odd offers (both readings; nothing decided)

1. **Adarkar Unicorn's "Add {U} or {C}{U}"**: built as the smaller combination (1), as phase's
   `produced_amount` reads a choice among combinations of two sizes as 1; or the larger (2), the
   controller's free pick.
2. **Victory Chimes's "A player of your choice adds {C}"**: built `either` and `chosen` (a target
   player's add); or `yours`, the controller naming themself every time.
3. **Reckless Endeavor's "the other result"**: built as a count the board does not carry (1
   Treasure); or the other d12's mean, 6.5 (CR 706.2), the caster choosing which result deals
   damage.
4. **Mr. House's "If you rolled 6 or higher, instead create that token and a Treasure token"**:
   held (no Treasure link); or read as an outcome of the Robot creation at the die's chance (a 6
   among the rolls of 4 or higher on a six-sided die, one in three).
5. **Snowfall's "If that Island is snow, … {U}{U} instead"**: held (the typed {U} only); or
   weighed as an "instead" upgrade at the one condition value.
