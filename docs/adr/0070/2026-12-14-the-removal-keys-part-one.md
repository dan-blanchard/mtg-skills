## Amendment, 2026-12-14: the removal lanes become labels, part one: the two exile keys and the fight key

The design's step 3 (`~/mtg/tuner-work/cause-graph/drafts/design-removal-label.md`) for its
first three keys: each lane is a thin emitter over its view in `labels.KEY_VIEWS`, as the
edict lane became one (2026-12-11). No link, number, row or job read changes. Outputs:
`~/mtg/tuner-work/cause-graph/impact/removal-keys/` (the census recount on main 97d3f94c,
`recount-main-97d3f94c.txt`; a quick dump per key, `q-7b05092e/`, `q-e423ea05/`; the full
dump of the last code commit, `ec18ab3f/`, and its verdict against main's baseline
`kit/baselines/46793c98…`; the classified lanes diffs `lanes-diff-<sha>.txt` by
`lanes_diff.py` over `classes-all.json`). Card texts are `kit/card.sh`; rule texts
`rules-lookup` on the 2026-06-19 rules file.

### The decisions it builds on (quoted from the rulings digest)

- The owner's removal boundaries, 2026-12-12: "(1) UNTARGETED, COMBAT-TIED, DELAYED AND
  GRANTED KILLS ARE IN THE `removal` KEY AND SERVED in its avenue"; membership by the rules
  (his 2026-11-28 decision).
- The coordinator's G118: "a planeswalker's ultimate is in the label and OUT of the key and
  serves, by an `ultimate` fact".
- The owner's blink boundaries, 2026-12-13, (2): "an exile of your OWN creatures 'until this
  leaves the battlefield' (...) is a blink maker by the rules and joins the maker key and its
  page" (the blink family's slice, not built).

### `exile_until_leaves` (7b05092e)

`stax_and_tempo._exile_until_leaves` emits `exile_until_leaves|you|` where the tree has a
link in `labels.exiles_until_it_leaves` (CR 610.3: a zone change "until" a specified event,
undone by a second one-shot effect). The view now also takes no ultimate (G118; no such
exile on the bulk). Recount on main (all / legal anywhere / Commander): both 118 / 114 /
111, lane only 22 / 21 / 21, view only 5 / 5 / 5 (the census: 113 / 22 / 5). The lanes
diff (`lanes-diff-7b05092e.txt`), 25 cards, every one in a class:

