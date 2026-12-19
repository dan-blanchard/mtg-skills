## Amendment, 2026-12-18: The parked conjures typed (slice parked-conjure, PC1 + PC2)

phase parks two played clauses that put a card into your own hand by a digital keyword
action: Key to the Archive ("draft a card from ~'s spellbook, then discard a card") and
Vodalian Tide Mage ("conjure a duplicate of that creature into your hand"). The tree now holds
phase's own forms for them (a `misparsed_shapes` row with its retirement canary), so the draws
number of "the digital draws" reads them as it reads phase's own `DraftFromSpellbook` and
`Conjure`. A third, Thoughtsteal Sprites ("Whenever you cast a spell during an opponent's turn,
draft ..."), stays parked: phase drops its turn gate (below). A conjured card's "perpetually gains prismatic"
rider has no phase form; it is MARKED in the recovery stage and put on the owner's no-value list
(N8). One lane read changes with it (below). Scored: card draw moves on 2 cards, and the lanes
move on 7 (listed below).

### The owner's decisions it builds

Decision 70 (a card put into your hand by conjure, draft or seek is one card gained, stated);
decision 71 (a prismatic rider is no value); decision 72 (a perpetual change to other cards
stays unsized); decisions 13 and 25 (status is the worst input). The coordinator's rulings:
(1a) a random or by-name conjure stays parked, as phase's `Conjure` holds only `name` and
`duplicate_of`; and the odd offers 3, 4, 5, 6 (a) (parked / no match, counted), 7 (a) (a
draft counts as the instruction that made the card).

### Rules (as `rules-lookup` printed them in "the digital draws")

| rule | text |
|---|---|
| DD1.1 | a perpetual effect modifies a specific card permanently for the rest of the game, regardless of zone changes |
| DD2.1 | conjure is a keyword action that creates one or more actual cards that were not in the player's deck or sideboard |
| DD3.1 | seek: the game chooses at random a card matching the criteria from the seeking player's library and puts it into that player's hand |
| DD5.1 | spellbook cards are accessed by the conjure or draft keyword actions |
| DD6.1 | draft presents three random cards of a spellbook; the player selects one |

"Prismatic" has no rule in the file: reading its rider as no value is the owner's decision 71,
not a rule.

### Built from the shared reads, extended, never cloned

`clause_grammar.parked_conjure` calls `parked_move_zone` and `parked_discard_count`;
`misparsed_shapes._parked_conjures` (which leaves a clause parked where the words before it name
a gate, `clause_grammar.names_a_gate`, and the trigger's own `condition` and turn `constraint`
carry none: Thoughtsteal Sprites, whose "during an opponent's turn" phase drops, `condition:
null`, `constraint: OncePerTurn`; its draft would read at the rate of any cast of yours, a
figure for another kind of card, decision 13, the coordinator's ruling G262) writes `DraftFromSpellbook` or `_CONJURE_OWN_DUPLICATE`
(a `Conjure` of one duplicate of `ParentTarget`, phase's form) and chains the discard as
`_sub_body` does Merfolk Looter's. `recovery.mark_perpetual_cards` sets
`ConceptNode.no_value = parked_marks.PRISMATIC_RIDER` after a typed conjure or draft in the
same unit. `reads.gains_a_digital_card` (`DIGITAL_GAINS`) lets `self_drawbacks` excuse a discard
beside a digital gain into a hand as beside a draw (a loot is no drawback).

### The registry and the coverage words

No family change. A new no-value key N8 "a conjured card's prismatic rider"
(`ability_classes.NO_VALUE_CLAUSES`); a marked clause is not counted as parked
(`unit_text.parked_clauses` carries the mark as a third entry).

### The census (played pool, base `f49e93e5a` after the rebase)

`slice-kit census f49e93e5a <head> --played`: cells compared 97055, differ 6: card draw only, 2
cards on each board (2 gained, 0 lost). Limited / Brawl / Commander: Key to the Archive 0 ->
0.1636 / 0.1376 / 0.1533 (hand.py: the draft 1, discard 1, filtered at the stated quarter, x
0.95 x cast; not 0.6545, the draft alone); Vodalian Tide Mage 0 -> 0.7954 / 0.6212 / 0.6509;
Thoughtsteal Sprites stays 0.5625 limited (its draft parked). Matches: 2 clauses on 2 cards; PC2
marks 8 cards (Bind to Secrecy, Futurist Spellthief, Grave Choice, Nantuko Slicer, Tome of the
Infinite, Vesuvan Mist, Viconia, Disciple of Rebirth, Warzone Duplicator: "That duplicate
perpetually gains prismatic" is marked as the others are).

### The lanes (the whole bulk; `impact/parked-conjure/lanes-all.txt`)

Lane signals over all 35447 cards, base against head (the quick run): 7 cards change, keys on 6.
Key to the Archive GAINS `self_etb_payload`. LOST `self_drawback`: Chomping Mastasaur ("discard
a card, then seek a nonland card"), Solitary Defiance ("seek two nonland cards, then discard a
card"), Thayan Evokers ("conjure a card named Lightning Bolt into your hand, then discard a
card"), Gravitic Herald ("seek ... You lose 2 life") and Preponderant Pearl ("sacrifice this
artifact. If you do, conjure a card named Flooded Strand into your hand"). Each harm is paid for
by the digital gain in the same instruction chain, as `self_drawbacks` already excuses a harm
beside a `Draw` (Phyrexian Arena, Dusk Legion Zealot: a draw with a life loss beside it; Dark
Confidant, whose card comes by a reveal and not a draw, keeps the key): three are a discard (a rummage or loot), Gravitic Herald's
is a life loss and Preponderant Pearl's a sacrifice. Vodalian Tide Mage
changes only the evidence text of a lane. Syndicate Recruiter does not change; no card gains
`self_drawback`.

### Left out

Perilous Iteration's parked delayed discard and Hamza's "manifest it" are neighbours, not this
slice. Perpetual changes to other cards stay unsized.

### BEFORE ANYTHING READS THIS NUMBER

1. A duplicate conjured counts one card whatever it duplicates.
2. Vodalian Tide Mage's "choose one of those creatures" is phase's `ChooseFromZone` of exile (a
   misparse not fixed here); the `ParentTarget` names the chosen card.
3. Thoughtsteal Sprites' draft stays parked, its number main's 0.5625: phase drops "during an
   opponent's turn", and the draft would read at the rate of any cast of yours (0.9869 limited).
   Typing it with its condition is a backlog line.
4. The random conjures, "the top card of their library", a target, "each of", a lead verb, a
   rider inside the clause and a conjure after a parked instruction stay parked (odd offers
   3 to 6 (a)).

## Merged (2026-12-19)

- The merge gate on `02e576156` (on main `798ebed36`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): lanes on 7 cards.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: gained 2
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 2; draw 2; loose or errored: 0
  - LINK VALUES: cards differing 2; draw 2; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 2; card draw 2 cards, 6 cells (gained a figure 2); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 7 ['Chomping Mastasaur', 'Gravitic Herald', 'Key to the Archive', 'Preponderant Pearl', 'Solitary Defiance', 'Thayan Evokers', 'Vodalian Tide Mage']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (b4913e747040)
- CI's checks (run the way CI sees the machine): 9 suites done, 22145 tests passed (18667, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 44.0% (4,899), the land drop 0.3% (30), partly 47.1% (5,251), unread 8.6% (962), other 0.0% (0)
  - nonland, play-weighted: covered 50.1%, the land drop 1.7%, partly 40.0%, unread 8.2%, other 0.0%
  - lands, cards (726): covered 1.2% (9), the land drop 65.3% (474), partly 29.8% (216), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 0.9%, the land drop 83.0%, partly 13.9%, unread 2.1%, other 0.0%
  - nonland: 5 cards changed class (0.19% of play weight); covered +5 (0.19%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Scored (run N217 against N215): the three precon sets, 0 changed swaps; the Brawl set, 2 lists of 40 (both The Borg Queen): Key to the Archive, its enters draft now typed, reads as one of the commander's lane cards and as a lane upgrade slot, and becomes a cut (the coordinator's G273: the lane read is right by the card's text; the cut is the existing lane-upgrade rule's).
