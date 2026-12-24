# Your own creature in a fight, and a pump of all your creatures (2026-12-24, slice words-k)

Two effects that counted as read and were read wrongly. Both now read a count of their own: two programs that did not know of
each other agree on it (ruling G751; `impact/run-counts-4/`, `impact/rederive-counts-4/notes.md`).

## Your own creature in the fight your card starts

Both creatures of a fight deal damage (CR 701.14a). The kill had a figure; your own creature's death had a word.

- **The unit**: creatures of yours lost on the turn of the cast, a cast, MORE than on a cast of a spell where only yours deals
  damage (a bite of the same speed, turn and board). It is a loss, a part of its own beside the kill, and nothing is taken off
  the kill for it. A copy seen loses as many of them as it makes casts of that kill; never the kill itself times anything.
- **Who reads what** (`data/own_fighter.json`, `links/fight_impact.py`): an instant that gives your fighter no toughness .231; one
  that gives it only when cast in your main phase .156; a sorcery that gives it some, always or at times, .070; four toughness or
  more nothing, and it says so (counted on +10; below that stated); a creature the spell itself returned .32.
- **Read without a count of their own** (quick pass, FI.1 and FI.2): an instant that always gives toughness, at .156, which way it errs
  is not known; a sorcery that gives none, at .070, LOW. Stated: an Aura or an Equipment that starts the fight as it arrives, at the
  sorcery's; one mode of a modal spell, its whole figure, for no modal spell was counted. Brawl and Commander: their own casts, the loss
  carried.
- **What keeps its word**: an arriving creature's own fight (one fixed body, not your best), a fight an ability starts, a Siege's,
  an instant whose toughness waits on another condition, a fighter that may become indestructible, one that gets something the tree
  does not say.
- The filed deaths of the returned creature hold its EARLIER death that turn; .32 is counted where it could not have one.

## A spell that pumps every creature of yours for the turn

Such a spell read the figures of a pump on ONE creature, times the creatures it reaches that attack: .88 on limited, held at 1. A
card that makes a whole team bigger read as a trick on one attacker.

- **The unit** is the one of the rows that stood: a copy seen; opposing creatures removed, your creatures kept, the opponent's life
  points; more than on a matched quiet turn. The rows are read ONCE a cast. The attackers are in the count, so no creature reached and
  no share of attackers stands beside them (`trick_impact._of_all`; the rows `ALL|...` of `data/trick_inputs.json`).
- **Who reads what**: an instant .207 removed and 1.672 life points; a sorcery .132 and 1.740; "attacking creatures get" .166 and
  1.405; five power or more the row counted on +10/+10, .142 and 2.044. Your creatures kept go by the toughness given, a cast: an
  instant that gives none LOSES .220 of them, one toughness keeps .075, two or more .398; a sorcery -.123 and .104. Pooled, that
  figure was like no card.
- **Quick pass** (PA.1 to PA.6): +1 power reads the common row, HIGH, none was counted; a toughness one card was counted on; the
  attackers' row (two cards); the +10 row (one card); the life of a lifelink given to all stays ONE creature's, LOW; infect given to all
  loses no life point (CR 702.90b), its poison is unread. One mode of a modal spell reads the row whole as its option.
- **A keyword given to all beside the raise**, kicked or not, is in the row already and adds nothing. A kicked RAISE keeps its word. Beside
  indestructible or hexproof no creature kept is read here: that is the protection number's.
- **What keeps its reading**: one creature or two, a kind of creature, all but one, everyone's creatures, toughness alone, an X or
  counted amount, a keyword alone, a pump an ability starts. The reach stands for those alone (Q2.7).
- **Which way it errs**: the life points LOW, by .5 to 1.1 a cast against the same decks' turns with the card held. That second
  comparison is not read: it would have to be read for every pump at once.

## BEFORE ANYTHING READS THESE NUMBERS

- A trick on ONE creature errs LOW too, and by another amount: a pump of all and a plain trick compare with that in mind.
- Your creatures kept is NEGATIVE for a pump that gives no toughness, and rests on one card for +2 of an instant and +1 of a sorcery.
- The kill and your own loss in a fight are never netted; no worth stands on either here.
- The figure of a modal card is a mode's at its share, or, where a card pays for more than one mode, the best of each part: Borrowed Grace's
  creatures killed are one mode's and its creatures kept the other's.

## What moved

63 of limited's 7,226 cards, the same 63 on Brawl's board: 26 fights (Chelonian Tackle is the 27th and says it loses nothing) and 37
pumps of all, two of them with their flashback (`impact/words-k/moved.tsv`, `figs-brawl.tsv`). No kill moved. The tuner reads none of
these figures. How to Start a Riot, "creatures target player controls", is read as aimed at yourself, though the count left it out;
Heroic Reinforcements and Hire a Crew read the raise alone, their tokens' own attack is the token number's.
