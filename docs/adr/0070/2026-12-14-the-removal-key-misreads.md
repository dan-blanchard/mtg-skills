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
`hand-head.txt` by `hand.py`; full dumps `a2cb3ae8/` and, of the last code commit,
`330ce34b/`, with `verdict-330ce34b.txt` against main's baseline `96f49f39…`).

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

- *A bare `Typed` of "target opponent"* (9a308e04). Phase writes "target opponent" as a
  `Typed` with a controller and no type word (64 `DealDamage` nodes at v0.133.0); the leave
  walk read the tree's subject for it, which names the creature cards an amount counts
  (Lotleth Giant: "it deals 1 damage to target opponent for each creature card in your
  graveyard") or the creature an "unless" asks for (Demanding Dragon). Phase's record is
  right, so the read is fixed: the shared `reads.damage_target_names_a_player` (the
  controller-scoped player of `_damage_target_reaches`, which reaches no permanent) makes
  `deaths._link` build no damage link. Of the 63 cards with the shape, these two had a
  creature link; Rakdos Firewheeler's creature link is its other target's and stays.
- *Justice* (7b856b26, a row): "Whenever a red creature or spell deals damage, ~ deals that
  much damage to that creature's or spell's controller" is typed on `TriggeringSource`, the
  source, which can be a spell (no damage is dealt to a spell, CR 120.1). Guilty Conscience
  ("deals that much damage to that creature") shares the tag rightly. Key: a `DamageDone`
  trigger whose `valid_source` has a `Typed` `Card` arm (a spell, Tephraderm's form)
  dealing damage to `TriggeringSource`; written as Flameblade Angel's "that source's
  controller" (`ParentTargetController`). Of three such triggers it is the only one: no
  description check. Canary `test_spell_source_damage_canary`.
- *Mind Whip* (f6fd342d, a row): "that player may pay {3}. If they don't, ~ deals 2 damage
  to that player and you tap that creature", the damage on `ParentTarget`. Of the 34
  triggers at a step of the attached object's controller's turn (`valid_target`
  `ParentTargetController`), every other damage is on `TriggeringPlayer` (Cursed Land,
  Festering Wound, Power Leak) and every other verb on `ParentTarget` names the object:
  written as Cursed Land's `TriggeringPlayer`, the tap left. No description check. Canary
  `test_attached_controller_damage_canary`; the terms test that pinned the misread link
  now pins the aligned wait and no link.
- *Suffocation* (d5fbfc25, a row; a sibling the scan found): "~ deals 4 damage to the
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
0.4366 / 0.8286. Hand value: each card's only creature link is gone, so 0 is the number
with no link (Demanding Dragon's damage is the opponent's life). Lanes: Justice gains
`direct_damage|you|`, `lifeloss_makers|opponents|`, `damage_doubling|you|repeat` (as
Backfire, phase's form it now has) and `self_drawback|you|harm` (your own red creatures'
damage comes back to you); Suffocation and Your Inescapable Doom lose the hand-written
`removal|you|` key (their damage is a player's: right, and the class the owner's decision
(2) takes out of the key anyway) and gain `lifeloss_makers|opponents|`.

**2. An own creature read as either side.**

- *Simulacrum* (41b2a51b): "~ deals damage to target creature you control equal to the
  damage dealt to you this turn" is a recovered clause; the recovery marks `YourTarget`
  ("the recovered verb's target object is qualified as yours"), which the recovered link
  and the wider walk's side now read: `whose` yours. Theirs 0.7220 / 0.7351 / 0.7915 -> 0
  and out of the removal row; yours 0.7891 / 0.8034 / 0.8650 -> 0.7823 / 0.8131 / 0.8672
  (an instant of mana value 2 now, no longer a creature removal spell's arrival; per use
  unchanged, as Get Out's in the part-two odd offers).
- *Captain's Hook* (3e834cdf): "Whenever this Equipment becomes unattached from a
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

**3. A sweep read as one** (4c1bf732, a row). "Each player chooses a creature they control.
Destroy the rest." (Divine Reckoning) and "Choose a creature at random, then destroy the
rest." (Last One Standing) are typed as a `Destroy` of the choice's `TrackedSet`. The row
reads the description with a new reader of the shared clause grammar
(`clause_grammar.rest_destroyed`: a choice of a card type, then "destroy the rest") and
writes Duneblast's form ("Choose up to one creature. Destroy the rest.": a `DestroyAll` of
the type with `Not` `InTrackedSet`). The structure alone over-matches (39 abilities
destroy, sacrifice or damage a `TrackedSet`: "destroy those lands"); the grammar reads these
two. Global Ruin and Stick Together ("then sacrifices the rest") are sacrifices whose phase
form (`ChooseAndSacrificeRest`) names card types, no basic land type or party: left (the
backlog). Canary `test_rest_destroyed_canary`. Divine Reckoning theirs 0.6842 / 0.6978 /
0.7697 -> 1.9251 / 1.3831 / 6.1879, yours 0.7478 / 0.7626 / 0.8413 -> 1.4113 / 1.2363 /
1.9960; Last One Standing theirs 0 -> 1.7594 / 1.3754 / 5.8173, yours 0 -> 1.4004 / 1.3410
/ 2.1111; both into the wipe row on every board and the removal row (Last One Standing
newly). Hand value (Commander, yours): 0.7311 uses (a 4-mana sweep spell) times 2.7300 of
your creatures per use, Duneblast's per use exactly, = 1.9960; on their side the per use is
Duneblast's too (5.6025). By the board-wipe boundaries (2026-12-13) both are wipes: no
ultimate, no rider on one object, not one combat's creatures, not an own-token cleanup;
each player keeping one creature (or one at random) is what the `Not:chosen` narrowing
reads. Lanes: both gain `mass_removal|you|` and `mass_removal|you|creature`.

**4. Land-only destruction read untyped.**

- *Uncontrolled Infestation* (62e1bf38, a row): phase drops "Enchant nonbasic land" (27
  faces open on an enchant restriction phase gives no `Enchant` keyword), so its "When
  enchanted land becomes tapped, destroy it" (an `AttachedTo` watch) names no type. Where an
  Aura face with no `Enchant` keyword has an `AttachedTo` trigger opening on "When[ever]
  enchanted <type>" (`clause_grammar.enchanted_trigger_type`), its `valid_card` is written
  as Gremlin Infestation's ("When enchanted artifact is put into a graveyard": a `Typed` of
  the type with `EnchantedBy`). Two faces: Uncontrolled Infestation and Decomposition
  ("When enchanted creature dies, its controller loses 2 life", which makes no leave link
  and moves nothing). Canary `test_untyped_enchanted_trigger_canary`.
- *Sundering Titan* (c8922565, a row): "choose a land of each basic land type, then destroy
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

- *Dead Reckoning* (29f46cb8, a row): "You may put target creature card from your graveyard
  on top of your library. If you do, ~ deals damage equal to that card's power to target
  creature." Phase writes the damage on `ParentTarget`, the moved card, in a graveyard (no
  permanent: CR 110.1; no damage to it: CR 120.1). Where the object named just before is a
  card in a graveyard, hand, library or exile and the description names a target creature
  (`clause_grammar.power_damage_target`, which now reads "that card's power"), the target is
  written as Flame Slash's `Typed` creature. One body at v0.133.0. Canary
  `test_card_zone_recipient_canary`. Theirs 0 -> 0.3472 / 0.3687 / 0.4769, into the removal
  row; yours 0.3844 / 0.4050 / 0.4501 -> 0.3991 / 0.4077 / 0.4534. Hand value (Commander,
  theirs): per use 0.6405 = the kill level 0.915 times the one condition value 0.70 (its
  "If you do", ONE-VALUE), at the timed spell's reach.
