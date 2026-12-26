# What a card makes itself belongs to the group and the amount its own lines name (2026-12-25)

A count of the average deck's permanents holds none of the card's own tokens. Where a line of the card asks
for a kind that another line of it makes, the average deck's share stood alone (the coordinator's ruling
G770 (2)).

**One reader.** `token_counts.own_tokens(card, kind, board, turn)` answers how many creature tokens of a kind
the card's own lines have made and that stand beside it on an own turn, for each copy out then: made at the
turn and as often as the token count reads them (`impact.body_worth`), staying as a made token stays, counted on
the copies still out. A line that comes once is asked of the copies it came for; a chapter of the copies that came
so many turns before (CR 715.3c). A token made on the very turn is there where its line comes no later in the turn
(`token_counts.moment`). A predefined token that is no creature (a Food, a Clue) stands until it is used, at the
counted share of made ones used, spread evenly over the turns the game has left (stated).

**A group** (`boost_impact.group_reach`): the card, its own tokens at their own size, the share of the others.
Sandstorm Salvager .23 to .44 counters, Triceraton Commander .12 to 1.12 points. A static on a group already read
its own tokens on their stay (`boost_impact._own_tokens`) and is not read twice. **Haste** by a static is one
attack of each token the card's lines make before you attack: Howlsquad Heavy .06 to .90 life.

**An amount** (`how_many.levels_of`, asked with the link that counts): the average deck's number and its own
beside it. Horn of Gondor 1.29 to 1.82 Humans, Welcome to Sweettooth .76 to 1.28 counters, Of Herbs and Stewed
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
Spawns 1.17 to 2.0 mana that had a use, Night of the Sweets' Revenge's Food .24 to .39. Each number of them that may
be there has its own use, never their mean, which is none where a turn holds less than half of one (Insidious Roots .15 with its Plants alone; see the review below).

**An event its own line brings** (`fed.py`): "whenever a creature card leaves your graveyard" is set off by the card's
own line that takes one out (Along the Crooked Way .91 to 3.7 points); "each opponent discards a card" is the opponents'
own discard, and any player's sets off "whenever a player discards" (Hostile Investigator .12 to .65 cards); a land its
own line made a creature with haste is tapped for mana on the own turns it stands (Badgermole Cub .26 to .71 mana that
had a use). Thriving Skyclaw's .16 counters stay: how often its three energy pay an attack is counted.

**A type of yours that dies or attacks** (the coordinator's G781; `fed.fed_event`, `boosts.event_read`): a card that asks
for a type is not read as a deck of that type. "Whenever a Goblin you control dies" was once in a game, or each token the
card makes; it is now three parts. (1) The card's own death where its words name it, once, at its body's own rate (CR
700.4, 603.10a: it sees itself die). (2) Your creatures' deaths of each round the card is out, times the type's counted
share in the sets that ask for it (G764), as a type that enters or hits is read; two types ("another Elf or Berserker")
have both shares, "during your turn" and "an attacking Elf" the half that falls on your turn. (3) Its own tokens of the
type, and the creatures its line turns into it for good: as many as stand on that turn, each at a made token's own rate of
leaving. "An Elf you control attacks" is your attackers of the turn (`how_often.ATTACKERS`, `having.attackers_a_turn`)
times the share; "you attack with one or more Elves" a turn with at least one among the attackers (`having.one_attacks`),
never every attack; its own body and tokens attack from the turn after they come (CR 302.6). Limited: Rundvelt Hordemaster
.44 to .29 cards, Xathrid Necromancer 1.14 to .58 Zombies, Omnath, Locus of Rage 1.88 to 1.05 life aimed, Slimefoot, the
Stowaway 1.08 to .10 life, Jenova, Ancient Calamity .51 to .45 cards, Diregraf Captain .80 to .05 life, Hired Claw .86 to
1.03 life, The Earth King 2.8 to 1.2 lands. A kind no file counts, a colour asked by a card of that colour, and a kind
whose own maker's fighting nobody counts (a Vehicle, an Army, a land that is a creature for one turn) keep the reading
they had. The link stays on every such card: only how often it goes off moved.

**A condition its own tokens answer.** "At the beginning of combat, if you control one or more Eggs, sacrifice an Egg, then
create a 3/3" on the card that makes the Eggs (Palani's Hatcher) was once at the one condition value. It now asks each
turn for one of its own that still stands (`token_counts._one_of_its_own`): the combat follows the main phase the card is
cast in, so the first is always there; the second needs the card and the other Egg a turn later, and there is no third.
.52 to 1.03 a copy (1.25 where no Egg ever dies). A line that asks for what it alone makes (Sliver Hive) waits as before.
A price paid with the card's own tokens is a delay, never a chance (the owner's G85), now also where two abilities ask for
the same tokens and the card comes with one for each, and where the ability makes more of what it gives up: Skeletal
Vampire's Bats. No figure of it moves: its uses were not held by that price.

