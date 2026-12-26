# An event that waits for a creature type of yours, on Brawl and Commander (2026-12-25)

"Whenever an Angel you control dies" was read at the average deck's share of Angels wherever a card is
played. On limited that is the ruling: decks there are pooled, and what a deck built round the type does more
is fit's. On Brawl and Commander the share is that of the cards all their decks play, one creature in thirty
for a Zombie, and a card that waits for a type is played in that type's deck: Bishop of Wings read .02 Spirits
a game. No file counts how much of a type such a deck holds.

**The ruling (G800; the owner's answer of 2026-11-30 on a count of a tribe).** On a board that counts no
type, an event that waits for a creature type of YOURS reads **half of your creatures' events**
(`how_often.half_of`; the one stated half, `mana_impact.TRIBE_SHARE`, which already stood for "for each Elf
you control"): their deaths, attacks and hits, what enters, and what is cast. Where the counted share is more,
that stands (an outlaw's five types, Allies). The sheet says "half your creatures, stated" in place of the
average deck's words.

- **Each side by itself.** An opponent's creature of the type stays at the counted share, so "another Cleric
  dies" adds half of yours and a small part of theirs (`how_often.asked_sides`). One condition value on both
  sides would have given Wirewood Hivemaster 3.9 Insects: .7 of every creature spell of four players. It
  reads .86: .52 for half of your nontoken creatures, .34 for the Elves of three opponents.
- **"Nontoken" takes its own share beside it** (`Event.nontoken`), and so does a spell of the type cast: no
  token is cast. On limited such a row counts the type's tokens too, HIGH as before.
- **Several types on one line are one kind**: "another Angel or Cleric" is half of your creatures, not all.
- **A change to what spells of a type cost** counts the same casts as a trigger on them (G731), so it
  follows: Goblin Warchief saves .41 mana where it saved .06.
- **What a boost reaches is no event.** A lord's group keeps its share (G466, G471), and so does a boost of
  one turn on an attack ("whenever a Dragon you control attacks, it gains double strike"), which is read by
  the uses of its delivery and never by the type.

By hand (`impact/mend-labels-57/hand.py`: the turns a copy is out times all your creatures' events times one
half), bodies a game on Commander:

| card | before | now | by hand |
|---|---|---|---|
| Bishop of Wings | .02 | .39 | .39 |
| Prowess of the Fair | .11 | .56 | .56 |
| Uugguu, the Omniplasm | .02 | .59 | 2 x .29 |
| Siege Veteran | .04 | .29 | .29 |
| Mordor Trebuchet | .06 | .48 | .48 |
| Headless Rider | .52 | .60 | .31 its own death + .29 |
| Rotlung Reanimator | .66 | .76 | .26 its own + .36 + .14 theirs |
| Lathliss, Dragon Queen | .07 | .30 | .30 |

## Before anything reads this number

- STATED, not counted: a deck of the type may hold far more than half (HIGH for a card played for one other
  line). Commander's own step counts it.
- HIGH for a type hardly any creature card has: nobody plays half Eggs (Atla Palani, Nest Tender .12 to .45
  creatures put) or Illusions (Minn, Wily Illusionist .07 to .35). Their decks' own makers bring them, and a card's
  own tokens are read already. How many cards of a type there are would tell; a threshold was not typed in.
- LOW: "artifact creature" and other kinds that are no creature type keep the average deck's share (The
  Master, Gallifrey's End: one creature in eleven). A type no file counts (Myr, Kobold) keeps the ladder's
  step for its casts, and so does "whenever you sacrifice an Eldrazi".
- A card of another type's commander reads the same number: that it does nothing there is fit's.
- An "another" trigger with no line for its own death (Diregraf Captain) keeps that death among the half:
  HIGH, by half of it, .1 to .25 a game (a "this creature or another" is read net of it).
- LOW: "you may" triggers a rule holds back to one use (Pantlaza's discover) do not read their event's rate.
- LOW by a sixth, the one card that fell: Vrestin, Menoptra Leader's own Insects are read net of the half.
