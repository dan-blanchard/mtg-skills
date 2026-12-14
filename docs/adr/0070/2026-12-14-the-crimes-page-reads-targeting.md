## Amendment, 2026-12-14: the crimes page reads targeting, by the rule

The `crimes_matter` page (the cards a commander that cares about committing crimes is
offered) read three whole removal keys (`removal|you|`, `exile_removal|you|`,
`edict_makers|opponents|target`), so it offered removal that targets nothing and missed
crimes that are no removal key. It now reads one page-only key, `crime_makers|you|`, a view
over the links. Outputs: `~/mtg/tuner-work/cause-graph/impact/crimes-serve/` (the quick
dump `quick-5f9136fb/` and its verdict; the full dump of the last code commit and its
verdict against main's baseline `c213d025…` (main 8fd34399); the census `census.py` →
`census-<sha>.json`, its classes `classes.py` → `classes-<sha>.txt`; card texts
`out-cards.txt`, `cards-examples.txt` by `proof-kit card`; the mutation runs
`mutations.txt`; the scoring decks `decks.py` → `decks-<sha>.txt`; CI and the standing
checks).

### The rules (`rules-lookup`, the 2026-06-19 rules file)

- CR 700.13: "A player commits a crime as that player casts a spell, activates an ability,
  or puts a triggered ability on the stack and that spell or ability targets at least one
  opponent; at least one permanent, spell, or ability an opponent controls; and/or at least
  one card in an opponent's graveyard."
- CR 115.1: "Some spells and abilities require their controller to choose one or more
  targets for them. The targets are object(s) and/or player(s) the spell or ability will
  affect. These targets are declared as part of the process of putting the spell or
  ability on the stack."
- CR 115.1b: "Aura spells are always targeted. … An Aura permanent doesn't target
  anything; only the spell is targeted. (An activated or triggered ability of an Aura
  permanent can also be targeted.)"
- CR 115.10a: "Just because an object or player is being affected by a spell or ability
  doesn't make that object or player a target of that spell or ability. Unless that object
  or player is identified by the word 'target' in the text of that spell or ability, or
  the rule for that keyword ability, it's not a target."
- CR 120.3c (damage that can only remove a planeswalker): "Damage dealt to a planeswalker
  causes that many loyalty counters to be removed from that planeswalker."

### The decisions it builds on (quoted from the rulings digest)

- The owner's decision (3) of 2026-12-14, "THE CRIMES PAGE: 'By the rule (Recommended)'":
  "the page reads targeting: targeted removal, Berserk's class of 8 delayed kills of a
  targeted creature INCLUDED …, targeted damage to a player or planeswalker (Lava Axe stays
  on the page though out of the key), and 'target opponent exiles or sacrifices' cards
  (Doomfall, Strategic Betrayal); untargeted kills go (Foreboding Steamboat, Grasping
  Giant): 73 legal cards out, 49 in".
- The coordinator's G119 (1): a delayed kill of a creature the spell targeted is `targeted`.
- G128 (1): a player targeted by the ability's reflexive trigger is `targets_player`.
- G132 (1): an Aura spell that removes the creature it enchants is targeted removal (CR
  115.1b), `labels.removes_its_aura_target`.
- G134 (1) and (2): Venom; Venomous Fangs; and Infinite Authority read wrongly as removing
  their own creature; seven targeted removals read untargeted.

### The view (`labels.commits_a_crime`, `labels.crime_links`)

A card commits a crime by its removal where one of its leave links is removal
(`labels.removes`: `whose` `theirs` or `either`, `role` not `cost`, `back` not `blink`), by
any route the leave walk reads, and

- (i) its permanent is a target (`targeted`), or it is the object the card's own Aura spell
  targets (`removes_its_aura_target`: a printed enchant ability and `on_host`); or
- (ii) its ability targets a player who can be an opponent (`targets_player`).

A link that can only take your own permanents fails `removes`; a target that can only be
you is never `targets_player`; neither is a crime. `ultimate` is not read: a targeted
ultimate is a crime by the rule (see "Odd offers").

### The key (`crime_makers|you|`)

`removal_tutors._crime_makers` emits `crime_makers|you|` where `crime_links(tree)` is not
empty. The name follows the doer-side `<noun>_makers` convention of the maker keys
(`edict_makers`, `fight_makers`, `dice_makers` beside `dice_matters`), with the singular
stem; `crimes_matter` stays the payoff key. It is in `signal_keys.PAGE_ONLY_KEYS` (as
`boosts_others` is), so it opens no avenue and needs no spec of its own (the key-agreement
gate leaves page-only keys out); the manifest serves it. The `crimes_matter` serve reads
`{crimes_matter|you|, crime_makers|you|}` in place of the three removal idents.

