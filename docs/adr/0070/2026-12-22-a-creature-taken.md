## Amendment, 2026-12-22: a creature taken, and a card exiled from their hand

Batch CT's first part. A creature that changes its controller was read by no number (Mind Flayer, Control Magic, Act of Treason), and
"target opponent exiles a card from their hand" (Skullcap Snail) by none beside the discard it equals (Ravenous Rats).

### The owner's decisions it builds

74, 75, 88 (the quick pass, marked), 13 and 14 (parts never added), 61 (one turn is half a round), 159 to 163 (learned lines); the
coordinator's G488 (c): two permanents SWAPPED are learned with "gives you extra effects", their amount the events printed.

### The rules

| rule | what it says here |
|---|---|
| CR 613.1b | layer 2: control-changing effects |
| CR 302.6 | a creature you have not controlled since your turn began can't attack: a theft for a turn needs haste (CR 702.10b) |
| CR 700.4 | "dies" is a graveyard from the battlefield: a creature taken did not die, no death link reads it |

### The facts (`TakeLink`)

`links/takes.py` reads phase's `GainControl` and an Aura's `ChangeController`: how long you hold it (`lasts`), whether it can fight for
you (`fights`: not barred from attacking and blocking, not kept tapped), `hasty`, the size an Aura sets (`left_size`), the narrowing.

### The number (`takes_impact.creatures_taken`)

Four parts per seen copy, never added: opposing creatures taken; THEIR body gone and YOUR body gained, in points (each side's measured
stock, for the share of its turns you hold it); a one-turn theft's single attack, in life points. Rows CT.1 and CT.2.

"Opposing creatures taken" is INFORMATION (the coordinator's G519): the same creature is already in the two point parts (their body
gone, yours gained), which are its worth, and the refit gives the count no column. By `plan-refit-v2.md`'s rule for a new unit, one
card of theirs gone is 9.426 AND the points are "other points": as a unit of its own the theft would be PRICED TWICE. A one-turn theft
also puts its events in that unit (Act of Treason 0.725, beside Mind Flayer's 0.668), though that creature goes home.

| per seen copy | limited: taken, gone, gained, life | Brawl |
|---|---|---|
| Mind Flayer | 0.668, 5.48, 5.02 | 0.468, 4.16, 3.79 |
| Control Magic | 0.684, 5.77, 5.28 | 0.474, 4.11, 3.75 |
| Tractor Beam | 0.684, 5.77, none | 0.474, 4.11, none |
| Possession Engine | 0.612, 5.59, none | 0.469, 4.40, none |
| Act of Treason | 0.725, life 0.58 | 0.546, life 0.43 |

A card exiled from their hand by its owner's choice is a card lost, at the discard's own reading: Skullcap Snail 0.828, as Ravenous Rats.

### The registry and the coverage words

A family "taken" (label "creatures taken"). The tap of a creature the same Aura takes rides with it (N22). Words for the unread: not a
creature alone, a narrowing, an unread duration, a Saga's hold, no haste.

### The census

Base `7a229d11d` against the head, every card of the two pools (14,284, limited board): 99 cards moved. Creatures taken 95; card draw 4
(Skullcap Snail, Unscrupulous Agent, Ruthless Negotiation, Perfect Intimidation); second cast 1 (Ruthless Negotiation); protection 1
(Caught Red-Handed, a counter dodged). No removal or creature-token figure moved. Scripts and output: `impact/again-and-taken/`
(`rows.fix.json`, `cmp.whole.txt`, `takes.json`).

| from, to | cards | limited, played (% of play) |
|---|---|---|
| unread to covered | 11 | 0.055, 0.019 |
| partly to covered | 21 | 0.065, 0.011 |
| unread to partly | 4 | 0.009, 0.002 |
| covered, stays covered | 18 | 0.056, 0.047 |

Whole cards newly covered: **0.120% of limited's play, 0.029% of the played pool** (the order's 0.22% of play counted open lines by
hand). Of 95 cards with a take link 43 are sized (0.261% of limited's play, 0.071% of the played pool). The largest left open:
Grishnákh (0.023, a narrowing), Infernal Captor (0.015, not simply a creature), The Super Hero Civil War (0.012, a Saga), Reptilian
Recruiter, Vodalian Mindsinger.

### Left out

Two creatures returned at once (Run Away Together): the removal number's, which the tuner reads: a scored slice. The rest of batch CT:
`drafts/work-order-again-and-taken.md`, section 4.

### BEFORE ANYTHING READS THIS NUMBER

- LOW: the best creature is taken and not the average one; a one-turn theft is always sent in, its blocker is gone that turn, and a
  sacrifice outlet keeps it from going home.
- HIGH: Duskmourn's Domination (its -3/-0 and lost abilities unread); a Vehicle or a Saga that stops fighting still holds it.
- Kitnap's three stun counters are unread: its body reads as fighting at once: HIGH where no gift was promised.
- NOTHING the tuner reads: the removal number counts no creature taken, so a theft still looks like no removal to it.
- Brawl and Commander: their own cast turns, limited's mix, stocks and attack carried.

### Merged (DATE)
