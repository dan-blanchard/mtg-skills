# Lines read wrongly that no row could open (slice open-shapes)

The owner's decision 218: a card known to be read wrongly does not count as read until it is fixed. The eleventh
stack opened 73 lines by rows; its review found what no row could reach. Two extensions of `links/opened.py`.

**A Siege whose back is no creature** (twelve cards). Its back's lines gave their figures at every cast of the front,
as if every Siege were defeated (CR 310.12b: only when its last defense counter is removed is it exiled and may then
be cast transformed): Invasion of Kylem 1.38 tokens and 15.4 points, Invasion of Tolvada 1.77 and 13.5. The count the
repo holds (`data/back_faces.json`, `siege`) does NOT cover them: 23 Sieges of one set, each with a creature on the
back, the share of casts with that creature STANDING at the end of an own turn. A creature's stay is inside it; a
sorcery never stands and an enchantment stays longer; card by card its peak runs from .26 to .45. So the backs are
opened by their typed shape (`_uncounted_back`: a Siege in front, and `back_face.way` reads no turning), with the
planeswalkers' word. No figure of the back stands: each was read at more casts than it can have. The front is untouched.

**A row by place, a row for one card.** Phase prints some abilities and modes without words, and a row found its line
by its words: such a row now finds it by its place in phase's own list of the face (`unit.origin`, `unit.index`) and
holds the typed shape it expects there (`holds`: the tags of the line's effects). Where another line stands at the place
nothing is opened and `test_links_open_shapes.py` fails. A row with `only` opens its line on the card that has a face of
that name alone. The key is still phase's whole reading. Seven rows:

| card | line | stands | errs |
|---|---|---|---|
| Breya, Etherium Shaper | the three modes | all | a fact: -4/-4 on one creature is linked as two; no figure rests on it |
| Wild Slash | ferocious | none | .78 events read as always on: HIGH |
| Crumb and Get It | the pump | all | the +2/+2 has no figure: LOW |
| Epic Fight | the fight | all | a part "yours, if aimed at your own" that cannot happen: LOW (HIGH where the tuner counts your own deaths) |
| Cityscape Leveler | unearth | all | its own exile read as a creature of yours lost (.61): LOW |
| Coerced to Kill | "you control enchanted creature" | none | the body gained is a 1/1 and read whole (4.10): HIGH |

`Flaring Pain`, `Control Magic` and the other cards that hold the same abilities read as before.

### BEFORE ANYTHING READS THIS NUMBER

- LOW: the twelve Sieges read their front alone. A back that comes up in some games is worth more than nothing.
- LOW: Coerced to Kill's opposing creature gone (5.78, right) goes out with the body gained: a row takes a family out whole.
- HIGH: nothing this slice adds. Still high and not opened: 66 other two-faced cards whose back is no creature
  (backlog). The prepared spells read at every cast are read at their own line's uses since the slice "prepared
  spells, energy paid as it resolves" (Scheming Silvertongue's row went with it).
- A row holds on every way to cast its card (a kicker, a gift, a spree): the line is found by its place on the card as
  printed. A line opened by its SHAPE is asked again on the way, whose words may settle the shape.
- Invasion of Kaldheim is no longer in the removal row: its damage was on the back. Invasion of Alara keeps its place there
  on its opened back alone: the count of removals a game leaves an opened line out (0 for it, for Invasion of New Phyrexia
  and for Grist, Voracious Larva), and the label "takes another permanent", which reads the card itself, still finds the three.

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
