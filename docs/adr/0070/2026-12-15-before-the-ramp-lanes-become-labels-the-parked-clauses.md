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
of your choice adds": `chosen`; "you add" after another instruction). The anchored path peels a
player subject first ("that player", "each opponent", "target player", "they"), so such an add
reads as the card's own, its player taken from the tree; no card on the bulk has one (the
review's probe). Fix round 1 moves the reading into the tree (below). Its `amount` is the mana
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
`ConceptNode.unread`), and by no other family's link: `bodies` and card draw read no recovered
creation, and `deaths` builds none from one; a later instruction acting on the made token
(`terms._carry_result_waits`) or a limit word could carry the mark, and the census shows
neither (fix round 1 makes it structural, below).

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
  reaches(t) × stay(t−s) (turn 2: 0.0684 × 1.0 = 0.0684; turn 3: (0.0684 × 0.948 + 0.1718) × 0.999 = 0.2364, where 0.948 is the rock
  curve's stay one turn on (`Board.survives_rock`, limited's, stated for Commander) and 0.999
  the share of games reaching turn 3), summed over turns 2 to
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
- **Not parked at all** (stop rule (d)): six land puts typed without their land filter
  (Kamahl's Druidic Vow, Nissa, Genesis Mage, Planar Genesis, Boreas Charger, Omenpath Journey)
  and Starfleet Communicator's parked X binding.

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
- **Conduit of Storms's delayed add is read at once while Plasm Capture's**, the same delay
  written with its timing first, is held: word order decides.
- **Runaway Growth's "its controller" reads `yours`** where Wild Growth's reads `either`,
  `chosen` (the same number): phase's parked clause for Runaway Growth begins at "add", its
  subject cut off, while Wild Growth's add is typed with `ParentTargetController`; their texts
  agree (pinned by a test).
- **Elemental Resonance and Runaway Growth repeat** each turn or tap and count once.
- **Victory Chimes's untaps in other players' untap steps** give uses on their turns, mana for
  instant-speed spending only; the number counts one use on each of your own turns.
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

### Fix round 1 (the independent review's B, G and H; the owner's steer: the facts go into the tree)

The review found two latent faults in the reader no legal card hits: the anchored path read
"that player adds {R}" as the card's own add, and a half-match ("Add three to the result")
as an add. A first fix put a subject guard into the reader the link code called (commits
`e079101c`, `c23c0282`, kept). On the owner's steer (links are built on the tree; a gap is
closed by adding to the parse so the tree carries the fact) the link code now reads no clause
text: the facts are written into the tree where the parse is corrected, and the links read
them by structure.

**The reader** (`clause_grammar.parked_mana`, now called only by `misparsed_shapes` and the
recovery stage): it finds the first "add"/"adds" in the clause's first sentence (reminder text
and quoted abilities aside) and reads the words back to the instruction's start (a comma, a
colon, "then", "and"; a "may" dropped) as its subject, whole (`_ADDER`): none or "you" `you`; "a
player of your choice", "target player" `chosen`; "each player" `each`; "each opponent", "an
opponent", "target opponent" `opponents`; "its controller" `its controller`; any other subject
("that player adds {R}", "they add {B}") is no add. The add's object must name mana (a symbol,
or "mana" that is no "mana value" or "mana cost"), so a half-match is none. Symbols are sized by
the cost code's existing piece (`cost_text.mana_value_of_cost`, "{2}" 2) and recognised by the
grammar's existing `_MANA_ONLY_RX` (its own two patterns deleted). It returns `form` where the
clause's whole object is one phase types: `colorless` (symbols all {C}), `chosen color`.

