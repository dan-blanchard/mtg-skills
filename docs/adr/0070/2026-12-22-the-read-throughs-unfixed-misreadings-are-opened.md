## Amendment, 2026-12-23: the read-through's unfixed misreadings are opened

**Why.** The owner's rule (2026-12-22, decision 218): a card on which the read-through found a real misreading does not count as read until it is fixed. The read-through's first tenth (800 of limited's cards that counted as read: ten readers compared each card's text and rulings with what the code says it does, and independent judges gave a verdict on every report) found real misreadings on 126 lines of 121 cards, 15% of the cards read (155 judged rows: a line judged twice, or with two faults, is one line). The five slices merged with this one fix 44 of those lines. The rest are opened here, so the meter stops counting them and no number rests on a line known to be read too well.

**What is built.** 73 rows of `data/open_lines.json` on 71 cards (92 rows in the file), one row an ability, written by a tool from the judges' verdict files and a table of decisions (both outside the repo: the coordinator's rulings G659, G660 and G664, the last after the slice's own independent review). No code changes: `opened.py` reads the rows as before. A row marks its line OPEN on the meter whatever stands.

**What stands.** A figure stands unless it reads the card BETTER than it is, is on the wrong side, or has no known direction.

1. **A family the judges did not fault keeps its figure** (10 rows): Static Prison's exile (its energy learned as left over does not); Felonious Rage's and Grim Javelineer's pump (the token and the card read at every cast do not); Rubble Rouser's damage (its mana, read without the graveyard card each use asks, does not); Food Fight's and Burning Anger's damage to a player (their removal read a kill of any size for a small counted amount: gone); Morgul-Knife Wound's -3/-0 (its exile, which the creature's controller can pay off, does not).
2. **Every figure stands** (50 rows). Most are floors: a part with no reading, or an amount read as one where the truth is one or more in the ordinary case (a creature's power: Warstorm Surge, Pyrotechnic Performer; a count that holds the card itself: Arabella, Abandoned Doll; X explores read as one: Jadelight Spelunker). An understated price stands rather than no price. A charge on your own side that is too high, with nothing faulted on the opponents' side, reads the card worse than it is and stands (Righteous Fury). A wrong FACT on a link is a misreading though the figure is right (Surgical Suite // Hospital Room, Herd Heirloom, Back for More: a side the rules exclude): the facts are what the labels and fit read. Six rows are NOT floors: a spell or an enters trigger whose damage is a count keeps "a kill of any size" for now, the ceiling, on a provisional count per cast (Triumphant Chomp, Thunder Salvo, Warmaker Gunship, Pyretic Rebirth, Stalactite Stalker, Master the Way).
3. **No number** (13 rows): Ayara, Widow of the Realm's sacrifice, Borborygmos and Fblthp's library ability, Expedited Inheritance, Expressive Firedancer, Goldnight Castigator, Ob Nixilis Reignited's emblem, Scientist Supreme of A.I.M., Split the Party, Stensia Masquerade, Thorin, Mountain-king, Unassuming Sage, and the two makers on a second draw of a turn (Emrakul's Messenger, Mischievous Mystic): a token's count and its body's points are one reading and go together.

**What moves on limited** (a seen copy): 39 figures on 24 cards go to nothing; no other figure moves. Creatures removed: Morgul-Knife Wound .76, Thorin .79, Split the Party 1.03, Food Fight .76, Burning Anger .39; a loss of yours no longer charged on Borborygmos and Fblthp (.73) and Ayara (.26). Creature tokens: Emrakul's Messenger and Mischievous Mystic 1.39, Improbable Alliance 1.56, Felonious Rage .78, with 11 to 14 points of their bodies (Felonious Rage 6.3). Points of a boost: Unassuming Sage 3.58, Rakish Heir 1.82, Expressive Firedancer 1.19.

**Sisters.** A row is keyed on the ability alone, so three rows open four more cards that hold the same ability and the same misreading: Improbable Alliance, Rakish Heir, Araña, Heart of the Spider and Leader's Talent.

### BEFORE ANYTHING READS THIS NUMBER

- An opened line reads LOW by its whole worth where its figures are taken out, and as before the read-through where they stand; either way its card is not counted as read.
- Morgul-Knife Wound, Split the Party and Thorin, Mountain-king read NO removal now, though each is an answer of a kind: the tuner's count of a deck's removal does not see them until their slices read them.
- The six counted-size kills stand at the CEILING. A count per copy seen settles them (the backlog).
- NOT OPENED, and still counted as read: twelve Sieges whose back is no creature give the back's figures as if the Siege were always defeated (Invasion of Kylem 15.4 points of token bodies, Invasion of Tolvada 13.5); a typed shape can open them (the next slice). Coerced to Kill's taken body (4.10 for a creature its Aura makes a 1/1) sits on a line every such Aura shares. Breya, Etherium Shaper, Wild Slash, Crumb and Get It and Epic Fight (phase gives the ability no description to key a row on), Cityscape Leveler (unearth is a keyword with no unit), Scheming Silvertongue // Sign in Blood (six cards hold the ability and read it rightly).
- This is the first tenth of the read-through. The other nine tenths were read on the night of the merge (5,116 cards, 1,733
  reports); what their judges find wrong is opened by the next stack.

## Merged (2026-12-23)

- The merge gate on `046a117cfc8178ab78b87e34a323fadd2f83e3ef` (on main `1445cfdde`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 4 cards; events on 8 cards; removal_row on 6 cards; theirs on 10 cards; yours on 42 cards; need pages (Commander board): 0 in order, 0 in values, 638 needs on one side only; need pages (Historic Brawl board): 0 in order, 0 in values, 380 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 4, events 8, gained 547, mana 1, removal_row 6, theirs 10, yours 42
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 8117; boost 99, death 30, draw 8103, leave 29; loose or errored: 0
  - LINK VALUES: cards differing 597; draw 553, mana 1, removal 45; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 896; arrivals 7 cards, 15 cells (changed word 4, moved 3); boosts 106 cards, 492 cells (changed word 23, gained a figure 79, lost a figure 4, moved 2); card draw 565 cards, 1647 cells (changed status 311, changed word 176, gained a figure 11, lost a figure 158, moved 383); creature body 22 cards, 66 cells (moved 22); creature tokens' bodies 4 cards, 12 cells (lost a figure 4); effect events 5 cards, 15 cells (lost a figure 5); life 99 cards, 383 cells (gained a figure 73, lost a figure 31, moved 25); mana 4 cards, 21 cells (changed word 1, lost a figure 3, moved 1); mill 75 cards, 201 cells (changed word 8, gained a figure 67); protection 2 cards, 27 cells (moved 2); removal 48 cards, 199 cells (changed word 10, lost a figure 38, moved 8); second cast 10 cards, 33 cells (gained a figure 5, lost a figure 2, moved 4); taps 1 cards, 6 cells (moved 1); tokens 4 cards, 12 cells (lost a figure 4); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 638; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 380; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - source stamp: equal (4e88d6fde47b)
- CI's checks (run the way CI sees the machine): 9 suites done, 25726 tests passed (22248, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 69.3% (7,724), the land drop 0.4% (41), partly 26.7% (2,975), unread 3.6% (402), other 0.0% (0)
  - READ (nonland): 73.2% of play (7,765 of 11,142 cards)
  - PRICED (nonland): 59.1% of play (6,013 of 11,142 cards)
  - OWED (nonland): 0.2% of play (42 of 11,142 cards)
  - READ (lands): 87.0% of play (515 of 726 cards)
  - PRICED (lands): 81.2% of play (454 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.6% of play (5,524 of 6,832 cards)
  - limited: PRICED (nonland): 75.9% of play (4,295 of 6,832 cards)
  - limited: OWED (nonland): 0.2% of play (14 of 6,832 cards)
  - limited: READ (lands): 89.7% of play (308 of 394 cards)
  - limited: PRICED (lands): 84.1% of play (283 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 77 cards changed class (0.46% of play weight); covered +0 (0.00%), -77 (0.46%)
  - lands: 2 cards changed class (0.03% of play weight); covered +0 (0.00%), -2 (0.03%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Merged with five other slices of the eleventh stack, scored once: no deck's swaps change. Limited's meter goes from 92.7% to 91.6% of play read, since a line known to be misread no longer counts (decision 218).
