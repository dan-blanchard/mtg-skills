## Amendment, 2026-12-01: the card family's links

The third family, read the way the mana family was before its number existed:
`links/draws.py` gives one `DrawLink` per way a card's own text can put a card at a
player's disposal, or let them choose among cards, as facts and no verdict. **No
number, row or search reads the links yet**: the `card_draw` role, its row and its
search (`ROLE_SEARCH["card_draw"]`, the `card-draw` preset) are untouched, and no
existing test's expectation moved.

**The routes**, each with the rule it rests on, looked up with `rules-lookup`:

| route | rule | what it reads |
|---|---|---|
| `draw` | CR 121.1 ("putting the top card of their library into their hand") | `Draw`; connive (701.50a: "draws a card, then discards a card"); a gift of a card (702.174e, to an opponent by 702.174a); becoming the monarch (725.2: "At the beginning of the monarch's end step, that player draws a card"; `title: monarch`, the draw repeating while the title is held: a fact, no rate) |
| `to_hand` | CR 121.5 (a move "without using the word 'draw'" is no draw) | a search to hand (701.23a), a dig's kept cards, a return from a graveyard or exile, a wish from outside the game (108.3b), an explore's land (701.44a), discover (701.57a), learn (701.48a), a reveal-until, a pile split, a search or reveal another player splits (`chooser`), a return of chosen graveyard cards (a `Bounce` of graveyard cards) |
| `play` | CR 601.3 + 116.2a (a cast needs an effect that allows it; a land played "from the zone it was in"); glossary "Play" | an exile off the top of a library with a play permission in the same ability (impulse), the top of a library (a static, CR 401.5), cards a linked ability exiled (607.2a), cascade (702.85a), hideaway (702.75a) |
| `token` | CR 111.2 with the token's own subrule | a Clue (111.10f; investigate 701.16a), a Blood (111.10g), a Map (111.10s) |
| `select` | CR 701.20e ("look at one or more cards") | scry (701.22a), surveil (701.25a), clash (701.30a), look and reorder, a tutor to the top or a card put on top (401.4) |

A play from a graveyard (flashback, escape, a graveyard-cast static) is not this family:
it is the card's own reuse or the recursion row's. A permanent returned to a hand (a
bounce) is the leave family's.

