## Amendment, 2026-12-14: the blink lanes become labels: the maker key and the self-blink key

The blink design's step 3 and the part of its step 4 the owner's boundary (1) needs
(`~/mtg/tuner-work/cause-graph/drafts/design-blink-label.md`): each blink lane is a thin
emitter over its view in `labels.BLINK_KEY_VIEWS`, as the removal keys became (part one,
2026-12-14). No link fact, number, row or need page changes. Outputs:
`~/mtg/tuner-work/cause-graph/impact/blink-keys/` (the recount on main 92ee9cb8's baseline,
`views.sql`, `census.sql`, `recount-main-92ee9cb8.txt`; the whole-bulk probes `probe.py` →
`probe-e5109dcf.jsonl.gz`, `probe-17616fac.jsonl.gz`; the quick dump `q-11ce7a24/` and its
`quick-verdict-11ce7a24.txt`; the classified lanes diff `classify.py` →
`lanes-diff-11ce7a24.txt`; the readers `readers.py` → `readers-diff-11ce7a24.txt`; the
scoring decks `decks.py` → `decks.txt`; the full dump `dump-11ce7a24/` and its verdict;
`mutations.txt`). Card texts are `proof-kit card` (`cards-*.txt`); rule texts `rules-lookup`
on the 2026-06-19 rules file (`rules.txt`).

### The decisions it builds on (quoted from the rulings digest)

- The owner's "THE BLINK FAMILY'S BOUNDARIES", 2026-12-13: "(1) "Not a maker
  (Recommended)": a card that can only blink ITSELF (29 cards: Aetherling, Argent Sphinx,
  Flickering Spirit) leaves the blink-maker key; it keeps its own self-blink key and its place
  on "a creature enters" and "leaves the battlefield" commander pages. (2) "A delayed blink,
  served (Recommended)": an exile of your OWN creatures "until this leaves the battlefield"
  (13 legal cards: Glorious Protector, Safe Haven, Idris, Soul of the TARDIS) is a blink maker
  by the rules and joins the maker key and its page." (3), the membership floor's "worth
  blinking" mark, is a later scored slice: the LOW `blink_flicker|you|` and its cross-open
  are unchanged here.
- The coordinator's G122 ((1) a self-exile returned transformed is no blink; (2) an
  opponent's-only flicker is no maker; (3) an exile returned under your control is removal,
  not a blink; (4) blinks stay out of protection), G124 (a self-exile returned under an
  opponent's control is no blink), G127 ((1) Rescue from the Underworld, (2) Thieves'
  Auction, (3) The Best of Both Worlds: no makers), G129 (Unyielding Gatekeeper stays a
  maker; it does: its `under` reads `owner`), G66 ("A blink is still no removal"), and the
  owner's "keep own-target uses".
- The coordinator's G130, on this slice's two odd offers: (1) Cosima, God of the Voyage,
  Lae'zel, Githyanki Warrior and Meandering Towershell, which blink only themselves and have
  no link, keep `self_blink` by bridge-ledger rows pinned by the key, so the owner's boundary
  (1) holds for them on the entering and leaves pages; never the maker key. (2) Wormfang Newt
  and Wormfang Turtle, whose own land is exiled until they leave, stay on "Creatures
  entering" through the flicker extra, as land blinkers such as Ruin Ghost already were; the
  extra not typed by what a maker's link can take is a backlog entry.

### The rules

