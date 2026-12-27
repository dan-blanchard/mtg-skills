# How large one use of a line is (2026-12-27)

175 lines on 169 limited cards had a number that found them and gave no size. They were sorted by the reason the number
gave, and each reason mended at the one place that gives it, where a file or the card's own log holds the answer. Figures
are limited's, per copy seen, before and after.

**The size of one use, from the card's own log.** "Draw a card for each other permanent you control with mana value 3 or
greater" is a count no file holds. How often such a line is used was in `own_counts.json`; now how many cards came to the
hand, or how much life was lost or gained, at one use stands beside it (`sizes`, 31 cards; the method note says how it is
counted). The draw and the life numbers read it first, on the board that reads own counts alone; on every other board the
line keeps its word. Keruga, the Macrosage 0 to 1.14 cards; Wisdom of Ages 0 to 2.50; One Ring to Rule Them All 0 to 1.42 life
of theirs; The One Ring 0 to 3.1 life of yours lost. A spell's size is over all its casts, so a mode not chosen is in it
(Season of Loss, Steal the Show), and a use that brought nothing is in every size: a condition of the line, or an empty graveyard, is
not asked of it again (Tymna the Weaver .96 cards, The Creation of Avacyn 1.88 life). On texts that fix the number the counts are right to about a fifth. They want a second
derivation by someone else.

**"That many" of what just happened.** "Discard any number of cards, then draw that many" changes as many cards as its
uses drew, a quarter of a card each (The Elder Dragon War .17). Damage just prevented is a creature's power (New Way
Forward 0 to 1.01 cards). "That much" of a card's own damage is its printed power (CR 510.1a; Cecil, Dark Knight 0 to 3.2 life lost).

**A Vehicle's and a Spacecraft's own boosts.** What pumps the card itself, or puts a counter on it, counts on the turns it
is a creature: crewed (CR 702.122a) or charged, as its body's number reads it. Dreadmobile 0 to .98, Debris Field Crusher 0
to .13. Counters on a noncreature that another of its lines moves on are that line's.

**A copy of more than a creature.** "An artifact or creature you control", "any nonland permanent": where there is a
creature to copy the card is that creature (Waxen Shapethief 0 to 3.6, Clever Impersonator 0 to 5.9). LOW: with none it may
be the artifact.

**What a cost gave up.** "If the modified creature was sacrificed" is asked of what you have, for you pick what you give up;
modified is read as a creature with a counter (CR 700.9; LOW: an Aura or an Equipment does it too). Lethal Throwdown's card
.45 to .26: the logs show .31 to .46 of its casts drawing, the new share is .38. Hellish Sideswipe's .51 to .27, where its log shows
.13 to .20: nearer, and still too many. A card discarded for the cost, and an "instead", are left as they were.

**Total power stays unsized.** "Creatures you control have total power 10 or greater" read from the counted spread of your creatures
and their power gave Finneas, Ace Archer a card on .12 of his attacks; his log shows .37 to .50. Attacks come on better boards than the
turn's mean, and his counters come first. The reading was taken out again, and Stampeding Elk Herd keeps its word.

**Artifacts that come tapped.** As many as the opponent's counted artifacts grow by a turn (Dauntless Dismantler .14).

**Mana for "an instant or sorcery spell or a kicked spell"** has a use where an instant or a sorcery does (Volshe Tideturner .19,
Vodalian Arcanist's).

What stays and why, line by line, is in the slice's `open.tsv`; the shapes are in the backlog.

## BEFORE ANYTHING READS THESE NUMBERS

Every figure above was worked by its builder alone, most by hand only after the code's own had been seen (`hands.tsv` says which);
whoever reviews works a sample again and counts the sizes blind. 50 of limited's 7,226 cards moved
(`impact/unread-shapes-unsized/moved-limited.tsv`), and 12 outside that pool (`moved-played.tsv`). Of 7,238 cards no signal, role, job,
removal a game or leave link changes, on any board, and no theme preset on any of 33,400.

- LOW: Clever Impersonator and its kin (Phyrexian Metamorph, Spark Double) are read as the creature alone; "modified" as a creature
  with a counter.
- HIGH: Hellish Sideswipe's card, .27 where its log shows .13 to .20.
- The sizes were first read from the uses with nothing else logged that turn, then all by the matched difference: chosen after both
  had been seen, for the first picks turns on which a player did nothing else.
- Outside limited nobody worked a figure by hand. There a kind the counted boards do not hold reads none: Gowron, Eager for Battle
  loses the card he draws for a Klingon (.42 on Commander), and Hellish Sideswipe nearly all of its own on Brawl.
