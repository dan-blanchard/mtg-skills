### A save paid for, a mode, a group and a granted ward (batch B9, second half, first part)

### Merged (2026-12-22)

Census of the fix round against the branch before it, played pool: limited protection gains 9 (Fog Bank, Diamond
Weapon, Crystal Barricade, Tajic, Frodo, the Lion, Bear, Hyena and Snake Umbras), loses the 7 group saves of part of
your creatures, and moves Earth Kingdom Protectors (0.996 to 0.905); Wintermoor Commander barely. Boosts move on 21
cards by the kind cap alone (Yoshimaru 0.172 to 0.157; Mirkwood Spider UP, 0.116 to 0.121). Brawl: protection alone.
No other family. KNOWN FAULT: Frodo, Determined Hero (2.853) is HIGH: phase drops "During your turn".

The first half read a save an ability brings where it asks mana alone, an instant that saves one creature, and
a ward printed on the card. Five words are read now, each by the reading its free or single sister already has.
All QUICK PASS, points of win chance, rows B9.7 to B9.11 of `data/quick_pass.json`.

- **A save that gives something up (B9.7).** Row B9.2's reading (half a round, on the opponent's turn, at the
  share of the mana there), on the turns there is something to give: another creature by the board's spread
  (`Board.untapped_others`), a card at the board's one condition value, a land or the source itself always. A
  source that gives ITSELF up (`ProtectionLink.gives_itself`: Selfless Spirit) saves once: each turn is read on
  the copies that have not used it, and it is never among the creatures saved. WHAT IS GIVEN UP is its own
  family's cost (creatures of yours, cards given up) and is never taken off here; "yours, kept by a save" beside
  the points says how many uses the figure stands for. Such a save never reads more than the same one free. HIGH where
  the cost names a token or a Food (Prosperity Tycoon, Wicked Wolf, Gyome), read as "another creature"; LOW for a
  free save of the card ITSELF (Yahenni, Undying Partisan) on the round it arrives, which reads nothing (no mana went
  anywhere: the slice `own-turns`); a free save of another creature (Sylvan Safekeeper) reads that round.
- **A mode (B9.8).** The instant that has the mode alone, at its full number (CR 700.2a; decision 122: an option
  is never divided). Two options of one choice are never added: the larger counts (Restoration Magic).
- **A save of all your creatures (B9.9)** reads the one-creature instant's figure, as a pump of all reads one.
  HIGH for Everybody Lives! (the opponents' creatures are saved too). A save of PART of your creatures (a group
  narrowed on its boost link: Inspiring Call, Mutational Advantage, Silkguard, Smuggler's Surprise, And They Shall
  Know No Fear; a save from a quality alone: Veil of Summer; a save of no creature: Skyshroud Blessing) stays unread.
- **An adventure's or an omen's instant (B9.10)** (CR 716.3, 721.3) reads the one-creature instant's figure at
  the casts of its card.
- **A granted mana ward (B9.11).** The grants' reading at the printed ward's share of aimed casts lost
  (`data/ward_share.json`), carried by decision 13 as a marked reading. An Aura on an artifact stays unread.
- A pick narrowed to a KIND a file counts (`boost_impact.pick_kind`: Rattlechains, Earth Kingdom Protectors) is
  read by rows B9.1 to B9.3 and B9.7 at the chance one is there. That chance is never above the chance of that many
  creatures of any kind on the turn (G503), in every family that reads a counted kind (limited).
- **Hexproof on you, from a static** (CR 702.11c) is a LEARNED line (kind `your-hexproof`, group "Limits the
  opponent"): no play data counts what is aimed at a player.

### The second part: a shield, an armor

Read by the lasting keyword's own readings (slices P1 and P2), stated or measured as those are:

- **All damage, or all combat damage, prevented to the card itself** (CR 615.1; Fog Bank, Diamond Weapon): a
  `prevent_damage` link on `self` from a static replacement with nothing named beside it
  (`protection.whole_shield`), stopping what it prevents. By hand on limited and Brawl: Fog Bank 1.663 / 1.498,
  Diamond Weapon 1.281 / 0.704.
- **All noncombat damage prevented to your OTHER creatures** (Crystal Barricade): the grants' group reading on the
  aimed and sweep damage causes.
- **Umbra armor on an Aura's creature** (CR 702.89a; Lion Umbra): the Aura's grant, spent by the first destruction
  it stops. The bearer is the board's average creature, though Lion Umbra asks a modified one (HIGH), as the boost
  number reads it. LOW: an Aura is read as lost, not held, when no creature is out (Lion Umbra 2.50 to 2.12 on
  limited, before the share of grants delivered). A second hand agrees on both Umbras it worked, Crystal Barricade,
  Tajic and the Safekeeper (within 2%).

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a save whose use costs more than it keeps is counted like any other; a land given up a turn (Sylvan
  Safekeeper); a mode's and an adventure's save, read as if every cast took it; the chance of "another Ally" (capped at any
  other creature's, still over the counted chance of a second Ally: the slice `own-kinds`); a granted ward's opponents pay as they would a printed one.
- LOW: a group's save (a sweep or a combat takes more than one); an artifact or a token serves as what is given
  up; the own turn of every held save; an activation that asks no mana, on your own turn.
- THE COST'S PACE: the removal number counts the creatures such an ability gives up at a sacrifice outlet's own
  pace (Vanguard of the Rose 0.863 a seen copy), where the save it is read for needs 0.08 (its "kept by a
  save"). A reader that sets the cost against the points must take the second.
- NOTHING: a save paid in life or by a card of a kind (Adanto Vanguard, Soul of Windgrace), or by tapping another
  creature; protection or hexproof from a quality; armor under a condition the tree does not type (Dog Umbra:
  armor for yours, a lock for theirs, two options of one card); other shields on a bearer; a save on a back
  creature (Cecil, Venat, Yiazmat, Belligerent Regisaur: a front that is no creature has no stay for the save to
  lengthen, so the hazard and its start want a ruling); a pick among ATTACKING creatures (Old Hob, Ulrich's Kindred); a conditional mode (Efflorescence); shroud or protection for you.
