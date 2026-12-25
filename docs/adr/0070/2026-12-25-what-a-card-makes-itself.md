# What a card makes itself belongs to the group and the amount its own lines name (2026-12-25)

A count of the average deck's permanents holds none of the card's own tokens. Where a line of the card asks
for a kind that another line of it makes, the average deck's share stood alone (the coordinator's ruling
G770 (2)).

**One reader.** `token_counts.own_tokens(card, kind, board, turn)` answers how many creature tokens of a kind
the card's own lines have made and that stand beside it on an own turn, for each copy out then: made at the
turn and as often as the token count reads them (`impact.body_worth`), staying as a made token stays, counted on
the copies still out. A line that comes once is asked of the copies it came for; a chapter of the copies that came
so many turns before. A token made on the very turn is there where its line comes no later in the turn
(`token_counts.moment`). A predefined token that is no creature (a Food, a Clue) stands until it is used, at the
counted share of made ones used, spread evenly over the turns the game has left (stated).

**A group** (`boost_impact.group_reach`): the card, its own tokens at their own size, the share of the others.
Sandstorm Salvager .23 to .48 counters, Triceraton Commander .12 to 1.58 points. A static on a group already read
its own tokens on their stay (`boost_impact._own_tokens`) and is not read twice. **Haste** by a static is one
attack of each token the card's lines make before you attack: Howlsquad Heavy .06 to .90 life.

**An amount** (`how_many.levels_of`, asked with the link that counts): the average deck's number and its own
beside it. Horn of Gondor 1.29 to 1.82 Humans, Welcome to Sweettooth .76 to 1.34 counters, Of Herbs and Stewed
Rabbit's Halflings one for each of its two Foods. An amount of life you would LOSE for each Treasure of your own keeps its
word: its player uses them first.

**Mana for each creature of a type** (the coordinator's G786): one rule for the six limited cards that make it (Elvish
Archdruid, Priest of Titania, Muerra, Trash Tactician, Howlsquad Heavy, The Notary Hobbits, Avengers: Under Siege): the
card itself where it is one, the type's counted share of the others in the sets that ask for it, its own tokens, and on
"the battlefield" the opponent's creatures at the share too. Brawl and Commander count no type: half of your creatures
stays there, or the card and its own tokens where they are more.

**Beside made tokens.** A creature its own line TURNS INTO the kind for good (`token_counts.turned_into`: Beorn the
Fierce's Bears) counts in the group's static, one a use, each an average creature (.10 to 5.4 points). A permanent spell
that copies itself as it is cast has a second of itself beside it (CR 608.3f): Brass Knuckles' "two or more Equipment",
1.07 to 3.9 points. "As long as you control a <kind>" on a boost asks the card's own too. A "{T}: Add" a static hands
to a kind the card makes is each such permanent's on every own turn, no more one tap a game: Path of Annihilation's
Spawns 1.17 to 2.1 mana that had a use, Night of the Sweets' Revenge's Food .24 to .53.

**An event its own line brings** (`fed.py`): "whenever a creature card leaves your graveyard" is set off by the card's
own line that takes one out (Along the Crooked Way .91 to 3.7 points); "each opponent discards a card" is the opponents'
own discard; a land its own line made a creature with haste is tapped for mana on every own turn (Badgermole Cub .26 to
1.07 mana that had a use). Thriving Skyclaw's .16 counters stay: how often its three energy pay an attack is counted.

**Who asks.** A use that waits out summoning sickness (CR 302.6) is no newcomer's: the tokens are those of the copies
that came on an earlier turn. A chapter is asked of the Sagas that came so many turns before (CR 715.2b), and what the
chapters before it made is three where they say three. What ONE resolution makes before it goes on ("create X Fractals,
then put X counters on each Fractal") is that use's number: Jadzi, Steward of Fate .22 to 3.9 counters.

**A loop is followed once** (G756): a line that counts what it makes itself reads its earlier uses at the number
they have without its own, and what feeds a maker's event is left out. Horn of Gondor makes 2.1 Humans a use so read,
beside 3.55 in the logs: the ruled reading, LOW for a card that is all loop.

## Before anything reads this number

- LOW: a token copying a creature nobody knows, one an option of a choice makes, one made as the card dies, one of
  another face of the card; the tap of a token that copies its maker (The Notary Hobbits' two each make mana too).
- HIGH: a boost of tokens is priced by the house's band step, as every boost is: a 2/2 made 4/4 rises two bands (3.8
  points a turn), by the two sizes' own rents 1.9 (Summon: Knights of Round 1.5 to 8.3).
- Removal whose size counts such things reads one turn for all its uses, ONE at least (Smaug the Magnificent as before).
- A must-attack token reads as any of its size: the attacks its player would not choose are taken as blocked (stated).
- HIGH: a Spawn kept to tap and given up at last is read as both; they are options (G748 (3)), and the mana family
  adds its lines.