CR 400.7 ("An object that moves from one zone to another becomes a new object"), 603.6a and
603.6c (it enters, and it left), 610.3 (an "until" return), 110.2a (a put under the
instructed player's control), 614.1a (an "instead" is a replacement), 712.2 and 712.14 ("A
double-faced card put onto the battlefield from a zone other than the stack enters the
battlefield with its front face up by default").

### The census, recounted on main 92ee9cb8 (`recount-main-92ee9cb8.txt`)

| key against view | both | key only | view only |
|---|---|---|---|
| `blink_flicker\|you\|enabler` / `blinks_others` | 150 / 137 / 135 | 69 / 66 / 61 | 13 / 13 / 13 |
| `self_blink\|you\|` / `blinks_itself` | 24 / 22 / 19 | 25 / 25 / 25 | 1 / 1 / 1 |

All / legal anywhere / Commander-legal, the views over the baseline dump's leave links. Equal
to the facts slice's census in every cell and card.

### The back face (e5109dcf)

A lane emits per tree, and a tree's own leave links do not know a back face's return "(front
face up)" (`DeathLink.transformed` is turned over in `deaths.card_leave_links`, which knows the
card's layout and front name). The card's form now reaches the tree through the face's own
phase record: `deaths.is_back_face(tree)` is true for a face past the first (`face_index`) of a
card whose phase `layout` is one of `_TRANSFORMING_LAYOUTS`, and `labels.blink_key_view_links`
and `blink_links` (through `_tree_blink_reads`) turn such a face's self-returns as
`card_leave_links` does, by the one shared `deaths.returned_front_face_up` (the old inline
code in `_leave_links_at` now calls it; no link fact moves). The records are read only for a
tree that has a self-return, so about 60 trees on the bulk. Proof on the whole bulk
(`probe.py` over every card the pool holds, 35,447): `is_back_face` equals the per-card rule
(`layout` in the transforming layouts and a name other than the front's) on every tree of
every card; the per-tree views equal the per-card views for both keys on every card; each lane
equals its per-card view on every card (0 differences each). No back-face Saga holds either
key: The Argent Etchings and the nine others are in the "returns as another face" class
below, out of both. The backlog entry "the blink views' facts read by face only per card" is
closed.

### `self_blink` (e5109dcf)

`stax_and_tempo._self_blink_lane` emits `self_blink|you|` where a tree holds a link in
`labels.blinks_itself`. Lanes diff: 25 out, 4 in, every one in a class:

| class | cards |
|---|---|
| out, (c) G122 (1): returns as another face | 22: Ajani, Nacatl Pariah; Chandra, Fire of Kaladesh; Clive, Ifrit's Dominant; Crystal Fragments; Dion, Bahamut's Dominant; Elesh Norn // The Argent Etchings; Grist, Voracious Larva; Huatli, Poet of Unity; Jace, Vryn's Prodigy; Jill, Shiva's Dominant; Jin-Gitaxias // The Great Synthesis; Joshua, Phoenix's Dominant; Kytheon, Hero of Akros; Liliana, Heretical Healer; Nicol Bolas, the Ravager; Nissa, Vastwood Seer; Sheoldred // The True Scriptures; Sorin of House Markov; Tamiyo, Inquisitive Student; Terra, Magical Adept; Urabrask // The Great Work; Vorinclex // The Grand Evolution |
| out, (c) G124: under an opponent's control | 2: Sol'Kanar the Tainted; Zuko, Conflicted |
| out, (c) G127 (1): a sacrificed creature reanimated (an instant; no permanent of its own leaves) | 1: Rescue from the Underworld |
| in, (a) by the label | 1: Estrid's Invocation (its granted upkeep trigger exiles the card and returns it, CR 400.7; the old lane read no granted trigger) |
| in, (b) by ledger rows (G130 (1)) | 3: Cosima, God of the Voyage; Lae'zel, Githyanki Warrior; Meandering Towershell |

Three ledger rows (below). `_SELF_BLINK_RETURN_TAGS` (`lanes._shared`), read by the old lane alone, is
deleted (the backlog's "one tag set, two copies" closed).

### `blink_flicker|you|enabler` (17616fac)

`board_and_ramp._blink_flicker` emits the maker key where a tree holds a link in
`labels.blinks_others`; the old structural walk and `_watches_your_permanent` (its only
caller) are deleted, with five crosswalk imports only it used. Lanes diff: 65 out, 13 in:

| class | cards |
|---|---|
| out, (c) boundary (1): blinks only itself | 23 (+3 below): Aethergeode Miner; Aetherling; Anurid Brushhopper; Argent Sphinx; Djinn of the Fountain; Estrid's Invocation; Fleeting Spirit; Flickering Spirit; Ghost Council of Orzhova; Hikari, Twilight Guardian; Kimoyo Beads; Nezahal, Primal Tide; Noctis, Heir Apparent; Norin the Wary; Obzedat, Ghost Council; Ojutai Exemplars; Phoenix of Iteration; Saltskitter; Shorecrasher Elemental; Stenn, Paranoid Partisan; Sundering Sentinel; Teysa of the Ghost Council; MagicConsecrated Sphinx (legal nowhere). Each keeps `self_blink` |
| out, (c) boundary (1), no link | 3: Cosima, God of the Voyage (the return is a trigger the exile grants the exiled card); Lae'zel, Githyanki Warrior (a trigger its cast grants itself); Meandering Towershell (its attack trigger's own object). They gain `self_blink` by ledger rows (G130 (1)) |
| out, (c) G122 (1): returns as another face | 22 (the `self_blink` list) + 2 with no link: Conqueror's Galleon ("exile it at end of combat, then return it to the battlefield transformed"), Jecht, Reluctant Guardian |
| out, (a) CR 603.6c: no permanent leaves the battlefield | 6: Death or Glory, Wake to Slaughter (graveyard cards), Dubious Challenge (library cards), Esper Origins (the spell itself, "If this spell was cast from a graveyard, exile it, then put it onto the battlefield transformed"), Rona, Herald of Invasion's back face (a card from a hand), In Residence (legal nowhere) |
| out, (c) G122 (2) / (3), G124, G127 | 9: Mystifying Maze; Housemeld, Vindictive Triumph; Sol'Kanar the Tainted, Zuko, Conflicted; Rescue from the Underworld; Thieves' Auction, Gerrymandering (an Un-card); The Best of Both Worlds (no link; no row, G127 (3)) |
| in, (c) boundary (2): your own permanents exiled until the card leaves | 13: Abdel Adrian, Gorion's Ward; Day of the Dragons; Glorious Protector; Helvault; Idris, Soul of the TARDIS; Mardu Siegebreaker; Phantom Steed; Safe Haven; Synod Sanctum; Worldgorger Dragon; Wormfang Newt; Wormfang Turtle; Yannik, Scavenging Sentinel |
| kept by a ledger row | 4, below |

No card is in no class and no (d) card remains.

### The ledger rows (`bridge_ledger.py`, a block of their own)

Each gap-gated on the tree having no link in its key's view (`_no_blink_maker_link`,
`_no_self_blink_link`), each match one clause's words. A scan of every tree of every card the
bulk holds (`rowscan.py` → `rowscan.txt`) finds each row's match on its own pin's face and on
no other tree, and each fires there. Keyed `blink_flicker`, subject `enabler`:

