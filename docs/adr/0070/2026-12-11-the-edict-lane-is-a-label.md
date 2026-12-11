## Amendment, 2026-12-11: the edict lane is a label

The second dies lane becomes a view over the leave links, as the sacrifice-outlet lane did
(the amendment of 2026-11-29): `edict_makers` is now emitted by the label `labels.edicts`
over one new link fact, `DeathLink.giver`. The design and its whole-bulk census are
`~/mtg/tuner-work/cause-graph/drafts/design-edict-label.md` and `impact/edict-label/`; this
slice's outputs are in `~/mtg/tuner-work/cause-graph/impact/edict-label-build/` (the census
re-run on main 095f080c, `recensus.txt`; the probes in `probe/`; one kit dump per code
commit and its verdict against main's baseline `kit/baselines/b0135e98…`). Card texts are
the repository's own lookups (`kit/card.sh`); rule texts are `rules-lookup` on the
2026-06-19 rules file. The branch was rebased onto main d3beb80d before its review: the
commit ids below are the rebased ones, and the dump folders and file names keep the
pre-rebase ids (`b350bd80` is 409aee9b, `95573cba` is 924ce352, `718ebb8d` is 19241462,
`a8b01aff` is 21c4c305, `cf9a7d67` is 3ec22cbf).

### The owner's decisions (quoted from the rulings digest, "THE EDICT LANE'S BOUNDARIES", 2026-12-11)

- "(1) PUNISHERS AND OFFERS ARE IN. A sacrifice the opponent MAY make or may decline is an
  edict by the strict rules reading (Braids, Arisen Nightmare; Rakdos, Patron of Chaos;
  Brain Gorgers; ten cards), as the same shape worded "unless they pay" / "any opponent
  may" already is (Spelltithe Enforcer, Desecration Demon; CR 118.12a). (...) The verdict
  of batch 16e (2026-11-02, "a punisher is no edict") is RETIRED".
- "(2) THE LANE'S KEY IS A FORCED SACRIFICE ONLY. A forced exile, bounce or tuck
  (Strategic Betrayal, Sunken Hope, Curfew; 19 cards) stays in the wider "gives up a
  permanent" view and keeps counting as removal in the numbers, but is not served as an
  edict".
- G113 (the coordinator's): "piles the controller picks are in (Make an Example, as
  Liliana of the Veil already is)".

"Edict" is no rules term (`rules-lookup --term edict` has no entry). What the key's cards
share, by the rules the tool returned: CR 701.21a, "A player can't sacrifice something that
isn't a permanent, or something that's a permanent they don't control"; CR 608.2d, the
choices an effect offers are announced "while applying the effect"; CR 115.10, objects a
spell doesn't target "aren't chosen until the spell or ability resolves"; CR 101.4's
example, "Each player sacrifices a creature." (each player chooses one they control).

### The fact: `DeathLink.giver` (409aee9b)

