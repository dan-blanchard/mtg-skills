## Amendment, 2026-12-14: a put of milled cards is a card leaving your graveyard

A commander's trigger "Whenever one or more cards leave your graveyard" (Quintorius,
History Chaser, and nine more commander-eligible cards) opens the commander need "cards
leaving your graveyard" (ADR-0061; `need_builders._event_need`). Its supplier read,
`need_reads._takes_from_your_graveyard`, read only an instruction whose `origin` phase
typed. A card that mills and then moves the milled cards names a tracked set with no
`origin`, so the need did not see it (the review of "a put from among the milled cards is
read as the card says", `~/mtg/tuner-work/cause-graph/drafts/review-lluwen-milled-set.md`,
M1). This slice teaches the read to use the shared read that amendment added
(`reads.milled_set`, `reads.zone_change_origins` given the root), and nothing else.
Outputs: `~/mtg/tuner-work/cause-graph/impact/milled-put-leaves-graveyard/`.

### The rule

`rules-lookup` on the 2026-06-19 rules file:

- 701.17a: "For a player to mill a number of cards, that player puts that many cards from
  the top of their library into their graveyard."
- 701.17c: "An effect that refers to a milled card can find that card in the zone it moved
  to from the library, as long as that zone is a public zone."
- 603.10a: "Some zone-change triggers look back in time. These are leaves-the-battlefield
  abilities, abilities that trigger when a player sacrifices a permanent, abilities that
  trigger when a card leaves a graveyard, and abilities that trigger when an object that
  all players can see is put into a hand or library."

