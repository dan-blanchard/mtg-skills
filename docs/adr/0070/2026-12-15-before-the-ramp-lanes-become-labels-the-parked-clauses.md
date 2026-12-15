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
