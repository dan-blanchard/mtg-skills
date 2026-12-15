## Amendment, 2026-12-14: a sweep of a creature type the card itself makes is a cleanup, not a board wipe

The board-wipe row, its `sweep-label` search and the board-wipe key views
(`labels.sweeps_away`, `kills_en_masse`, `bounces_en_masse`, `shrinks_en_masse`, which the
`mass_removal` and `mass_bounce` keys emit on) read `labels.sweeps_for_the_row`. Until
this slice a sweep of one creature type was a board wipe whatever made that type. This
slice gives a sweep of a creature type the card's own text makes a link fact,
`DeathLink.own_kind`, which the row's view refuses; the label (`labels.sweeps`) keeps the
links, and the removal label and the removal numbers do not read the fact. Outputs:
`~/mtg/tuner-work/cause-graph/impact/self-type-cleanups/`. Card texts are from `uv run
proof-kit card` (`cards-carriers.txt` for the cards beyond the owner's five), rule texts
from `rules-lookup` on the 2026-06-19 rules file.

### The rules

- 111.1 (in part): "Some effects put tokens onto the battlefield."
- 111.2: "The player who creates a token is its owner. The token enters the battlefield
  under that player's control." (Pure Reflection's and The War Games's tokens are created
  by another player too: the fact reads what the card's text makes, whoever creates it.)
- 205.1b (in part): "Some effects change an object's card type, supertype, or subtype but
  specify that the object retains a prior card type, supertype, or subtype … This rule
  applies to effects that use phrases such as 'in addition to its other types'" (Chainer,
  Dementia Master's "a Nightmare in addition to its other creature types").
- 205.3m (in part): "Creatures and kindreds share their lists of subtypes; these subtypes
  are called creature types."

No rule calls a sweep of one's own tokens anything but a sweep: the cleanup is the
owner's decision, not a rule's.

### The ruling

The owner's "THREE DECISIONS OF THE OWNER'S" (1), 2026-12-14, by picker: "A SWEEP OF A
CREATURE TYPE THE CARD ITSELF MAKES IS A CLEANUP, NOT A BOARD WIPE (Sengir Autocrat's Serf
tokens, Hazezon Tamar's Sand Warriors, Chainer, Dementia Master's Nightmares, Pure
Reflection's Reflections, Drudge Spell's Skeleton tokens)." His words: "Cleanup, not a
board wipe (Recommended)". It REPLACES the coordinator's G153 on Drudge Spell (which kept
"destroy all Skeleton tokens" a one-type sweep by its ruling "This destroys all Skeleton
tokens from all sources") and settles the open offer of G158. It narrows his boundary (4)
of 2026-12-13 ("own-token cleanups out; one-type sweeps in"): a one-type sweep of a type
the card does not make stays a board wipe (Tivadar's Crusade, Goblin Pyromancer, Angel
of Glory's Rise). The stated cost is accepted: by their text these cards take every such
permanent from every source (Chainer's "exile all Nightmares" can in rare games hit an
opponent's real Nightmare).

### The fact (commit ab4d1781)

`DeathLink.own_kind`: the link sweeps (reach `all`) creatures (`creature`), its filter
names one or more creature types (`narrowed` tokens `Subtype:<type>`, a list any one of
which will do, `Subtype:A|B`, split into each), and every one of them is a creature type
the card's own text makes (`reads.made_creature_types`). Set per tree, after every
builder, by `deaths._of_its_own_kind` at the end of `death_links`, so the leave and death
links, every share and the per-tree lane views all carry it.

`reads.made_creature_types(tree)` (memoised per tree) extends the shared reads, cloning
none: the creature types among a `Token`'s `types` where `Creature` is one (whoever
creates it: CR 111.2), the kinds `reads.made_token_subtypes` already reads beside a
`Token`'s own (a token copy's added type, amass's Army, a type chosen from a printed
list), and the types the card hands an object, a new field `granted` of the shared
`reads.subtype_refs` (`SubtypeRefs.granted`: the `AddSubtype` its walk already collected
into `any_side`). Each filtered to the creature types (CR 205.3m). No card name, no text
read, no number.

### The reader (commit 1e66bc44)

`labels.sweeps_for_the_row` refuses `own_kind`, as it refuses `one_combat` and a rider;
`labels.sweeps` and `labels.removes` keep the links, so the removal label, the removal
row, the removal numbers and the board-wipe job read are untouched.

### The census

Script `census.py` (mode `carriers`, the whole bulk, 35,447 cards; `carriers-new.json`):
38 cards hold a reach-all sweep narrowed by a subtype; 11 carry `own_kind` (no errors).

The carriers, each read from its text:

- The owner's four reached: Sengir Autocrat (exile all Serf tokens / its three Serf
  tokens), Chainer, Dementia Master (exile all Nightmares / "is a Nightmare in addition"),
  Pure Reflection (destroy all Reflections / "that player creates an X/X white Reflection
  creature token"), Drudge Spell (destroy all Skeleton tokens / its Skeleton token).
- Seven more: Abyssal Harvester ("exile all other Nightmare tokens you control" / a token
  copy "except it's a Nightmare"); Day of the Dragons ("sacrifice all Dragons you control"
  / its 5/5 Dragon tokens); Shaun, Father of Synths ("exile all Synth tokens you control"
  / token copies that are Synths); The Apprentice's Folly ("Sacrifice all Reflections you
  control" / token copies that are Reflections); Genesis of the Daleks (IV's villainous
  choice "Destroy all Dalek creatures …" / its Dalek tokens; the other choice, "destroy
  all non-Dalek creatures", carries nothing); The War Games ("exile all Warriors" / "Each
  player creates three tapped 1/1 white Warrior creature tokens"); Welcome to . . . //
  Jurassic Park (III "Destroy all Walls" / I: "up to one target noncreature artifact
  [each opponent] controls becomes a 0/4 Wall artifact creature").

Shown NOT to carry it (`carriers-new.json`, the 27 other subtype sweeps): Tivadar's
Crusade and Goblin Pyromancer (all Goblins), Angel of Glory's Rise (all Zombies), Crux of
Fate (Dragons), Scorch the Fields and Zombie Apocalypse (Humans), Siege Dragon (Walls),
Caught in the Crossfire, Cut the Tethers, Goblin Shrine, Vodalian War Machine, the land-
type and Equipment / Aura / Curse sweeps, and Hazezon Tamar (below). Aether Snap ("Exile
all tokens") names no subtype and carries nothing.

Mode `detail` on the 11 carriers and five controls, before and after (`detail-diff.txt`):

- Idents out (no ident in): `mass_removal|you||` from Chainer, Dementia Master, Sengir
  Autocrat and The War Games; `mass_removal|you||` and `mass_removal|you|creature` from
  Drudge Spell, Pure Reflection and Welcome to . . . // Jurassic Park. The other five
  carriers held no `mass_removal` ident (their sweeps take only your own permanents, no
  removal by the label; Genesis of the Daleks keeps its ident by the non-Dalek choice).
- Rows: none moves on any board. Of the carriers only Genesis of the Daleks sat in a row
  (removal and wipe, Commander, Brawl, limited), and it stays by its other choice.
- Removal numbers (theirs, yours, any; every board) of the 16 cards: equal.
- The board-wipe job read (`bw_jobread.py`, copied from `wipe-keys-2/`, its method
  unchanged), the whole bulk on both trees: 33,303 legal cards, 845 answered, 0 moved
  (`bw-jobread-diff.txt`).
- No precon of the 55 holds a carrier (`precons.txt`).

### The proof

Tests (`tests/mtg-utils/test_links_wipe_row.py`, real cards): the owner's four reached
carry `own_kind`, their swept type is in `made_creature_types`, no sweep of theirs is the
row's, no board counts them, the `sweep-label` search refuses them and they hold no
`mass_removal` ident; Tivadar's Crusade and Goblin Pyromancer carry nothing, their sweeps
are the row's and they keep `mass_removal`. Each was run failing with its condition
removed: the reader's `not link.own_kind` dropped (the four carriers fail), the made-type
check dropped (the two controls fail), the `granted` arm dropped (Chainer fails), the
`Token` arm dropped (Sengir Autocrat, Pure Reflection, Drudge Spell fail).

The quick comparison against the baseline of main 4836f371 (`quick-1edbcecc`,
`verdict-quick-1edbcecc.txt`): numbers on 35,447 cards, 850,728 cells, none moved; card
basics equal; lanes changed on 6 cards, exactly the census's (Chainer, Dementia Master;
Drudge Spell; Pure Reflection; Sengir Autocrat; The War Games; Welcome to . . . //
Jurassic Park); need pages equal on both boards (Commander 503 needs, Historic Brawl 342);
the clean-card samples equal; 0 loose or errored links. Its link facts differ on 9,888
cards only by the new field: with `own_kind` taken out, 0 cards differ, and 11 cards hold
it True, the census's 11 (`facts_diff.py`, `facts-diff.txt`).

### What stays known wrong

- HAZEZON TAMAR IS NOT REACHED (stopped on). Phase leaves its token clause unparsed ("create
  X 1/1 Sand Warrior creature tokens … at the beginning of your next upkeep", an
  `Unimplemented` `unparsed_quantity`; the recovery stage reads a `make_token` concept with
  no subject), so no structure says it makes a Sand Warrior. It keeps `mass_removal|you||`.
  Reaching it needs a clause-grammar read of the parked clause's token types and a
  recovery mark with its `retirement_canary` (a `misparsed_shapes` row typing the token
  would give it a body link and move the token count).
- A list of types the card makes only in part, and a type it makes only on another face's
  tree (the fact is per tree), carry nothing.

### Odd offers (both readings; settled at merge by the coordinator's G159: each as built)

- THE WAR GAMES: each player creates the Warrior tokens and IV exiles all Warriors. By
  the fact's test it is a cleanup (the card makes the type); by the board it sweeps every
  player's goaded Warriors and any other Warriors, so it can be read as a one-type sweep.
  Built: a cleanup.
- WELCOME TO . . . // JURASSIC PARK: I turns each opponent's noncreature artifact into a
  Wall, III destroys all Walls. By the fact's test a cleanup (the card grants the type); by
  its effect a delayed removal of opponents' artifacts (and of any real Walls). Built: a
  cleanup (it leaves `mass_removal`).
- GENESIS OF THE DALEKS: its villainous choice "Destroy all Dalek creatures" carries the
  fact (the card's own Daleks), the other choice does not; the card keeps its rows and
  idents. Either reading is open for the Dalek arm alone.
- ABYSSAL HARVESTER, DAY OF THE DRAGONS, SHAUN, FATHER OF SYNTHS, THE APPRENTICE'S FOLLY:
  sweeps of your own permanents only, no removal by the label; the fact moves nothing for
  them.

### The independent check, the scoring run and the merge gate (the coordinator's, 2026-12-14)

- The independent check (`~/mtg/tuner-work/cause-graph/drafts/review-self-type-cleanups.md`,
  a checklist: six cards' idents, no number): merge. All eleven carriers make or grant
  the type they sweep and sweep all of it; Tivadar's Crusade, Goblin Pyromancer, Angel
  of Glory's Rise and Aether Snap carry nothing; a sweep naming two types needs both
  made; the new `SubtypeRefs.granted` field is read by attribute only elsewhere.
- The coordinator's G159: the odd offers as built. The War Games makes the Warriors it
  later exiles, whoever controls them: a cleanup by the owner's decision. Welcome to
  . . . // Jurassic Park makes Walls of up to one artifact an opponent and later
  destroys all Walls: delayed removal of a few artifacts, no board wipe (whether it now
  holds a removal ident is the backlog's). Genesis of the Daleks keeps its rows by its
  other arm. Hazezon Tamar stays known wrong until its token clause is read.
- Scoring run N196 against N186 (the 55 precons): 0 changed pairs.
- The merge gate: the branch on main 4836f371; ONE full dump of the head 5b7b7a79 from
  main's checkout against main's baseline `8365c20e…`
  (`~/mtg/tuner-work/cause-graph/impact/self-type-cleanups/dump-5b7b7a79/`,
  `verdict-mine-5b7b7a79.txt`): lanes on 6 cards (Chainer, Dementia Master; Drudge
  Spell; Pure Reflection; Sengir Autocrat; The War Games; Welcome to . . . // Jurassic
  Park); link facts on 9,888 cards by the new field; numbers, card basics, link values
  and need pages on both boards none. CI's checks on that head pass (the whole
  mtg-utils suite 16,351 passed, deck-forge 3,023).

