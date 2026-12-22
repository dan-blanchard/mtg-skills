# A permanent that becomes a creature (batch BB, third part; QUICK PASS rows BF.1 to BF.3)

`links/animated.py` reads, by the tree's typed shape, a card of one face whose body is not the
one it prints, in front of `back_face.presence` in the registry's body row.

- FOR GOOD, for mana (BF.1): an activated ability whose cost holds mana alone (`Mana`,
  `Waterbend`), whose `GenericEffect` with no end adds the type Creature to the card (its size
  set, granted as a characteristic-defining ability, or printed, plus the +1/+1 counters the same
  ability lays); or a static that does so while the card holds counters its own ability lays for
  mana (War Balloon: three at {1}, so 3 mana). Each own turn it is what it is anyway (a crewed
  body, CR 702.122a, or nothing) plus the share of copies that have paid times what the
  creature's rents bring over that, never below 0. The paid curve is BB.1's, carried. The mana is
  its own negative figure ("waking's mana", a mana that had a use), never added.
- ON OTHERS' TURNS (BF.2): Midnight Mangler reads defender's rents, or on the turns it can be
  crewed the whole body less the crew's, where that is more.
- A COPY (BF.3): a creature of printed toughness 0 that enters as a copy of a creature reads the
  board's mix of creatures on the turn it is CAST at your average creature's rents, on the share
  of casts with one to copy ("you control": yours alone; "an opponent controls": theirs alone; else
  either side, each opponent's counted). A copy that always flies reads fliers. A copy that
  sacrifices itself (Phantasmal Image, Flesh Duplicate) reads "sacrifices itself", as a printed
  creature with that text does; one cast for X (Altered Ego) keeps a word; one that gains defender
  or sets its own size is unread.

Figures (limited / Brawl), each equal to the order's and the review's hand figures: Rangers'
Refueler 10.71 / 10.63; Rocketeer Boostbuggy 8.69 / 8.46; Invasion Submersible 5.45 / 5.24;
Ride the Shoopuf and Beorn's Hospitality 2.80 / 4.72; Haunted Screen 3.15 / 4.38; Midnight
Mangler 12.24 / 12.68; Clone 6.97 / 4.59; War Balloon 8.67 / 7.53; Malleable Impostor 7.01 / 3.61.

## BEFORE ANYTHING READS THIS NUMBER

HIGH: the paid curve was counted on double-faced cards; once awake it dies as a creature does,
while the stay used is another permanent's; BF.2's defender takes little off a large body; the creatures
a copy may choose are counted at the end of the cast turn, those cast that turn among them.
LOW: War Balloon's three {1} can be split over turns; a waterbend is charged in full; you copy the best creature there, not the average (about a
quarter low); Haunted Screen makes one of its own seven mana; a copied creature's abilities
are unread; Undercover Operative's shield counter is dropped by the parser and the body claims that
line whole. No card in the tests depends on BF.1's "never below 0" or on BF.2's crewing being
uncertain: both are untested.

Still unread: a creature for one turn that an ability makes, a cost of more than two colours,
copies of anything but a creature; see the backlog.

A copy that adds an ability nobody reads keeps its line open, whatever family counts the copy
(Progenitor Mimic, Copycrook, Pirated Copy, Evil Twin, Mocking Doppelganger, Phantasmal Image).
The census over the played pool against `f6ea323ff`: 13 cards gain a body figure (Ride the
Shoopuf, Beorn's Hospitality, Invasion Submersible and ten copies), and nothing else moves.
Rangers' Refueler, the Boostbuggy, Haunted Screen, War Balloon and Midnight Mangler are not in the
played pool. On Commander a copy of either player's creature counts each of the three opponents'.
