## Amendment, 2026-12-03: the evening's rulings

The owner's rulings of the evening of 2026-12-03, each put to him by the picker after the
coordinator's own lookups of the rules and cards it rests on (an audit that day found the
coordinator had been deciding mechanics questions from reasoning and other agents' citations:
`~/mtg/tuner-work/cause-graph/drafts/rules-audit-2026-12-03.md`).

- **A card that can enter attacking** (ninjutsu, commander ninjutsu, sneak) weighs its two
  routes like a kicker: the amendment above.
- **Exploit and exert are optional costs**, priced by the ruling on costs. Exploit is "When
  this creature enters, you may sacrifice a creature" (CR 702.110a), and the creature
  "exploits a creature" when its controller "sacrifices a creature as that ability resolves"
  (702.110b): a creature given up, read by the creature supply, which is never empty while
  the exploit creature is on the battlefield (the ruling on Vulturous Aven: "You can sacrifice
  the creature with exploit if it's still on the battlefield. This will cause its other
  ability to trigger."). Exert is "an optional cost to attack" (CR 701.43d: "'You may exert
  [this creature] as it attacks' is an optional cost to attack"; 701.43a: "you choose to have
  it not untap during your next untap step"), read by its halved attack rate, which the
  numbers already do, with no further condition value. For the table step: the card-draw row
  L10c is deleted as a cost with its supply, never as a plain "you may".
- **A vote is read by the vote ruling alone**: the smaller outcome, and in a two-player game
  the card's tie rule (either player alone forces the tie outcome: CR 701.38a, "each player,
  starting with a specified player and proceeding in turn order, chooses one of those
  choices", and the rulings that a player must vote and sees the votes before theirs). It is
  not also "another player decides": no view reads a vote's voters as a decider, and no
  further condition value is taken (Coercive Portal).
- **The use-rate measurement (E43)** may test the costly row fitted without lands' abilities
  as a candidate under the usual bar (a land / nonland split is thereby allowed as a kind for
  that table); the "competes with a spell" model stays information only.
- **A trigger at each upkeep in the token count is held.** By the rules it goes off on every
  player's turn (CR 500.1: "Each of these phases takes place every turn"; 603.2b), where
  `bodies` reads it once a round. Built and reviewed (`overhaul/timing-leftovers`, 2c40ab0b;
  `~/mtg/tuner-work/cause-graph/drafts/review-timing-leftovers.md`), it raised 34 cards two
  times on the two-player boards and four times on Commander's, 22 of them on a trigger whose
  condition `bodies` does not read: those took 652 of the 1,210 top-ten places of the 121
  commander pages and changed 20 swaps (N102). The owner's ruling: hold it until the token
  count reads a trigger's condition and the shared step count no longer counts the card's own
  upkeep on the turn it arrives (it read Koma, Cosmos Serpent 28% / 22% / 11% high); each is
  its own slice, and the count on every player's turn lands on top of them. Until then these
  cards stay under-counted.
- **Karai, Future of the Foot** stays as built: her "If her sneak cost was paid this turn"
  sits on a repeating trigger on her alone of the three cards that carry the condition, and
  one card is under the bar for a reading of its own.
