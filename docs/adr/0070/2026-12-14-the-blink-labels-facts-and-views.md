## Amendment, 2026-12-14: the blink labels: three facts and a view per key

The blink lanes become named views over the leave links, as the removal lanes did. This
slice is the design's steps 1 and 2 (`~/mtg/tuner-work/cause-graph/drafts/design-blink-label.md`,
census `impact/blink-label/`), after the link gaps it found were closed ("before the blink
lanes become labels: the link gaps the census found"): three new link facts and three views.
It changes no lane, no reader and no number; nothing reads the facts or the views yet.
Outputs: `~/mtg/tuner-work/cause-graph/impact/blink-facts/` (the whole-bulk pass `probe.py` →
`probe-wip.jsonl.gz`, the census `census.py` / `classes.py` → `census-wip.json`,
`classes-wip.txt` and the reasoned `census.txt`, the raw return census `rawret.py`, the kit
dump and its verdict against main dca5ed35's baseline `08b07452…`). Card texts are `proof-kit
card` (`cards1.txt`, `cards2.txt`); rule texts `rules-lookup` on the 2026-06-19 rules file.

### The decisions it builds on

- The owner's, 2026-12-13, "THE BLINK FAMILY'S BOUNDARIES": "(1) "Not a maker
  (Recommended)": a card that can only blink ITSELF (29 cards: Aetherling, Argent Sphinx,
  Flickering Spirit) leaves the blink-maker key; it keeps its own self-blink key and its place
  on "a creature enters" and "leaves the battlefield" commander pages. (2) "A delayed blink,
  served (Recommended)": an exile of your OWN creatures "until this leaves the battlefield"
  (13 legal cards: Glorious Protector, Safe Haven, Idris, Soul of the TARDIS) is a blink maker
  by the rules and joins the maker key and its page." (3), the membership floor's mark, is a
  later scored slice.
- The coordinator's G122: "(1) A card that exiles itself and returns TRANSFORMED is no blink
  … (2) A flicker that can only take an OPPONENT'S permanent is not served as a blink maker
  (Mystifying Maze) … (3) An exile returned under YOUR control is removal by the label, not a
  blink (Housemeld, Vindictive Triumph): the permanent does not come back to its controller,
  G66's own test. (4) Blinks stay out of protection". G124: a self-exile returned under an
  opponent's control is no blink; "A transformed return … IS a blink as a link fact". G66: "A
  blink is still no removal." The owner's "keep own-target uses" (2026-12-01).

### The rules, as `rules-lookup` returns them

- CR 400.7: "An object that moves from one zone to another becomes a new object with no memory
  of, or relation to, its previous existence."
- CR 603.6a: "Each time an event puts one or more permanents onto the battlefield, all
  permanents on the battlefield (including the newcomers) are checked for any
  enters-the-battlefield triggers that match the event." CR 603.6c: "Leaves-the-battlefield
  abilities trigger when a permanent moves from the battlefield to another zone".
- CR 603.7a: "Delayed triggered abilities are created during the resolution of spells or
  abilities, as the result of a replacement effect being applied, or as a result of a static
  ability that allows a player to take an action."
- CR 610.3: "Some one-shot effects cause an object to change zones "until" a specified event
  occurs. A second one-shot effect is created immediately after the specified event. This
  second one-shot effect returns the object to its previous zone." 610.3c: "An object returned
  to the battlefield this way returns under its owner's control unless otherwise specified."
- CR 110.2: "A permanent's controller is, by default, the player under whose control it
  entered the battlefield." 110.2a: "If an effect instructs a player to put an object onto the
  battlefield, that object enters the battlefield under that player's control unless the effect
  states otherwise."
- CR 111.7: "A token that's in a zone other than the battlefield ceases to exist."
- CR 712.14: "A double-faced card put onto the battlefield from a zone other than the stack
  enters the battlefield with its front face up by default." 712.14a: "If a spell or ability
  puts a double-faced card onto the battlefield "transformed" or "converted," it enters the
  battlefield with its back face up."

### The facts (5d13b160, 28047ffb, b196d227)

One shared walk, `reads.blink_return`, finds the instruction of an exile's ability that puts
back what the exile took: the walk `deaths._comes_back` made, over `reads.returns_what_it_took`
unchanged (the first return to the permanent's controller, else the first under an opponent's
control). `back` is what it was; the three facts are read off that instruction.
`reads.linked_return` is `exiles_until_host_leaves`' linked return (Oblivion Ring's second
trigger), parameterised so both read one walk. Against main every link fact is equal but the
three new fields (the proof below).

**`returns`** (`reads.return_timing`): which delayed triggered ability (CR 603.7a,
`reads.delayed_trigger_conditions`) holds the return, against the exile's.

| value | phase structure | links / cards |
|---|---|---|
| `now` | no delayed trigger holds the return, or the exile's own one (Long River Lurker) | 154 / 142 blink; 2 / 2 with `back` `""` (Sol'Kanar the Tainted, Zuko, Conflicted) |
| `next:End` | `AtNextPhase{End}`: "at the beginning of the next end step" (Flickerwisp) | 85 / 79 |
| `yours:Upkeep`, `yours:End` | `AtNextPhaseForPlayer` with no binding: "your next upkeep" (Obzedat, Ghost Council; Kaya; Teysa of the Ghost Council), "your next end step" (Housemeld) | 6 / 6, 1 / 1 |
| `owners:End`, `owners:DeclareAttackers` | `AtNextPhaseForPlayer{binding: ParentTargetOwner}`: "that player's next end step" (The Eternal Wanderer), Noctis, Heir Apparent | 1 / 1 each |
| `event` | any other delayed condition: "When this artifact leaves the battlefield or becomes untapped" (Tawnos's Coffin) | 2 / 1 |
| `leaves` | `back` `until_leaves` (CR 610.3); for Synod Sanctum and Safe Haven the return is the card's own sacrificing ability and for Helvault its going to a graveyard: an exile or bounce of the card leaves the cards exiled | 144 / 135 |

The design counted 85 at once, 68 next end step, 7 next upkeep, 2 until an event from its
TREE read (every exile-and-return in one unit, a graveyard return among them: Rescue from the
Underworld's upkeep), not over the links; the merged link gaps made 79 more links blinks, 39
of them Saga chapters returned at once.

**`under`** (`reads.return_control`, the return's `enters_under`): `owner` 200 / 181 blink and
142 / 133 until-leaves links (phase writes none for "under its owner's control", CR 610.3c; an
until-leaves exile with no return instruction of its own, Banishing Light, is its owner's,
CR 610.3c); `you` 48 / 48 blink (Cloudshift) and 2 / 2 until-leaves (Day of the Dragons,
Synod Sanctum: "under your control"); `redistributed` 2 / 2 (`ScopedPlayer`: Thieves'
Auction, Gerrymandering); `opponent` 2 / 2 (Sol'Kanar the Tainted, Zuko, Conflicted). How
`under` and `back` agree: `under` is `opponent` exactly on the links whose return is found and
`back` is `""` (`returns_what_it_took` refuses them, G124); every other link with `returns`
has `back`. Known: phase writes no `enters_under` either for a return that states no
controller, which CR 110.2a puts under the control of the player told to put it there (the
ability's controller): 15 links on 15 cards, 11 legal (Yorion, Sky Nomad; Unyielding
Gatekeeper; the nine legal back-face Sagas returned "(front face up)", The Argent Etchings
…), read
`owner`, the same player for a permanent its controller owns (`unstated.txt`).

**`transformed`**: what comes back is not the face that left: the return's
`enter_transformed` (CR 712.14a), turned over in `card_leave_links` beside `back_face` for
the card's own back face put back with none (CR 712.14: "(front face up)"). 61 links on 52
cards, all self-exiles: 51 front faces (29 front-face Sagas, Kytheon, Hero of Akros, Elesh
Norn, Ajani, Nacatl Pariah …) and 10 back-face Sagas (The Argent Etchings, Fate Reforged,
The True Scriptures, Esper Terra …); no modal double-faced card's back face blinks itself.
A tree's own `leave_links` does not know its face, so there only `enter_transformed` is read.
Eleven read from their text (`cards2.txt`, `cards3.txt`): Kytheon, Ajani, Nacatl Pariah,
Jace, Vryn's Prodigy, Liliana, Heretical Healer, Nissa, Vastwood Seer, Chandra, Fire of
Kaladesh, Elesh Norn and Sheoldred ("exile [it], then return [it] to the battlefield
transformed under [its] owner's control"), Fable of the Mirror-Breaker ("Exile this Saga,
then return it to the battlefield transformed under your control"), The True Scriptures and
Fate Reforged ("then return it to the battlefield (front face up)").

### The views (fea7c78b, c1e96b3e), at the end of `labels.py`

- `blinks(link)`: `back == "blink"`, by an effect (`role != "cost"`), not `transformed`
  (G122 (1)), not an ultimate (none on the bulk), and `under` the owner's, or `you` where
  `whose` is `self` or `yours`: never an opponent's permanent returned under your control
  (Housemeld, Vindictive Triumph: G122 (3)), a redistribution (Thieves' Auction) or a return
  under an opponent's control (`back` `""`, G124). 185 links on 175 cards.
- `blinks_others(link)`, the maker view (`blink_flicker|you|enabler`'s successor): `blinks`,
  or `back == "until_leaves"` with `whose == "yours"` by an effect and no ultimate (boundary
  (2)); and `whose` `yours` or `either` (boundary (1), G122 (2)). 171 links on 163 cards.
- `blinks_itself(link)` (`self_blink|you|`'s): `blinks` and `whose == "self"`. 26 on 25.

Against `labels.removes`: disjoint (`removes` takes no `back` `blink`, and the maker view's
until-leaves arm is `yours`, which `removes` never takes); so no link is in a blink view and
a removal view. Against `exiles_until_it_leaves`: an until-leaves exile of `yours` is the
maker's, of `theirs` or `either` the removal key's (Oblivion Ring stays removal; aimed at
your own permanent it stays findable there, "keep own-target uses"). The two key views are
disjoint by `whose`; a card with both kinds of link holds both. A blink of an opponent's
permanent only (Mystifying Maze) is `blinks` and in neither key view. Each view has the
per-tree and per-card forms (`blink_links` / `card_blink_links`, `blink_key_view_links` /
`card_blink_key_view_links` over `BLINK_KEY_VIEWS`). They are NOT registered in `KEY_VIEWS`:
its per-card form reads `removal_links` only and `test_every_view_is_removal` holds every
view there to `removes`, so registering a blink view would break both and change no lane.
`removes` is not changed: Housemeld and Vindictive Triumph are in no view today and enter
the removal label in its own scored slice (G122 (3)).

### The census (`census.txt`)

| key against view | both | key only | view only |
|---|---|---|---|
| `blink_flicker\|you\|enabler` / `blinks_others` | 150 / 137 / 135 | 69 / 66 / 61 | 13 / 13 / 13 |
| `self_blink\|you\|` / `blinks_itself` | 24 / 22 / 19 | 25 / 25 / 25 | 1 / 1 / 1 |

All / legal anywhere / Commander-legal. Key only, maker: blinks only itself 23 / 22 / 19,
(c) boundary (1) (Aetherling, Argent Sphinx, Flickering Spirit); returns as another face 22,
(c) G122 (1) (Kytheon, Ajani, Elesh Norn), and 2 more with no link (Jecht, Reluctant
Guardian; Conqueror's Galleon); blinks only itself with no link or return read 3 / 3 / 2,
(c) (Cosima, God of the Voyage; Lae'zel, Githyanki Warrior; Meandering Towershell); no
permanent leaves the battlefield 6 / 5 / 5, (a) CR 603.6c (Death or Glory, Dubious
Challenge, Esper Origins); held link gaps 4, (b) (Kaya, Ghost Assassin's creature arm,
Frenetic Sliver, Cosmic Intervention, Gossip's Talent); The Best of Both Worlds, (b) then
(c) G127 (3); under your control 2 / 2 / 1, (c) G122 (3); under an opponent's 2, (c) G124; an
opponent's only 1, (c) G122 (2); redistributed 2 / 1 / 1, (c) G127 (2); a sacrificed creature
returned from the graveyard (Rescue from the Underworld), (c) G127 (1). View only, maker: the 13
own until-leaves exiles, (c) boundary (2) (Glorious Protector, Idris, Safe Haven, Helvault,
Wormfang Newt …; today they hold `permanent_etb|you|put`, `self_etb_payload`, `ltb_matters`
and no blink key: `own-until-leaves.txt`). Key only, self-blink: the 22 other-face returns
(c), Sol'Kanar and Zuko (c), Rescue from the Underworld (a: an instant). View only: Estrid's
Invocation (a: its granted upkeep trigger, which the lane misses). In neither: Cosima,
Lae'zel, Meandering Towershell (links gaps).

Against the design (b0eb92c6, 162 / 56 / 0 against "has a blink link"; `self_blink` 27 / 21
/ 6): the merged gaps made Deadeye Navigator and Far Traveler both; G122 (3) and the view's
`under` moved Housemeld, Vindictive Triumph, Thieves' Auction and Gerrymandering from both to
key only; Chandra, Fire of Kaladesh joined the other-face returns (its `misparsed_shapes`
row); Sol'Kanar, Zuko and Rescue from the Underworld left `self_blink`'s both; Cosima,
Lae'zel, Cosmic Intervention and Frenetic Sliver left its view-only side (no link), Deadeye
Navigator to the maker view (the holder's blink, `yours`).

### What the key slices will change

The maker key's slice: 69 cards leave it and 13 enter; four bridge-ledger rows keep it on
Kaya, Ghost Assassin, Frenetic Sliver, Cosmic Intervention and Gossip's Talent until their
links exist (none for The Best of Both Worlds: G127 (3)). The self-blink key's slice:
25 leave, Estrid's Invocation enters, no ledger row. The per-tree form does not see a back
face, so a lane emitting per tree must read the card's form for a transforming card. Readers
re-checked against today's code: the design's section 3 holds, line numbers aside, with these
changes: `exile_until_leaves` is now emitted by `labels.exiles_until_it_leaves`, which no
longer holds own-permanent exiles (two kept by ledger rows), and four other removal lanes
emit through `KEY_VIEWS`; the CR 603.6e comment is CR 400.7; `theme_presets`'
`_blink_maker_from_signals` (HIGH only) reads the keys beside `_blink_maker_concept`.

### The proof

The first full dump (f24de531, `verdict-f24de531.txt`) found the mana number at 0 on 64 cards:
the maker view's side set was first named `_CAN_BE_YOURS`, the name the mana label
`makes_mana` already bound to `{yours, each, either}`, and the second binding replaced the
first, so every mana link a card makes for each player left the label (Gauntlet of Power,
City Hall, Avatar of Growth). c1e96b3e renames it `_BLINK_CAN_TAKE_YOURS`. With the rename
undone, four tests fail (`test_links_mana.py::test_mana_each_player_adds_is_everyones`,
`::test_a_search_each_player_makes_is_everyones`,
`test_links_mana_who_receives.py::test_the_first_players_land_is_each_players_on_their_own_upkeep`,
`test_links_mana_impact.py::test_a_limit_the_number_cannot_price_counts_once[Oath of
Lieges]`): they were not run before that dump. The full dump of
c1e96b3e (`dump-c1e96b3e/`, SRCHASH 5211ef4b…) against main dca5ed35's baseline
(`verdict-c1e96b3e.txt`): `VERDICT: nothing the tuner reads moved (no scoring run needed)`;
numbers, card basics, link values, lanes, need pages (Commander 503, Historic Brawl 342) and
the table scan (31 rows, all ok) equal; link facts differ on 9,887 cards, every one by the
three new fields alone (`fields-only.sql` → `fields-only-c1e96b3e.txt`: of 35,905 link rows
none added or removed and none differing on any other column; waits and labels equal; 396
leave rows carry `returns`: 250 blink, 144 until-leaves, 2 under an opponent).

Tests: `tests/mtg-utils/test_links_blink_label.py` (37), on real cards; six names added to
the snapshot (Housemeld, Kytheon, Mystifying Maze, Tawnos's Coffin, Thieves' Auction, Synod
Sanctum). Each fact and view condition removed in a scratch copy fails at least one test
(`mutations.txt`), save `blinks`' cost and ultimate conditions: no blink link on the bulk
is a cost or an ultimate, so nothing can fail on them (stated, as the removal views state
theirs). CI's checks (`ci-<sha>.txt`) and the standing checks (`standing-checks-<sha>.txt`)
beside them.

### The review and the merge proof

An independent review (`~/mtg/tuner-work/cause-graph/drafts/review-blink-facts.md`, on the
frozen copy at c645ce73): merge after text fixes, no code to change. Its own recounts
agree with the above: every `returns` and `under` count, the 61 transformed links on 52
cards, the views (185 `blinks` links on 175 cards, 171 on 163 in the maker view, 26 on 25
self-blinks; no link of a blink view in `removes`), and the census of view against key
card by card. It read every `owner` blink link by face, every `you` card, every card with
a rare `returns` value and fifteen transformed returns; eight mutations each fail a named
test. Its findings, all in the text or the backlog now: Koya, Death from Above's return
reads `now` where its text says the next end step (a phase misparse; a row later); the
unstated-controller count (15 links, not 6 cards); Synod Sanctum, Safe Haven and Helvault
return what they exiled only by their own sacrifice or going to a graveyard; Unyielding
Gatekeeper's return is under your control by CR 110.2a (to settle before a key reads
`under`); and a module constant bound twice on main (`reads._CHANCE_TAGS`), the kind of
bug this slice's first dump found. The three cards nobody had ruled are the coordinator's
G127 (Rescue from the Underworld a death and a reanimation; Thieves' Auction and The Best
of Both Worlds no makers).

The branch was rebased onto main 1fd7383e (the removal key's misreads) before it merged;
the commits named above are, in order, 2b84a8df, 8211086d, 2e876416, 2c29a248, db1dad5b,
70c5b8c6, 6ff7ee8a (c1e96b3e) and 23beb312 (c645ce73), then the review's text fixes
720411bf. The merge proof is a full dump of 720411bf taken from main's checkout
(`~/mtg/tuner-work/cause-graph/impact/blink-facts/dump-720411bf/`) against main's
baseline: `VERDICT: nothing the tuner reads moved (no scoring run needed)`
(`verdict-mine-720411bf.txt`); the 35,894 link rows equal main's in every column but
`returns`, `under` and `transformed`.