| class | cards |
|---|---|
| out by the rules: your own permanents only (no removal; your creatures a delayed blink, the owner's (2)) | 10: Abdel Adrian, Gorion's Ward; Glorious Protector; Idris, Soul of the TARDIS; Mardu Siegebreaker; Phantom Steed; Safe Haven; Synod Sanctum; Wormfang Newt; Wormfang Turtle; Yannik, Scavenging Sentinel |
| out by the rules: a card exiled from a hand, no permanent (CR 400.1) | 6: Brain Maggot, Deep-Cavern Bat, Intellect Devourer, Kitesail Freebooter, Valki, God of Lies, The River Warlock (legal nowhere) |
| out by the rules: a card exiled from a graveyard or a library | 4: Promise of Tomorrow, Prowling Geistcatcher, The Creation of Avacyn, Underworld Sentinel |
| in by the label: a mass O-Ring exile | 5: Aligned Hedron Network, Consulate Crackdown, Pinnacle Starcage, Temporary Lockdown, Wall of Nets |
| kept by a ledger row | 2: Hixus, Prison Warden (`combat_damage_exile_until_leaves_unread`: its event, combat damage to you, is not one of `deaths._EVENTS_ON_THE_BATTLEFIELD`); Cloak and Dagger, Entwined (`hand_or_creature_exile_unread`: the exile's object is an `Or` whose creature arm is the ability's second target slot) |

The census's "(b) 6 an 'it' untyped" recounted: Prowling Geistcatcher's "Whenever you
sacrifice another creature, exile it", Promise of Tomorrow's and Underworld Sentinel's
exiles take a card already in a graveyard (no permanent), and The Creation of Avacyn's a
card from the library: out by the rules; Hixus is the one the lane rightly held. Your own
creatures exiled until the card leaves are served by no key until the blink family's maker
key is built; the hand exiles keep `hand_disruption|opponents|` (Brain Maggot, Kitesail
Freebooter, Deep-Cavern Bat, Valki), Intellect Devourer none.

One more ident moved, a reader's: Intellect Devourer gains `voltron_matters|you|carrier`.
The membership floor's commander-damage fallback (CR 903.10a) fires on a creature of power
2 or more when no high-confidence signal that opens an avenue is another plan
(`has_other_plan`); the O-Ring key was Intellect Devourer's only one.

### `exile_removal` (e423ea05)

`mana_and_wipes._exile_removal` emits `exile_removal|you|` over `labels.exiles_one`; its
structural arms and `_recovered_exile_removal` / `_PERMANENT_TYPE_WORDS`, which only it
read, are deleted. The view now takes no ultimate (G118). Recount: both 454 / 437 / 426, lane
only 8 / 7 / 7 (against the view before it took no ultimate; with the view as built: both
452, lane only 10 on every card, Gideon Blackblade and Will among them), view only 29 / 25 / 25 (the census: 437 / 7 / 23; the link gaps added
Crystallization and Grasping Giant). The lanes diff (`lanes-diff-e423ea05.txt`), 32 idents:

| class | cards |
|---|---|
| out by G118: an exile made only by an ultimate | 2: Gideon Blackblade ([−6] "Exile target nonland permanent", loyalty 4), Rowan, Scholar of Sparks // Will, Scholar of Frost ([−7], loyalty 4). Before: in the key by the ultimate alone; after: out of the key, its avenue, the crimes serve and the `removal` preset, still in the label and the removal number |
| out: legal nowhere, a link misread | 1: Sisters of Stone Death Avatar |
| in by the label: a narrow, conditional, granted or forced exile | 29 (25 legal): Agrus Kos, Spirit of Justice; Aim for the Head; Cannibalize; Chandra, Fire of Kaladesh; Constricting Sliver; Crystallization; Disorienting Choice; Divine Smite; Expel the Unworthy; Fiery Annihilation; Foreboding Steamboat; Grasping Giant; Grey Knight Paragon; Hate Mirage; Holy Justiciar; Livio, Oathsworn Sentinel; Morgul-Knife Wound; Nahiri's Warcrafting; Phoenix Down; Plasma Caster; Secret Invasion; Sothera, the Supervoid; Tetravus; Turncoat Kunoichi; Undead Slayer; and Life at Stake, Phila, Unsealed, Split into Three Parts, War of the Spark (legal nowhere) |
| kept by ledger rows | 7: `parked_target_exile_unread` (Krond the Dawn-Clad, O-Kagachi, Vengeful Kami, Stalking Leonin, Time to Reflect, Kaya, Spirits' Justice: the recovered exiles the link gaps held), `metalcraft_exile_back_reference_unread` (Dispatch), `die_row_exile_back_reference_unread` (Six-Sided Die): an exile of an earlier ability's target |

Four of the label's new members are link misreads (the backlog): Chandra, Fire of
Kaladesh's own exile-and-return, Hate Mirage's own tokens, Tetravus's own Tetravites and the
card Nahiri's Warcrafting looks at in the library are each read as an exile of another
player's permanent.

### `fight_makers` (7ddfbec6)

`graveyard_lifeloss._fight_makers` emits over `labels.fights`, the subject `blockers` kept
where the link's own unit fights only two blocking creatures (the shared
`crosswalk.fights_between_blockers`: Dissension in the Ranks, which the "Fight" avenue, the
deathtouch serve and the power pages do not read). The view now takes no ultimate (G118).
Recount: both 151 / 143 / 138, lane only 7 / 6 / 6, view only 0 (the census: 134 / 15 / 0;
the link gaps made Aggressive Biomancy, Blizzard Brawl, Joust and their kin links). The lanes
diff (`lanes-diff-ec18ab3f.txt`), 4 idents:

| class | cards |
|---|---|
| out by the rules: both fighters yours | 2: Golden Guardian ("fights another target creature you control"), Hans Eriksson ("it fights Hans Eriksson": a creature card of yours) |
| out by G118 | 1: Kiora, Master of the Depths ([−8] emblem, loyalty 4; no link reads the emblem's fight today: she leaves the key because the links have none, and G118 is why no ledger row keeps her) |
| out: legal nowhere | 1: Tunnel of Love |
| kept by ledger rows | 3: `third_resolution_fight_parked` (Gimli, Mournful Avenger), `copy_token_fight_instead_unread` (Mythos of Illuna), `fight_aftermath_face_missing` (Prepare // Fight, CR 702.127a) |

### The readers, by kind, on the cards that moved

- SERVE: the "O-Ring removal", "Exile removal" and "Fight" (power 4 or more) avenues follow
  their key exactly; the crimes serve (`exile_removal|you|`) newly serves 20 of the 25 legal
  exiles (five already held `removal|you|`: Chandra, Fire of Kaladesh, Fiery Annihilation,
  Grey Knight Paragon, Nahiri's Warcrafting, Plasma Caster) and loses Gideon Blackblade and
  Will; four of the 20 are untargeted (Foreboding Steamboat, Grasping Giant, Sothera, the
  Supervoid, Tetravus: no crime, CR 700.13, until the serve reads `targeted`); two more have an
  untargeted exile link, Crystallization and Morgul-Knife Wound: both are Aura spells, which
  target as they are cast (CR 303.4a: "An Aura spell requires a target"), so casting one on
  an opponent's creature is a crime (CR 700.13) and they belong on the page: a crimes serve
  on `DeathLink.targeted` alone would wrongly drop them; the deathtouch serve, "Power-
  as-damage payoffs" and "Cash in its size" (`fight_makers|you|`) lose Golden Guardian, Hans
  Eriksson and Kiora.
- COUNT and GATE: the `removal` preset (the 60-card interaction role, `ROLE_SEARCH`,
  `cube_balance`, `cube_diff`, archetype-audit, card-search): 24 cards enter, 20 of them legal
  (Life at Stake, Phila, Unsealed, Split into Three Parts and War of the Spark are legal
  nowhere; the exile label's), 5 legal leave (Gideon Blackblade, Will, Golden Guardian, Hans Eriksson,
  Kiora; none holds the preset's concept arm). `metrics._SPINE_AVENUE_KEYS` reads the keys
  as they are. The membership floor's `has_other_plan`: Intellect Devourer above.
- The measured-board rows, the removal number and the job read read the links, unchanged.

### Proof

The full dump of ec18ab3f against main's baseline (`verdict-ec18ab3f-vs-main.txt`):
numbers none on every card and board, link facts 0 cards, the table scan 31 rows ok, need
pages 503 / 342 with none changed in order or value on either board; lanes on 69 cards, 61
by ident (every one in the tables above, none unclassified) and 8 by signal text alone (the
five ledger-kept exiles and Gimli, whose rows quote nothing, and Temur War Shaman and
Tolsimir, Friend to Wolves, whose old signal quoted a recovered clause). Scoring decks holding a mover: 4 of 55
(SliverSwarm_CMM: Constricting Sliver; TimeyWimey_WHO: Idris, Soul of the TARDIS;
RevenantRecon_MKC: Foreboding Steamboat; PartyTime_CLB: Glorious Protector). The quick
dumps between keys: 5 min 40 s and 5 min 25 s, 25 and 57 dirty cards, the clean-card
sample 0 of 300 per format differing. Tests: `test_links_removal_keys.py` (per key one in by
the label, one out by the rules, the ledger-kept cards, the lane against its view on every
snapshot card); the ledger test copies a tree without the reads' memos
(`tree_store._dumps`), since a gap that reads the links leaves values `deepcopy` cannot copy.

### What is left

The backlog's "What the removal keys' part one left": the twelve ledger-kept cards, the
four link misreads now served, the own-creature O-Ring exiles awaiting the blink maker key.
Next keys: the land subjects, `bounce_tempo`, `removal`, the preset's `toughness_debuff`.

### The rebase, the review and the owner's sequencing (2026-12-14)

The slice was rebased onto main fc83b18a (the blink link gaps): three conflicts, the body of
`_exile_removal` (the slice's thin emitter taken; main had only re-cited a comment there), a
comment in `lanes/_shared.py`, and the backlog. The lanes moved on the same 69 cards after
the rebase, card for card (the independent review,
`~/mtg/tuner-work/cause-graph/drafts/review-removal-keys-1.md`: merge after text fixes; every
mover's class and every ledger row confirmed).

Eight cards sit on pages where they do not belong until the next slices (the owner, by
picker, 2026-12-14: "Merge now, fix next"): four phase misparses now served as exile removal
(Chandra, Fire of Kaladesh: her own exile to transform, typed as an exile of the damage's
target with the return swallowed; Hate Mirage: "Exile them" is the token copies it made,
typed as the chosen creatures; Tetravus: "tokens created with this creature" typed as any
token; Nahiri's Warcrafting: the card exiled from the library typed as the damaged
permanent), each a `misparsed_shapes` row in the very next slice (main's removal number
already misreads the first three); and four untargeted exiles on the crimes page (Foreboding
Steamboat, Grasping Giant, Sothera, the Supervoid, Tetravus), until the crimes serve reads
`targeted` in the `removal` key's slice.

On the rebased code CI's checks pass (`ci-b188c2a5.txt`: 15,287 passed, every skill suite
passed); the quick comparison and then the merge-gate dump against that main's baseline
read alike: lanes on 69 cards, no number, link fact or need page (the quick mode's first
use on a slice: 5 minutes 47 seconds against about 16, its clean-card sample equal).
Scoring run N165 (quick, against N164 = main): no precon's swaps change.

