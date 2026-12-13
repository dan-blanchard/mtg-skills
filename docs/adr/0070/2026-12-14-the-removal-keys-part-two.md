## Amendment, 2026-12-14: the removal lanes become labels, part two: the land-removal subjects and the bounce key

The design's step 3 (`~/mtg/tuner-work/cause-graph/drafts/design-removal-label.md`) for its
next two keys, as part one did its first three: each lane is a thin emitter over its view in
`labels.KEY_VIEWS`. No link, number, row or job read changes. Outputs:
`~/mtg/tuner-work/cause-graph/impact/removal-keys-2/` (the census recount on main 22af7594,
`recount-main-22af7594.txt` by `recount.py`; the quick dump of the first key, `q-c80bf690/`,
and its verdict; the full dump of the last code commit, `10c648b0/`, and its verdict against
main's baseline `kit/baselines/cec3182a…`; the classified lanes diffs `lanes-diff-<sha>.txt`
by part one's `lanes_diff.py` over `classes.json`; the readers before and after,
`readers.py` → `readers-diff.txt`; the ledger rows' regex census `rx-census.txt`; why each
ledger card has no link, `probe_gap.py` → `probe-gap-bounce.txt`). Card texts are
`kit/card.sh` (`cards-*.txt`); rule texts `rules-lookup` on the 2026-06-19 rules file
(`rules.txt`).

### The decisions it builds on (quoted from the rulings digest)

- The coordinator's G118: "a planeswalker's ultimate is in the label and OUT of the key and
  serves, by an `ultimate` fact"; Q6: "`bounce_tempo` keeps its mass bounces until the
  board-wipe census"; Q7: "bounce stays `bounce`".
- The coordinator's G120, Q4: "`bounce_tempo` keeps its mass bounces (Evacuation, Aetherize,
  Curfew), any reach."
- The owner's land-sacrifice ruling, 2026-12-12 (2): "the 'Land destruction' avenue and the
  `land-removal` search take only land sacrifices a player must make" (the `sacrifice`
  subject, not this slice's).
- "Keep own-target uses" (the owner, 2026-12-01): a card the link says can return either
  side's permanent stays; one the link says returns only your own is no tempo removal.

### The land-removal subjects (c80bf690)

