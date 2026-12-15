## Amendment, 2026-12-15: the life family's links

The fifth family, built the way the card family's links were (the amendment "the card
family's links"): `links/life.py` gives one `LifeLink` per way a card's own text changes
a player's life total, as facts and no verdict. It is the first slice of the plan-value
direction (the owner's decisions of 2026-12-14: the unit is the chance of winning, life
an input; `drafts/design-plan-value.md` §7, slice 1; a payoff's worth per event is read
off its own trigger's links, §3, and Blood Artist's needs a life link). **No number, row,
search or need page reads the links**: the views over them are read by nothing, and no
fact of another family moved.

**The rules**, each looked up with `rules-lookup` (the 2026-06-19 Comprehensive Rules):

| route | rule | what it reads |
|---|---|---|
| `gain`, `lose` | CR 119.3 ("If an effect causes a player to gain life or lose life, that player's life total is adjusted accordingly.") | `GainLife`, `LoseLife`; a Food's own ability (111.10b: "{2}, {T}, Sacrifice this token: You gain 3 life."), a Wicked Role's (111.10q: "each opponent loses 1 life"); lifelink (702.15b: "Damage dealt by a source with lifelink causes that source's controller, or its owner if it has no controller, to gain that much life") |
| `damage` | CR 120.3a ("Damage dealt to a player by a source without infect causes that player to lose that much life."); 119.2 | `DealDamage`, `DamageAll`, `DamageEachPlayer`, `EachSourceDealsDamage`, where the damage can reach a player (CR 120.1; `reads.effect_reaches_player`), and damage to the source's own controller; "any target" can name a player (115.4: "These targets may be creatures, players, planeswalkers, or battles.") |
| `pay` | CR 119.4 ("If a player pays life, the payment is subtracted from their life total; in other words, the player loses that much life."); 118.12 (a cost paid as an ability resolves); 118.9 (an alternative cost) | a cost leaf `PayLife`: an activation cost, a spell's additional, alternative or keyword cost, an ability a card hands out, a play permission's (Bolas's Citadel); a `PayCost`, Sylvan Library's "pay 4 life or put the card on top" (`life_payment`) and cumulative upkeep's payment (702.24a: "you may pay [cost] for each age counter on it. If you don't, sacrifice it", which phase types as `unless_pay`) as an ability resolves |
| `set` | CR 119.5 ("If an effect sets a player's life total to a specific number, the player gains or loses the necessary amount of life to end up with the new total.") | `SetLifeTotal` |
| `exchange` | CR 701.12c ("When life totals are exchanged, each player gains or loses the amount of life necessary to equal the other player's previous life total."); a redistribution (named in 119.7 and 119.8, defined by no rule), read as an exchange | `ExchangeLifeTotals`, `ExchangeLifeWithStat`, `RedistributeLifeTotals` |
| `double` | CR 701.10d ("To double a player's life total, the player gains or loses an amount of life such that their new life total is twice its current value.") | `Double` of a life total |

Neighbours read nowhere here: "can't gain life" and "can't lose life" (119.7, 119.8) stop
a change and make none; a gain of 0 is no life gain event (119.9). **Not life**: damage
from a source with infect gives poison counters (120.3b; 702.90b: it "doesn't cause that
player to lose life"), so infect damage has no link; damage to a planeswalker or a battle
removes counters (120.3c, 120.3h). A player loses at 0 life (104.3b, 119.6), at ten poison
counters (104.3d) and to 21 combat damage from one commander (903.10a): poison and
commander damage are later families, named and not built.

**A link's facts** (the fields of `LifeLink`): route, rule and verb; who (`whose`:
yours, each, theirs, chosen, controller_of, either, by the shared
`reads.instruction_player`, as the card family reads it; a damage target that can be a
player or a permanent is `chosen`); `per_player` (the change reaches every player of that
side, `reads.effect_player_reach`: "each opponent" against "target opponent");
`any_target` (the one target may be a permanent instead: "any target", "target player
or planeswalker"); the amount (`amount`, `amount_kind`, `counts` by the card family's
`draws.count_amount`: "the life lost this way" counts `PreviousEffectAmount`, "that much"
`EventContextAmount`, devotion `Devotion`); `pair`, the key a drain's two halves share
(a loss or damage to another player and a gain of yours in one body of one ability that
no exclusive outcome sets apart, `outcomes.other_arm`); for `pay`, `surface` (activation,
additional, alternative, keyword, resolution, unless, static); `also` (an exchange's other
player); delivery and repeatable as the card family's (`deaths.unit_delivery`,
`reads.unit_repeats`, `terms.ends_its_card_at`, `reads.once_with_its_removal`); the
record facts from `links.terms` at the instruction, on the share of the player whose life
changes (`conditional`, `own_condition`, `cast_elsewhere`, `optional`,
`opponent_decides`, the creatures and supplies given up, `branch` by `legacy.branches`;
no departure table: the views are read as they are); the use facts of the link's own unit
(`deaths.unit_use_facts`, with an activation cost's creatures added as card draw adds
them); `mana_in`, `tap`, `spends_itself`, `from_hand`, `replaces` (Tainted Remedy's
`GainLife`), `mode`, `ability`, `unit`, `back_face`, `cast` and `unpriced` (the
conservative rule's words). A link with no terms record raises `LookupError`, as every
family's does: none on the whole bulk. Lifelink's link needed a record: one row,
`Lifelink`, was added to `terms.KEYWORD_TERMS` (mandatory, nothing decided or given up,
as Firebending's).

A creature's attack is no link of this family: only text that says a life change or
damage to a player is. Damage an effect deals is never combat damage (CR 510.1); lifelink
counts whatever damage its creature deals (`counts: DamageDealt`). A later "damage race"
slice would add the attack itself: the creature's power against the defending player's
life, its evasion and the blocks it meets, from the measured combat shares.

**Keywords.** Taken: lifelink, the card's own (`KEYWORD_ROUTES`, delivered `keyword`) and
one a static grants (`granted:keyword`: Basilisk Collar, Batterskull). Extort (702.101a)
and afflict (702.130a) phase types as triggers of the card's own, read as any trigger is.
Left: infect, toxic (702.164c) and poisonous (poison, no life); ward's "pay N life"
(702.21a: another player's cost); Phyrexian mana (107.4f: a mana symbol payable with 2
life, which no tree holds); a lifelink an instruction grants for a while (a
`GenericEffect`: Vito, Thorn of the Dusk Rose's "Creatures you control gain lifelink
until end of turn"); a lifelink on a token the card makes (`Token.keywords`, unread:
Sorin, Lord of Innistrad's Vampires, 48 cards in phase's data).

**The roster gate** (`test_links_life::test_every_phase_effect_is_classified`): every
`EFFECT_VARIANTS` entry is in exactly one of `EFFECT_READS` (14: thirteen read as a route,
Sylvan Library's `ChooseDrawnThisTurnPayOrTopdeck` among them, `Token` through the
predefined tokens' rows), `UNREAD_LIFE_EFFECTS` (45, each with why: an unparsed clause,
`EachDealsDamageEqualToPower`, which the shared reach read does not read, damage
replacements and redirects, a grant for a while, copies and control changes, the casts
(`CastFromZone`, whose cost can be life; `Cascade`, `Ripple`, `Discover`,
`FreeCastFromZones`, `MadnessCast`, `MiracleCast`), a gift of a Food to an opponent
(`GiftDelivery`), digital-only instructions, dungeon rooms (309.4c) and the initiative,
the Ring's drain, rad counters) or `NO_LIFE_EFFECTS` (182). Fix round 1 moved the
casts and the gift out of the no-life table, where the review found three of them
changing life on real cards. A new phase effect fails until classified.

**Two views** (`links/labels.py`), conditions on facts, read by nothing: `drains` (by an
effect, not a cost, an opponent or a player the controller picks loses life or is dealt
damage: `lose` or `damage`, `whose` theirs, chosen or each, an amount not 0; "any target"
is in), and `gains_life` (the controller gains, or freely picks the player who does:
`gain`, `whose` yours, each or chosen, as the card family's "yours"). A loss of the
controller of an object the ability names, and of a player the parse gives no side, are
facts out of both.

**The per-card read.** `card_life_links` goes through `card_reads.card_read` (namespace
`life_links`), so it persists in `<bulk>.card-reads.pkl` under that sidecar's content key
(`write_back.content_key`: the signal path's import closure). `life.py` is in that closure
through `labels.py`'s import, so the card-reads key, the other write-back owners' keys and
the signals index's code key all cover it and change once with this slice: each store is
rebuilt once, and no value any of them held changes (nothing on the signal path reads the
links). `_READERS` need not name the module. The tree store's key (the closure of
`_card_ir.trees`) does not reach `_analysis/` and is unchanged.

**The census** (the whole bulk, 35,447 cards, one record per oracle_id;
`~/mtg/tuner-work/cause-graph/impact/life-links/census.py`, output in `census/`, re-run
after fix round 1; the first run's in `census_round1.txt` and `census_round2.txt`): 6,204
links on 5,277 cards (5,020 legal somewhere); 0 loose, 0 errors. By route: gain 2,600,
damage 2,029, lose 1,219, pay 301, set 35, exchange 14, double 6. By who: yours 3,283,
chosen 1,360, theirs 939, each 361, controller_of 139, either 122. By delivery: triggered
2,722, spell 1,324, activated 1,040, granted 491, keyword 408, loyalty 131, delayed 36,
replacement 28, emblem 13, on_resolution 7, static 4. Repeatable 3,356, not 2,848. 2,396
cards are in `drains`, 2,435 in `gains_life`, 397 have a drain pair (823 paired links).
Pay by surface: activation 179, resolution 57, unless 31, additional 16, keyword 11,
alternative 6, static 1.

**No link.** 607 cards (532 legal) whose phase text mentions life or damage to a player
hold no link; under them, phase's `Unimplemented` on 224, `Token` 54, `GenericEffect` 48,
`PayCost` 13 (a payment of something else), `DealDamage` 12. Fifty legal ones of the
first run were read by hand (`census/nolink_sample_round1_classes.txt`): 10 a gap fixed in
the slice (damage to you, which the shared reach read leaves out as incidental: the
Talismans, Mana Vault, Lord of the Pit; a handed-out "Pay 2 life:": Hibernation Sliver),
11 a parked clause, 7 an unread effect or shape, 1 a keyword left (a granted ward), 21 no
life change (a condition on life, a prevention, a redirect, damage to a creature). The
independent review re-read ten of them (all ten classes agree) and estimates, from the
forty not fixed (18 real gaps, 21 no life change), that about 270 of the 608 are real
gaps (stated, from 40 cards: perhaps 200 to 330). The three commonest gap shapes: life
in a parked `Unimplemented` clause (224 cards under one); lifelink not on the card's own
keywords (granted for a while by a `GenericEffect`, or on a made token: 48 cards); life
paid outside a typed `PayLife` (enters tapped unless you pay life, a cast permission's;
Sylvan Library's is read since fix round 1).

**The twenty cards read by hand** against their text (`proof-kit card`), each pinned by a
test: Blood Artist (a pair: target player, chosen; you gain), Zulaport Cutthroat (a pair:
each opponent), Gray Merchant of Asphodel (a pair; devotion; the gain counts the loss),
Lightning Bolt (3 to any target), Lava Axe (5 to a player or planeswalker), Exsanguinate
(a pair; X), Soul Warden (1 on each creature entering), Aetherflux Reservoir (a gain
counted by spells cast; 50 paid and 50 to any target, one ability), Necropotence (1
paid; no effect), Bolas's Citadel (10 from each opponent; life paid for a spell's mana
value, a static), Sheoldred, the Apocalypse (two triggers, no pair), Kokusho, the Evening
Star (a pair; once, on its own death), Vampire Nighthawk and Serra Ascendant (lifelink),
Sanguine Bond (that much, from a target opponent), Exquisite Blood (that much, gained),
Tainted Remedy (an opponent's gain replaced by a loss), Phyrexian Arena and Dark Confidant
(a loss of yours each upkeep; the mana value counted), Heartless Hidetsugu (damage to each
player, half each life total). All twenty read right.

**Fix round 1** (the independent review, `~/mtg/tuner-work/cause-graph/drafts/review-life-links.md`:
thirty cards of its own, 24 right; each fix with a real-card test shown to fail without
it): the roster's casts and gift (above), and Sylvan Library's "pay 4 life" read through
its `life_payment`; a life payment that is an alternative cost asks none of the spell's
mana (CR 118.9: "rather than paying its mana cost"; flashback 702.34a and warp 702.185a
are alternative costs too): `mana_in` 0 on the `alternative` and `keyword` surfaces
(Snuff Out, Force of Will), the spell's mana value on `additional` (paid with the mana
cost, 601.2f), the ability's mana on `activation`, the delivering use's on `resolution`
and `unless`, 0 on `static`; a repeated loss counts its repeats (Torment of Hailfire:
X times, through the card family's repeat read, `draws.repeated_amount`, now shared);
damage to the player or planeswalker an attacking creature of yours attacks is an
opponent's with `any_target` (Hellrider; CR 506.2: the defending player "may be
attacked"; 508.1b), by the shared read of the attacking player
(`reads.triggering_actor_side`), an attacker the read cannot place keeping `either` (Mage Slayer's equipped creature; Rakdos
Roustabout, a miss); and odd offer
1 (below). No card-draw fact moved with the two shared reads.

**What it leaves out.** The number (`life_moved` of the design's slice 1 is not built:
the brief's decision, links only); combat damage by attacking (the later damage race);
poison (104.3d) and commander damage (903.10a), later families; Phyrexian mana's life;
ward's; lifelink on a token the card makes (48 cards: Sorin, Lord of Innistrad; Legion's
Landing); lifelink granted for a while (Vito, Thorn of the Dusk Rose).

**What stays known wrong** (the backlog): Sylvan Library's payment reads as mandatory and as one
payment: "pay 4 life or put the card on top" is a choice for each of up to two cards (8
life at most), and the whole is gated by "you may draw two additional cards. If you do"
(`optional` and `conditional` read False, amount 4); Torment of Hailfire's loss reads X
(`amount_kind` `x`) and drops the 3 of each repetition (the shared repeat read keeps a
counted repeat's count alone); Rakdos Roustabout's "the player or planeswalker it's
attacking", set off by its own becoming blocked, reads `either` (the attacking player is
read only for an attack trigger); parked clauses read nothing (224 cards' phase
text says life under an `Unimplemented`: Grave Endeavor, Druidic Satchel, Timeline
Culler's warp); enters-tapped-unless-you-pay-life (Multiversal Passage, The Black Gate)
and a cast permission paid in life from an instruction (Inside Information) have no
`pay` link; a static's optional additional cost of life (Defiler of Vigor) none;
`EachDealsDamageEqualToPower` to a player is unread; lifelink granted for a while none;
Mogis, God of Slaughter's "unless they sacrifice a creature" is typed with the controller
as payer, so its damage reads `opponent_decides` False (the record's reading of phase's
typing); Glacial Chasm's cumulative upkeep is counted per age counter (`PerCounter`) with
no amount; an exchange's amount is unknown by its nature; Dash Hopes' "any player may
pay 5 life" reads `yours` (phase types the payer as the controller); the mana of an
alternative or keyword cost of life is unread and reads 0 (right for Snuff Out and Force
of Will, wrong for Deep Analysis's flashback {1}{U}); lifelink on a made token and
lifelink granted for a while have no link.

**Odd offers, settled by the coordinator's G163 (the independent review's
recommendations): reading (b) for the first, built in fix round 1; reading (a), as
built, for the other five.**

1. *A loss of the controller of an object the ability names* (`controller_of`: 139
   links of every route). Settled (b): in `drains` only where the object can only be an
   opponent's, by the card family's read of whose the nearest named object is
   (`draws.object_side`, now shared: `LifeLink.target_side`). Dong Zhou, the Tyrant ("target
   creature an opponent controls deals damage … to that player") is in; Chandra's
   Outrage ("2 damage to that creature's controller", any creature) is out; Swords to
   Plowshares' gain stays out of `gains_life` either way. On the whole bulk: 5 such
   links in (lose 4, damage 1), 106 out (`any`), 2 out (`yours`).
2. *"Each player" in `drains`* (Pestilence, Heartless Hidetsugu: 361 `each` links take
   your life too). Settled (a): in; `whose` `each` says you lose as much, so a number
   can split it.
3. *Damage to any target in `drains`* (1,067 `any_target` links). Settled (a): in (CR
   115.4: it can name a player); `any_target` carries the difference.
4. *A drain pair across a choice of target* (Sorin Markov's +2; Corrupt). Settled (a):
   a pair; `whose` `chosen` says the loss may be pointed elsewhere.
5. *`gains_life` and a player you pick* (75 `gain/chosen` links). Settled (a): in, as
   the card family's "yours".
6. *A self-loss as a cost-like drawback* (Phyrexian Arena's "lose 1 life", 372
   `lose/yours`). Settled (a): a `lose` link (CR 119.3: an effect); CR 119.8 lets "can't
   lose life" stop the loss but forbids paying a cost of life, so the rules tell a
   payment from an effect.

**The independent review, the fix round and the merge gate (the coordinator's, 2026-12-15).**

- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-life-links.md`): NOT
  YET, for two code faults: three effects that change life filed as "no life" (Sylvan
  Library had no link), and an alternative cost's life payment carrying the spell's mana
  value. Of thirty cards of its own choosing read from their text, 24 read right. Its
  mutation (damage to a player no longer read) fails seven named tests.
- Fix round 1 (the builder; seven items) and its verification by the same reviewer
  (`drafts/verify-life-links-fix1.md`): merge after text fixes, applied: the three
  facts still wrong (Sylvan Library's optional, twice-over payment; Torment of
  Hailfire's amount; Rakdos Roustabout's side) are written above as known wrong.
- The coordinator's G163 settles the six odd offers (the first as reading (b), built in
  the fix round; the others as built).
- No scoring run: the proof shows nothing the tuner reads moved.
- The merge gate: the branch on main e20b32bf; ONE full dump of the head 51108327 (the
  merged head's source and test trees are equal to it) from main's checkout against
  main's baseline `c2cf95ba…` (`~/mtg/tuner-work/cause-graph/impact/life-links/dump-51108327/`,
  `verdict-mine-51108327.txt`): numbers, card basics, link facts and link values of the
  other families, lanes and need pages on both boards none; "nothing the tuner reads
  moved". The kit dumps no life link yet: the family's own census is its proof. CI's
  checks on that head pass (the whole mtg-utils suite 16,421 passed, deck-forge 3,023).