Who has to give the permanent up where that player picks it or the text names it only by
what it is: `opponents`, `each`, `target`, `chosen`; `""` where the permanent is the
controller's own or someone else names it (a target, an "it", the card itself, what a
"choose …, then sacrifice the rest" leaves). One shared read, `reads.edict_giver`, beside
`sacrifice_actor`: a sacrifice of a filter by its rules actor (a targeted player `target`;
a vote, a friend-or-foe label or the controller of a permanent the ability targeted
`chosen`; every player `each`, the opponents where the permanent is theirs alone; an
opponent `opponents`); "one of them" among the spell's targets (Incriminate, `chosen`);
each object a loop names as "it" (Killing Wave, `each`); a pile you chose of those an
opponent split of their own permanents (Make an Example, `opponents`: its ruling, "'Their
chosen pile' means the pile of their permanents that you chose"; G113); a mass sacrifice
phase left unparsed (Gluttonous Hellkite); a move of one permanent its controller picks as
it resolves (Curfew `each`, Strategic Betrayal `target`); an "it" each scoped player chose
among their own (Foreboding Steamboat). A granted trigger's own controller is its
holder's (CR 109.5, 603.3a): the creature an Aura enchants is a permanent the Aura's
controller targeted (CR 303.4a: "An Aura spell requires a target, which is defined by its
enchant ability"), so Inevitable End's giver is `chosen` (the census's probe read gave
`each`; `chosen` keeps today's `opponents` key). The move reads `deaths` held privately
and the lane's `_edict_targets_its_player` moved into `reads`, with a guard for no unit.

Proof (`verdict-b350bd80-vs-main.txt`, `facts-b350bd80-but-giver.txt`): numbers none,
lanes 0, the table scan 38 rows ok; the link facts differ on `giver` alone (0 cards differ
with it dropped). On the whole bulk the build's givers equal the census's probe read
(`probe/cmp_givers.py`) but on four cards: Inevitable End (`chosen` for `each`, above),
Killing Wave (`each`, the design's L5 close), Make an Example (`opponents`, G113) and
Perilous Predicament's second link (the "also a creature" copy the census never probed,
`opponents` as its first). Leave links with a giver: 381 sacrifices, 22 moves; every one
that goes to a graveyard is a sacrifice.

### The views (7551461b)

`labels.gives_up(link)`: a giver, by an effect not a cost, not straight back (no blink).
`labels.edicts(link)`: `gives_up` and to the graveyard, a sacrifice. Per tree and per card
(`given_up_links`, `card_given_up_links`, `edict_links`, `card_edict_links`) and the key's
scopes, `edict_idents`: `each` where the giver is `each`; `opponents` for `opponents`,
`target` and `chosen`; subject `target` where the giver is `target` (CR 700.13: a crime is
committed by a spell or ability that "targets at least one opponent"). Membership is the
strict reading: `certain` (another player's "may", an "unless") is not read.

### The lane as a thin emitter (924ce352)

`graveyard_lifeloss._edict_makers` emits `edict_idents(edict_links(tree))`. Deleted, each
called by the lane alone: `_targeted_set_edict`, `_TARGETED_SET_OTHER_CONTROLLERS`,
`_granted_edict_scope`. `sacrifice_actor_scope` stays (the edict walk,
`triggers_damage`, `tree_synthesis.combat`, `job_quality.board_wipe`).

The census re-run on main 095f080c (`recensus.txt`) against the design's (f74ccb37): the four
link fixes made Incriminate a "both" card (its link now another player's, `chosen`, the
lane's `opponents`), Demon of Wailing Agonies' sub-keys agree (`opponents`: its granted
trigger read with its own unit), Inevitable End a label card (its key above); Killing
Wave's link reaches every creature but the probe read gives it no giver, which the build
does. Lanes against main (`lanes-diff-95573cba.txt`; `verdict-95573cba-vs-main.txt`:
numbers none, the table scan ok), 25 cards, every one in the census's section 4:

| class | cards |
|---|---|
| M2, a punisher or an offer, in (decision 1) | 10: Argothian Wurm, Brain Gorgers, Pillar Tombs of Aku, Prowling Pangolin, Shivan Wumpus (`each`); Braids's Frightful Return, Braids, Arisen Nightmare, Fandaniel, Telophoroi Ascian, Innocent Traveler // Malicious Invader, Rakdos, Patron of Chaos (`opponents`) |
| sub-key `each` to `opponents` | 3: Michiko Konda, Truth Seeker; Ob Nixilis, Unshackled; Spelltithe Enforcer (the trigger watches an opponent: "that player" is that opponent) |
| sub-key `opponents` to `each` | 1: Infernal Offering ("You and that player each sacrifice a creature") |
| L3, no link, out until its ledger row (next part) | 2: Desolation, Choice of Damnations |
| legal nowhere, the lane's misread | 1: Stroopwafel Cafe (a Plane's "You may sacrifice a Food") |
| the signal's text only (ident unchanged) | 8: Gluttonous Hellkite, Goblin Assassin, Lurking Spinecrawler, Papalymo Totolymo, Pharika's Spawn, Ravenous Rotbelly, Tariff, The Pit (the lane quoted a recovered clause; the label quotes none) |

Kept with their keys: Incriminate (`opponents`), Inevitable End (`opponents`), Killing
Wave (`each`), Make an Example (`opponents`). No card outside the census. The punishers
keep `high` confidence. The key's readers follow the moved cards by
reading the key, unchanged: the aristocrats serve (`opponents|`, `each|`: the ten M2
cards in), the `edict_makers|each` avenue (Michiko Konda and Ob Nixilis leave it,
Infernal Offering joins it), the crimes serve (`opponents|target`: no card moved), the
own-death pair, the `edict` preset and the death-feed fallback.

### The edict walk: held (19241462, reverted by d80acee1)

The design moves the walk behind the six `*-edict` presets, the removal job read and
`twohg_scan` to the same giver read. Built (`deaths.instruction_giver`: the giver of the
link `leave_links` makes of the instruction, over the units the card hands out too), it
did what the design said for the presets (`walk-diff.txt`: creature-edict +11 legal,
Braids by the walk's own "shares a card type" rule and Inevitable End since the link
fixes beyond the design's nine; artifact +1, enchantment +1, land +3, planeswalker +1,
permanent +2; no preset lost a card), but the walk also feeds `_land_destruction` and
`kills_creatures_en_masse`, which the design's readers table does not name, and
`land_destruction|you|sacrifice` gained Argothian Wurm, Braids, Arisen Nightmare and
Shivan Wumpus (`lanes_diff.py 718ebb8d 95573cba`). A lane key the census did not reason
about: the walk is held at its own actor read (`sacrifice_actor_scope`) and the patch kept
(`held-walk-718ebb8d.patch`, `held-walk-promotion.patch`, the latter keeping Choice of
Damnations' untyped answer through the ledger's ident). Three of the design's seventeen
(Momentum Breaker's artifact, Nature's Wrath's and Omen of Fire's land) differ by the
walk's type read (`_perm_answer_types`), not by who gives up: the build would not add them.

### The ledger (25ec6995)

Kept: `opponent_sacrifice_actor_dropped` (Variable Solutions) and
`secret_choice_edict_parse_failure` (Malik, Grim Manipulator); their gaps hold. Added:
`tapped_land_edict_parse_failure` (Desolation, `each`: the parked "who tapped a land for
mana this turn sacrifices a land of their choice", residue-keyed; retires when phase
types it or the links read a parked land sacrifice) and
`all_but_that_many_sacrifice_misparse` (Choice of Damnations, `opponents`: a listed
misparse, the keep-N typed as one untyped permanent; retires when phase types the keep-N,
which the key leaves to `keep_n_wrath`). Each regex matches one card on the bulk
(`ledger-census.txt`). No `retirement_canary` moved. Each row is pinned by the key in
`test_lane_gaps_pass3::test_a_forced_sacrifice_is_an_edict` (fix round 1, a968363e):
removing either row in a scratch copy fails its case.

### The tests (21c4c305)

`test_links_edict_label.py` (the giver on real cards, the views, the key the label emits,
the lane against the label on every snapshot card); rewritten by decision (1): Braids's
punisher test (now an edict; no interaction role while the walk is held), Prowling
Pangolin out of the you-sac exclusions, Infernal Offering `each`. Snapshot: Choice of
Damnations and Spelltithe Enforcer. `_REAL_CASES` unchanged (Plaguecrafter). The commit also
fixes the Desolation row's regex, which named "each player" where the residue phase keeps
drops it (the ledger test caught it).

### The graveyard-fill need: built, reviewed, taken out (cf6de799, 3ec22cbf; reverted by a4b355d9, 9bc431bf)

The slice before measured the misread (its item 5): `need_builders._graveyard_fill_need`
keys every `edict_makers` card for "a creature card reaching your graveyard", though an
edict only other players make puts their creature into their own graveyard (CR 701.21a:
its controller moves it "to its owner's graveyard"). Built here as a read of
`edict_makers|each|` (the giver `each`) beside `sacrifice_outlets`, it took the need's
pages (`topn-fill.txt`, `topn-fill-brawl.txt`) on Commander from 2,262 cards to 2,095
against main (172 out, 5 in; 2,270 against the label alone, a8b01aff; 13 needs of 104
commanders) and on Historic Brawl from 1,186 to 1,096 (90 out). Its review
(`drafts/review-edict-label-build.md`, finding 1) found that the read also drops 39
Commander-legal edicts the controller may aim at themself ("Target player sacrifices a
creature of their choice": Diabolic Edict, Chainer's Edict, Devour Flesh), against the
owner's "keep own-target uses" (2026-12-01), and that the need reads no type (two
land-only offers, Argothian Wurm and Shivan Wumpus, on creature-card pages). Both commits
are reverted: the need reads what main reads, and a slice of its own reads the links (a
giver `each`, or a side that can be yours, with a creature among the types): the backlog.

### The proof against main (cf9a7d67)

`verdict-cf9a7d67-vs-main.txt`: numbers none on every card and board (removal, mana, card
draw, tokens); lanes on 24 cards, every one in the table above (Choice of Damnations back
whole by its row, Desolation's signal text only); the table scan 38 rows ok; need pages
other than the fill need's: 3 Commander pages and 1 Historic Brawl page change in order
(with the label alone, a8b01aff: 16 and 11, the fill need's among them), none in its top
10 or top 25 on either board (`topn-a8b01aff.txt`, `topn-brawl-a8b01aff.txt`). CI's checks
the way CI sees the machine (`ci-cf9a7d67.txt`): ruff, format and `ty` clean; mtg-utils
14,919 passed, 952 skipped, every skill's suite passed. The standing checks
(`standing-checks-cf9a7d67.txt`, moved into the slice's folder): PASS (a/b 40 PASS, c PASS). Scoring
decks holding a card whose key changes (`decks-expected.txt`): 2 of 55 (EndlessPunishment_DSC
and WorldShaper_EOC, through Braids, Arisen Nightmare), as the design found.

### Fix round 1: the proof after the review (8649310d)

The review's findings taken (`drafts/review-edict-label-build.md`): the fill need reverted
(a4b355d9, 9bc431bf), the two ledger rows pinned (a968363e), its text fixes (8649310d) and
backlog entries (9de2adb0). The kit's dump of 8649310d against main d3beb80d's baseline
(`kit/baselines/af0bd8ea…`; `fix1-8649310d/`, `verdict-fix1-8649310d-vs-main.txt`):
numbers none on every card and board (`pool.json` byte for byte main's); lanes on the same
24 cards as the coordinator's verdict on 4ef46d6e (`lanes.json` byte for byte the
`rebased-4ef46d6e/` dump's); the table scan 38 rows ok. The need pages are the label
alone's (a8b01aff's 16 and 11): no need on one side only, and 16 Commander and 11
Historic Brawl pages change, by additions only, none in its top 10 or top 25
(`needs-fix1-8649310d-vs-main.txt`, `topn-fix1-8649310d.txt`,
`topn-brawl-fix1-8649310d.txt`). They are the pages that read the key `edict_makers`
whole: the fill need's 13 "… cards reaching your graveyard" pages on Commander (2,262 to
2,270, from rank 71) and 10 on Historic Brawl (1,186 to 1,188, from rank 501), and the
death and sacrifice pages ("creatures that dies", "creatures that sacrificed": 3 on
Commander, 1 on Historic Brawl). What enters is the offers and punishers the label let in
(decision 1): Argothian Wurm, Brain Gorgers, Fandaniel, Telophoroi Ascian, Innocent
Traveler // Malicious Invader, Pillar Tombs of Aku, Prowling Pangolin, Rakdos, Patron of
Chaos and Shivan Wumpus on Commander; Innocent Traveler // Malicious Invader and Rakdos,
Patron of Chaos on Historic Brawl. CI's checks the way CI sees the machine
(`ci-fix1-9de2adb0.txt`): ruff, format and `ty` clean; mtg-utils 14,942 passed, 952
skipped, every skill's suite passed. The standing checks (`standing-checks-9de2adb0.txt`):
PASS (a/b 40 PASS, c PASS).

### What is left

- The graveyard-fill need's opponents-only edicts: its own slice, reading the links (the
  backlog).
- The edict walk and its readers (held above): whether `land_destruction` and
  `kills_creatures_en_masse` follow the giver, and whether the walk takes the link's types.
- Desolation and Choice of Damnations wait on phase (their ledger rows).
- `gives_up` is read by nothing; the crimes serve would gain seven forced moves under it
  (the design's section 5).

### What the verification of fix round 1 left (2026-12-12)

The independent verification (`~/mtg/tuner-work/cause-graph/drafts/verify-edict-label-fix1.md`)
found the two reverts exact (the need's code and test equal main's), both ledger pins
failing exactly their card's case with the row removed, the text fixes in as worded, the
numbers byte-equal to main's and the lanes to the reviewed head's (24 cards). The need
pages gain only: on Commander 16 pages gain the same eight cards (the 13 graveyard-fill
pages and three death and sacrifice pages that read the key whole), on Historic Brawl 11
pages gain Innocent Traveler and Rakdos, Patron of Chaos; nothing leaves; no top 10 or top
25 changes. All eight are among the ten punishers and offers. Argothian Wurm and Shivan
Wumpus only offer a LAND sacrifice and can serve none of those pages (beside 20 land-only
edicts already there on main): the backlog, with the graveyard-fill need's slice. Ranks
quoted above as 71 and 501 are zero-based. Scoring run N151 on the final head changed no
pair.
