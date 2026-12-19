## Amendment, 2026-12-19: the quick pass: locked and blanked creatures

Pacifism was unread: no family had a link for a creature kept from attacking or blocking, or
blanked (its abilities removed). A new family `locks` (`links/locks.py`, `LockLink`) records,
for each static a card holds that restricts another creature's attacks or blocks, or removes
its abilities, what is restricted, whom, how it is held, and its condition; its number
`links/lock_impact.py` (`creatures_locked`) counts EVENTS per seen copy in four units never
added. Nothing the tuner reads reads it (`labels`, the lanes and `deaths.py` are untouched;
whether the removal lanes should ever see a lock is the owner's question, batch A6's S1).

### The owner's decisions it builds

67 (events first, as taps), 88 (the coordinator's quick-pass readings, marked QUICK PASS),
13 (a borrowed figure is unsized: a group's reach, a tax and a condition stay out), 14 (own
timing, carried worth on Brawl and Commander), 25 (a part's status its worst input's), "keep
own-target uses" (an Aura aimable at either side keeps both sides in its link), G231.2 (an
Aura lock reads the Aura's own turns out, stated), G314 (a recipient the tree does not give is
out).

### The facts (`LockLink`)

`what` (attack, block, both, abilities), `rule`, `held` (`attached`: an Aura's creature;
`static`: a group while the card stays), `who` / `side` / `one_player` / `types` / `creature` /
`narrowed` (by `taps._object_facts`), `condition` (the static's own condition tag), `tax`
(`crosswalk.protection._taxes_attacks_on_you`), `stolen` (`taps._stolen`), `back_face`, and the
use facts by name (`boosts._with_use_facts`).

### The units and the rules

KEPT FROM ATTACKING, KEPT FROM BLOCKING, BLANKED (opposing creatures), TURNS LOCKED (turns an
attached lock holds an opposing creature). "Can't attack or block" is one event counted in two
units: two facts of one event, as a tap and the untap step it keeps down are two in the taps
family, never added.

```
rules-lookup --rules-file /Users/danblanchard/repos/mtg-skills/rules-lawyer/comprehensive-rules-20260619.txt, 2026-12-19 (verbatim, shortened only where marked)
508.1c. The active player checks each creature they control to see whether it's affected by any restrictions (effects that say a creature can't attack, or that it can't attack unless some condition is met). If any restrictions are being disobeyed, the declaration of attackers is illegal.
509.1b. The defending player checks each creature they control to see whether it's affected by any restrictions (effects that say a creature can't block, or that it can't block unless some condition is met). If any restrictions are being disobeyed, the declaration of blockers is illegal. ...
613.1f. Layer 6: Ability-adding effects, keyword counters, ability-removing effects, and effects that say an object can't have an ability are applied.
```

### The formula

An ATTACHED lock (an Aura's static on its creature), per seen copy: events =
`impact.cast_by(mv, board, stays) x Board.timed_takes((("theirs", P),), nm, 1)` (one event a
cast, held for a target, as `impact.timed` reads an Aura's effect on its creature and as the taps
family reads an Aura's tap), in each unit its `what` names; TURNS LOCKED =
`impact.turns_out(mv, board, stays, 1)`. `P` = `Board.opponents` (1 for one player's board), `nm`
= `Board.names(narrowed)`. A card's part: `impact.sum_by_ability` over its links. Status: STATED
on limited, QUICK PASS on Brawl and Commander. Unsized with a word: a creature of yours
(`OWN_LOCK`; an either side's Aura leaves it beside its sized part), each side's (`SYMMETRIC`), an
unread side or object, a noncreature, another player's choice, a tax (`TAX`), a condition
(`CONDITION`), a group's lasting lock (`GROUP_STATIC`), a creature card's attached lock (bestow,
`BESTOW`), a stolen creature (`STOLEN`), a back face, an unread narrowing.

### Built from the shared reads, extended, never cloned

`reads.iter_static_defs`, `static_mode_tag`, `ability_cost`, `memo_on`; `taps._object_facts`
and `taps._stolen`; `boosts._with_use_facts`; `life._unit_way`; `deaths.ability_key`;
`crosswalk.protection._taxes_attacks_on_you`; the number on `impact.cast_by`, `turns_out`,
`stays_as`, `printed_value`, `sum_by_ability` and the `Board`'s `timed_takes`, `names`,
`reads`.

### The registry and the coverage words

`Family("locks", label="locks")` after mill, units `KEPT_FROM_ATTACKING`, `KEPT_FROM_BLOCKING`,
`BLANKED`, `TURNS_LOCKED`; a link's coverage value is its events (`lock_impact.link_value`).

### The census

PREDICTED (the planner's `slice-kit census b80f45d5a <head> --played`): only `locks` moves, 85
PLAYED cards hold a lock link (66 with play weight; one land, Glacial Chasm, unsized); the whole card
data 174 (89 sized on limited), 53 NONLAND cards gain a part
on limited (0.686% of nonland play weight): blanked 27, kept from attacking 25, kept from blocking
22, turns locked 53. Whole-card what-if: 27 NONLAND cards to covered (0.276% of nonland play
weight), none lost; LANDS 0.

### Hand values

`impact/quick-pass/locks/hand.py` (no call of the new code): Pacifism 0.82996 attack and block,
2.33439 turns (limited); Unable to Scream 0.88057 blanked; Faith's Fetters 0.68881 / 0.57926 /
0.64529 on limited, Brawl, Commander.

### Left out

A one-shot's conferred lock or blank (the generic events family counts "target creature can't
block this turn"; "loses all abilities until end of turn" stays open), a group's lasting lock,
a tax, a condition, "its activated abilities can't be activated", goad, the set body beside a
blank.

### BEFORE ANYTHING READS THIS NUMBER

1. EVENTS, NO WORTH: a locked creature is still on the battlefield; what it would have done is
   not read.
2. An either side's Aura is counted on the opponents' side; aimed at your own creature it reads
   the same events: an upper end. (An Aura that also boosts its bearer, the Vows, is unsized
   since the fix round: "an attachment that boosts its bearer: read as yours".)
3. Every Aura lock is held for a target (the timed one-shot rule).
4. TURNS LOCKED reads the Aura's own stay (the noncreature permanents' stay, stated, G231.2); a
   lock that ends itself (Heliod's Punishment's task counters) reads the full stay: HIGH.
5. A set body beside a blank (Unable to Scream's 0/2, Kenrith's Transformation's 3/3 Elk) is
   read by no number: LOW; a blank that leaves the creature able to attack is never counted
   kept from attacking.
6. Brawl and Commander are QUICK PASS (own timing; the arrival and stay inputs carried).
7. The lanes are not switched; nothing the tuner reads reads this number.
8. A one-shot's lock builds no link here: when the generic events family merges it keeps
   counting those units (a unit a family reads leaves it by itself; none of its IN kinds becomes
   this family's).

9. TURNS LOCKED reads a generic noncreature permanent's stay (on Brawl and Commander the board's
   carried curve), not an Aura's, which leaves with its bearer: HIGH for every Aura.
10. On Commander a "can't attack you" lock (Spectral Grasp, the Vows) still attacks the other
    opponents (CR 802.1, 508.1b): HIGH there.
11. Enchant restrictions are not read ("Enchant creature without flying": Trapped in the Tower's
    narrowing unread, HIGH), and an "Enchant permanent" Aura (Faith's Fetters, Bound in Gold,
    Intercessor's Arrest, Petrify and kin) reads every cast as a creature event, its noncreature
    casts not netted: HIGH.
12. Clawing Torment's X/1s killed by its -1/-1 are counted in removal too and also as kept from
    blocking (partly one event twice); Minimus Containment's and Sugar Coat's blank is the removal
    number's event and is unsized here since the fix round (item 2).

### Fix round 1 (G338: the review said FIX FIRST)

What changed, each keyed on the typed tree or an existing link fact, never text or a name:
1. An attached lock on a card whose own Aura also boosts its bearer (a positive `boosts` link, held
   attached, on the bearer: Vow of Duty, Vow of Lightning) is unsized, word "an attachment that boosts its
   bearer: read as yours" (`BOOSTS_BEARER`). The two statics are two units of the card, so the key is
   the card's boosts link, not the lock's unit. A steal by designation (Fealty to the Realm,
   `ChangeControllerToDesignation`) is `taps._stolen`'s read extended: it reads `STOLEN`. The census
   shows no taps card moves.
2. A blank on a card with a `deaths` leave link on its host that ends a creature (Minimus
   Containment's Treasure, Sugar Coat's Food: the sacrifice the static grants) is unsized, word "a blank
   that also ends it being a creature: the removal number's" (`ENDS_CREATURE`). The static's own type
   change cannot tell them apart (Imprisoned in the Moon also sets a land type), so the key is the
   removal family's public link (`deaths.leave_links`, `on_host`); Imprisoned in the Moon, which has
   none, keeps its blanked figure.
3. An Aura the opponent can pay to destroy (an activated, opponent-only `Destroy` of the Aura itself:
   Detention Vortex) reads the existing opponent-decides word. Heliod's Punishment (ends itself by its
   own counters) is unchanged.
4. A "can't attack you" group static binds the opponents' creatures alone (CR 506.2, 508.1a: the
   creatures that may attack are the active player's): side theirs, so its word is the group
   static's (never `SYMMETRIC`); a tax is worded as a tax before the side (Nils, Discipline Enforcer);
   a lock on lands (Toxicrene) reads "a lock on lands, not creatures" (`LANDS_LOCKED`). Words only: no
   figure and no coverage class moves by this item.

THE RECOUNT (`impact/quick-pass/locks/fix1-predict.txt`, by the builder's `predict.py`; PREDICTED, the
gate confirms): 24 NONLAND cards to covered (0.266% of nonland play weight), three fewer than the
27 before: the two Vows (item 1) and Minimus Containment (item 2, covered by its blank alone); none
lost; lands 0. Cards with a sized part on limited: 46 (0.609%, was 53 and 0.686%): blanked 24,
kept from attacking 21, kept from blocking 21, turns locked 46. Cards that move in the census
(`fix1-moved.txt`): item 1: Vow of Duty, Vow of Lightning, Fealty to the Realm; item 2: Minimus
Containment, Sugar Coat; item 3: Detention Vortex; item 4 (words only):
Combat Calligrapher, Eriette of the Charmed Apple, Nils, Queen Mother Ramonda, Rite of the Raging
Storm, Sandwurm Convergence, Storm, Windrider, Toxicrene.

### Fix round 2 (G343: the verification said NOT VERIFIED on Utter Insignificance)

What changed: Utter Insignificance stays a creature and its exile is a SEPARATE paid ability
("{2}{C}: Exile enchanted creature", delivery `activated`), so it keeps its lock figure (blanked
0.82996, turns locked 2.33439 on limited). The "removal's event" guard of item 2 now keys on a host
leave link the same static GRANTS (its delivery starts with `granted`), which still takes out Minimus
Containment, Sugar Coat and the unplayed In Too Deep. The word of item 1 says "an attachment" (Copper
Carapace is an Equipment). The boost guard is per card on purpose: one Aura's boost and its lock are
separate units of the same attachment (G343). Tests: an Utter Insignificance row and a Clawing Torment
row (a shrink on the bearer is no boost of yours), pinned by mutation (`fix2-mutations.txt`). THE
RECOUNT by the round-1 script: unchanged, 24 NONLAND cards to covered (0.266% of nonland play
weight): Utter Insignificance enters the sized cards but not the 24, since its Flash line stays
unread (coverage `partly`, before and after). Census against `55f806dce`: Utter Insignificance's
two limited parts return; the Vows move only by the word.

Decision 82 spoke of the generic events family; a named family that reads a static as events
follows decision 67's precedent (taps' Aura lock).

## Merged (2026-12-19)

- The merge gate on `d6c64296cafa0e3a6401bb65ba0a45da55d4a681` (on main `efcce05de`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10917; boost 10917, protection 2; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 803; boosts 225 cards, 579 cells (changed status 5, changed word 128, gained a figure 120, lost a figure 24, moved 9); cost changes 255 cards, 183 cells (changed word 255, gained a figure 61); locks 187 cards, 690 cells (changed word 96, gained a figure 91); mana 67 cards, 201 cells (changed status 5, changed word 67, gained a figure 62, moved 5); protection 2 cards, 16 cells (changed word 1, gained a figure 1, lost a figure 1); removal 72 cards, 186 cells (changed status 2, changed word 7, gained a figure 70, lost a figure 1, moved 2); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (af5c859aef2a)
- CI's checks (run the way CI sees the machine): 9 suites done, 23096 tests passed (19618, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 58.0% (6,461), the land drop 0.3% (33), partly 36.1% (4,020), unread 5.6% (628), other 0.0% (0)
  - nonland, play-weighted: covered 63.5%, the land drop 1.8%, partly 30.1%, unread 4.6%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 133 cards changed class (1.58% of play weight); covered +109 (1.24%), -1 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Merged as one of five batches stacked on main efcce05de (own-cost cuts, one-shot mana and sweeps, prowess and the counter verbs, the locks family, counted boosts), reviewed as a stack (review-stack3: VERIFIED after one test fix), gated once on d6c64296c: nothing the tuner reads moved, so no scoring run.
