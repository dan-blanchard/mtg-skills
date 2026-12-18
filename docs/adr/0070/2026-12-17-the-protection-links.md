## Amendment, 2026-12-17: the protection links

Slice P0 of `drafts/design-protection.md` (section 7): a new link family,
`_analysis/links/protection.py`, that says for each card what its own text protects, from
which answers, for how long and at what cost, as FACTS. No number, no lane switched,
nothing the tuner reads moved. 764 played nonland cards (8.41% of played nonland weight)
carry a protection link (758 before the fix round).

### The owner's decisions it builds

The rulings digest, "THE OWNER'S DECISIONS 37 TO 40" (2026-12-17): 37, protection reads
NOTHING until the measurement of how a creature's stay ends by cause (M-P1) lands, so
**nothing is sized: every link reads 0 with its word**; 38, the redirected removal is its
own part later, so each link says whether it stops AIMED answers and whose (`aimed_by`);
40, the unit is points of win chance with answers stopped beside, never added (the
registry's units). And "THE OWNER'S THIRTEEN DECISIONS", items 5 and 16: ward, the
"becomes the target" counters and "can't be countered" are protection, never opposing
spells stopped.

### The facts (`ProtectionLink`)

`verb` (the keyword or save), `rule`, `protects` (`self` / `chosen` / `group` /
`attached` / `spell` / `spells` / `you`), `whose` (`yours`, or `everyone` for a
symmetric grant: decision 11 keeps the parts apart later), `stops` (one entry per KIND OF
ANSWER: aimed destroy, aimed damage, aimed exile, aimed bounce, aimed -X/-X, a sweep's
destroy, damage or other, an edict, a combat death, countered, aimed at you, damage to
you, combat damage to you), `passes` (the answers that pass it though of a kind it stops:
one that can't be countered passes ward and a becomes-target counter, a destruction that
says it can't be regenerated passes a regeneration), `aimed_by` (`opponents` / `anyone` / none), `quality` (protection's or a shield's,
as phase writes it), `lasting` (`printed` / `static` / `one_shot` / `activated` /
`triggered`), `delivery` and `repeatable` (the other families' words, `life._unit_way`),
`once` (umbra armor, a resolved regeneration shield; never a static one), `conditional` and `condition` (the terms record's
open conditions, else the static's condition tag), `mana` and `tap` (an activation's,
for decision 24 later), `tax` and `tax_mana` (ward's or a becomes-target counter's
"unless", the OPPONENT's), `countering` (the countering link it cites), `parked` (its
ability holds a clause phase left unread), `ability`, `unit`, `back_face`.

### Which answers each keyword stops (every line from `rules-lookup`)

| verb | stops | rule |
|---|---|---|
| hexproof | every aimed answer an opponent controls (you: 702.11c) | 702.11b |
| shroud | every aimed answer, anyone's | 702.18a |
| ward | an opponent's aimed answer unless its tax is paid; never one that can't be countered (101.2) | 702.21a, 101.2 |
| untargetable | a "can't be the target" shield's aimed answers | 101.2 |
| counter_on_target | an aimed answer, countered as it targets; never one that can't be countered (101.2) | 701.6a, 101.2 |
| protection | aimed answers of the quality, anyone's; damage of the quality (a sweep's, combat's); blocking by a creature of the quality | 702.16b, 702.16e, 702.16f |
| indestructible | destroy and lethal damage, combat's too; not exile, bounce, sacrifice (701.21a) or -X/-X (704.5f) | 702.12b |
| umbra armor | as indestructible, once (the Aura goes instead) | 702.89a |
| regenerate | as indestructible, the next one this turn (701.19a; a static one each time, 701.19b); never a destruction that says it can't be regenerated (701.19c) | 701.19a, 701.19b, 701.19c |
| phase_out | everything this turn ("treated as though it does not exist") | 702.26b |
| prevent_damage | damage: aimed, a sweep's, combat's; to you. Combat's alone where it says combat damage; an untargeted one (a Fog) a group link, everyone's, and a you link apart | 615.1 |
| life_floor | damage to you below 1 life | 614.1a |
| return | a move to the graveyard from the battlefield (destroy, damage, -X/-X, sacrifice) | 614.1a |
| cant_be_countered | being countered ("can't" wins; the ability works on the stack) | 101.2, 113.6g |

### Built from the shared reads, extended, never cloned

- `crosswalk.protection`: the grant and save walks as sites (`protective_grant_sites`,
  `protective_save_sites`, NamedTuples `GrantSite` / `SaveSite` with the unit, the node and
  the filter) with a SELF ARM (`self_arm=True`: a grant to or a save of the card itself:
  Dragonlord Ojutai, Yahenni, Thrun's regeneration, a shield of the card alone). The old
  reads (`protective_grant_recipients`, `protective_team_grants`, `protective_saves`) are
  projections of the sites without the arm: the board-protection lane and
  `roles.protects` read exactly what they read before (pinned by
  `test_the_template_role_reads_are_unchanged_without_the_self_arm`; the quick
  comparison: no lane moved). A targeting shield's quality, whose and condition travel on
  the site, so link code never binds the clause grammar.
- `ConceptTree.card_protections`: a printed protection-from or hexproof-from keyword's
  quality (the keyword's parameter, as `card_ward_costs` keeps ward's cost).
- `countering.ward_cost` (public now): ward's tax; a printed ward's protection link cites
  its countering link, which STAYS in the countering family as a fact.

### The export's columns (`drafts/plan-stay-ends.md` section 8)

What the stay-ends measurement's export copies, by script over the played nonland pool
(`impact/protection-links-p0/fix-round/export.py`, `item5-export-table.txt`; after the fix
round). "Unconditional self" is `protects = self`, `lasting` printed or static,
`conditional` false, `back_face` false; a printed self hexproof is plain hexproof ONLY with
an empty `quality` (a hexproof FROM a quality is not: Thrun, Breaker of Silence's
"nongreen", Knight of Grace's black). `back_face` is set at the public entry
(`card_protection_links`) for every link, a printed ward's included (Brutal Cathar //
Moonrage Brute).

| column | fields read | cards | play wt |
|---|---|---|---|
| `self_hexproof` | `verb`, `protects`, `lasting`, `conditional`, `back_face`, `quality` = "" | 21 | 0.09% |
| (a self hexproof-from, left out of it) | the same, `quality` set | 11 | 0.05% |
| `self_indestructible` | `verb`, `protects`, `lasting`, `conditional`, `back_face` | 69 | 1.54% |
| `self_shroud` | the same | 1 | 0.00% |
| `protection_from` | the same, and `quality` (its values) | 30 | 0.28% |
| `ward_cost` / `ward_mana` / `ward_links` | the same, and `tax`, `tax_mana` (the smallest) | 123 | 1.07% |
| `self_protection_conditional` | `verb`, `protects`, `conditional` | 31 | 0.22% |
| null (a parked link) | `parked` | 8 | 0.03% |

### The registry and the coverage words

`Family("protection")` counts every link and reads it 0 with its kind's word
(`protection.link_word`): "lasting, its own body: unsized until M-P1 (decision 37)", "a
grant: unsized until M-P1 (decision 37)", "one shot: unsized until measured (M-P3)",
"can't be countered: unsized until M-U", "you: what aims at a player is unread",
"parked clause: its ability holds a clause phase left unread". It has no `read`: the
value readout shows the family with no figure ("no number yet"). Its units: answers
stopped, points of win chance. The census's U4 ("can't be countered: needs a small stated
number") is gone: that static is a protection link, class Z with its word. The countering
family's ward and becomes-target word is now "protection: the protection family's" (was
"protection: the body family's (M-D)"); its link facts are unchanged.

### The census (played nonland pool; `impact/protection-links-p0/fix-round/census.txt`)

The design's census reads (main's) find 758 cards, 8.41% (the design: 754, 8.41%); after
the fix round 751 build a link (745 before), and the 7 that do not each carry a named
reason (5 a keyword grant that comes with animating ANOTHER permanent: Wrenn and
Realmbreaker, Sparkshaper Visionary, Kamahl, Heart of Krosa, Darksteel Mutation, Bello,
Bard of the Brambles; 2 a parked clause: Dauntless Bodyguard, Akiri, Fearless Voyager);
none has no link and no reason (0 before and after). Kaito, Bane of Nightmares, Grand
Master of Flowers, Arlinn, the Moon's Fury, Sarkhan, the Dragonspeaker and The Last Ronin
build a link now, Gylwain, Casting Director too. 13 cards outside the census build one (the
self arm's saves and shields: Species 8472, Fiendslayer Paladin, Skithiryx). Links on a
parked unit: 8, unchanged.

| what is protected | cards (before the fix round) | play wt (before) | the design |
|---|---|---|---|
| the card itself | 348 (343) | 3.60% (3.58%) | 339, 3.61% |
| all of yours or a group | 167 (154) | 1.78% (1.73%) | 211, 2.47% |
| another permanent, chosen | 135 (148) | 1.40% (1.47%) | 118, 1.33% |
| a spell (can't be countered) | 64 (64) | 1.29% (1.29%) | 64, 1.29% |
| the bearer | 65 (63) | 1.03% (1.00%) | 59, 1.02% |
| you | 56 (39) | 0.81% (0.68%) | 39, 0.68% |

The cells that differ are definitions: the design's probe read saves without their filter
(`protective_saves` names only "permanent"), so a phase-out of a chosen permanent sat in
its group row (10 cards); 13 fogs read `chosen` by a fault fixed in this round (and Surge
of Salvation's prevention). The bearer row holds printed umbra armor (the enchanted
permanent, CR 702.89a), which the design did not, and since the fix round an Aura token's
grant (the Royal Role's ward). The you row gains a fog's damage-to-you part and "You and
permanents you control gain hexproof". The rest of the group row's gap (about 17 cards,
0.29% before the round) is not reproduced: the design's probe was not saved.

### What the fix round changed (G209)

The review (NOT YET, three code faults) and the coordinator's readings, G209 in the
rulings digest: a fog (an untargeted prevention of all damage, phase's `Any`) is `group`,
`everyone`, stopping combat damage only where it says combat damage, with a
damage-to-you part of its own (17 played cards move, the 13 fogs among them); a
turn-bound or conditional self grant that comes with animating the card is a link marked
`conditional` with its condition's words (Kaito; 9 played cards move with the Gideons and
The Last Ronin's delayed trigger); the rules table above (`passes`, a static regeneration
not `once`, 702.16f, 113.6g); an Aura token's grant and "you and permanents you control"
(6 played cards). Kira, Great Glass-Spinner was the review's third fault: the card pool
prints "Creatures you control have ...", so `whose` = yours is right and stays. Non-mana
costs and a `spells` link's scope get fields LATER, with the slice that sizes them (G209).

### Left out (each a word or a backlog line)

Perpetual protection (no read); a prevention shield of the card itself typed as a
replacement (Cho-Manno: not the self arm); a "you cast" caster property reads as
everyone's (Domri, Anarch of Bolas); the redirected removal (decision 38: a later part);
a noncreature's protected stay, you, and a fog's combat half (unsized, their words). A
blink's save (decision 9: P3's stated save) and a dies-then-return trigger (Kaya's
Ghostform, Feign Death) build no protection link. No number is built: P1 (lasting
protection of the card's own body) waits on M-P1.

### BEFORE ANYTHING READS THIS NUMBER

There is no number. Every protection link is unsized (decision 37).

Faults a reader must know, by card and field (the review's section B, the fix round, G209):

- **Surge of Salvation**, its prevention: phase's tree drops "black and/or red sources"
  and "to creatures you control" (no source filter, recipient `Any`), so the link reads a
  fog's shape: `quality` empty (should name black and/or red), `whose` everyone (should be
  yours) and a damage-to-you part the card does not have.
- **Pack Leader**: the tree drops "to Dogs you control": `whose` everyone (should be
  yours) and a combat-damage-to-you part it does not have. Moonmist's "by creatures other
  than Werewolves and Wolves" is dropped the same way (it stops every creature's combat
  damage).
- **Allosaurus Shepherd** ("Green spells you control can't be countered"), **Frenzied
  Baloth** ("Creature spells you control can't be countered"): a `spells` link's scope is
  in no field (G209: a field later, with the slice that sizes it).
- **Koma, Cosmos Serpent**: "Sacrifice another Serpent: Koma gains indestructible" reads
  `mana` 0; a non-mana cost has no field (G209: later).
- **Kogla, the Titan Ape**: "{1}{G}: Return target Human you control to its owner's hand.
  Kogla gains indestructible until end of turn" needs a Human to target; `conditional`
  is false (a required target is a condition the links do not read).

### Merged (2026-12-17)

- The owner's decisions the facts serve (37 to 40): no protection number is sized until the
  measurement of how a creature's stay ends by cause (M-P1) lands; the redirected removal is
  its own part; lasting protection on Brawl and Commander is carried with the body's
  presence; the unit is points of win chance with answers stopped beside. No number here.
- The independent review (`drafts/review-protection-p0.md`), by a reviewer who did not write
  the slice, read the rules table row by row and forty played cards from their text (32
  right at first): NOT YET for three faults (a Fog read as one chosen permanent; a wrong
  no-link reason; ward and regeneration stopping too much). A third agent fixed them on the
  coordinator's G209; the reviewer verified: MERGE, 35 of the forty right, the other five
  listed by card above; two of the reviewer's own findings (Kira, Great Glass-Spinner;
  Bello, Bard of the Brambles) were withdrawn on the cards' text.
- The merge gate on `fc888284e` (on main `3270b5642`): the whole pool compared with main's
  baseline: no number, link fact of another family, lane or need page moved on any of
  35,447 cards (no scoring run); the source stamp equal; CI's checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): no card changes class (42.5% of played nonland weight by a
  number). The words now carried, by play weight: lasting, its own body 3.34%; one shot
  2.15%; a grant 1.77%; can't be countered 1.23%; the countering family's ward and
  becomes-the-target links 1.11%; you 0.77%.
- NEXT: the `card_groups` export the stay-ends plan specifies (`drafts/plan-stay-ends.md`,
  its export section), built from these links at this commit; then that measurement.