**(a) Rows** (`misparsed_shapes._parked_typed_adds`, commit `b839c3a4`,
`test_parked_typed_add_canary`): a parked add the reader reads whole with a `form`, a stated
amount and a subject of `you` or `chosen` is written as phase's own `Mana`: `Colorless` (Mind
Stone's form) or `ChosenColor` (Coldsteel Heart's), the `Player` recipient for a player the
controller picks (Jetfire's "Target player adds"). Two legal cards: **Victory Chimes**
(`Colorless` 1, `Player`), **Desert Cenote** (`ChosenColor` 1). The links read them as every
typed add; their mana facts differ from the first hand-back only in `verb` (`Mana`).

**(b) Recovery marks** (`recovery.mark_parked_adds`, commit `e38a2754`): every other parked add
and every parked mana-token creation is marked on its concept (`ConceptNode.parked_mana`, the
reader's amount and subject; `ConceptNode.parked_tokens`, `parked_token_count`'s count and
`tapped`), in a unit's chain and in a granted body (Katilda, Tazri); a clause opening on its own
event is left unmarked (Luxurious Locomotive, Plasm Capture). `mana._parked_add` and
`_parked_token_link` read the marks; "its controller" is read as a typed
`ParentTargetController` is (`reads.object_controller_side`, split out of
`mana_recipient_side`). Why phase has no typed form for each: Benthic Explorers (the land is
the one its cost untapped: `AnyTypeProduceableBy` names a filter, not a paid object), Cryptic
Spires ("either of the circled colors": two deck-building choices, `ChosenColor` names one),
Plaza of Harmony (a Gate filter the reader does not build), Katilda and Tazri ("any of this
creature's colors": no form names the holder's colours), Adarkar Unicorn ("{U} or {C}{U}" and
a cumulative-upkeep restriction phase has no kind for), Conduit of Storms (a delayed add written
after its timing), Ice Cauldron (a noted amount), and every counted add (Kyren Toy, Spoils of
Evil, Charmed Pendant, Elemental Resonance, Pygmy Hippo, Drain Power, Summitfest Closing
Ceremony, Runaway Growth: no quantity form for the count); the four mana-token creations
(Reckless Endeavor, Visions of Phyrexia, Luck Bobblehead, Erestor of the Council) ride the
recovery's own `make_token` reading, now with their count marked by the same stage. **(c)**: no
card; no link code calls the clause grammar for this family.

**Why no other family can read the recovery changes, by structure.** `ConceptNode.parked_mana`
and `parked_tokens` are read only by `links/mana.py` (grep). The condition mark the `create`
family writes (`ConceptNode.unread`) is read by `links.terms` (by the node's own id: on that
node's record only; `_carry_result_waits` carries a record's `after`, never its conditions) and
by `deaths` (on a link it builds at that node, and it builds none at a recovered `make_token`:
`recovered_route` is `None` for it; and its whole-ability word "the text states a limit"), the
one path to another family, which the guard of `c23c0282` closes: a recovered `make_token` takes
only the condition mark. No lane, `bodies`, card-draw or job read consults either.

**Tests.** Real cards where the bulk holds the form: the instruction's own add (Benthic
Explorers, Kyren Toy, Charmed Pendant), "a player of your choice" (Victory Chimes, typed), a
player named before the comma that is not the subject (Spoils of Evil, `yours`), Runaway Growth
against Wild Growth. No card on the bulk parks a "target player", "each player", "an opponent",
"each opponent", "its controller", "that player" or "they" add, so those, the half-matches,
reminder text and a quoted ability are tested on clause text at the reader's level, each
subject's side through the family's own words (`test_a_parked_adds_side_follows_its_subject`).
Each fails with its condition removed (`mutations-fix1.txt`): the reviewer's mutation, ported
(the reader accepting any subject: `test_parked_mana_reads_the_add` fails on "that player adds
{R}" and "they add {B}"), no object check (three half-matches fail), reminder and quoted spans
read (two rows), an opponent's add read as yours (`test_a_parked_adds_side_follows_its_subject`),
"its controller" unread (one row); the canary asserts the misparse first.

**Runaway Growth against Wild Growth.** Both read "Whenever enchanted land is tapped for mana,
its controller adds an additional …". Wild Growth's add is typed with `ParentTargetController`
(`either`, `chosen`); phase's parked clause for Runaway Growth begins at "add an additional
amount of {G}" (the subject cut off), so it reads `yours`. Their texts agree; they differ by
phase's description, with the same number (`counts_as_yours`); pinned by a test.

**The census of effects, again** (`effects-tree.jsonl.gz`; `diff-fix1-tree.txt`,
`diff-final-fix1.txt`): against the first hand-back, Victory Chimes and Desert Cenote change
`verb` to `Mana` and Unglued Pea-Brained Dinosaur (an Un-card, "Add {2}") 0.891 to 1.781 on
Commander; nothing else; against main the same 46 cards.

**What every lane sees now, and the proof (a scored slice).** The quick comparison against
main's baseline (`quick-verdict-fix1.txt`): link facts differ on 46 cards, all mana, 0 loose or
errored; `mana` moved on 30 cards; no removal, card-draw or token number; need pages 0 changed;
LANES changed on the two typed cards, each judged by its text:

- **Victory Chimes** ("Untap this artifact during each other player's untap step. {T}: A player
  of your choice adds {C}."): `ramp|you|` stays, the SAME ident, now from the typed `Mana` where
  the text bridge `_arm_ramp_dropped_add_mana_clause` gave it before; `activated_ability|you|`
  leaves (right: its one ability is a mana ability, CR 605.1a, which that key does not count,
  as for every typed mana rock); `group_mana|each|` arrives (right: the mana can go to any
  player the controller picks, the `Player` recipient phase types for "target player adds");
  its colour sources gain {C} (right).
- **Desert Cenote** ("As this land enters, choose up to two colors from among cards in your
  hand. … {T}: Add one mana of a chosen color."): `ramp|you|` arrives by the lane's existing land
  rule for a land whose mana fixes (as a typed `ChosenColor` land's does; the owner's boundary
  (6) deletes the ramp key on lands in its own scored slice); its colour sources read "any"
  where they read {C} (right that it is no {C}-only land; the chosen colours are up to two
  colours from the hand, which no source read narrows).

No card of the 55 precons holds either. **The bridge arms**: none is dead.
`_arm_ramp_dropped_add_mana_clause` still serves every parked add phase has no typed form for
(Adarkar Unicorn, Benthic Explorers, Charmed Pendant, Conduit of Storms, Elemental Resonance,
Ice Cauldron, Kyren Toy, Plasm Capture, Pygmy Hippo, Runaway Growth, Spoils of Evil, Summitfest
Closing Ceremony, Drain Power, Chancellor of the Tangle), `_arm_ramp_grant_unimplemented_body`
Katilda and Tazri, `_EXTRA_LAND_DROP_PUT_RE` Averna; each goes when its key switches to the
label, the marked links standing for it. Lint, format, `ty` clean; the slice's tests and the
canary pass; whole suites under an empty HOME and cache: mtg-utils 16,569 passed, 973 skipped;
deck-forge 3,023 passed.

### The owner's steer, the reviews, the scoring run and the merge gate (the coordinator's, 2026-12-15)

- The first build read the parked clauses' text inside the mana LINK code (the coordinator's
  brief had told the builder to stop on any change to a lane, which pushed it off the tree).
  The owner's steer, 2026-12-15: links are built on the IR, and a gap is closed by adding to the
  parse so the IR carries it. Fix round 1 was redone on that: the facts are in the tree (a typed
  `misparsed_shapes` row where phase has a form, a recovery mark where it has none), and the
  slice became a scored one.
- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-ramp-parked-clauses.md`):
  merge after text fixes on the first build (its hand numbers equal the code's: Victory Chimes
  4.5609, Reckless Endeavor 0.7880, Visions of Phyrexia 1.8014), with a finding that the reader
  dropped a clause's subject; then, on the redone round: MERGE: no text in link code; the typed
  rows match phase's forms for parsed look-alikes (Jetfire's "target player adds", Coldsteel
  Heart's chosen colour); the lane changes are right; its mutation (the reader accepting any
  subject) now fails named tests.
- Fix round 2, after the rebase onto "link code reads the tree": that slice's guard failed on
  two imports in `links/mana.py`; the mark types moved to `_card_ir/parked_marks.py` (a module
  importing nothing of the package), and `recovery.is_theirs`, a reader of the node's `scope`
  and `reading`, joined the guard's pinned list (checked by the coordinator from its body).
- Scoring run N210 against N209 (the 55 precons): 0 changed pairs.
- The merge gate: the branch rebased on main cfcd92ca; ONE full dump of the head 3058c1eb (the
  merged head's source and tests trees are equal to it) from main's checkout against main's
  baseline `94bfa8cb…` (`~/mtg/tuner-work/cause-graph/impact/ramp-parked-clauses/dump-3058c1eb/`,
  `verdict-mine-3058c1eb.txt`): the mana number on 30 cards, mana link facts on 46 and link
  values on 44, none loose or errored; lanes on Desert Cenote and Victory Chimes; no removal,
  card-draw or token number, no need page, no card basic. CI's checks pass (16,584 passed in
  the mtg-utils suite, the guard among them).

