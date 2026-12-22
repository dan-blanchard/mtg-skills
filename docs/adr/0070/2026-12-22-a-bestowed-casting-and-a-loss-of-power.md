## Amendment, 2026-12-22: a bestowed casting, and a loss of power on their side

The first half of batch B4c of the road to 90%: two rows of `data/quick_pass.json`, both QUICK PASS.

1. **BESTOW (B4.7).** "As you cast this spell, you may choose to cast it bestowed" (CR 702.103a): a card
   with two castings. The body's own figure (its creature casting) stands as it was. The attached line now
   reads what the bestowed casting is worth ABOVE it (`boost_impact._bestowed`): on each own turn the card is
   cast, where your mana pays the bestow cost and you have a creature, the Aura's statics on your average
   creature (the attached reading's stock) and the printed body from the turn that creature leaves
   (CR 702.103f: unattached, it ceases to be bestowed and stays; its target gone as it resolves, it
   resolves as a creature, CR 702.103e and 608.3b), less the body cast that turn, never below 0.
   So the two figures together are the better casting, never both (decisions 156 and 167). Where the answer
   is 0 it is a zero answer with its own word, and it counts the unit on every board (G504 R3), beside the
   word of a keyword the line grants. That 0 is LOW: in MH3, counts only and no result read
   (`impact/last-boosts/review/bestow_all.txt`), the user's own-turn casts of Indebted Spirit are bestowed
   45% of the time (19,019 casts) and of Triton Wavebreaker 59% (5,311), both read 0 on every turn; a choice
   is not a worth, and casts with no creature to enchant are in the base. Above 0: flying, first strike,
   vigilance, double strike or plain +2/+2 given to a creature (Nimbus Naiad 1.12 beside 7.67).
   The keyword's own line is counted on the attached line it unlocks (N11).
2. **A LOSS OF POWER (B4.8).** "Target creature an opponent controls gets -2/-0" (`boost_impact.shrinks`,
   `_shrunk`): what the creature reached is worth less to ITS controller, the band step of a body's measured
   rent on their side, at each use's turn: a whole round until your next turn or under a static, half a round
   until end of turn. One creature, or every one they have.
   An Aura of the same kind whose own ability destroys its creature (`DeathLink.on_host`: Cryoshatter,
   Dwindle) reads nothing: that creature is the removal number's, a zero answer. True where the removal is a
   full kill's (Cryoshatter, Dwindle, Morgul-Knife Wound); for De-evolve (a threshold; removal 0.532) and
   Shattered Ego ({3}{U}{U}; 0.612) the shrink also works until the removal comes, so 0 is LOW there.

Still open, each with its word: a boost by the counters on the Aura or by a count (Nyxborn Hydra, Glyph
Elemental, Nighthowler), a bestow cost of more than mana (Detective's Phoenix), reconfigure, an attached lock
(Trickster's Elk); a shrink under a condition no file answers (Mindwhisker), on each attack until your next
turn (the Tamiyos, Jace), on a creature you take (Duskmourn's Domination); a static on itself by a count.

### BEFORE ANYTHING READS THIS NUMBER

- LOW: your average creature is enchanted, and not the best one; no turn is waited for so as to bestow. The
  bearer's attack on the turn of the cast is unread, as for every attached boost (CR 302.6 binds a new
  creature, not the one enchanted): half a round there would take Mogis's Warhound from 0.289 to 0.78
  (`impact/last-boosts/review/`), about three times the excess now. It waits for the slice `own-turns`.
  The boost's stock is not cut by the bearers gone on the turn of the cast. A shrink reaches their average creature,
  and not the one you would pick; the block it wins you is unread; a creature left at 0 power still reads as a
  small body; of several shrinks in one ability the best is read (Blue Dragon); "those creatures" read as one
  (Sabotage Strategist); "loses flying" beside it is unread (Fear of Falling).
- HIGH: an Aura is never destroyed by itself; any creature of theirs is there to be weakened when the trigger
  resolves, whether it would have fought or not.
- NOTHING: a granted ability with no measured column (mentor, afterlife, "can't be blocked").
- Brawl and Commander: their own turns and creatures, limited's worth carried. The mix of THEIR creatures is
  yours: the same decks.
- Excesses under 0.001 are the rents' unevenness on the first and the last turns, not a reason to bestow;
  they count the card as covered, as a 0 does.

### Merged 2026-12-22

`slice-kit census 174be97a9`, the played pool (11,868 cards): only `boosts` moves, on 16 cards a board (limited
24 cells, 8 gained, none lost; Brawl 23, 7 gained; Commander 24, 8 gained). On limited, points a seen copy:
Waker of Waves 1.96, Mouth of the Storm 1.26, Behold the Unspeakable 1.16, Beyeen Veil 0.55, Nyxborn Unicorn
0.25 to 0.54, Genestealer Locus 0.22 to 0.42, Nebelgast Intruder 0.23; Boon Satyr and Celestial Archon under
0.003. Zero answers: Candletrap, Cryoshatter, De-evolve, Indebted Spirit, Morgul-Knife Wound, Triton
Wavebreaker. The review's fix for the turn of the cast, over all 37,036 cards against the slice's first head:
17 bestow cards and no other (Nimbus Naiad 0.95 to 1.12, Mogis's Warhound 0.143 to 0.289).