- `self_or_creature_exile_creature_arm_dropped` (upstream parse failure, a listed misparse):
  Kaya, Ghost Assassin's "[0]: Exile Kaya or up to one target creature. Return that card to the
  battlefield under its owner's control at the beginning of your next upkeep." Phase types the
  exile as one of the card alone.
- `flip_gated_granted_blink_unread` (grammar straggler): Frenetic Sliver's granted "flip a coin.
  If you win the flip, exile this permanent and return it ..." (the shared effect walk drops a
  flip's outcomes as the card's own drawback).
- `replacement_blink_unread` (grammar straggler): Cosmic Intervention's "If a permanent you
  control would be put into a graveyard from the battlefield this turn, exile it instead.
  Return it ..." (no link shape holds such a replacement, CR 614.1a).
- `combat_damage_blink_unread` (grammar straggler): Gossip's Talent's "Whenever a creature you
  control deals combat damage to a player, you may exile it, then return it ..." (the event is
  not one of `deaths._EVENTS_ON_THE_BATTLEFIELD`).

Keyed `self_blink` (G130 (1)):

- `granted_return_self_blink_unread` (grammar straggler): Cosima, God of the Voyage's "At the
  beginning of your upkeep, you may exile Cosima. If you do, it gains "Whenever a land you
  control enters, if Cosima is exiled, ... If you don't, return Cosima to the battlefield ...""
  (the return is in a trigger the exile grants the exiled card).
