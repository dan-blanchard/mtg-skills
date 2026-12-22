## Amendment, 2026-12-21: one of the exiled cards

A play of cards exiled off a library gains the cards that MAY BE PLAYED, not the cards exiled.
"Exile the top five cards of your library. … you may cast an instant or sorcery spell from among
those exiled cards" (Chandra, Hope's Beacon) read five cards gained a use, and "Exile the top three
cards of your library. Choose one. You may play that card this turn" (Chandra, Flameshaper) read
three. Each lets ONE be played. A card that lets you play them all ("you may play those cards":
Light Up the Stage) does not move. Slice one-of-exiled; not scored: no choice the tuner makes reads
the card-draw number (the readout, `deck-tune --values`, and plan value do).

### The owner's decisions it builds

127 (2026-12-21, by picker: the two Chandras' wrong numbers, "one of the exiled cards" read as all,
are fixed now). Ruling 3 of 2026-12-01 (the amendment "the card family's links"): "a filtered card
(seen or swapped beyond what is kept) at a stated quarter: … a dig of 4 keeping 1 gains 1 and filters
3". Ruling 5 of the same day: an impulse by its window (0.5 this turn; 0.75 until the end of your next
turn, with no end, or free). The ruling of 2026-12-02 that a typed dig is read as found (fix G).

### The facts (`DrawLink`)