`removal_tutors._land_destruction` emits `destroy` / `exile` / `bounce` / `tuck` over
`labels.land_removal_kinds` of the tree's leave links (`labels.land_removal_kind`: removal of
a permanent that names `Land`); the `sacrifice` subject (the edict walk, a land a player must
sacrifice) and `punish` (a land-loss payoff) stay their own reads, and the membership
floor's subject-less ident and `mass_land_denial` are untouched. Deleted, each called by this
lane alone: `_land_answer_kind`, `_LAND_ANSWER_DEST`, the parked Plains-sweep arm (its import
of `crosswalk.recovered_land_sweep`; the read stays, `mass_land_denial`'s) and the land-tap
destroy arm. The view now takes no ultimate (G118). Recount on main (all / legal anywhere /
Commander): both 222 / 216 / 215, lane only 0, view only 13 / 13 / 13 with the view as it
stood, 12 / 12 / 12 as built; one card's subjects differ (the census: 215 / 1 / 11; the link
gaps made Raiding Party's parked sweep a link). The lanes diff (`lanes-diff-c80bf690.txt`), 13
cards, every one in a class:

| class | cards |
|---|---|
| in by the label: an Aura destroying the land (or permanent) it enchants | 6: Blight, Brink of Disaster, Erosion, Kudzu, Spreading Algae, Steam Vines |
| in by the label: a destroy each land suffers unless a player pays, an opponent's forced destroy, a targeted Forest, a tapped land returned | 4: Cleansing ("For each land, destroy that land unless any player pays 1 life"), Burning of Xinye ("target opponent destroys four lands they control"), Nissa's Defeat, Storm Cauldron ("Whenever a land is tapped for mana, return it to its owner's hand": `bounce`) |
| in by a link misread (an odd offer) | 2: Paroxysm ("If that card is a land card, destroy that creature": phase types the destroy on `ParentTarget` after the reveal, and the link names the revealed land card); Lluwen, Imperfect Naturalist ("put a creature or land card from among the milled cards on top of your library": phase drops the milled cards' zone, and the link reads a tuck of a permanent; it already counts as a tuck in the `removal` view) |
| subject move by the label | 1: Decree of Annihilation gains `exile` ("Exile all artifacts, creatures, and lands from the battlefield") |
| out by G118, no move | Ajani Vengeant (loyalty 3, "[-7]: Destroy all lands target player controls": his one land link; without the ultimate test he would have entered) |

No ledger row: no card the lane held is missing from the view. No card's `mass_land_denial`
answer moves. The quick comparison of c80bf690 against main (`verdict-quick-c80bf690.txt`, 7
minutes): numbers, link facts and need pages none, lanes on exactly these 13 cards, the
clean-card sample 0 of 300 per format differing.

### `bounce_tempo` (e1769360)

`triggers_damage._bounce_tempo` emits `bounce_tempo|you|` where the tree has a link in
`labels.bounces` (removal by a return to its owner's hand), at any reach: the view as built
reads every reach, so the key keeps its mass bounces (G118 Q6, G120 Q4; the view holds 59
cards with a reach-all return, and no card with a mass bounce leaves the key: the three
whose links miss it, Consuming Tide, Planar Overlay and Raise the Palisade, keep it by ledger
rows). Deleted, each read by this lane alone: its recovered-bounce arm and
`_BOUNCE_TYPE_WORDS`, and the synthesis arm `tree_synthesis.mana_ramp_lands._arm_bounce_tempo`
(the `synth_bounce_tempo` node, its graveyard-recall screen and helpers) with its registry
entry. The view now takes no ultimate (G118): no return to a hand on the bulk is one, so no
card moves by it (Nahiri, the Harbinger's [-8] returns your own card and makes no link).
Recount: both 424 / 417 / 409, lane only 30 / 24 / 23, view only 4 / 2 / 2 (the census: 413 /
28 / 2; the link gaps made Aether Membrane's and Cowardice's returns links). The lanes diff
(`lanes-diff-10c648b0.txt`), every card in a class:

| class | cards |
|---|---|
| out by the rules: a return of your own permanent only (no tempo; "keep own-target uses" reads the link, and the link says yours) | 17: the seven Aloras (Alora, Merry Thief; Alora, Rogue Companion; five legal nowhere): "up to one target attacking creature", which only you control when you attack (CR 508.1a); Scrappy Bruiser (the same); Getaway Car ("target creature that crewed it", CR 702.122a); Rambling Possum ("creatures that saddled it"); Barbarian Guides ("Target creature you control"); Obelisk of Undoing ("target permanent you both own and control"); The Eagles Are Coming! ("target creature you own", which the links read as yours: `deaths._owned_by_you`); Zara, Renegade Recruiter, Anzrag's Rampage and Nahiri, the Harbinger's [-8] (a creature (Nahiri: an artifact or creature) put onto the battlefield under your control); Slogurk, the Overslime (itself) |
| out by the rules: a card returned from exile or a graveyard, no permanent (CR 110.1) | 2: Psychic Theft, Together Forever |
| out: legal nowhere, a sticker | 1: Sticky Kavu Daredevil |
| in by the label | 4: Get Out ("Return one or two target creatures and/or enchantments you own to your hand": an `Or` of two owned filters, which `_owned_by_you` does not look through, so the link reads either side), Hibernation Sliver (every Sliver, another player's too, has "Pay 2 life: Return this permanent to its owner's hand"), Five-Finger Discount, The Grand Tour (legal nowhere) |
| kept by a ledger row | 10, five rows: `tracked_set_bounce_unread` (Barrin's Spite, Run Away Together, Planar Overlay, Summon: Valefor: a `Bounce` of the `TrackedSet` a choice made, which `deaths._names_a_permanent` takes for no permanent); `trigger_object_bounce_unread` (Contempt, "When enchanted creature attacks, return it"; Dissipation Field, "Whenever a permanent deals damage to you, return it": events outside `deaths._EVENTS_ON_THE_BATTLEFIELD`, as Hixus's); `per_opponent_target_bounce_dropped` (Decoy Gambit: phase writes the per-opponent return on a `ParentTarget` with no choice before it, a listed misparse); `negated_type_bounce_unread` (Raise the Palisade: an `And` with a `Not` arm, which `_names_a_permanent` reads as no permanent); `parked_bounce_unread` (Consuming Tide, Psychic Pickpocket: a recovered return to a hand, for which `deaths.RECOVERED_ROUTES` has no route) |

Your own creatures returned are served by no bounce key now: none of the 17 holds
`permanent_recast|you|replay` (the "Self-bounce recast engines" extra) or a blink key. Each
row's regex hits only its pins on the bulk (`rx-census.txt`), and each is pinned by the key
(`test_a_return_to_hand_of_another_players_permanent_is_bounce_tempo`,
`test_bounce_tempo_rows_fire_on_their_pins`, and the ledger's
`test_bridge_still_needed_and_serving`).

### The simplify pass (10c648b0)

One body for the removal-key rows' gaps (`bridge_ledger._no_view_link`); the land lane reads
its subjects off the leave links in one pass; docstrings that named the deleted arms now say
what reads them. No behaviour change.

### The readers, by kind, on the cards that moved (`readers-diff.txt`)

- SERVE: the "Land destruction" avenue (`land_destruction|you|*`) takes the 12 land cards
  above (Decree of Annihilation was on it); its "Punish land loss" extra reads `punish`,
  unmoved. The "Bounce / tempo" avenue follows its key exactly (-20 / +4 cards, -14 / +2
  legal anywhere). The crimes serve reads neither key (`removal|you|`, `exile_removal|you|`,
  `edict_makers|opponents|target`, `crimes_matter|you|`): no card is newly on or off it.
- COUNT and GATE: the `land-removal` preset gains the same 12 (none held it by the walk);
  the `bounce` preset loses the 20 out-cards (14 legal anywhere) and gains the four in;
  the `removal` preset (and with it the 60-card interaction role, `roles.is_interaction`
  with no board, `ROLE_SEARCH`, `cube_balance`, `cube_diff`, archetype-audit,
  card-search) loses 17 (12 legal anywhere: the Aloras legal somewhere, Barbarian Guides,
  Getaway Car, Obelisk of Undoing, Psychic Theft, Rambling Possum, Scrappy Bruiser, Slogurk,
  The Eagles Are Coming!, Together Forever, Zara) and gains Hibernation Sliver (and the
  two legal nowhere); Anzrag's Rampage, Nahiri and Get Out keep it by other keys, and
  Alora, Cheerful Thief (legal nowhere) by its concept arm. The
  measured-board rows, the removal number and the job read read the links, unchanged.
  `signal_keys`' DOER roles read the land subjects: Lluwen, Imperfect Naturalist, the one
  commander-eligible mover, now carries a DOER `land_destruction` subject.
- `metrics._SPINE_AVENUE_KEYS` holds neither key.

ODD OFFERS for the owner (decided after the review: the last section): Paroxysm and Lluwen on the "Land destruction" avenue
and in `land-removal` by link misreads; Hibernation Sliver as a 60-card interaction card and
on the "Bounce / tempo" page, though only a Sliver's controller can activate its granted
return (CR 602.2: "Only an object's controller ... can activate its activated ability"), so
it removes nothing of an opponent's unless they choose; Get Out on the bounce page, its "you
own" read as either side where The Eagles Are Coming!'s is read as yours.

### Proof

The full dump of 10c648b0 against main's baseline (`verdict-10c648b0-vs-main.txt`): numbers
none on every card and board, the need-read numbers and link values none, link facts 0
cards, the table scan 31 rows ok, need pages 503 / 342 with none changed in order or value
on either board (so no top 10 or top 25 moves); lanes on 39 cards, 37 by ident (every one
in the tables above, none unclassified: `lanes-diff-10c648b0.txt`) and 2 by signal text
alone (Consuming Tide and Psychic Pickpocket, whose old signal quoted the recovered clause;
the ledger row quotes nothing). VERDICT: TUNER-READ VALUES MOVED (scoring run needed): lanes
on 39 cards. Scoring decks holding a mover: 4 of 55 (PlaneswalkerParty_CMM: Nahiri, the
Harbinger, out of `bounce_tempo`; SliverSwarm_CMM: Hibernation Sliver, in; AhoyMateys_LCC:
Zara, Renegade Recruiter, out; CallForBackup_MOC: Together Forever, out); FaeDominion_WOC's
Run Away Together and AvengersAssemble_MSC's Raise the Palisade keep the key by their rows.
No land mover is in a scoring deck. Tests: `test_links_removal_keys.py` (per key in by the
label, out by the rules or G118, the ledger-kept cards, the lane against its view on every
snapshot card); the ledger's kind test lists `per_opponent_target_bounce_dropped` among the
misparses (a wrong typed node, no residue).

### The review, the scoring run and the owner's decisions

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-removal-keys-2.md`:
merge after text fixes) recounted the 39 movers from the dump, read every mover's text,
found each key equal to its view plus the ten ledger cards on the whole bulk and every
reach-all bounce still in `bounce_tempo`, and had five mutations fail named tests. Its
text fixes are in (Nahiri's [-8]; the backlog's "you own" and ledger bullets; the two
test comments, which pin Hibernation Sliver and Get Out as built and not as a ruling).
Erosion and Cleansing enter on a destroy a player may pay to stop (links not `certain`),
as main's lane already served Dwarven Driller and Lava Blister: kept, unruled (the
backlog). Scoring run N168 (quick, against N167): no swap changed in any of the 55
precons.

The owner's decisions on the odd offers (2026-12-14, by picker; word for word in the
rulings digest): "Merge now, fix next": Paroxysm and Lluwen, Imperfect Naturalist are
fixed at their cause in the next slice (Lluwen's fix scored: the same misread already
puts it in the removal row on main). Hibernation Sliver: "Out": a return only the
permanent's own controller can choose (CR 602.2) is no removal. "You own": "Yours,
everywhere": Get Out leaves `bounce_tempo`, and no "you own" card enters a removal key.
The cards that can only return your own permanents: "Yes, in a later slice": the
"Self-bounce recast engines" page reads an own-return fact off the links. Until those
slices, Hibernation Sliver and Get Out are KNOWN WRONG in `bounce_tempo` and the `bounce`
preset (Hibernation Sliver in the `removal` preset too), and Paroxysm and Lluwen on the
"Land destruction" page.

### What is left

The backlog's "What the removal keys' part two left".