So a milled card an instruction then puts into a hand, onto the battlefield or on a
library leaves the graveyard. A PLAY of a milled card leaves it too: 601.2a ("To propose
the casting of a spell, a player first moves that card (or that copy of a card) from where
it is to the stack") and 116.2a ("To play a land, a player puts that land onto the
battlefield from the zone it was in"). The read counts the two play permissions the census
found (Ark of Hunger, Tablet of Discovery) as it counts an optional put ("you may put"):
the card leaves when its controller takes the option. The owner may read a permission
otherwise (see "Odd offers").

### The read

`_takes_from_your_graveyard` asks, for each effect of a unit, `milled_set(unit.node, node)`
first. Where the instruction names a tracked set of an earlier mill of its chain, it
supplies the need when (a) its concept moves the card on (`_MILLED_CARD_MOVES`:
`change_zone`, `put_library_position`, `grant_cast_permission`), (b) the shared
`zone_change_origins(node, root)` places the card in the graveyard, and (c) the mill can
reach your own library (`reads.mill_reaches_you`, the read the `topdeck_stack` lane already
uses on the same set). This holds whether or not phase typed the origin, so a take of an
OPPONENT's milled cards no longer supplies the need even where phase typed `origin:
Graveyard` (The Cyber-Controller: "each opponent mills X cards. Put all creature cards
milled this way onto the battlefield face down under your control"). Every other
instruction is read as before (a `change_zone` with a typed graveyard origin whose filter
may be yours). No lane-local walk: the three shared reads are those of the card-draw link
(`draws._library_put`) and the `topdeck_stack` lane.

The read has one caller, the "cards leaving your graveyard" need
(`need_builders._event_need`, a `changes_zone` trigger with origin `Graveyard`); its other
name in `commander_need` is a re-export. No other need names it (`pages.py` checks every
need of every commander for a predicate whose code names it: none). The "graveyard leave
payoffs like the commander" page (Teval) reads the `graveyard_leave_matters` key, not this
read. `zone_change_origins`, `milled_set` and `mill_reaches_you` are unchanged.

### The recount

`census.py` over every card the bulk holds, through the corrected trees (`census.txt`,
`census-classes.txt`): `milled_set` holds on 67 instructions of 65 cards, as the earlier
counts found. By class (Commander-legal / Historic Brawl-legal cards):

- into a hand, `ChangeZone` with no origin: 48 instructions on 46 cards (45 / 37), all
  entering: Dredger's Insight; Six ("Whenever Six attacks, mill three cards. You may put a
  land card from among them into your hand"); Cache Grab ("Mill four cards. You may put a
  permanent card from among the cards milled this way into your hand").
- onto the battlefield, `ChangeZone` with no origin: 8 cards (7 / 4), all entering: Gyruda,
  Doom of Depths ("each player mills four cards. Put a creature card with an even mana
  value from among the milled cards onto the battlefield under your control": your library
  is milled too); Vorinclex // The Grand Evolution ("I — Mill ten cards. Put up to two
  creature cards from among the milled cards onto the battlefield"); Mole Module ("mill
  four cards. You may put a permanent card from among them onto the battlefield").
- on a library: Lluwen, Imperfect Naturalist alone (1 / 1), entering.
- plays (`GrantCastingPermission` of a `TrackedSet`): Ark of Hunger ("{T}: Mill a card.
  You may play that card this turn.") and Tablet of Discovery ("When this artifact enters,
  mill a card. You may play that card this turn.") (2 / 2), entering.
- `ChangeZoneAll` phase types with `origin: Graveyard`: 8 cards. Seven can mill your own
  library and already passed (Random Encounter, Grub's Command, Cantankerous Keepers and
  four more): unchanged. One mills only opponents and LEAVES: The Cyber-Controller
  (Commander-legal; Teval, the Balanced Scale's page held it at 420 of 1,349 on main).

So 55 Commander-legal cards enter the read and one leaves (1,831 to 1,885 cards); 44
Historic Brawl-legal cards enter and none leaves (1,054 to 1,098). No entering card holds
the need's keys already (`creature_recursion`, `reanimator`, `permanent_recast`), so every
one is new to the pages it reaches. None is held: each one's text moves a card it milled
from your library out of your graveyard.

Not reached, listed: three milled sets sit behind another clause, so `milled_set` (the
nearest earlier clause, `reads.earlier_clause`) does not find their mill: Elvish Elegy
(a parked perpetual pump between: "each creature card in your graveyard perpetually gets
+1/+1"), Ripples of Undeath (a `PayCost` between: "Then you may pay {1} and 3 life. If
you do, put a card from among those cards into your hand") and Locke, Treasure Hunter (a
`Token` between: "If a land card was milled this way, create a Treasure token. Until end
of turn, you may cast a spell from among those cards"). No one walk covers the three: a
`Token` makes an object a later back reference can name, and `earlier_clause` stops at a
parked clause on purpose (Hollow Specter); changing the shared walk would move its other
readers. Listed in the backlog.

Also outside this slice, by the same rules: a put from a graveyard on a library that is no
milled set (`put_library_position` with a graveyard filter: 81 cards, 80 Commander-legal:
Glowspore Shaman, Academy Ruins, Haunted Crossroads), and a `ChangeZone` with no typed
origin whose filter names a graveyard (56 cards, 53 Commander-legal: Counterbore,
Extirpate, Gerrard, Weatherlight Hero), are not read by the need's predicate (some reach
it through a key). `zone_change_origins`' filter arm would admit the second group; the
read asks it only for a milled set. Listed in the backlog.

### The pages

`pages.py`, run through `terms-1/run.sh` (network closed, no tree store, no signals index)
on `git archive` copies of main 5e4e18e5 and of 505f21e1 (`mtg-utils/src` and
`tests/fixtures/phase_mirror_schema.json`): every commander-eligible card's needs on the
Commander and Historic Brawl boards, the read on every legal card, each card's EDHREC rank
and identity. `pages_compare.py` builds each page as `_tuner.swaps.need_avenues` does (the
identity's nonland pool in the search's `edhrec-asc` order, `satisfies`: the read or a
key; the keys from the kit baseline's `lanes.json`, which lanes this slice does not move;
ties by name) and the broad line (more than 0.10 of the nonland pool opens no page). Output
`pages-compare-505f21e1.txt`.

Ten commanders open the need on Commander (Amzu, Swarm's Hunger; Cyan, Vengeful Samurai;
Fang, Fearless l'Cie; Imotekh the Stormlord; Kirol, History Buff; Quintorius, Field
Historian; Quintorius, History Chaser; Sela, Tal Shiar Paradox; Teval, the Balanced Scale;
Tormod, the Desecrator), six on Historic Brawl (Fang, Kirol, the two Quintorius, Sela,
Teval). The mono-black pages are broad before and after (0.103 to 0.104 on Commander,
0.121 to 0.122 on Historic Brawl), so they open no page. No commander's need list moves.
On the pages that open:

- Commander: Quintorius, History Chaser, Quintorius, Field Historian and Kirol (RW): 548
  to 554 (Tablet of Discovery at 60, Ark of Hunger at 173, Mole Module, Airlift Chaplain,
  Leyline Dowser, Tomakul Scrapsmith); Cyan (W): 408 to 411; Amzu (BG): 1,073 to 1,108,
  Six the highest at 12; Teval (BGU): 1,349 to 1,392, 43 in (Six at 12, Smuggler's
  Surprise at 64), The Cyber-Controller out. The top 10 of every page is unchanged; Six enters
  the top 25 at 12 on Amzu's and Teval's pages (Crucible of Worlds and everything below
  it move down one).
- Historic Brawl: the RW three 307 to 311 (Tablet of Discovery at 39); Teval 754 to 791,
  Six entering its top 10 at 9 (Crucible of Worlds moves to 10, Deathrite Shaman out of
  the top 10).
  Teval's page is the only top 10 that changes. Six is the only entering card in any
  page's top 25 (Amzu and Teval at 12 on Commander, Teval at 9 on Historic Brawl): an
  offer the tuner may now make there.

The scoring decks: Quintorius, History Chaser (the held-out Lorehold Spirit) and Teval,
the Balanced Scale (the 25's Sultai Arisen) open the need; neither deck holds an entering
card or The Cyber-Controller. Six decks hold an entering card (Barrowgoyf, Cache Grab,
Leyline Dowser, Picklock Prankster, Rampant Frogantua, Szarekh, the Silent King) under a
commander that opens no such need, where the read is not asked.

### Odd offers, for the owner

- The two plays. Read as built: a permission to play a milled card supplies the need, as an
  optional put does, since a play moves the card out of the graveyard (CR 601.2a, 116.2a;
  Ark of Hunger's own "Whenever one or more cards leave your graveyard" is fed by its own
  "{T}: Mill a card. You may play that card this turn."). The other reading: a permission
  is no move the effect makes (the read counts no other "you may cast it from your
  graveyard" permission, which reaches the need only through `permanent_recast`), so the
  two stay off. Either way two cards: Tablet of Discovery enters the RW pages at 60 (of
  554 on Commander, 39 of 311 on Historic Brawl), Ark of Hunger at 173 and 99.
- The Cyber-Controller leaves Teval's Commander page. Read as built: the milled cards are
  an opponent's, so none leaves your graveyard (the review's pin-out). The other reading
  (main's): phase's typed `origin: Graveyard` with no owner is read as "may be yours".

### Tests

`tests/mtg-utils/test_links_milled_set.py`, real cards: Lluwen, Dredger's Insight, Ark of
Hunger and Gyruda, Doom of Depths supply the need (the read and `satisfies` on Quintorius,
History Chaser's need); Stitcher's Supplier (a self-mill with no take) and Satyr Wayfinder
(a dig whose taken card never reached the graveyard) do not; The Cyber-Controller's take of
an opponent's milled cards does not (new in the snapshot: `build-card-snapshot`, one record
added, none changed). `test_lluwen_asks_no_cards_reaching_your_graveyard` now pins the
"Creature Land cards reaching your graveyard" label alone (the review's L1). Mutations on
scratch copies (`mutations.txt`): the milled-set arm off, `mill_reaches_you` dropped, the
play concept dropped; each fails named tests.

### The proof

The kit's quick comparison refuses a change to `need_reads.py` ("Every clean card's page
rows may change: run the full dump"), so the proof is the full dump of 505f21e1, the code
commit (`505f21e1/`, `SRCHASH` 1aeed455…), and `proof-kit verdict` against main 5e4e18e5's
baseline `033add67…` (`verdict-505f21e1.txt`): no number, card basic, link fact, link
value or lane moves on any of 35,447 cards; on both boards no dumped need page changes and
no commander's need list differs; the table scan 31 rows, none not ok.

VERDICT: nothing the tuner reads moved (no scoring run needed)

The kit dumps only the link needs, so that line does not see the pages above, which move
(Historic Brawl's Teval top 10 among them): this slice asks for a scoring run all the
same. CI's checks on the branch's last commit are `ci-<its short sha>.txt` in the outputs.

### The review, the scoring run and the odd offers

An independent review (`~/mtg/tuner-work/cause-graph/drafts/review-milled-put-leaves-graveyard.md`,
on the frozen copy at 6393e7f0): merge after text fixes, no finding changing code, a page
or a row. Its own recount of the read over the whole bulk (1,953 cards on main, 2,009
here; 55 Commander-legal cards in and one out, 44 Historic Brawl-legal in), its own pages
and seven mutations (the builder's three, the mill's reach forced true and false, the
library put off, the `continue` removed) agree with the above to the card and the page
position; every entering card was read from its text (no mill is a cost; the one "target
player" mill, Grub's Command, already passed on main and stays by "keep own-target uses").
Its three text fixes are in: Six's place in the top 25, CR 603.10a named for what it says,
and the backlog's (d), the permissions to cast or play from your graveyard the read does
not count.

The two odd offers are the coordinator's, under the owner's delegation (small readings of
one card's text): a play of a milled card moves it out of the graveyard (CR 601.2a,
116.2a), so Ark of Hunger and Tablet of Discovery supply the need, as built; The
Cyber-Controller's milled cards are its opponents' ("each opponent mills X cards"), so
none leaves your graveyard and it is off the page, as built.

Scoring run N171 (quick, on 3e283612 against N170): one precon's swaps change, Sultai
Arisen (Teval, the Balanced Scale: "Whenever one or more cards leave your graveyard,
create a 2/2 black Zombie Druid creature token"): the same eight cuts, three adds
changed. In: Six (place 11 on the need's page), Smuggler's Surprise (63) and Eternal
Witness (the page's first card, which the run after the ultimates slice had lost). Out:
Codex Shredder, Currency Converter, Sheoldred // The True Scriptures. No other deck of
the 55 moves; guide cuts and adds are unchanged (12 and 0 on that deck).

