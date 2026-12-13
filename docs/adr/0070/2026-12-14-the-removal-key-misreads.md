## Amendment, 2026-12-14: before the removal key switches: the link misreads its recount found

The recount of the `removal` key as a view (`~/mtg/tuner-work/cause-graph/drafts/recount-removal-key.md`,
main c36f13e7) found cards whose leave links misread their text; the coordinator's G125 (1)
has them fixed at their cause before the key switches, with the misreads of `targeted` the
review of the removal labels' facts left (the backlog's (d)) and a new fact for a targeted
player (the owner's decision (3), "the crimes page: by the rule"). The key itself does not
switch here; nothing reads `targeted` or the new fact yet. Seventeen commits, one per shape and a fix of one of them:
two reads of the leave links (`deaths.py`), three shared reads (`crosswalk/reads.py`,
`clause_grammar.py`), seven `misparsed_shapes` rows. Outputs:
`~/mtg/tuner-work/cause-graph/impact/removal-key-misreads/` (card texts `cards-part1.txt`,
`cards-part2.txt`, `cards-part2b.txt`, `cards-forms.txt`; the rules `rules.txt`,
`rules-lookup` on the 2026-06-19 file; raw phase records `recs-part1.txt`,
`recs-part2.txt`; the row censuses by `rowcensus.py`; the quick dump of the Part 1 code
`p1-quick/` with `verdict-p1-quick.txt`, `movers-p1.txt`, `lanes-p1.txt`; hand pieces
`hand-head.txt` by `hand.py`; the builder's full dumps `a2cb3ae8/` and `330ce34b/`, named by the
builder's commits before the branch's rebase, with `verdict-330ce34b.txt` against main's
baseline of the time `96f49f39…`). The shas below are the branch's after its rebase onto
main dca5ed35; fix round 1 (below) added four code commits.

Rules (quoted from `rules.txt`): CR 120.1, "Objects can deal damage to battles, creatures,
planeswalkers, and players"; CR 120.3a, damage to a player "causes that player to lose that
much life"; CR 110.1, "A permanent is a card or token on the battlefield"; CR 702.6a, equip
attaches "to target creature you control"; CR 301.5, an Equipment "can't legally be
attached to anything that isn't a creature"; CR 303.4a, "An Aura spell requires a target,
which is defined by its enchant ability"; CR 115.1b, "Aura spells are always targeted (...)
An Aura permanent doesn't target anything"; CR 115.4, "any target" is required by
"spells and abilities that refer to damage"; CR 115.10a, an object is a target only where
"identified by the word 'target'"; CR 205.3i, the basic land types; CR 700.13, a crime
targets "at least one opponent; at least one permanent, spell, or ability an opponent
controls".

### Part 1: misreads that move numbers

**1. Damage to a player read as damage to a creature.** Four shapes:

- *A bare `Typed` of "target opponent"* (518c45d7). Phase writes "target opponent" as a
  `Typed` with a controller and no type word (at v0.133.0, 110 `DealDamage` nodes on 107
  faces hold such an arm: 105 `Opponent` arms in abilities and triggers, 2 in abilities a
  static grants, 3 `ChosenPlayer`; fix round 1's `census3.py`); the leave
  walk read the tree's subject for it, which names the creature cards an amount counts
  (Lotleth Giant: "it deals 1 damage to target opponent for each creature card in your
  graveyard") or the creature an "unless" asks for (Demanding Dragon). Phase's record is
  right, so the read is fixed: the shared `reads.damage_target_names_a_player` (the
  controller-scoped player of `_damage_target_reaches`, which reaches no permanent) makes
  `deaths._link` build no damage link. Of the faces with the shape, these two had a
  creature link; Rakdos Firewheeler's creature link is its other target's and stays.
- *Justice* (79da6544, a row): "Whenever a red creature or spell deals damage, ~ deals that
  much damage to that creature's or spell's controller" is typed on `TriggeringSource`, the
  source, which can be a spell (no damage is dealt to a spell, CR 120.1). Guilty Conscience
  ("deals that much damage to that creature") shares the tag rightly. Key: a `DamageDone`
  trigger whose `valid_source` has a `Typed` `Card` arm (a spell, Tephraderm's form)
  dealing damage to `TriggeringSource`; written as Flameblade Angel's "that source's
  controller" (`ParentTargetController`). Of three such triggers it is the only one: no
  description check. Canary `test_spell_source_damage_canary`.
- *Mind Whip* (0774c4ed, a row): "that player may pay {3}. If they don't, ~ deals 2 damage
  to that player and you tap that creature", the damage on `ParentTarget`. Of the 34
  triggers at a step of the attached object's controller's turn (`valid_target`
  `ParentTargetController`), every other damage is on `TriggeringPlayer` (Cursed Land,
  Festering Wound, Power Leak) and every other verb on `ParentTarget` names the object:
  written as Cursed Land's `TriggeringPlayer`, the tap left. No description check. Canary
  `test_attached_controller_damage_canary`; the terms test that pinned the misread link
  now pins the aligned wait and no link.
- *Suffocation* (516aa649, a row; a sibling the scan found): "~ deals 4 damage to the
  controller of the last red instant or sorcery spell that dealt damage to you this turn"
  is typed `Any` with a `TargetFallback` parse warning naming the phrase. Where the shared
  clause grammar (`names_a_player`) reads that phrase as a player, the target is written
  `ParentTargetController` (Chandra's Outrage's "that creature's controller"). Census: two
  faces (Suffocation; Your Inescapable Doom, legal nowhere); Dual Doomsuits's "instead" is
  not read. Canary `test_fallback_player_damage_canary`.

Movers (theirs / yours, limited / Brawl / Commander; all to 0, out of the removal row and
its events on every board where they were in it): Lotleth Giant theirs 0.5626 / 0.6273 /
0.7547; Demanding Dragon theirs 0.6626 / 0.7047 / 0.7755; Justice theirs 0.1927 / 0.1578 /
0.4799, yours 0.2432 / 0.1929 / 0.2837 (it was in the limited and Commander rows); Mind Whip
theirs 0.3275 / 0.4060 / 0.4357, yours 0.3735 / 0.4474 / 0.4011; Suffocation theirs 0.6984 /
0.6901 / 0.7676, yours 0.7669 / 0.7568 / 0.8033; Your Inescapable Doom theirs 0.5576 /
0.4366 / 0.8286, yours 0.6482 / 0.5222 / 0.6447. Hand value: each card's only creature
link is gone, so 0 is the number with no link (Demanding Dragon's damage is the opponent's
life; its "unless that player sacrifices a creature of their choice" is a punisher edict by
the owner's rulings of 2026-12-11, which no link reads: phase's `unless_pay` sacrifice is
read nowhere, Torment of Scarabs, Painful Quandary and Blazing Archon alike, the backlog).
Lanes: Justice gains
`direct_damage|you|`, `lifeloss_makers|opponents|`, `damage_doubling|you|repeat` (as
Backfire, phase's form it now has) and `self_drawback|you|harm` (your own red creatures'
damage comes back to you); Suffocation and Your Inescapable Doom lose the hand-written
`removal|you|` key (their damage is a player's: right, and the class the owner's decision
(2) takes out of the key anyway) and gain `lifeloss_makers|opponents|`.

**2. An own creature read as either side.**

- *Simulacrum* (9a1f8900): "~ deals damage to target creature you control equal to the
  damage dealt to you this turn" is a recovered clause; the recovery marks `YourTarget`
  ("the recovered verb's target object is qualified as yours"), which the recovered link
  and the wider walk's side now read: `whose` yours. Theirs 0.7220 / 0.7351 / 0.7915 -> 0
  and out of the removal row; yours 0.7891 / 0.8034 / 0.8650 -> 0.7823 / 0.8131 / 0.8672
  (an instant of mana value 2 now, no longer a creature removal spell's arrival; per use
  unchanged, as Get Out's in the part-two odd offers).
- *Captain's Hook* (70d56cc2): "Whenever this Equipment becomes unattached from a
  permanent, destroy that permanent." The object of a trigger on the card's own unattach
  (`deaths._unattached_from`) is the permanent it was attached to, an Equipment's a
  creature (CR 702.6a, 301.5), read through `host_side` (yours) and `_event_object`: the
  link is a destroy of your creature. Siblings (every `Unattach` trigger of the bulk):
  Grafted Exoskeleton, Grafted Wargear, Stitcher's Graft ("sacrifice that permanent"),
  already yours, now typed `Creature`. By the rules a creature another player gained
  control of could be the one it leaves (the read does not follow a change of control,
  as `host_side` says): G125's reading. Yours 0 -> Captain's Hook and Grafted Wargear
  0.6564 / 0.4998 / 0.6291, Grafted Exoskeleton 0.5612 / 0.4684 / 0.6037, Stitcher's Graft
  0.7175 / 0.5222 / 0.6446; theirs 0 before and after. Hand value (Commander): 0.8691 uses
  (counted once, the unattach event has no rate) times 0.7239 of your creatures per use
  = 0.6291. Lanes: the three Grafts gain `sacrifice_outlets|you|` (a sacrifice of your own
  creature: right by the label).

**3. A sweep read as one** (4f92a8d9, a row; fix round 1's 2184e304). "Each player
chooses a creature they control. Destroy the rest." (Divine Reckoning) and "Choose a
creature at random, then destroy the rest." (Last One Standing) are typed as a `Destroy` of
the choice's `TrackedSet`. The row reads the description with a new reader of the shared
clause grammar (`clause_grammar.rest_destroyed`: a choice of a card type, then "destroy the
rest") and writes Duneblast's form ("Choose up to one creature. Destroy the rest.": a
`DestroyAll` of the type with `Not` `InTrackedSet`). The structure alone over-matches (at
v0.133.0, 28 ability bodies destroy or sacrifice a `TrackedSet`, 12 destroys and 16
sacrifices, none damage: "destroy those lands"; fix round 1's `census3.py`); the grammar
reads these two. Global Ruin and Stick Together ("then sacrifices the rest") are
sacrifices whose phase form (`ChooseAndSacrificeRest`) names card types, no basic land
type or party: left (the backlog). Canary `test_rest_destroyed_canary`.

The number reads the `Not` `InTrackedSet` narrowing (`Not:chosen`) as no narrowing. Divine
Reckoning keeps one creature PER PLAYER, the shape the links read for Cataclysm and Single
Combat (`DeathLink.keeps`, `Board.past_kept`), so fix round 1 gives its link `keeps` from
the structure: the shared `reads.kept_by_each_player` (a mass instruction sparing the
tracked set whose nearest earlier clause is a `TargetOnly` of the scoped player's own
permanent under an `All` player scope, `reads.chosen_by_each_player_of_their_own`, which
the `keep_n_wrath` lane's Shape-B walk now calls in place of its own test, no lane moving;
Divine Reckoning's own `keep_n_wrath|each|` comes, since the slice's row wrote it in
Duneblast's form, from the bridge row `keep_n_wrath_unimplemented_choose`'s oracle match
(on main it came from Shape B), not from this read: the backlog) and the number that choice takes
(`effect_target_count`: one). Divine Reckoning theirs 0.6842 / 0.6978 / 0.7697 ->
0.6648 / 0.5480 / 2.3375, yours 0.7478 / 0.7626 / 0.8413 -> 0.9411 / 0.6881 / 1.2336
(limited / Brawl / Commander; Cataclysm's figures exactly); per use theirs 0.9007 /
0.7147 / 2.7774, yours 1.2751 / 0.8975 / 1.4658. It stays in the removal row on every
board and enters the wipe row on limited and Commander, not on Brawl: one use takes
0.7147 opposing creatures there, under the 0.75 line (Single Combat is out of it too).
Hand value (Commander, theirs): 0.8416 uses (a 4-mana spell; a sweep that keeps is outside
the timed sweep's measured population, `impact._timed_sweep`) times three opponents each
keeping one of the pooled spread's creatures, 3 x (mean 1.5146 - 1 + share with none
0.4113) = 2.7777 (2.7774 as the number reads the table; `kept.py`), = 2.3375.

Last One Standing (one creature in all, chosen at random) stays a full sweep: theirs 0 ->
1.7594 / 1.3754 / 5.8173, yours 0 -> 1.4004 / 1.3410 / 2.1111, into the removal and wipe
rows on every board. That is an approximation: it over-reads your side by the chance the
random one is yours (the backlog). Duneblast's numbers do not move (theirs 1.3831 / 1.3797
/ 7.1529, yours 0.8744 / 1.1561 / 2.0566): its caster keeps one creature of any player's,
which the read holds by structure (the choice is the controller's alone,
`ChooseObjectsIntoTrackedSet`), its own side read as a full sweep (the backlog). By the
board-wipe boundaries (2026-12-13) both are wipes: no ultimate, no rider on one object,
not one combat's creatures, not an own-token cleanup. Lanes: both gain `mass_removal|you|`
and `mass_removal|you|creature`. No other card of the bulk has a mass instruction sparing
a choice each player makes of their own (fix round 1's `scan-m1.txt`: Consuming Tide's
return of the nonland permanents not chosen (it has no leave link at all; a bridge-ledger
row holds its `bounce_tempo`), Disciple of Caelus Nin's phasing and Urza's Sylex's lands
are not this shape).

**4. Land-only destruction read untyped.**

- *Uncontrolled Infestation* (82edc347, a row): phase drops "Enchant nonbasic land" (27
  faces open on an enchant restriction phase gives no `Enchant` keyword), so its "When
  enchanted land becomes tapped, destroy it" (an `AttachedTo` watch) names no type. Where an
  Aura face with no `Enchant` keyword has an `AttachedTo` trigger opening on "When[ever]
  enchanted <type>" (`clause_grammar.enchanted_trigger_type`), its `valid_card` is written
  as Gremlin Infestation's ("When enchanted artifact is put into a graveyard": a `Typed` of
  the type with `EnchantedBy`). Two faces: Uncontrolled Infestation and Decomposition
  ("When enchanted creature dies, its controller loses 2 life", which makes no leave link
  and moves nothing). Canary `test_untyped_enchanted_trigger_canary`.
- *Sundering Titan* (64c3aa78, a row): "choose a land of each basic land type, then destroy
  those lands" parks the choice. Where `clause_grammar.basic_type_choice` reads a parked
  choice of a card type of each basic land type and a destroy of its set follows, the
  choice is written as Crush Underfoot's `TargetOnly`, chosen as the ability resolves (CR
  115.10a). One card (its two triggers). It is read as one land a use (no number is typed
  into code; five at most by CR 205.3i). Canary `test_basic_type_choice_canary`.

Both links are now `Land` alone: out of the `removal` view (`labels._lands_only`), into
`land_destruction|you|destroy` (the "Land destruction" page), no number (lands are counted
by no removal number) and no row. `mass_land_denial` moves on no card (no lane change but
these two), Sundering Titan included: one land a use is no mass denial by the lane's
reading (it is banned in Commander; legal in Brawl).

**5. A target read as yours.**

- *Dead Reckoning* (ff1951ae, a row): "You may put target creature card from your graveyard
  on top of your library. If you do, ~ deals damage equal to that card's power to target
  creature." Phase writes the damage on `ParentTarget`, the moved card, in a graveyard (no
  permanent: CR 110.1; no damage to it: CR 120.1). Where the object named just before is a
  card in a graveyard, hand, library or exile and the description names a target creature
  (`clause_grammar.power_damage_target`, which now reads "that card's power"), the target is
  written as Flame Slash's `Typed` creature. One body at v0.133.0. Canary
  `test_card_zone_recipient_canary`. Theirs 0 -> 0.3472 / 0.3687 / 0.4769, into the removal
  row; yours 0.3844 / 0.4050 / 0.4501 -> 0.3991 / 0.4077 / 0.4534. Hand value (Commander,
  theirs): 0.8631 uses times per use 0.5525 = the kill level 0.915 times the one condition
  value 0.70 (its "If you do", ONE-VALUE) times 0.8626, the share of casts its damage finds
  an opposing creature it is big enough for (`Board.timed_takes` over the three opponents'
  pooled spreads, each creature killed with chance 0.488: the damage is the moved card's
  power, counted as `power:yours`, your greatest power, 2.3713 on the turn it is read;
  fix round 1's `dr.py`, `dr2.py`), = 0.4769.
- *Midnight Arsonist* (d6fe8a13): "destroy up to X target artifacts without mana abilities,
  where X is the number of Vampires you control" read yours through the recovery's
  `names_your_own_target`, whose pattern ran on into the "where X is" binding. The shared
  grammar now cuts each sentence at the binding. It is artifact removal: into the removal
  row by the label (events 0 -> 1.0 on every board, a noncreature removal counted as one,
  Disenchant's), no creature number. No other card moves.

**6. "Target creature and each other …"** (Brightflame: "X damage to target creature and
each other creature that shares a color with it"; Combo Attack: "Two target creatures your
team controls each deal damage equal to their power to target creature"). Both are parked
clauses the recovery reads with `TargetObject` and `Mass`, so the recovered link is reach
`all` and untargeted. One structure does not cover them: Brightflame needs two links (the
targeted creature, and a sweep of the creatures sharing a color, no same-name rider), Combo
Attack one targeted link (its "each" is the two dealers). Listed for ledger rows in the
key's slice (the backlog).

### Part 2: the `targeted` fact, and a targeted player

`targeted` (`reads.effect_targets_object`) changes on these links, read by nothing:

- (ecc31574) a damage recipient every source shares (`EachSourceDealsDamage`'s `Shared`
  recipient) is a target where phase writes a description: Bartz and Boko (ruling: it
  "targets only one creature"), Signature Slam, Master of the Wild Hunt's first link;
- (e8e47c1a, 09cc7894) phase's fallback `Any` on an instruction that deals no damage, in
  an ability that chooses no target of its own, is no target (CR 115.4: "any target" is a
  damage recipient): No Quarter (its `TargetFallback` warnings "the blocking creature",
  "the attacking creature"), Witch's Vengeance, Chaos Moon, Golden Demise's "instead" arm,
  Order of the Alabaster Host ("the blocking creature gets -1/-1"); after a choice of a
  target it is that target (Die Young: "Choose target creature. (…) The creature gets
  -1/-1 …", which the first full dump showed turning untargeted; 09cc7894);
- (f05d0ecf) "those creatures" after a clause acting on one of two targets ("put a +1/+1
  counter on it") are the targets: Malamet Battle Glyph, Longstalk Brawl;
- (37e24076) a creature a target opponent chooses is no target (CR 115.10a): phase's one
  `TargetOnly` of a creature of `TargetOpponent` with no earlier choice of the player
  itself (Imperial Edict, Wei Assassins; seven faces have the shape, the other five make no
  leave link). Cloak and Dagger, Entwined ("choose target opponent and up to one target
  creature they control", the opponent a target of its own) is the read's example of a creature
  that stays targeted, not a link: it has no leave link.

The rest of the backlog's (d) is left, each its own shape (the backlog lists them). The
13 the review named as "targeted where the text names no target" are, read one by one:
fixed above (No Quarter, Chaos Moon, Golden Demise, Witch's Vengeance; Suffocation has no
link now); a random choice (Cinderheart Giant: its ruling says not targeted, but phase's
`Random` selection also marks "any target chosen at random", which is targeted); "for each
player … that player controls" with no "target" (Krenko's Buzzcrusher); the blocking
creature (Order of the Mirror's back face: fixed by the `Any` read above); Penregon
Besieged's perpetual -1/-1; and "switch
each creature's power and toughness" typed as one creature (Mannichi, the Fevered Dream;
Mangled Soulrager; Reverse the Polarity), whose reach is a number misread too.

**The new fact** (34bb810b): `DeathLink.targets_player`, whether the link's ability targets
a player who can be an opponent, read by the new shared `reads.targets_a_player` beside
`targeted_players` (the walk over the unit's instructions): a target naming a player
(`reads.names_a_targeted_player`: a `Player` arm, or phase's bare `Typed` of a player:
"target opponent", "target player or planeswalker") or an object a targeted player controls
(`TargetPlayer` / `TargetOpponent`: "Target player sacrifices a creature"); never "any
target" nor the controller of a targeted object. Stamped on every link of the unit (as
`ultimate` is). Doomfall, Strategic Betrayal, Debt to the Kami, Blot Out, End of the Hunt,
Azula, Cunning Usurper, Lava Axe's planeswalker link, Diabolic Edict and Imperial Edict
hold it; Lightning Bolt, Chandra's Outrage and Murder do not: 543 leave links on 440
cards (426 legal anywhere, 420 in Commander; 347 with a removal link).

An Aura spell targets as it is cast (CR 115.1b, 303.4a), its permanent does not: a fact
already tells an Aura's own creature apart, `DeathLink.on_host` (the object the card is
attached to) with the tree's `Aura` subtype, which `labels.key_view_links(tree, key)` has
in hand; no fact is added. What the crimes slice still needs: a serve reading `targeted`,
`targets_player`, and `on_host` on an Aura's tree (an Aura that can enchant an opponent's
permanent, `whose` theirs or either); the Berserk class (delayed kills of a targeted
creature, `targeted` already); and the backlog's (d) left.

### The proof

The coordinator's full dump of 0e7a63d9 (the review copy's last code commit, on main
5e4e18e5; now 09cc7894) against main's baseline 033add67
(`~/mtg/tuner-work/cause-graph/impact/coord-removal-key-misreads/verdict-0e7a63d9.txt`), and
fix round 1's full dump of 2abe87bb (its last commit to change what the code does; 59d909c4
after it corrects a type annotation ty flagged, `tuple` for `list`, and nothing else)
against main dca5ed35's baseline
`08b07452…` (`removal-key-misreads-fix1/verdict-2abe87bb.txt`, run from main's checkout):
numbers on exactly the cards above (theirs 10, yours 12, the removal row 10, the wipe row
2, removal events 11: Midnight Arsonist's events and row by the label alone); no mana,
token, card-draw or card-basics value; link facts other than the `targeted`,
`targets_player` and `keeps` facts on exactly the 17 cards of Part 1 (the new field is on
every leave and death link, so the facts' count is 9,887 cards); link values on 14; lanes on
10, each named above; the table scan 31 rows, none not ok. Need pages against main
(`needs-movers-2abe87bb.txt` by `needmovers.sql`, `topn-2abe87bb.txt`,
`topn-brawl-2abe87bb.txt`): no top 10 or top 25 changes on either board; on Commander 494
of 503 pages change in order (499 in values), the three Grafts move on 468 pages each
(their own creature's death: best place 359), Captain's Hook 251 (best 686), Divine
Reckoning and Last One Standing 277 (best 1,604 and 1,339), the player-damage cards 71 to
282 (deepest change at 419); on Historic Brawl 336 of 342 (340 in values): Stitcher's
Graft 320, Divine Reckoning 166, Captain's Hook 150, Lotleth Giant and Demanding Dragon 39
each, Sundering Titan 11 (its values change on 7), none above place 208. Against the state before fix round 1
(`proof-kit duck-diff` of the coordinator's dump and 2abe87bb's,
`duckdiff-coord-vs-2abe87bb.txt`; main's dca5ed35 changed `need_reads.py` alone and moved
nothing the kit dumps by its own verdict, and nothing outside fix round 1's movers differs,
so the comparison holds): numbers on Divine Reckoning alone (its wipe row on Brawl, true to
false), `keeps` on its two links, `targeted` on 23 leave and 21 death links, `targets_player`
on 43 leave links of 35 cards and 15 death links, no lane, and the need pages Divine
Reckoning sits on (277 Commander, 166 Historic Brawl; no top 25 change). VERDICT:
TUNER-READ VALUES MOVED (scoring run needed). CI's checks and the standing checks on the
round's last commit: `ci-<sha>.txt` and `standing-checks-<sha>.txt` in fix round 1's folder.

`misparsed_shapes` gains seven rows (the `found` tuple of `correct_misparsed_shapes`: 55
entries, 48 on main; 58 rows by the count the part-two odd offers used, 51 before), each
with its canary.

### Fix round 1

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-removal-key-misreads.md`)
said NOT YET for one code change and listed more; the fix round (outputs
`~/mtg/tuner-work/cause-graph/impact/removal-key-misreads-fix1/`) made one commit each:

- **M1, Divine Reckoning's keep** (2184e304): above, item 3. The shared
  `reads.kept_by_each_player` (with `chosen_by_each_player_of_their_own` and
  `spares_tracked_set`, which `bridge_ledger`'s keep-N walks now import rather than keep a
  copy, no lane moving; Divine Reckoning's lane itself is the bridge row's, see item 3) gives the link `keeps` 1. It reaches Divine Reckoning alone on the
  whole bulk (`scan-m1.txt`); Duneblast and Last One Standing keep 0.
- **L4, the wider walk's side of a recovered target you control** (a1df5505): no card of
  the bulk has a link that `deaths._recovered_side`'s `YourTarget` branch alone decides at
  v0.133.0 (five cards carry the mark; their leave and death links are equal with the
  branch off: `l4-yourtarget-on.txt` / `-off.txt`). The branch is no dead code: a parked
  destroy of a noncreature permanent or damage to a planeswalker or battle "you control"
  would reach it, as `_recovered_link`'s does for Simulacrum. A test reads Simulacrum's
  clause through it directly.
- **M2, `targets_player`** (a6d8f8b2): a player is a target only where "target" identifies
  it (CR 115.10a: "Unless that object or player is identified by the word 'target' in the
  text of that spell or ability, or the rule for that keyword ability, it's not a
  target"; CR 115.1: targets are declared as the spell or ability is put on the stack).
  `reads.targets_a_player` now reads the instruction's own structure: the opponent a "for
  each opponent" body is on (`effect_owner_targets_per_opponent`: the permanent is the
  target, phase's `TargetPlayer` the loop's player), "that permanent or player" after
  "Choose any target" (a `Player` arm beside the back reference: "any target", CR 115.4,
  which the fact never counts), the player who takes an option offered to any player or
  opponent (`effect_offered_to`: "any opponent may have it deal 4 damage to them"), a
  player chosen without targeting (`ChosenPlayer`, in `names_a_targeted_player`) and the
  player a trigger's damage was dealt to (`_names_the_damaged_player`). 543 leave links on
  440 cards -> 500 on 405; 35 cards lose the fact and none gains it (`m2-lost.txt`, each
  read: Age of Ultron, Baleful Mastery, Blast of Genius, Breaking Point, Bronzebeak
  Foragers, Celebrate the Mountain-king, Chaos Is My Plaything, Desecrate Reality,
  Dismantling Wave, Elminster's Simulacrum, Enigma Thief, Erratic Explosion, Explosive
  Revelation, Feline Sovereign, Grasp of Fate, Hapatra, the Desert Fang, Haytham Kenway,
  King Solomon's Frogs, Lich's Relic, Longhorn Firebeast, Luminate Primordial, Riddle of
  Lightning, Riptide Gearhulk, Satyr Firedancer, Sheoldred // The True Scriptures, Sylvan
  Primordial, The Balrog of Moria, The Parting of the Ways, The Theorist, Jace Beleren,
  Tri-Sentinel, Act of Vengeance, Venser, Visionary Traveler, Vexing Devil, Vial Smasher
  the Fierce, Vronos, Masked Inquisitor, Windgrace's Judgment); a seeded sample of 30
  keepers (seed 20261213, `m2-sample-keepers.txt`) all target a player. Held: Comet,
  Stellar Pup's "to a creature or player" (no "target"), typed as "target creature or
  player" is.
- **L1, a target its controller sacrifices** (2abe87bb): `reads.effect_targets` took every
  sacrifice for its player's own pick (CR 701.21a: "To sacrifice a permanent, its
  controller moves it from the battlefield directly to its owner's graveyard"). A
  sacrifice of an "it" back to one of the ability's targets (`reads.sacrifices_a_target`:
  "Target creature's controller sacrifices it") is now the earlier clause's to decide, as
  any other "it" is, unless the object named is a card in another zone (a new object on
  the battlefield, CR 400.7: "An object that moves from one zone to another becomes a new
  object with no memory of, or relation to, its previous existence"; Thunderkin
  Awakener), and `deaths` rules out the card itself where phase binds "sacrifice this
  creature" to the target (Heart Wolf, Kjeldoran Guard, Kjeldoran Elite Guard,
  Runesword). "Target player sacrifices a creature" stays the player's pick. 23 leave
  links and 21 death links on 23 cards turn targeted, none the other way (`l1-flips.txt`,
  each read): Mercy Killing, Sarkhan the Mad, Reweave, Arcum Dagsson, Ashling, the
  Extinguisher, Star Athlete, and a later sacrifice of the targeted creature, delayed or in
  the same spell (Slave of Bolas, Fatal Frenzy, Angrath, the Flame-Chained, Callous
  Sell-Sword's "Then sacrifice it" and 13 more: the Berserk class's reading, `targeted`
  already for a delayed kill of a target). Held: Goblin Kites has no sacrifice
  link (the backlog).
- **ty** (59d909c4): `_that_permanent_or_player`'s `arms` annotated `tuple`, as
  `or_arms` returns it; no behaviour.
- **Text** (the review's M3, H, L2, L3, L5): the shas above re-derived from the rebased
  branch; Divine Reckoning's and Dead Reckoning's hand values and Your Inescapable Doom's
  yours side; Cloak and Dagger, Entwined in place of Mouth to Mouth (legal nowhere); the
  counts recounted over phase's raw card-data (`census3.py`, `census3.txt`); the backlog's
  L2, L3, L5 and what this round holds.

The proof is above ("The proof"); the tests, each shown to fail with its fix reverted, are
listed in `mutations.txt`.

### The round's verification, the scoring run and the readings

An independent verification of fix round 1
(`~/mtg/tuner-work/cause-graph/drafts/verify-removal-key-misreads-fix1.md`, on the frozen
copy at 6c290178): merge after text fixes, no code to change. Its own recounts agree with
the above to the link: `keeps` on Divine Reckoning alone (a text scan of the 26 cards with
"the rest" beside a choice found no sibling the read should reach), 35 cards losing
`targets_player` and none gaining it (each loser read; none loses a player its text
targets), 23 cards turning `targeted` (each read), every one of the 82 "target player
sacrifices" links still untargeted, and Divine Reckoning's Commander value by hand (three
opponents times 0.9258, the mean of the creatures past the one kept over the pooled
spread, times 0.8416 uses = 2.3375). Ten mutations and the L4 one each fail a named test.
Its text fixes are in: where Divine Reckoning's `keep_n_wrath|each|` now comes from,
Consuming Tide, Sundering Titan's 11 pages, and the backlog's entries on the players
`targets_player` still misses (7 of a seeded sample of 20, each false before the round
too) and on the lane's bridge row.

The merge proof: a full dump of the final source (59d909c4's, an annotation the module
never evaluates, on top of 2abe87bb's) taken from main's checkout,
`~/mtg/tuner-work/cause-graph/impact/coord-removal-key-misreads/dump-6c290178/`, against
main dca5ed35's baseline: the verdict equal line for line to 2abe87bb's (events on 11
cards, the removal row on 10, the wipe row on 2, lanes on 10; `verdict-6c290178.txt`).
Scoring run N172 (the tuner on the 55 precons at 6c290178 against N171, by `precon-score`,
its first run for a slice): no changed swap on any of the three sets.

The readings (the coordinator's, under the owner's delegation; the rulings digest's G126
and G128): Divine Reckoning keeps one per player and Last One Standing stays a full sweep;
Captain's Hook and the Grafts are yours, counted once; Dead Reckoning keeps the one
condition value; Demanding Dragon reads 0 until a link reads an "unless" sacrifice; a
player targeted only by an ability's reflexive trigger counts for `targets_player`
(Unscrupulous Contractor, by its own ruling and CR 603.12, 700.13); a later sacrifice of a
creature the spell targeted is `targeted`, the owner's "By the rule" for the crimes page;
Justice and Backfire are no `damage_doubling|you|repeat` (the source is any player's): the
two lose the key in a small slice of its own.
