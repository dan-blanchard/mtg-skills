# The counts of batch 3: land types, dungeons, doors, copies and backs (2026-12-24)

Five things the numbers held at a stated figure are counted in limited's games. Each was
counted twice, by two people apart. Limited is measured; Brawl and Commander carry it.
Four of the five are read here; the backs nobody had counted are another slice.

- **Basic land types among your lands** (CR 305.6; `board_counts.json`, `basic_types`).
  UNIT: one game's own turn, how many of the five types your lands have at its end. A set
  with lands of several types beside a plain one, and a card that asks for them in the
  decks that played it, each has its own row (`askers`, by the sets a card is in); a card
  without a row reads the plain sets'. Before, a card read the colours of its deck, two,
  on every turn. Meria's Outrider deals 2.11 a seen copy (1.39 before), Herd Migration
  makes 1.67 Beasts (1.05). A body sized by the types, a cost and a removal's size read
  the same row by turn (`how_many.basic_types`). A deck in hand still answers with its
  own colours.
- **A dungeon completed** (CR 309.7; `turn_counts.json`, `dungeon`). UNIT: one own turn,
  whether you have completed one by its start and by its end, from the one set that has
  dungeons. A card that ventures itself reads the row of creatures that venture once, any
  other the average row; combat sees the start's share and six tenths of the turn's rise.
  Before, four rooms at seven tenths each. Cloister Gargoyle's flying and +3/+0 are worth
  .64 (1.38), Gloom Stalker's double strike .16 (.94), Nadaar's anthem .45 (.96), and
  Precipitous Drop is a -2/-2 whose -5/-5 comes in 12 of 100 uses, not 70: .57 creatures
  (.68). LOW in a deck built to venture. A card that gives the initiative keeps the stated
  step: nobody counted the Undercity.
- **Which door of a Room is cast** (CR 709.5d; `back_faces.json`, `door_first`). UNIT: one
  cast of a Room whose doors cost differently, in the one set that has them: 78 of 100 cast
  the cheaper door, 22 the dearer. Before, the cheaper was always the one cast. Now each
  door opens both ways: as the Room comes on the casts it is the half of, and on the rest on
  the turn its price is paid (CR 709.5e), as before. Each counted Room reads its OWN share
  (`by_room`, 23 Rooms; G758), from 18 of 100 casts (Defiled Crypt) to 98 (Charred Foyer); a
  Room nobody counted reads the pooled 78. Glassworks kills .68 (.72 before), Unholy Annex
  draws 1.53 cards (2.74 before), for it is mostly cast for the Demon, and a dearer door
  mostly gains (Weight Room manifests .34, .27 before). Two doors of one price are not
  counted: the left one is read as the one cast.
- **Another copy of the card in your library** (`kinds_in_decks.json`, `named`). UNIT: one
  look of one game: the copies left as a card looks for its own name, at its first look, its
  second and its third. Three rows, one for each kind of line that was counted: a trigger
  that takes every copy (Gathering Throng: 1.54 copies, .12 at a second look), a trigger
  that takes one (Tempest Hawk: one is left in .89, .51, .16, .05 and .01 of the looks, the fifth and
  later in one), an ability
  paid for (Magitek Infantry: .98, .95, .81). Before, .7 for the first copy and .7 once more
  for each further one. A line's looks are its own uses, each at the share of the look it is
  on the mean. Gathering Throng finds 1.23 cards a seen copy (.56 before), Magitek Infantry
  .50 copies (.36), Tempest Hawk .36 cards (.29). A look beside, read by nothing and checked
  by nobody (`impact/counts3-d/truth.py`), has the games find 1.28, .53 and .57 for a copy drawn. A
  Hawk drawn or found finds .37 there, as here; the rest is what the found Hawks find in
  turn, unread. In a singleton deck (CR 903.5b) such a line finds
  nothing, a zero answer, save on a card a deck may hold any number of, which carries
  limited's shares.

## Before anything reads these numbers

- A dungeon named by the card (Acererak's Tomb of Annihilation) is not "a dungeon".
- Eccentric Apprentice's one-turn 1/1 flier is still unread, with its word.
- Not on the types' row yet: Gaea's Might (a trick reads its own row), Zar Ojanen's
  "toughness less than", Bortuk Bonerattle's "mana value at most", Sphinx of Clear Skies.
- The door opened second still opens less often than in the games where it was not cast: a
  Room is held to stay as other permanents do, Auras among them (backlog).
- A copy found is not read as a card that finds in its turn, and a search for ANOTHER card's
  name keeps the condition value: whether a deck holds that card is counted, and unread.