### The ledger rows

A card whose text targets what it removes, or a player who can be an opponent, and whose
links carry neither fact keeps the key by a bridge-ledger row:

- a `crime_makers` twin (`bridge_ledger._with_crime_twin`, one gap, one match, one
  retirement) on every removal-family row each of whose cards' text targets: the eleven
  `removal` rows (`_removal_rows` now makes three idents: Argentum Masticore, Brightflame,
  Combo Attack, Mega Flare, Sonar Strike, Insult // Injury, the nine counted burns …), the
  `exile_removal` rows `parked_target_exile_unread` (Krond the Dawn-Clad, O-Kagachi,
  Stalking Leonin, Time to Reflect, Kaya, Spirits' Justice), `metalcraft_…` (Dispatch) and
  `die_row_…` (Six-Sided Die), `hand_or_creature_exile_unread` (Cloak and Dagger,
  Entwined), the three `fight_makers` rows (Gimli, Mournful Avenger; Mythos of Illuna;
  Prepare // Fight), `per_opponent_target_bounce_dropped` (Decoy Gambit) and
  `all_but_that_many_sacrifice_misparse` (Choice of Damnations: "Target opponent chooses a
  number"). No twin where a row's card targets nothing (Hixus, Prison Warden; the mixed
  bounce rows with Planar Overlay, Consuming Tide, Contempt);
- three rows of their own, gap-gated on no crime link (`_no_crime_link`):
  `crime_parked_target_removal_unread` (grammar straggler: Dead Ringers, Friendly Fire,
  Impact Resonance, Arcum's Whistle, whose parked clause the recovery stage reads with no
  target fact; Lavalanche, Bonfire of the Damned, Heart of Bogardan and Do or Die, whose
  player target the link does not carry), `crime_target_back_reference_unread` (grammar
  straggler: Inquisitor's Snare, Alpha Brawl, a destroy or damage of "it" / "that creature"
  after the target) and `crime_target_opponent_dropped` (upstream: Braids's Frightful
  Return's chapter III and Rakdos, Patron of Chaos, "target opponent may sacrifice …",
  written with the wrapper's `player_scope` and no target).

### The census (legal cards, the dump's `legal`; main 8fd34399's baseline lanes against the full dump of 9122419f)

The page held 3,593 legal cards and holds 4,651: 102 out, 1,160 in (`census-9122419f.json`,
`classes-9122419f.txt`, each card in one class; texts from `proof-kit card`).

Out (each aimed by no target an opponent can hold):

- a trigger's object or a chosen permanent, 68 (Aether Flash: "Whenever a creature
  enters, this enchantment deals 2 damage to it"; Alaborn Zealot: "When this creature
  blocks a creature, destroy both creatures"; Grasping Giant: "exile that creature until
  this creature leaves the battlefield");
- an untargeted one-shot or a granted kill, 32 (Ohran Viper; Sadistic Shell Game: "each
  player chooses a creature you don't control. Destroy the chosen creatures"; The
  Tabernacle at Pendrell Vale: "All creatures have 'At the beginning of your upkeep,
  destroy this creature unless you pay {1}'");
- an each-opponent give-up, 2 (Olórin's Searing Light: "Each opponent exiles a creature
  …"; Sothera, the Supervoid: "each opponent chooses a creature they control and exiles
  it").

In:

- a targeted toughness change, 404 (Agony Warp: "Target creature gets -0/-3"; Afflict;
  About Face: "Switch target creature's power and toughness");
- a targeted bounce, 312 (Absorb Identity; Aether Adept; Academy Journeymage: "return
  target creature an opponent controls to its owner's hand");
- a targeted land removal, 138 (Avalanche Riders, Army Ants, Ark of Blight: "Destroy target
  land");
- targeted damage to a player or planeswalker, 129 (Aether Charge: "deal 4 damage to target
  opponent or planeswalker"; Aria of Flame; Blightning), the planeswalker-only burns the
  `removal` key let go;
- a targeted fight or bite, 124 (Affectionate Indrik: "fight target creature you don't
  control"; Agatha's Champion; Ace, Fearless Rebel: "fights up to one target creature
  defending player controls");
- a target player's whole board, 23 (Aggravate: "deals 1 damage to each creature target
  player controls"; Settle the Wreckage: "Exile all attacking creatures target player
  controls"; Villainous Wrath: "Target opponent loses life … Then destroy all creatures");
- the target of an Aura spell sacrificed, or a targeted sacrifice the key leaves out, 9
  (Lingering Death: "that player sacrifices that creature"; Slow Motion; Incriminate:
  "Choose two target creatures controlled by the same player. That player sacrifices one of
  them");
- by a ledger row, 12 (Bonfire of the Damned, Gimli, Mournful Avenger, Decoy Gambit, …);
- a planeswalker's ultimate only, 8 (below);
- a target player's edict, 1 (Priest of Forgotten Gods: "Any number of target players each
  lose 2 life and sacrifice a creature").

No other ident moved on any card.

### Against the owner's 73 out / 49 in

His option (iv), reconstructed from the recount's `crimes.json` on main c36f13e7 ((ii) plus
the cards with a targeted planeswalker-damage link), gives 70 out / 49 in (`vs_owner2.py`;
the three not found are cards whose links have changed since). Against his page, this
slice's page is 37 out / 1,076 in (`vs_owner.py`). Every difference:

- in, 1,013 by the views the brief widens to (toughness change 402, bounce 311, land removal
  135, fight 124, target player's board 23, Aura or targeted sacrifice 9, ultimates 8,
  edict 1), 9 by ledger twins on rows the old serve never read, and 54 already on today's
  page and kept: brought on by the removal key's slices since (Berserk's class: Berserk,
  Blood Frenzy; the Aura spells; Imperial Edict, Mercy Killing) or kept by this slice's
  rows (Dead Ringers, Friendly Fire, Impact Resonance, Inquisitor's Snare, Arcum's
  Whistle);
- out, 38 of his 70 stay on: the removal and exile ledger rows' twins (Argentum Masticore,
  Brightflame, Mega Flare, …), the "target opponent exiles" cards (Strategic Betrayal,
  Doomfall, Blot Out, Debt to the Kami, End of the Hunt, Azula, Cunning Usurper) by
  `targets_player`, the targets the misreads slice made `targeted` (Bartz and Boko,
  Signature Slam, Master of the Wild Hunt, Dead Reckoning, Midnight Arsonist, Sarkhan the
  Mad), the crimes rows (Alpha Brawl, Lavalanche, Bonfire of the Damned, Heart of
  Bogardan), The Fall of Kroog, and Comet, Stellar Pup (wrongly: below);
- out, 5 not in his 70: Suffocation (rightly: "deals 4 damage to the controller of the
  last red instant or sorcery spell", no target), and four whose damage to "target player
  or planeswalker" has no planeswalker link since the misreads slice (Flames of the Blood
  Hand, Kaboom!, Unstable Footing, Cragganwick Cremator: known wrong, below);
- his 49 in that are not on the page: Demanding Dragon, Lotleth Giant, Mind Whip, No
  Quarter and Simulacrum, each corrected by the misreads slice (no removal of an
  opponent's permanent by their text).

### What stays known wrong

- On the page wrongly, 4: Venom; Venomous Fangs; and Infinite Authority (G134 (1): `on_host`
  read off the trigger's event, so the Aura test takes "destroy the other creature"), and
  Comet, Stellar Pup ("to a creature or player", no target, read as `targets_player`).
- Off the page wrongly, 7: Flames of the Blood Hand, Kaboom!, Unstable Footing and
  Cragganwick Cremator (no planeswalker link for their "target player or planeswalker"); a
  row for each would be the crimes rows' shape (not built: found after the slice's dump);
  Barrin's Spite, Run Away Together and Psychic Pickpocket (their bounce rows mix cards
  that target nothing, so no twin).
- `targets_player` itself is still missing on Lavalanche, Do or Die, Bonfire of the Damned,
  Heart of Bogardan, Braids's Frightful Return and Rakdos, Patron of Chaos (kept by rows),
  and `targeted` on the G134 (2) seven (kept by rows; the `removal|you|target` subject
  still lacks them).

### Odd offers (both readings; settled after the review by the coordinator's G136 and G138)

- A planeswalker's ultimate, 8 legal cards on the page by an ultimate only (Gideon
  Blackblade, Karn, Living Legacy, Liliana, the Necromancer, Lord Windgrace, Rowan, Scholar
  of Sparks // Will, Scholar of Frost, Sorin the Mirthless, Sorin, Lord of Innistrad, The
  Royal Scions). ON, by the rule: decided by the coordinator's G136 (a targeted ultimate
  is a crime, CR 700.13; G118 is about counting removal, not targeting).
- A targeted sweep of another kind: Villainous Wrath targets an opponent for its life loss
  and destroys all creatures (so do Singularity Rupture, whose target players mill after
  it destroys all creatures, and Void, whose target player discards after it destroys).
  Built: on (the spell is a crime). Other reading: off (its removal is aimed by no
  target). G138: ON, as built.
- A target that sets up a later untargeted kill: Bomb Squad ("Put a fuse counter on target
  creature"), Termination Facilitator ("Put a bounty counter on target creature or
  planeswalker"). Built: off. Other reading: on, as Berserk's class. G138: a crime by the
  rule; OFF the page until a row or a link reads the target (known wrong, the backlog).
- Removal of what is attached to a target: Street Sweeper ("destroy all Auras attached to
  target land"), Strip Bare. Built: off. Other reading: on (the target can be an
  opponent's). G138: a crime by the rule; OFF until read (known wrong, the backlog).
- A targeted ability an opponent controls: Ouphe Vandals ("Counter target activated
  ability from an artifact source and destroy that artifact"). Built: off. Other reading:
  on (CR 700.13 names abilities). G138: a crime by the rule; OFF until read (known wrong,
  the backlog).
- A grant to a target of an untargeted kill: Acidic Dagger, Simic Basilisk. Built: off.
  Other reading: on. G138: OFF (the target is your own carrier creature).
- A spell that targets an opponent's creature and removes nothing of theirs: Hate Mirage.
  Built: off. Other reading: on (a crime as cast). G138: OFF this page, which is targeted
  removal; ON in the later "any targeting" slice.
- An Aura spell that targets what carries the creature it destroys: Artificer's Hex
  ("Enchant Equipment … destroy that creature"). Built: off (the Aura test reads only
  `on_host`). Other reading: on (the spell targets an Equipment an opponent can control,
  CR 115.1b). G138: a crime by the rule; OFF until read (known wrong, the backlog).

### The proof

- `quick-5f9136fb/` (the lane, before the ledger rows): lanes on 4,853 cards, no number,
  link fact or need page moving.
- The full dump `dump-9122419f/` (SRCHASH `37cc8399…`) against main's baseline
  `c213d025…`, `verdict-9122419f.txt`: NUMBERS, CARD BASICS, LINK FACTS, NEED-READ NUMBERS,
  LINK VALUES: none; LANES: 4,902 cards, the new ident only (`census.py`: no other ident
  moved); NEED PAGES: Commander 503 and Historic Brawl 342 needs, none changed (no
  commander's need reads the crimes serve). "VERDICT: TUNER-READ VALUES MOVED (scoring run
  needed): lanes on 4902 cards". The commit after it changes a ledger row's census and todo
  text only.
- The scoring decks (`decks-9122419f.txt`): no commander holds `crimes_matter`; two decks
  hold a crimes payoff in their 99 and can open the page (ho/MostWanted_OTC, Bandit's Haul;
  ho/CounterIntelligence_EOC, Patrolling Peacemaker); 40 decks hold a mover (1 to 10 cards;
  ho/BlightCurse_ECC 10).
- Tests (`tests/mtg-utils/test_links_crime_makers.py`): each fails with its arm removed
  (`mutations.txt`: without `targeted`, Murder, Swords to Plowshares, Berserk; without
  `targets_player`, Strategic Betrayal, Doomfall, Diabolic Edict; without the Aura test,
  Paroxysm; without `removes`, Golden Guardian; without the ledger rows, their seven cards.
  Lava Axe is on by both `targeted` and `targets_player`).

### The independent review, the scoring run and the merge

- The review (`~/mtg/tuner-work/cause-graph/drafts/review-crimes-serve.md`, a fresh agent
  with a mechanical helper): MERGE AFTER TEXT FIXES. Every figure above reproduced; about
  110 cards read from their text (every "in" card read targets something an opponent can
  hold; no "out" card targets save Artificer's Hex); all 42 ledger pins target; six
  mutations each fail a test. Its text fixes are applied above, and its odd offers are
  settled by the coordinator's G136 and G138.
- Its notes, in the backlog: a `crime_makers` twin row retires with its parent row; the
  rule's graveyard arm is unread (about 265 legal cards off the page: the "any targeting"
  slice); 58 of the toughness class's 404 cards are Auras, some of them pumps with a
  toughness drawback.
- Scoring run N177 against N176 (the 55 precons, `precon-score quick`): 0 changed pairs.
- The merge gate: the branch rebased onto main 297647e4 (the impact memo); ONE full dump of
  the rebased head from main's checkout against main's baseline `65d7f6c8…`
  (`dump-319b8836/`, `verdict-mine-319b8836.txt`): lanes on 4,902 cards, the new ident
  only; numbers, card basics, link facts, link values and need pages: none.
