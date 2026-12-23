## Amendment, 2026-12-23: bodies, bases, copies and tokens the read-through found misread

**Why.** The read-through's first tenth named lines about creature bodies that our links read as saying less than they do (ADR-0070's amendment "the read-through's unfixed misreadings are opened"). Each shape was looked for over limited's whole pool and the played pool by the tree's structure, not only on the card that showed it.

**What is read now, from the tree.**

1. **A condition on the static an effect confers.** "It gets +1/+1. If five or more mana was spent to cast that spell, it also gains double strike": phase writes the condition on the conferred static, and the boost link read only the wrapper's and the trigger's. The nearest condition is now the static's own (as the protection links read it). The pump is read alone and the keyword is a conditional part: Expressive Firedancer, Revelation of Power, Violent Urge, Obsessive Pursuit, Vision Quest, Stolen Vitality. Break of Day (indestructible on 5 or less life) is so read as its plain pump-all, and When We Were Young (lifelink on an artifact and an enchantment) as its plain +2/+2.

   A second effect under a condition of its own that nobody sizes may not show the FIRST effect's figure: its own link reads 0 with the conditional word (`trick_impact.rider`), and the card's totals do not move. Played cards it moves (10): Built to Smash, Cantankerous Captain, Full Bore, Gimli's Fury, Groundswell, Might of the Meek, Pride of Conquerors, Stolen Vitality, Valley Rally, You're Not Alone. In limited's pool and not played (11): Colossal Growth, Deluge Virtuoso, Expressive Firedancer, For the Family, Genemorph Imago, Hazardroot Herbalist, Heroic Charge, Revelation of Power, Strider, Ranger of the North, Team Tactics, Yip Yip!. The coverage meter still files a line with a sized sibling as covered: the backlog.
2. **A damage trigger watches the damage's source.** "Whenever a Vampire you control deals combat damage to a player": the kind stands on `valid_source`. A counter such a trigger places on another creature has no number now, with the word "damage by a creature of a kind": the event's rate was one for any creature of yours (Stensia Masquerade, Vraska, Swarm's Eminence and their kind). A zero answer stands before that word (a body in the top band: The Thing, Ben Grimm, Abomination, Irradiated Brute). A counter such a trigger places on the card's OWN body keeps a number, times the one condition value for a narrowed event (row B4.5): Jocasta, Automaton Avenger (2.82 to 2.18), The Master, Formed Anew (1.32 to 1.06), Francisco, Fowl Marauder (.78 to .46), Faerie Bladecrafter (2.82 to 2.18, played).
3. **A Role you may pay for.** "You may pay {2}. If you do, create a Sorcerer Role token": the price is on the token's link and the Role has no number, with the word a one-turn boost behind the same price has. Unassuming Sage, Spellbook Vendor (Merry Bards keeps the word it had: that Role's text is unread).
4. **A token has the keywords the next sentence gives it for good.** "Create a 4/4 Dragon. It has flying, lifelink, and ...": phase's `Permanent` grant to the object just made, where the ability makes one kind of token. Dragonbroods' Relic. A turn's grant is not the token's. The Relic's row stays OPENED, with the word "all five colours asked: its uses read high": its {3}{W}{U}{B}{R}{G} asks all five colours, nothing reads that, and it reads .55 Dragons a seen copy where one set's replays count .28 to .32 (PROVISIONAL: TDM alone, the review's script). Tokens, bodies, removal and life are out together (a token's count and its points are one reading); the other families stand.
5. **A base size beside a protective keyword** has the rider's word, as a pump beside hexproof has, and not "no P/T". Water Wings.

**What is opened by its shape** (`opened.py`; the word says what is missing and the card does not count as read):

