## Amendment, 2026-12-22: spells cast from a graveyard, counted mills

Batch CT's second part, first half (rulings G511, G519). Four kinds of line get a reading; all are QUICK PASS or counted elsewhere.

### The readings

- **A spell cast from a graveyard** (row CG.1: Quistis Trepe, Vohar, Daring Waverider, Seifer Almasy). An instant or sorcery card its ability casts from a graveyard is a card gained, as Archaeomancer's return is, at the stated share of a card outside the hand that is played in time: 0.5 for this turn or as the ability resolves, 0.75 cast free (`general_inputs.json`). Cast from a graveyard, a card is still cast (CR 601.2a puts it on the stack "from where it is"). Creature cards, permanent cards and casts from a hand are not this kind and stay open. The use is read times the chance, by own turn, that the graveyard the card's typed filter names holds an instant or sorcery as the turn starts: "your graveyard" yours alone, "a graveyard" any (yours and each opponent's, by the board's count of opponents); `data/graveyard_counts.json`'s means, read as Poisson's (stated; G543, G545). Limited / Brawl: Quistis Trepe 0.216 / 0.143, Daring Waverider 0.287 / 0.189. The reviewer's hand figures (0.228 / 0.150, 0.302 / 0.198) left out the 0.95 delivered share, which stays, as on every such read; Quistis's by hand reads any graveyard. A return to hand (Archaeomancer) reads no such chance yet: a scored slice's.
- **A back that is no creature** (Jace, Vryn's Prodigy's -3): no figure, with a word, since no turning of such a card is counted (G527); the front's loot keeps its 0.188.
- **The mana a free one saves** (row CG.2): the same casts times the mean mana value of the instants and sorceries at or under the bound (limited's composition, carried). Information beside the cards, never added.
- **A counted mill** (row CM.1; CR 701.17a): the count on the turn it is used: the creature itself where it has the keyword counted (Coral Colony), its printed power (Veteran Ice Climber), your lands (Lasyd Prowler), the named player's graveyard (Riverchurn Monument). A count nobody carries (Master Pakku's Lessons, a life total, life gained) stays unsized.
- **Two lines the removal number carries.** N23: "When this leaves the battlefield, return the exiled card" (Journey to Nowhere, Fiend Hunter), read only where the exile's own link says it ends when the card leaves: the one-line form's reading (Banisher Priest; CR 610.3). N24: what an Aura leaves on a permanent it ends as a creature (Minimus Containment), read only where the removal number counts that permanent gone.

### The census

Against `39d291a53` over the played pool, limited: arrivals (16 cards: the returns, and 37
cells that change a word), card draw (15 cards), mill (3), two lock words, a mana word and a
removal word. No removal or token figure moves. READ 91.4% to 91.6% (rows of limited's pool;
a gate's dump is the merge's figure). Against the head the review read (`c50aded54`) the
review's fixes move, and nothing else: Gravecrawler and Oathsworn Vampire (their counted
conditions) and Tenacious Underdog (one turn's body) in arrivals; Arcane Heist, Chandra,
Daring Waverider, Diviner of Mist, Dreadhorde Arcanist, Emet-Selch, Finale of Promise, Halo
Forager, Impulsivity, Mavinda, Quistis Trepe, Sword of Once and Future, The Dawning Archaic,
Torrential Gearhulk and Vohar (the graveyard's chance; no mana figure under an unsaid bound
on Arcanist, Finale and Forager) and Jace (no -3) in card draw. None of these figures is read
by the tuner.

### The second half: a creature cast from your own graveyard

A creature's own "you may cast this card from your graveyard" (CR 601.2) is a return of
itself at the counted "paid" share (`data/returns.json`): the mana value, or its blitz cost;
a stated condition a file counts (`having`: a Zombie, life gained this turn) is read from it on the turns it holds (Gravecrawler 0.051, Oathsworn Vampire 0.074), and one no file counts delivers the board's condition value. Cards discarded and life paid are
parts of their own; a permanent sacrificed is a word. An extra cost of exiled cards or removed
counters, a bestow cast and a cast from exile are no return. Tenacious Underdog's blitzed body is one turn's (CR 702.152a): still HIGH (that
rent includes blocking), LOW for the card it draws and for its repeats. A free cast under a bound no number says (X, a power) saves no mana figure. A card found by name and an opponent's discard of
Loxodon Smiter carry a word for what nobody counts.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a graveyard with no instant or sorcery in it is unread on the return to hand; the printed bound on a cast's mana value (Waverider's 4) and a permission for an instant alone are unread; Minimus Containment leaves them a Treasure nobody counts, and the removal reads any nonland permanent as a creature.
- LOW: Coral Colony counts itself alone; a raised power and the card's own earlier mills are unread; the dearest spell under a bound is chosen, not the mean one.
- NOTHING: Princess Takes Flight, Fear of Abduction, Kitesail Larcenist, Zul Ashur, Tinybones, a card that casts itself.

### Merged (DATE)