- *Midnight Arsonist* (09f0faa3): "destroy up to X target artifacts without mana abilities,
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

- (40225329) a damage recipient every source shares (`EachSourceDealsDamage`'s `Shared`
  recipient) is a target where phase writes a description: Bartz and Boko (ruling: it
  "targets only one creature"), Signature Slam, Master of the Wild Hunt's first link;
- (79870c41, 330ce34b) phase's fallback `Any` on an instruction that deals no damage, in
  an ability that chooses no target of its own, is no target (CR 115.4: "any target" is a
  damage recipient): No Quarter (its `TargetFallback` warnings "the blocking creature",
  "the attacking creature"), Witch's Vengeance, Chaos Moon, Golden Demise's "instead" arm,
  Order of the Alabaster Host ("the blocking creature gets -1/-1"); after a choice of a
  target it is that target (Die Young: "Choose target creature. (…) The creature gets
  -1/-1 …", which the first full dump showed turning untargeted; 330ce34b);
- (877d98c2) "those creatures" after a clause acting on one of two targets ("put a +1/+1
  counter on it") are the targets: Malamet Battle Glyph, Longstalk Brawl;
- (2e902c62) a creature a target opponent chooses is no target (CR 115.10a): phase's one
  `TargetOnly` of a creature of `TargetOpponent` with no earlier choice of the player
  itself (Imperial Edict, Wei Assassins; seven faces have the shape, the other five make no
  leave link); Mouth to Mouth and Cloak and Dagger, whose opponent is a target of its own,
  keep their creature targeted.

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

**The new fact** (a2cb3ae8): `DeathLink.targets_player`, whether the link's ability targets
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

The full dump of 330ce34b against main's baseline (`verdict-330ce34b.txt`, run from main's
checkout): numbers on exactly the cards above (theirs 10, yours 12, the removal row 10, the
wipe row 2, removal events 11: Midnight Arsonist's events and row by the label alone); no
mana, token, card-draw or card-basics value; link facts other than the two `targeted` /
`targets_player` facts on exactly the 17 cards of Part 1 (the new field is on every leave
and death link, so the facts' count is 9,887 cards); `targeted` on 17 links of 15 cards (12
legal) and nothing else; link values on 14; lanes on 10, each named above; the table scan 31
rows, none not ok. Need pages (`needs-movers.txt`, `topn-330ce34b.txt`): no top 10 or top 25
changes on either board; on Commander the three Grafts enter about 469 pages each (their
own creature's death: best place 359), Captain's Hook 251 (best 686), Divine Reckoning and
Last One Standing move on 277 (best 1,318 and 1,340), the player-damage cards leave 71 to 282
(deepest change at 419); on Historic Brawl Stitcher's Graft 321, Divine Reckoning 167,
Captain's Hook 150, Lotleth Giant and Demanding Dragon 39 each, Sundering Titan 7, none
above place 208. VERDICT: TUNER-READ VALUES MOVED (scoring run needed).

`misparsed_shapes` gains seven rows (the `found` tuple of `correct_misparsed_shapes`: 55
entries, 48 on main; 58 rows by the count the part-two odd offers used, 51 before), each
with its canary.
