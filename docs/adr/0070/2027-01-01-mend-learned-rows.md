# The learned lines: nothing counted twice, each mode apart, each event where it can happen

A learned line (`learned.learned_lines`) is an amount with no worth of ours: the refit gives it one. A blind reading of 600 cards found
three kinds of fault in those amounts. Every figure below is on limited's board, a seen copy.

**A line whose worth stands in another number is not learned.**

- "Can't block" lowers the body it stands on (`body_presence._blocks_lost`), with or without a condition. It is left out wherever that
  body has a number: Rimrock Knight 2.19 turns, Howlpack Wolf 2.27, 17 cards. "Attacks each combat if able" and "can't block creatures
  with power 2 or greater" stand in no body and stay.
- An Aura that keeps its creature tapped is priced as the body it locks. Both its tap and the static that holds it down are inputs of
  that price (`lock_impact.share_reads`), so both lines go: Bitter Chill's .77 taps and 2.06 steps, 15 cards. A stun counter without an
  Aura prices nothing and stays (Cryogen Relic .38), and so does the one tap of an Aura that locks by other words (Honest Work .80).
- A card with bestow is counted as the better of its two castings. A static of the creature it enchants belongs to the other one, and has
  the zero answer an unblockable one already had: Mogis's Warhound's "enchanted creature attacks each combat".

**An amount says which option it is, and which way a stated share of it errs.**

- `LearnedLine.option` is the option of the link the amount is counted from, not only that of a line that is one as a whole: "tap or
  untap" gives two lines, one an arm, and so do a mode's shield counter and its proliferate. Two modes of one kind are never one sum. Energy
  has no link and takes the option of the instruction that gives it (Inspired Inventor: the first of three).
- `LearnedLine.word` is the word of a stated share, `LearnedKind.host_why` that of a kind that holds nothing on an Aura's one creature.

**An event counts where what it asks for is there.** The line's own log comes first wherever it holds the target.

- A return of "another target artifact" waits for an artifact (Nobody .80 to .50); counters come off where a creature of theirs has one
  (Heartless Act's second mode .82 to .25, stated, LOW in a set of counters); "all suspected creatures are no longer suspected" seldom
  finds one (Absolving Lammasu .70 to .07).
- An Equipment of yours is moved on the turns the average deck has one (`BoostLink.moves_kind`; Raubahn 1.14 to .39, LOW in a deck built
  for it), but where the card makes its own (Blacksmith's Talent) or the line brings it (Magnetic Snuffler).
- A static that doubles triggers or makes blocking hard, of one narrowing of your permanents, counts on the turns one is there: a creature
  with a counter (Michelangelo, Mutant BFF 1.99 to .91), a legendary creature (Annie Joins Up 3.17 to 1.20). What no file counts is there
  at the one condition value, HIGH: Roaming Throne, Echoes of Eternity, Hama Pashar. A card that is one of its kind itself waits for nothing.
- "Can't transform" on an Aura's one creature holds nothing: hardly any creature it is laid on is one that transforms.
- "Untap it" on a trick's own target takes the share a "target tapped creature" is read by, .42: only a tapped permanent can be untapped
  (CR 701.26b). Shore Up .67 to .28, 20 cards; LOW, for its caster picks the moment. An untap of several (Fancy Footwork, Flying Crane
  Technique) counts the creatures an attack has tapped already and takes no second share.

**The untap steps a tap keeps its permanent down are a line of their own.** A stun counter (CR 122.1d) or "it doesn't untap during its
controller's next untap step" is a second effect of the tap: the card showed its figure, the learned line held the tap alone. It is a
second amount of the same kind, its unit apart (`tap_impact.link_parts`): Celestial Regulator .87 taps and .35 steps, Meat Locker .85 and
1.69, 59 cards.

## BEFORE ANYTHING READS THESE NUMBERS

165 of limited's 7,226 cards (`impact/mend-learned-rows/moved.tsv`, 2.9% of its play) and 169 on Brawl and on Commander, in the learned
lines and in `effect events`. No priced number of limited moves. Two cards follow their own event elsewhere: the creature Vampire
Hexmage gives up is paid on the uses with a counter to take alone (.75 to .12 on Brawl, .77 to .34 on Commander), and the protection
number's note on Legolas's Quick Reflexes counts its untap at .42. No signal, lane or preset moves.

A learned line names its kind, not its unit: whoever adds the amounts of the kind "taps" adds permanents tapped and untap steps skipped.

Stated: a trick's target tapped as often as any creature of yours (LOW), a creature of theirs with a counter (LOW in a set of counters),
an Equipment or a kind of yours as often as in the average deck (LOW in a deck built for it), a kind nobody counts at .7 (HIGH).