No new field. For a play of fewer cards than the same ability exiled, `amount` is the cards that may
be played (`fixed`) and `looked` the cards exiled, so `filters` is the difference, as a dig's keep
already is in this same route (Gonti, Lord of Luxury: "look at the top four cards …, exile one of them
face down": 1 kept, 3 filtered; Expressive Iteration, Thief of Sanity). Where the exile's own count is
no fixed number ("exile that many cards", each player's top card), `looked` stays `None` and nothing is
filtered.

Where the "one" stands in the tree, read by `draws._plays_at_most`:

| form | the card's words | played cards |
|---|---|---|
| a `ChooseFromZone` right before the permission, its `count` | "Choose one of them. You may play that card this turn." (Case of the Burning Masks) | 14 |
| `PlayFromExile.single_use` | "you may play one of those cards" (Unlucky Witness); "you may cast an instant or sorcery spell from among those exiled cards" (Chandra, Hope's Beacon) | 4 |
| a `CastFromZone`'s window, `driver: {ResolutionWindow: {bounds: {max_casts: N}}}` | "You may cast up to two spells from among the exiled cards" (Doom Reigns Supreme) | 1 |
| the same window, dropped by phase and written on by the correction layer | "you may cast a Hero or noncreature spell from among cards exiled with ~" (Scarlet Witch, Chaotic Avenger) | 1 |

All the cards stay the amount where the tree names no limit (any number of them), where one is
chosen from each opponent's cards (`zone_owner: {Each: Opponents}`: Ensign Pavel Chekov), and where
the cards not played go to your hand ("Put the rest into your hand": Abstract Performance gains all
four).

A NARROWED pick ("an instant or sorcery spell") is read as found: one card, no share for the chance
that none of the N is one. It is the reading every typed dig has; `narrowed` keeps the fact.

### The rules

| CR | its text, and what is read from it |
|---|---|
| 601.3 | "A player can begin to cast a spell only if a rule or effect allows that player to cast it and no rule or effect prohibits that player from casting it." The permission is the card's: what it does not allow is not gained. |
| 116.2a | a land is played "from the zone it was in": "play" admits a land, "cast" does not (`play_mode`, unchanged). |
| 608.2g | "If an effect specifically instructs or allows a player to cast a spell during resolution, they do so by following the steps in rules 601.2a–i": the window's casts happen while the ability resolves. |
| 607.2a | "exiled with [this object]" names the cards the linked ability exiled (Scarlet Witch). |

How many cards such a permission covers is in the card's words, in none of these rules.

### Built from the shared reads, extended, never cloned

`reads.permission_play_limit(node)` (new: the permission's own limit), beside `permission_tag`.
`draws._plays_at_most` adds the choice right before it, on the walk's own steps. One row of
`misparsed_shapes` ("one cast from among the cards just exiled, its limit dropped"), its reader
`clause_grammar.casts_one_from_among`, its canary `test_one_cast_from_among_canary`; one card at
v0.133.0. No lane reads a `driver`.

### The registry and the coverage words

No change: the draw family's row, units and words are as they were. No card changes class
(Magmatic Channeler's draw figure is 0 now; the card stays covered).

### The census

Every play link of every card in the data, before and after
(`~/mtg/tuner-work/cause-graph/impact/one-of-exiled/planner/census.txt`): 20 cards change a fact, all
of them played; 17 in the Commander and Brawl pool (0.128% of its nonland play weight), 11 in the
limited pool (0.104%). Every figure is lower or equal but one. On limited:

| card | cards a use, before | after | cards gained, before to after |
|---|---|---|---|
| Chandra, Hope's Beacon | 5 | 1 | 4.927 to 2.299 |
| Doom Reigns Supreme | 5 | 2 | 2.957 to 1.774 |
| Chandra, Flameshaper | 3 | 1 | 1.878 to 1.252 |
| You Find Some Prisoners | 3 | 1 | 1.672 to 0.929 |
| Case of the Burning Masks | 3 | 1 | 0.804 to 0.536 |
| Mishra's Research Desk | 2 | 1 | 1.255 to 0.837 |
| Tectonic Giant | 2 | 1 | 1.124 to 0.749 |
| Heroes' Hangout | 2 | 1 | 1.113 to 0.742 |
| Riverwheel Sweep | 2 | 1 | 0.937 to 0.625 |
| Party Thrasher | 2 | 1 | 0.821 to 0.615 |
| Strongbox Raider | 2 | 1 | 0.787 to 0.524 |
| Jaya, Fiery Negotiator | 2 | 1 | 0.654 to 0.491 |
| Fireglass Mentor | 2 | 1 | 0.579 to 0.435 |
| Scarlet Witch, Chaotic Avenger | 2 | 1 | 0.527 to 0.351 |
| Unlucky Witness | 2 | 1 | 0.458 to 0.343 |
| Magmatic Channeler | 2 | 1 | 0.136 to 0 |

Feldon, Ronom Excavator, End-Blaze Epiphany and Tezzeret's Reckoning keep their figures (an unknown
count already read as one card); Nashi, Moon Sage's Scion too, but for Brawl, 0.283 to 0.287: with
the count known, its trigger is no longer held to one use. No other family's number moves: none
counts the cards exiled.

### The hand examples

Uses x 0.95 delivered x (cards played x the window's share + 0.25 a card seen beyond them); limited /
Brawl (`planner/hand.py`, `hand-main.txt`, `hand-new.txt`):

- Chandra, Hope's Beacon: 1.3830 / 0.9966 turns out x 0.95 x (0.75 + 4 x 0.25) = 2.2993 / 1.6569;
  was x 5 x 0.75 = 4.9270 / 3.5505.
- Chandra, Flameshaper: 1.3176 / 0.9423 x 0.95 x (0.5 + 2 x 0.25) = 1.2517 / 0.8952; was 1.8775 /
  1.3427.
- Light Up the Stage: 0.7628 / 0.5950 casts x 0.95 x 2 x 0.75 = 1.0869 / 0.8478, unchanged.
- Scarlet Witch, Chaotic Avenger: 0.3695 / 0.3711 hits x 0.95 x (0.75 + 0.25) = 0.3510 / 0.3526; was
  0.5266 / 0.5289.

### Left out

- A look that keeps none before a cast ("look at the top six cards of your library. You may cast a
  spell from among them": Cosmic Cube, Svella, Ice Shaper, Aetherworks Marvel; 13 played cards) reads
  NO card gained and all of them filtered (nothing filtered for the two that look at X cards, Nahiri's
  Warcrafting and Kiora, Sovereign of the Deep): the other way round, too low. The backlog.
- "Any number of" the exiled cards under a filter or a limit (Chandra, Dressed to Kill's red spells;
  Captain Benjamin Sisko) still reads every card exiled: the filter's share is read by nothing.
- Emergent Ultimatum's "the other cards" (up to two) reads one.
- Tezzeret's Reckoning exiles three random cards and lets one be played; phase drops the count, so its other
  two cards are not filtered: 0.557 on limited where the same reading gives 0.929. The backlog.

### BEFORE ANYTHING READS THIS NUMBER

1. A narrowed pick is read as FOUND: Chandra, Hope's Beacon's +1 gives a card every time, whatever
   the deck's instants and sorceries.
2. The cards seen beyond the one played are filtered cards at the owner's quarter each: 1.00 of
   Hope's Beacon's 1.75 cards a use is the choice among five, not a card. Without them her figure
   would be 0.985 on limited.
3. Magmatic Channeler reads 0: the card its cost discards outweighs one of two cards played this turn
   (0.5 + 0.25 - 1).

### Merged (DATE)
