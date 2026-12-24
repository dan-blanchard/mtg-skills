# Damage to a battle, and a word beside a figure

Five mends a review of the word slices asked for.

**Damage to a battle is nobody's loss.** A Siege whose last defense counter goes is exiled, and its controller may cast
its other face for nothing (CR 310.12b): an opponent loses nothing by it and you gain by your own. So damage that may hit
"any target" or "creature, planeswalker, or battle" reads its planeswalker part alone, on both sides
(`noncreature_impact.NO_LOSS`, a zero answer). It also ends a double count: Plasma Bolt, Brimstone Volley and Galvanic
Blast added the planeswalker's share and the battle's, one damage. The `defense` block of `data/loyalty_in_decks.json`
stays as counted and is read by nothing. Destroying, exiling or bouncing a battle is as it was.

**A sweep is no alternative.** Damage to "each creature and each planeswalker" hits both, so its planeswalker part is a
count of its own (Temporal Firestorm, Corpse Explosion). Damage that reaches ONE thing kills a creature or a
planeswalker, never both, with two exceptions: two instructions aimed apart are two counts ("2 damage to target opponent
or planeswalker and 2 damage to up to one target creature", Ravager of the Fells), and damage divided among targets may
take both (Arc Lightning), which is still read as one or the other.

**A word beside a figure leaves its line open.** The meter let any figure of the answering family speak for the whole
effect, and so hid the half nobody reads: your own creature's death in the fight whose kill is read (Agatha's Champion),
the planeswalker beside the creature that X damage hits, the haste beside the hexproof of Swiftfoot Boots. Now a link
that carries only a word leaves its effect open, unless

- the word is an answer already (a zero answer, a word of the closed list, a 0 the number came to, a price), or
- another family's figure carries the effect, by a closed list (the amendment "who carries whom"): the removal number
  a shrink, a theft the haste it gives, the protection number the hexproof beside a pump, and the few others named there.

Four words that were answers all along are filed as such: a blink that is read on the other side, a size that is the
card's own body's (Nighthowler), a protective rider, the attach of a token read as worn (U.S.Agent). A land that gives
itself up for the one it finds (Brokers Hideout) says "no extra land", as a fetch land does. No number moves by this. On
limited 97 lines of 90 cards open (.212 of the copies in a deck): by play, the nonland cards read whole go from 94.4 to
93.6%, the lands stay at 98.8.

**A pump of the creatures of a player you choose** (How to Start a Riot) reads the row counted on spells that name your
own, which left it out: a quick pass (PA.7), as yours, HIGH.

### BEFORE ANYTHING READS THIS NUMBER

- Whether another family's figure really holds the effect is judged by family, not by card. Doubted and left read (31
  cards, .073): a Role or an Equipment beside the creature that comes with it (Twisted Sewer-Witch), a creature that comes
  with haste (Push // Pull), the cards a look puts into the graveyard (Shadow Prophecy). Doubted and opened (23, .049): a
  blink of either side whose other half is tempo (Getaway Glamer), an Equipment moved to another creature (Zack Fair).
- A sweep that destroys, exiles or returns creatures AND other permanents still calls the other part an alternative
  (`counted_links_of_the_removal_number`: Death Begets Life .161 enchantments, Ruinous Ultimatum; 19 limited cards).
  Mended by the amendment "who carries whom".
