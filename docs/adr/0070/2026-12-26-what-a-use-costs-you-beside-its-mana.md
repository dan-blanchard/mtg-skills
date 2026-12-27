# What a use costs you beside its mana (2026-12-26)

Twenty-two lines of limited's most played cards where the judges found a price too high, too low or left out.
Each was read on the card and its rule first and worked by hand; the figures are limited's, per seen copy.

**A price and what it buys at one number of uses.** Exploit is a "may" (CR 702.110a), paid as often as the exploit
is counted (Infernal Captor .65 to .46 creatures); a card seen before the payment is decided (Reno and Rude); a
land that needs threshold goes as often as its effect comes (Barbarian Ring: one land, one shot). Where NOTHING a
payment buys has a number there is no reading to hold it to, and the line's own log does (Bound by Moonsilver .82
to .18 permanents).

**A kicker, a bargain, "or pay {4}", an emerge are paid as often as the card's own casts paid them.** The logs tell
it: by the mana spent that turn where the payment saves mana, else by a permanent gone that a like turn keeps.
Fifteen cards are counted (`data/ways_given.json`, `given_up`; the method note "How often a card's casts gave a
permanent of yours up"), a share of ALL their casts, and on limited the way that pays stands at that share, with
its price and all it buys: Torch the Tower is bargained on .29 of its casts, so its third damage, its scry and its
sacrifice all are (.52 permanents given up a copy to .25). A permanent is given with the lands there too, to cast a
second spell: Stir Up Trouble .24 to .53, Lash of the Balrog .18 to .42; and Treasures and Spawn pay for an emerge
before the lands do: Twisted Riddlekeeper .53 to .30.

A card nobody counted keeps a stated reading that says which way it errs by the counted ones: given in place of
mana on the turns short of the lands (HIGH for an emerge, LOW for a choice of costs); for a larger removal where
the smaller one does not kill (CR 702.33a; HIGH for a kicker, LOW for a bargain), `even` where nobody counts the
smaller size (Chocobo Kick .83 to .41 lands); the counted mean, .51, where a bargain takes mana off. The creature an
emerge takes is worth less than a fresh one: said, not weighed.

**A permanent of your choice is the least you have of the kinds the card allows, on every board** (`links/picks.py`;
this takes the place of the reading of a creature every time, and of an "unless" of your own as declined). While a land
or a token may go, no creature does: Smokestack 1.85 of yours to none on Commander, Possessed Portal 5.04 to none,
Korvold 1.02 to none, a handed "sacrifice a permanent" (Lunarch Mantle, held to the .50 uses a copy of its log). Where
lands and tokens are barred a creature goes as often as no artifact, enchantment or planeswalker is there on that board
and turn, never none: Doom Foretold 1.69 to .13. A line that asks turn after turn runs the lesser ones down, and says
LOW. A part of all you have (half, all but some, a pile: Pox Plague, Balancing Act), a type somebody names (World
Queller) and the one permanent aimed at ("its controller may sacrifice it": Star Athlete) take creatures as before.

**In limited the counted share decides, on both sides** (`data/ways_given.json`, `picked`; the method note "What a player
gives up who may choose among kinds of permanent"): a card's own casts, else its kind's mean. Of the opponents', a
creature is .30 of any permanent (Earth-Cult Elemental .23, annihilator .35 to .45, CR 702.86a), .56 of a nonland one,
.91 where tokens are barred too, .79 of an artifact or creature; of yours .22 of any and .28 of a creature or a land,
a land for .70 and .72. The kind's mean is read only where the giver must: who may decline keeps the quarter (Rakdos,
Patron of Chaos). Off limited the opponents' pick stays a creature a quarter of the time (`Board.victim_creature`).

**An "unless you pay" of your own is paid when it can be** (CR 118.12a), on every board: the discard is made on the
share counted on the card's own casts, Rush of Inspiration .24 and Waterbending Lesson .62 (its {2} is seldom there
beside its own four mana), else on the ladder's .30. "Unless you discard" beside a permanent (Possessed Portal) gives up
the permanent. A permanent of yours given for nothing (Tragedy Feaster, Bebop & Rocksteady) stands among your payments
by what goes.

What the tuner reads of it is order alone: no signal, job, preset, removal row or wipe row moved, and no card came to or
left a need page. Among the first 60 of the pages that want creatures sacrificed, Possessed Portal stood on 246
commanders' pages on Commander and stands on none, Smokestack on 163 and on 3, Doom Foretold on 132 and on none.

A token the card's own trigger brought pays first, at even odds that it is still there (Skullport Merchant; on
limited Namazu Trader's Treasure and Baron Bertram Graywater's 1/1 too, for "another creature or artifact").

**A discard "unless"** is made as often as its own condition is counted (Splitskin Doll .505, Chart a Course .205):
the average board's chance, so LOW for a deck built round the card, and it says so. A condition nobody counts keeps its discard:
those left are rare ones (Oblivious Bookworm), and reading them the other way round made the card too good.

**A hand given up for a few cards** ("you may discard your hand. If you do, draw two cards") is the mean of the
counted hands smaller than what it draws; a wheel of seven takes the hand there is (ruling 7). Two offers are
counted on their own: Vaultguard Trooper's is taken .63 of the time and Byway Barterer's .56, by the cards drawn,
with .65 and .76 cards given at each. The .32 and .34 a discard shows miss the empty hands and stay in the file as
the least it can be.

**Mana a Saga's later chapter adds** comes as your main phase begins, wanted or not (CR 505.4): the share of any
extra mana of that turn, no ritual's. Burn, Burn, Tree and Fern .98 to .27, The Bath Song .93 to .34.

**A cost that taps a creature of a kind** asks that one is there (Dungeon Descent's legendary creature: .46 to .18).

**Said, with why there is no figure**: cards exiled from your graveyard, a forage, creatures tapped for a flashback.

## BEFORE ANYTHING READS THIS NUMBER

- The counted shares are limited's, and of those fifteen cards: a paid way there holds how often, not when.
- Those told by a permanent gone (Torch the Tower, Vayne's Treachery and the like) are LOW by a ninth to a fifth: one
  made and given within the turn is not seen.
- Vaultguard Trooper's and Byway Barterer's counts are ceilings (they ask what else a deck holds), and our own
  reading of their conditions lies below: .28 and .61 cards for the .45 and .76 their logs would give.
- The counted picks are of a player with a creature there; they fall with the lands that player has (Earth-Cult
  Elemental .46 at three, .08 at eight or more), and the mean is read at every turn.
- Two rates here are the ladder's, not counts: `sometimes` for a discard you may pay off that nobody counted, `even` for a smaller
  removal of unknown size and for a token still being there.
- Boards other than limited have no own casts, so what is given in place of mana has no figure there, and says so.