- `cast_granted_self_blink_unread` (grammar straggler): Lae'zel, Githyanki Warrior's "When you
  cast this spell, it gains "When this creature becomes the target of a spell or ability an
  opponent controls, you may exile this creature, then return it to the battlefield under its
  owner's control."" (a trigger its cast grants itself; the card added to the snapshot).
- `attack_self_blink_unread` (grammar straggler): Meandering Towershell's "Whenever this
  creature attacks, exile it. Return it to the battlefield under your control tapped and
  attacking ..." (an attack is not one of `deaths._EVENTS_ON_THE_BATTLEFIELD`; retires with
  the combat-event object read the backlog holds).

### The readers, before and after (`readers-diff-11ce7a24.txt`: each serve read by the
dumped idents under its own tree's specs, over every card holding a blink key on either side)

- THE ENTERING AND LEAVES PAGES (boundary (1)): the flicker extra (`signal_specs._shared.
  _FLICKER_EXTRA`, the "Blink / flicker" sub-avenue of "Creatures entering — yours",
  "Permanents entering" and "Leaves-the-battlefield") serves `self_blink|you|` beside the
  enabler, and `lanes.manifest.PERMANENT_ENTRY_SUBJECTS` holds `("self_blink", "")`, so the
  "Permanents entering" page's own serve takes a self-blinker too. The extra: 219 before, 193
  after, 39 out, 13 in (at 11ce7a24, before the three `self_blink` rows: 190, 42 out). Every card that blinks only itself and holds `self_blink` (23) stays on
  all three pages, and so do Cosima, God of the Voyage, Lae'zel, Githyanki Warrior and
  Meandering Towershell, by their `self_blink` ledger rows (G130 (1); at 11ce7a24, before the
  rows, they had dropped off). Lost from them: the 24 other-face returns, the 6 no-permanent
  cards and the 9 the rulings name. Wormfang Newt and Wormfang Turtle, which exile a land of
  yours, enter the creature page's extra as land blinkers such as Ruin Ghost already sat there
  (G130 (2); the untyped extra is a backlog entry). The 13 own
  until-leaves exiles enter. The "Permanents entering" page's own serve loses 6 (Crystal
  Fragments, Jin-Gitaxias, Sol'Kanar, Zuko, Thieves' Auction, Gerrymandering), each also out of
  the extra; the other movers keep `permanent_etb|you|put`.
- The "Blink / flicker" avenue (`blink_flicker|you|`, serve the enabler): 219 → 167, the
  lanes diff exactly. The `self_blink` spec (serve `self_blink` ∪ the enabler) and the `blink`
  preset (HIGH `blink_flicker` ∪ `self_blink`: `_blink_maker_concept`,
  `_blink_maker_from_signals`, unchanged code): 219 → 193, 39 out, 13 in (with the G130 rows;
  the extra likewise).
- "ETB value to re-deliver" (`self_etb_payload`, serve the enabler with recursion and recast):
  339 → 291 among these cards, 61 out (the 26 self-only blinkers among them: no maker,
  boundary (1)) and the 13 in.
- The DOER role `("blink_flicker", "enabler")` (`avenue_spec_for`, `ranking._unit_role`,
  `metrics.focus`): follows the key, 65 out, 13 in.
- Need pages: no need on either board reads a blink key (the baseline's `needs`: no key or
  ident naming one); the commander leaves needs read the links; the `_EVENT_MAKER_KEYS["leaves"]`
  fallback opens no page on main. The quick and full dumps: no need page moves.
- Protection (`protects-board`, the protection job read), the removal walk's sibling-return
  veto and the interaction job read: no blink key read, unchanged (G122 (4)).
- Unchanged readers by grep: `phase_crosscheck`'s key map (diagnostic), `_sweep_detectors`'s
  label row, `discovery._novelty` and `membership_floor`'s LOW ident.

What still serves the 24 other-face returns: each keeps other high idents (most
`permanent_etb|you|put`; ten `self_etb_payload|you|`; `other-face-serving.txt`); none is left
with nothing.

### Hand-written, named as such