**A link's facts** (the fields of `DrawLink`): route, rule and verb; who gains (`whose`:
yours, each player, only others, a player the controller picks, the controller of an
object the ability names, a player whose side the parse doesn't say; `also` for "you and
target opponent each draw"); the amount (`amount`, `amount_kind` fixed / up to / X /
counted / open / unknown, `counts` the quantity counted); for a dig `looked` and the kept
`amount`; what leaves the gaining player's hand in the same ability (`discards` with
`discard_when` before / after / cost and `discard_random`, `returned` for a put-back,
`hand` for a wheel's whole hand to the graveyard or the library, `per_discarded` where
the draw counts what was discarded, `keep_for_life` for Sylvan Library); `filters`, the
cards seen or swapped beyond what is kept (ruling 3 below); where the cards come from
(`from_zone`, and `source` where it is another player's library); for a play, the window
(this turn, until the end of the next turn, until a later step, while the card stays, a
later turn, no end, only while the ability resolves), `free`, `play_mode` play or cast,
`narrowed`; delivery and repeatable as the other families say them; conditional and
whose condition, optional, `opponent_decides` (an opponent may pay or choose to stop
it: Rhystic Study, Palantír of Orthanc); the cost (`mana_in`, `tap`, `costs` one word a
leaf, `life_paid`, `life_lost`), `spends_itself` and `from_hand` (cycling, CR 702.29a,
spends the card from the hand: an alternative to casting it, the `hand:` key of
`deaths.ability_key`); a replacement's `replaces` and `replaces_whose` (CR 614.11;
dredge, CR 702.52a, read as the return it is); the trigger's `rated_by` for a draw
trigger (`reads.drawing_players`); the `mode` of a modal spell or ability; `back_face`;
`unpriced`, the conservative rule's words; `chooser` (who splits a search or a pile),
`discarded_later` (Memory Jar's end-step discard), `target_side` (for a gain by the
controller or owner of an object the ability names, whose that object can be: any
player's, only an opponent's, only yours — the nearest object the ability names by a
filter, read by the shared filter reads; Deadly Cover-Up destroys all creatures before
the exile whose owner draws, so the ability's leave links are not the read),
`compensates` (that object is one the same ability removed or countered), `title`. Whose draw it is is two fields, read
together: phase writes "each other player draws a card" as a draw by `Controller` under
its ability's `player_scope: Opponent`, "its controller investigates" an investigate
under `ParentObjectTargetController`. The shared read is `reads.instruction_player`
(an instruction's player slot with its wrapper's `player_scope`; a trigger's "that
player" by `reads.triggering_actor_side`: on an attack the attacking player,
phase's `valid_source` or the attacking creatures' controller; on a trigger's first
instruction, "its controller" is the watched object's).

**The roster gate** (`test_links_draws::test_every_phase_effect_is_classified`): every
`EFFECT_VARIANTS` entry is in exactly one of `EFFECT_READS` (32: 29 read as a route,
3 as cards leaving the hand beside one), `UNREAD_DRAW_EFFECTS` (34, each with why: copies,
control changes, digital-only instructions, dungeon rooms and the initiative, the Ring's
loot, a draw given up to the Words cycle, an unparsed clause) or `NO_DRAW_EFFECTS` (175). A new phase effect
fails until classified. The mirror exposes no closed roster of static modes (a plain
string or a one-key variant) or replacement events (a plain string), so `STATIC_ROUTES`
(the play from the top of a library, a play of linked exiled cards) is rows with no
gate, and every replacement's body is read whatever event it replaces (a draw, a life
gain — Lich —, a scry — Eligeth, Crossroads Augur —, prevented damage).

**Three views** (`links/labels.py`), each a condition on facts; a card can be in more
than one. `gains_cards`: you gain, or freely pick the player who gains, at least one
card to hand or to play (a draw, a move to hand, a play, a Clue, Blood or Map) — the
sense a row will count (the owner's decision of 2026-12-01, ruling 2). A gain by the
controller of a permanent the same ability removes (Get Lost's Maps, Oblation's two
cards) is out of it, and is `gains_cards_by_own_target` where that permanent may be
yours: kept so a deck that wants the tokens, or wants to remove its own permanent (its
commander under Witness Protection, Dan's example), can still find the card. One that
can take only an opponent's permanent (King Solomon's Frogs) is in neither. And
`selects_cards`: selection with no card gained. `gain_links`, `own_target_gain_links`,
`select_links` per card. Since the second review, the own-target view's condition is
by structure: the gainer is the controller or owner of an object the ability refers to,
and that object can be yours (Swans of Bryn Argoll's damage source; Lodestone Bauble's
cards from a player's graveyard), `compensates` kept as its own fact.

**A split** (a search, a reveal or a dig followed by phase's `ChooseFromZone`) is read
by one rule (`draws._split`): who chooses is the choice's `chooser` as typed; who
separates is not in the parse; what is kept is what each put after the choice sends to
a hand — the chosen cards (the choice's count), or the rest (the cards set aside less
the count: Gifts Ungiven's 2 of 4), nothing where no put goes to a hand (Elemental
Teachings, Emergent Ultimatum); where only the chosen cards have a put, a pick by you
keeps its count (Atraxa, Grand Unifier) and a pick by another player, or among piles a
dig set aside, names no count (Steam Augury and Murmurs from Beyond are typed alike;
Curator of Destinies, Epiphany at the Drownyard). `UNREAD_SHAPES` lists what the parse
cannot tell apart: a reveal-until with nothing after it (Kaboom!, Chaos Mutation,
Chaotic Transformation read as a card to hand), such a split, and a chooser typed as
the controller where the text names an opponent (Intuition, The Celestial Toymaker).
Two misparses are corrected for every lane in the correction layer, each with its
`retirement_canary`: a reveal-until whose kept card a later instruction moves
(`misparsed_shapes`, five cards; no served key moves) and Scheming Symmetry's search by
the players its `TargetOnly` chose (its `topdeck_stack|you|` keys go: the searchers are
the target players; since the last review the shared tutor read takes a search by
players you target as able to be yours, `reads._players_you_chose`, so the card keeps
the keys it had on main, and the six cards the two rows touch have the same served keys
as on main).

**The owner's rulings of 2026-12-01**, recorded for the number that will read the links
(none is applied here; each fact above is one a ruling asks for):

1. The number counts cards gained, not netting the card itself; discards and cards the
   effect takes from your hand are subtracted.
2. Yours only; opponents' gains are kept as a fact, not subtracted.
3. Selection: a filtered card (seen or swapped beyond what is kept) at a stated quarter:
   scry N filters N; a loot of N filters N; Brainstorm gains 1 and filters 2; a dig of 4
   keeping 1 gains 1 and filters 3.
4. A Clue is a card at a measured cracking rate; Blood like a loot; Map by its explore.
5. Impulse by window (this turn; later or free; off the top of the library per turn in
   play).
6. A tutor to hand and a graveyard return to hand are cards gained; a tutor to the top
   of the library is selection only.
7. Only cards leaving your hand reduce the number: a wheel by the hand given up; a
   sacrificed permanent or life paid does not (they are recorded as cost facts).
8. Abilities that each spend the card are alternatives, not summed (cycling against
   casting).

**The census** (Commander-legal pool, 32,573 cards; scripts and outputs in
`~/mtg/tuner-work/cause-graph/families/`, `draw_links_census.py` and
`draw_links_only_census.py`): 7,614 links on 6,913 cards. Cards with a link of each
route: draw 3,854, to_hand 1,826, select 858, play 481, token 215; by who gains: yours
6,461, chosen 247, each 166, theirs 72, controller_of 36, either 8; by a play's window:
this turn 141, while the ability resolves 129, no end 118, until the end of the next
turn 74, a later step 15. 814 links name no amount. **6,142 cards are in
`gains_cards`**, 30 in `gains_cards_by_own_target` (25 in it alone), 851 in
`selects_cards`; the `card_draw` role holds 3,888 and the `card-draw` preset 2,124.

**Against the role** (`draw-differences.md`, each group counted and 20 of each sampled
with the card's text from `scryfall-lookup`): 116 role members are in neither
`gains_cards` nor `selects_cards` — 76 whose draw sits in a clause phase left unparsed
(the role reads it by the recovery stage's text reading; the links read no text), 18 in
the own-target view, 14 where only another player gains (ruling 2), 3 where a player
the parse gives no side gains (a damaged player: Shocker; a back-reference not traced:
Breathstealer's Crypt), 5 aftermath cards
whose drawing half phase carries no tree for. 2,373 cards are in `gains_cards` and not
the role: 1,720 to hand, 456 plays, 134 tokens (rulings 4 to 6 make each a card gained)
and 90 draws (53 by becoming the monarch, the rest mostly in an ability a card hands out
or an emblem's, which the role's IR walk does not open). No difference was a dispute
over a definition.

**The independent review** (`~/mtg/tuner-work/cause-graph/drafts/review-draw-links.md`,
190 cards read against their text) found faults the rulings rest on, fixed in the same
change, each with a real-card test: who gains for investigates, attack triggers, exile
returns and Scheming Symmetry's targeted searchers (a phase-misparse workaround with its
`retirement_canary`); the monarch missing; searches and piles another player splits
(Gifts Ungiven, Intuition, Curator of Destinies) read by their first put; look counts
lost (Fact or Fiction's 5; X digs read as filtering 0); costs of abilities an Aura hands
out; a reveal-until-then-cast read twice; a flashback's life read as the hand cast's;
two spell units read as modes; "that many" draws; Etali's per-player exile; investigate's
count. Its second round found a split read sending "the rest" to a hand whatever the
parse said, an attack trigger read as any player where the parse says another player
(Firemane Commando), inconsistent split counts, the own-target view's condition too
narrow, reveal-until's default destination, and Deadly Cover-Up's side, each fixed with
a test (the reveal-until default with nothing after it stays a listed gap). Its last
verification found the "no filter means unknown" rule overcorrected: phase writes "you"
as `valid_target: Controller` and "an opponent" as `Opponent`, so a trigger with no
`valid_target` watches any player ("Whenever a player plays a land, that player draws"
— Horn of Greed: each, back in `gains_cards`); a trigger's object-controller draw after
a payment (Gix, Yawgmoth Praetor) is the watched creature's controller's. Each
`UNREAD_SHAPES` row is pinned by a test on its named cards. The first comparison had found four more (a search's puts read twice, "each
player may search" read as yours, replacements of other events than a draw not read, an
Aura's granted ability read as every player's).

Adding the module to `labels.py`'s imports puts it in the signal path's import closure,
so the persisted signals index and the card-reads sidecar are keyed anew and rebuilt once;
no value they hold changes.
