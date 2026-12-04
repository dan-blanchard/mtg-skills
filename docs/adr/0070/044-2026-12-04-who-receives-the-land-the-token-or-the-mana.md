## Amendment, 2026-12-04: who receives the land, the token or the mana

A read fault, not a ruling: the mana links read who receives what a card makes with their own
code, and cards were wrong by their text (the backlog's "facts kept outside the record that are
wrong by the text", and item (a) of the review of B2). Scripts and outputs:
`~/mtg/tuner-work/cause-graph/impact/mana-who-receives/` (`who.py`: every mana link of every
card the bulk holds against the shared read of the instruction it is built from;
`chain.sh`: the whole-bulk proofs; `compare.py` and `factdiff.py`: the movers).

**The measure** (`out/who-074c60d5.txt`, on the commit before): of 3,915 mana links on 35,454
cards, 3,864 are built from an instruction, and on 82 links of 80 cards `whose` differs from
what `reads.instruction_player` answers for it. 47 cards are an ability handed to another
object (an Aura's land, a Sliver, a token's own ability): the link reads the holder's
controller, the shared read, given the handed-out body, the ability's controller, and the
holder read is the one that fits. 14 are the enchanted-land Auras ("Whenever enchanted land is
tapped for mana, its controller adds an additional {G}" — Wild Growth), where the shared read
answers `each` and the links `either` with `chosen` (the review's item (d), no decision taken).
2 are a delayed trigger ("Until end of turn, whenever a player taps an Island for mana, that
player adds an additional {U}" — High Tide), where the shared read does not see the trigger the
spell sets up and answers `any`. These are kept. The rest are the two causes below and the
cards left.

**Cause 1: a search, a reveal and a put read their player with their own code.** A land search
was `yours` whatever its searcher (`mana._search_link`), another player's search read its
wrapper's actor itself (`_others_search_link`), a unit kept one search link whatever its
searches were, and a revealed land was `either` unless you revealed it. Now a search that has
a link is its searcher's, the shared read of its `target_player` under its wrapper
(`mana._searcher_whose`, `mana._player_whose`; the controller of an object the ability names by
that object's side). A search by the controller of an object the ability names has a link only
where the same unit also holds a search of your own library (Demolition Field); with no such
search it has no link, before this slice and after it (see "Left"). A
search by another player than the unit's first is a link of its own, one player's alternative
searches (a kicker's "instead") staying one link; a found land the searcher puts "under your
control" (phase's `enters_under: You`) is a link of yours taken out of the search
(`mana._given_land`); a revealed land that enters under your control is yours, else its
revealer's; and a put's wrapper actor is the shared read's (`_land_put_whose`). CR 110.2: "A
permanent's controller is, by default, the player under whose control it entered the
battlefield." The texts and rulings (`scryfall-lookup`, `rulings-lookup`):

- Oath of Lieges: "At the beginning of each player's upkeep, that player chooses target player
  who controls more lands than they do and is their opponent. The first player may search their
  library for a basic land card, put that card onto the battlefield, then shuffle." Ruling
  2004-10-04: "The land card enters under the current player's control." Now `each` (yours on
  your own upkeep, CR 102.1 and 500.1, as the card-draw links read Oath of Ghouls). The number
  counts uses on your own turns only and does not move: 2.1217 / 2.3922 / 2.8318.
- Demolition Field: "{2}, {T}, Sacrifice this land: Destroy target nonbasic land an opponent
  controls. That land's controller may search their library for a basic land card, put it onto
  the battlefield, then shuffle. You may search your library for a basic land card, put it onto
  the battlefield, then shuffle." The first search now reads `theirs`, and the second, which
  phase parses as a second `SearchLibrary` (no parse fault), is a link of yours. Its number
  stays 0: the land the activation sacrifices nets against yours.
- Rootweaver Druid: "When this creature enters, each opponent may search their library for up
  to three basic land cards. They each put one of those cards onto the battlefield tapped under
  your control and the rest onto the battlefield tapped under their control." Ruling
  2020-11-10: "If they find only one, they put it onto the battlefield tapped under your
  control." Each opponent who searches puts one land under your control. The link now reads
  one land yours and up to two theirs, so it counts one opponent (see the movers); phase writes
  the put of "the rest" with
  `enters_under: You` too, onto a tracked set no land read reads, so it moves nothing.
- Sméagol, Helpful Guide: "Whenever the Ring tempts you, target opponent reveals cards from the
  top of their library until they reveal a land card. Put that card onto the battlefield tapped
  under your control and the rest into their graveyard." Now yours.
- "Each player searches" (Field of Ruin), "Each player who controls four or fewer lands may
  search" (Natural Balance) and Scholarship Sponsor's "each player who controls fewer lands"
  read `each` for `yours`; Tempt with Discovery's "Each opponent may search their library for a
  land card and put it onto the battlefield" is a link of theirs beside yours. None moves a
  number: `each` counts as yours, `theirs` not at all.

**Movers** (limited / Brawl / Commander, `mana_made`): Rootweaver Druid 0 to 2.3711 / 2.8121 /
3.3997 (one tapped land as each copy arrives, at the condition value 0.70: `legacy.MANA` L7b
reads the opponents' option as a condition, unchanged here; on limited and Brawl, one opponent,
one land is the text's; on Commander, three opponents, 3.3997 is a stated reading that counts
one opponent, not the text's, which gives one land for each opponent who searches: 3 × 3.3997 =
10.1991 with each opponent's choice at the board's one condition value, not built), Sméagol,
Helpful Guide 0 to
3.3873 / 4.0173 / 4.8567 (one tapped land, counted once: its event has no rate the board
reads). Rootweaver Druid enters the mana family's label (`labels.makes_mana`), by its text.

**Cause 2: a token or a mana instruction under a wrapper naming who makes it.** The token links
read only "each player" off the wrapper (`player_scope`), so "each opponent may create a
Treasure token" (Tempting Contract: "At the beginning of your upkeep, each opponent may create
a Treasure token. For each opponent who does, you create a Treasure token.", ruling
2021-04-16: "Each opponent in turn order decides whether or not to create a Treasure token")
read yours; a `Mana` instruction read none ("{R}, Sacrifice Rafi: Each player adds {R}{R}{R}"
— Rafi, Retro Racer; Yurlok of Scorch Thrash: yours). Under a wrapper naming every player or
the opponents (`mana._NAMED_ACTORS`) both now take the shared read: the opponents' Treasure is
theirs (CR 111.2: "The player who creates a token is its owner"), "Each player adds" is
`each`. Phase types "target opponent may have you create two Lander tokens" (Terrapact
Intimidator) field for field as "each opponent may create", so the shared read alone would
give its Landers to the opponent: the correction layer writes the token's `owner` as phase's
`OriginalController`, its form for the same option on a draw ("target opponent may have you
draw a card" — Palantír of Orthanc), where the clause grammar reads the option
(`misparsed_shapes._opponent_option_tokens`, `clause_grammar.opponent_has_you_create`, one
card; `test_opponent_option_token_canary`), and the Landers stay yours, the opponent
deciding. No number moves: Tempting Contract's two Treasures are one ability, whose best link
(yours) the number already took (1.1012 / 1.4633 / 1.8014), and `each` counts as yours. The
opponents' option on Tempting Contract stays read as a condition and another player's
decision (`legacy.MANA` L7b, L7h: the table step's).

**Proofs** (`out/`, every card the bulk holds, the commit before against both causes):
the numbers (`compare-074c60d5-final.txt`) move on Rootweaver Druid's and Sméagol's
`mana_made` alone, every removal, card-draw, body and row answer the same; the link facts
(`factdiff-074c60d5-final.txt`) differ on the mana links of the eleven cards named above alone,
waits and labels the same, no loose link; the lanes (`lanediff-074c60d5-final.txt`) move on no
card. The table scan (`scan-final.txt`) finds every row's count its recount once MANA L57's
stated count is 34 for 33: Demolition Field's new "You may search" link, an activated
ability's option, is the row's (its predicate unchanged). `legacy`'s docstring counts of who
receives are recounted on the 3,671 Commander-legal mana links (`whosecount-final.txt`,
`legacycounts-final.txt`).

**Left, by cause** (`out/who-final.txt`, after; 72 cards, 74 links where the link and the shared
read still differ, the kept shapes above among them): the token links' own read of a
trigger's player (`reads.token_creator_side`, which the token lanes read): "Whenever a player
attacks one or more of your opponents, that attacking player creates a Treasure token" (Jolene,
the Plunder Queen) and "Whenever a player casts their first spell each turn, they create a
Treasure token" (Pain Distributor) read yours where the shared read gives `each`, "Then choose
a third player to create two Treasure tokens" (Gluntch, the Bestower) `each` where it gives a
chosen player; none moves a number (`each` and a chosen player count as yours). Master of
Ceremonies ("For each player who chose money, you and that player each create a Treasure
token") reads both Treasures yours; the shared read gives `each` and a chosen player, wrong for
both by the text, and fixing it there moves the card-draw links of the same card ("you and
that player each draw a card"), outside this slice. Curse of Opulence's "Each opponent
attacking that player does the same" is a wrapper actor the shared read does not name (it
answers you); the mana links keep it theirs (`_OPPONENT_MAKERS`). A granted trigger on a
creature you gain control of (Grilka, Widowed Warrior; Furnace Reins) and a mana ability on a
token or permanent the card makes yours (Glimpse the Impossible's Eldrazi Spawn, Vraska, the
Silencer's Treasure) read the holder by its target filter, not its controller after the
effect: the holder read's, outside this slice. The number of a land or Treasure an opponent
gives you for each opponent (Rootweaver Druid, Tempting Contract) counts one opponent: on
Commander it is a stated reading, not the text's (the movers).

A land search by the controller of an object the ability names has a link only on Demolition
Field. `mana._search_link` takes only searches of your own library, and
`mana._others_search_link` skips a search with no wrapper, so such a search with no wrapper
falls between the two (Demolition Field's is read only because its unit also holds "You may
search"). 21 cards have such a search that puts
a land onto the battlefield and no land link, before this slice and after it, so no number of
theirs moved (`impact/review-mana-who-receives/out/rowreach-head.txt`): Assassin's Trophy,
Avengers Disassembled, Boseiju, Who Endures, Cleansing Wildfire, Dire-Strain Rampage, Erode,
From the Ashes, Geomancer's Gambit, Ghost Quarter, Krenko's Buzzcrusher, Magmatic Hellkite,
Murasa, Path to Exile, Price of Freedom, Sandworm, Settle the Wreckage, Sundering Eruption,
Volatile Fault, Wave of Vitriol, White Orchid Phantom, Winds of Abandon. Some give you a land by
their text (`scryfall-lookup`):

- From the Ashes: "Destroy all nonbasic lands. For each land destroyed this way, its controller
  may search their library for a basic land card and put it onto the battlefield." Every
  player's nonbasic lands, yours included.
- Wave of Vitriol: "Each player sacrifices all artifacts, enchantments, and nonbasic lands they
  control. For each land sacrificed this way, its controller may search their library for a
  basic land card and put it onto the battlefield tapped." Each player's, yours included.
- Krenko's Buzzcrusher: "When this creature enters, for each player, destroy up to one nonbasic
  land that player controls. For each land destroyed this way, its controller may search their
  library for a basic land card, put it onto the battlefield tapped, then shuffle." Each
  player's, yours included.
- Settle the Wreckage: "Exile all attacking creatures target player controls. That player may
  search their library for that many basic land cards, put those cards onto the battlefield
  tapped, then shuffle." A target player.
- Ghost Quarter ("{T}, Sacrifice this land: Destroy target land. Its controller may search their
  library for a basic land card, put it onto the battlefield, then shuffle.") and Path to Exile
  ("Exile target creature. Its controller may search their library for a basic land card, put
  that card onto the battlefield tapped, then shuffle."): the target's controller, and the text
  names no controller for the target.