**Who asks.** A use that waits out summoning sickness (CR 302.6) is no newcomer's: the tokens are those of the copies
that came on an earlier turn. A chapter is asked of the Sagas that came so many turns before (CR 715.3c), and what the
chapters before it made is three where they say three. What ONE resolution makes before it goes on ("create X Fractals,
then put X counters on each Fractal") is that use's number: Jadzi, Steward of Fate .22 to 3.9 counters.

**A loop is followed once** (G756): a line that counts what it makes itself reads its earlier uses at the number
they have without its own, and what feeds a maker's event is left out. Horn of Gondor makes 2.1 Humans a use so read,
beside 3.55 in the logs: the ruled reading, LOW for a card that is all loop.

## Before anything reads this number

- Outside limited an EVENT that waits for a type of yours reads half of your creatures since the same evening
  (`2026-12-25-an-event-that-waits-for-a-type-of-yours.md`); a group a boost reaches keeps the played cards' share of
  the type, LOW for a deck built round it. LOW: a type's attackers with haste; an incubated token's
  other face (Gift of Compleation).
- HIGH: "another Elf dies" keeps the card's own death among the counted share where it is an Elf; two types are added
  though one creature may be both; a "nontoken" one is counted with the tokens.
- LOW: a creature the card itself suspects (CR 701.60c) for a line that asks for menace, read as before; a token
  copying a creature nobody knows, one an option of a choice makes (a tap handed to that kind stays one a game), one
  made as the card dies, one of another face of the card; the tap of a token that copies its maker (The Notary Hobbits' two each make mana too).
- A boost on a token of ONE known size is priced by the house's band step, as every boost is, so it reads HIGH where it
  crosses a band (Kavaron, Memorial World; Sandstorm Salvager) and LOW where it crosses none (The Crystal's Chosen,
  United Front, Roar of Endless Song). A step by the creature's own size (`step`, G762) is `body-step`'s.
- Removal whose size counts such things reads one turn for all its uses, ONE at least (Smaug the Magnificent as before).
- A must-attack token reads as any of its size: the attacks its player would not choose are taken as blocked (stated).
- HIGH: a Spawn kept to tap and given up at last is read as both; they are options (G748 (3)), and the mana family
  adds its lines.

## After the review (2026-12-25)

- **A line that comes with the card** (its entering, once) is asked of the copies of that very turn, and finds only what
  comes with the card: Abzan Ascendancy 2.23 to 1.86 counters, the Spirits of its later deaths no longer on the copy
  that enters.
- **"Creature tokens you control"** are the average deck's tokens beside the card's own, its creatures each a token at
  tokens' counted share (`how_many._tokens_of_yours`): Insidious Roots .147 to .63 mana that had a use. A count of your
  creatures that no file holds is never the card's own tokens alone; a kind of permanent ("your Treasures") still is.
- **A land made a creature stands only as long as its creature does** (`mana_impact.standing_land`, a made creature's
  stay from the arrival, its haste turn included): Badgermole Cub 1.07 to .71 mana that had a use, with its word. It is
  the one card whose own made body is tapped.
- **A Saga chapter's one-turn boost** is seen by the copies whose game gets to it, as its draws, tokens and removal
  are (`impact.at_chapter`): Summon: Knights of Round 8.33 to 2.59 points, History of Benalia 1.09 to .83.
