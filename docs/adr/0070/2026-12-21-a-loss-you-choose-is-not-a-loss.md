## Amendment, 2026-12-21: a loss you choose is not a loss

The readout's removal figures on YOUR side say `"yours"`, a loss, only over the permanents a
card takes of yours WHATEVER YOU CHOOSE, and those you pay for a payoff that waits on it ("you may
[do something]. If you do", "When you do"). What it takes only where you pick your own, or choose
to give one up for nothing that waits on it, is `"yours, if aimed at your own"`: an option, which the value table reads as
0. Before, one link that was no picked target named the whole side a loss, at the best of all
its links: Dead Weight (an Aura you put on an opponent's creature) was charged with your own,
Torch the Tower with the creature a bargain lets you sacrifice, and Bone Splinters' kill, aimed
at your own, stood in for the creature it really costs. Slice chosen-loss; not scored: the
removal number (`impact.impact`) and everything the tuner reads are as they were; the readout
(`deck-tune --values`), its figures by option and plan value's names move.

### The owner's decisions it builds

129 (2026-12-21: the refit first; a fault of principle is fixed before it, so that the new
worths do not learn it; the plan is `drafts/plan-refit-clean.md`, its slice S1). 11 (a symmetric
effect keeps its parts apart). His standing word of 2026-12-01 that a card aimable at your own
permanents stays findable: no link is dropped, the part is named.

### The rule (`labels.taken_from_you(card)`, the one place it is read)

A leave link takes a permanent of yours whatever you choose, in a use the numbers count:

| the link is on | it is a LOSS unless | read from |
|---|---|---|
| either side's permanents (`whose` either) | you pick whose | `targeted`; the permanent an Aura is on (`on_host` on an Aura face); a player you pick (`giver` target or chosen, `one_player`); a target the same instruction already has ("it deals 5 damage to it instead"; `rider` "with the same name") |
| your own (`whose` yours, self) | you can do without it, no "if you do" or "when you do" waits on it (`paid_on_resolution`), and it is not exploit's | `targeted`; `avoidable` (below); a copy of a legendary creature you chose to copy (`route` legend with a `narrowed`); a pump of its own you stop short of its toughness ("{U}: This creature gets +1/-1") |
| the opponents' | never one of yours | `whose` theirs |

- A SYMMETRIC EFFECT (a sweep, an edict on each player) stays a loss whether you may cause it or
  not: it takes yours with theirs, and theirs is counted (Benalish Sleeper's kicker, Ill-Timed
  Explosion's "you may discard two cards. When you do").
- THE COST OF AN ACTIVATION is a loss: a use the numbers count is a use that paid (Cathar
  Commando's "{1}, Sacrifice this creature", Goblin Bombardment).
- A COST PAID AS THE ABILITY RESOLVES is a loss, for the same reason as an activation's: the payoff
  it buys is counted. "You may [do something]. If you do, [effect]": CR 118.12, "The action [do
  something] is a cost, paid when the spell or ability resolves" (the coordinator's ruling G435).
  A MANDATORY "[Do something]. If you do" is a cost too, by 118.12's first form (G442; Mirkwood
  Nurturer's "return up to one other target permanent").
- EXPLOIT IS CHARGED (G442). It means "When this creature enters, you may sacrifice a creature" (CR
  702.110a), and its payoff comes only where you did: a creature "exploits a creature" when its
  controller "sacrifices a creature as that ability resolves" (CR 702.110b). So Fell Stinger and
  Unscrupulous Contractor, the same ability written two ways, read alike.
- A REFLEXIVE "WHEN YOU DO" keeps the loss as an "if you do" does (the coordinator's ruling): by CR
  603.12's own example, Heart-Piercer Manticore's trigger "triggers only when you sacrifice another
  creature due to the original triggered ability", and the numbers count that effect, so every
  counted use gave the creature up. It is no "cost" in 118.12's word, but is paid in the same way.
- A FORCED COST BESIDE AN AIMED KILL is charged ALONE: the two parts are counted each over its own
  links (`families._your_side`), never added to each other.
- An Equipment is on a creature of yours (CR 702.6a), and "Enchant creature you control" says
  whose: their links are `whose` yours, a loss where nothing above frees them (Mortarpod's Germ).

### The new fact (`DeathLink.avoidable`)

Whether its controller may leave it undone in a use the numbers count. `terms.avoidable` reads the
terms record: a "you may" of theirs on it, carried to it or waited on; a payment that is optional,
alternative or one of two; a condition that asks whether they took such a way (`CHOSEN_WAYS`: a
kicker or bargain paid, an evoke cast; never `WasCast`: The Sibsig Ceremony's "if you cast it" is
no way of yours); an "unless" they can pay, but where the payment gives up a permanent of theirs
too (`PERMANENTS_GIVEN`: champion). `deaths._avoidable` adds what the record leaves out: a number of
permanents that can be none ("up to one other target permanent", "any number"), and an additional
cost with another way to pay it. The crosswalk lays both ways of "sacrifice a creature or pay
{3}{B}" flat as two costs, so that choice is read off the face's phase record
(`_cast_with_no_sacrifice`), as `cast_turn` reads its kicker; Lethal Throwdown, whose two ways both
sacrifice a creature, stays a loss. No link code reads a clause's text. `avoidable` is no condition
and no price: `terms.optional`, `may_decline` and every number that reads them are unchanged. It is
no part of what makes two links equal (`compare=False`): two shares of one instruction can read it
apart (Blazing Salvo), and the removal number tells its shares' links apart by equality; over the
whole pool every card builds as many links as before, on each share.

### The second fact (`DeathLink.paid_on_resolution`)

`terms.paid_on_resolution`, a view beside `avoidable`, read from the terms record's waits
(`asked_by`): a TYPED instruction of the same ability waits on the link's instruction with an "if
you do" or a "when you do", and that instruction is mandatory, or an option of yours that gives
something up, "you may" carried to it before the wait counting ("you may pay {3} and sacrifice it.
If you do": Canoptek Wraith). "Gives something up" is drawn once, for both waits (G442). Not read,
and so no loss as before: a wait phase left parked (Whispering Specter's discard); an "if you don't"
or "when you don't" (it asks about no payment); a wait on an option that gives nothing up (Superior
Spider-Man's copy; Gogo, Mysterious Mime's); the optional
and alternative costs of the spell itself (kicker, bargain, casualty, evoke, blitz, emerge), which
have no such wait. No part of equality, as `avoidable` is not; read by `taken_from_you` alone.

### The rules

| CR | its text, and what is read from it |
|---|---|
| 115.1b | "Aura spells are always targeted. An Aura's target is specified by its enchant keyword ability": you pick the permanent an Aura is on. |
| 303.4a | "An Aura spell requires a target, which is defined by its enchant ability." |
| 702.6a | "Attach this permanent to target creature you control": an Equipment's is yours. |
| 118.8b | "Some additional costs are optional." |
| 118.12 | "Some spells, activated abilities, and triggered abilities read, “[Do something]. If [a player] [does, doesn’t, or can’t], [effect].” Or “[A player] may [do something]. If [that player] [does, doesn’t, or can’t], [effect].” The action [do something] is a cost, paid when the spell or ability resolves." |
| 603.12 | a resolving spell or ability may create a triggered ability "that triggers “when [a player] [does or doesn’t]” take that action": the reflexive trigger. |
| 118.9 | an alternative cost is one "its controller may pay rather than paying the spell's mana cost" (emerge, 702.119a; blitz, 702.152a; evoke, 702.74a: "if its evoke cost was paid, its controller sacrifices it"). |
| 702.166a | bargain: "As an additional cost to cast this spell, you may sacrifice an artifact, enchantment, or token." (702.33a kicker, 702.153a casualty: "you may".) |
| 702.110a, 702.82a | exploit: "you may sacrifice a creature"; devour: "you may sacrifice any number of creatures". |
| 702.110b | a creature with exploit "exploits a creature" "when the controller of the exploit ability sacrifices a creature as that ability resolves". |
| 118.12a | "[Do something] unless [a player does something else]" means "[A player may do something else]. If [that player doesn't], [do something]." |
| 702.72a | champion: "sacrifice it unless you exile another [object] you control": one of yours goes either way. |
| 603.5 | a "may" is chosen "when the ability resolves": a trigger counted is no option taken. |
| 704.5j | the legend rule: "that player chooses one of them, and the rest are put into their owners' graveyards". |

Which loss a figure CHARGES is the slice's own reading; no rule says it.

### Built from the shared reads, extended, never cloned

The terms record's deciders, payments, waits and conditions (`terms.avoidable`, a view beside
`optional`); `reads.effect_targets_optional`. `noncreature_impact.permanents_removed` takes `yours=`,
the links its own side counts (`impact.impact`'s `accepts`). `families._aimed` is gone.
`waits.feeds_death` keeps its own reading (the backlog).

### The registry and the coverage words

The removal row gains `parts` (`families._leave_parts`): a plan part of a payoff's aimed kill is
named by the same rule. No unit, word, class or coverage row changes: the rows hold no part name.

### The census

Removal figures before and after
(`~/mtg/tuner-work/cause-graph/impact/chosen-loss/`: `planner/own-base.jsonl`,
`fix/own-final.jsonl`, written by `build/own_links.py`; `fix/counts.py`): 443 nonland cards of the
two played pools move (4.10% of limited's nonland play, 3.42% of Commander and Brawl's), on your side
alone:

- 335 lose the loss (3.37% / 2.51%);
- 65 keep a smaller one, the forced part alone (0.51% / 0.51%);
- 43 keep theirs and show the aimed part beside it (0.22% / 0.40%).

No card gains a loss and no opposing figure moves. On the played pool with lands (`slice-kit census`,
`fix/census-vs-base.txt`) the removal family moves on 356 cards, the second cast on 12 and protection (the
"can't be countered" parts' names) on 2 (Altered Ego; Chandra, Awakened Inferno). No card changes
class (`build/coverage.txt`, taken before the reflexive wait was read; the rows hold no part name).

Four cards that keep the loss by a wait, `"yours"` by the public entry, casts a seen copy x permanents a
cast, limited / Brawl (`build/hand4.txt`); each was named aimed before the wait was read:

| card | yours |
|---|---|
| Vampire Gourmand (an attack trigger) | 0.8713 x 0.9347 = 0.8144 / 0.7530 x 1.0228 = 0.7702 |
| Stockpiling Celebrant | 0.8372 / 0.6539, x 1 |
| Swarm Culler | 0.7885 / 0.5785, x 1 |
| Disciple of Freyalise | 0.5937 / 0.4251, x 1 |

### The hand examples

Casts a seen copy x permanents a cast, limited / Brawl (`planner/hand.py`):

| card | before | after |
|---|---|---|
| Dead Weight (an Aura) | yours 0.6821 / 0.6710 | aimed: 0.8806 x 0.7746 = 0.6821 / 0.8217 x 0.8166 = 0.6710 |
| Torch the Tower (bargain) | yours 0.7808 / 0.6484 | aimed: 0.7808 / 0.6484, x 1 |
| Bring Low (a second arm) | yours 0.7478 / 0.5179 | aimed: 0.7478 / 0.5179, x 1 |
| Aviary Mechanic (a "may") | yours 0.8713 / 0.7530 | aimed: 0.8713 / 0.7530, x 1 |
| Bone Splinters (a forced sacrifice) | yours 0.7905 / 0.6484 | yours 0.7808 / 0.6484, x 1; aimed 0.7905 / 0.6327 |
| Damnation (a sweep) | yours 1.4113 / 0.8214 | the same: 0.6721 x 2.10 / 0.4278 x 1.92 |

Phlage, Titan of Fire's Fury: 1.6120 / 1.2420 to 0.8372 / 0.6539 (the card, sacrificed as it enters).

### Left out

- THE TYPED FACTS CANNOT TELL, left a loss: a creature that meets the card in combat, or deals you
  damage, is an opponent's (Battle-Scarred Goblin, Order of the Mirror, East-Mark Cavalier, No Mercy);
  an activated ability whose effect takes its own card (Displacer Beast; Gandalf, Wandering Wizard,
  who draws three for it); unearth's exile, after the card has died; "return another TARGET creature
  you control" that phase writes as no target (Dour Port-Mage).
- "Exile it instead" of dying (Possessed Skaab, Dauthi Voidwalker) is no loss at all, chosen or not:
  the leave links' reading, not this rule's.
- "Target creature you control" you MUST take (Reckless Rage, Soulstinger) is named aimed, as before:
  you pick it, yet one of yours is taken.

### BEFORE ANYTHING READS THIS NUMBER

1. `"yours"` and `"yours, if aimed at your own"` can now BOTH stand on one card (Bone Splinters):
   two readings of the same side, never added.
2. AN OPTION PHASE LEFT UNREAD IS NOT CHARGED. Old Man Willow's "you may sacrifice another
   creature or a token. When you do" and Whispering Specter's unread payoff keep no loss, though a
   counted use gives the permanent up: high.
3. A cost that can be paid another way is read as if paid the other way, yet the card's casts stay
   those of its printed mana value (Eaten Alive at one mana, not at five): high.
4. A forced cost that takes "an artifact or creature", or "a permanent", is read as a creature, the
   removal number's own reading of your best pick (Improvised Club, Angelic Purge): high.
5. A reader that weighs `"yours"` by the ROLE of the card's links (the value table's row 1b, "a
   sacrifice paid as a cost is 0") has to weigh the links `labels.taken_from_you` admits alone, or
   the aimed kill's share still charges the cost.
6. AN OPTIONAL COST OF CASTING IS NOT CHARGED, though what it buys is counted (kicker, bargain,
   casualty, evoke, blitz, emerge: about 100 cards, 1.56% of limited's nonland play, 0.86% of
   Commander and Brawl's; Make Disappear's copy 0.55 spells, Troublemaker Ouphe's artifact 0.19
   permanents): HIGH. So is "sacrifice any number, draw that many" (God-Eternal Bontu 0.69 cards,
   Pitiless Carnage 0.70, Angelic Aberration 0.59 tokens).
7. "THE PAYOFF IT BUYS IS COUNTED" is false for some charged cards, which have no other figure but
   the body: ten (Comet Crawler, Rhovanion Rampager, Temur Sabertooth, Mirkwood Nurturer, Infernal
   Captor, Mindleech Ghoul among them; about 0.10% / 0.02%): LOW.

## Merged (2026-12-22)

- The merge gate on `3a429eb80` (on main `559d34ca4`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 9888; death 6254, labels (link facts under a label only) 1258, leave 9888; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1186; protection 2 cards, 9 cells (gained a figure 2, lost a figure 1); removal 1186 cards, 7734 cells (changed word 1, gained a figure 1186, lost a figure 881, moved 232); second cast 19 cards, 131 cells (gained a figure 19, lost a figure 18, moved 1); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (eb0cf8f20f26)
- CI's checks (run the way CI sees the machine): 9 suites done, 22910 tests passed (19887, 3023); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 58.0% (6,461), the land drop 0.3% (33), partly 36.1% (4,020), unread 5.6% (628), other 0.0% (0)
  - nonland, play-weighted: covered 63.5%, the land drop 1.8%, partly 30.1%, unread 4.6%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- A first gate on this head was thrown out: its frozen copy had been switched to another branch in the middle of the dump (the source stamp caught it); this is the second, whole, in a copy nothing else used. Reviewed by drafts/review-chosen-loss.md: eight figures by hand within 0.1%.