- "When that creature dies this turn, ..." on a line that names a creature (CR 603.7a: a delayed trigger): how often it dies that turn is in no table, and every family read what follows at every cast. The pump, the removal and the protection of the line stand. Turn Inside Out, Felonious Rage, Grim Javelineer, Burn Away, Desperate Measures and ten more (Xira, the Golden Sting's "when that creature dies" has no "this turn" and is opened with a word that says it does; not played). Not read: a creature the card itself is.
- Another creature's base size set to a counted number (CR 613.4b): no link reads it; every figure of the line stands. (Fractalize, a base size of X plus 1, is not opened, because phase adds the type Creature; it has no link and no word, so it is only unread.) Katara, Water Tribe's Hope, Galion, Elvenking's Butler, Sita Varma, Masked Racer and eight more. A card's own counted base size is its body's.
- A phase trigger by which a body becomes a copy (CR 707.2): what it gains is unread; every family's figure stands but the "becomes a copy" event, which goes (Absorbing Man, Brudiclad, Kimahri, Gogo). Taskmaster, Mercenary Mimic, Absorbing Man, Deepfathom Echo and five more.

Eight rows of `data/open_lines.json` go out by key.

The slice is in the scored stack: the tuner reads `impact.bodies`, and the token count moves on two played cards (Blessed Defiance, Scarblade's Malice, .781 to 0).

### BEFORE ANYTHING READS THIS NUMBER

- LOW: the Relic is opened, so its removal, token and life figures are gone until its colours are read.
- LOW: the keyword a condition gives beside a pump, a base size beside hexproof, a counter placed on a kind's damage, a Role behind a price, and what follows a creature's death this turn all read NOTHING.
- A priced trigger that puts a COUNTER (Oreplate Pangolin, Descendant of Storms, Bushy Bodyguard) is still read as paid every time: HIGH, the slice `use-costs`.
- Miriam, Herd Whisperer's Vehicles stay out of her group and "whenever you attack" stays at one creature's attack rate (Razorkin Hordecaller): both rows stay open (the backlog).

## Merged (2026-12-23)

- The merge gate on `3d80934e61048c1112a76b6dec2b0e97d8231eae` (on main `ae478989f`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 190 cards; events on 8 cards; removal_row on 3 cards; theirs on 6 cards; yours on 9 cards; need pages (Commander board): 311 in order, 316 in values, 0 needs on one side only; need pages (Historic Brawl board): 185 in order, 189 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 190, events 8, mana 38, removal_row 3, theirs 6, yours 9
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 17913; body 2860, boost 52, death 6267, draw 8103, labels (link facts under a label only) 1257, leave 9808, mana 38; loose or errored: 0
  - LINK VALUES: cards differing 214; body 176, mana 38; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1606; arrivals 14 cards, 36 cells (changed word 10, gained a figure 4, lost a figure 4, moved 1); bodies made (no token) 2 cards, 0 cells (changed word 2); boosts 69 cards, 239 cells (changed word 50, gained a figure 9, lost a figure 17, moved 16); card draw 150 cards, 483 cells (changed word 1, gained a figure 138, lost a figure 21, moved 3); cost changes 4 cards, 0 cells (changed word 4); creature body 3 cards, 9 cells (changed status 3, moved 3); creature tokens' bodies 72 cards, 221 cells (changed word 12, gained a figure 6, lost a figure 18, moved 50); creatures taken 1 cards, 9 cells (lost a figure 1); effect events 18 cards, 51 cells (changed word 1, gained a figure 1, lost a figure 14, moved 2); flash ambush 1 cards, 6 cells (moved 1); graveyard 3 cards, 12 cells (gained a figure 1, lost a figure 3); life 889 cards, 2451 cells (changed status 498, changed word 373, gained a figure 17, lost a figure 365, moved 402); mana 38 cards, 114 cells (changed status 7, gained a figure 31, moved 7); mill 36 cards, 108 cells (changed word 2, gained a figure 34, lost a figure 2); protection 1 cards, 0 cells (changed word 1); removal 238 cards, 715 cells (changed word 227, gained a figure 4, lost a figure 209, moved 18); second cast 13 cards, 39 cells (changed word 1, gained a figure 4, lost a figure 5, moved 4); tokens 193 cards, 561 cells (gained a figure 6, lost a figure 18, moved 172); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 311; per-card values changed 316; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 185; per-card values changed 189; commanders' need lists differ False
  - source stamp: equal (26b91b3b750d)
- CI's checks (run the way CI sees the machine): 9 suites done, 26084 tests passed (22606, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 68.8% (7,671), the land drop 0.4% (41), partly 27.0% (3,011), unread 3.8% (419), other 0.0% (0)
  - READ (nonland): 72.9% of play (7,712 of 11,142 cards)
  - PRICED (nonland): 58.8% of play (5,965 of 11,142 cards)
  - OWED (nonland): 0.1% of play (31 of 11,142 cards)
  - READ (lands): 84.5% of play (511 of 726 cards)
  - PRICED (lands): 78.7% of play (453 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.6% of play (5,502 of 6,832 cards)
  - limited: PRICED (nonland): 75.6% of play (4,269 of 6,832 cards)
  - limited: OWED (nonland): 0.0% of play (1 of 6,832 cards)
  - limited: READ (lands): 89.6% of play (306 of 394 cards)
  - limited: PRICED (lands): 86.3% of play (284 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 91 cards changed class (0.54% of play weight); covered +16 (0.11%), -69 (0.42%)
  - lands: 10 cards changed class (3.35% of play weight); covered +5 (0.84%), -9 (3.35%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- stack 12, gate N232