The enters payoff keys (`creature_etb`, `permanent_etb`, `self_etb_payload`,
`tribal_etb_multi`, `typed_enters_punish`, `trigger_doubling|you|enters`, `entered_attacker`),
`recast_etb`, `permanent_recast`, `ltb_matters`, `phasing_makers` and the membership floor's
LOW `blink_flicker|you|` stay hand-written lanes (no "enters" link family yet).

### Proof

Quick dump of 11ce7a24 against main's baseline (`516dc1cc…`): lanes on 78 cards (the 65 + 13
maker movers; the `self_blink` movers are among them), numbers, card basics and link facts
none, need pages none on either board, the clean-card sample equal (UNVERIFIED by `deaths.py`'s
refactor, which the full dump settles). The full dump of 11ce7a24 (`dump-11ce7a24/`, SRCHASH
`7408fb98…`), its verdict run from main's checkout (`verdict-11ce7a24.txt`): numbers, card
basics, link facts, need-read numbers and link values none; need pages none on either board
(Commander 503, Historic Brawl 342); the table scan 31 rows ok; `VERDICT: TUNER-READ VALUES
MOVED (scoring run needed): lanes on 78 cards`, the quick dump's lanes card for card.

With the G130 (1) rows (e0828c12), the full dump `dump-e0828c12/` (SRCHASH `97726823…`), its
verdict from main's checkout (`verdict-e0828c12.txt`): numbers, card basics, link facts,
need-read numbers and link values none; need pages none on either board; the table scan 31
rows ok; `VERDICT: TUNER-READ VALUES MOVED (scoring run needed): lanes on 78 cards`. Still 78:
the three cards gaining `self_blink` were already among the movers (they leave the maker
key); against 11ce7a24's dump the lanes differ on those three alone. The readers recounted on
it (`readers-after-e0828c12.json`): the flicker extra and the `self_blink` spec 219 → 193, the
three back on all three pages and off the maker's own pages. CI's checks and the standing
checks on the final head: `ci-<sha>.txt`, `standing-checks-<sha>.txt` in the outputs folder.
Tests: `tests/mtg-utils/test_links_blink_keys.py` (52); each of eight changes undone in turn
fails named tests (`mutations.txt`). Scoring decks holding a
mover (`decks.txt`): TimeyWimey_WHO (Idris, Soul of the TARDIS, in), CreativeEnergy_M3C
(Aethergeode Miner, out of the maker key, keeps `self_blink`), PartyTime_CLB (Glorious
Protector, in).

### The review, the scoring run and the readings

An independent review (`~/mtg/tuner-work/cause-graph/drafts/review-blink-keys.md`, on the
frozen copy at a21251c8; the judgement by one reviewer, the recounts and mutation runs by a
second agent from a written checklist, spot-checked): merge after text fixes, nothing to
change in code, a lane or a page. Every class of the lanes diff was read from card text
(the six cards that move no permanent off the battlefield are right by CR 603.6c; all 26
self-only blinkers hold `self_blink`); each of the seven ledger rows is a blink of its
key's kind, fires on its pin alone and names what retires it; on five commanders with
entering or leaves pages no self-only blinker is lost and only the own until-leaves
exiles are new; all ten back-face Sagas hold neither key; no caller of the deleted code
is left; the low `blink_flicker|you|` ident is on 2,068 cards before and after. Its recount
of the lanes diff (78 cards, no other ident), of the census and of the write-up's counts
agrees with the above; every mutation, each ledger row's removal among them, fails a
named test. Its text fixes are in (the extra's count, a docstring, two test comments, the
backlog's line on the back-face turn's layouts).

Scoring run N173 (the tuner on the 55 precons at a21251c8 against N172): no changed swap
on any of the three sets.

The readings (the coordinator's, under the owner's delegation; the rulings digest's G129,
G130 and G133): Unyielding Gatekeeper stays a maker; Cosima, God of the Voyage, Lae'zel,
Githyanki Warrior and Meandering Towershell keep their place by `self_blink` ledger rows;
Wormfang Newt and Wormfang Turtle stay offered as land blinkers already were; the 24 cards
that return as another face are offered on no entering or leaves page through the extra,
as built (a transform happens once; the commander leaves needs still read their leave
links), to revisit with a typed extra.
